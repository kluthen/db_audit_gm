"""The request machinery: kinds, their spools, the claim and the state written back.

v1.1 master spec 8.5; the interface is v1.1's capture W2, §6, the events
file §5.2. Kind-agnostic: a kind's own
module registers it (its name, its spool and state file on the node, its
events file in the local implementation, the argument its events copy, a
handler per verb) and runs its own loop, which claims its requests, runs
them and writes its state file back through a `Spool`.

- **A request** is one JSON file `<id>.json`: `kind`, `id`, `verb`, `args`,
  `origin`, `written_at`, in that order and no other (W2 §6.1). The node's
  root wrapper writes it into `<spool>/requests/`; `Spool.submit` writes
  the GM's into `<local implementation>/spool/<kind>/requests/`.
- **The claim** renames each file into `processing/` beside `requests/`
  (one exec on the node; locally on the GM side), checks it again, and
  records a `request` event for each valid one, or a `refused` outcome
  for the others. A claimed request stays in `processing/` until
  `finish`; a loop's start fails one interrupted after its request
  event, and never applies it twice (spec D702).
- **Events** are appended, one per line (`- ` and one-line JSON), under
  an exclusive lock, never rewritten; `seq` and `at` (the kind's game
  clock) are filled in here.
- **The state file** is written whole, as root on the node, through a
  temporary file renamed over it.
"""

import base64
import datetime
import fcntl
import json
import os
import re
import secrets
import shlex
import sys
import threading
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping, Optional

KIND_RE = re.compile(r"^[a-z][a-z0-9-]{0,30}$")
ID_RE = re.compile(r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}$")
NAME_RE = re.compile(r"^[a-z0-9._-]{1,63}$")
INSTANT_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")
# A request file's name: <id>.json, as a shell pattern (the claim ignores any other name).
ID_GLOB = "[0-9]" * 8 + "T" + "[0-9]" * 6 + "Z-" + "[0-9a-f]" * 6 + ".json"
KEYS = ("kind", "id", "verb", "args", "origin", "written_at")
ORIGINS = ("cli", "console", "gm")
GM_ORIGIN = "gm"
MAX_BYTES = 4096
VALUE_ARG = "value"                 # the one argument that is a value, not a name (W2 §6.1)
VALUE_MAX = 256
REQUESTS_DIR, PROCESSING_DIR = "requests", "processing"
GM_SPOOL_DIR = "spool"              # <local implementation>/spool/<kind>/
NODE, GM = "node", "gm"             # Request.side: the spool a request was claimed from
DONE, REFUSED, FAILED = "done", "refused", "failed"
INTERRUPTED = "interrupted: the provider restarted before applying it; submit it again"
INTERNAL_ERROR = "internal error"


class Refusal(Exception):
    """Raised by a handler to refuse; str(exc) is the event's message."""


class Malformed(ValueError):
    """A request outside the syntax of W2 §6.1; str(exc) is the reason."""


@dataclass(frozen=True)
class Request:
    kind: str
    id: str
    verb: str
    args: dict            # as in the file (strings; an object argument an object of strings)
    origin: str           # cli | console | gm
    written_at: str
    side: str             # "node" or "gm": the spool it was claimed from


@dataclass(frozen=True)
class Outcome:
    outcome: str          # done | refused | failed
    message: str = ""
    fields: dict = field(default_factory=dict)   # merged into the outcome event


def done(message="", **fields):
    return Outcome(DONE, message, fields)


def refused(message):
    return Outcome(REFUSED, message)


def failed(message, **fields):
    return Outcome(FAILED, message, fields)


@dataclass(frozen=True)
class Kind:
    name: str             # [a-z][a-z0-9-]{0,30}: the requests' "kind"
    spool: str            # on the node: the kind's spool directory
    state_path: str       # on the node: the state file's path
    events_file: str      # in the local implementation: the events file's name
    subject: Optional[str]   # the argument copied onto every request and outcome event
    handlers: Mapping[str, Callable]   # verb -> handler(request, context) -> Outcome


_REGISTRY = {}
_REGISTRY_LOCK = threading.Lock()


