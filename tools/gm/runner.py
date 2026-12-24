"""Running a command for `gmctl engine` (v1.4.1 capture W2 §1.1): it runs in a
session of its own, into the run's log; an interruption is passed on to it, or
held back; a lock keeps a second run out of the checkout."""

import contextlib
import fcntl
import os
import shlex
import signal
import subprocess
import threading
from dataclasses import dataclass

from tools.gm.base import GmError

# The caller's variables that would point git at another repository (a hook's).
GIT_PLACE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX",
             "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE")
CLEAN_UP_SECONDS = 2 * 60           # what an interrupted command has to clean up


@dataclass(frozen=True)
class Done:
    """A command's end: its exit code, its two outputs, and whether it was
    stopped for taking too long."""
    code: int
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False

    @property
    def said(self):
        """The last line it printed, its errors first."""
        lines = (self.stderr.strip() or self.stdout.strip()).splitlines()
        return lines[-1].strip() if lines else f"exit {self.code}"


def run_command(args, cwd, env, timeout=None, on_line=None):
    """Run a command in a session of its own and return its Done; `on_line`
    gets each line as it comes. Past `timeout`, or when gmctl is interrupted,
    its process group gets SIGINT and CLEAN_UP_SECONDS to clean up."""
    try:
        process = subprocess.Popen(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   start_new_session=True)
    except OSError as exc:
        raise GmError(f"{args[0]}: {exc.strerror}") from None
    taken = ([], [])

    def read(pipe, lines):
        with pipe:
            for raw in pipe:        # surrogateescape: a file's bytes come back as they were
                line = raw.decode("utf-8", errors="surrogateescape")
                lines.append(line)
                if on_line is not None:
                    on_line(line.rstrip("\n"))
    readers = [threading.Thread(target=read, args=pair, daemon=True)
               for pair in zip((process.stdout, process.stderr), taken)]
    for reader in readers:
        reader.start()
    timed_out = False
    try:
        process.wait(timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        _interrupt(process)
    except BaseException:
        _interrupt(process)
        raise
    for reader in readers:
        reader.join(10)             # a process left behind may hold the pipe
    return Done(process.returncode, *("".join(list(lines)) for lines in taken), timed_out)


def _interrupt(process):
    """SIGINT to the process group, then SIGKILL once its time is up, or on a
    second interruption."""
    def send(number):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, number)
    try:
        send(signal.SIGINT)
        process.wait(CLEAN_UP_SECONDS)
    except subprocess.TimeoutExpired:
        send(signal.SIGKILL)
        process.wait()
    except BaseException:
        send(signal.SIGKILL)
        raise


class Log:
    """The run's log: every command and its output. Kept in memory until
    open(), so a refusal leaves the last run's log."""

    def __init__(self, path):
        self.path = path
        self._early, self._file, self._lock = [], None, threading.Lock()

    def open(self):
        self._file = open(self.path, "w", encoding="utf-8", errors="surrogateescape")
        for text in self._early:
            self.write(text)

    def write(self, text):
        with self._lock:
            if self._file is None:
                self._early.append(text)
            elif not self._file.closed:
                self._file.write(text.replace("\0", " ") + "\n")
                self._file.flush()

    def close(self):
        with self._lock:
            if self._file is not None:
                self._file.close()


class Shell:
    """Runs a command from the repository's root, into the log."""

    def __init__(self, outside, log):
        self._outside, self._log = outside, log

    def __call__(self, *args, env=None, timeout=None):
        """`env`, variables to set, or to unset with None."""
        environment = {k: v for k, v in {**os.environ, **(env or {})}.items()
                       if v is not None and k not in GIT_PLACE}
        self._log.write(f"$ {shlex.join(args)}")
        done = self._outside.run(list(args), self._outside.root, environment, timeout=timeout,
                                 on_line=self._log.write)
        if done.code:
            self._log.write(f"exit {done.code}")
        return done


class _Interrupted(KeyboardInterrupt):
    """Ctrl-C or SIGTERM."""


class Signals:
    """Ctrl-C and SIGTERM as _Interrupted, held back where stopping half-way
    would leave the repository between two states."""

    def __enter__(self):
        self._held, self._pending, self._ignored = False, False, False
        self._before = {number: signal.signal(number, self._received)
                        for number in (signal.SIGINT, signal.SIGTERM)}
        return self

    def __exit__(self, *_):
        for number, handler in self._before.items():
            signal.signal(number, handler)

    def _received(self, *_):
        if not (self._held or self._ignored):
            raise _Interrupted
        self._pending = True

    def ignore(self):
        """From here to the end nothing stops the run: its work is done."""
        self._ignored = True

    @contextlib.contextmanager
    def held(self, then_stop=True):
        """Nothing stops the block; `then_stop`: one received meanwhile does
        once it is over, when it did not fail."""
        self._held = True
        try:
            yield
        finally:
            self._held = False
        if self._pending and then_stop:
            raise _Interrupted


def take_lock(folder):
    """The open file that keeps other runs out of this checkout until closed,
    or None when one runs."""
    folder.mkdir(parents=True, exist_ok=True)
    held = open(folder / "lock", "w")
    try:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        held.close()
        return None
    return held
