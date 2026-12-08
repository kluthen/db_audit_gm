"""`gmctl provider`: Fogbank Cloud's provider, the first kind of request.

v1.1 master spec 6 (6.2, 6.5 to 6.11) and 8.5; the interfaces are capture
W2 (`specs/versions/v1.1/fogbank-interfaces.md`): the labels (§1), the
implementation's `provider:` (§2), the state file (§4), the events and
usage files (§5), the request machinery (§6, `requests.py`) and the action
registry (§7).

- **The kind.** This module registers `fogbank` at import, its spool
  `/var/spool/fogbank` and state file `/run/fogbank/state.json` on the
  bastion, its events in `provider-events.yaml`; every verb's handler is
  the dispatcher, which checks the origin, the hand-over, the server, its
  kind and its policy, then calls the action `ACTIONS` names. A name that
  does not resolve yet (chunk 7's `tools.gm.managed`) answers
  `not available`; a hook that does not resolve is skipped (spec D701).
- **The loop** (`gmctl provider run`, the unit `dbagm-<game>_provider`):
  every 5 seconds it claims the requests of both spools (the bastion's
  through exec, the GM's in `local/<playground>/spool/fogbank/`), refuses
  what the checks refuse at once, and queues each change behind its
  server's: one change at a time per server, in arrival order, each
  server's queue on a thread of its own. It compares each service's
  limits with its running container's (drift, reported to the GM only),
  samples each server's cgroup and volume every minute (`provider-usage.
  yaml`, the state's `use`), and writes the bastion's state file back
  after any event, after each sampling round and once the bastion's
  container changed, at most once a round. When a change on a `managed-db`
  server ends (its status leaves `modifying` or `rebooting`), the next
  round reads its parameter state (`refresh_managed`) and writes the state
  file, without waiting for the minute's sample and taking none (spec
  D764).
- **Resize** (master spec 6.8): the type of the ladder, then the live fit
  on the server's host (its reservations plus 10% headroom within the
  host's declared capacity, each limit within it); then `modifying`, the
  hook `before_resize` on a `managed-db`, `docker service update
  --update-order stop-first` with the new limits, reservations and
  `fogbank.type` label, and the wait for the new container's health; past
  HEALTH_TIMEOUT, `docker service rollback`, "failed: rolled back".
  **Reboot**: `docker service update --force`, the same wait.
- **No swap** (master spec 6.3; spec D718, D724; interfaces §11): a
  server is deployed at zero replicas, since a stack file cannot set its
  swap, and `start_servers` sets its swap to 0 and its replicas through
  the Engine API (`docker.set_service_swap`), at the deployment and at a
  game restart; a resize's `docker service update` sends the spec back,
  swap included, and its rollback restores the previous one.
  `engine_floor_refusal` refuses a game with servers on an engine below API
  1.52 (Docker Engine 29.0), the field's first.
- **The request limits** (master spec 8.7, interfaces §13.1), when `fit`
  turned them on: a players' change that takes a turn is refused, never
  queued, while QUEUE_LIMIT changes already wait for its server (the one
  in progress not counted). The GM's requests and a log download never are.
- **v1.3's replication** (master spec 6.2, 6.5; capture W2 §2.4, §2.5):
  `replication-role`, `drop-replication-role` and `drop-slot` are
  `managed.py`'s; each round, after `initialize`, the hook
  `refresh_replication` keeps the destinations' addresses in a managed
  server's `pg_hba.conf` current, for a server whose last state lists a
  role, under the server's lock, which each change holds too: never during
  a change.
- **The unit** is installed by `deploy`, removed by `teardown`, replaced by
  a game restart (a new game id, a new events file) and restarted by a
  fake game's `clean-restart`, whose tail is where the use figures start.
"""

import datetime
import importlib
import json
import os
import queue
import signal
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, NamedTuple

from . import aging, fogbank, localimpl, render, requests
from .docker import (api_version_tuple, api_versions, for_local_dir, running_containers,
                     set_service_swap)
from .model import GmError, is_server, parse_cpu, parse_size, server_resources

# --- The kind (W2 §6.3) -------------------------------------------------------

KIND = "fogbank"
SPOOL = "/var/spool/fogbank"
STATE_PATH = "/run/fogbank/state.json"
EVENTS_FILE = "provider-events.yaml"
USAGE_FILE = "provider-usage.yaml"
STATUS_FILE = "provider-status.json"        # the GM side's view: statuses, queues, drift
SUBJECT = "server"

LOOP_PERIOD = 5                 # seconds (master spec 6.2)
SAMPLE_PERIOD = 60              # seconds (master spec 6.10)
HEALTH_TIMEOUT = 120            # seconds before a resize is rolled back (master spec 6.8, 19)
HEALTH_POLL = 2
STOP_GRACE = 60                 # seconds the loop waits for a change in flight at a stop
EXEC_TIMEOUT = 60
APPLY_WAIT = 600                # seconds `apply` and `params` wait for the outcome by default
RUNNING_WITHIN = 60             # seconds since its last round within which a loop is running
QUEUE_LIMIT = 3                 # changes waiting per server, with the request limits (8.7)

AVAILABLE, MODIFYING, REBOOTING, PENDING_REBOOT, FAILED = (
    "available", "modifying", "rebooting", "pending reboot", "failed")
IN_FLIGHT = (MODIFYING, REBOOTING)
PLAYER_ORIGINS = ("cli", "console")
GM_ORIGIN = "gm"
FIXABLE = "fixable"
MANAGED_DB = "managed-db"

NOT_A_SERVER = "{name} is not a server"
NOT_THIS_KIND = "{verb} does not apply to a {kind} server"
NOT_OPEN = "requests open at the hand-over"
NOT_PERMITTED = "not permitted on this server"
NOT_AVAILABLE = "not available"
NO_CAPACITY = "insufficient capacity in zone {zone}"
ROLLED_BACK = "rolled back"
BUSY = "busy: {server} has {limit} changes waiting; submit again once one is done"

# Patched by the tests: no real wait.
_sleep = time.sleep
_monotonic = time.monotonic


def _real_now():
    return datetime.datetime.now(datetime.timezone.utc)


# --- The action registry (W2 §7; spec D701) -------------------------------------

class Action(NamedTuple):
    handler: str        # "module:function"
    kinds: tuple        # the server kinds it applies to
    write: bool         # refused on a report-only server
    turn: bool          # waits for the server's turn: one change at a time per server
    origins: tuple      # who may submit it


ACTIONS = {
    "resize":           Action("tools.gm.provider:resize", ("vm", "managed-db"), True, True,
                               ("cli", "console", "gm")),
    "reboot":           Action("tools.gm.provider:reboot", ("vm", "managed-db"), True, True,
                               ("cli", "console", "gm")),
    "set-param":        Action("tools.gm.managed:set_param", ("managed-db",), True, True,
                               ("cli", "console", "gm")),
    "enable-extension": Action("tools.gm.managed:enable_extension", ("managed-db",), True, True,
                               ("cli", "console", "gm")),
    "download-log":     Action("tools.gm.managed:download_log", ("managed-db",), False, False,
                               ("cli", "console")),
    "params":           Action("tools.gm.managed:set_params", ("managed-db",), True, True,
                               ("gm",)),
    # v1.3: logical replication out of a managed server (master spec 6.5; capture W2 §2.4)
    "replication-role": Action("tools.gm.managed:replication_role", ("managed-db",), True, True,
                               ("cli", "console", "gm")),
    "drop-replication-role": Action("tools.gm.managed:drop_replication_role", ("managed-db",),
                                    True, True, ("cli", "console", "gm")),
    "drop-slot":        Action("tools.gm.managed:drop_slot", ("managed-db",), True, True,
                               ("cli", "console", "gm")),
}

