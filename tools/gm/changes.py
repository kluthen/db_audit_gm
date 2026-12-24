"""A change's checks at `gmctl check` (v1.2 master spec 7.2; capture W3 §15.1
and §15.2 of specs/versions/v1.2/panel-interfaces.md, spec D797).

- Each change of the answer key that is not plan-only (its issue expecting
  `change`, not `propose`) runs its `end_state` entries in order, each as a
  sealed check: its `script` under `gm/`, fed to `sh -s` as root on its `on`
  node, default the change's `to.node`; exit 0 passed, 1 failed, anything
  else an error. One line each, `<change id> <script>: passed|failed|error —
  <first output line>`.
- v1.4.1 (capture W2 §3.4): a check whose `engines` leaves out a version it
  is judged on (`model.check_versions`) runs nothing and prints
  `<change id> <script>: not applicable — engines <range>; this is <versions>`.
- **Its inputs** (§15.2): `CHANGE_ID`, `CHANGE_KIND`, `CHANGE_FROM_NODE`,
  `CHANGE_FROM_ENGINE`, `CHANGE_TO_NODE`, `CHANGE_TO_ENGINE`;
  `CHANGE_EXPECTED`, a `schema-mapping` change's expected figures as one-line
  JSON, from the reference migration rerun at the check (§16.4, O366's
  default: on the legacy data as it stands, the check using the last run),
  each table's `key` copied from the run (the columns the reference ordered
  its checksums by, spec D809), else empty; `CHANGE_STOPPED_AT`, the planned outage's start, else empty.
  Figures, never the GM files' lines. A rerun that fails makes each of that
  change's lines an error, nothing run: its figures would be stale.
- Then, for a change with `constraints.downtime`, the downtime line and its
  figures file (`downtime.py`, §15.3 and §15.4).
- `plan` refuses, before anything runs, an unknown or plan-only `--change`,
  a check whose node is not the game's, and a script that cannot be read.

The standard checks of master spec 7.2 are `checks/change/` at the
repository's root (§15.2); a scenario copies those it uses into its
`gm/checks/`.

v1.3 (master spec 9.2, 6.4; capture W2 §2.10 of specs/versions/v1.3/
interfaces.md, spec D876): every check gets `CHANGE_CHECK_EXPECT`, its
`end_state` entry's `expect` as one-line JSON (`{}` without one); every
check of a `provider-move` gets `CHANGE_DIRECTION`, `CHANGE_KEEP`,
`CHANGE_HANDOVER_AT`, and, read from the source's parameter set when it is
a managed server (the scenario's set and planted `pending` at the
hand-over, then each `done` `set-param` or `params` of the provider's
events file on it), `CHANGE_SWITCH_SPANS`, `CHANGE_SET_BREACHES` and
`CHANGE_LOG_PREFIXES`. The move's standard checks are the `move-*.sh` of
`checks/change/`.
"""

import datetime
import json
from dataclasses import dataclass
from pathlib import Path

from . import aging, downtime, localimpl, mapping, model, provider, requests
from .execnode import exec_node
from .inject import DEFAULT_RUN_AS, output_lines
from .model import GmError

PASSED, FAILED = 0, 1
PLAN_ONLY = "propose"
SET_VERBS = ("set-param", "params")      # the edits of a parameter set (capture W2 §2.8)


@dataclass
class ChangeLine:
    change: str
    script: str
    verdict: str                    # passed | failed | error | not applicable
    reason: str
    returncode: int = None

    def text(self):
        return f"{self.change} {self.script}: {self.verdict} — {self.reason}"


@dataclass
class DowntimeLine:
    figures: dict

    @property
    def verdict(self):              # within | over | unknown
        return self.figures["verdict"]

    def text(self):
        return downtime.line_text(self.figures)


def is_plan_only(scenario, change):
    """Whether the change's issue expects `propose` (master spec 7.1)."""
    issue = next((i for i in scenario.data.get("issues") or []
                  if isinstance(i, dict) and i.get("id") == change.get("issue")), {})
    return issue.get("expected_resolution") == PLAN_ONLY


def selected(scenario, only=None):
    """The answer key's changes that run, in order: every one not plan-only,
    or those named in `only` (`--change`); GmError naming an unknown or a
    plan-only id."""
    changes = [c for c in (scenario.answer_key or {}).get("changes") or []
               if isinstance(c, dict)]
    if only:
        ids = {c.get("id"): c for c in changes}
        for cid in only:
            if cid not in ids:
                raise GmError(f"--change {cid}: not a change of the answer key "
                              f"({', '.join(map(str, ids)) or 'none'})")
            if is_plan_only(scenario, ids[cid]):
                raise GmError(f"--change {cid}: a plan-only change (its issue expects "
                              f"{PLAN_ONLY}): no end state to check")
        return [c for c in changes if c.get("id") in only]
    return [c for c in changes if not is_plan_only(scenario, c)]


