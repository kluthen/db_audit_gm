"""`gmctl validate` and `gmctl check`: the evaluation's live evidence.

Master spec 13 ("Evaluation": the official validator run and the sealed
checks, before teardown), 11, and 8.1 (exit-code contracts); behaviour
fixed by capture W3-A (`specs/versions/v0.1/wave-log.md`). Neither changes
the game's stage.

- `validate`, at every deployed stage: each node, in `nodes` order, runs
  its brick's public validator, `extra.validator: {path, run_as}` in
  `brick.yaml`, started through `exec_node` as `exec <path>` on `sh -s`.
  Its lines are printed under a `<node>:` heading. Exit 0 when every node
  is green, 1 when any is red and none errored, 2 when any errored or could
  not be started.
- `check`, at `injected` and every later deployed stage: each fault
  instance, in `fault_instances` order, runs its fault's
  `sealed_check.script` on its node as `sealed_check.run_as` (default
  root) with its `FAULT_*` variables, and, for a behavioural check, the
  answer key's `window` in seconds as `CHECK_WINDOW_SECONDS` and its
  `threshold` as `CHECK_THRESHOLD` (v0.3 W1 item 4, spec D165). It prints
  one line, `<instance> <fault-id>: fixed|present|error — <first output
  line>`, or `<instance> <fault-id>: too-soon — <N> s of the window
  remain: <free text>` for an exit 3 whose first output line reads
  `remaining=<N>[ <free text>]` (v0.3 capture W2, item 9; master spec 11,
  rule 3); an exit 3 without that line is an error. Exit 2 when any
  errored, else 1 when any is present, else 3 when any is too soon, else
  0. A database check connects as the GM check role through its node's
  `check-psql` (W1 item 8, W1-x); `check` itself runs the scripts one at
  a time.
- v0.4 (master spec 6.5, 12.1, 12.8, 14; spec D217; capture W1 item 2):
  a check whose answer-key entry says `judges: runs` or `triggers` also
  gets `CHECK_SINCE`, the judged moment as `YYYY-MM-DDTHH:MM:SSZ` (as
  `check-runs` takes it, W1-y): the first hand-over, from the state; before
  it (the early check, the hand-over check, the smoke runs) the instance's
  planting moment, its `plantings` entry's `planted_at`. The check itself
  raises it to the runner's last reload (`check-runs since`), except
  `capacity-undersized-server`'s, which judges from `CHECK_SINCE` itself
  (spec D761). `--since <time>` raises it for the instances run (one with
  `--instance <id>`),
  the GM dating a fix made outside the runner from the players' report.
  Its exit 3 line names the time to the job's next run: `<instance>
  <fault-id>: too-soon — the job's next run is in <N> s (<duration>),
  judged since <CHECK_SINCE>[: <free text>]`.
- v0.4, the governance check set (master spec 11.6; capture W3-a item 1):
  a sealed check whose script calls `check_governance` is sent as
  `tools/gm/governance.sh`, a newline, then its script, with
  `CHECK_GOVERNANCE` (`governance.env_value`); in a scenario without
  `governance:` it is refused before anything runs. Every other check is
  sent as written.

- v1.2, a change's checks (capture W3 §15 of specs/versions/v1.2/
  panel-interfaces.md, spec D797; `changes.py`, `downtime.py`): after the
  fault instances' lines, each change not plan-only runs its `end_state`
  checks, `<change id> <script>: passed|failed|error — <first output
  line>`, then, with `constraints.downtime`, its downtime line, `<change id>
  downtime: within|over|unknown — ...`, and `downtime-<id>.yaml`. A
  schema-mapping change reruns its reference migration first. `--change
  <id>` (repeatable) runs those changes only, `--instance` those instances
  only, both together both selections. The exit counts a `failed` or `over`
  as a `present`, an `error` or `unknown` as an error.

- v1.2, `gm_check`'s read rights below 14 (spec D813, master spec 5.5):
  once per run, after the refusals and before the first instance or change
  check, every database node of the game that is no standby and whose
  engine is below 14 (no `pg_read_all_data`) runs its `check-psql`'s
  `SELECT 1` as root (inject's grant, spec D799: only what is missing), so
  that a check reading it over the network (a scheduler's `check-sql`,
  `check-psql --node`) finds what a local one does. One site serves
  `gmctl check`, its `--early-check` and its `--handover-check`. A node
  where it fails (stopped, refused) gets one line on standard error, and
  the run goes on, its lines and exit code as before; nothing on 14 and
  later.

- v1.1, a provider fault's check (capture W3 §10, spec D714 to D716): for
  an instance whose fault has `injection.kind: provider`, `check` reads on
  the GM side the server's `fogbank.type` label and the current
  `provider-events.yaml` and `provider-usage.yaml`, and hands the check
  §10.2's figures (`CHECK_SERVER_TYPE`, `CHECK_SERVER_TYPE_SINCE`,
  `CHECK_LADDER`, `CHECK_EXPECTED_TYPES`, `CHECK_USE_*`), never the
  files' lines; a check judging runs has its `CHECK_SINCE` raised to the
  type's change. A label that cannot be read, or that is not the type of
  the server's last event carrying one, is the instance's error, nothing
  run. A sealed check with `on: <parameter>` runs on the node that
  parameter names (§10.6, spec D715); a game without it is refused.

A refusal (no game, a stage that does not allow the run, a required
parameter without a value) runs nothing; the command line exits 2 for it,
the result being unknown.
"""

