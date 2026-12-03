"""The scheduler's live operations (v1.2 master spec 6.4; capture W1,
specs/versions/v1.2/panel-interfaces.md section 6, spec D777).

`/usr/local/sbin/gm-scheduler-control <operation> [<argument>...]`, root
only, through the platform's exec verb, runs `python3 -I -m gm_scheduler
control ...`: the client half below (`main`). It asks the running program
over a Unix socket beside its status (`/run/scheduler/control.sock`,
`scheduler`'s, 0600: root and the service account only), one JSON request
a connection, and prints what the program answers. The program's half
(`Controller`, `serve`) runs each operation in its event loop, logs one
`control` line, and keeps the node's live state in its state directory
(`/var/lib/scheduler/control.json`), so the state survives a reload and a
restart of the program. No operation restarts the program.

Exits: 0 done (or already so: every operation is idempotent), 1 refused
by the node's state (or, `run-job`, the run ended in error), 2 not root or
a usage error (an unknown job, stream, connection, release or option), 3
the program did not confirm within CONFIRM seconds.

Operations (panel-interfaces.md 6.2): `run-job <job> [--on <conn>=<node>]...
[<name>=<value>]...` waits for the run's end; `pause-streams` /
`resume-streams [<stream>]...` by initial key, none for every stream;
`hold-jobs` / `release-jobs <job>...` (a held job's due runs are skipped,
never caught up: O356); `freeze-releases` / `unfreeze-releases`;
`maintenance-on refuse|hold [timeout=<s>]` (due job runs are skipped:
O357) / `maintenance-off`; `status`, the live state one `<name> <value>`
line each (read only, not logged).
"""

import asyncio
import json
import os
import re
import socket
import sys

EXIT_DONE, EXIT_REFUSED, EXIT_USAGE, EXIT_UNCONFIRMED = 0, 1, 2, 3
CONFIRM = 15.0                  # seconds: every operation but run-job's wait for its run
DEFAULT_HOLD = 30.0             # seconds: maintenance-on hold's default timeout
MAX_HOLD = 3600.0
STATE_FILE = "control.json"
SOCKET_NAME = "control.sock"
OPERATIONS = ("run-job", "pause-streams", "resume-streams", "hold-jobs", "release-jobs", "freeze-releases",
              "unfreeze-releases", "maintenance-on", "maintenance-off", "status")
JOB_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")                      # jobs.NAME_RE
KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")
NODE_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$")
OPTION_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
CONN_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
ME = "gm-scheduler-control"


def write_atomic(path, text, mode):
    tmp = f"{path}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def socket_path(cfg):
    return os.path.join(os.path.dirname(cfg["status"]), SOCKET_NAME)


def state_path(cfg):
    return os.path.join(cfg["state"], STATE_FILE) if cfg.get("state") else None


class Refused(Exception):
    """An operation the node's state refuses (exit 1) or a usage error the
    program finds (exit 2: an unknown job, stream, connection or option)."""

    def __init__(self, message, code=EXIT_REFUSED):
        super().__init__(message)
        self.message, self.code = message, code


# --- the live state ------------------------------------------------------------
class LiveState:
    """Held jobs, paused streams (by initial key), the maintenance and its
    mode, repointed connections, the freeze and the deployed release."""

    def __init__(self, path=None):
        self.path = path
        self.held = set()
        self.paused = set()
        self.maintenance = None         # None, "refuse" or "hold"
        self.timeout = DEFAULT_HOLD     # hold's
        self.repointed = {}             # connection -> node
        self.frozen = False
        self.release = None

    @classmethod
    def load(cls, path):
        """The state saved at `path`; a fresh one when there is none. A file
        that does not parse is reported on standard error (the container's
        log) and left for the GM; the program starts from a fresh state."""
        state = cls(path)
        if not path:
            return state
        try:
            with open(path, encoding="utf-8") as f:
                doc = json.load(f)
            state.held = set(doc.get("held_jobs", []))
            state.paused = set(doc.get("paused_streams", []))
            state.maintenance = doc.get("maintenance") if doc.get("maintenance") in ("refuse", "hold") else None
            state.timeout = float(doc.get("maintenance_timeout", DEFAULT_HOLD))
            state.repointed = {str(k): str(v) for k, v in (doc.get("repointed") or {}).items()}
            state.frozen = bool(doc.get("frozen", False))
            state.release = doc.get("release") or None
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            print(f"gm-scheduler: {path}: the live state does not load ({exc}); starting from none",
                  file=sys.stderr, flush=True)
            return cls(path)
        return state

    def save(self):
        if not self.path:
            return
        doc = {"held_jobs": sorted(self.held), "paused_streams": sorted(self.paused),
               "maintenance": self.maintenance, "maintenance_timeout": self.timeout,
               "repointed": dict(sorted(self.repointed.items())), "frozen": self.frozen, "release": self.release}
        try:
            write_atomic(self.path, json.dumps(doc, indent=1) + "\n", 0o640)
        except OSError as exc:
            print(f"gm-scheduler: cannot write {self.path}: {exc}", file=sys.stderr, flush=True)

    def lines(self, running):
        def names(values):
            return ",".join(sorted(values)) or "-"
        return [f"program {'running' if running else 'idle'}",
                f"held-jobs {names(self.held)}",
                f"paused-streams {names(self.paused)}",
                f"maintenance {self.maintenance or 'off'}",
                f"maintenance-timeout {self.timeout:g}",
                f"repointed {names(f'{c}={n}' for c, n in self.repointed.items())}",
                f"frozen {'yes' if self.frozen else 'no'}",
                f"release {self.release or 'none'}"]