HOOKS = {
    "initialize":    "tools.gm.managed:initialize",
    "server_state":  "tools.gm.managed:server_state",
    "before_resize": "tools.gm.managed:before_resize",
    "refresh_replication": "tools.gm.managed:refresh_replication",   # v1.3 W2 §2.5
}

_RESOLVED = {}
_RESOLVE_LOCK = threading.Lock()


def resolve(name):
    """The function `"<module>:<function>"` names, imported at first use;
    None while its module or function does not exist. An error inside an
    existing module is raised, never taken for a missing one."""
    with _RESOLVE_LOCK:
        if name in _RESOLVED and _RESOLVED[name] is not None:
            return _RESOLVED[name]
        module_name, _, function = name.partition(":")
        try:
            module = importlib.import_module(module_name)
        except ModuleNotFoundError as exc:
            if exc.name and (module_name == exc.name or module_name.startswith(exc.name + ".")):
                _RESOLVED[name] = None
                return None
            raise
        found = getattr(module, function, None)
        _RESOLVED[name] = found if callable(found) else None
        return _RESOLVED[name]


@dataclass(frozen=True)
class Context:
    """What an action and a hook are given (W2 §7)."""
    ldir: Path
    impl: dict
    scenario: Any
    server: str
    node: dict
    kind: str
    type: str
    zone: str
    bastion: str
    docker: Any
    now: Callable
    exec: Callable
    status: Callable


def dispatcher(request, provider):
    """`fogbank`'s handler for every verb: the checks of W2 §7, then the
    action, `function(ctx, request) -> requests.Outcome`."""
    action, server = provider.precheck(request)
    return resolve(action.handler)(provider.context(server), request)


requests.register(requests.Kind(
    name=KIND, spool=SPOOL, state_path=STATE_PATH, events_file=EVENTS_FILE, subject=SUBJECT,
    handlers={verb: dispatcher for verb in ACTIONS}))


# --- Docker: a server's service --------------------------------------------------

def service_spec(docker, service):
    """`docker service inspect`'s Spec of the service, or None."""
    out = docker.json(["service", "inspect", service])
    if not out:
        return None
    return (out[0] if isinstance(out, list) else out).get("Spec") or {}


def service_type(docker, service):
    """The server's current type: its `fogbank.type` label (W2 §1)."""
    spec = service_spec(docker, service) or {}
    return (spec.get("Labels") or {}).get(render.TYPE_LABEL)


def _cpus(value):
    return format(float(value), "g")


def update_args(service, resources, new_type):
    """`docker service update` of a resize (master spec 6.8 step 2): stop
    first, the new limits and reservations and the type label together, so
    `docker service rollback` restores all three. The service's swap is
    kept: the CLI sends its spec back (interfaces §11.1)."""
    limits, reserve = resources["limits"], resources["reservations"]
    return ["service", "update", "--detach", "--update-order", "stop-first",
            "--rollback-order", "stop-first",
            "--limit-cpu", _cpus(limits["cpu"]), "--limit-memory", str(limits["memory"]),
            "--reserve-cpu", _cpus(reserve["cpu"]), "--reserve-memory", str(reserve["memory"]),
            "--label-add", f"{render.TYPE_LABEL}={new_type}", service]


def game_servers(impl):
    return list(((impl or {}).get(localimpl.PROVIDER) or {}).get("servers") or {})


def start_servers(docker, impl, held=()):
    """Each server's service, deployed at zero replicas (render.build_stack),
    set to swap 0 and the replicas render would otherwise have given it: 0
    for a node in `held`, which keeps its swap when it is scaled later; 1
    for any other (master spec 6.9; spec D718, D724; interfaces §11.2).
    `docker` is the manager's. Called right after the stack's deployment,
    before the health wait. Returns the servers."""
    servers = game_servers(impl)
    for name in servers:
        set_service_swap(docker, impl["nodes"][name]["service"], 0,
                         0 if name in held else 1)
    return servers


# The engine a server without swap needs (interfaces §11.3): `SwapBytes`'s
# first API version.
API_FLOOR = "1.52"
ENGINE_FLOOR = "29.0"


def _below_floor(label, version):
    engine, api = version
    if api_version_tuple(api) >= api_version_tuple(API_FLOOR):
        return None
    return (f"{label}: Docker Engine {engine or 'unknown'} (API {api or 'unknown'}) cannot run "
            f"a server without swap; a game with servers needs Docker Engine {ENGINE_FLOOR} "
            f"(API {API_FLOOR}) or later")


def engine_floor_refusal(docker, impl):
    """Why a game with servers cannot run on these engines, None when it
    can (interfaces §11.3): the manager's client and server, and each
    server's host's server, at API 1.52 or later, each one below named.
    Nothing is checked for a game without servers. Asked before the
    deployment or a game restart changes anything."""
    servers = game_servers(impl)
    if not servers:
        return None
    manager = api_versions(docker)
    refusals = [_below_floor(f"{docker.describe()} (its docker client)", manager["client"]),
                _below_floor(docker.describe(), manager["server"])]
    seen = {id(docker)}
    for name in servers:
        host = docker.on_host(impl["nodes"][name].get("host"))
        if id(host) in seen:
            continue
        seen.add(id(host))
        refusals.append(_below_floor(host.describe(), api_versions(host)["server"]))
    return "; ".join(r for r in refusals if r) or None


def container_health(docker, service, container):
    out = docker.for_service(service).run(
        ["inspect", "--format",
         "{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}", container],
        check=False).stdout or ""
    return out.strip()


def wait_new_healthy(docker, service, old, timeout):
    """Whether a running container of the service that is none of `old`
    turns healthy within `timeout` seconds (a stop-first update first stops
    the old one)."""
    deadline = _monotonic() + timeout
    while True:
        for container in running_containers(docker, service):
            if container not in old and container_health(docker, service, container) \
                    in ("healthy", "none"):
                return True
        if _monotonic() >= deadline:
            return False
        _sleep(HEALTH_POLL)


def healthy_now(docker, service):
    return any(container_health(docker, service, c) in ("healthy", "none")
               for c in running_containers(docker, service))


# --- The live fit (master spec 6.5, check 2) ---------------------------------------