import datetime
import json
import math
import re
import shlex
import sys
from dataclasses import dataclass, field
from pathlib import Path

from . import aging, changes as change_checks, fogbank, governance, localimpl, model, provider, \
    render, requests, state
from .docker import for_local_dir
from .execnode import exec_node
from .inject import CHECK_ROLE, DATABASE_ROLE, DEFAULT_RUN_AS, INJECT_STAGE, \
    READ_ALL_DATA_ENGINE, engine_below, fault_env, fault_instances, give_node_read_rights, \
    node_of, output_lines, psql_error_line
from .model import GmError

GREEN, RED, ERROR = 0, 1, 2
FIXED, PRESENT, TOO_SOON = 0, 1, 3
AS_PRESENT = ("present", "failed", "over")       # a change's failed check, a downtime over
AS_ERROR = ("error", "unknown")                  # budget; an unknown downtime (W3 §15.1)
_REMAINING_RE = re.compile(r"^remaining=([0-9]+)(?: (.*))?$")
CHECK_STAGES = state.DEPLOYED_STAGES[state.DEPLOYED_STAGES.index(INJECT_STAGE):]


def _deployed_game(scenario_dir, playground, allowed, what):
    ldir = localimpl.local_dir(scenario_dir, playground)
    st = localimpl.read_state(ldir)
    if st is None:
        raise GmError(f"no game on playground {playground}: run gmctl fit first")
    if st.get("stage") not in allowed:
        raise GmError(f"game {st.get('game_id')} is at stage {st.get('stage')}; {what} needs "
                      f"stage {' or '.join(allowed)}")
    return ldir, localimpl.read_implementation(ldir)


def _verdict(returncode, labels):
    return labels.get(returncode, "error")


def _exit_code(verdicts, bad):
    """2 when any errored, else 1 when any is `bad`, else 0."""
    if "error" in verdicts:
        return ERROR
    return RED if bad in verdicts else GREEN


# --- validate ------------------------------------------------------------------

@dataclass
class NodeValidation:
    node: str
    verdict: str                    # green | red | error
    lines: list = field(default_factory=list)


@dataclass
class ValidateResult:
    game_id: str
    nodes: list = field(default_factory=list)

    @property
    def exit_code(self):
        return _exit_code([n.verdict for n in self.nodes], "red")

    def text(self):
        out = []
        for node in self.nodes:
            out.append(f"{node.node}:")
            out += [f"  {line}" for line in node.lines]
        out.append(f"Validators of game {self.game_id}: "
                   + ", ".join(f"{n.node} {n.verdict}" for n in self.nodes) + ".")
        return "\n".join(out)


