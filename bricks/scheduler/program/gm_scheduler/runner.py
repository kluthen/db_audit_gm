"""The program's life: idle or running, the tasks, reloads (master spec
7.1; capture W1 item 7; W1-y).

At start it reads the schedule from standard input, loads the repository
and jobs.yaml, opens the metrics endpoint, then:
  - without the load-started marker: idle (status `idle`, no call);
  - with it: running, from the current time: every timeline change whose
    moment has passed is applied, the jobs run at their next time, and
    nothing missed is replayed.
A node may have jobs and no stream (`streams: []`). A script key's job
runs in a worker thread (gm_scheduler.scripts); every other run is an
asyncio task. SIGHUP reloads the repository and jobs.yaml (the schedule,
connections and counters kept); SIGTERM stops it.

v0.5: a stream may hold an HTTP connection and run a call key (one
request per call, gm_scheduler.drivers.http); a script job's connections
may name HTTP connections, each a client whose calls are logged (`http`
lines) and counted under `<key>/<name>`, apart from the run's own count. Before running, the program
waits, bounded (NAME_WAIT), for every HTTP connection's target name to
resolve (v0.4's lesson, spec D305): a `wait` line says it waited and how
it ended; it runs at the bound whether the names resolve or not.

v1.2 (master spec 6.4; panel-interfaces.md 6): live operations on
request, through the control socket (gm_scheduler.control): a job run now
(`trigger=request` on its run lines), streams paused (no call; their key
lines go on at calls=0), jobs held (`skip ... reason=held`), a maintenance
(`refuse`: every stream call fails at once; `hold`: every stream call
waits for its end, failing after the timeout; due job runs are skipped,
`reason=maintenance`), the freeze, a release deployed (the wrapper puts
its files in place; the program reloads them), a connection repointed (its
host changed in place, port and database kept: the pools on it close, busy
sessions after their call, and new sessions go to the new node). The live
state is kept in the state directory and read again at start, the
repointed connections applied to the schedule then.

v1.3 (capture W1 §1.6): a password staged for a connection and a node
(control `stage-password`, and the `staged` lines of standard input at a
start), kept in memory only. The password a connection uses on a node,
`resolve`: the one staged for it, else the one it last used there, else
its current one. A repoint takes it; a run on request's `--on` takes it
for the run alone; at a start each SQL connection takes the one staged for
the node it points at, else its role's.
"""

import asyncio
import copy
import os
import signal
import socket
import sys
import time

import yaml

from . import ConfigError
from . import control
from .cron import Cron
from .drivers import DriverError
from .generators import Sequences
from .jobs import load_jobs
from .metrics import Stats, serve_metrics
from .pools import Pool
from .repository import BuilderResult, CallPlan, fingerprint, load_repository, loaded_files
from .rng import derive
from . import scripts
from .schedule import apply_change, apply_past_changes
from .streams import draw_need, next_arrival, rate_function
from .textlog import Log
from .timeutil import instant, minute_start, parse_instant

# exit codes (W1-y): the finish script waits a few seconds after 2 and 3
EXIT_OK, EXIT_ERROR, EXIT_INPUT, EXIT_FILES = 0, 1, 2, 3

CONFIG_FILE = "/etc/scheduler/scheduler.yaml"
CONFIG_KEYS = {"log", "status", "loaded", "marker", "state", "repository", "jobs", "schedule_seed", "metrics"}
SUMMARY_DELAY = 1.0          # seconds after each UTC minute boundary
RATE_HORIZON = 3600.0        # a stream with no arrival re-plans at least hourly
NAME_WAIT = 30.0             # seconds: the bounded wait for the HTTP targets' names at start
NAME_PROBE = 5.0             # seconds: one look-up's bound


def load_config(path=CONFIG_FILE):
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if not isinstance(cfg, dict) or set(cfg) != CONFIG_KEYS:
        raise ConfigError(f"{path}: keys {', '.join(sorted(CONFIG_KEYS))}")
    m = cfg["metrics"]
    if not isinstance(m, dict) or set(m) != {"listen", "port", "path"}:
        raise ConfigError(f"{path}: metrics is {{listen, port, path}}")
    return cfg