def live_fit(ctx, new_type, types):
    """Whether the server fits at `new_type` on its host beside the rest of
    the game as it runs: `fit`'s rule on CPU and memory (the reservations
    plus 10% headroom within the host's declared capacity, each limit
    within it), the servers at their current types (`types`: server ->
    type). The disk does not depend on the type."""
    from .fit import HEADROOM
    pg = localimpl.read_playground(ctx.ldir) or {}
    hosts = localimpl.playground_hosts(pg)
    if not hosts:
        raise GmError(f"no declared host in {ctx.ldir / localimpl.PLAYGROUND_FILE}")
    by_name = {h.get("name"): h for h in hosts}
    host = hosts[0] if len(hosts) == 1 else by_name.get(ctx.zone)
    if host is None:
        raise GmError(f"zone {ctx.zone} is no declared host of the playground")
    parsers = {"cpu": parse_cpu, "memory": parse_size}
    cap = {key: parse(host["capacity"][key]) for key, parse in parsers.items()}
    ratio = localimpl.reservation_ratio(ctx.impl)
    nodes = {n["name"]: n for n in ctx.scenario.nodes}
    reserved = {key: 0 for key in parsers}
    limit = {}
    for name, inode in ctx.impl["nodes"].items():
        if len(hosts) > 1 and inode.get("host") != ctx.zone:
            continue
        node = nodes.get(name)
        if is_server(node):
            stype = new_type if name == ctx.server else types.get(name) \
                or node["provider"]["type"]
            res = server_resources(dict(node, provider=dict(node["provider"], type=stype)),
                                   ctx.scenario.bricks[name].data, ratio)
        else:
            res = inode["resources"]
        for key, parse in parsers.items():
            reserved[key] += parse(res["reservations"][key])
            if name == ctx.server:
                limit[key] = parse(res["limits"][key])
    return all(reserved[k] + cap[k] * HEADROOM <= cap[k] and limit[k] <= cap[k]
               for k in parsers)


# --- The actions (master spec 6.7, 6.8) -------------------------------------------

def resize(ctx, request):
    """`resize <server> <type>` (master spec 6.8)."""
    new = request.args.get("type")
    ladder = fogbank.ladder()
    if new not in ladder:
        raise requests.Refusal(f"{new} is not a type ({', '.join(ladder)})")
    old = ctx.type
    if new == old:
        raise requests.Refusal(f"{ctx.server} is already {new}")
    service = ctx.impl["nodes"][ctx.server]["service"]
    types = {name: service_type(ctx.docker, ctx.impl["nodes"][name]["service"])
             for name in (ctx.impl.get(localimpl.PROVIDER) or {}).get("servers") or {}}
    if not live_fit(ctx, new, types):
        raise requests.Refusal(NO_CAPACITY.format(zone=ctx.zone))
    ctx.status(MODIFYING, f"resizing from {old} to {new}")
    try:
        if ctx.kind == MANAGED_DB:
            hook = resolve(HOOKS["before_resize"])
            if hook is not None:
                hook(ctx, new)
        resources = server_resources(dict(ctx.node, provider=dict(ctx.node["provider"], type=new)),
                                     ctx.scenario.bricks[ctx.server].data,
                                     localimpl.reservation_ratio(ctx.impl))
        old_containers = set(running_containers(ctx.docker, service))
        started = _monotonic()
        ctx.docker.run(update_args(service, resources, new))
    except requests.Refusal:
        ctx.status(AVAILABLE)
        raise
    except Exception:
        ctx.status(AVAILABLE if healthy_now(ctx.docker, service) else FAILED)
        raise
    if wait_new_healthy(ctx.docker, service, old_containers, HEALTH_TIMEOUT):
        print(f"{KIND}: {ctx.server} resized from {old} to {new}: healthy after "
              f"{_monotonic() - started:.1f} s", file=sys.stderr)
        ctx.status(AVAILABLE)
        return requests.done(f"resized from {old} to {new}", type=new)
    print(f"{KIND}: {ctx.server} not healthy {HEALTH_TIMEOUT} s after its resize to {new}: "
          "rolling back", file=sys.stderr)
    failing = set(running_containers(ctx.docker, service))
    ctx.docker.run(["service", "rollback", "--detach", service], check=False)
    back = wait_new_healthy(ctx.docker, service, failing, HEALTH_TIMEOUT)
    ctx.status(AVAILABLE if back else FAILED,
               "" if back else f"not healthy {HEALTH_TIMEOUT} s after the rollback to {old}")
    return requests.failed(ROLLED_BACK, type=old)


def reboot(ctx, request):
    """`reboot <server>`: `docker service update --force`, a new task (on a
    `managed-db` it applies the pending settings)."""
    service = ctx.impl["nodes"][ctx.server]["service"]
    ctx.status(REBOOTING)
    old_containers = set(running_containers(ctx.docker, service))
    try:
        ctx.docker.run(["service", "update", "--detach", "--force", service])
    except Exception:
        ctx.status(AVAILABLE if healthy_now(ctx.docker, service) else FAILED)
        raise
    if wait_new_healthy(ctx.docker, service, old_containers, HEALTH_TIMEOUT):
        ctx.status(AVAILABLE)
        return requests.done("rebooted")
    ctx.status(FAILED, f"not healthy {HEALTH_TIMEOUT} s after the reboot")
    return requests.failed(f"not healthy {HEALTH_TIMEOUT} s after the reboot")


# --- Game time, the period and the bill (W2 §3, §4.2) -----------------------------

def game_now(impl, real=None):
    real = (real or _real_now()).astimezone(datetime.timezone.utc).replace(microsecond=0)
    return real.astimezone(render.game_zone(impl))


def handover_time(impl, st):
    """The bill's hand-over, in game time: the game's first hand-over, else
    the timeline's planned one; None when neither is known."""
    moment = aging.handover_instant(st)
    if moment is None:
        moment = aging.parse_instant((impl.get(localimpl.TIMELINE) or {}).get("planned_handover"))
    return None if moment is None else moment.astimezone(render.game_zone(impl))


def bill_period(scenario_data, impl, st):
    """`fogbank.period(handover, provider.period_start)`, or None."""
    handover = handover_time(impl, st)
    if handover is None:
        return None
    return fogbank.period(handover, (scenario_data.get("provider") or {}).get("period_start"))


def bill(scenario_data, impl, st, events, now):
    """`fogbank.bill` as the state file holds it; None while no hand-over
    time is known."""
    period = bill_period(scenario_data, impl, st)
    if period is None:
        return None
    return fogbank.bill(scenario_data, events, period, now)


def players_form(events):
    """The events as the state file holds them (master spec 8.2; spec
    D712; W2 §5.1): a `gm` request's request and outcome events carry the
    origin `console`, and a `params` whose `set` holds one setting is the
    `set-param` it amounts to, its request event's `args` `{server,
    setting, value}`. Everything else is copied as it is; the list given
    is left unchanged."""
    single = {}
    for e in events:
        if e.get("event") == "request" and e.get("origin") == GM_ORIGIN \
                and e.get("verb") == "params":
            args = e.get("args") or {}
            settings = args.get("set")
            if isinstance(settings, dict) and len(settings) == 1:
                (setting, value), = settings.items()
                single[e.get("request")] = {"server": args.get("server"),
                                            "setting": setting, "value": value}
    shown = []
    for e in events:
        if e.get("origin") != GM_ORIGIN:
            shown.append(e)
            continue
        e = dict(e, origin="console")
        args = single.get(e.get("request"))
        if args is not None:
            e["verb"] = "set-param"
            if e.get("event") == "request":
                e["args"] = dict(args)
        shown.append(e)
    return shown


# --- Usage (master spec 6.10; W2 §4.5, §5.3) ---------------------------------------

# Storage use is the volume's own bytes, `du` under its mount path in the
# container; never `df`, which reads the host filesystem behind a local volume
# (master spec 6.4; spec D751).

