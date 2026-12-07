"""`gmctl restart --confirmation "<the player's words>"`: the whole-game
restart (v0.3 master spec 12, 13; access model 3, 5 "Game control", 9;
spec D126, D136, D163, D176, D182).

Refused, nothing touched, without the confirmation (or a blank one), and
before hand-over: it needs `handed-over`, `final-answer` or
`feedback-given`, or `failed` after a failed restart, so the GM can retry
it (the game had been handed over, and the snapshot is still there).

The rebuild, in order:

1. Checks before anything is touched: the scenario unchanged since `fit`
   (render's check), the swarm, every placed host (deploy's), every image
   on the manager, every secret file of the game in `secrets/`, the
   snapshot's copies on their hosts when it was taken, and the overlay's
   subnet re-checked as `deploy` does with the outgoing game's network
   left out by name (Swarm removes it asynchronously; the new game keeps
   the subnet, D182), against the range in force: `--overlay-range` for
   this run, else the playground's (capture W3-b, D183); a recorded subnet
   outside it is picked again from it.
2. The restart recorded in `state.yaml` `restarts` with the player's
   words, `status: started`, before anything else.
3. The old game's host timers and every object carrying its labels
   removed, the snapshot's copies left (`teardown.remove_game_objects`
   without `snapshot_ids`).
4. A new game id: `implementation.yaml` rebuilt for it (same hosts, the
   snapshot's verdict and the overlay's subnet kept), `state.yaml` carried
   over under it (its stage kept, its timers cleared: the old units are
   gone), then rendered with the planned hand-over, the shift and the
   customer's zone kept and a new seed in every scheduler's
   `schedule.yaml`, which is not on a volume (D163).
5. Deployed as `deploy` does, with no new credential: every secret file
   is kept, so the new `<new id>_<name>` Swarm objects carry the same
   values (master spec 12).
6. From the snapshot: before the stack, each copied volume created on its
   node's host under the new id, labelled as Swarm labels a stack's
   volume, and filled from its copy by a helper container (`--rm`,
   `--pull never`, no network, labelled `dbagm.game=<new id>`, the node's
   own image); each standby's restored data volume (its `pg_basebackup`
   copy) given `standby.signal` (postgres, 0600) by a helper of the same
   kind, so it never runs as a primary (v0.5 capture W2-g item 2; spec
   D397); once healthy, on each primary the slots the snapshot recorded
   re-created (physical, reserving WAL at once, inactive), then each
   standby, in topology order, cloned again from its restored primary as
   `load-data` does (`inject.clone_standby` in restore mode: `replicator`
   set, `clone-standby --restore`, the wait until its sender streams),
   then each scheduler polled until it reads `running` (it resumes from
   its marker, T0 unchanged). The copies carry the check role's `CONNECT`
   with the data (D176). A record without `slots:` re-creates none.
   With no snapshot (it did not fit): `load-data`'s steps, its grants
   included; every state fault's scripts at once, those due at T0 and
   those due during the aging; with scheduler nodes, every load started
   at once under a new T0, every timeline change already past and so
   applied (the planned hand-over is kept). `start-load`'s and `inject
   --at`'s after-hand-over refusals do not apply: the restart calls the
   steps beneath them.
7. The rebuilt game at `handed-over`, its four hours still counting from
   the first hand-over (`aging.handover_instant`); the restart's record
   `completed`; the snapshot record and its copies unchanged, for a
   second restart and for teardown.

v1.1 (master spec 6.9, 6.11; capture W2 §5.2): in a game with Fogbank
servers, the old game's provider unit is removed with its timers, the
events file renamed aside (the new game's first event is `seq` 1, so the
bill is recomputed), and every server rendered at the scenario's type
and parameter set, the players' changes lost like the rest; the new
game's unit is written and enabled as the setup step's last act and
started once the game is `handed-over`. Each server, at zero replicas in
the stack, is started with swap 0 right after the stack's deployment
(`provider.start_servers`; spec D718, D724), and an engine below API 1.52
refuses the restart before anything is done (interfaces §11.3).

v1.2 (capture W2 §10.1; spec D771): in a game that runs the panel's loop
(`panel.needs_loop`), the old game's panel unit is removed the same way,
its press log renamed aside (`panel.rotate_events`: the new game's
scheduled deliveries are due again), and the new game's unit written,
enabled and started as the provider's.

A failure from step 3 on tears down what the restart deployed, records
`failed` (failure stage `handed-over`) and the restart's record `failed`
with its reason; the snapshot stays.

Recorded in `state.yaml` (master spec 12 "Record"; access model 9):

    restarts:
      - from_game: <old id>
        to_game: <new id>
        at: <instant it began>
        from_snapshot: true | false
        confirmation: <the player's words>
        status: started | completed | failed
        finished_at: <instant>          # completed
        previous_t0: <instant>          # with no snapshot, in a game that ages
        slots: [{node, name}]           # from the snapshot (v0.5): re-created
        standbys: [{node, primary, slot}]   # from the snapshot (v0.5): cloned again
        reason: <the failure>           # failed
"""

