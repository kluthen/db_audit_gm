"""The downtime measure of a change (v1.2 master spec 7.4; capture W3 §15.3
and §15.4 of specs/versions/v1.2/panel-interfaces.md, spec D797, D786).

Read on the GM side, at `gmctl check`, over **the window of play**: from the
first hand-over to the check.

- **The logs**: each node of the change's `constraints.downtime.producers`
  (writes) and `consumers` (reads), its `/var/log/scheduler/scheduler.log`
  through the exec path: the `summary` and `key` minute lines and the
  `run ... phase=end status=error` lines.
- **Write unavailability** per producer: the sum of `error_seconds` over its
  `summary` lines in the window, plus 60 for each minute of the window with
  no `summary` (an outage minute); the headline is the largest producer's.
  Taken as is (spec D786, D810): every second a call ended in error counts
  whole, and an outage reads from about 1.5 s above its length to about 2 s
  below it (the maintenance acts before its `done` mark, and only the
  seconds a call ended in count), further below for a producer calling less
  than once a second; `note` says so. No tolerance at the budget (O363's
  default).
- **Read unavailability**: the same over `consumers`; none, null.
- **Degraded time**: per producer, the minutes in which a `key` line's p99
  is above `degraded_p99_ms`; absent, null (each error minute still lists
  its p95 and p99).
- **Failed calls and jobs**: the `errors` of the `summary` lines; the error
  runs.
- **Planned and unplanned**: the planned outage runs from the press log's
  first `outage: start` mark in the window to the next `outage: end`
  (absent: to the check). A minute overlapping it is planned; every other
  error second is unplanned, a minute being the finest grain.
- **The window** (spec D839): the first and last minute with errors (or no
  summary) against `constraints.window`, its `handover+<N>m` offsets
  counted from the planned hand-over fixed at render
  (`timeline.planned_handover`), else from the first hand-over; written as
  `window_anchor`. Only the window moves: the window of play and the
  planned outage keep the first hand-over.
- **Judging**: `over` when the write figure exceeds the budget, else
  `within`; `unknown` when no producer's log could be read, or the game has
  no hand-over yet.

`measure` returns the figures as §15.4's file holds them; `write_figures`
writes `downtime-<change id>.yaml` in the local implementation.
"""

import datetime
import re
from pathlib import Path

from . import aging, localimpl, model, panel, requests
from .execnode import exec_node
from .model import GmError

UTC = datetime.timezone.utc
MINUTE = datetime.timedelta(minutes=1)
SUMMARY_GRACE = datetime.timedelta(seconds=15)   # a minute's summary is written within 10 s
FILE = "downtime-{change}.yaml"
FORMAT = 1
LOG = aging.SCHEDULER_LOG
READ_SCRIPT = f"""[ -f {LOG} ] || exit 0
grep -E '^[^ ]+ (summary|key|run) ' {LOG}
[ $? -le 1 ]
"""
NOTE = ("write and read unavailability are the scheduler's per-second error counts "
        "(error_seconds) taken as is: every second in which a call ended in error counts "
        "whole, so an outage reads from about 1.5 s above its length to about 2 s below it, "
        "further below for a producer calling less than once a second; a minute of the "
        "window with no summary line "
        "counts 60 s; a minute is the finest grain of planned and unplanned, so an unplanned "
        "error in a minute the planned outage touches counts as planned; no tolerance at the "
        "budget")
_FIELD_RE = re.compile(r'([a-z_0-9]+)=("(?:[^"\\]|\\.)*"|\S+)')


# --- Reading a scheduler log ---------------------------------------------------------

def _int(text):
    try:
        return int(text)
    except (TypeError, ValueError):
        return 0