def plan(scenario, impl, only=None):
    """[(change, [(script, node, text)])] for the changes that run;
    refuses (GmError) before anything runs."""
    out = []
    for change in selected(scenario, only):
        entries = []
        for entry in change.get("end_state") or []:
            script = str(entry.get("script"))
            node = entry.get("on") or (change.get("to") or {}).get("node")
            if node not in impl["nodes"]:
                raise GmError(f"change {change['id']}: check {script} runs on node {node!r}, "
                              f"which is not a node of game {impl['game_id']}")
            try:
                text = (Path(scenario.dir) / "gm" / script).read_text(encoding="utf-8")
            except OSError as exc:
                raise GmError(f"change {change['id']}: check {script}: cannot be read: "
                              f"{exc.strerror}") from None
            entries.append((script, node, text))
        out.append((change, entries))
    return out


def _json(value):
    return json.dumps(value, separators=(", ", ": "), ensure_ascii=False)


def change_env(change, expected, stopped, entry=None, move=None):
    """§15.2's variables, `CHANGE_CHECK_EXPECT` from the `end_state` entry
    (v1.3 W2 §2.10), and a provider-move's `move` (`move_env`'s)."""
    ends = {w: change.get(w) or {} for w in ("from", "to")}
    env = {"CHANGE_ID": change["id"], "CHANGE_KIND": change.get("kind") or "",
           "CHANGE_FROM_NODE": ends["from"].get("node") or "",
           "CHANGE_FROM_ENGINE": ends["from"].get("engine") or "",
           "CHANGE_TO_NODE": ends["to"].get("node") or "",
           "CHANGE_TO_ENGINE": ends["to"].get("engine") or "",
           "CHANGE_EXPECTED": _json(expected) if expected is not None else "",
           "CHANGE_STOPPED_AT": stopped or "",
           "CHANGE_CHECK_EXPECT": _json((entry or {}).get("expect") or {})}
    env.update(move or {})
    return env


def _event_instant(text):
    """An event's `at` (ISO 8601 with its offset) as an aware UTC datetime."""
    moment = datetime.datetime.fromisoformat(str(text))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=datetime.timezone.utc)
    return moment.astimezone(datetime.timezone.utc)


def set_edits(events, server):
    """[(instant, {setting: value})] of each `done` edit of `server`'s
    parameter set in `events` (oldest first): a `set-param` or the GM's
    `params`, its settings from its request event, its time its outcome's."""
    asked = {}
    out = []
    for e in events:
        if e.get("verb") not in SET_VERBS or e.get("server") != server:
            continue
        if e.get("event") == "request":
            args = e.get("args") or {}
            if e.get("verb") == "set-param":
                asked[e.get("request")] = {args.get("setting"): args.get("value")}
            elif isinstance(args.get("set"), dict):
                asked[e.get("request")] = dict(args["set"])
        elif e.get("event") == "outcome" and e.get("outcome") == requests.DONE \
                and e.get("request") in asked:
            out.append((_event_instant(e.get("at")), asked.pop(e.get("request"))))
    return out


def replay_set(initial, edits, handover, default_prefix=model.DEFAULT_LOG_LINE_PREFIX):
    """W2 §2.10's replay of a managed source's parameter set from the
    hand-over: (spans, breaches, prefixes). `initial` the set at the
    hand-over (the scenario's `set` and planted `pending`), `edits`
    `set_edits`' (an edit before the hand-over counts as at it). Spans:
    [(start, end or None)] the set held the switch on; breaches: [(instant,
    value)] each moment it held a `log_min_messages` above `log` with the
    switch on; prefixes: each `log_line_prefix` in force, oldest first."""
    current = dict(initial)
    spans, breaches, prefixes = [], [], []
    held = [None]                   # the breaching value in force, None when none

    def look(at):
        on = model.switch_on(current.get(model.REPLICATION_SWITCH))
        if on and not (spans and spans[-1][1] is None):
            spans.append((at, None))
        elif not on and spans and spans[-1][1] is None:
            spans[-1] = (spans[-1][0], at)
        level = current.get("log_min_messages")
        breach = str(level) if on and level is not None and (
            model.log_min_messages_problem(level) or "").endswith(" is above log") else None
        if breach is not None and breach != held[0]:
            breaches.append((at, breach))
        held[0] = breach
        prefix = current.get("log_line_prefix")
        prefix = default_prefix if prefix is None else str(prefix)
        if prefix not in prefixes:
            prefixes.append(prefix)

    edits = list(edits)
    while edits and handover is not None and edits[0][0] <= handover:
        current.update(edits.pop(0)[1])
    look(handover)
    for at, settings in edits:
        current.update(settings)
        look(at)
    return spans, breaches, prefixes


