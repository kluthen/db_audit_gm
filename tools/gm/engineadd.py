"""`gmctl engine add`, `engine test` and `engine list --newer` (v1.4.1 master
spec 5; capture W2 §1).

`add` takes a brick with a recipe from a version's number to a tested,
committed file: it refuses early, resolves the release at its publisher,
writes the version's file, builds and reads the image, runs the brick's own
test, records the proof, commits that one file and reports. `test` proves
again a version the brick has. Both share _Job, whose steps leave nothing on
a failure: the file, the image, the index and the branch go back.

It names no brick and no product: what differs between bricks is in the
recipe (master spec 5.2; a unit test checks it). Every write in `engines/` is
engines.py's; every request to a publisher, sources.py's."""

import contextlib
import datetime
import fcntl
import os
import re
import shlex
import signal
import subprocess
import threading
import time
from dataclasses import dataclass, replace
from pathlib import Path

import yaml

from tools.gm import catalogue, docker, engines, fit, localimpl, model, sources
from tools.gm.base import GmError, _dict

GAME_BRANCH = "main"                # the published game's branch
OWN_BRANCH = "engines"              # where a version added from it is committed
UPDATE = (f"git switch {GAME_BRANCH} && git pull && git switch {OWN_BRANCH} && "
          f"git rebase -X ours {GAME_BRANCH}")
UNDER_WAY = {"MERGE_HEAD": "a merge", "rebase-merge": "a rebase", "rebase-apply": "a rebase",
             "CHERRY_PICK_HEAD": "a cherry-pick", "REVERT_HEAD": "a revert"}
# The caller's variables that would point git at another repository (a hook's).
GIT_PLACE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX",
             "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE")
LOG_FOLDER = Path("local") / "engine-logs"      # git ignores local/
DEFAULT_TEST = {"script": "tests/run-stack-test.sh", "needs": []}   # a brick without a recipe
TEST_SECONDS = 60 * 60
CLEAN_UP_SECONDS = 2 * 60           # what an interrupted command has to clean up
COUNTS_RE = re.compile(r"stack test: (\d+) passed, (\d+) failed, (\d+) not applicable")
NOT_APPLICABLE = "N/A   "
INSPECTED = ("knobs", "settings_removed_after", "managed")      # what `inspect` may print


# --- Running commands --------------------------------------------------------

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


def _utc_today():
    return datetime.datetime.now(datetime.timezone.utc).date()


def _say(line):
    print(line, flush=True)         # each step as it ends, through a pipe too


@dataclass(frozen=True)
class Outside:
    """What the command reaches outside itself; the unit tests replace it."""
    root: Path = model.REPO_ROOT    # the repository, its bricks the catalog's
    run: object = run_command
    fetch: object = sources.fetch
    today: object = _utc_today
    say: object = _say


class _Log:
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


class _Shell:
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


class _Signals:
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


# --- git ---------------------------------------------------------------------

class _Git:
    """The repository the version is committed in. No hook of the user's runs:
    one could stop a command half-way, or touch other files (spec D957)."""

    def __init__(self, shell, root):
        self._shell, self._root = shell, root

    def _try(self, *args):
        return self._shell("git", "-c", "core.hooksPath=/dev/null", *args)

    def __call__(self, *args):
        done = self._try(*args)
        if done.code:
            raise GmError(f"git {args[0]}: {done.stderr.strip() or done.said}")
        return done.stdout

    def refuse_unless_ready(self):
        """A work tree on a branch, nothing under way, and an author."""
        top = self._try("rev-parse", "--show-toplevel")
        if top.code or Path(top.stdout.rstrip("\n")).resolve() != self._root.resolve():
            raise GmError(f"{self._root} is not a git work tree: the version is committed there")
        for name, what in UNDER_WAY.items():
            if (self._root / self("rev-parse", "--git-path", name).rstrip("\n")).exists():
                raise GmError(f"{what} is under way in this checkout: end it first (git status)")
        if self.branch() is None or self._try("rev-parse", "--verify", "-q", "HEAD").code:
            raise GmError("no branch with a commit is checked out: git switch <branch> first")
        for who in ("AUTHOR", "COMMITTER"):
            if self._try("-c", "user.useConfigOnly=true", "var", f"GIT_{who}_IDENT").code:
                raise GmError("git has no author name: git config --global user.name \"<name>\" "
                              "&& git config --global user.email \"<address>\"")

    def branch(self):
        """The branch checked out, or None."""
        done = self._try("symbolic-ref", "--short", "-q", "HEAD")
        return done.stdout.strip() if done.code == 0 else None

    def has_branch(self, name):
        return self._try("show-ref", "--verify", "-q", f"refs/heads/{name}").code == 0

    def lacks(self, branch, other):
        """How many commits of `other` `branch` does not contain."""
        return int(self("rev-list", "--count", f"refs/heads/{branch}..refs/heads/{other}"))

    def changes(self, folder):
        """The folder's files that are not as committed, untracked ones too."""
        listed = self("status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all",
                      "--", folder)
        return [item[3:] for item in listed.split("\0") if item]

    def committed(self, path):
        """The bytes a checkout of the last commit gives this file, or None."""
        if not self("ls-tree", "--name-only", "HEAD", "--", path).strip():
            return None
        return self("cat-file", "--filters", f"HEAD:{path}").encode("utf-8", "surrogateescape")

    def folder_id(self, folder):
        """The id of the folder as the last commit has it."""
        return self("rev-parse", f"HEAD:{folder}").strip()

    def is_tracked(self, path):
        return self._try("ls-files", "--error-unmatch", "--", path).code == 0

    def commit(self, path, message):
        """Commit this one file, whatever else is modified or staged."""
        self("commit", "--only", "--no-verify", "-q", "-m", message, "--", path)