SAMPLE_SCRIPT = """\
cd /sys/fs/cgroup || exit 3
printf 'memory_current %s\\n' "$(cat memory.current)"
printf 'memory_max %s\\n' "$(cat memory.max)"
while read -r k v; do case $k in oom_kill) echo "oom_kill $v";; esac; done < memory.events
while read -r k v; do case $k in usage_usec|throttled_usec) echo "$k $v";; esac; done < cpu.stat
if [ -n "$1" ]; then du -skx "$1" 2>/dev/null | { read -r used _; echo "du_used_kib $used"; }; fi
"""
FIGURES = ("cpu_avg", "cpu_peak", "memory_avg", "memory_peak", "oom_kills", "throttled_seconds")


def _share(value):
    return None if value is None else round(value, 3)


def parse_sample(text):
    out = {}
    for line in (text or "").splitlines():
        key, _, value = line.strip().partition(" ")
        try:
            out[key] = int(value)
        except ValueError:
            continue
    return out


class HourRecord:
    """One server's samples of one game hour (W2 §4.5)."""

    def __init__(self, hour):
        self.hour = hour
        self.type = None
        self.samples = 0
        self.cpu = []
        self.memory = []
        self.oom_kills = 0
        self.throttled = 0.0
        self.storage = None

    def add(self, stype, cpu, memory, oom, throttled, storage):
        self.type = stype
        self.samples += 1
        if cpu is not None:
            self.cpu.append(cpu)
        if memory is not None:
            self.memory.append(memory)
        self.oom_kills += oom
        self.throttled += throttled
        if storage is not None:
            self.storage = storage

    def record(self):
        return {"hour": self.hour.isoformat(timespec="seconds"), "type": self.type,
                "samples": self.samples,
                "cpu_avg": _share(sum(self.cpu) / len(self.cpu)) if self.cpu else None,
                "cpu_peak": _share(max(self.cpu)) if self.cpu else None,
                "memory_avg": _share(sum(self.memory) / len(self.memory)) if self.memory else None,
                "memory_peak": _share(max(self.memory)) if self.memory else None,
                "oom_kills": self.oom_kills,
                "throttled_seconds": round(self.throttled, 3),
                "storage_used_gib": self.storage}


def summary(hours):
    """W2 §4.5's summary of the listed hours: averages weighted by samples,
    peaks the maximum, kills and throttled time summed; null when none."""
    if not hours:
        return {figure: None for figure in FIGURES}

    def weighted(key):
        pairs = [(h[key], h["samples"]) for h in hours if h.get(key) is not None and h["samples"]]
        total = sum(n for _, n in pairs)
        return _share(sum(v * n for v, n in pairs) / total) if total else None

    def peak(key):
        values = [h[key] for h in hours if h.get(key) is not None]
        return max(values) if values else None
    return {"cpu_avg": weighted("cpu_avg"), "cpu_peak": peak("cpu_peak"),
            "memory_avg": weighted("memory_avg"), "memory_peak": peak("memory_peak"),
            "oom_kills": sum(h.get("oom_kills") or 0 for h in hours),
            "throttled_seconds": round(sum(h.get("throttled_seconds") or 0 for h in hours), 3)}


def hour_of(moment):
    return moment.replace(minute=0, second=0, microsecond=0)


def append_line(path, record):
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(requests._event_line(record))


# --- The loop ----------------------------------------------------------------------