def validator_of(brick):
    """The brick's `extra.validator` as (path, run_as); GmError if it has none."""
    spec = (brick.data.get("extra") or {}).get("validator")
    if not isinstance(spec, dict) or not spec.get("path") or not spec.get("run_as"):
        raise GmError(f"brick {brick.id} {brick.version} declares no extra.validator "
                      "{path, run_as}")
    return str(spec["path"]), str(spec["run_as"])


def validate(scenario_dir, playground, docker=None):
    """`gmctl validate`; returns a ValidateResult (its `exit_code` is the
    command's). Raises GmError on a refusal (nothing run)."""
    ldir, impl = _deployed_game(scenario_dir, playground, state.DEPLOYED_STAGES, "validate")
    scenario = localimpl.load_game_scenario(scenario_dir, ldir)
    docker = docker or for_local_dir(ldir)
    result = ValidateResult(impl["game_id"])
    labels = {GREEN: "green", RED: "red"}
    for node in scenario.nodes:
        name = node["name"]
        try:
            path, run_as = validator_of(scenario.bricks[name])
            run = exec_node(ldir, name, run_as, stdin=f"exec {shlex.quote(path)}\n",
                            docker=docker)
        except GmError as exc:
            result.nodes.append(NodeValidation(name, "error", [f"ERROR: the validator could "
                                                               f"not be started: {exc}"]))
            continue
        lines = output_lines(run)
        verdict = _verdict(run.returncode, labels)
        if verdict == "error":
            lines.append(f"(validator exit status {run.returncode})")
        result.nodes.append(NodeValidation(name, verdict, lines))
    return result


# --- check ---------------------------------------------------------------------

@dataclass
class CheckLine:
    instance: str
    fault_id: str
    verdict: str                    # fixed | present | too-soon | error
    reason: str                     # too-soon: the free text after remaining=<N>
    returncode: int = None          # the script's exit; None when it could not start
    remaining: int = None           # too-soon only: seconds of the window left, or to the
                                    # job's next run for a check judging runs or triggers
    since: str = None               # a check judging runs or triggers: its CHECK_SINCE

    def text(self):
        if self.verdict == "too-soon":
            if self.since is not None:
                head = (f"{self.instance} {self.fault_id}: too-soon — the job's next run is in "
                        f"{self.remaining} s ({aging.duration_text(self.remaining)}), judged "
                        f"since {self.since}")
            else:
                head = f"{self.instance} {self.fault_id}: too-soon — {self.remaining} s of " \
                       "the window remain"
            return f"{head}: {self.reason}" if self.reason else head
        return f"{self.instance} {self.fault_id}: {self.verdict} — {self.reason}"


@dataclass
class CheckResult:
    game_id: str
    lines: list = field(default_factory=list)

    @property
    def exit_code(self):
        """2 when any errored, else 1 when any is present, else 3 when any
        is too soon, else 0 (W2 item 9: a definite answer outranks an
        undetermined one). A run with no line but `not applicable` judged
        nothing: 2 (v1.4.1 capture W2 §3.4)."""
        verdicts = [line.verdict for line in self.lines]
        if verdicts and all(v == "not applicable" for v in verdicts):
            return ERROR
        if any(v in AS_ERROR for v in verdicts):
            return ERROR
        if any(v in AS_PRESENT for v in verdicts):
            return RED
        return TOO_SOON if "too-soon" in verdicts else GREEN

    def text(self):
        if not self.lines:
            return f"Game {self.game_id}: no fault instance or change to check."
        return "\n".join(line.text() for line in self.lines)


def answer_instance(scenario, iid):
    """The answer key's entry for instance `iid` ({} when none)."""
    entries = (scenario.answer_key or {}).get("instances") or []
    return next((e for e in entries if isinstance(e, dict) and e.get("instance") == iid), {})