# --- Docker ------------------------------------------------------------------

class _Images:
    """The local Docker engine: is it free, and the images this run builds."""

    def __init__(self, shell, root):
        self._shell, self._root = shell, root
        self._before = {}           # tag this run moves -> the image that had it, or None

    def refuse_unless_free(self):
        """An engine that answers, a swarm manager, no game on it."""
        info = self._shell("docker", "info", "--format", "{{.Swarm.ControlAvailable}}")
        if info.code:
            raise GmError(f"no Docker engine answers: {info.said}")
        if info.stdout.strip() != "true":
            raise GmError("this Docker engine is no swarm manager, and the test needs one: "
                          "docker swarm init")
        games = self._games()
        if games:
            raise GmError(f"a game is deployed on this Docker engine: {', '.join(sorted(games))}; "
                          "the test would disturb it: add the version once it is torn down")

    def _games(self):
        """The games on the engine. gmctl deploy labels a game's configs and
        secrets, and its helper containers; never its services."""
        key, shown = localimpl.LABEL_GAME, f'{{{{.Label "{localimpl.LABEL_GAME}"}}}}'
        found = "".join(self._ask(*kind, "--filter", f"label={key}", "--format", shown)
                        for kind in (("ps", "-a"), ("config", "ls"), ("secret", "ls")))
        services = self._ask("service", "ls", "-q", "--filter", f"label={key}").split()
        if services:
            found += self._ask("service", "inspect", "--format",
                               f'{{{{index .Spec.Labels "{key}"}}}}', *services)
        return set(found.split())

    def _ask(self, *args):
        done = self._shell("docker", *args)
        if done.code:
            raise GmError(f"docker {' '.join(args[:2])}: {done.said}")
        return done.stdout

    def _id(self, image):
        done = self._shell("docker", "image", "inspect", "--format", "{{.Id}}", image)
        return done.stdout.strip() if done.code == 0 else None

    def build(self, brick):
        """Build the image of a brick Definition's version."""
        image = model.image_key(brick)
        command = fit.build_command(docker.Docker(), image, brick, self._root)
        done = self._shell(*shlex.split(command))
        if done.code:
            raise GmError(f"image {image}: {done.said}")

    def build_missing(self, brick):
        """Build it only when it is not there; it stays, whatever follows."""
        if self._id(model.image_key(brick)) is None:
            self.build(brick)

    def build_tried(self, brick):
        """Build the version under test, always; undo() takes it away."""
        self._before = {tag: self._id(tag) for tag in model.image_tags(brick)}
        self.build(brick)

    def keep(self):
        """The image build_tried made stays: undo() has nothing to do."""
        self._before = {}

    def undo(self):
        """Remove the image build_tried made, its names given back."""
        built = {}
        for tag, before in self._before.items():
            now = self._id(tag)
            if now is None or now == before:
                continue
            built[now] = tag
            if before is None:
                self._ask("image", "rm", tag)
            else:
                self._ask("image", "tag", before, tag)
        for image in built:         # untagged, it may still be there
            if self._id(image) is not None:
                self._shell("docker", "image", "rm", image)


# --- What a recipe and the bricks say ----------------------------------------

def _entry_for(entries, engine):
    """The entry of a recipe's argument that applies to `engine`, its {engine}
    replaced; None when none does."""
    for entry in entries if isinstance(entries, list) else [entries]:
        if engines.engine_in_range(engine, entry.get("engines")):
            return _with_engine(entry, engine)
    return None