def write_atomic(path, text, mode=0o640):
    tmp = f"{path}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def schedule_key_problems(schedule_keys, keys, script_keys):
    """Every key the schedule names (its streams' and timeline's) is in
    queries.yaml, and none is a script, which runs only as a job."""
    problems = []
    for key in sorted(schedule_keys):
        if key not in keys:
            problems.append(f"queries.yaml: key {key} is named by the schedule but is missing")
        elif key in script_keys:
            problems.append(f"queries.yaml: key {key} is named by the schedule but is a script: "
                            "a script runs only as a job")
    return problems


def job_connection_problems(jobs, connections):
    """Every connection a job names (`connection`, or each of its
    `connections`) is the schedule's."""
    problems = []
    for job in jobs:
        if job.connections is None:
            if job.connection not in connections:
                problems.append(f"jobs.yaml: job {job.name}: connection {job.connection} is not one of the schedule's")
            continue
        for name, cname in job.connections.items():
            if cname not in connections:
                problems.append(f"jobs.yaml: job {job.name}: connections.{name}: connection {cname} is not one "
                                "of the schedule's")
    return problems


def check_job_forms(repo, jobs):
    """Every job's key is in the repository, and the job takes the form its
    key needs: `connections:` for a script, `connection:` otherwise."""
    problems = []
    for job in jobs:
        if job.key not in repo:
            problems.append(f"jobs.yaml: job {job.name}: key {job.key} is not in queries.yaml")
            continue
        script = repo.get(job.key).kind == "script"
        if script and job.connections is None:
            problems.append(f"jobs.yaml: job {job.name}: key {job.key} is a script: name its connections "
                            "with connections:, not connection:")
        elif not script and job.connections is not None:
            problems.append(f"jobs.yaml: job {job.name}: key {job.key} is not a script: it takes connection:, "
                            "not connections:")
    return problems


def _unique(items):
    out = []
    for i in items:
        if i not in out:
            out.append(i)
    return out


def driver_problems(schedule, keys, call_keys, jobs=()):
    """A call key runs on an HTTP connection and every other key on a SQL
    one: each stream's keys (its first and the timeline's) against each of
    its connections (likewise); a job with `connection:` runs no call and
    names no HTTP connection (an HTTP connection is a stream's or a
    script's). Keys missing from queries.yaml are reported elsewhere."""
    problems = []
    conns = schedule.connections
    for stream in schedule.streams:
        stream_keys = _unique([stream.initial_key] + [c.sets["key"] for c in stream.changes if "key" in c.sets])
        names = _unique([stream.initial_connection]
                        + [c.sets["connection"] for c in stream.changes if "connection" in c.sets])
        for key in stream_keys:
            if key not in keys:
                continue
            for name in names:
                http = conns[name].http
                if key in call_keys and not http:
                    problems.append(f"queries.yaml: key {key} is a call, but the schedule runs it on connection "
                                    f"{name}, which is not an HTTP connection")
                elif key not in call_keys and http:
                    problems.append(f"queries.yaml: key {key} is not a call, but the schedule runs it on "
                                    f"connection {name}, an HTTP connection")
    for job in jobs:
        if job.connections is not None:
            continue
        if job.key in call_keys:
            problems.append(f"jobs.yaml: job {job.name}: key {job.key} is a call: a call runs only in a stream")
        elif job.connection in conns and conns[job.connection].http:
            problems.append(f"jobs.yaml: job {job.name}: connection {job.connection} is an HTTP connection: a job "
                            "with connection: runs SQL; an HTTP connection is a stream's or a script's")
    return _unique(problems)


def check_references(schedule, repo, jobs):
    """Every key the schedule and jobs.yaml name is in the repository, the
    schedule naming no script; each job's form fits its key; every
    connection a job names is the schedule's; a call on an HTTP connection
    only (driver_problems). Messages name only keys, connection names and
    the players' own job names (W1 item 7)."""
    script_keys = {k for k in repo.keys() if repo.get(k).kind == "script"}
    call_keys = {k for k in repo.keys() if repo.get(k).kind == "call"}
    return (schedule_key_problems(schedule.keys(), set(repo.keys()), script_keys)
            + check_job_forms(repo, jobs) + job_connection_problems(jobs, schedule.connections)
            + driver_problems(schedule, set(repo.keys()), call_keys, jobs))