def answer_entry(scenario, iid):
    """The answer key's `sealed_check` for instance `iid` ({} when none)."""
    return answer_instance(scenario, iid).get("sealed_check") or {}


def judges_of(scenario, iid):
    """runs or triggers when the instance's check judges a purpose's runs or
    triggers (its answer-key entry's `judges`, W1 item 2), else None."""
    judges = answer_entry(scenario, iid).get("judges")
    return judges if judges in model.JUDGES else None


def judged_moment(st, iid, judges, since=None):
    """The instant a check judging runs or triggers judges from (master
    spec 12.1; spec D217): the first hand-over, from the state; before it,
    the instance's planting moment; raised to `since` (`--since`, an aware
    datetime) when that is later. The check raises it again to the runner's
    last reload. GmError, nothing run, for an instance not planted yet."""
    moment = aging.handover_instant(st)
    if moment is None:
        planting = ((st or {}).get("plantings") or {}).get(iid) or {}
        moment = aging.parse_instant(planting.get("planted_at"))
        if moment is None:
            raise GmError(f"fault instance {iid} is not planted yet: its sealed check judges "
                          f"{judges} since its planting before the hand-over (master spec "
                          "12.1); check it once planted (gmctl status), or leave it out "
                          "with --instance")
    return max(moment, since) if since is not None else moment


def check_env(scenario, fault, instance, judged=None):
    """The check's environment: the instance's `FAULT_*` variables, and for
    a behavioural check (the answer key's entry has them) its `window` in
    seconds as `CHECK_WINDOW_SECONDS` and its `threshold` as written as
    `CHECK_THRESHOLD` (W1 item 4, spec D165). For a check judging runs or
    triggers (v0.4 W1 item 2), its `threshold` likewise and `judged`, the
    judged moment, as `CHECK_SINCE` (`YYYY-MM-DDTHH:MM:SSZ`, W1-y)."""
    env = fault_env(fault, instance)
    sealed = answer_entry(scenario, instance.get("id"))
    if sealed.get("window") is not None:
        try:
            env["CHECK_WINDOW_SECONDS"] = str(model.parse_duration(sealed["window"]))
        except ValueError as exc:
            raise GmError(f"fault instance {instance.get('id')}: gm/answer-key.yaml "
                          f"sealed_check.window: {exc}") from None
    if sealed.get("threshold") is not None:
        env["CHECK_THRESHOLD"] = str(sealed["threshold"])
    if judges_of(scenario, instance.get("id")) is not None:
        if judged is None:
            raise GmError(f"fault instance {instance.get('id')}: its sealed check judges "
                          f"{sealed['judges']} and needs its judged moment")
        env["CHECK_SINCE"] = aging.iso(judged)
    return env