def _with_engine(texts, engine):
    return {key: value.replace(engines.ENGINE_TOKEN, engine) if isinstance(value, str) else value
            for key, value in texts.items()}


def _first_source(steps, engine):
    """`(name, source)`: the one the command asks, its {engine} replaced."""
    name, source = next(iter(steps["sources"].items()))
    return name, _with_engine(source, engine)


def _usable(brick_data):
    """A brick's versions a scenario may name, `{engine: entry}`, the default
    first, then the newest."""
    default = engines.default_engine(brick_data)
    if not engines.has_engines(brick_data):
        return {default: {}}
    found = {eid: entry for eid, entry in engines.brick_engines(brick_data).items()
             if entry.get("status") != "retired"
             and engines.proof(brick_data, entry) in (engines.ADDITION, engines.RELEASE)}
    newest = sorted(found, key=engines.engine_key, reverse=True)
    return {eid: found[eid] for eid in sorted(newest, key=lambda e: e != default)}


def _product(brick_data):
    return _dict(brick_data.get("technology")).get("name")


# --- The steps `add` and `test` share ----------------------------------------

class _Job:
    """One run: refuse early, then the steps, then the report; on a failure,
    everything back. A subclass says what is refused, the steps between, and
    what is recorded."""

    def __init__(self, brick_id, engine, outside):
        self.brick_id, self.engine, self.outside = brick_id, engine, outside
        self.root = Path(outside.root)
        self.folder = f"bricks/{brick_id}"
        self.brick_dir = self.root / self.folder
        self.path = engines.engine_file(self.brick_dir, engine)
        self.file = f"{self.folder}/{engines.ENGINE_FOLDER}/{engine}.yaml"
        self.log = _Log(self.root / LOG_FOLDER / f"{brick_id}-{engine}.log")
        self.shell = _Shell(outside, self.log)
        self.git = _Git(self.shell, self.root)
        self.images = _Images(self.shell, self.root)
        self.signals = _Signals()
        self.brick = None           # its Definition, read again after each write
        self.before = None          # the file's bytes to put back; None: no file
        self.recorded = {}          # the version's entry they hold
        self.leftover = False       # the file is an interrupted run's
        self.branch = None          # the one the run works on, and commits to
        self.home = None            # the one to go back to, when the run switched
        self.created = False        # the run created the branch it works on
        self.folder_id = None       # the brick as committed when the run starts
        self.needs = []             # the Definitions of the images the test uses
        self.reads_engine = None    # the version of the database a tool is tried on
        self.wrote = self.indexed = False
        self.step, self.seconds = None, {}
        self.passed, self.not_applicable = None, None

    @property
    def shown(self):
        return f"brick {self.brick.id} {self.brick.version}"

    @property
    def command(self):
        return f"{self.brick_id} {self.engine}"

    @property
    def recipe(self):
        return engines.recipe(self.brick.data)

    # what a subclass says

    def refuse_request(self):
        """Refuse what the brick's data alone rules out."""

    def refuse_state(self):
        """Refuse by what already proves the version."""

    def reads(self):
        """What the version reads: product to a range."""
        return _dict(self.recorded.get("reads"))

    def steps(self):
        """Every step, in order."""
        raise NotImplementedError

    def report(self):
        """The lines printed at the end."""
        raise NotImplementedError

    # the run

    def run(self):
        """Do it all; GmError on a refusal or a failure, everything back."""
        lock = None
        with self.signals:
            try:
                self.read_brick()
                self.refuse_request()
                self.git.refuse_unless_ready()
                lock = _take_lock(self.root / LOG_FOLDER)
                self.refuse(lock is not None)
                self.log.open()
                self.outside.say(f"log: {self.log.path}")
                self.steps()
            except (GmError, KeyboardInterrupt) as exc:
                raise GmError(self.undone(exc)) from None
            except BaseException as exc:
                self.undone(exc)
                raise
            finally:
                self.log.close()
                if lock is not None:
                    lock.close()
        for line in self.report():
            self.outside.say(line)

    def read_brick(self):
        """Read the brick again; any missing item, even one of another file, is
        a refusal or a failure (spec D955)."""
        engines.brick_ids(self.root, self.brick_id)
        self.brick, missing = model.find_brick(self.brick_id, self.root)
        if missing:
            raise GmError("\n  ".join([f"{self.shown} is incomplete:", *missing]))

    def refuse(self, alone):
        """The refusals that need the repository and Docker; `alone`: no other
        run holds this checkout."""
        busy = "another gmctl engine runs in this checkout: wait for its end"
        self.refuse_changes()
        if self.wants_switch():
            if not alone:
                raise GmError(busy)
            self.switch()
            self.read_brick()       # as this branch has it
            self.refuse_request()
            self.refuse_changes()
        self.folder_id = self.git.folder_id(self.folder)
        self.read_file()
        self.refuse_state()
        self.choose_needs()
        self.images.refuse_unless_free()
        if not alone:
            raise GmError(busy)

    def refuse_changes(self):
        """Refuse a brick with changes; the version's own unproven file is an
        interrupted run's, and no obstacle."""
        changed = self.git.changes(self.folder)
        entry = _entry(self.read_bytes())
        self.leftover = self.file in changed and entry is not None and "proven" not in entry
        others = [path for path in changed if not (self.leftover and path == self.file)]
        if others:
            raise GmError(f"{self.shown} has uncommitted changes ({', '.join(others)}): commit "
                          "them, or set them aside: git stash push --include-untracked -- "
                          f"{self.folder}")

    def read_bytes(self):
        """The version's file as it is now, or None."""
        return self.path.read_bytes() if self.path.is_file() else None

    def read_file(self):
        """What the file holds, committed content for a leftover: what is kept
        on a replacement, judged by its state, and put back on a failure."""
        self.before = self.git.committed(self.file) if self.leftover else self.read_bytes()
        self.recorded = _entry(self.before) or {}

    def state(self):
        """What proves the version, as recorded."""
        return engines.proof(self.brick.data, self.recorded)

    def is_raised(self):
        """Whether the brick is newer than the one the file names."""
        named = _dict(self.recorded.get("proven")).get("brick")
        return engines.engine_key(self.brick.version) > engines.engine_key(named)

    def wants_switch(self):
        """Whether the run works on another branch than the one checked out;
        GmError when that one is behind (capture W2 §1.5)."""
        self.branch = self.git.branch()
        if self.branch not in (GAME_BRANCH, OWN_BRANCH):
            return False
        if self.git.has_branch(OWN_BRANCH) and self.git.has_branch(GAME_BRANCH):
            behind = self.git.lacks(OWN_BRANCH, GAME_BRANCH)
            if behind:
                raise GmError(f"branch {OWN_BRANCH} lacks {behind} commit(s) of {GAME_BRANCH}: "
                              f"update it, then again:\n  {UPDATE}")
        return self.branch == GAME_BRANCH

    def switch(self):
        with self.signals.held():
            new = not self.git.has_branch(OWN_BRANCH)
            self.git("switch", "-q", *(("--no-track", "-c") if new else ()), OWN_BRANCH)
            self.home, self.branch, self.created = self.branch, OWN_BRANCH, new

    def choose_needs(self):
        """The versions of the other bricks the test uses; for a database the
        version reads, one it does read, the brick's default when it can."""
        reads = self.reads()
        for brick_id in self.test_steps()["needs"]:
            need, missing = model.find_brick(brick_id, self.root)
            if missing:
                raise GmError(f"brick {need.id} {need.version}, which the test needs, is "
                              f"incomplete: {'; '.join(missing)}")
            wanted = reads.get(_product(need.data))
            if wanted is not None and self.reads_engine is None:
                usable = _usable(need.data)
                fitting = [e for e in usable if engines.engine_in_range(e, wanted)]
                if not fitting:
                    raise GmError(
                        f"{self.engine} reads {_product(need.data)} {engines.range_text(wanted)}, "
                        f"and brick {need.id} {need.version} has {', '.join(usable) or 'none'}: "
                        "nothing here to try it on")
                engines.choose_version(need, fitting[0])
                self.reads_engine = fitting[0]
            self.needs.append(need)

    def test_steps(self):
        return self.recipe["test"] if self.recipe is not None else DEFAULT_TEST

    @contextlib.contextmanager
    def timed(self, name):
        """One step: named in a failure, its seconds printed."""
        self.step, start = name, time.monotonic()
        self.outside.say(f"{name} ...")
        yield
        self.seconds[name] = round(time.monotonic() - start)
        self.outside.say(f"{name}: {self.seconds[name]} s")

    def write(self, entry):
        """Write the version's file, and read the brick again."""
        self.wrote = True
        engines.write_version_file(self.brick_dir, entry)
        self.read_brick()
        engines.choose_version(self.brick, self.engine)

    def build(self, inspects=False):
        with self.timed("build"):
            tried = model.image_key(self.brick)
            for need in self.needs:     # a brick's test may need the version under test itself
                if model.image_key(need) != tried:
                    self.images.build_missing(need)
            default = engines.default_engine(self.brick.data)
            if inspects and self.engine != default:
                self.images.build_missing(replace(self.brick, engine=default))
            self.images.build_tried(self.brick)

    def test(self):
        with self.timed("test"):
            done = self.shell(
                "sh", f"{self.folder}/{self.test_steps()['script']}", timeout=TEST_SECONDS,
                env={"GMTEST_ENGINE": self.engine, "GMTEST_READS_ENGINE": self.reads_engine,
                     "GMTEST_PAIR": None})
            lines = done.stdout.splitlines()
            for line in [ln for ln in lines if ln.startswith("FAIL")] + _last_line(lines):
                self.outside.say(line)
            self.passed, self.not_applicable = read_test(done)

    def prove(self, entry):
        """Record the test in the file, unless the brick is no longer the one
        tested. A version by release stays so; the command makes none."""
        by = engines.RELEASE if self.state() == engines.RELEASE else engines.ADDITION
        with self.timed("prove"):
            branch = self.git.branch()
            if branch != self.branch:
                raise GmError(f"the branch changed during the run: {self.branch}, now {branch}")
            changed = [p for p in self.git.changes(self.folder) if p != self.file]
            if changed or self.git.folder_id(self.folder) != self.folder_id:
                raise GmError(f"{self.folder} changed during the run "
                              f"({', '.join(changed) or 'a commit'}): the test is not this "
                              "brick's")
            self.write({**entry, "proven": {
                "by": by, "brick": self.brick.version, "date": self.outside.today(),
                "passed": self.passed, "not_applicable": self.not_applicable}})

    def commit(self, first_line):
        by = self.brick.engine_entry["proven"]["by"]
        with self.timed("commit"), self.signals.held(then_stop=False):
            if not self.git.is_tracked(self.file):
                self.indexed = True
                self.git("add", "--intent-to-add", "--", self.file)
            self.git.commit(self.file, f"{first_line}\n\nProven by {by} on {self.brick.id} "
                            f"{self.brick.version}: {self.passed} passed, "
                            f"{len(self.not_applicable)} not applicable.")
            self.signals.ignore()   # the commit is there: from here nothing is undone
            self.wrote = self.indexed = self.leftover = False
            self.home = None
            self.images.keep()

    # going back

    def undone(self, failure):
        """Put everything back, and say what failed."""
        with self.signals.held(then_stop=False):
            left = []
            for undo in (self.images.undo, self.undo_file, self.undo_branch):
                try:
                    undo()
                except (GmError, OSError) as exc:
                    left.append(f"not put back: {exc}")
        reason = "interrupted" if isinstance(failure, KeyboardInterrupt) else str(failure)
        if self.step is not None:
            left += [] if left else [self.kept()]
            reason = f"step {self.step}: {reason}\nlog: {self.log.path}"
        return "\n".join([*left, reason])

    def kept(self):
        """What a failed step leaves, once all is put back."""
        return "nothing added: no file, no commit" if self.before is None \
            else f"{self.file} is as it was, no commit"

    def undo_file(self):
        """The file as it was, and its entry in the index."""
        if self.wrote or (self.leftover and self.step is not None):
            if self.before is None:
                engines.remove_engine_file(self.brick_dir, self.engine)
            else:
                engines.restore_engine_file(self.brick_dir, self.engine, self.before)
            if self.indexed or self.leftover:
                self.git("reset", "-q", "--", self.file)

    def undo_branch(self):
        if self.home is None:
            return
        if self.git.branch() == self.branch:
            self.git("switch", "-q", self.home)
        if self.created:            # -d: refused, should it hold a commit
            self.git("branch", "-q", "-d", self.branch)

    # the report's common lines

    def committed_lines(self):
        release = self.brick.engine_entry["minor"]
        commit = self.git("rev-parse", "--short", "HEAD").strip()
        return [f"Commit {commit} on branch {self.branch}: {self.file}. Not pushed.",
                f"A scenario names it: brick: {{id: {self.brick.id}, version: "
                f"{self.brick.version}, engine: \"{self.engine}\", release: \"{release}\"}}"]

    def tested_lines(self):
        parts = ", ".join(f"{name} {self.seconds[name]} s" for name in ("resolve", "build", "test")
                          if name in self.seconds)
        return [f"Tested: {self.passed} passed, {len(self.not_applicable)} not applicable; "
                f"{sum(self.seconds.values())} s in all ({parts})."] + [
                    f"  {NOT_APPLICABLE}{text}" for text in self.not_applicable]