def _iso(moment):
    return aging.iso(moment) if moment is not None else ""


def move_env(scenario, change, ldir, st):
    """W2 §2.10's variables of a provider-move's checks; {} for another kind."""
    if change.get("kind") != model.PROVIDER_MOVE:
        return {}
    handover = aging.handover_instant(st)
    env = {"CHANGE_DIRECTION": change.get("direction") or "",
           "CHANGE_KEEP": _json(list((change.get("constraints") or {}).get("keep") or [])),
           "CHANGE_HANDOVER_AT": _iso(handover),
           "CHANGE_SWITCH_SPANS": "", "CHANGE_SET_BREACHES": "", "CHANGE_LOG_PREFIXES": ""}
    source = (change.get("from") or {}).get("node")
    node = next((n for n in scenario.nodes if n.get("name") == source), None)
    server = (node or {}).get("provider") or {}
    if server.get("kind") != model.MANAGED_DB:
        return env
    params = server.get("parameters") or {}
    initial = {**(params.get("set") or {}), **(params.get("pending") or {})}
    edits = set_edits(requests.read_events(Path(ldir) / provider.EVENTS_FILE), source)
    spans, breaches, prefixes = replay_set(initial, edits, handover)
    env["CHANGE_SWITCH_SPANS"] = " ".join(f"{_iso(a)}/{_iso(b) if b else 'now'}"
                                          for a, b in spans)
    env["CHANGE_SET_BREACHES"] = "; ".join(f"{_iso(a)} {v}" for a, v in breaches)
    env["CHANGE_LOG_PREFIXES"] = "\n".join(prefixes)
    return env


def read_line(cid, script, returncode, lines):
    verdict = {PASSED: "passed", FAILED: "failed"}.get(returncode, "error")
    reason = lines[0] if lines else (f"exit status {returncode}, no output"
                                     if verdict == "error" else "no output")
    return ChangeLine(cid, script, verdict, reason, returncode)


def run(scenario_dir, playground, scenario, impl, ldir, st, docker, planned, now,
        reference=None, read_log=None):
    """The change lines (ChangeLine, DowntimeLine), in order, for `planned`
    (`plan`'s); each downtime's figures written. `reference(changes)`
    reruns the reference migration of the schema-mapping change ids given
    (default `mapping.reference` at phase check); `read_log(node)`: a
    scheduler node's log text (default the exec path)."""
    if reference is None:
        def reference(ids):
            return mapping.reference(scenario_dir, playground, changes=ids, phase="check",
                                     docker=docker)
    stopped = downtime.stopped_at(ldir, st, now)
    planned_handover = aging.parse_instant(
        (impl.get(localimpl.TIMELINE) or {}).get("planned_handover"))
    lines = []
    for change, entries in planned:
        cid = change["id"]
        expected, refused = None, None
        if change.get("kind") == mapping.SCHEMA_MAPPING and entries:
            try:
                reference([cid])
                expected = mapping.expected_figures(ldir, cid)
            except GmError as exc:
                refused = f"the reference migration could not rerun: {exc}"
            if refused is None and expected is None:
                refused = "the reference migration left no run"
        move = move_env(scenario, change, ldir, st)
        for index, (script, node, text) in enumerate(entries):
            check = (change.get("end_state") or [])[index]
            if not model.check_applies(change, check, scenario.bricks):
                lines.append(ChangeLine(cid, script, "not applicable",
                                        model.not_applicable_text(change, check, scenario.bricks)))
                continue
            env = change_env(change, expected, stopped, check, move)
            if refused is not None:
                lines.append(ChangeLine(cid, script, "error", refused))
                continue
            try:
                res = exec_node(ldir, node, DEFAULT_RUN_AS, stdin=text, env=env, docker=docker)
            except GmError as exc:
                lines.append(ChangeLine(cid, script, "error",
                                        f"the check could not be started: {exc}"))
                continue
            lines.append(read_line(cid, script, res.returncode, output_lines(res)))
        if (change.get("constraints") or {}).get("downtime"):
            figures = downtime.measure(change, ldir, st, docker, now, read=read_log,
                                       planned_handover=planned_handover)
            downtime.write_figures(ldir, figures)
            lines.append(DowntimeLine(figures))
    return lines