# --- the program's half ----------------------------------------------------------
class Controller:
    """Runs one request in the program's event loop. `send(dict)` answers:
    `{"ack": true}` once a run on request started, then `{"exit": n,
    "line": ...}` or `{"exit": n, "error": ...}`; `status` answers
    `{"exit": 0, "lines": [...]}`."""

    def __init__(self, sched):
        self.s = sched

    async def handle(self, req, send):
        op = req.get("op") if isinstance(req, dict) else None
        args = req.get("args") if isinstance(req, dict) else None
        if op not in OPERATIONS or not isinstance(args, dict):
            await send({"exit": EXIT_USAGE, "error": f"unknown operation {op!r}"})
            return
        if op == "status":
            await send({"exit": EXIT_DONE, "lines": self.s.live.lines(self.s.running)})
            return
        handler = getattr(self, "op_" + op.replace("-", "_"))
        try:
            fields, message, code, error = await handler(args, send)
        except Refused as r:
            self.s.log.write("control", ("op", op), ("status", "refused"), ("message", r.message))
            await send({"exit": r.code, "error": r.message})
            return
        except (KeyError, TypeError, ValueError) as exc:
            message = f"malformed request: {type(exc).__name__}"
            self.s.log.write("control", ("op", op), ("status", "refused"), ("message", message))
            await send({"exit": EXIT_USAGE, "error": message})
            return
        extra = [("message", message)] if message else []
        line = self.s.log.write("control", ("op", op), ("status", "done"), *fields, *extra)
        if code == EXIT_DONE:
            await send({"exit": EXIT_DONE, "line": line.split(" ", 1)[1]})
        else:
            await send({"exit": code, "error": error, "line": line.split(" ", 1)[1]})

    # --- jobs ----------------------------------------------------------------------
    def job(self, name):
        for job in self.s.jobs:
            if job.name == name:
                return job
        raise Refused(f"job {name} is not in jobs.yaml", EXIT_USAGE)

    async def op_run_job(self, args, send):
        s = self.s
        job = self.job(args["job"])
        options = {str(k): v for k, v in (args.get("options") or {}).items()}
        hosts = {str(k): str(v) for k, v in (args.get("on") or {}).items()}
        entry = s.repo.get(job.key) if job.key in s.repo else None
        if options and getattr(entry, "options", None) is None:
            raise Refused(f"key {job.key} takes no options", EXIT_USAGE)
        names = set(job.connections.values()) if job.connections is not None else {job.connection}
        for cname, node in hosts.items():
            if cname not in names:
                raise Refused(f"job {job.name} uses no connection {cname}", EXIT_USAGE)
            if not NODE_RE.match(node):
                raise Refused(f"--on {cname}={node}: not a node name", EXIT_USAGE)
        if not s.running:
            raise Refused("the scheduler is not running its schedule (idle)")
        running = s.job_running.get(job.name)
        if running is not None and not running.done():
            raise Refused(f"job {job.name} is already running")
        await send({"ack": True})
        result = await s.request_run(job, options, hosts)
        fields = [("job", job.name), ("result", result)]
        if hosts:
            fields.append(("on", ",".join(f"{c}:{n}" for c, n in sorted(hosts.items()))))
        if options:
            fields.append(("options", " ".join(f"{k}={v}" for k, v in sorted(options.items()))))
        if result == "ok":
            return fields, None, EXIT_DONE, None
        return fields, None, EXIT_REFUSED, f"job {job.name}: the run ended in {result}"

    async def op_hold_jobs(self, args, send):
        names = [str(n) for n in args["jobs"]]
        for n in names:
            self.job(n)
        live = self.s.live
        already = set(names) <= live.held
        live.held |= set(names)
        live.save()
        return [("jobs", ",".join(names))], "already" if already else None, EXIT_DONE, None

    async def op_release_jobs(self, args, send):
        names = [str(n) for n in args["jobs"]]
        live = self.s.live
        for n in names:
            if n not in live.held:
                self.job(n)
        already = not (set(names) & live.held)
        live.held -= set(names)
        live.save()
        return [("jobs", ",".join(names))], "already" if already else None, EXIT_DONE, None

    # --- streams -------------------------------------------------------------------
    def stream_keys(self, args):
        every = {st.initial_key for st in self.s.schedule.streams}
        keys = [str(k) for k in args.get("streams") or []]
        for k in keys:
            if k not in every:
                raise Refused(f"no stream starts with key {k}", EXIT_USAGE)
        return (set(keys) if keys else every), (",".join(keys) if keys else "all")

    async def op_pause_streams(self, args, send):
        keys, named = self.stream_keys(args)
        live = self.s.live
        already = keys <= live.paused
        live.paused |= keys
        live.save()
        return [("streams", named)], "already" if already else None, EXIT_DONE, None

    async def op_resume_streams(self, args, send):
        keys, named = self.stream_keys(args)
        live = self.s.live
        already = not (keys & live.paused)
        live.paused -= keys
        live.save()
        return [("streams", named)], "already" if already else None, EXIT_DONE, None

    # --- the freeze ----------------------------------------------------------------
    async def op_freeze_releases(self, args, send):
        live = self.s.live
        already, live.frozen = live.frozen, True
        live.save()
        return [], "already" if already else None, EXIT_DONE, None

    async def op_unfreeze_releases(self, args, send):
        live = self.s.live
        already, live.frozen = not live.frozen, False
        live.save()
        return [], "already" if already else None, EXIT_DONE, None

    # --- the maintenance -----------------------------------------------------------
    async def op_maintenance_on(self, args, send):
        mode = args["mode"]
        if mode not in ("refuse", "hold"):
            raise Refused(f"maintenance mode {mode}: refuse or hold", EXIT_USAGE)
        timeout = float(args.get("timeout") or DEFAULT_HOLD)
        if not 0 < timeout <= MAX_HOLD:
            raise Refused(f"timeout={timeout:g}: seconds, above 0 and at most {MAX_HOLD:g}", EXIT_USAGE)
        live = self.s.live
        already = live.maintenance == mode and (mode == "refuse" or live.timeout == timeout)
        live.maintenance = mode
        if mode == "hold":
            live.timeout = timeout
        live.save()
        fields = [("mode", mode)] + ([("timeout", f"{timeout:g}s")] if mode == "hold" else [])
        return fields, "already" if already else None, EXIT_DONE, None

    async def op_maintenance_off(self, args, send):
        live = self.s.live
        already = live.maintenance is None
        live.maintenance = None
        live.save()
        self.s.open_gate()
        return [], "already" if already else None, EXIT_DONE, None


