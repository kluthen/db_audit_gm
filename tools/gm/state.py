"""The game's recorded state: `gmctl status`, setup failures, GM stages.

Master spec 11 (`status`) and 12 ("Failures"). `state.yaml` itself (stage,
history, failure, teardown record; capture W2-A, spec D50) is read and
written by `localimpl`; this
module adds what a setup step needs: if the step fails, or anyone stops it,
what it deployed is torn down and the failure is recorded with its reason.
It also records the stages no script reaches, which only the GM can tell
(`gmctl status --set`; spec D49, capture W3-A). `gmctl status` lists the
game's network and, once deployed, its secret files (v0.2 chunk 3), the
tools password only with a web front (RG-3, D103).

v0.3 (capture W2, item 11): `status` heads with the test-harness
override, then every unresolved failure and the outages, and adds the
aging's lines; at `load-started` it reads the outages and recomputes the
earliest hand-over (`aging`). `--set handed-over` needs, in a game that
ages, the earliest hand-over reached and a passed hand-over check run at
or after it; in a game with no scheduler node, a passed hand-over check;
in both, the hand-over snapshot taken or recorded as not fitting (chunk
11a, `snapshot`; spec D172).

v1.1 (master spec 6.11): a deployed game with Fogbank servers adds the
provider's lines (`provider.status_lines`): its loop, each server's type
and status, the bill.
"""

import contextlib
from pathlib import Path

from . import localimpl
from .model import GmError

# Stages at which the game holds objects on the swarm.
DEPLOYED_STAGES = ("deployed", "data-loaded", "injected", "load-started", "handed-over",
                   "final-answer", "feedback-given")

# Stages only the GM records (`status --set`), each with the stage it follows
# (`handed-over` follows `load-started` in a game that ages, v0.3 W2 item 2).
GM_STAGES = {"handed-over": "injected", "final-answer": "handed-over",
             "feedback-given": "final-answer"}
LOAD_STAGE = "load-started"
TOOLS_PASSWORD = "tools_password"   # the web front's password (v0.2 W1 item 7; D103)


class SetupFailed(GmError):
    """A setup step failed; the failure is recorded in state.yaml."""

    def __init__(self, stage, reason, undone=None):
        self.stage = stage
        self.reason = reason
        self.undone = undone
        text = f"setup failed before stage {stage}: {reason}"
        if undone:
            text += f"\n{undone}"
        text += "\nRecorded in state.yaml (stage failed)."
        super().__init__(text)


def _reason(exc):
    if isinstance(exc, KeyboardInterrupt):
        return "stopped on request (interrupted)"
    text = " ".join(str(exc).split())
    return text or type(exc).__name__


@contextlib.contextmanager
def setup_step(ldir, stage, undo=None):
    """Run a setup step working towards `stage`.

    On any error, or an interruption, calls `undo()` (the teardown of what
    the setup deployed; its own failure is added to the reason), records the
    failure (`stage: failed`, `failure: {stage, reason, at}`), and raises
    SetupFailed. The caller records `stage` itself when the step succeeds.
    """
    try:
        yield
    except (Exception, KeyboardInterrupt) as exc:
        reason = _reason(exc)
        undone = None
        if undo is not None:
            try:
                undone = undo()
            except Exception as undo_exc:   # the teardown failed too: record both
                reason += f"; teardown after the failure also failed: {_reason(undo_exc)}"
        localimpl.set_failed(ldir, stage, reason)
        raise SetupFailed(stage, reason, undone) from exc


