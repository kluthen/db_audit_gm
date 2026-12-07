"""A change's checks at `gmctl check` (v1.2 master spec 7.2; capture W3 §15.1
and §15.2 of specs/versions/v1.2/panel-interfaces.md, spec D797).

- Each change of the answer key that is not plan-only (its issue expecting
  `change`, not `propose`) runs its `end_state` entries in order, each as a
  sealed check: its `script` under `gm/`, fed to `sh -s` as root on its `on`
  node, default the change's `to.node`; exit 0 passed, 1 failed, anything
  else an error. One line each, `<change id> <script>: passed|failed|error —
  <first output line>`.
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
"""

import json
from dataclasses import dataclass
from pathlib import Path

from . import aging, downtime, localimpl, mapping
from .execnode import exec_node
from .inject import DEFAULT_RUN_AS, output_lines
from .model import GmError

PASSED, FAILED = 0, 1
PLAN_ONLY = "propose"


@dataclass
class ChangeLine:
    change: str
    script: str
    verdict: str                    # passed | failed | error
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


def change_env(change, expected, stopped):
    """§15.2's variables."""
    ends = {w: change.get(w) or {} for w in ("from", "to")}
    return {"CHANGE_ID": change["id"], "CHANGE_KIND": change.get("kind") or "",
            "CHANGE_FROM_NODE": ends["from"].get("node") or "",
            "CHANGE_FROM_ENGINE": ends["from"].get("engine") or "",
            "CHANGE_TO_NODE": ends["to"].get("node") or "",
            "CHANGE_TO_ENGINE": ends["to"].get("engine") or "",
            "CHANGE_EXPECTED": json.dumps(expected, separators=(", ", ": "))
            if expected is not None else "",
            "CHANGE_STOPPED_AT": stopped or ""}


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
        env = change_env(change, expected, stopped)
        for script, node, text in entries:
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