import time
from dataclasses import dataclass, field
from pathlib import Path

from . import aging, deploy, inject, localimpl, render, snapshot, state, teardown
from .docker import for_local_dir
from .execnode import exec_node
from .model import GmError

HANDED_OVER = aging.HANDED_OVER
FROM_STAGES = aging.AFTER_HANDOVER          # handed-over, final-answer, feedback-given
STARTED, COMPLETED, FAILED = "started", "completed", "failed"
RESTORE_MOUNT = "/volume"
STANDBY_SIGNAL = "standby.signal"           # a standby's data directory (capture W2-g item 2)
PG_OWNER = "postgres"
BY_RESTART = "restart"
CONFIRMATION_HINT = '--confirmation "<the player\'s words>"'

# A scheduler restored from the snapshot resumes from its marker: its
# status file reads `running` once it does (W1-y), within RUNNING_WITHIN s.
RESUME_SCRIPT = f"""line=
i=0
while [ "$i" -lt {aging.RUNNING_WITHIN} ]; do
    line=$(cat {aging.SCHEDULER_STATUS} 2>/dev/null || true)
    case "$line" in
        "running "*) printf '%s\\n' "$line"; exit 0 ;;
    esac
    sleep 1
    i=$((i + 1))
done
echo "status did not read running within {aging.RUNNING_WITHIN} s (last: ${{line:-none}})"
exit 1
"""


# --- Refusals -----------------------------------------------------------------

def confirmation_text(confirmation):
    """The player's words, whitespace collapsed to one line; GmError when
    none is given (master spec 12: refused without it)."""
    text = " ".join(str(confirmation or "").split())
    if not text:
        raise GmError("restart refused: no confirmation. A restart runs only once a player has "
                      "confirmed it in so many words, recorded with " + CONFIRMATION_HINT
                      + "; nothing done")
    return text


def retrying(st):
    """A failed game whose failure is a restart's: the GM may run it again."""
    restarts = st.get("restarts") or []
    return (st.get("stage") == localimpl.FAILED
            and (st.get("failure") or {}).get("stage") == HANDED_OVER
            and bool(restarts) and restarts[-1].get("status") == FAILED)


def refusal(st):
    """Why `restart` is refused at the game's stage; None when it may run."""
    gid, stage = st.get("game_id"), st.get("stage")
    if stage == localimpl.TORN_DOWN or localimpl.teardown_record(st):
        return f"game {gid} is torn down: there is nothing to restart"
    if stage in FROM_STAGES or retrying(st):
        return None
    return (f"game {gid} is at stage {stage}: a restart rebuilds a handed-over game, so it "
            f"needs stage {', '.join(FROM_STAGES[:-1])} or {FROM_STAGES[-1]} (or failed after "
            "a failed restart)")


def snapshot_record(st):
    """`(record, from the snapshot)`; GmError when the hand-over snapshot
    is neither taken nor recorded as not fitting (D172 makes it a
    condition of the hand-over)."""
    record = st.get("snapshot") or {}
    if record.get("status") not in snapshot.READY:
        raise GmError(f"restart refused: game {st.get('game_id')}'s hand-over snapshot is "
                      f"{record.get('status') or 'not recorded'}, neither taken nor recorded as "
                      "not fitting; nothing done")
    return record, record["status"] == snapshot.TAKEN