def check_plan(scenario, impl, instances=None, st=None, since=None):
    """[(instance, fault, node, run_as, env, script text)], in
    `fault_instances` order, every instance or those listed in `instances`;
    a check judging runs or triggers gets its judged moment from the state
    `st`, raised to `since` (`--since`). Refuses (GmError) before anything
    runs, `--since` among the refusals when no instance run judges runs or
    triggers."""
    pairs = fault_instances(scenario, impl)
    if instances is not None:
        known = {inst["id"] for inst, _ in pairs}
        out = [iid for iid in instances if iid in localimpl.left_out(impl)]
        if out:
            raise GmError(f"fault instance {', '.join(out)} left out of this game by the test "
                          "harness: not planted, not checked")
        unknown = [iid for iid in instances if iid not in known]
        if unknown:
            raise GmError(f"not a fault instance of the scenario: {', '.join(unknown)}")
        pairs = [(inst, fault) for inst, fault in pairs if inst["id"] in instances]
    if since is not None and not any(judges_of(scenario, inst["id"]) for inst, _ in pairs):
        raise GmError(f"--since {aging.iso(since)}: no fault instance checked judges runs or "
                      f"triggers ({', '.join(inst['id'] for inst, _ in pairs) or 'none'}); "
                      "--since raises only their judged moment")
    plan = []
    rules = None
    for inst, fault in pairs:
        sealed = fault.data.get("sealed_check") or {}
        node = check_node(inst, fault, impl, node_of(inst, impl))
        judges = judges_of(scenario, inst["id"])
        judged = judged_moment(st, inst["id"], judges, since) if judges else None
        env = check_env(scenario, fault, inst, judged)
        try:
            text = (fault.dir / str(sealed.get("script"))).read_text(encoding="utf-8")
        except OSError as exc:
            raise GmError(f"fault {fault.id}: sealed check {sealed.get('script')}: cannot be "
                          f"read: {exc.strerror}") from None
        if governance.uses_governance(text):
            if not isinstance(scenario.data.get("governance"), dict):
                raise GmError(f"fault {fault.id}: sealed check {sealed.get('script')} calls "
                              f"{governance.CALL}, but scenario {scenario.id} has no "
                              "governance: to judge against (master spec 11.6)")
            rules = rules or governance.env_value(scenario)
            env[governance.ENV] = rules
            text = governance.check_text(text)
        plan.append((inst["id"], fault, node, sealed.get("run_as") or DEFAULT_RUN_AS, env,
                     text))
    return plan


def check_node(inst, fault, impl, node):
    """The node an instance's sealed check runs on: its own `node`, or the
    one its `sealed_check.on` parameter names (capture W3 §10.6, spec D715),
    refused unless the game has it."""
    on = model.script_on(fault.data.get("sealed_check") or {})
    if on is None:
        return node
    target = model.check_node(inst, fault)
    if target not in impl["nodes"]:
        raise GmError(f"fault instance {inst.get('id')} ({fault.id}): its sealed check runs on "
                      f"parameter {on}'s node {target!r}, which is not a node of game "
                      f"{impl['game_id']}")
    return target


# --- a provider fault's figures (capture W3 §10.1 to §10.3) -----------------------

def _utc_iso(text):
    """An event's or an hour's game time (ISO 8601 with its offset) as
    `YYYY-MM-DDTHH:MM:SSZ`."""
    return aging.iso(datetime.datetime.fromisoformat(str(text)))


def _figure(value):
    """A usage figure as the file writes it (JSON)."""
    return json.dumps(value)


def ladder_value():
    """`CHECK_LADDER`: `<name>:<cpu>:<memory MiB>` per type, in ladder order."""
    return " ".join(f"{t.name}:{t.cpu:g}:{t.memory_mib}" for t in fogbank.ladder().values())


def counted_hours(usage, server, stype, since):
    """§10.2's counted hours: the server's records whose type is `stype`,
    with both peaks, ending after `since` (an aware datetime; every one
    when None)."""
    out = []
    for record in usage:
        if record.get(provider.SUBJECT) != server or record.get("type") != stype:
            continue
        if record.get("cpu_peak") is None or record.get("memory_peak") is None:
            continue
        try:
            end = datetime.datetime.fromisoformat(str(record.get("hour"))) \
                + datetime.timedelta(hours=1)
        except ValueError:
            continue
        if since is None or end > since:
            out.append(record)
    return out


def next_hour_seconds(impl, now):
    """`CHECK_USE_NEXT_SECONDS`: real seconds to the current game hour's
    end, plus a sample period (the provider writes a closed hour at its next
    sample); at least 1."""
    game = provider.game_now(impl, now)
    end = provider.hour_of(game) + datetime.timedelta(hours=1)
    return max(1, math.ceil((end - game).total_seconds()) + provider.SAMPLE_PERIOD)