def _entry(content):
    """A version's file as data, or None when it is not a mapping."""
    try:
        data = yaml.safe_load(content) if content is not None else None
    except (ValueError, yaml.YAMLError):
        return None
    return data if isinstance(data, dict) else None


def _take_lock(folder):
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


def _last_line(lines):
    """A test's own last line, before any log it prints after a failure."""
    said = [ln for ln in lines if ln.strip()]
    return [ln for ln in said if ln.startswith("stack test: ")][:1] or said[-1:]


def read_test(done):
    """`(passed, [not applicable])` of a brick's test that passed; GmError
    saying why it did not (capture W2 §1.6; the kit's lines, W1 §1.4)."""
    if done.timed_out:
        raise GmError(f"stopped: it took more than {TEST_SECONDS // 60} minutes")
    if done.code == 2:
        raise GmError(f"the test could not run: {done.said}")
    counts = [m for m in map(COUNTS_RE.fullmatch, done.stdout.splitlines()) if m]
    if len(counts) != 1:
        raise GmError(f"the test printed {len(counts)} lines of counts, not one (exit "
                      f"{done.code}): {done.said}")
    passed, failed, skipped = map(int, counts[0].groups())
    texts = [ln[len(NOT_APPLICABLE):].strip() for ln in done.stdout.splitlines()
             if ln.startswith(NOT_APPLICABLE)]
    if failed or done.code or passed < 1:
        raise GmError(f"the test failed: {passed} passed, {failed} failed (exit {done.code})")
    if len(texts) != skipped:
        raise GmError(f"the test counts {skipped} not applicable, and names {len(texts)}")
    return passed, texts