def register(kind):
    """Add `kind` to the registry and return it. ValueError for a name
    outside the pattern, a name already registered, or a spool, state path
    or events file another kind holds."""
    if not isinstance(kind, Kind):
        raise ValueError(f"{kind!r} is not a Kind")
    if not isinstance(kind.name, str) or not KIND_RE.match(kind.name):
        raise ValueError(f"kind name {kind.name!r} is outside [a-z][a-z0-9-]{{0,30}}")
    with _REGISTRY_LOCK:
        if kind.name in _REGISTRY:
            raise ValueError(f"kind {kind.name} is already registered")
        for other in _REGISTRY.values():
            for what in ("spool", "state_path", "events_file"):
                if getattr(other, what) == getattr(kind, what):
                    raise ValueError(f"kind {kind.name}: its {what.replace('_', ' ')} "
                                     f"{getattr(kind, what)} is kind {other.name}'s")
        _REGISTRY[kind.name] = kind
    return kind


def registered(name):
    """The kind registered under `name`; KeyError when there is none."""
    with _REGISTRY_LOCK:
        if name not in _REGISTRY:
            raise KeyError(f"no kind {name!r} is registered")
        return _REGISTRY[name]


# --- The syntax (W2 §6.1) ----------------------------------------------------

def _printable_value(text):
    return isinstance(text, str) and 1 <= len(text) <= VALUE_MAX \
        and all(ch.isprintable() for ch in text)


def _check_args(args):
    if not isinstance(args, dict):
        raise Malformed("args is not an object")
    for key, value in args.items():
        if not NAME_RE.match(key):
            raise Malformed(f"argument {key!r} is not a name")
        if isinstance(value, dict):
            for name, item in value.items():
                if not NAME_RE.match(name):
                    raise Malformed(f"{key}: {name!r} is not a name")
                if not _printable_value(item):
                    raise Malformed(f"{key}.{name}: 1 to {VALUE_MAX} printable characters")
        elif key == VALUE_ARG:
            if not _printable_value(value):
                raise Malformed(f"{VALUE_ARG}: 1 to {VALUE_MAX} printable characters")
        elif not isinstance(value, str) or not NAME_RE.match(value):
            raise Malformed(f"{key}: {value!r} is not a name")


def parse(raw, file_id=None):
    """The request a file holds, as a mapping, after the syntax checks of
    W2 §6.1, but for its kind and verb, which the claim checks against the
    spool's kind. Malformed with the reason otherwise."""
    if len(raw) > MAX_BYTES:
        raise Malformed(f"more than {MAX_BYTES} bytes")
    try:
        data = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
    except (UnicodeDecodeError, ValueError):
        raise Malformed("not UTF-8 JSON") from None
    if not isinstance(data, dict):
        raise Malformed("not a JSON object")
    if tuple(data) != KEYS:
        raise Malformed(f"its keys are not {', '.join(KEYS)}, in that order")
    if not isinstance(data["kind"], str) or not KIND_RE.match(data["kind"]):
        raise Malformed(f"kind {data['kind']!r} is not a kind's name")
    if not isinstance(data["id"], str) or not ID_RE.match(data["id"]):
        raise Malformed(f"id {data['id']!r} is not <yyyymmddThhmmssZ>-<6 hex>")
    if file_id is not None and data["id"] != file_id:
        raise Malformed(f"id {data['id']} is not the file's name ({file_id}.json)")
    if not isinstance(data["verb"], str) or not NAME_RE.match(data["verb"]):
        raise Malformed(f"verb {data['verb']!r} is not a name")
    _check_args(data["args"])
    if data["origin"] not in ORIGINS:
        raise Malformed(f"origin {data['origin']!r} is not {', '.join(ORIGINS)}")
    if not isinstance(data["written_at"], str) or not INSTANT_RE.match(data["written_at"]):
        raise Malformed(f"written_at {data['written_at']!r} is not a UTC instant")
    return data