def set_gm_stage(ldir, stage, now=None):
    """`gmctl status --set <stage>`: record a stage only the GM can tell.

    `handed-over` follows `injected` (`load-started` in a game that ages,
    with its conditions: aging.handover_refusal), `final-answer` follows
    `handed-over`, `feedback-given` follows `final-answer`. Returns True
    when the stage was recorded, False when the game is already at it
    (nothing changed); raises GmError, state.yaml unchanged, for any other
    transition or a refused hand-over."""
    from . import aging
    if stage not in GM_STAGES:
        raise GmError(f"--set {stage}: the GM records only {', '.join(GM_STAGES)}")
    st = localimpl.read_state(ldir)
    if st is None:
        raise GmError(f"no game in {ldir}: run gmctl fit first")
    current = st.get("stage")
    if current == stage:
        return False
    follows = GM_STAGES[stage]
    impl = None
    if stage == "handed-over":
        impl = localimpl.read_implementation(ldir)
        if aging.aged_game(impl):
            follows = LOAD_STAGE
    if current != follows:
        raise GmError(f"game {st.get('game_id')} is at stage {current}: {stage} can only "
                      f"follow {follows}; nothing changed")
    if impl is None:
        localimpl.set_stage(ldir, stage)
        return True
    moment = now or aging.now_utc()
    refusal = aging.handover_refusal(impl, st, moment)
    if refusal:
        raise GmError(f"--set handed-over refused: {refusal}; nothing changed")

    def change(state):
        aging.write_earliest(state, impl, moment)
        localimpl.enter_stage(state, stage, aging.iso(moment))
    localimpl.update_state(ldir, change)
    return True


def record_text(record):
    """A teardown record, readable (`status`, `teardown`)."""
    return (f"at {record.get('at')}, from stage {record.get('stage')}: "
            f"{record.get('reason') or 'no reason given'}")


def status_text(ldir, docker=None, now=None):
    """`gmctl status`: the game's recorded state, readable; the
    override and the failures and outages first (v0.3 W2 item 11)."""
    from . import aging
    state = localimpl.read_state(ldir)
    if state is None:
        raise GmError(f"no game in {ldir}: run gmctl fit first")
    impl = localimpl.read_yaml(ldir / localimpl.IMPLEMENTATION_FILE) or {}
    moment = now or aging.now_utc()
    if impl.get("nodes"):
        state = aging.status_reading(ldir, impl, state, docker, moment)
    lines = aging.status_head(impl, state, moment)
    lines += [f"Game {state.get('game_id')}"] + playground_lines(ldir)
    lines.append(f"  stage: {state.get('stage')}")
    if state.get("stage") == localimpl.FAILED:
        lines[-1] += f" (last stage reached: {localimpl.effective_stage(state) or 'none'})"
    failure = state.get("failure")
    if failure:
        lines.append(f"  failure: before stage {failure.get('stage')}, at {failure.get('at')}: "
                     f"{failure.get('reason')}")
    record = localimpl.teardown_record(state)
    if record:
        lines.append(f"  torn down: {record_text(record)}")
    lines.append("  history:")
    for entry in state.get("history") or []:
        lines.append(f"    {entry.get('at')}  {entry.get('stage')}")
    if impl.get("network"):
        lines.append(f"  network: {impl['network']}")
    if localimpl.effective_stage(state) in DEPLOYED_STAGES \
            and state.get("stage") != localimpl.FAILED:
        lines.append(f"  secrets: {localimpl.secrets_dir(ldir)}/ (mode 0600, not printed)")
        lines += [f"    {name}: {what}" for name, what in secret_files(impl)
                  if name != TOOLS_PASSWORD or has_web_front(impl)]
    lines += aging_mode_lines(ldir, impl, state)
    if impl.get("nodes"):
        lines += aging.status_aging(impl, state, moment)
    if localimpl.effective_stage(state) in DEPLOYED_STAGES \
            and state.get("stage") != localimpl.FAILED:
        from . import provider
        lines += provider.status_lines(ldir, impl, state, now=moment)
    return "\n".join(lines)