# --- gmctl engine add --------------------------------------------------------

class _Add(_Job):
    """A version added, or its release replaced."""

    def __init__(self, brick_id, engine, release, outside):
        super().__init__(brick_id, engine, outside)
        self.release = release

    def refuse_request(self):
        steps, engine = self.recipe, self.engine
        if steps is None:
            raise GmError(f"{self.shown}: {engines.not_added(self.brick.data)}")
        if engines.engine_id(engine) is None:
            raise GmError(f"{engine!r} is not a version of {self.shown}: a dotted number of "
                          f"{steps['line']} number(s)")
        if len(engines.engine_key(engine)) != steps["line"]:
            raise GmError(f"{engine} is not a version of {self.shown}: it is made of "
                          f"{steps['line']} number(s)")
        if not engines.engine_in_range(engine, steps["engines"]):
            raise GmError(f"{engine} is out of what the recipe of {self.shown} adds: "
                          f"{engines.range_text(steps['engines'])} only")
        if self.release is not None and not engines.is_release(self.release, engine):
            raise GmError(f"--release {self.release} is not a release of {engine}: {engine}.<n>")

    def refuse_state(self):
        state, minor = self.state(), self.recorded.get("minor")
        have = f"{self.engine} is already usable on {self.shown}"
        other = f"another release of it: gmctl engine add {self.command} --release <release>"
        if state == engines.ADDITION and self.release in (None, minor):
            raise GmError(f"{have}, release {minor}, proven by addition; {other}")
        if state == engines.STALE and self.release is None:
            raise GmError(f"{self.engine} was proven on brick {self.brick.id} "
                          f"{self.recorded['proven']['brick']}, and the brick is now "
                          f"{self.brick.version}; gmctl engine test {self.command}")
        if state == engines.RELEASE and self.release is None:
            raise GmError(f"{have}, release {minor}, proven by a release of the game")
        if state == engines.RELEASE and not self.is_raised():
            raise GmError(f"{have}, release {minor}, proven by a release of the game on this "
                          "brick version: its pins change only with a newer version of the brick")

    def reads(self):
        return super().reads() if self.recorded \
            else engines.recipe_reads(self.recipe, self.engine)

    def steps(self):
        with self.timed("resolve"):
            entry = self.resolve()
        with self.timed("write"):
            self.write(entry)
        inspects = "inspect" in self.recipe
        self.build(inspects)
        if inspects:
            with self.timed("inspect"):
                entry = self.inspect(entry)
                self.write(entry)
        self.test()
        self.prove(entry)
        release = entry["minor"]
        self.commit(f"{self.brick_id}: add {self.engine} ({release})"
                    if self.state() == engines.ABSENT else
                    f"{self.brick_id}: {self.engine}, {self.recorded['minor']} to {release}")

    def resolve(self):
        """The version's entry, without `proven`: asked of its publisher; for a
        replacement, what the file has beside its pins kept."""
        steps, engine = self.recipe, self.engine
        kind, source = _first_source(steps, engine)
        entries = {arg: _entry_for(entry, engine) for arg, entry in steps["packages"].items()}
        try:
            found = sources.resolve(source, entries, engine, steps["release"], self.release,
                                    self.outside.fetch)
        except sources.ReleaseNotThere as exc:
            raise GmError(f"{exc}{engines.publisher_limit(self.brick.data, self.release)}") \
                from None
        self.outside.say(f"release {found.release}, from {kind}")
        for arg, value in found.packages.items():
            self.outside.say(f"  {arg}={value}")
        eol, unknown = sources.end_of_life(steps.get("eol"), engine, self.outside.fetch)
        self.outside.say(f"  end of life: {eol or f'unknown: {unknown}'}")
        legacy = eol is not None and eol < self.outside.today()
        fresh = {"engine": engine, "status": "legacy" if legacy else "supported",
                 **({"reads": self.reads()} if self.reads() else {})}
        return {**(self.unproven() or fresh), "minor": found.release, "upstream_eol": eol,
                "source": {"kind": kind, "packages": found.packages},
                "image_suffix": steps["image_suffix"].replace(engines.RELEASE_TOKEN,
                                                              found.release)}

    def unproven(self):
        """The entry recorded, without what proves it."""
        return {key: value for key, value in self.recorded.items() if key != "proven"}

    def inspect(self, entry):
        """The entry with what the brick's script reads in the built image."""
        current = replace(self.brick, engine=engines.default_engine(self.brick.data))
        done = self.shell(f"{self.folder}/{self.recipe['inspect']}", model.image_key(self.brick),
                          model.image_key(current))
        if done.code:
            raise GmError(f"{self.recipe['inspect']}: exit {done.code}: {done.said}")
        found = _entry(done.stdout)
        if found is None or set(found) - set(INSPECTED):
            raise GmError(f"{self.recipe['inspect']}: its output is not a map of "
                          f"{', '.join(INSPECTED)} at most")
        if self.recorded:           # a replacement keeps the mode the brick's owner chose
            found.pop("managed", None)
        return {**{k: v for k, v in entry.items() if k not in INSPECTED[:2]}, **found}

    def report(self):
        entry, data = self.brick.engine_entry, self.brick.data
        eol = entry.get("upstream_eol")
        lines = [f"Added: {self.brick.id} {self.brick.version}, engine {self.engine}, release "
                 f"{entry['minor']}, {f'until {eol}' if eol else 'end of life unknown'}."]
        lines += self.committed_lines() + self.tested_lines()
        lines += _lacks(data, entry)
        for part in (_tools, _databases, _faults):
            try:
                lines += part(self.root, self.brick)
            except GmError as exc:  # the version is committed: another file's problem
                lines.append(f"Not reported: {exc}")
        return lines + ([f"Note: {self.recipe['note']}"] if "note" in self.recipe else [])