def _loose(raw):
    """What can be read of a file the claim refuses: its JSON object, or {}."""
    try:
        data = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
    except (UnicodeDecodeError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def new_id(now=None):
    """`<UTC yyyymmddThhmmssZ>-<6 lowercase hex>`."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return f"{now.strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(3)}"


def _event_line(event):
    return "- " + json.dumps(event, ensure_ascii=False) + "\n"


def read_events(path):
    """The events of a file in the events file's format, oldest first."""
    path = Path(path)
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("- "):
            out.append(json.loads(line[2:]))
    return out


# The order of an event's keys (W2 §5.1); a kind's own fields come after.
_EVENT_HEAD = ("seq", "at", "event", "request", "verb", "origin")
_EVENT_TAIL = ("args", "outcome", "status", "message")


class Spool:
    """A kind bound to one game: its spool on `node` and on the GM side,
    its events file, its state file. Every method is safe to call from
    several threads of one process; a kind has one loop, in one process."""

    def __init__(self, kind, ldir, node, clock, runner=None):
        self.kind = kind if isinstance(kind, Kind) else registered(kind)
        self.ldir = Path(ldir)
        self.node = node
        self.clock = clock
        self.runner = runner or self._exec
        self.gm_dir = self.ldir / GM_SPOOL_DIR / self.kind.name
        self.events_path = self.ldir / self.kind.events_file
        self._lock_path = self.ldir / f".{self.kind.events_file}.lock"
        self._events_lock = threading.Lock()
        self._claim_lock = threading.Lock()
        self._recovered = {NODE: False, GM: False}

    # --- the node --------------------------------------------------------

    def _exec(self, script, stdin):
        from . import execnode
        return execnode.exec_node(self.ldir, self.node, "root", stdin=stdin,
                                  argv=("sh", "-c", script))

    def _run_node(self, script, stdin=""):
        """`(ok, stdout)`; a line on stderr when the exec fails."""
        try:
            result = self.runner(script, stdin)
        except Exception as exc:        # the node down, restarting, or gone
            print(f"{self.kind.name}: node {self.node}: {exc}", file=sys.stderr)
            return False, ""
        if result.returncode != 0:
            detail = " ".join((result.stderr or "").split()) or f"exit status {result.returncode}"
            print(f"{self.kind.name}: node {self.node}: {detail}", file=sys.stderr)
            return False, ""
        return True, result.stdout or ""

    def _claim_script(self, recover):
        d = shlex.quote(self.kind.spool)
        lines = [
            f"d={d}",
            f'[ -d "$d/{REQUESTS_DIR}" ] || exit 0',
            f'mkdir -p -m 0700 "$d/{PROCESSING_DIR}" || exit 1',
        ]
        if recover:
            lines += [
                f'for f in "$d"/{PROCESSING_DIR}/{ID_GLOB}; do',
                '  [ -f "$f" ] || continue',
                "  printf 'old %s ' \"${f##*/}\"",
                f'  head -c {MAX_BYTES + 1} "$f" | base64 -w0; echo',
                "done",
            ]
        lines += [
            f'for f in "$d"/{REQUESTS_DIR}/{ID_GLOB}; do',
            '  [ -f "$f" ] || continue',
            '  n=${f##*/}',
            f'  mv "$f" "$d/{PROCESSING_DIR}/$n" || continue',
            "  printf 'new %s ' \"$n\"",
            f'  head -c {MAX_BYTES + 1} "$d/{PROCESSING_DIR}/$n" | base64 -w0; echo',
            "done",
        ]
        return "\n".join(lines) + "\n"

    def _claim_node(self, recover):
        """`(ok, [(old?, id, raw)])` from one exec on the node."""
        ok, out = self._run_node(self._claim_script(recover))
        if not ok:
            return False, []
        files = []
        for line in out.splitlines():
            parts = line.split(" ")
            if len(parts) < 2 or parts[0] not in ("old", "new") or not parts[1].endswith(".json"):
                continue
            ident = parts[1][:-len(".json")]
            if not ID_RE.match(ident):
                continue
            try:
                raw = base64.b64decode(parts[2] if len(parts) > 2 else "", validate=True)
            except ValueError:
                raw = b""
            files.append((parts[0] == "old", ident, raw))
        return True, files

    def _remove_node(self, ident):
        script = (f"rm -f {shlex.quote(self.kind.spool)}/{PROCESSING_DIR}/"
                  f"{shlex.quote(ident)}.json\n")
        self._run_node(script)

    # --- the GM side -----------------------------------------------------

    def _gm_dirs(self):
        for sub in (REQUESTS_DIR, PROCESSING_DIR):
            path = self.gm_dir / sub
            path.mkdir(parents=True, exist_ok=True)
            os.chmod(path, 0o700)
        os.chmod(self.gm_dir, 0o700)

    def _claim_gm(self, recover):
        files = []
        if not (self.gm_dir / REQUESTS_DIR).is_dir():
            if not recover or not (self.gm_dir / PROCESSING_DIR).is_dir():
                return files
        self._gm_dirs()
        processing = self.gm_dir / PROCESSING_DIR
        if recover:
            for path in sorted(processing.glob(ID_GLOB)):
                files.append((True, path.name[:-len(".json")], path.read_bytes()[:MAX_BYTES + 1]))
        for path in sorted((self.gm_dir / REQUESTS_DIR).glob(ID_GLOB)):
            target = processing / path.name
            os.rename(path, target)
            files.append((False, path.name[:-len(".json")], target.read_bytes()[:MAX_BYTES + 1]))
        return files

    def _remove(self, side, ident):
        if side == NODE:
            self._remove_node(ident)
        else:
            path = self.gm_dir / PROCESSING_DIR / f"{ident}.json"
            if path.exists():
                path.unlink()

    # --- the API (W2 §6.3) -----------------------------------------------

    def submit(self, verb, args):
        """Write a request with origin `gm` into the GM-side spool (a
        temporary file, then a rename); returns its id. ValueError on a
        malformed request."""
        if verb not in self.kind.handlers:
            raise ValueError(f"{verb} is not a verb of {self.kind.name}")
        now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
        ident = new_id(now)
        data = {"kind": self.kind.name, "id": ident, "verb": verb, "args": args,
                "origin": GM_ORIGIN, "written_at": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        try:
            parse(raw, ident)
        except Malformed as exc:
            raise ValueError(f"malformed request: {exc}") from None
        self._gm_dirs()
        tmp = self.gm_dir / REQUESTS_DIR / f".{ident}.tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
        os.rename(tmp, self.gm_dir / REQUESTS_DIR / f"{ident}.json")
        return ident

    def claim(self):
        """One round of the claim (W2 §6.3): the recovery on this Spool's
        first claim of each side, the move, the check of each file; the
        valid requests, both sides together, in id order."""
        with self._claim_lock:
            claimed = []
            recover = not self._recovered[NODE]
            ok, node_files = self._claim_node(recover)
            if ok:
                self._recovered[NODE] = True
                claimed += [(NODE,) + f for f in node_files]
            recover = not self._recovered[GM]
            claimed += [(GM,) + f for f in self._claim_gm(recover)]
            self._recovered[GM] = True
            known = self._outcomes_and_requests() if any(f[1] for f in claimed) else ({}, {})
            valid = []
            for side, old, ident, raw in claimed:
                if old:
                    outcomes, requested = known
                    if ident in outcomes:
                        self._remove(side, ident)
                        continue
                    if ident in requested:
                        self._fail_interrupted(side, ident, raw, requested[ident])
                        continue
                request = self._check(side, ident, raw)
                if request is not None:
                    valid.append(request)
            return sorted(valid, key=lambda r: r.id)

    def _outcomes_and_requests(self):
        outcomes, requested = {}, {}
        for event in self.events():
            if event.get("event") == "outcome":
                outcomes[event.get("request")] = event
            elif event.get("event") == "request":
                requested[event.get("request")] = event
        return outcomes, requested

    def _subject(self, args):
        if self.kind.subject is None:
            return {}
        value = args.get(self.kind.subject) if isinstance(args, dict) else None
        return {self.kind.subject: value if isinstance(value, str) else None}

    def _refuse_file(self, side, ident, raw, message):
        loose = _loose(raw)
        verb = loose.get("verb") if isinstance(loose.get("verb"), str) else None
        origin = loose.get("origin") if loose.get("origin") in ORIGINS else None
        event = {"event": "outcome", "request": ident, "verb": verb, "origin": origin,
                 **self._subject(loose.get("args")), "outcome": REFUSED, "message": message}
        self.append_event(event)
        self._remove(side, ident)

    def _check(self, side, ident, raw):
        try:
            data = parse(raw, ident)
            if side == NODE and data["origin"] == GM_ORIGIN:
                raise Malformed(f"origin {GM_ORIGIN} comes only from the GM side")
            if side == GM and data["origin"] != GM_ORIGIN:
                raise Malformed(f"origin {data['origin']} on the GM side")
        except Malformed as exc:
            self._refuse_file(side, ident, raw, f"malformed request: {exc}")
            return None
        if data["kind"] != self.kind.name:
            self._refuse_file(side, ident, raw, f"kind {data['kind']} is not this spool's")
            return None
        if data["verb"] not in self.kind.handlers:
            self._refuse_file(side, ident, raw,
                              f"{data['verb']} is not a verb of {self.kind.name}")
            return None
        request = Request(data["kind"], data["id"], data["verb"], data["args"], data["origin"],
                          data["written_at"], side)
        self.append_event({"event": "request", "request": request.id, "verb": request.verb,
                           "origin": request.origin, **self._subject(request.args),
                           "args": request.args, "message": ""})
        return request

    def _fail_interrupted(self, side, ident, raw, request_event):
        event = {"event": "outcome", "request": ident, "verb": request_event.get("verb"),
                 "origin": request_event.get("origin")}
        if self.kind.subject is not None:
            event[self.kind.subject] = request_event.get(self.kind.subject)
        event.update(outcome=FAILED, message=INTERRUPTED)
        self.append_event(event)
        self._remove(side, ident)

    def run(self, request, context):
        """The verb's handler, then `finish` with what it returns: a
        `Refusal` refused with its text, any other exception `failed`,
        `internal error`, its traceback on stderr. Returns the outcome event."""
        try:
            outcome = self.kind.handlers[request.verb](request, context)
            if not isinstance(outcome, Outcome):
                raise TypeError(f"handler of {request.verb} returned {outcome!r}, not an Outcome")
        except Refusal as exc:
            outcome = refused(str(exc))
        except Exception:
            traceback.print_exc(file=sys.stderr)
            outcome = failed(INTERNAL_ERROR)
        return self.finish(request, outcome)

    def finish(self, request, outcome):
        """The outcome event first, then the claimed file removed."""
        event = {"event": "outcome", "request": request.id, "verb": request.verb,
                 "origin": request.origin, **self._subject(request.args),
                 "outcome": outcome.outcome, "message": outcome.message, **outcome.fields}
        written = self.append_event(event)
        self._remove(request.side, request.id)
        return written

    def append_event(self, event):
        """Fill in `seq` and `at`, write the line under the lock; returns
        the event as written."""
        with self._events_lock:
            self.ldir.mkdir(parents=True, exist_ok=True)
            fd = os.open(self._lock_path, os.O_RDWR | os.O_CREAT, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                seq = len(read_events(self.events_path)) + 1
                at = self.clock().isoformat(timespec="seconds")
                written = {"seq": seq, "at": at}
                for key in _EVENT_HEAD[2:]:
                    if key in event:
                        written[key] = event[key]
                rest = [k for k in event if k not in _EVENT_HEAD and k not in _EVENT_TAIL]
                subject = [k for k in rest if k == self.kind.subject]
                for key in subject:
                    written[key] = event[key]
                for key in _EVENT_TAIL:
                    if key in event:
                        written[key] = event[key]
                for key in rest:
                    if key not in subject:
                        written[key] = event[key]
                with open(self.events_path, "a", encoding="utf-8") as handle:
                    handle.write(_event_line(written))
                    handle.flush()
                    os.fsync(handle.fileno())
            finally:
                os.close(fd)
        return written

    def events(self):
        """The current events file's events, oldest first."""
        return read_events(self.events_path)

    def rotate_events(self):
        """Rename the current events file to `<name>-<UTC yyyymmddThhmmssZ>
        <suffix>`; the next event is `seq` 1. The new path, or None when
        there was no file."""
        with self._events_lock:
            if not self.events_path.exists():
                return None
            stem, suffix = os.path.splitext(self.kind.events_file)
            while True:
                stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                target = self.ldir / f"{stem}-{stamp}{suffix}"
                if not target.exists():
                    break
                threading.Event().wait(1)
            os.rename(self.events_path, target)
            return target

    def write_state(self, state):
        """The state as compact JSON, written as root on the node: the
        directory made (0755), a temporary file there set to 0444, renamed
        over the state path. False, and a line on stderr, when the exec
        fails."""
        text = json.dumps(state, ensure_ascii=False, separators=(",", ":"))
        path = self.kind.state_path
        directory = shlex.quote(os.path.dirname(path) or "/")
        script = (f"d={directory}\n"
                  'mkdir -p -m 0755 "$d" || exit 1\n'
                  't=$(mktemp "$d/.state.XXXXXX") || exit 1\n'
                  'if cat > "$t" && chmod 0444 "$t" && '
                  f'mv -f "$t" {shlex.quote(path)}; then exit 0; fi\n'
                  'rm -f "$t"; exit 1\n')
        ok, _ = self._run_node(script, text)
        return ok