def aging_mode_lines(ldir, impl, state):
    """The aging mode and a fake game's restart record (v0.6 master spec
    6.7, 9.4; capture W2 item 8): the timeline, the refused instances, the
    hold, the restart and the history import as recorded."""
    record = localimpl.read_restart_record(ldir)
    if not record:
        return ["  aging: real"] if (impl.get(localimpl.TIMELINE) or {}).get("aging_minimum") \
            else []
    out = [f"  aging: {record.get('mode')} (restart record "
           f"{Path(ldir) / localimpl.RESTART_RECORD_FILE})",
           f"    virtual T0 {record.get('virtual_t0')}, anchor {record.get('anchor')} (planned), "
           f"tail {record.get('tail')}, hand-over planned {record.get('handover_planned')}"]
    out += [f"    refused: {r.get('instance')}: {r.get('reason')}"
            for r in record.get("refused") or []]
    hold = state.get("hold")
    if hold is not None:
        items = [f"{i.get('node')}: {i.get('what')}" for i in hold.get("items") or []]
        out.append(f"    held off since {hold.get('at')}: {'; '.join(items) or 'nothing'}")
    restart = record.get("restart")
    out.append(f"    restart: at {restart.get('at')}" if restart else
               "    restart: not yet (gmctl fill, then gmctl clean-restart)")
    history = record.get("history")
    scheduled = state.get("history_import") or {}
    if history:
        # capture W3 item 2
        out.append(f"    history import: {history.get('result')} at {history.get('at')}, "
                   f"seam {history.get('seam')}")
        if history.get("reason"):
            out.append(f"      {history['reason']}")
    elif scheduled.get("scheduling_failed"):
        out.append(f"    history import: FAILED to schedule: {scheduled['scheduling_failed']}")
    elif scheduled.get("timer"):
        out.append(f"    history import: due {scheduled['timer'].get('due')} "
                   f"(timer {scheduled['timer'].get('unit')})")
    return out


def playground_lines(ldir):
    """The playground's lines: on one host its endpoint, on several each
    host, manager or not, and its endpoint (as `fit` lists them)."""
    pg = localimpl.read_playground(ldir) or {}
    name = pg.get("name", ldir.name)
    hosts = localimpl.playground_hosts(pg)
    if len(hosts) == 1:
        return [f"  playground: {name} ({hosts[0].get('docker_endpoint') or 'local engine'})"]
    return [f"  playground: {name}, {len(hosts)} hosts"] + host_lines(hosts, "    ")


def host_lines(hosts, indent):
    """One line per declared host, manager or not, and its endpoint: the
    form `status` and `deploy` name a several-host playground's hosts in."""
    return [f"{indent}host {host.get('name')}{' (manager)' if host.get('manager') else ''}"
            f": {host.get('docker_endpoint') or 'local engine'}" for host in hosts]


def has_web_front(impl):
    """Whether a node publishes the web front's port (v0.2 W1 item 3): only
    then is a tools password handed over (D103, RG-3)."""
    from .model import WEB_FRONT_PORT
    return any(port.get("target") == WEB_FRONT_PORT
               for node in (impl.get("nodes") or {}).values()
               for port in node.get("published_ports") or [])


def secret_files(impl):
    """`[(file in secrets/, what it holds)]` for an implementation, in its
    order: a password (`handed over` when players type it), or one half of
    a key pair or of a certificate (v0.5); a pair's two files are listed
    once, together."""
    out, seen = [], set()
    for sec in impl.get("secrets") or []:
        if sec.get("kind") == localimpl.KEY_PAIR:
            pair = sec.get("pair")
            files = [(pair, f"private key of pair {pair}"),
                     (pair + localimpl.PUBLIC_KEY_SUFFIX, f"public key of pair {pair}")]
        elif sec.get("kind") == localimpl.CERTIFICATE:
            pair = sec.get("pair")
            crt, key = localimpl.pair_files(localimpl.CERTIFICATE, pair)
            files = [(crt, f"certificate {pair}"), (key, f"private key of certificate {pair}")]
        elif sec.get("kind") == localimpl.RENDERED:
            files = [(sec.get("secret") + localimpl.RENDERED_SUFFIX,
                      "status file, rendered (gmctl render)")]
        else:
            files = [(sec.get("secret"),
                      "password, handed over" if sec.get("handed_over") else "password")]
        for name, what in files:
            if name not in seen:
                seen.add(name)
                out.append((name, what))
    return out