class Provider:
    """One game's provider loop. `runner` and `real_clock` are the tests'."""

    def __init__(self, scenario_dir, playground, docker=None, runner=None, real_clock=None,
                 out=None):
        self.scenario_dir = scenario_dir
        self.playground = playground
        self.ldir = localimpl.local_dir(scenario_dir, playground)
        self.impl = localimpl.read_implementation(self.ldir)
        self.game_id = self.impl["game_id"]
        self.scenario = localimpl.load_game_scenario(scenario_dir, self.ldir)
        self.bastion = localimpl.bastion_node(self.scenario)
        if self.bastion is None:
            raise GmError("the scenario has no bastion: the provider has no spool to claim")
        self.servers = {n["name"]: n for n in self.scenario.nodes if is_server(n)}
        if not self.servers:
            raise GmError("the scenario has no server (no node declares provider:)")
        self.docker = docker or for_local_dir(self.ldir)
        self.real_clock = real_clock or _real_now
        self.out = out or (lambda text: print(text, file=sys.stderr, flush=True))
        self.spool = requests.Spool(KIND, self.ldir, self.bastion, self.now,
                                    runner or self._bastion_runner)
        self.st = localimpl.read_state(self.ldir) or {}
        self.request_limits = localimpl.request_limits(self.impl)
        self.status = {name: AVAILABLE for name in self.servers}
        self.status_lock = threading.Lock()
        self.server_locks = {name: threading.Lock() for name in self.servers}
                                    # held around each change and refresh_replication (W2 §2.5)
        self.turns = set()          # the servers whose change is running
        self.deferred = {}          # server -> its status after the change's outcome event
        self.queues = {}
        self.workers = {}
        self.stopping = threading.Event()
        self.types = {}
        self.drift = {}
        self.samples = {}           # server -> (container, monotonic, figures) of the last sample
        self.hours = {}             # server -> the current HourRecord
        self.last_sample = None
        self.last_used = {}         # server -> the last sample's storage_used_gib
        self.use_since = self._recorded_use_since()
        self.initialized = set()
        self.managed = {}           # managed-db server -> the last server_state (W2 §4.6)
        self.changes_ended = set()  # managed-db servers whose change ended since the last refresh
        self.bastion_container = None
        self.events_size = None
        self.state_due = True

    # --- clocks and runners ------------------------------------------------

    def now(self):
        """The current game time (W2 §3)."""
        return game_now(self.impl, self.real_clock())

    def _bastion_runner(self, script, stdin):
        return self.exec(self.bastion, "root", stdin, argv=("sh", "-c", script))

    def exec(self, node, user, script, **kw):
        """`execnode.exec_node` bound to the game (W2 §7's `ctx.exec`)."""
        from .execnode import exec_node
        kw.setdefault("timeout", EXEC_TIMEOUT)
        return exec_node(self.ldir, node, user, stdin=script, docker=self.docker, impl=self.impl,
                         **kw)

    # --- statuses and the context ------------------------------------------

    def set_status(self, server, new, message=""):
        """Set a server's status, with its status event. During a change,
        the status it ends in waits for the change's outcome event (W2
        §4.7: the outcome, then `available`)."""
        with self.status_lock:
            if server in self.turns and new not in IN_FLIGHT:
                self.deferred[server] = (new, message)
                return None
            old = self.status.get(server)
            if old == new:
                return None
            self.status[server] = new
            if old in IN_FLIGHT and new not in IN_FLIGHT \
                    and self.servers[server]["provider"]["kind"] == MANAGED_DB:
                self.changes_ended.add(server)
        return self.spool.append_event({"event": "status", "request": None, "verb": None,
                                        "origin": None, SUBJECT: server, "status": new,
                                        "message": message})

    def current_type(self, server):
        stype = service_type(self.docker, self.impl["nodes"][server]["service"])
        if stype:
            self.types[server] = stype
        return stype or self.types.get(server) or self.servers[server]["provider"]["type"]

    def context(self, server):
        node = self.servers[server]
        return Context(
            ldir=self.ldir, impl=self.impl, scenario=self.scenario, server=server, node=node,
            kind=node["provider"]["kind"], type=self.current_type(server),
            zone=self.impl["nodes"][server].get("host"), bastion=self.bastion,
            docker=self.docker, now=self.now, exec=self.exec,
            status=lambda new, message="": self.set_status(server, new, message))

    # --- the checks (W2 §7) ------------------------------------------------

    def accepting(self):
        """The players' requests are taken from the hand-over to the teardown."""
        return self.st.get("stage") in aging.AFTER_HANDOVER

    def precheck(self, request):
        """`(action, server)`, or `requests.Refusal` with W2 §5.1's message."""
        action = ACTIONS.get(request.verb)
        if action is None or request.origin not in action.origins:
            raise requests.Refusal(f"{request.verb} is not a verb of {KIND}")
        if request.origin in PLAYER_ORIGINS and not self.accepting():
            raise requests.Refusal(NOT_OPEN)
        server = request.args.get(SUBJECT)
        if server not in self.servers:
            raise requests.Refusal(NOT_A_SERVER.format(name=server))
        node = self.servers[server]
        kind = node["provider"]["kind"]
        if kind not in action.kinds:
            raise requests.Refusal(NOT_THIS_KIND.format(verb=request.verb, kind=kind))
        if action.write and request.origin != GM_ORIGIN and node.get("write_policy") != FIXABLE:
            raise requests.Refusal(NOT_PERMITTED)
        if resolve(action.handler) is None:
            raise requests.Refusal(NOT_AVAILABLE)
        return action, server

    # --- the requests --------------------------------------------------------

    def route(self, request):
        """A claimed request: refused at once when the checks refuse it,
        or, with the request limits, when it is a players' change and its
        server already has QUEUE_LIMIT changes waiting; queued behind its
        server's changes when it takes a turn, run now otherwise."""
        try:
            action, server = self.precheck(request)
        except requests.Refusal as exc:
            self.spool.finish(request, requests.refused(str(exc)))
            return
        if action.turn and self.request_limits and request.origin in PLAYER_ORIGINS \
                and self.queued(server) >= QUEUE_LIMIT:
            self.spool.finish(request, requests.refused(
                BUSY.format(server=server, limit=QUEUE_LIMIT)))
            return
        if action.turn:
            self.queue(server).put(request)
        else:
            self.spool.run(request, self)

    def queue(self, server):
        if server not in self.queues:
            self.queues[server] = queue.Queue()
            worker = threading.Thread(target=self._work, args=(server,), daemon=True,
                                      name=f"{KIND}-{server}")
            self.workers[server] = worker
            worker.start()
        return self.queues[server]

    def _work(self, server):
        q = self.queues[server]
        while True:
            request = q.get()
            try:
                if request is None:
                    return
                self.run_turn(server, request)
            finally:
                q.task_done()

    def run_turn(self, server, request):
        """One change on its server: the request run, then the status it
        ended in."""
        with self.status_lock:
            self.turns.add(server)
        try:
            with self.server_locks[server]:
                self.spool.run(request, self)
        finally:
            with self.status_lock:
                self.turns.discard(server)
                deferred = self.deferred.pop(server, None)
            if deferred is not None:
                self.set_status(server, *deferred)

    def queued(self, server):
        q = self.queues.get(server)
        return q.qsize() if q is not None else 0

    def recover_statuses(self):
        """A restarted provider: a server whose last status event left it
        in flight is `available` again when healthy, `failed` otherwise."""
        last = {}
        for event in self.spool.events():
            if event.get("event") == "status" and event.get(SUBJECT) in self.servers:
                last[event[SUBJECT]] = event.get("status")
        for server, status in last.items():
            self.status[server] = status
            if status in IN_FLIGHT:
                service = self.impl["nodes"][server]["service"]
                self.set_status(server, AVAILABLE if healthy_now(self.docker, service) else FAILED,
                                "the provider restarted during the change")

    # --- drift (master spec 6.9) --------------------------------------------

    def read_drift(self, server):
        """The service's limits against its running container's, or None
        when they agree (or cannot be read)."""
        service = self.impl["nodes"][server]["service"]
        spec = service_spec(self.docker, service) or {}
        stype = (spec.get("Labels") or {}).get(render.TYPE_LABEL)
        if stype:
            self.types[server] = stype
        limits = ((spec.get("TaskTemplate") or {}).get("Resources") or {}).get("Limits") or {}
        want = {"cpu": int(limits.get("NanoCPUs") or 0), "memory": int(limits.get("MemoryBytes") or 0)}
        containers = running_containers(self.docker, service)
        if len(containers) != 1:
            return None
        out = self.docker.for_service(service).run(
            ["inspect", "--format", "{{.HostConfig.NanoCpus}} {{.HostConfig.Memory}}",
             containers[0]], check=False).stdout or ""
        parts = out.split()
        if len(parts) != 2:
            return None
        have = {"cpu": int(parts[0]), "memory": int(parts[1])}
        if have == want:
            return None
        return {"service": want, "container": have}

    def check_drift(self):
        for server in self.servers:
            if self.status.get(server) in IN_FLIGHT:
                continue
            try:
                found = self.read_drift(server)
            except GmError as exc:
                self.out(f"{KIND}: drift of {server}: {exc}")
                continue
            if found != self.drift.get(server):
                self.out(f"{KIND}: {server}: " + ("drift: " + json.dumps(found) if found
                                                  else "no drift"))
            self.drift[server] = found

    # --- sampling (master spec 6.10) ------------------------------------------

    def sampling_allowed(self):
        """From deployment; in a fake game, from the tail's start (its
        clean restart done): the fill's minutes are not the game's."""
        if not localimpl.is_fake(self.impl):
            return True
        return (self.st.get("clean_restart") or {}).get("outcome") == "ok"

    def sample(self, server):
        """One sample of the server's cgroup and volume into its hour."""
        inode = self.impl["nodes"][server]
        volumes = inode.get("volumes") or []
        path = volumes[0]["path"] if volumes else ""
        result = self.exec(server, "root", SAMPLE_SCRIPT, argv=("sh", "-s", "--", path)) \
            if path else self.exec(server, "root", SAMPLE_SCRIPT)
        if result.returncode != 0:
            raise GmError(" ".join((result.stderr or "").split()) or
                          f"exit status {result.returncode}")
        figures = parse_sample(result.stdout)
        mono = _monotonic()
        now = self.now()
        stype = self.types.get(server) or self.current_type(server)
        t = fogbank.ladder()[stype]
        previous = self.samples.get(server)
        same = previous is not None and previous[0] == result.container
        cpu = oom = throttled = None
        if same:
            elapsed = mono - previous[1]
            used = figures.get("usage_usec", 0) - previous[2].get("usage_usec", 0)
            if elapsed > 0 and used >= 0:
                cpu = used / (elapsed * 1e6 * t.cpu)
            oom = max(0, figures.get("oom_kill", 0) - previous[2].get("oom_kill", 0))
            throttled = max(0, figures.get("throttled_usec", 0)
                            - previous[2].get("throttled_usec", 0)) / 1e6
        elif previous is not None:          # a new container: its counters start at zero
            oom = figures.get("oom_kill", 0)
            throttled = figures.get("throttled_usec", 0) / 1e6
        memory = figures["memory_current"] / t.memory if "memory_current" in figures else None
        storage = round(figures["du_used_kib"] / 1024 ** 2, 2) if "du_used_kib" in figures \
            else None
        self.samples[server] = (result.container, mono, figures)
        hour = hour_of(now)
        record = self.hours.get(server)
        if record is not None and record.hour != hour:
            append_line(self.ldir / USAGE_FILE, {SUBJECT: server, **record.record()})
            record = None
        if record is None:
            record = self.hours[server] = HourRecord(hour)
        record.add(stype, cpu, memory, oom or 0, throttled or 0.0, storage)
        self.last_used[server] = storage
        if self.use_since is None:
            self.use_since = now.isoformat(timespec="seconds")

    def sample_round(self):
        for server in self.servers:
            if self.status.get(server) in IN_FLIGHT:
                continue
            try:
                self.sample(server)
            except GmError as exc:
                self.out(f"{KIND}: sample of {server}: {exc}")

    def usage_hours(self, server, period):
        """The server's hour records in the bill's period (all of them
        while there is no period), oldest first, the current hour last."""
        out = [r for r in requests.read_events(self.ldir / USAGE_FILE)
               if r.get(SUBJECT) == server]
        out = [{k: v for k, v in r.items() if k != SUBJECT} for r in out]
        if server in self.hours:
            out.append(self.hours[server].record())
        if period is not None:
            start, end = period
            out = [r for r in out if start <= datetime.datetime.fromisoformat(r["hour"]) < end]
        return out

    # --- hooks (W2 §7) ----------------------------------------------------------

    def initialize_round(self):
        hook = resolve(HOOKS["initialize"])
        if hook is None:
            return
        for server, node in self.servers.items():
            if server in self.initialized or node["provider"]["kind"] != MANAGED_DB:
                continue
            try:
                if hook(self.context(server)):
                    self.initialized.add(server)
                    self.state_due = True
            except Exception as exc:
                self.out(f"{KIND}: initialize {server}: {exc}")

    def refresh_replication_round(self):
        """Each managed server whose last state lists a replication role: its
        destinations' addresses kept current (W2 §2.5), never during a change."""
        hook = resolve(HOOKS["refresh_replication"])
        if hook is None:
            return
        for server, state in list(self.managed.items()):
            if not ((state or {}).get("replication") or {}).get("roles"):
                continue
            lock = self.server_locks[server]
            if not lock.acquire(blocking=False):
                continue                    # a change is running: a later round
            try:
                hook(self.context(server))
            except Exception as exc:
                self.out(f"{KIND}: refresh_replication {server}: {exc}")
            finally:
                lock.release()

    def managed_state(self, server, stype, fallback):
        hook = resolve(HOOKS["server_state"])
        if hook is not None:
            try:
                return hook(self.context(server))
            except Exception as exc:
                self.out(f"{KIND}: server_state {server}: {exc}")
        if fallback is None:
            return None
        params = [dict(p, computed=fogbank.evaluate(p["value"], stype)
                       if fogbank.is_formula(p["value"]) else p["value"])
                  for p in fallback.get("parameters") or []]
        return dict(fallback, parameters=params)

    # --- the state file (W2 §4) ---------------------------------------------------

    def build_state(self, managed=None):
        """The state file as the provider writes it: render's static keys,
        then the live ones."""
        real = self.real_clock()
        state = render.initial_fogbank_state(self.scenario, self.impl, real)
        now = game_now(self.impl, real)
        events = self.spool.events()
        data = self.scenario.data
        try:
            period = bill_period(data, self.impl, self.st)
        except fogbank.FogbankError as exc:
            self.out(f"{KIND}: the bill's period: {exc}")
            period = None
        scale = (data.get("provider") or {}).get("price_scale", 1)
        state["source"] = "provider"
        state["accepting"] = self.accepting()
        state["use_since"] = self.use_since
        for srv in state["servers"]:
            name = srv["name"]
            stype = self.types.get(name) or srv["type"]
            srv["type"] = stype
            srv["price"] = fogbank.price(stype, srv["kind"], srv["storage"]["size"],
                                         scale)._asdict()
            status = self.status.get(name, AVAILABLE)
            srv["status"] = status
            srv["queued"] = self.queued(name)
            srv["storage"]["used_gib"] = self.last_used.get(name)
            hours = self.usage_hours(name, period)
            srv["use"] = {"summary": summary(hours), "hours": hours}
            if srv["kind"] == MANAGED_DB:
                if managed is not None and name in managed:
                    srv["managed"] = managed[name]
                elif name in self.managed:
                    srv["managed"] = self.managed[name]
        state["events"] = players_form(events)
        state["bill"] = fogbank.bill(data, events, period, now) if period else None
        return state

    def refresh_managed(self):
        managed = {}
        render_state = None
        for name, node in self.servers.items():
            if node["provider"]["kind"] != MANAGED_DB:
                continue
            if render_state is None:
                render_state = {s["name"]: s for s in render.initial_fogbank_state(
                    self.scenario, self.impl, self.real_clock())["servers"]}
            stype = self.types.get(name) or node["provider"]["type"]
            got = self.managed_state(name, stype, render_state[name]["managed"])
            if got is not None:
                managed[name] = got
                pending = got.get("pending_reboot") or []
                status = self.status.get(name)
                if pending and status == AVAILABLE:
                    self.set_status(name, PENDING_REBOOT)
                elif not pending and status == PENDING_REBOOT:
                    self.set_status(name, AVAILABLE)
        self.managed = managed

    def write_state(self):
        ok = self.spool.write_state(self.build_state())
        self.state_due = not ok
        return ok

    def bastion_changed(self):
        from .execnode import node_container
        try:
            container = node_container(self.docker, self.impl, self.bastion)
        except GmError:
            return False
        changed = container != self.bastion_container
        self.bastion_container = container
        return changed

    def events_changed(self):
        try:
            size = os.stat(self.spool.events_path).st_size
        except FileNotFoundError:
            size = 0
        changed = size != self.events_size
        self.events_size = size
        return changed

    # --- the GM side's status file ----------------------------------------------

    def _recorded_use_since(self):
        recorded = read_status(self.ldir)
        if recorded and recorded.get("game_id") == self.game_id:
            return recorded.get("use_since")
        return None

    def write_status(self):
        record = {
            "game_id": self.game_id, "pid": os.getpid(),
            "at": self.real_clock().astimezone(datetime.timezone.utc)
                .strftime("%Y-%m-%dT%H:%M:%SZ"),
            "accepting": self.accepting(), "use_since": self.use_since,
            "servers": {name: {"type": self.types.get(name) or node["provider"]["type"],
                               "status": self.status.get(name), "queued": self.queued(name),
                               "drift": self.drift.get(name)}
                        for name, node in self.servers.items()}}
        path = self.ldir / STATUS_FILE
        tmp = path.with_name(f".{STATUS_FILE}.tmp")
        tmp.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(tmp, path)

    # --- one round, and the loop ------------------------------------------------

    def game_gone(self):
        """Whether the playground no longer holds this game deployed: torn
        down, failed (a failed setup step tears it down), or replaced."""
        from .state import DEPLOYED_STAGES
        st = localimpl.read_state(self.ldir)
        if st is None or st.get("game_id") != self.game_id \
                or st.get("stage") not in DEPLOYED_STAGES:
            return True
        self.st = st
        return False

    def round(self):
        """One round of the loop; False when the loop should end."""
        if self.game_gone():
            return False
        for request in self.spool.claim():
            self.route(request)
        self.initialize_round()
        self.refresh_replication_round()
        self.check_drift()
        with self.status_lock:
            ended, self.changes_ended = self.changes_ended, set()
        mono = _monotonic()
        if self.sampling_allowed() and (self.last_sample is None
                                        or mono - self.last_sample >= SAMPLE_PERIOD):
            self.last_sample = mono
            self.sample_round()
            self.refresh_managed()
            self.state_due = True
        elif ended:
            # a managed server's change ended (spec D764): its parameter state
            # now, not at the next minute's sample, and no sample taken
            self.refresh_managed()
            self.state_due = True
        if self.bastion_changed():
            self.state_due = True
        if self.events_changed():
            self.state_due = True
        if self.state_due:
            self.write_state()
        self.write_status()
        return True

    def start(self):
        """A provider start: the view rebuilt from the labels and the events."""
        for server in self.servers:
            try:
                self.current_type(server)
            except GmError as exc:
                self.out(f"{KIND}: type of {server}: {exc}")
        self.recover_statuses()

    def run(self):
        """The loop, every LOOP_PERIOD seconds, until stopped or the game is gone."""
        self.start()
        while not self.stopping.is_set():
            began = _monotonic()
            try:
                if not self.round():
                    self.out(f"{KIND}: game {self.game_id} is gone from {self.ldir}: stopping")
                    break
            except Exception:
                import traceback
                traceback.print_exc(file=sys.stderr)
            self.stopping.wait(max(0.0, LOOP_PERIOD - (_monotonic() - began)))
        self.stop()

    def stop(self):
        """Let each server's change in flight end (up to STOP_GRACE), then return."""
        self.stopping.set()
        for q in self.queues.values():
            q.put(None)
        deadline = _monotonic() + STOP_GRACE
        for worker in self.workers.values():
            worker.join(max(0.0, deadline - _monotonic()))


