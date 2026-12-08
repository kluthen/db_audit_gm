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
O357) / `maintenance-off`; `deploy-release <release> [--scheduled]`;
`repoint <connection> <node>`; `status`, the live state one `<name>
<value>` line each (read only, not logged).

v1.3 (capture W1 §1.6, specs/versions/v1.3/interfaces.md): `stage-password
<connection> <node>`, the password on standard input, read by the wrapper
and checked against PASSWORD_RE, kept by the program as the one staged for
that connection and node; it touches no open session. Once the program has
confirmed, the wrapper rewrites /run/gm-scheduler/passwords (root's, 0600 in
a 0700 directory), whose lines the run script passes on the program's
standard input at its next start; `/run` is emptied at each container
start. `repoint` takes the password staged for the node, else the one last
used there, else the current one, and says which (`password=staged|last|
current`). No password is ever logged, answered, or written to the live
state.

`deploy-release` is the one operation whose files the wrapper itself
handles, as root: it asks the program first (`prepare`: a `--scheduled`
deploy is refused while the node's releases are frozen), keeps the
current repository and jobs.yaml in memory, puts the release's
(`/opt/gm/releases/<release>/`, panel-interfaces.md 5.2) in their place,
restores the write policy's owner and modes, and runs
`gm-reload-scheduler`'s checks (`check` as `scheduler`, `check-keys` as
root). On a refusal it puts the previous files back and tells the program
(`abort`, logged as refused, exit 1); otherwise the program reloads
(`commit`), and when its reload refuses the files, they are put back too.
Every file is read and written through directory descriptors, never
through a symbolic link: the repository and jobs directories are the
player's to write on a fixable node.
"""

import asyncio
import json
import os
import re
import socket
import stat
import subprocess
import sys

EXIT_DONE, EXIT_REFUSED, EXIT_USAGE, EXIT_UNCONFIRMED = 0, 1, 2, 3
CONFIRM = 15.0                  # seconds: every operation but run-job's wait for its run
DEFAULT_HOLD = 30.0             # seconds: maintenance-on hold's default timeout
MAX_HOLD = 3600.0
STATE_FILE = "control.json"
SOCKET_NAME = "control.sock"
OPERATIONS = ("run-job", "pause-streams", "resume-streams", "hold-jobs", "release-jobs", "freeze-releases",
              "unfreeze-releases", "maintenance-on", "maintenance-off", "deploy-release", "repoint",
              "stage-password", "status")
RELEASES_DIR = "/opt/gm/releases"
RELEASE_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
REPOSITORY_SUBDIRS = ("builders", "scripts")
JOB_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")                      # jobs.NAME_RE
KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")
NODE_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$")
OPTION_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
CONN_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
# A staged password (v1.3 capture W1 §1.5; the same in tools/gm/panel.py): 8 to 100
# printable ASCII characters, no whitespace, ':' or '\'.
PASSWORD_RE = re.compile(r"^[\x21-\x39\x3b-\x5b\x5d-\x7e]{8,100}$")
PASSWORD_MAX = 4096             # bytes the wrapper reads from standard input
PASSWORD_PROBLEM = ("stage-password: the password on standard input is not 8 to 100 printable characters "
                    "without whitespace, ':' or '\\'")
PASSWORDS_FILE = "/run/gm-scheduler/passwords"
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

    def lines(self, running, staged=()):
        """The status lines; `staged`: the (connection, node) pairs a password
        is staged for, names only (v1.3 capture W1 §1.6)."""
        def names(values):
            return ",".join(sorted(values)) or "-"
        return [f"program {'running' if running else 'idle'}",
                f"held-jobs {names(self.held)}",
                f"paused-streams {names(self.paused)}",
                f"maintenance {self.maintenance or 'off'}",
                f"maintenance-timeout {self.timeout:g}",
                f"repointed {names(f'{c}={n}' for c, n in self.repointed.items())}",
                f"staged-passwords {names(f'{c}={n}' for c, n in staged)}",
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
            await send({"exit": EXIT_DONE, "lines": self.s.live.lines(self.s.running, self.s.staged)})
            return
        handler = getattr(self, "op_" + op.replace("-", "_"))
        try:
            result = await handler(args, send)
            if result is None:                   # a deploy's `prepare`: allowed, nothing done yet
                await send({"exit": EXIT_DONE})
                return
            fields, message, code, error = result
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

    # --- releases ------------------------------------------------------------------
    async def op_deploy_release(self, args, send):
        """The program's half of a deploy, in the phases the wrapper runs:
        `prepare` (a scheduled release refused while frozen), `commit` (the
        release's files are in place and checked: reload them), `abort`
        (the wrapper put the previous files back: log why)."""
        s, live = self.s, self.s.live
        release, phase, scheduled = str(args["release"]), args["phase"], bool(args.get("scheduled"))
        if not RELEASE_RE.match(release):
            raise Refused(f"release {release!r}: not a valid name", EXIT_USAGE)
        if phase in ("prepare", "commit") and scheduled and live.frozen:
            raise Refused(f"release {release}: the node's releases are frozen")
        if phase == "prepare":
            return None
        if phase == "abort":
            raise Refused(f"release {release}: {args.get('message') or 'refused'}; the previous files are back")
        if phase != "commit":
            raise Refused(f"deploy-release: unknown phase {phase}", EXIT_USAGE)
        if not s.reload():
            raise Refused(f"release {release}: refused by the reload; the previous files are put back")
        already = live.release == release
        live.release = release
        live.save()
        fields = [("release", release)] + ([("scheduled", "yes")] if scheduled else [])
        return fields, "already" if already else None, EXIT_DONE, None

    # --- connections ---------------------------------------------------------------
    async def op_repoint(self, args, send):
        s = self.s
        cname, node = str(args["connection"]), str(args["node"])
        if cname not in s.schedule.connections:
            raise Refused(f"no connection {cname} in the schedule", EXIT_USAGE)
        if not NODE_RE.match(node):
            raise Refused(f"{node}: not a node name", EXIT_USAGE)
        changed, rule = await s.repoint(cname, node)
        return ([("connection", cname), ("node", node), ("password", rule)], None if changed else "already",
                EXIT_DONE, None)

    async def op_stage_password(self, args, send):
        """The password staged for a connection and a node (v1.3 capture W1
        §1.6): kept, replacing an earlier one; no session touched."""
        s = self.s
        cname, node, password = str(args["connection"]), str(args["node"]), str(args["password"])
        c = s.schedule.connections.get(cname)
        if c is None:
            raise Refused(f"no connection {cname} in the schedule", EXIT_USAGE)
        if c.http:
            raise Refused(f"{cname} is not an SQL connection", EXIT_USAGE)
        if not NODE_RE.match(node):
            raise Refused(f"{node}: not a node name", EXIT_USAGE)
        if not PASSWORD_RE.fullmatch(password):
            raise Refused(PASSWORD_PROBLEM, EXIT_USAGE)
        s.staged[(cname, node)] = password
        return [("connection", cname), ("node", node)], None, EXIT_DONE, None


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
    if op == "deploy-release":
        flags = [a for a in rest if a.startswith("-")]
        names = [a for a in rest if not a.startswith("-")]
        if len(names) != 1 or set(flags) - {"--scheduled"}:
            raise Usage(f"usage: {ME} deploy-release <release> [--scheduled]")
        _names(names, "release", RELEASE_RE)
        return op, {"release": names[0], "scheduled": "--scheduled" in flags}
    if op == "repoint":
        if len(rest) != 2:
            raise Usage(f"usage: {ME} repoint <connection> <node>")
        _names(rest[:1], "connection", CONN_RE)
        _names(rest[1:], "node", NODE_RE)
        return op, {"connection": rest[0], "node": rest[1]}
    if op == "stage-password":
        if len(rest) != 2:
            raise Usage(f"usage: {ME} stage-password <connection> <node> (the password on standard input)")
        _names(rest[:1], "connection", CONN_RE)
        if not NODE_RE.match(rest[1]):
            raise Usage(f"{rest[1]}: not a node name")
        return op, {"connection": rest[0], "node": rest[1]}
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
    except Usage as exc:
        err(str(exc))
        return EXIT_USAGE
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
    if op == "deploy-release":
        return deploy(path, args, cfg)
    if op == "stage-password":
        return stage_password(path, args)
    return request(path, {"op": op, "args": args})


# --- stage-password: the password, as root (v1.3 capture W1 §1.6) -------------------
def read_password(stream):
    """The password on `stream` (bytes): at most PASSWORD_MAX bytes, one
    trailing newline dropped, checked; raises Usage, never naming it."""
    data = stream.read(PASSWORD_MAX + 1)
    if len(data) > PASSWORD_MAX:
        raise Usage(PASSWORD_PROBLEM)
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError:
        raise Usage(PASSWORD_PROBLEM) from None
    if text.endswith("\n"):
        text = text[:-1]
    if not PASSWORD_RE.fullmatch(text):
        raise Usage(PASSWORD_PROBLEM)
    return text


def write_staged(connection, node, password, path=PASSWORDS_FILE):
    """Rewrites the staged passwords' file (`staged <connection> <node>
    <password>` a line), this pair's line replaced: root's, 0600, in a
    root-only 0700 directory, never through a link; atomically."""
    folder = os.path.dirname(path)
    try:
        os.mkdir(folder, 0o700)
    except FileExistsError:
        pass
    st = os.lstat(folder)
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.geteuid():
        raise OSError(f"{folder} is not a directory of root's")
    os.chmod(folder, 0o700)
    lines = []
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, encoding="ascii") as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        pass
    keep = [l for l in lines if l.split(" ")[:3] != ["staged", connection, node] and l.startswith("staged ")]
    keep.append(f"staged {connection} {node} {password}")
    write_atomic(path, "\n".join(keep) + "\n", 0o600)
    os.chmod(path, 0o600)


def stage_password(path, args, stream=None, passwords_file=None, send=None):
    """The wrapper's `stage-password`: reads and checks the password, asks
    the program, then keeps it for a restart; returns the program's answer."""
    password = read_password(stream if stream is not None else sys.stdin.buffer)
    send = send or request
    msg = send(path, {"op": "stage-password", "args": {**args, "password": password}})
    if msg.get("exit") == EXIT_DONE:
        try:
            write_staged(args["connection"], args["node"], password, passwords_file or PASSWORDS_FILE)
        except OSError as exc:
            err(f"stage-password: staged, but not kept for a restart of the program ({type(exc).__name__})")
    return msg


# --- deploy-release: the files, as root --------------------------------------------
class Snapshot:
    """A repository and a jobs.yaml, read into memory: `queries` (bytes),
    `subdirs` ({builders|scripts: {name: bytes}}), `jobs` (bytes or None)."""

    def __init__(self, queries, subdirs, jobs):
        self.queries, self.subdirs, self.jobs = queries, subdirs, jobs


def _open_dir(name, dir_fd=None):
    return os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=dir_fd)


def _read_file(dfd, name):
    """A regular file's bytes, never through a link; None when there is no
    such regular file."""
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOCTTY, dir_fd=dfd)
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError as exc:
        if exc.errno == 40:          # ELOOP: a link
            return None
        raise
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return None
        with os.fdopen(fd, "rb", closefd=False) as f:
            return f.read()
    finally:
        os.close(fd)


def _remove(dfd, name):
    try:
        st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
    except FileNotFoundError:
        return
    if stat.S_ISDIR(st.st_mode):
        import shutil
        shutil.rmtree(name, dir_fd=dfd)
    else:
        os.unlink(name, dir_fd=dfd)


def _write_file(dfd, name, data):
    """Replaces `name` in the directory by a new regular file (0644, the
    caller's), never writing through what was there."""
    _remove(dfd, name)
    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644, dir_fd=dfd)
    with os.fdopen(fd, "wb") as f:
        f.write(data)


def read_snapshot(repository, jobs_dir, jobs_name="jobs.yaml"):
    """The repository at `repository` (its queries.yaml, and the regular
    files of builders/ and scripts/) and `jobs_dir`'s jobs.yaml."""
    rfd = _open_dir(repository)
    try:
        queries = _read_file(rfd, "queries.yaml")
        subdirs = {}
        for sub in REPOSITORY_SUBDIRS:
            try:
                sfd = _open_dir(sub, rfd)
            except (FileNotFoundError, NotADirectoryError):
                continue
            except OSError as exc:
                if exc.errno == 40:
                    continue
                raise
            try:
                files = {}
                for entry in sorted(os.listdir(sfd)):
                    data = _read_file(sfd, entry)
                    if data is not None:
                        files[entry] = data
                subdirs[sub] = files
            finally:
                os.close(sfd)
    finally:
        os.close(rfd)
    jobs = None
    if jobs_dir is not None:
        jfd = _open_dir(jobs_dir)
        try:
            jobs = _read_file(jfd, jobs_name)
        finally:
            os.close(jfd)
    return Snapshot(queries, subdirs, jobs)


def write_snapshot(snap, repository, jobs_dir, jobs_name="jobs.yaml"):
    """Puts `snap` in place: queries.yaml, builders/ and scripts/ emptied
    and filled with its files, jobs.yaml when it holds one (left as it is
    otherwise)."""
    rfd = _open_dir(repository)
    try:
        if snap.queries is None:
            _remove(rfd, "queries.yaml")
        else:
            _write_file(rfd, "queries.yaml", snap.queries)
        for sub in REPOSITORY_SUBDIRS:
            try:
                st = os.stat(sub, dir_fd=rfd, follow_symlinks=False)
                if not stat.S_ISDIR(st.st_mode):
                    os.unlink(sub, dir_fd=rfd)
                    raise FileNotFoundError
            except FileNotFoundError:
                os.mkdir(sub, 0o755, dir_fd=rfd)
            sfd = _open_dir(sub, rfd)
            try:
                for entry in os.listdir(sfd):
                    _remove(sfd, entry)
                for name, data in sorted(snap.subdirs.get(sub, {}).items()):
                    _write_file(sfd, name, data)
            finally:
                os.close(sfd)
    finally:
        os.close(rfd)
    if snap.jobs is not None:
        jfd = _open_dir(jobs_dir)
        try:
            _write_file(jfd, jobs_name, snap.jobs)
        finally:
            os.close(jfd)


def release_snapshot(release, root=RELEASES_DIR):
    """The release's folder on the node, read; raises Usage when there is no
    such release (no `<root>/<release>/queries.yaml`)."""
    if not RELEASE_RE.match(release):
        raise Usage(f"release {release!r}: not a valid name")
    folder = os.path.join(root, release)
    try:
        snap = read_snapshot(folder, folder)
    except (FileNotFoundError, NotADirectoryError):
        snap = None
    except OSError as exc:
        raise Usage(f"release {release}: {folder} cannot be read ({exc.strerror})") from None
    if snap is None or snap.queries is None:
        raise Usage(f"no release {release} on this node (no {folder}/queries.yaml)")
    return snap


def restore_modes(cfg):
    """The write policy's owner and modes on the files just written
    (gm_scheduler.policy, as gm-reload-scheduler's first step)."""
    from . import policy as wp
    pol, overrides = wp.read_policy()
    wp.restore(pol, overrides, repository=cfg["repository"], jobs=os.path.dirname(cfg["jobs"]))


def reload_checks(cfg):
    """gm-reload-scheduler's checks on the files in place: `check` as
    `scheduler`, then `check-keys` as root; the problems, one a line (none:
    an empty list)."""
    runs = (["runuser", "-u", "scheduler", "--", "env", "HOME=/var/lib/scheduler",
             "python3", "-I", "-m", "gm_scheduler", "check"],
            ["python3", "-I", "-m", "gm_scheduler", "check-keys"])
    for argv in runs:
        p = subprocess.run(argv, capture_output=True, text=True, cwd="/", timeout=60)
        if p.returncode != 0:
            return [l for l in (p.stdout + p.stderr).splitlines() if l.strip()] or [f"{argv[-1]}: exit {p.returncode}"]
    return []


def deploy(path, args, cfg, releases=RELEASES_DIR, checks=reload_checks, restore=restore_modes, send=None):
    """The wrapper's `deploy-release`: returns the program's last answer;
    raises Usage (no such release), NotRunning, Unconfirmed. `send(path,
    request)`: how a request reaches the program (`request`)."""
    send = send or request
    release = args["release"]
    snap = release_snapshot(release, releases)
    req = {"op": "deploy-release", "args": {"release": release, "scheduled": bool(args.get("scheduled"))}}

    def ask(phase, **extra):
        return send(path, {"op": req["op"], "args": {**req["args"], "phase": phase, **extra}})

    msg = ask("prepare")
    if msg.get("exit") != EXIT_DONE:
        return msg
    jobs_dir = os.path.dirname(cfg["jobs"])
    jobs_name = os.path.basename(cfg["jobs"])
    previous = read_snapshot(cfg["repository"], jobs_dir, jobs_name)

    def put_back():
        write_snapshot(previous, cfg["repository"], jobs_dir, jobs_name)
        restore(cfg)

    try:
        write_snapshot(snap, cfg["repository"], jobs_dir, jobs_name)
        restore(cfg)
        problems = checks(cfg)
    except Exception as exc:  # the files could not be put in place: the previous ones go back
        put_back()
        return ask("abort", message=f"the files could not be put in place ({type(exc).__name__})")
    if problems:
        put_back()
        msg = ask("abort", message="refused by the reload's checks")
        msg["error"] = f"{msg.get('error')}: {'; '.join(problems)}"
        return msg
    msg = ask("commit")
    if msg.get("exit") != EXIT_DONE:
        put_back()
    return msg