def provider_figures(scenario, impl, ldir, inst, docker, now):
    """§10.2's variables for a provider fault instance, read on the GM side
    from its node's label and the current events and usage files. GmError
    (the instance's error, nothing run) when the label cannot be read or is
    not the type of the server's last event carrying one."""
    server = inst.get("node")
    service = impl["nodes"][server]["service"]
    status = "gmctl provider status shows the server's type and its last change"
    try:
        stype = provider.service_type(docker, service)
    except GmError as exc:
        raise GmError(f"the type label of server {server} cannot be read ({exc}); {status}") \
            from None
    if not stype:
        raise GmError(f"the type label of server {server} cannot be read (service {service} "
                      f"has no {render.TYPE_LABEL}); {status}")
    changes = [e for e in requests.read_events(Path(ldir) / provider.EVENTS_FILE)
               if e.get(provider.SUBJECT) == server and e.get("type")]
    since = None
    if changes:
        last = changes[-1]
        if last["type"] != stype:
            raise GmError(f"server {server}'s label says {stype}, but its last change in "
                          f"{provider.EVENTS_FILE} (seq {last.get('seq')}) says {last['type']}; "
                          f"{status}")
        since = datetime.datetime.fromisoformat(str(last["at"]))
    hours = counted_hours(requests.read_events(Path(ldir) / provider.USAGE_FILE), server,
                          stype, since)
    env = {"CHECK_SERVER_TYPE": stype,
           "CHECK_SERVER_TYPE_SINCE": aging.iso(since) if since is not None else "",
           "CHECK_LADDER": ladder_value(),
           "CHECK_USE_HOURS": str(len(hours)),
           "CHECK_USE_CPU_PEAK": _figure(max(h["cpu_peak"] for h in hours)) if hours else "",
           "CHECK_USE_MEMORY_PEAK": _figure(max(h["memory_peak"] for h in hours))
           if hours else "",
           "CHECK_USE_OOM_KILLS": str(sum(int(h.get("oom_kills") or 0) for h in hours)),
           "CHECK_USE_NEXT_SECONDS": str(next_hour_seconds(impl, now))}
    types = answer_instance(scenario, inst.get("id")).get("expected_types")
    if isinstance(types, list) and types:
        env["CHECK_EXPECTED_TYPES"] = " ".join(str(t) for t in types)
    return env


def provider_env(scenario, impl, ldir, inst, env, docker, now):
    """The check's environment with §10.2's figures; a check judging runs
    has its CHECK_SINCE raised to CHECK_SERVER_TYPE_SINCE when that is later
    (§10.4: a run before the resize never counts)."""
    figures = provider_figures(scenario, impl, ldir, inst, docker, now)
    out = dict(env, **figures)
    if out.get("CHECK_SINCE") and figures["CHECK_SERVER_TYPE_SINCE"]:
        out["CHECK_SINCE"] = max(out["CHECK_SINCE"], figures["CHECK_SERVER_TYPE_SINCE"])
    return out


def read_check(iid, fault_id, returncode, lines, since=None):
    """One run's CheckLine: exit 0 fixed, 1 present, 3 with a first line
    `remaining=<N>[ <free text>]` (N >= 1) too soon, anything else an error
    (W2 item 9). `since`: the CHECK_SINCE a check judging runs or triggers
    was given; its N is then the seconds to the job's next run (12.2)."""
    first = lines[0] if lines else None
    if returncode == TOO_SOON:
        m = _REMAINING_RE.match(first or "")
        if m and int(m.group(1)) >= 1:
            return CheckLine(iid, fault_id, "too-soon", (m.group(2) or "").strip(),
                             returncode, int(m.group(1)), since)
        said = f": {first}" if first else ", no output"
        return CheckLine(iid, fault_id, "error",
                         f"exit status 3 (too soon) without a first line remaining=<N> "
                         f"(N seconds, at least 1){said}", returncode)
    verdict = _verdict(returncode, {FIXED: "fixed", PRESENT: "present"})
    reason = first or "no output"
    if verdict == "error" and first is None:
        reason = f"exit status {returncode}, no output"
    return CheckLine(iid, fault_id, verdict, reason, returncode)