async def serve(controller, path):
    """The control socket at `path`, 0600 (the program's account; root);
    one JSON request a connection, answered by JSON lines."""

    async def handle(reader, writer):
        async def send(msg):
            try:
                writer.write((json.dumps(msg) + "\n").encode())
                await writer.drain()
            except (ConnectionError, OSError):
                pass  # the caller went away; the operation stands
        try:
            line = await asyncio.wait_for(reader.readline(), 10)
            try:
                req = json.loads(line.decode("utf-8"))
            except ValueError:
                await send({"exit": EXIT_USAGE, "error": "malformed request"})
                return
            await controller.handle(req, send)
        except (asyncio.TimeoutError, ConnectionError, OSError):
            pass
        finally:
            writer.close()

    try:
        os.unlink(path)
    except FileNotFoundError:
        pass
    old = os.umask(0o177)
    try:
        server = await asyncio.start_unix_server(handle, path=path)
    finally:
        os.umask(old)
    os.chmod(path, 0o600)
    return server


# --- the client's half (the wrapper, as root) -------------------------------------
class Usage(Exception):
    pass


def _names(values, what, pattern):
    for v in values:
        if not pattern.match(v):
            raise Usage(f"{what} {v!r}: not a valid name")
    return list(values)


def _value(text):
    """`<name>=<value>`'s value: a whole number, a decimal, or the text."""
    if re.fullmatch(r"-?[0-9]+", text):
        return int(text)
    if re.fullmatch(r"-?[0-9]+\.[0-9]+", text):
        return float(text)
    return text