def check_secret_files(scenario_dir, impl):
    """Every secret file of the game is kept by a restart: each must be there."""
    missing = [sec["file"] for sec in impl.get("secrets") or []
               if not (Path(scenario_dir) / sec["file"]).is_file()]
    if missing:
        raise GmError(f"restart refused: the game's secret file(s) {', '.join(missing)} are "
                      "missing: a restart keeps every secret's value; nothing done")


def check_snapshot_hosts(impl, record):
    """Each copy is restored on its node's host, the one it was taken on."""
    wrong = [f"{v['copy']} on {v.get('host')}, node {v['node']} on "
             f"{(impl['nodes'].get(v['node']) or {}).get('host')}"
             for v in record.get("volumes") or []
             if v["node"] not in impl["nodes"]
             or (impl["nodes"][v["node"]].get("host") or None) != (v.get("host") or None)]
    if wrong:
        raise GmError("restart refused: the snapshot's copies are not on their nodes' hosts: "
                      + "; ".join(wrong) + "; nothing done")


# --- The rebuild ----------------------------------------------------------------

def new_implementation(scenario, playground, old, game_id, subnet):
    """`implementation.yaml` for the new game id: each node on its host,
    `snapshot_fit`, the overlay's subnet, the servers' reservation ratio
    (v1.1 capture W2 §2) and the game's request limits (master spec 8.7)
    kept; its timeline added by the restart's render."""
    hosts = {name: node.get("host") for name, node in old["nodes"].items()}
    impl = localimpl.build_implementation(scenario, playground, game_id, localimpl.now_iso(),
                                          hosts, old.get("snapshot_fit"),
                                          localimpl.reservation_ratio(old),
                                          localimpl.request_limits(old))
    if subnet:
        impl[localimpl.OVERLAY] = {"subnet": subnet}
    if old.get(localimpl.TEST_OVERRIDE):
        impl[localimpl.TEST_OVERRIDE] = old[localimpl.TEST_OVERRIDE]
    return impl


# A fake game's timeline keys a restart keeps (v0.6 capture W3 item 7): from
# the snapshot all of them, the same fake game; with no history all but the
# virtual T0, so the rebuild runs on the real clock (no fill, no import) while
# the refused instances stay out and the story keeps its line (the anchor's).
FAKE_KEYS = ("virtual_t0", "anchor", "tail", "refused")
NO_HISTORY_FAKE_KEYS = ("anchor", "tail", "refused")


def new_timeline(scenario, old, from_snapshot=True):
    """The restart's timeline: the planned hand-over, the shift and the
    customer's zone kept, a new seed (capture W2 item 1; D136, D163); a
    fake game's keys kept (FAKE_KEYS, NO_HISTORY_FAKE_KEYS)."""
    previous = old.get(localimpl.TIMELINE) or {}
    planned = aging.parse_instant(previous.get("planned_handover"))
    timeline = render.build_timeline(scenario, planned, None, aging.iso(aging.now_utc()),
                                     left_out=localimpl.left_out(old))
    if timeline is not None and localimpl.is_fake(old):
        keys = FAKE_KEYS if from_snapshot else NO_HISTORY_FAKE_KEYS
        timeline.update({k: previous[k] for k in keys if k in previous})
    return timeline


def carry_state(st, game_id):
    """`state` (a dict) carried over to the new game id: its stage, history
    and records kept, every timer cleared (the old game's units are gone).
    A retry after a failed restart is back at the stage it had reached,
    with no history entry (the restart's close writes one), so the steps
    that run in the nodes find a deployed stage."""
    st["game_id"] = game_id
    if st.get("stage") == localimpl.FAILED:
        st["stage"] = localimpl.effective_stage(st)
        st["failure"] = None
    early = st.get("early_check")
    if early and early.get("timer"):
        early["timer"] = None
    imported = st.get(aging.HISTORY_IMPORT)
    if imported and imported.get("timer"):
        imported["timer"] = None
    for planting in (st.get("plantings") or {}).values():
        if planting and planting.get("timer"):
            planting["timer"] = None
    return st