# --- The unit (master spec 6.11) ----------------------------------------------------

UNIT_ACTION = "provider"


def unit_name(game_id):
    return f"{aging.unit_name(game_id, UNIT_ACTION)}.service"


def unit_text(game_id, scenario_dir, playground):
    argv = [sys.executable, str(localimpl.REPO_ROOT / "tools" / "gmctl"), "provider", "run",
            str(Path(scenario_dir).resolve()), "--playground", playground]
    return (f"[Unit]\nDescription=db_audit_gm game {game_id}: Fogbank provider\n\n"
            f"[Service]\nType=simple\nEnvironment={aging.GAME_ENV}={game_id}\n"
            f"ExecStart={' '.join(aging._exec_word(a) for a in argv)}\n"
            f"Restart=on-failure\nRestartSec=5\nTimeoutStopSec={STOP_GRACE + 30}\n\n"
            "[Install]\nWantedBy=default.target\n")


def has_servers(impl):
    return bool(((impl or {}).get(localimpl.PROVIDER) or {}).get("servers"))


def install_unit(systemd, game_id, scenario_dir, playground, start=True):
    """Write the game's provider unit, reload, enable it, and start it
    unless `start` is false; its name."""
    unit = unit_name(game_id)
    localimpl.write_text(systemd.unit_dir / unit, unit_text(game_id, scenario_dir, playground))
    systemd.run("daemon-reload")
    systemd.run("enable", *(("--now",) if start else ()), unit)
    return unit