def read_rights_nodes(scenario, impl):
    """The nodes whose `gm_check` gets its read rights at a check (spec
    D813): every database node of the game, no standby, engine below 14,
    topology order."""
    return [n["name"] for n in scenario.nodes
            if n.get("role") == DATABASE_ROLE and not localimpl.standby_of(n)
            and n["name"] in impl["nodes"]
            and engine_below(scenario, impl, n["name"], READ_ALL_DATA_ENGINE)]


def give_read_rights(ldir, scenario, impl, docker, err=None):
    """`read_rights_nodes`' grants, one by one; a node where it fails gets
    one line on `err` (standard error), the others still run."""
    err = err or (lambda line: print(line, file=sys.stderr))
    for node in read_rights_nodes(scenario, impl):
        try:
            result = give_node_read_rights(ldir, node, docker)
        except GmError as exc:
            err(f"{node}: {CHECK_ROLE}'s read rights (below {READ_ALL_DATA_ENGINE}) not given: "
                f"{exc}")
            continue
        if not result.ok:
            err(f"{node}: {CHECK_ROLE}'s read rights (below {READ_ALL_DATA_ENGINE}) not given: "
                f"check-psql exit {result.returncode}: {psql_error_line(result)}")


def check(scenario_dir, playground, docker=None, instances=None, since=None, now=None,
          changes=None, reference=None, read_log=None, err=None):
    """`gmctl check`; returns a CheckResult (its `exit_code` is the
    command's). `instances`: the instance ids to run (in `fault_instances`
    order whatever their order here), `changes`: the change ids
    (`--change`); with neither, every instance and change; with one, that
    selection alone; with both, both. `since`: `--since`, a UTC instant
    raising the judged moment of the checks judging runs or triggers
    (master spec 12.1); refused in the future. `reference` and `read_log`:
    `changes.run`'s, for the tests; `err`, where a failed read-rights grant
    is told (default standard error). Raises GmError on a refusal (nothing
    run)."""
    ldir, impl = _deployed_game(scenario_dir, playground, CHECK_STAGES, "check")
    run_instances = instances is not None or changes is None
    run_changes = changes is not None or instances is None
    if since is not None and not run_instances:
        raise GmError("--since raises the judged moment of fault instances' checks; "
                      "--change alone runs none")
    if since is not None:
        try:
            since = aging.parse_instant(since)
        except GmError as exc:
            raise GmError(f"--since: {exc}") from None
        if since > (now or aging.now_utc()):
            raise GmError(f"--since {aging.iso(since)} is in the future: give the time the "
                          "players' report dates their fix at")
    scenario = localimpl.load_game_scenario(scenario_dir, ldir)
    st = localimpl.read_state(ldir)
    plan = check_plan(scenario, impl, instances, st, since) if run_instances else []
    planned = change_checks.plan(scenario, impl, changes) if run_changes else []
    docker = docker or for_local_dir(ldir)
    give_read_rights(ldir, scenario, impl, docker, err)
    result = CheckResult(impl["game_id"])
    insts = {inst["id"]: inst for inst, _ in fault_instances(scenario, impl)}
    for iid, fault, node, run_as, env, text in plan:
        if model.is_provider_fault(fault.data):
            try:
                env = provider_env(scenario, impl, ldir, insts[iid], env, docker,
                                   now or aging.now_utc())
            except GmError as exc:
                result.lines.append(CheckLine(iid, fault.id, "error", str(exc)))
                continue
        try:
            run = exec_node(ldir, node, run_as, stdin=text, env=env, docker=docker)
        except GmError as exc:
            result.lines.append(CheckLine(iid, fault.id, "error",
                                          f"the check could not be started: {exc}"))
            continue
        result.lines.append(read_check(iid, fault.id, run.returncode, output_lines(run),
                                       env.get("CHECK_SINCE")))
    if planned:
        result.lines += change_checks.run(scenario_dir, playground, scenario, impl, ldir, st,
                                          docker, planned, now or aging.now_utc(),
                                          reference=reference, read_log=read_log)
    return result