def read_loaded(path):
    """/run/scheduler/loaded -> {"generation", "loaded", "files": {path:
    digest}, "next": {job: instant or never}, "cron": {job: Cron}}: what
    the program loaded, its jobs' times as it runs them. Raises OSError,
    ConfigError."""
    out = {"generation": None, "loaded": None, "files": {}, "next": {}, "cron": {}}
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for line in text.splitlines():
        parts = line.split(" ", 3)
        if line.startswith("generation="):
            out["generation"] = line.split("=", 1)[1]
        elif line.startswith("loaded="):
            out["loaded"] = line.split("=", 1)[1]
        elif parts[0] == "file" and len(parts) >= 3:
            out["files"][line.split(" ", 2)[2]] = parts[1]
        elif parts[0] == "job" and len(parts) == 3 and parts[2].startswith("next="):
            out["next"][parts[1]] = parts[2][5:]
        elif parts[0] == "cron" and len(parts) == 4:
            out["cron"][parts[1]] = Cron(parts[3], parts[2])
    return out


class Context:
    """What generators need: the time and the sequences."""

    def __init__(self, sequences):
        self.sequences = sequences

    @staticmethod
    def now():
        return time.time()


async def sleep_until(ts):
    while True:
        delay = ts - time.time()
        if delay <= 0:
            return
        await asyncio.sleep(min(delay, 60.0))


async def run_plan(session, plan):
    rows = 0
    if plan.txn:
        await session.begin(plan.txn.isolation)
    try:
        for sql, params in plan.steps:
            rows += (await session.execute(sql, params)).rows
        if plan.txn:
            if plan.txn.hold:
                await asyncio.sleep(plan.txn.hold)
            await session.commit()
    except (DriverError, asyncio.CancelledError):
        if plan.txn and not session.broken:
            try:
                await session.rollback()
            except DriverError:
                pass
        raise
    return rows