def start_unit(systemd, game_id):
    """Start the game's installed provider unit; its name. GmError, naming
    the way to start it by hand, when it does not start."""
    unit = unit_name(game_id)
    try:
        systemd.run("start", unit)
    except GmError as exc:
        raise GmError(f"game {game_id}'s provider unit {unit} did not start: {exc}; start it "
                      f"with systemctl --user start {unit}") from None
    return unit


def remove_unit(systemd, game_id):
    """Stop, disable and remove the game's provider unit; its name, or None
    when there was none. Nothing is done when the manager does not answer
    (teardown's timer removal then refuses on the unit file left)."""
    unit = unit_name(game_id)
    path = systemd.unit_dir / unit
    if not systemd.reachable():
        return None
    listed = systemd.run("list-unit-files", "--no-legend", unit, check=False).stdout or ""
    if not path.exists() and unit not in listed:
        return None
    systemd.run("disable", "--now", unit, check=False)
    if path.exists():
        path.unlink()
    systemd.run("reset-failed", unit, check=False)
    systemd.run("daemon-reload")
    return unit


def restart_unit(systemd, game_id):
    """Restart the game's provider unit when it is installed; its name, or None."""
    unit = unit_name(game_id)
    if not (systemd.unit_dir / unit).exists():
        return None
    systemd.run("restart", unit)
    return unit


def rotate_events(ldir):
    """A game restart starts a new events file (master spec 6.9; W2 §5.2),
    and a new usage file the same way, its `use_since` the new game's first
    sample. The events file's new path, or None when there was none."""
    kept = requests.Spool(KIND, ldir, None, lambda: game_now({})).rotate_events()
    usage = Path(ldir) / USAGE_FILE
    if usage.exists():
        stem, suffix = os.path.splitext(USAGE_FILE)
        stamp = (kept.stem[len(os.path.splitext(EVENTS_FILE)[0]):] if kept else
                 "-" + _real_now().strftime("%Y%m%dT%H%M%SZ"))
        os.rename(usage, usage.with_name(f"{stem}{stamp}{suffix}"))
    return kept


# --- The GM side: status, apply, params (master spec 6.11; spec D700) ------------------

def read_status(ldir):
    path = Path(ldir) / STATUS_FILE
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return None


def _scenario_data(impl, scenario_dir=None):
    path = Path(scenario_dir) if scenario_dir else Path((impl.get("scenario") or {}).get("path"))
    return localimpl.read_yaml(path / "scenario.yaml") or {}


def is_running(recorded, now):
    """Whether the loop whose status file is `recorded` ran a round within
    RUNNING_WITHIN seconds of `now`."""
    at = aging.parse_instant((recorded or {}).get("at"))
    return at is not None and (now - at).total_seconds() <= RUNNING_WITHIN


def status_lines(ldir, impl, st, now=None, scenario_dir=None, indent="  "):
    """`gmctl status`'s provider lines: the loop's last round, each server,
    the bill. [] in a game with no server."""
    if not has_servers(impl):
        return []
    now = now or _real_now()
    recorded = read_status(ldir)
    if recorded is None or recorded.get("game_id") != impl.get("game_id"):
        head = f"provider: not started (unit {unit_name(impl['game_id'])})"
        servers = {}
    else:
        running = is_running(recorded, now)
        head = (f"provider: {'running' if running else 'not running'}, last round "
                f"{recorded.get('at')}; players' requests "
                f"{'open' if recorded.get('accepting') else 'not open yet'}")
        servers = recorded.get("servers") or {}
    lines = [indent + head]
    for name, block in ((impl.get(localimpl.PROVIDER) or {}).get("servers") or {}).items():
        live = servers.get(name) or {}
        text = (f"{name} ({block.get('kind')}): {live.get('type') or block.get('type')}"
                f", {live.get('status') or 'unknown'}")
        if live.get("queued"):
            text += f", {live['queued']} queued"
        if live.get("drift"):
            text += f"; drift: service {live['drift']['service']}, container " \
                    f"{live['drift']['container']}"
        lines.append(f"{indent}  {text}")
    try:
        data = _scenario_data(impl, scenario_dir)
        events = requests.read_events(Path(ldir) / EVENTS_FILE)
        figures = bill(data, impl, st, events, game_now(impl, now))
    except (fogbank.FogbankError, GmError, OSError, TypeError) as exc:
        lines.append(f"{indent}  bill: unknown ({exc})")
        return lines
    if figures is None:
        lines.append(f"{indent}  bill: none yet (no hand-over time known)")
    else:
        cur = (figures.get("budget") or {}).get("currency") or ""
        lines.append(f"{indent}  bill: {figures['monthly']} {cur} a month; spend "
                     f"{figures['spend']} {cur}, forecast {figures['forecast']} {cur} of a "
                     f"budget of {(figures.get('budget') or {}).get('monthly')} {cur} "
                     f"({figures.get('status')})")
    return lines