def add(brick_id, engine, release=None, outside=Outside()):
    """Add a version to a brick, or replace its release, proven by the brick's
    test and committed; GmError, nothing left, otherwise."""
    _Add(brick_id, engine, release, outside).run()


# --- The report of `add` (capture W2 §1.8) -----------------------------------

def _lacks(data, entry):
    """What this version has not, beside the brick's others."""
    parts = []
    absent = [arg for arg, value in entry["source"]["packages"].items() if not value]
    if absent:
        parts.append(", ".join(absent))
    if entry.get("settings_removed_after"):
        parts.append(f"settings {', '.join(entry['settings_removed_after'])}")
    if entry.get("managed") is not True and any(
            e.get("managed") is True for e in engines.brick_engines(data).values()):
        parts.append("no managed mode")
    return [f"It lacks: {'; '.join(parts)}."] if parts else []


def _tools(root, brick):
    """The versions here that read this one, and the tools none of whose
    versions does."""
    readers, blind = [], []
    for other in engines.load_bricks(root):
        ranges = {eid: entry["reads"][_product(brick.data)]
                  for eid, entry in _usable(other).items()
                  if _product(brick.data) in _dict(entry.get("reads"))}
        reading = [eid for eid, spec in ranges.items()
                   if engines.engine_in_range(brick.engine, spec)]
        readers += [f"{other['id']} {eid}" for eid in reading]
        if ranges and not reading:
            stated = dict.fromkeys(map(engines.range_text, ranges.values()))
            blind.append(f"No version of {other['id']} here reads it ({'; '.join(stated)}).")
    if readers or not blind:
        return [f"Read by: {', '.join(readers) or 'none'}", *blind]
    return blind