class Scheduler:
    def __init__(self, cfg, schedule, passwords, log, hostname=None, credentials=None, staged=None):
        self.cfg, self.schedule, self.passwords, self.log = cfg, schedule, passwords, log
        self.credentials = credentials or {}
        self.staged = {}              # (connection, node) -> the password staged (v1.3)
        self.last_used = {}           # (connection, node) -> the password it last used there
        self.hostname = hostname or socket.gethostname()
        self.stats = Stats()
        self.stats.start_time = time.time()
        self.repo = None
        self.jobs = []
        self.generation = 0
        self.running = False
        self.started = None
        self.stop_event = None
        self.tasks = set()            # stream, job and summary tasks
        self.calls = set()            # calls and runs in flight
        self.job_tasks = {}
        self.job_running = {}         # job name -> its run task
        self.job_pools = {}
        self.all_pools = []
        self.ctx = Context(Sequences(os.path.join(cfg["state"], "sequences.json") if cfg.get("state") else None))
        self.live = control.LiveState.load(control.state_path(cfg))
        self._gate = None             # the maintenance hold's event, set at maintenance-off
        self.origin_hosts = {name: c.host for name, c in schedule.connections.items()}
        for name, node in sorted(self.live.repointed.items()):
            if name in schedule.connections:
                schedule.connections[name].host = node
            else:
                print(f"gm-scheduler: repointed connection {name} is not in the schedule; left aside",
                      file=sys.stderr, flush=True)
        for (name, node), password in sorted((staged or {}).items()):
            c = schedule.connections.get(name)
            if c is None or c.http:
                print(f"gm-scheduler: a password is staged for {name}, not an SQL connection of the "
                      "schedule; left aside", file=sys.stderr, flush=True)
                continue
            self.staged[(name, node)] = password
            if node == c.host:
                c.password = password

    # --- files ---------------------------------------------------------------
    def load_files(self):
        """Loads the repository and jobs.yaml and checks them against the
        schedule; raises ConfigError with every problem."""
        repo = load_repository(self.cfg["repository"])
        jobs = load_jobs(self.cfg["jobs"])
        problems = check_references(self.schedule, repo, jobs)
        if problems:
            raise ConfigError("; ".join(problems))
        return repo, jobs

    def write_loaded(self):
        self.generation += 1
        lines = [f"generation={self.generation}", f"loaded={instant(time.time())}"]
        for path, digest in fingerprint(loaded_files(self.cfg["repository"], self.cfg["jobs"])).items():
            lines.append(f"file {digest} {path}")
        now = time.time()
        for job in self.jobs:
            nxt = job.cron.next_after(now)
            lines.append(f"job {job.name} next={instant(nxt) if nxt else 'never'}")
        for job in self.jobs:
            lines.append(f"cron {job.name} {job.cron.zone_name} {job.cron.expr}")
        try:
            write_atomic(self.cfg["loaded"], "\n".join(lines) + "\n", 0o644)
        except OSError as exc:
            print(f"gm-scheduler: cannot write {self.cfg['loaded']}: {exc}", file=sys.stderr, flush=True)

    def write_status(self, state):
        try:
            write_atomic(self.cfg["status"], f"{state} {instant(time.time())}\n", 0o640)
        except OSError as exc:
            print(f"gm-scheduler: cannot write {self.cfg['status']}: {exc}", file=sys.stderr, flush=True)

    def reload(self):
        try:
            repo, jobs = self.load_files()
        except ConfigError as exc:
            self.log.write("reload", ("status", "refused"), ("message", str(exc)))
            return False
        self.repo, self.jobs = repo, jobs
        for job in jobs:
            self.stats.declare(job.key)
        self.declare_http_series()
        if self.running:
            self.start_jobs()
        self.write_loaded()
        self.log.write("reload", ("status", "ok"), ("keys", len(repo.keys())), ("jobs", len(jobs)))
        return True

    # --- calls -----------------------------------------------------------------
    def secret_for(self, c):
        """A connection's secret: its role's password (SQL), its credential
        (HTTP; None for a public endpoint)."""
        if c.http:
            return self.credentials.get(c.credential) if c.credential else None
        return c.password if c.password is not None else self.passwords.get(c.role)

    def resolve(self, c, node):
        """(rule, password) a connection takes on `node` (capture W1 §1.6):
        `staged`, the one staged for it; `last`, the one it last used there;
        `current`, the one it uses now. The password as Connection.password
        holds it (None: its role's); HTTP connections keep theirs."""
        if not c.http:
            if (c.name, node) in self.staged:
                return "staged", self.staged[(c.name, node)]
            if (c.name, node) in self.last_used:
                return "last", self.last_used[(c.name, node)]
        return "current", c.password

    def pool_for(self, pools, name):
        pool = pools.get(name)
        if pool is None or pool.closing:
            c = self.schedule.connections[name]
            pool = Pool(c, self.secret_for(c), self.hostname)
            pools[name] = pool
            self.all_pools.append(pool)
        return pool

    async def repoint(self, name, node):
        """Points connection `name` at `node`, port and database kept, with
        the password `resolve` gives (the one it leaves recorded as last
        used on the node it leaves): when the host or the password changes,
        its pools close (idle sessions now, busy ones after their call) and
        the next session opens on `node`. Back on the schedule's own host,
        the connection is no longer repointed. Returns (changed, rule)."""
        c = self.schedule.connections[name]
        rule, password = self.resolve(c, node)
        old_host, old_secret = c.host, self.secret_for(c)
        if not c.http:
            if node != old_host:
                self.last_used[(name, old_host)] = c.password
            c.password = password
        c.host = node
        changed = node != old_host or self.secret_for(c) != old_secret
        if node == self.origin_hosts.get(name):
            self.live.repointed.pop(name, None)
        else:
            self.live.repointed[name] = node
        self.live.save()
        if changed:
            for pool in list(self.all_pools):
                if pool.connection is c:
                    # a call that took this pool before the repoint (held by a hold
                    # maintenance, or waiting for a session) opens its session on the
                    # new host: with the password that goes with it
                    pool.password = self.secret_for(c)
                    if not pool.closing:
                        await pool.close()
            self.all_pools = [p for p in self.all_pools if not p.closing or p.size_open()]
        return changed, rule

    async def close_pools(self):
        pools, self.all_pools = self.all_pools, []
        for pool in pools:
            await pool.close_all()

    def make_plan(self, key, rng, connection=None, entry=None):
        """The plan of one call of `key` on `connection` (a name), drawn now
        (so the draws keep their order); returns (plan, None) or (None,
        error message). `entry`: the key's entry with a run's own options."""
        if entry is None:
            entry = self.repo.get(key) if key in self.repo else None
        if entry is None:
            return None, "the key is not in queries.yaml"
        if entry.kind == "script":
            return None, "the key is a script: a script runs only as a job"
        if connection is not None and (entry.kind == "call") != self.schedule.connections[connection].http:
            return None, ("the key is a call: it runs only on an HTTP connection" if entry.kind == "call"
                          else "the key is not a call: an HTTP connection runs only calls")
        try:
            return entry.plan(rng, self.ctx, self.schedule.intensity), None
        except BuilderResult as exc:
            return None, f"builder: {exc}"
        except Exception as exc:  # the builder's own code failed
            return None, f"builder: {type(exc).__name__}: {exc}"

    def record_error(self, key, code, message, job=None, field="sqlstate"):
        """An `error` line: `sqlstate=` for SQL, `status=` for HTTP (three
        digits, timeout, refused; v0.5 capture W1 item 4)."""
        fields = [("key", key)]
        if job is not None:
            fields.append(("job", job))
        fields += [(field, code), ("message", message)]
        self.log.write("error", *fields)

    # --- the maintenance ---------------------------------------------------------
    def open_gate(self):
        """maintenance-off: the held calls proceed."""
        gate, self._gate = self._gate, None
        if gate is not None:
            gate.set()

    async def maintenance_refusal(self):
        """None when a stream's call may go (at once, or once a `hold`
        maintenance ends); the error's message when the maintenance refuses
        it (`refuse`) or held it past its timeout (`hold`)."""
        while True:
            mode = self.live.maintenance
            if mode is None:
                return None
            if mode == "refuse":
                return "application in maintenance"
            timeout = self.live.timeout
            if self._gate is None:
                self._gate = asyncio.Event()
            try:
                await asyncio.wait_for(self._gate.wait(), timeout)
            except asyncio.TimeoutError:
                return f"application in maintenance (held {timeout:g}s)"

    async def call(self, key, plan, pool, started):
        if self.live.maintenance is not None:
            refusal = await self.maintenance_refusal()
            if refusal is not None:
                self.stats.record(key, time.monotonic() - started, True, time.time())
                self.record_error(key, "-", refusal)
                return
        error = None
        try:
            async with pool.session() as session:
                if isinstance(plan, CallPlan):
                    await session.request(plan)
                else:
                    await run_plan(session, plan)
        except DriverError as exc:
            error = exc
        latency = time.monotonic() - started
        self.stats.record(key, latency, error is not None, time.time())
        if error is not None:
            self.record_error(key, error.code, error.message, field=error.field)

    def spawn(self, coro, group):
        task = asyncio.ensure_future(coro)
        group.add(task)
        task.add_done_callback(group.discard)
        return task

    # --- streams ---------------------------------------------------------------
    async def run_stream(self, stream, pending):
        rng = derive(self.schedule.seed, self.hostname, f"stream:{stream.index}:{stream.initial_key}", self.started)
        rate_at = rate_function(stream, self.schedule.intensity, self.schedule.shapes)
        slots = asyncio.Semaphore(stream.concurrency)
        pools = {}
        t = time.time()
        need = draw_need(rng, stream.arrivals)
        while True:
            limit = pending[0].at if pending else t + RATE_HORIZON
            at, need = next_arrival(t, need, rate_at, max(limit, t))
            await sleep_until(at)
            t = at
            if need == 0.0 and stream.initial_key in self.live.paused:
                need = draw_need(rng, stream.arrivals)   # paused: no call, its minutes go on at calls=0
            elif need == 0.0:
                await slots.acquire()
                now = time.time()
                if now - at > 1.0:
                    t = now                  # every slot was busy: no backlog
                key = stream.key
                plan, problem = self.make_plan(key, rng, stream.connection)
                started = time.monotonic()
                if plan is None:
                    slots.release()
                    self.stats.record(key, 0.0, True, now)
                    self.record_error(key, "-", problem)
                else:
                    task = self.spawn(self.call(key, plan, self.pool_for(pools, stream.connection), started),
                                      self.calls)
                    task.add_done_callback(lambda _t: slots.release())
                need = draw_need(rng, stream.arrivals)
            while pending and pending[0].at <= t:
                change = pending.pop(0)
                old_connection = stream.connection
                apply_change(stream, change)
                self.stats.touch({stream.key}, change.at)
                if stream.connection != old_connection and old_connection in pools:
                    await pools.pop(old_connection).close()

    # --- jobs ------------------------------------------------------------------
    def start_jobs(self):
        for task in self.job_tasks.values():
            task.cancel()
        self.job_tasks = {}
        for job in self.jobs:
            self.job_tasks[job.name] = self.spawn(self.run_job(job), self.tasks)

    async def run_job(self, job):
        last = time.time()
        while True:
            nxt = job.cron.next_after(last)
            if nxt is None:
                self.log.write("job", ("job", job.name), ("key", job.key), ("next", "never"))
                return
            await sleep_until(nxt)
            last = nxt
            self.fire_job(job, nxt)

    def fire_job(self, job, due):
        """Starts a run of `job` due at `due`, or skips it while the job is
        held (never caught up at its release, O356), during a maintenance
        (O357) or while the previous run still goes (never queued). Returns
        the run's task or None."""
        reason = ("held" if job.name in self.live.held
                  else "maintenance" if self.live.maintenance is not None else None)
        if reason is not None:
            self.stats.job_skip(job.key, job.name, reason)
            self.log.write("skip", ("job", job.name), ("key", job.key), ("at", instant(due)), ("reason", reason))
            return None
        running = self.job_running.get(job.name)
        if running is not None and not running.done():
            self.stats.job_skip(job.key, job.name, "still-running")
            self.log.write("skip", ("job", job.name), ("key", job.key), ("at", instant(due)),
                           ("reason", "still-running"))
            return None
        task = self.spawn(self.job_run(job, due), self.calls)
        self.job_running[job.name] = task
        return task

    async def request_run(self, job, options=None, hosts=None):
        """A run of `job` now, on request (control `run-job`): as its
        fixed-time run, `trigger=request` on its lines, never skipped for a
        hold or a maintenance; `options` merged into its key's for this run,
        `hosts` ({connection: node}) pointing its connections elsewhere for
        this run. Returns how it ended: ok, error or skipped."""
        task = self.spawn(self.job_run(job, time.time(), "request", options, hosts), self.calls)
        self.job_running[job.name] = task
        return await task

    def run_entry(self, job, options):
        entry = self.repo.get(job.key) if job.key in self.repo else None
        if entry is not None and options:
            entry = copy.copy(entry)
            entry.options = {**entry.options, **options}
        return entry

    def moved(self, cname, hosts):
        """The schedule's connection `cname`, or a copy on another node for
        one run (`hosts`: {connection: node}), port and database kept."""
        c = self.schedule.connections[cname]
        if hosts and cname in hosts:
            node = hosts[cname]
            password = self.resolve(c, node)[1]
            c = copy.copy(c)
            c.host = node
            c.password = password
        return c

    async def job_run(self, job, due, trigger=None, options=None, hosts=None):
        tail = (("trigger", trigger),) if trigger else ()
        entry = self.run_entry(job, options)
        if entry is not None and entry.kind == "script" and job.connections is not None:
            return await self.script_run(job, entry, due, tail, hosts)
        rng = derive(self.schedule.seed, self.hostname, f"job:{job.name}:{int(due)}", self.started)
        if hosts and job.connection in hosts:
            c = self.moved(job.connection, hosts)
            pool = Pool(c, self.secret_for(c), self.hostname)
            self.all_pools.append(pool)
        else:
            pool = self.pool_for(self.job_pools.setdefault(job.name, {}), job.connection)
        started = time.monotonic()
        plan, problem = self.make_plan(job.key, rng, entry=entry)
        if plan is None:
            self.stats.job_run(job.key, job.name)
            self.log.write("run", ("job", job.name), ("key", job.key), ("phase", "start"), *tail)
            self.stats.record(job.key, 0.0, True, time.time())
            self.record_error(job.key, "-", problem, job=job.name)
            self.log.write("run", ("job", job.name), ("key", job.key), ("phase", "end"), ("status", "error"),
                           ("ms", "0.0"), *tail)
            return "error"
        try:
            async with pool.session() as session:
                self.stats.job_run(job.key, job.name)
                self.stats.touch({job.key}, time.time())
                self.log.write("run", ("job", job.name), ("key", job.key), ("phase", "start"), *tail)
                error, rows = None, 0
                try:
                    rows = await run_plan(session, plan)
                except DriverError as exc:
                    error = exc
                latency = time.monotonic() - started
                self.stats.record(job.key, latency, error is not None, time.time())
                if error is None:
                    self.log.write("run", ("job", job.name), ("key", job.key), ("phase", "end"), ("status", "ok"),
                                   ("rows", rows), ("ms", f"{latency * 1000:.1f}"), *tail)
                    return "ok"
                self.record_error(job.key, error.code, error.message, job=job.name)
                self.log.write("run", ("job", job.name), ("key", job.key), ("phase", "end"),
                               ("status", "error"), ("sqlstate", error.code), ("ms", f"{latency * 1000:.1f}"), *tail)
                return "error"
        except DriverError as exc:
            if not exc.connect:
                raise
            self.stats.job_skip(job.key, job.name, "connection-refused")
            self.record_error(job.key, exc.code, exc.message, job=job.name)
            self.log.write("skip", ("job", job.name), ("key", job.key), ("at", instant(due)),
                           ("reason", "connection-refused"), *tail)
            return "skipped"
        finally:
            if hosts and job.connection in hosts:
                await pool.close_all()

    def declare_http_series(self):
        """Every script job's HTTP connection has its series, `<key>/<name>`,
        from the start, at 0."""
        for job in self.jobs:
            for name, cname in (job.connections or {}).items():
                c = self.schedule.connections.get(cname)
                if c is not None and c.http:
                    self.stats.declare(f"{job.key}/{name}")

    def http_recorder(self, job):
        """A script job's HTTP calls, reported from its thread: one `http`
        line each, counted under `<job's key>/<name>` in the loop's thread
        (calls; errors: not 2xx, timeout, refused; latency)."""
        loop = asyncio.get_running_loop()

        def on_call(name, method, target, status, latency, error):
            self.log.write("http", ("job", job.name), ("connection", name), ("method", method),
                           ("status", status), ("ms", f"{latency * 1000:.1f}"), ("path", target))
            try:
                loop.call_soon_threadsafe(self.stats.record, f"{job.key}/{name}", latency, error, time.time())
            except RuntimeError:
                pass  # the loop is gone: the program is stopping
        return on_call

    async def script_run(self, job, entry, due, tail=(), hosts=None):
        """One run of a script key's job: its connections opened in a worker
        thread, then the call in another; the same run, skip and error
        lines as any job's (master spec 7.1); its HTTP calls logged and
        counted on their own (v0.5). Returns ok, error or skipped."""
        started = time.monotonic()
        schedule = self.schedule
        if hosts:
            schedule = copy.copy(self.schedule)
            schedule.connections = {n: self.moved(n, hosts) for n in self.schedule.connections}
        try:
            conns = await scripts.in_thread(scripts.open_connections, job.connections, schedule,
                                            self.passwords, self.hostname, self.credentials,
                                            self.http_recorder(job), name=f"gm-script-{job.name}")
        except DriverError as exc:
            self.stats.job_skip(job.key, job.name, "connection-refused")
            self.record_error(job.key, exc.code, exc.message, job=job.name)
            self.log.write("skip", ("job", job.name), ("key", job.key), ("at", instant(due)),
                           ("reason", "connection-refused"), *tail)
            return "skipped"
        self.stats.job_run(job.key, job.name)
        self.stats.touch({job.key}, time.time())
        self.log.write("run", ("job", job.name), ("key", job.key), ("phase", "start"), *tail)
        name = job.name
        outcome = await scripts.in_thread(scripts.call, entry.fn, conns, entry.options,
                                          lambda text: self.log.write_script(name, text),
                                          name=f"gm-script-{job.name}")
        latency = time.monotonic() - started
        self.stats.record(job.key, latency, not outcome.ok, time.time())
        ms = f"{latency * 1000:.1f}"
        if outcome.ok:
            self.log.write("run", ("job", job.name), ("key", job.key), ("phase", "end"), ("status", "ok"),
                           ("rows", outcome.rows), ("ms", ms), *tail)
            return "ok"
        self.record_error(job.key, outcome.value if outcome.field == "sqlstate" else "-", outcome.message,
                          job=job.name)
        self.log.write("run", ("job", job.name), ("key", job.key), ("phase", "end"), ("status", "error"),
                       (outcome.field, outcome.value), ("ms", ms), *tail)
        return "error"

    # --- summaries -------------------------------------------------------------
    def current_keys(self):
        return {s.key for s in self.schedule.streams}

    async def run_summaries(self):
        while True:
            boundary = minute_start(time.time()) + 60.0
            await sleep_until(boundary + SUMMARY_DELAY)
            self.stats.touch(self.current_keys(), boundary)
            for event, fields in self.stats.summary(boundary - 60.0):
                self.log.write(event, *fields)

    # --- life --------------------------------------------------------------------
    def read_marker(self):
        """T0 from the marker, None without one; raises ConfigError."""
        try:
            with open(self.cfg["marker"], encoding="utf-8") as f:
                text = f.read().strip()
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise ConfigError(f"load-started marker: cannot be read ({exc.strerror})") from None
        return parse_instant(text, "load-started marker")

    async def wait_for_names(self):
        """Waits, bounded by NAME_WAIT, until every HTTP connection's target
        name resolves; logs `wait status=waiting|resolved|unresolved`; returns
        the connections whose name still does not resolve."""
        targets = {name: c.host for name, c in sorted(self.schedule.connections.items()) if c.http}
        if not targets:
            return []
        loop = asyncio.get_running_loop()
        start = time.monotonic()

        async def unresolved():
            left = []
            for name, host in targets.items():
                try:
                    await asyncio.wait_for(loop.getaddrinfo(host, None, type=socket.SOCK_STREAM), NAME_PROBE)
                except (OSError, asyncio.TimeoutError):
                    left.append(name)
            return left

        left = await unresolved()
        if left:
            self.log.write("wait", ("status", "waiting"), ("bound", f"{NAME_WAIT:g}s"), ("connections", ",".join(left)))
            while left and time.monotonic() - start < NAME_WAIT:
                await asyncio.sleep(1.0)
                left = await unresolved()
        ms = f"{(time.monotonic() - start) * 1000:.0f}"
        if left:
            self.log.write("wait", ("status", "unresolved"), ("ms", ms), ("connections", ",".join(left)))
        else:
            self.log.write("wait", ("status", "resolved"), ("ms", ms), ("connections", ",".join(targets)))
        return left

    async def start_running(self, t0):
        await self.wait_for_names()
        self.running = True
        self.started = time.time()
        self.stats.running = 1
        now = self.started
        for stream in self.schedule.streams:
            pending = apply_past_changes(stream, now)
            self.spawn(self.run_stream(stream, pending), self.tasks)
        self.stats.touch(self.current_keys(), now)
        self.start_jobs()
        self.spawn(self.run_summaries(), self.tasks)
        self.write_status("running")
        self.log.write("state", ("state", "running"), ("t0", instant(t0)))

    async def main(self):
        loop = asyncio.get_running_loop()
        self.stop_event = asyncio.Event()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, self.stop_event.set)
        loop.add_signal_handler(signal.SIGHUP, self.reload)
        m = self.cfg["metrics"]
        server = await serve_metrics(self.stats, m["listen"], int(m["port"]), m["path"])
        try:
            control_server = await control.serve(control.Controller(self), control.socket_path(self.cfg))
        except OSError as exc:
            control_server = None
            print(f"gm-scheduler: no control socket: {exc}", file=sys.stderr, flush=True)
        t0 = self.read_marker()
        for key in self.schedule.keys():
            self.stats.declare(key)
        for job in self.jobs:
            self.stats.declare(job.key)
        self.declare_http_series()
        self.write_loaded()
        if t0 is None:
            self.write_status("idle")
            self.log.write("state", ("state", "idle"))
        else:
            self.spawn(self.start_running(t0), self.tasks)   # the wait for names, then the tasks
        await self.stop_event.wait()
        self.log.write("state", ("state", "stopping"))
        server.close()
        if control_server is not None:
            control_server.close()
        for task in list(self.tasks) + list(self.calls):
            task.cancel()
        await asyncio.gather(*self.tasks, *self.calls, return_exceptions=True)
        await self.close_pools()
        return EXIT_OK


def run(cfg, data, hostname=None):
    """Runs the program; returns its exit code."""
    log = Log(cfg["log"])
    try:
        from .schedule import read_schedule
        staged = {}
        schedule, passwords, credentials = read_schedule(data, staged)
    except ConfigError as exc:
        print(f"gm-scheduler: the schedule on standard input is not valid: {exc}", file=sys.stderr, flush=True)
        log.write("fatal", ("message", "the schedule is not valid; the game master reads why in the container's log"))
        return EXIT_INPUT
    sched = Scheduler(cfg, schedule, passwords, log, hostname, credentials, staged)
    try:
        sched.repo, sched.jobs = sched.load_files()
    except ConfigError as exc:
        log.write("fatal", ("message", f"not started: {exc}"))
        print(f"gm-scheduler: not started: {exc}", file=sys.stderr, flush=True)
        return EXIT_FILES
    try:
        sched.read_marker()
    except ConfigError as exc:
        log.write("fatal", ("message", str(exc)))
        return EXIT_INPUT
    try:
        return asyncio.run(sched.main())
    finally:
        log.close()