def switch_game(ldir, impl, game_id):
    """The local implementation now holds the new game: implementation.yaml
    first, then state.yaml under the state lock."""
    localimpl.write_implementation(ldir, impl)
    localimpl.update_state(ldir, lambda st: carry_state(st, game_id) and None)


def place(docker, impl):
    """The Docker's map from each node's service to its host, for the new names."""
    placement = getattr(docker, "placement", None)
    if placement is not None:
        placement.update({node["service"]: node.get("host")
                          for node in impl["nodes"].values() if node.get("host")})


def volume_name(impl, node, volume):
    """The new game's name of `node`'s volume `volume`."""
    return f"{impl['game_id']}_{node}_{volume}"


def restore_args(impl, node, volume, copy):
    """The helper container filling a fresh volume from its copy."""
    gid = impl["game_id"]
    return ["run", "--rm", "--pull", "never", "--network", "none", "--user", "0:0",
            "--label", f"{localimpl.LABEL_GAME}={gid}",
            "-v", f"{copy}:{snapshot.COPY_MOUNT}:ro",
            "-v", f"{volume_name(impl, node, volume)}:{RESTORE_MOUNT}",
            "--entrypoint", "tar", impl["nodes"][node]["image"],
            "--extract", f"--file={snapshot.COPY_MOUNT}/{snapshot.TAR_NAME}",
            "--numeric-owner", "--same-permissions", f"--directory={RESTORE_MOUNT}"]


def restore_volumes(docker, impl, record):
    """Every copied volume created fresh on its node's host under the new
    id, labelled as Swarm labels the stack's volumes (Swarm uses a volume
    of the name it would create), and filled from its copy. Returns the
    names restored."""
    gid = impl["game_id"]
    restored = []
    for vol in record.get("volumes") or []:
        node, volume = vol["node"], vol["volume"]
        host = docker.on_host(impl["nodes"][node].get("host"))
        name = volume_name(impl, node, volume)
        host.run(["volume", "create", "--label", f"{localimpl.LABEL_NAMESPACE}={gid}",
                  "--label", f"{localimpl.LABEL_GAME}={gid}", name])
        proc = host.run(restore_args(impl, node, volume, vol["copy"]), check=False)
        if proc.returncode != 0:
            detail = " ".join((proc.stderr or "").split()) or f"exit status {proc.returncode}"
            raise GmError(f"restoring {node} {volume} from {vol['copy']}: {detail}")
        restored.append(name)
    return restored


def data_volume(record, node):
    """The volume of `node` the snapshot copied with `pg_basebackup`: its
    data directory; None when the record holds no such copy."""
    return next((v["volume"] for v in record.get("volumes") or []
                 if v["node"] == node and v.get("method") == snapshot.PG_BASEBACKUP), None)


def standby_signal_args(impl, node, volume):
    """The helper container writing `standby.signal`, postgres 0600, into
    the restored data volume `volume` of the standby `node`."""
    gid = impl["game_id"]
    return ["run", "--rm", "--pull", "never", "--network", "none", "--user", "0:0",
            "--label", f"{localimpl.LABEL_GAME}={gid}",
            "-v", f"{volume_name(impl, node, volume)}:{RESTORE_MOUNT}",
            "--entrypoint", "install", impl["nodes"][node]["image"],
            "-o", PG_OWNER, "-g", PG_OWNER, "-m", "0600", "/dev/null",
            f"{RESTORE_MOUNT}/{STANDBY_SIGNAL}"]


def hold_standbys(docker, scenario, impl, record):
    """Each standby's restored data volume given `standby.signal` before
    the stack starts (capture W2-g item 2a). Returns the standbys, in
    topology order; GmError for one whose data volume the snapshot holds
    no copy of, or whose signal cannot be written."""
    held = []
    for standby, _, _ in inject.standby_plan(scenario, impl):
        volume = data_volume(record, standby)
        if volume is None:
            raise GmError(f"the standby {standby}: the snapshot holds no pg_basebackup copy of "
                          "its data volume")
        host = docker.on_host(impl["nodes"][standby].get("host"))
        proc = host.run(standby_signal_args(impl, standby, volume), check=False)
        if proc.returncode != 0:
            detail = " ".join((proc.stderr or "").split()) or f"exit status {proc.returncode}"
            raise GmError(f"writing {STANDBY_SIGNAL} into the standby {standby}'s restored "
                          f"{volume}: {detail}")
        held.append(standby)
    return held