def parse(argv):
    """argv (after the program's name) -> (operation, args); raises Usage."""
    if not argv:
        raise Usage(f"usage: {ME} <operation> [<argument>...]; operations: {', '.join(OPERATIONS)}")
    op, rest = argv[0], list(argv[1:])
    if op not in OPERATIONS:
        raise Usage(f"unknown operation {op}; operations: {', '.join(OPERATIONS)}")
    if op == "run-job":
        if not rest or rest[0].startswith("-") or "=" in rest[0]:
            raise Usage(f"usage: {ME} run-job <job> [--on <connection>=<node>]... [<name>=<value>]...")
        job, on, options, i = rest[0], {}, {}, 1
        _names([job], "job", JOB_RE)
        while i < len(rest):
            a = rest[i]
            if a == "--on":
                if i + 1 >= len(rest) or "=" not in rest[i + 1]:
                    raise Usage("--on <connection>=<node>")
                c, _, n = rest[i + 1].partition("=")
                if not CONN_RE.match(c) or not NODE_RE.match(n):
                    raise Usage(f"--on {rest[i + 1]}: <connection>=<node>")
                on[c] = n
                i += 2
                continue
            name, eq, value = a.partition("=")
            if not eq or not OPTION_RE.match(name):
                raise Usage(f"{a}: <name>=<value>, a name of lowercase letters, digits and '_'")
            options[name] = _value(value)
            i += 1
        return op, {"job": job, "on": on, "options": options}
    if op in ("pause-streams", "resume-streams"):
        return op, {"streams": _names(rest, "stream", KEY_RE)}
    if op in ("hold-jobs", "release-jobs"):
        if not rest:
            raise Usage(f"usage: {ME} {op} <job>...")
        return op, {"jobs": _names(rest, "job", JOB_RE)}
    if op == "maintenance-on":
        if not 1 <= len(rest) <= 2 or rest[0] not in ("refuse", "hold"):
            raise Usage(f"usage: {ME} maintenance-on refuse|hold [timeout=<seconds>]")
        args = {"mode": rest[0]}
        if len(rest) == 2:
            m = re.fullmatch(r"timeout=([0-9]+(?:\.[0-9]+)?)s?", rest[1])
            if not m or rest[0] != "hold":
                raise Usage("timeout=<seconds>, with hold only")
            args["timeout"] = float(m.group(1))
        return op, args
    if rest:
        raise Usage(f"usage: {ME} {op} (no arguments)")
    return op, {}


class NotRunning(Exception):
    pass


class Unconfirmed(Exception):
    pass


def request(path, req, confirm=CONFIRM):
    """Sends one request; returns the program's last answer. A run on
    request is acknowledged within `confirm`, then waited for."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(confirm)
    try:
        try:
            s.connect(path)
        except (FileNotFoundError, ConnectionRefusedError):
            raise NotRunning() from None
        except socket.timeout:
            raise Unconfirmed() from None
        s.sendall((json.dumps(req) + "\n").encode())
        f = s.makefile("r", encoding="utf-8")
        try:
            line = f.readline()
            msg = json.loads(line) if line else None
            if isinstance(msg, dict) and msg.get("ack"):
                s.settimeout(None)
                line = f.readline()
                msg = json.loads(line) if line else None
        except socket.timeout:
            raise Unconfirmed() from None
        except ValueError:
            msg = None
        if not isinstance(msg, dict) or "exit" not in msg:
            raise Unconfirmed()
        return msg
    finally:
        s.close()


def err(text):
    print(f"{ME}: {text}", file=sys.stderr, flush=True)


def main(argv, cfg):
    """The wrapper's command; returns its exit code."""
    if os.geteuid() != 0:
        err("root only")
        return EXIT_USAGE
    try:
        op, args = parse(argv)
    except Usage as exc:
        err(str(exc))
        return EXIT_USAGE
    path = socket_path(cfg)
    try:
        msg = run_operation(path, op, args, cfg)
    except NotRunning:
        err("the scheduler program is not running")
        return EXIT_REFUSED
    except Unconfirmed:
        err(f"the scheduler did not confirm within {CONFIRM:g}s: the outcome is unknown")
        return EXIT_UNCONFIRMED
    code = msg.get("exit")
    if code == EXIT_DONE:
        for line in msg.get("lines") or [msg.get("line", "")]:
            print(line)
        return EXIT_DONE
    err(msg.get("error") or "refused")
    return code if code in (EXIT_REFUSED, EXIT_USAGE, EXIT_UNCONFIRMED) else EXIT_REFUSED


def run_operation(path, op, args, cfg):
    return request(path, {"op": op, "args": args})