def _databases(root, brick):
    """What a tool's version reads, and which of it is here."""
    lines = []
    for product, spec in _dict(brick.engine_entry.get("reads")).items():
        here = [eid for other in engines.load_bricks(root) if _product(other) == product
                for eid in _usable(other) if engines.engine_in_range(eid, spec)]
        lines.append(f"Reads: {product} {engines.range_text(spec)}; here: "
                     f"{', '.join(here) or 'none'}.")
    return lines


def _faults(root, brick):
    inside, outside = catalogue.faults_of(brick.data, brick.engine, root)
    texts = ([f"Faults in range: {', '.join(inside)}."] if inside else []) + (
        ["Out of range: " + ", ".join(f"{fid} ({text})" for fid, text in outside) + "."]
        if outside else [])
    return [" ".join(texts)] if texts else []


# --- gmctl engine test -------------------------------------------------------

class _Test(_Job):
    """A version the brick has, its test run again."""

    def __init__(self, brick_id, engine, outside):
        super().__init__(brick_id, engine, outside)
        self.entry = {}             # the version tested, as the brick has it
        self.records = False        # whether a pass changes its file

    def refuse_request(self):
        engines.choose_version(self.brick, self.engine)

    def read_file(self):
        """As for `add`, but the file as it is now is what is tested, and what
        stays on a failure."""
        super().read_file()
        self.entry = _dict(self.brick.engine_entry)
        self.before = self.read_bytes()

    def refuse_state(self):
        """Nothing to refuse but a leftover over a version by release; settles
        whether a pass changes the file (capture W2 §1.9)."""
        if self.state() != engines.RELEASE:
            self.records = self.state() != engines.ADDITION or self.leftover
            return
        self.records = bool(self.recorded) and self.is_raised()
        if self.leftover and not self.records:
            raise GmError(f"{self.file} was left by an interrupted run, and {self.engine} is "
                          "proven by a release of the game on this brick version: put it back: "
                          f"git restore --staged --worktree -- {self.file}")

    def reads(self):
        return _dict(self.entry.get("reads"))

    def steps(self):
        self.build()
        self.test()
        if not self.records:
            return
        self.prove(self.entry)
        self.commit(f"{self.brick_id}: test {self.engine} ({self.entry['minor']}) on "
                    f"{self.brick.version}")

    def kept(self):
        return f"{self.engine} stays as it was: {self.said_state()}"

    def said_state(self):
        proven = _dict(self.entry.get("proven"))
        state = engines.proof(self.brick.data, self.entry)
        if state == engines.ABSENT:
            return "not proven"
        if "brick" not in proven:
            return f"proven by {state}"
        return f"proven by {proven['by']} on {self.brick_id} {proven['brick']}"

    def undo_file(self):
        """Only what this run wrote: a leftover it did not touch stays."""
        if self.wrote:
            super().undo_file()

    def report(self):
        if self.records:
            return self.committed_lines() + self.tested_lines()
        return self.tested_lines() + [
            f"Nothing recorded, no commit: {self.engine} is already {self.said_state()}."]