def slots_sql(names):
    """The recorded slots `names` re-created on their primary: physical,
    reserving WAL at once, inactive; one that exists already left."""
    values = ", ".join(f"({inject.quote_literal(n)})" for n in names)
    return (f"{inject.QUIET_SQL}\n"
            "SELECT pg_catalog.pg_create_physical_replication_slot(v.name, true) "
            f"FROM (VALUES {values}) AS v(name) WHERE NOT EXISTS (SELECT 1 FROM "
            "pg_catalog.pg_replication_slots s WHERE s.slot_name = v.name);\n")


def recreate_slots(ldir, record, docker, out=print):
    """On each primary, the slots the snapshot recorded (`slots:`; none
    when the record has no such key) re-created, in the record's order
    (capture W2-g item 2b). Returns `[{node, name}]`; GmError naming the
    first primary where it fails."""
    by_node = {}
    for slot in record.get("slots") or []:
        by_node.setdefault(slot["node"], []).append(slot["name"])
    made = []
    for node, names in by_node.items():
        run = exec_node(ldir, node, inject.DATA_USER, stdin=slots_sql(names),
                        docker=docker, argv=inject.PSQL_ARGV)
        inject._print_run(out, f"{node} replication slot(s) {', '.join(names)} re-created "
                               f"(psql as {inject.DATA_USER})", run)
        if not run.ok:
            raise GmError(f"re-creating the replication slot(s) {', '.join(names)} on {node}: "
                          f"psql exit {run.returncode}: {inject.psql_error_line(run)}")
        made += [{"node": node, "name": name} for name in names]
    return made


def clone_standbys(ldir, scenario, impl, docker, result, out=print):
    """Each standby, in topology order, cloned again from its restored
    primary as `load-data` does, in restore mode (capture W2-g item 2c),
    into `result.standbys`; GmError at the first that fails."""
    for standby, primary, slot in inject.standby_plan(scenario, impl):
        inject.clone_standby(ldir, standby, primary, slot, docker, result, out=out,
                             restore=True)


def resume_schedulers(ldir, impl, docker):
    """Each scheduler, restored with its marker, reads `running`. Returns
    `{node: running line}`; GmError naming those that do not."""
    running, failed = {}, []
    for node in aging.scheduler_nodes(impl):
        run = exec_node(ldir, node, "root", stdin=RESUME_SCRIPT,
                        timeout=aging.START_TIMEOUT, docker=docker)
        if run.ok:
            running[node] = aging.first_line(run)
        else:
            failed.append(f"{node}: {aging.first_line(run)}")
    if failed:
        raise GmError("scheduler(s) restored from the snapshot did not resume: "
                      + "; ".join(failed))
    return running


def plant_everything(ldir, scenario, impl, docker, timeout=None, out=print):
    """Every state fault's scripts, in instance order, whatever its planting
    moment (master spec 12, "Otherwise, no history"). Returns
    `[(instance, script)]` run."""
    ran = []
    for iid, fault, _, run_as, env, scripts in inject.inject_plan(scenario, impl):
        for script, text, node in scripts:     # each on its node (spec D459)
            run = exec_node(ldir, node, run_as, stdin=text, env=env, timeout=timeout,
                            docker=docker)
            inject._print_run(out, f"{iid} {script} ({node}, as {run_as})", run)
            if not run.ok:
                raise GmError(f"planting {iid} ({fault.id}) stopped at {script}: exit "
                              f"{run.returncode}: {inject._first_line(run)}")
            ran.append((iid, script))
    return ran