def _ms(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def parse_log(text):
    """A scheduler log's minute lines and error runs: ({minute: summary},
    {minute: [key line]}, [(job, instant)]), minutes as aware datetimes."""
    summaries, keys, failed = {}, {}, []
    for line in (text or "").splitlines():
        parts = line.split(" ", 2)
        if len(parts) < 3:
            continue
        stamp, event, rest = parts
        fields = {k: v.strip('"') for k, v in _FIELD_RE.findall(rest)}
        if event in ("summary", "key"):
            try:
                minute = aging.parse_instant(fields.get("minute"))
            except GmError:
                continue
            if minute is None:
                continue
            if event == "summary":
                summaries[minute] = {"errors": _int(fields.get("errors")),
                                     "error_seconds": _int(fields.get("error_seconds"))}
            else:
                keys.setdefault(minute, []).append({"key": fields.get("key"),
                                                    "p95_ms": _ms(fields.get("p95_ms")),
                                                    "p99_ms": _ms(fields.get("p99_ms"))})
        elif event == "run" and fields.get("phase") == "end" \
                and fields.get("status") == "error":
            try:
                at = aging.parse_instant(stamp)
            except GmError:
                continue
            failed.append((fields.get("job"), at))
    return summaries, keys, failed


def read_log(ldir, node, docker):
    """One scheduler node's log text; GmError when it cannot be read."""
    run = exec_node(ldir, node, "root", stdin=READ_SCRIPT, docker=docker, timeout=120)
    if run.returncode != 0:
        lines = [line for line in f"{run.stdout or ''}\n{run.stderr or ''}".splitlines()
                 if line.strip()]
        raise GmError(f"{node}: its log could not be read: "
                      f"{lines[0] if lines else f'exit status {run.returncode}'}")
    return run.stdout if isinstance(run.stdout, str) else (run.stdout or b"").decode(
        "utf-8", "replace")


# --- The planned outage --------------------------------------------------------------

def planned_outage(events, start, end):
    """(start, end or None) of the planned outage, from the press log's
    events: the first `outage: start` mark at or after `start` (the window's)
    and before `end`, to the next `outage: end` mark; (None, None) without
    one. Each mark's `at` read as an instant."""
    begin = None
    for event in events:
        mark = event.get("outage")
        if mark not in ("start", "end") or event.get("status") != "done":
            continue
        try:
            at = datetime.datetime.fromisoformat(str(event.get("at"))).astimezone(UTC)
        except ValueError:
            continue
        if begin is None:
            if mark == "start" and start <= at < end:
                begin = at
        elif mark == "end" and at >= begin:
            return begin, at
    return begin, None


def stopped_at(ldir, st, now):
    """CHANGE_STOPPED_AT (§15.2): the planned outage's start as
    `YYYY-MM-DDTHH:MM:SSZ`, or "" without one or before the hand-over."""
    start = aging.handover_instant(st)
    if start is None:
        return ""
    begin, _ = planned_outage(requests.read_events(Path(ldir) / panel.EVENTS_FILE), start, now)
    return aging.iso(begin) if begin is not None else ""


# --- The measure -----------------------------------------------------------------------

def _floor(moment):
    return moment.replace(second=0, microsecond=0)


def window_minutes(start, now):
    """The minutes of the window whose summary is due by `now`: from the
    hand-over's minute to the last minute ended at least SUMMARY_GRACE ago."""
    minute, out = _floor(start), []
    while minute + MINUTE + SUMMARY_GRACE <= now:
        out.append(minute)
        minute += MINUTE
    return out


def _overlaps(minute, begin, end):
    return begin is not None and minute < end and minute + MINUTE > begin


def node_figures(node, role, text, minutes, begin, end, degraded_p99):
    """One node's entry of §15.4's `nodes`, plus its planned and unplanned
    error seconds (kept out of the file)."""
    summaries, keys, failed = parse_log(text)
    first, last = minutes[0] if minutes else None, minutes[-1] + MINUTE if minutes else None
    seconds = planned_s = 0
    outage, errors, calls_failed, degraded = [], [], 0, 0
    for minute in minutes:
        planned = _overlaps(minute, begin, end)
        summary = summaries.get(minute)
        if summary is None:
            outage.append(minute)
            lost = 60
        else:
            lost = summary["error_seconds"]
            calls_failed += summary["errors"]
            lines = keys.get(minute, [])
            p95 = [k["p95_ms"] for k in lines if k["p95_ms"] is not None]
            p99 = [k["p99_ms"] for k in lines if k["p99_ms"] is not None]
            if degraded_p99 is not None and any(v > degraded_p99 for v in p99):
                degraded += 1
            if lost or summary["errors"]:
                errors.append({"minute": aging.iso_minute(minute), "error_seconds": lost,
                               "errors": summary["errors"],
                               "p95_ms": max(p95) if p95 else None,
                               "p99_ms": max(p99) if p99 else None, "planned": planned})
        seconds += lost
        planned_s += lost if planned else 0
    jobs = [{"job": job, "at": aging.iso(at)} for job, at in failed
            if first is not None and first <= at < last]
    entry = {"node": node, "role": role, "error_seconds": seconds,
             "outage_minutes": [aging.iso_minute(m) for m in outage],
             "error_minutes": errors, "failed_calls": calls_failed, "failed_jobs": jobs,
             "degraded_minutes": degraded if degraded_p99 is not None else None}
    bad = sorted(set(outage) | {aging.parse_instant(e["minute"]) for e in errors})
    return entry, planned_s, seconds - planned_s, bad


def window_anchor(window, planned_handover, handover):
    """What `constraints.window` counts from (§15.3, spec D839): the planned
    hand-over, else the first hand-over; None without a window or either."""
    if window is None:
        return None
    if planned_handover is not None:
        return {"at": aging.iso(planned_handover), "from": "planned"}
    if handover is not None:
        return {"at": aging.iso(handover), "from": "handover"}
    return None


def in_window(window, anchor, first, last):
    """Whether the errors' minutes lie within `constraints.window`, its
    offsets counted from `anchor` (an instant); None without a window, True
    without an error."""
    if window is None:
        return None
    if first is None:
        return True
    start = anchor + datetime.timedelta(minutes=model.in_play_minutes(window["start"]))
    end = anchor + datetime.timedelta(minutes=model.in_play_minutes(window["end"]))
    ceiling = _floor(end) if end == _floor(end) else _floor(end) + MINUTE
    return first >= _floor(start) and last + MINUTE <= ceiling


def measure(change, ldir, st, docker, now, read=None, planned_handover=None):
    """§15.4's figures for `change` (a normalised answer-key change with
    `constraints.downtime`) at `now`. `read(node)` returns a scheduler
    node's log text (GmError when it cannot be read); default the exec
    path. `planned_handover`: the instant fixed at render, the window's
    anchor when given (spec D839); everything else counts from the first
    hand-over."""
    downtime = change["constraints"]["downtime"]
    read = read or (lambda node: read_log(ldir, node, docker))
    handover = aging.handover_instant(st)
    window = change["constraints"].get("window")
    anchor = window_anchor(window, planned_handover, handover)
    figures = {"format": FORMAT, "change": change["id"], "computed_at": aging.iso(now),
               "window": {"start": aging.iso(handover) if handover else None,
                          "end": aging.iso(now)},
               "budget": downtime["budget"], "best": downtime["best"], "verdict": "unknown",
               "write_seconds": None, "read_seconds": None,
               "planned": {"start": None, "end": None, "seconds": None},
               "unplanned_seconds": None, "first_error": None, "last_error": None,
               "in_window": None, "window_anchor": anchor, "nodes": [], "note": NOTE}
    if handover is None:
        figures["note"] = "no hand-over yet: nothing measured; " + NOTE
        return figures
    begin, end = planned_outage(requests.read_events(Path(ldir) / panel.EVENTS_FILE),
                                handover, now)
    if begin is not None:
        figures["planned"] = {"start": aging.iso(begin), "end": aging.iso(end) if end else None,
                              "seconds": int(((end or now) - begin).total_seconds())}
    minutes = window_minutes(handover, now)
    unread, bad = [], set()
    totals = {"producer": [], "consumer": []}
    for role, nodes in (("producer", downtime["producers"]),
                        ("consumer", downtime.get("consumers") or [])):
        for node in nodes:
            try:
                text = read(node)
            except GmError as exc:
                unread.append(str(exc))
                continue
            entry, _, unplanned, node_bad = node_figures(
                node, role, text, minutes, begin, end or now, downtime.get("degraded_p99_ms"))
            figures["nodes"].append(entry)
            totals[role].append((entry["error_seconds"], unplanned))
            bad |= set(node_bad)
    if totals["producer"]:
        figures["write_seconds"] = max(s for s, _ in totals["producer"])
        figures["unplanned_seconds"] = max(u for _, u in totals["producer"])
        figures["verdict"] = "over" if figures["write_seconds"] > downtime["budget"] \
            else "within"
    if totals["consumer"]:
        figures["read_seconds"] = max(s for s, _ in totals["consumer"])
    if bad:
        figures["first_error"] = aging.iso_minute(min(bad))
        figures["last_error"] = aging.iso_minute(max(bad))
    if totals["producer"]:
        figures["in_window"] = in_window(window, planned_handover or handover,
                                         min(bad) if bad else None, max(bad) if bad else None)
    if unread:
        figures["note"] = f"not read: {'; '.join(unread)}; {NOTE}"
    return figures


def figures_path(ldir, change_id):
    return Path(ldir) / FILE.format(change=change_id)


def write_figures(ldir, figures):
    """`downtime-<change id>.yaml`, rewritten at each check."""
    path = figures_path(ldir, figures["change"])
    localimpl.write_yaml(path, figures)
    return path


def line_text(figures):
    """`gmctl check`'s downtime line (§15.1)."""
    def n(value):
        return "?" if value is None else str(value)
    return (f"{figures['change']} downtime: {figures['verdict']} — write "
            f"{n(figures['write_seconds'])} s (budget {figures['budget']} s, best "
            f"{figures['best']} s), planned {n(figures['planned']['seconds'])} s, unplanned "
            f"{n(figures['unplanned_seconds'])} s")