def game(scenario_dir, playground):
    """`(ldir, impl, state)` of a game with servers whose stack is deployed."""
    from .state import DEPLOYED_STAGES
    ldir = localimpl.local_dir(scenario_dir, playground)
    st = localimpl.read_state(ldir)
    if st is None:
        raise GmError(f"no game on playground {playground}: run gmctl fit first")
    impl = localimpl.read_implementation(ldir)
    if not has_servers(impl):
        raise GmError(f"game {impl.get('game_id')} has no Fogbank server (no node declares "
                      "provider:)")
    if st.get("stage") not in DEPLOYED_STAGES:
        raise GmError(f"game {st.get('game_id')} is at stage {st.get('stage')}: nothing is "
                      "deployed")
    return ldir, impl, st


def submit(scenario_dir, playground, verb, args):
    """A GM-side request (`origin: gm`), for the running loop to claim; its id."""
    ldir, impl, _ = game(scenario_dir, playground)
    spool = requests.Spool(KIND, ldir, None, lambda: game_now(impl))
    try:
        return spool.submit(verb, args)
    except ValueError as exc:
        raise GmError(str(exc)) from None


def gm_waiting(ldir):
    """The GM-side requests not yet claimed."""
    path = Path(ldir) / requests.GM_SPOOL_DIR / KIND / requests.REQUESTS_DIR
    return sorted(p.name[:-len(".json")] for p in path.glob(requests.ID_GLOB)) \
        if path.is_dir() else []


def status_text(scenario_dir, playground, now=None):
    """`gmctl provider status`: the loop, each server with its drift and
    queue, the GM-side requests not yet claimed, the bill."""
    ldir, impl, st = game(scenario_dir, playground)
    lines = [f"Game {impl['game_id']}: Fogbank provider"]
    lines += status_lines(ldir, impl, st, now=now, scenario_dir=scenario_dir)
    waiting = gm_waiting(ldir)
    lines.append(f"  GM-side requests not yet claimed: "
                 f"{', '.join(waiting) if waiting else 'none'}")
    return "\n".join(lines)


def request(scenario_dir, playground, verb, args, timeout=APPLY_WAIT, now=None,
            sleep=time.sleep, clock=time.monotonic):
    """`gmctl provider apply|params`: a GM-side request for the running
    loop (spec D700), and its outcome event; `(id, event)`, the event None
    after `timeout` seconds. Refused, nothing submitted, while the loop is
    not running."""
    ldir, impl, _ = game(scenario_dir, playground)
    recorded = read_status(ldir)
    if (recorded or {}).get("game_id") != impl["game_id"] \
            or not is_running(recorded, now or _real_now()):
        raise GmError(f"the provider of game {impl['game_id']} is not running (unit "
                      f"{unit_name(impl['game_id'])}): nothing submitted")
    ident = submit(scenario_dir, playground, verb, args)
    return ident, wait_outcome(ldir, ident, timeout, sleep=sleep, clock=clock)


def apply(scenario_dir, playground, server, type_, **kwargs):
    """`gmctl provider apply <server> <type>`: a resize from the GM."""
    return request(scenario_dir, playground, "resize", {"server": server, "type": type_},
                   **kwargs)


def params(scenario_dir, playground, server, path, **kwargs):
    """`gmctl provider params <server> <file>`: the GM's parameter set
    (chunk 7's handler)."""
    return request(scenario_dir, playground, "params",
                   {"server": server, "set": read_params_file(path)}, **kwargs)


def stop(scenario_dir, playground, systemd=None):
    """`gmctl provider stop`: stop the game's provider unit; its name.
    Teardown removes it; `systemctl --user start` starts it again."""
    ldir = localimpl.local_dir(scenario_dir, playground)
    impl = localimpl.read_implementation(ldir)
    if not has_servers(impl):
        raise GmError(f"game {impl.get('game_id')} has no Fogbank server: no provider to stop")
    unit = unit_name(impl["game_id"])
    systemd = systemd or aging.Systemd()
    systemd.run("stop", unit)
    return unit


def wait_outcome(ldir, ident, timeout, sleep=time.sleep, clock=time.monotonic):
    """The outcome event of request `ident`, or None after `timeout` seconds."""
    deadline = clock() + timeout
    while True:
        for event in requests.read_events(Path(ldir) / EVENTS_FILE):
            if event.get("event") == "outcome" and event.get("request") == ident:
                return event
        if clock() >= deadline:
            return None
        sleep(1)


def read_params_file(path):
    """`params`' set: a YAML or JSON mapping, setting to value, each value a string."""
    try:
        data = localimpl.read_yaml(Path(path))
    except Exception as exc:
        raise GmError(f"{path}: {exc}") from None
    if not isinstance(data, dict) or not data:
        raise GmError(f"{path}: expected a mapping of settings to values")
    out = {}
    for key, value in data.items():
        if isinstance(value, bool):
            value = "on" if value else "off"
        out[str(key)] = str(value)
    return out


def outcome_text(event):
    return f"{event.get('outcome')}: {event.get('message')}" if event.get("message") \
        else str(event.get("outcome"))


def run(scenario_dir, playground):
    """`gmctl provider run`: the loop, until SIGTERM or the game is gone.
    A unit whose game is not (or no longer) deployed on the playground ends
    at once with status 0, so systemd does not start it again."""
    from .state import DEPLOYED_STAGES
    ldir = localimpl.local_dir(scenario_dir, playground)
    st = localimpl.read_state(ldir)
    if st is None:
        raise GmError(f"no game on playground {playground}: run gmctl fit first")
    impl = localimpl.read_implementation(ldir)
    expected = os.environ.get(aging.GAME_ENV)
    if expected and expected != impl["game_id"]:
        print(f"{KIND}: the unit is game {expected}'s, and playground {playground} holds game "
              f"{impl['game_id']}: nothing run", file=sys.stderr)
        return 0
    if st.get("stage") not in DEPLOYED_STAGES:
        print(f"{KIND}: game {impl['game_id']} is at stage {st.get('stage')}: nothing deployed, "
              "nothing run", file=sys.stderr)
        return 0
    game(scenario_dir, playground)
    provider = Provider(scenario_dir, playground)

    def stop(signum, frame):
        provider.stopping.set()
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    provider.out(f"{KIND}: game {provider.game_id}: the loop starts "
                 f"({len(provider.servers)} servers: {', '.join(provider.servers)})")
    provider.run()
    return 0