def start_schedulers(ldir, impl, docker, t0):
    """Every scheduler's marker written with `t0` and its load started
    (`start-load`'s script); `{node: {outcome, running_at}}`; GmError
    naming those that do not start."""
    nodes, failed = {}, []
    for node in aging.scheduler_nodes(impl):
        run = exec_node(ldir, node, "root", stdin=aging.START_SCRIPT, env={"GM_T0": t0},
                        timeout=aging.START_TIMEOUT, docker=docker)
        line = aging.first_line(run)
        if run.ok:
            nodes[node] = {"outcome": "ok",
                           "running_at": line.split(" ", 1)[1] if " " in line else line}
        else:
            failed.append(f"{node}: {line}")
    if failed:
        raise GmError("the load did not start: " + "; ".join(failed))
    return nodes


def restart_plantings(scenario, impl, at):
    """`plantings` after a restart with no snapshot: every instance planted
    at `at` by the restart."""
    timeline = (impl.get(localimpl.TIMELINE) or {}).get("instances") or {}
    out = {}
    for inst, _ in inject.fault_instances(scenario, impl):
        plant_at = inject.plant_at_of(scenario, impl, inst)
        if plant_at == aging.T0:
            out[inst["id"]] = {"plant_at": plant_at, "planted_at": at, "by": BY_RESTART}
        else:
            out[inst["id"]] = {"plant_at": plant_at,
                               "planned_at": (timeline.get(inst["id"]) or {}).get("planned_at"),
                               "timer": None,
                               "attempts": [{"at": at, "by": BY_RESTART, "outcome": "ok"}],
                               "planted_at": at, "by": BY_RESTART}
    return out


# --- gmctl restart --------------------------------------------------------------

@dataclass
class RestartResult:
    from_game: str
    to_game: str
    from_snapshot: bool
    confirmation: str
    at: str
    lines: list = field(default_factory=list)       # the checks' lines
    restored: list = field(default_factory=list)    # volumes filled from the snapshot
    held: list = field(default_factory=list)        # standbys given standby.signal (v0.5)
    slots: list = field(default_factory=list)       # [{node, name}] re-created (v0.5)
    standbys: list = field(default_factory=list)    # [(standby, primary, slot)] cloned (v0.5)
    running: dict = field(default_factory=dict)     # schedulers resumed or started
    t0: str = None                                  # with no snapshot, a game that ages
    planted: list = field(default_factory=list)     # [(instance, script)], no snapshot
    loaded: object = None                           # load-data's steps, no snapshot
    seed: int = None
    provider_unit: str = None                       # v1.1: the new game's provider unit
    events_kept: str = None                         # v1.1: the old events file, renamed
    panel_unit: str = None                          # v1.2: the new game's panel unit
    press_log_kept: str = None                      # v1.2: the old press log, renamed

    def text(self):
        how = "from the hand-over snapshot" if self.from_snapshot else "with no history"
        out = [f"Game {self.from_game} restarted {how} as game {self.to_game} "
               f"(confirmed: \"{self.confirmation}\")."]
        out += [f"  {line}" for line in self.lines]
        out.append(f"  game {self.from_game} removed, its snapshot kept; every secret's value "
                   f"kept under new objects named {self.to_game}_<name>")
        if self.seed is not None:
            out.append(f"  new seed {self.seed} in every scheduler's schedule.yaml")
        if self.from_snapshot:
            out.append(f"  {len(self.restored)} volumes restored from the snapshot")
            out += [f"  {standby}: {STANDBY_SIGNAL} written into its restored data volume "
                    "before the stack started, so it never ran as a primary"
                    for standby in self.held]
            out += [f"  {slot['node']}: replication slot {slot['name']} re-created (physical, "
                    "reserving WAL, inactive)" for slot in self.slots]
            out += [f"  {standby}: cloned again from {primary} (clone-standby --restore), a "
                    f"standby streaming from slot {slot}"
                    for standby, primary, slot in self.standbys]
            out += [f"  {node}: resumed from its marker, {line}"
                    for node, line in self.running.items()]
        else:
            if self.loaded is not None:
                out.append(f"  data loaded: {len(self.loaded.loaded)} node(s); scheduler "
                           f"passwords on {len(self.loaded.passwords)}; check role's CONNECT "
                           f"on {len(self.loaded.grants)}")
            out.append(f"  every fault planted at once: {len(self.planted)} script(s) run")
            if self.t0:
                out.append(f"  load started at once, T0 {self.t0}, every timeline change "
                           "already applied")
        if self.provider_unit:
            out.append(f"  Fogbank servers back at the scenario's types and parameter sets; "
                       f"provider unit {self.provider_unit} started"
                       + (f", the old events kept as {self.events_kept}"
                          if self.events_kept else ""))
        if self.panel_unit:
            out.append(f"  control panel: unit {self.panel_unit} started"
                       + (f", the old press log kept as {self.press_log_kept}"
                          if self.press_log_kept else ""))
        out.append(f"Stage {HANDED_OVER}; the four hours still count from the first hand-over.")
        return "\n".join(out)


