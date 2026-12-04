"""The downtime of a change (v1.2 master spec 7.4; capture W3 §15.3 of
specs/versions/v1.2/panel-interfaces.md, spec D797): the planned outage, from
the press log's first `outage: start` mark in the window of play to the next
`outage: end` (absent: to the check), whose start is a change check's
`CHANGE_STOPPED_AT` (§15.2).
"""

import datetime
from pathlib import Path

from . import aging, panel, requests

UTC = datetime.timezone.utc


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