def test(brick_id, engine, outside=Outside()):
    """Run a version's test again, and record it when the file does not already
    name this brick version; GmError, the file as it was, otherwise."""
    _Test(brick_id, engine, outside).run()


# --- gmctl engine list --newer -----------------------------------------------

def newer_text(brick_id=None, outside=Outside()):
    """`(text, whether every publisher was read)`: for every version of every
    brick with a recipe, or of one, whether its publisher has a newer release
    (capture W2 §1.10)."""
    lines, complete, asked = [], True, {}

    def fetch(url):                 # versions share an index; a refusal is not asked twice
        if url not in asked:
            try:
                asked[url] = outside.fetch(url)
            except GmError as exc:
                asked[url] = exc
        if isinstance(asked[url], GmError):
            raise asked[url]
        return asked[url]
    for brick in engines.load_bricks(outside.root, brick_id):
        lines.append(engines.list_title(brick))
        steps = engines.recipe(brick)
        if steps is None:
            lines.append(f"  {engines.not_added(brick)}")
            continue
        for engine, entry in engines.brick_engines(brick).items():
            if entry.get("status") == "retired":
                continue
            minor, arg = str(entry.get("minor")), steps["release"]
            try:
                newest = sources.newest(_first_source(steps, engine)[1],
                                        _entry_for(steps["packages"][arg], engine), engine, arg,
                                        fetch)
                found = f"newer: {newest}" if engines.engine_key(newest) \
                    > engines.engine_key(minor) else "newest"
            except GmError as exc:
                found, complete = f"not read: {exc}", False
            lines.append(engines.list_line(engine, minor, found))
    return "\n".join(lines), complete