def restart(scenario_dir, playground, confirmation, docker=None, systemd=None,
            timeout=deploy.HEALTH_TIMEOUT, out=print, sleep=time.sleep, clock=time.monotonic,
            overlay_range=None):
    """`gmctl restart --confirmation "<words>"`; returns a RestartResult.
    Raises GmError on a refusal (nothing done, nothing recorded) or
    state.SetupFailed on a failure (what it deployed torn down, recorded).
    `overlay_range`: `--overlay-range`, this run's range in place of the
    playground's (capture W3-b, item 2)."""
    ldir = localimpl.local_dir(scenario_dir, playground)
    if overlay_range is not None:
        localimpl.parse_overlay_range(overlay_range)
    st = localimpl.read_state(ldir)
    if st is None:
        raise GmError(f"no game on playground {playground}: run gmctl fit first")
    words = confirmation_text(confirmation)
    why = refusal(st)
    if why:
        raise GmError(f"restart refused: {why}; nothing done")
    impl = localimpl.read_implementation(ldir)
    old = impl["game_id"]
    if st.get("game_id") != old:
        raise GmError(f"state.yaml (game {st.get('game_id')}) and implementation.yaml (game "
                      f"{old}) disagree: nothing done")
    record, from_snapshot = snapshot_record(st)
    scenario = localimpl.load_game_scenario(scenario_dir, ldir)
    render._check_fit(scenario, impl, playground)
    check_secret_files(scenario_dir, impl)
    from . import panel, provider
    servers = provider.has_servers(impl)
    loop = panel.needs_loop(scenario)
    systemd = systemd or aging.Systemd()
    if not systemd.reachable() and (aging.records_timer(st) or servers or loop):
        what = "host timers" if aging.records_timer(st) else \
            "a Fogbank provider unit" if servers else "a panel unit"
        raise GmError(f"restart refused: the user's systemd manager does not answer, and game "
                      f"{old} has {what} to remove; nothing done")
    docker = docker or for_local_dir(ldir)
    floor = provider.engine_floor_refusal(docker, impl)
    if floor:
        raise GmError(f"restart refused: {floor}; nothing done")
    lines = [deploy.ensure_swarm(docker)]
    lines += deploy.check_hosts(docker, impl)
    missing = deploy.missing_images(docker, impl)
    if missing:
        raise GmError(f"restart refused: image(s) not present on {docker.describe()}: "
                      f"{', '.join(missing)}; nothing done")
    if from_snapshot:
        check_snapshot_hosts(impl, record)
        snapshot.check_copies(docker, record)
    chosen = deploy.game_subnet(docker, impl, localimpl.read_playground(ldir), overlay_range,
                                verb="restart")
    subnet = None
    if chosen:
        subnet, line = chosen
        lines.append(line)

    new = localimpl.new_game_id(scenario.id, localimpl.max_game_id_length(scenario))
    while new == old:
        new = localimpl.new_game_id(scenario.id, localimpl.max_game_id_length(scenario))
    began = aging.iso(aging.now_utc())
    entry = {"from_game": old, "to_game": new, "at": began, "from_snapshot": from_snapshot,
             "confirmation": words, "status": STARTED}
    localimpl.update_state(ldir, lambda s: s.setdefault("restarts", []).append(entry))
    result = RestartResult(old, new, from_snapshot, words, began, lines)

    current = [old]

    def undo():
        if servers:
            provider.remove_unit(systemd, current[0])
        if loop:
            panel.remove_unit(systemd, current[0])
        return teardown.remove_game_objects(docker, current[0], sleep=sleep, clock=clock).text()

    try:
        with state.setup_step(ldir, HANDED_OVER, undo=undo):
            if servers:
                provider.remove_unit(systemd, old)
            if loop or panel.unit_installed(systemd, old):
                panel.remove_unit(systemd, old)
            aging.remove_game_timers(systemd, old, st)
            teardown.remove_game_objects(docker, old, sleep=sleep, clock=clock)
            if servers:
                kept = provider.rotate_events(ldir)
                result.events_kept = kept.name if kept else None
            if loop:
                kept = panel.set_aside(ldir)
                result.press_log_kept = kept.name if kept else None
            new_impl = new_implementation(scenario, playground, impl, new, subnet)
            switch_game(ldir, new_impl, new)
            current[0] = new
            place(docker, new_impl)
            timeline = new_timeline(scenario, impl, from_snapshot)
            render.write_rendered(scenario, playground, ldir, new_impl, timeline)
            result.seed = (timeline or {}).get("seed")
            deploy.record_images(ldir, deploy.copy_images(docker, new_impl))
            deploy.create_objects(docker, scenario_dir, new_impl)
            if from_snapshot:
                result.restored = restore_volumes(docker, new_impl, record)
                result.held = hold_standbys(docker, scenario, new_impl, record)
            deploy.stack_deploy(docker, ldir / localimpl.STACK_FILE, new)
            if servers:
                held = localimpl.monitoring_held(new_impl, localimpl.read_restart_record(ldir))
                provider.start_servers(docker, new_impl, held=render.held_nodes(new_impl, held))
            deploy.wait_healthy(docker, new_impl, timeout, sleep=sleep, clock=clock)
            if from_snapshot:
                result.slots = recreate_slots(ldir, record, docker, out=out)
                clone_standbys(ldir, scenario, new_impl, docker, result, out=out)
                result.running = resume_schedulers(ldir, new_impl, docker)
            else:
                result.loaded = inject.LoadResult(new)
                inject.load_steps(ldir, inject.load_plans(scenario, new_impl), docker,
                                  result.loaded, out=out)
                result.planted = plant_everything(ldir, scenario, new_impl, docker, out=out)
                planted_at = localimpl.now_iso()
                if aging.scheduler_nodes(new_impl):
                    result.t0 = aging.iso(aging.now_utc())
                    started = start_schedulers(ldir, new_impl, docker, result.t0)
                    result.running = {n: r["running_at"] for n, r in started.items()}
            if servers:
                result.provider_unit = provider.install_unit(systemd, new, scenario_dir,
                                                             playground, start=False)
            if loop:
                result.panel_unit = panel.install_unit(systemd, new, scenario_dir, playground,
                                                       start=False)
    except state.SetupFailed as exc:
        def failed(s):
            last = (s.get("restarts") or [None])[-1]
            if last and last.get("to_game") == new:
                last.update(status=FAILED, reason=exc.reason, finished_at=localimpl.now_iso())
        localimpl.update_state(ldir, failed)
        raise

    finished = localimpl.now_iso()

    def close(s):
        last = s["restarts"][-1]
        last.update(status=COMPLETED, finished_at=finished)
        if from_snapshot:
            last["slots"] = [dict(slot) for slot in result.slots]
            last["standbys"] = [{"node": standby, "primary": primary, "slot": slot}
                                for standby, primary, slot in result.standbys]
        if not from_snapshot:
            s["plantings"] = restart_plantings(scenario, new_impl, planted_at)
            if result.t0:
                load = s.setdefault("load", {"t0": None, "attempts": []})
                last["previous_t0"] = load.get("t0")
                load.setdefault("attempts", []).append(
                    {"began": result.t0, "by": BY_RESTART, "nodes": started})
                load["t0"] = result.t0
                aging.write_earliest(s, new_impl, aging.parse_instant(result.t0))
        localimpl.enter_stage(s, HANDED_OVER, finished)
    localimpl.update_state(ldir, close)
    if servers:
        provider.start_unit(systemd, new)
    if loop:
        panel.start_unit(systemd, new)
    return result
