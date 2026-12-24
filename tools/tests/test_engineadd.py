"""`gmctl engine add`, `test` and `list --newer` (v1.4.1 capture W2 §1), in
temporary repositories on fixture-engine-files' bricks: git is the real one,
Docker, the brick's test, its inspection script and the publishers are
stand-ins. A refusal or a failure at any step must leave nothing."""

import contextlib
import datetime
import fcntl
import gzip
import io
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from tools.gm import engineadd, engines, main, runner
from tools.gm.base import GmError
from tools.tests import ENGINE_FILES, REPO_ROOT
from tools.tests.test_sources import PG_INDEX, RELEASES, publishers

TODAY = datetime.date(2026, 12, 23)
IMAGE = "127.0.0.1:5000/dbagm/postgres:0.10.0"
TOOL_IMAGE = "127.0.0.1:5000/dbagm/postgres-exporter:0.4.0"
FILE_14 = "bricks/postgres/engines/14.yaml"
FILE_19 = "bricks/postgres/engines/19.yaml"
PASSING = """\
PASS  base: matches
PASS  it answers
N/A   the managed mode (engines >=15; this is 14)
stack test: 384 passed, 0 failed, 1 not applicable
"""
INSPECTED = "knobs: {password_encryption: {default: md5}}\nsettings_removed_after: [old_one]\n"
UPDATE = "git switch main && git pull && git switch engines && git rebase -X ours main"


class FakeWorld:
    """What the command reaches: git for real, the rest played. `events` maps a
    step (build, inspect, test) to what happens while it runs."""

    def __init__(self, root):
        self.root = root
        self.images = {IMAGE: "sha256:current", f"{TOOL_IMAGE}": "sha256:tool"}
        self.swarm, self.games = "true\n", {}
        self.built, self.commands, self.events = [], [], {}
        self.test = runner.Done(0, PASSING)
        self.inspected = runner.Done(0, INSPECTED)
        self.build_fails = ()
        self.test_env = None

    def run(self, args, cwd, env, timeout=None, on_line=None):
        assert Path(cwd) == self.root
        self.commands.append(args)
        if args[0] == "git":
            return runner.run_command(args, cwd, env, timeout, on_line)
        if args[0] == "docker":
            done = self.docker(args[1:])
        elif args[0] == "sh":
            self.test_env = {k: v for k, v in env.items() if k.startswith("GMTEST_")}
            self.happen("test")
            done = self.test
        else:
            assert args[0].endswith("additions/inspect"), args
            self.happen("inspect")
            done = self.inspected
        for line in (done.stdout + done.stderr).splitlines():
            on_line(line)
        return done

    def happen(self, step):
        event = self.events.get(step)
        if event is not None:
            event()

    def docker(self, args):
        if args[0] == "info":
            return runner.Done(0, self.swarm) if self.swarm \
                else runner.Done(1, "", "Cannot connect to the Docker daemon")
        if args[0] == "build":
            tags = [args[i + 1] for i, a in enumerate(args) if a == "-t"]
            self.built.append(tags[0])
            self.happen("build")
            if tags[0] in self.build_fails:
                return runner.Done(1, "", "step 1\nERROR: failed to solve")
            self.images.update(dict.fromkeys(tags, f"sha256:new{len(self.built)}"))
            return runner.Done(0)
        if args[:2] == ["image", "inspect"]:
            found = self.images.get(args[-1]) or (args[-1] if args[-1] in self.images.values()
                                                  else None)
            return runner.Done(0, found + "\n") if found else runner.Done(1, "", "No such")
        if args[:2] == ["image", "tag"]:
            self.images[args[3]] = args[2]
            return runner.Done(0)
        if args[:2] == ["image", "rm"]:
            self.images.pop(args[2], None)
            return runner.Done(0)
        kind = args[0]
        if args[1] == "inspect":
            return runner.Done(0, "".join(f"{g}\n" for g in self.games.get(kind, ())))
        assert "label=dbagm.game" in args, args
        names = self.games.get(kind, ())
        return runner.Done(0, "".join(f"{'id' if '-q' in args else g}\n" for g in names))


class CommandTest(unittest.TestCase):

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gmtest-engineadd.")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.root = self.tmp / "repo"
        shutil.copytree(ENGINE_FILES / "bricks", self.root / "bricks")
        (self.root / ".gitignore").write_text("local/\n")
        (self.root / "other.txt").write_text("one\n")
        fault = self.root / "faults"
        for name, spec in (("fits", ">=13"), ("too-new", ">=17")):
            (fault / name).mkdir(parents=True)
            (fault / name / "fault.yaml").write_text(yaml.safe_dump({
                "id": name, "applies_to": {"bricks": [
                    {"id": "postgres", "versions": ["0.10.0"], "engines": spec}]}}))
        identity = {"GIT_CONFIG_GLOBAL": str(self.tmp / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1"}
        (self.tmp / "gitconfig").write_text("[user]\n\tname = A Player\n\temail = a@b.invalid\n")
        environment = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        patched = mock.patch.dict(os.environ, {**environment, **identity}, clear=True)
        patched.start()
        self.addCleanup(patched.stop)
        self.git("init", "-q", "-b", "work")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "start")
        self.world = FakeWorld(self.root)
        self.fetch = publishers(answers={
            "https://endoflife.date/api/postgresql/14.json": b'{"eol": "2026-11-12"}',
            "https://endoflife.date/api/postgresql/19.json": b'{"eol": "2031-11-13"}'})
        self.said = []

    # --- helpers ---

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True,
                              text=True).stdout.strip()

    @property
    def outside(self):
        return engineadd.Outside(self.root, self.world.run, self.fetch, lambda: TODAY,
                                 self.said.append)

    def add(self, brick="postgres", engine="14", release=None):
        engineadd.add(brick, engine, release, self.outside)

    def again(self, brick="postgres", engine="16"):
        engineadd.test(brick, engine, self.outside)

    def everything(self):
        """All a refusal or a failure must leave: HEAD, the branches, the
        index, the files and the images."""
        files = {str(p.relative_to(self.root)): p.read_bytes()
                 for p in sorted(self.root.rglob("*"))
                 if p.is_file() and p.relative_to(self.root).parts[0] not in (".git", "local")}
        return (self.git("symbolic-ref", "HEAD"), self.git("for-each-ref"),
                self.git("ls-files", "-s"), self.git("status", "--porcelain"), files,
                dict(self.world.images))

    @contextlib.contextmanager
    def leaves_nothing(self, *texts):
        before = self.everything()
        with self.assertRaises(GmError) as caught:
            yield
        for text in texts:
            self.assertIn(text, str(caught.exception))
        self.assertEqual(self.everything(), before)

    def edit(self, path, change):
        path = self.root / path
        data = yaml.safe_load(path.read_text())
        change(data)
        path.write_text(yaml.safe_dump(data, sort_keys=False))

    def commit_all(self, message="change"):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def raise_brick(self, version="0.11.0"):
        self.edit("bricks/postgres/brick.yaml", lambda d: d.update(
            version=version, image=f"127.0.0.1:5000/dbagm/postgres:{version}"))
        self.commit_all("raise")

    def data(self, path):
        return yaml.safe_load((self.root / path).read_text())

    def committed_files(self):
        return self.git("show", "--format=", "--name-only", "HEAD").splitlines()

    def report(self):
        return "\n".join(self.said)


class TestRefusals(CommandTest):
    """Capture W2 §1.4, in its order: each leaves the tree and the branch."""

    def refused(self, *texts, **request):
        with self.leaves_nothing(*texts):
            self.add(**request)
        self.assertEqual(self.world.built, [])
        self.assertFalse(list((self.root / "local").glob("engine-logs/*.log")))

    def test_an_unknown_brick(self):
        self.refused("no brick nope (postgres, postgres-exporter)", brick="nope")
        self.refused("no brick ../bricks/postgres", brick="../bricks/postgres")

    def test_a_brick_with_missing_items_all_printed(self):
        self.edit("bricks/postgres/engines/15.yaml", lambda d: d.update(colour="blue"))
        self.edit("bricks/postgres/engines/17.yaml", lambda d: d.pop("minor"))
        self.commit_all()
        self.refused("brick postgres 0.10.0 is incomplete:", "engines/15.yaml: colour: not a key",
                     "engines/17.yaml: minor: missing")

    def test_a_brick_without_a_recipe(self):
        for block, text in (({"none": "a reason"}, "no version may be added: a reason"),
                            ({"not_yet": "a reason"}, "no version may be added yet: a reason"),
                            (None, "no version may be added: brick.yaml says nothing of it")):
            self.edit("bricks/postgres/brick.yaml", lambda d: d.pop("additions", None)
                      if block is None else d.update(additions=block))
            self.commit_all()
            self.refused(f"brick postgres 0.10.0: {text}")

    def test_a_version_the_recipe_does_not_take(self):
        for engine, text in (("latest", "'latest' is not a version"),
                             ("/etc/x", "'/etc/x' is not a version"), ("14.2", "1 number(s)"),
                             ("12", "adds: >=13,<=19 only"), ("20", "adds: >=13,<=19 only")):
            self.refused(text, engine=engine)
        for release in ("14", "15.20", "14.x", "14."):
            self.refused(f"--release {release} is not a release of 14", release=release)

    def test_no_repository_an_operation_under_way_no_branch(self):
        (self.root / ".git").rename(self.tmp / "away")
        with self.assertRaisesRegex(GmError, "is not a git work tree"):
            self.add()
        self.assertFalse((self.root / FILE_14).exists())
        (self.tmp / "away").rename(self.root / ".git")
        for name, what in (("MERGE_HEAD", "a merge"), ("rebase-merge", "a rebase"),
                           ("CHERRY_PICK_HEAD", "a cherry-pick")):
            path = self.root / ".git" / name
            path.write_text(self.git("rev-parse", "HEAD") + "\n")
            with self.assertRaisesRegex(GmError, f"{what} is under way"):
                self.add()
            path.unlink()
        self.git("switch", "-q", "--detach")
        with self.assertRaisesRegex(GmError, "no branch with a commit is checked out"):
            self.add()

    def test_a_folder_inside_another_repository(self):
        inner = self.root / "inner"
        shutil.copytree(self.root / "bricks", inner / "bricks")
        with self.assertRaisesRegex(GmError, "inner is not a git work tree"):
            engineadd.add("postgres", "14", None, engineadd.Outside(
                inner, runner.run_command, self.fetch, lambda: TODAY, self.said.append))

    def test_no_author_name(self):
        (self.tmp / "gitconfig").write_text("")
        self.refused("git has no author name: git config --global user.name")

    def test_other_changes_in_the_bricks_folder(self):
        (self.root / "bricks/postgres/Dockerfile").write_text("FROM other\n")
        (self.root / "bricks/postgres/new file").write_text("x")
        self.refused("bricks/postgres/Dockerfile, bricks/postgres/new file",
                     "git stash push --include-untracked -- bricks/postgres")

    def test_the_versions_own_file_with_a_proof_is_a_change_like_another(self):
        shutil.copy(self.root / "bricks/postgres/engines/15.yaml", self.root / FILE_14)
        self.edit(FILE_14, lambda d: d.update(engine="14", minor="14.24", image_suffix="pg14.24"))
        self.refused(f"uncommitted changes ({FILE_14})")

    def test_a_version_already_usable(self):
        self.refused("15 is already usable on brick postgres 0.10.0, release 15.20, proven by "
                     "addition; another release of it: gmctl engine add postgres 15 --release",
                     engine="15")
        self.refused("15 is already usable", engine="15", release="15.20")
        self.refused("16 was proven on brick postgres 0.9.0, and the brick is now 0.10.0; gmctl "
                     "engine test postgres 16", engine="16")
        self.refused("19 is already usable on brick postgres 0.10.0, release 19.0, proven by a "
                     "release of the game", engine="19")
        self.refused("its pins change only with a newer version of the brick", engine="19",
                     release="19.1")

    def test_a_brick_older_than_the_proof(self):
        self.raise_brick("0.9.9")       # compared number by number: 0.9.9 < 0.10.0
        self.refused("only with a newer version of the brick", engine="19", release="19.1")

    def test_no_version_of_the_database_the_tool_reads(self):
        self.edit("bricks/postgres-exporter/brick.yaml",
                  lambda d: d["additions"].update(reads={"postgresql": ">=20"}))
        self.commit_all()
        self.refused("0.19 reads postgresql >=20, and brick postgres 0.10.0 has 19, 17, 15, 13: "
                     "nothing here to try it on", brick="postgres-exporter", engine="0.19")

    def test_no_docker_engine_or_no_swarm(self):
        self.world.swarm = ""
        self.refused("no Docker engine answers: Cannot connect")
        self.world.swarm = "false\n"
        self.refused("no swarm manager", "docker swarm init")

    def test_a_game_on_the_engine(self):
        for kind in ("ps", "config", "secret", "service"):
            self.world.games = {kind: ["winter-audit-3f"]}
            with self.subTest(kind=kind):
                self.refused("a game is deployed on this Docker engine: winter-audit-3f")

    def test_another_run_in_this_checkout(self):
        folder = self.root / "local" / "engine-logs"
        folder.mkdir(parents=True)
        with open(folder / "lock", "w") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            self.refused("another gmctl engine runs in this checkout")
            self.git("switch", "-q", "-c", "main")
            self.refused("another gmctl engine runs in this checkout")
        self.add()

    def test_a_refusal_keeps_the_last_runs_log(self):
        self.add()
        log = (self.root / "local/engine-logs/postgres-14.log").read_text()
        with self.assertRaises(GmError):
            self.add()
        self.assertEqual((self.root / "local/engine-logs/postgres-14.log").read_text(), log)


class TestBranches(CommandTest):
    """Capture W2 §1.5."""

    def setUp(self):
        super().setUp()
        self.git("branch", "-m", "main")

    def test_on_main_it_lands_on_engines(self):
        main_id = self.git("rev-parse", "main")
        self.add()
        self.assertEqual(self.git("branch", "--show-current"), "engines")
        self.assertEqual(self.git("rev-parse", "main"), main_id)
        self.assertEqual(self.git("rev-parse", "engines^"), main_id)
        self.assertIn("on branch engines: ", self.report())
        self.git("switch", "-q", "main")                # and again, the branch there
        with self.leaves_nothing("14 is already usable"):   # judged as engines has it
            self.add()

    def test_a_refusal_after_the_switch_goes_back(self):
        self.world.swarm = ""
        with self.leaves_nothing("no Docker engine answers"):
            self.add()
        self.assertEqual(self.git("branch", "--format=%(refname:short)"), "main")

    def test_a_failure_goes_back_and_leaves_no_branch(self):
        self.world.test = runner.Done(1, "FAIL  x\nstack test: 3 passed, 1 failed, 0 not "
                                            "applicable\n")
        with self.leaves_nothing("step test: "):
            self.add()
        self.git("branch", "engines")                   # one that was there stays
        with self.leaves_nothing("step test: "):
            self.add()
        self.assertIn("engines", self.git("branch"))

    def test_a_branch_behind_main_is_refused(self):
        self.git("branch", "engines")
        (self.root / "other.txt").write_text("two\n")
        self.commit_all()
        with self.leaves_nothing("branch engines lacks 1 commit(s) of main", UPDATE):
            self.add()
        self.git("switch", "-q", "engines")
        with self.leaves_nothing("branch engines lacks 1 commit(s) of main", UPDATE):
            self.add()
        self.git("rebase", "-q", "main")
        self.add()
        self.assertEqual(self.git("branch", "--show-current"), "engines")

    def test_on_engines_without_a_main_it_stays(self):
        self.git("branch", "-m", "engines")
        self.add()
        self.assertEqual(self.git("branch", "--show-current"), "engines")

    def test_another_branch_has_no_condition(self):
        self.git("switch", "-q", "-c", "work")
        self.git("branch", "engines")
        self.git("switch", "-q", "main")
        (self.root / "other.txt").write_text("two\n")
        self.commit_all()
        self.git("switch", "-q", "work")
        self.add()
        self.assertEqual(self.git("branch", "--show-current"), "work")

    def test_git_refuses_the_switch(self):
        (self.root / "other.txt").write_text("on engines\n")
        self.git("switch", "-q", "-c", "engines")
        self.commit_all()
        self.git("switch", "-q", "main")
        (self.root / "other.txt").write_text("not committed\n")
        with self.leaves_nothing("git switch: ", "other.txt"):
            self.add()

    def test_the_users_changes_follow(self):
        (self.root / "other.txt").write_text("not committed\n")
        self.add()
        self.assertEqual(self.git("status", "--porcelain"), "M other.txt")


class TestAdd(CommandTest):

    def test_a_version_is_added(self):
        self.add()
        self.assertEqual(self.data(FILE_14), {
            "engine": "14", "minor": "14.25", "status": "legacy",
            "upstream_eol": datetime.date(2026, 11, 12),
            "source": {"kind": "pgdg", "packages": {"PG_PACKAGE": "14.25-1.pgdg13+1",
                                                    "PG_CLUU_PACKAGE": "4.0-2.pgdg130+1"}},
            "image_suffix": "pg14.25",
            "proven": {"by": "addition", "brick": "0.10.0", "date": TODAY, "passed": 384,
                       "not_applicable": ["the managed mode (engines >=15; this is 14)"]},
            "knobs": {"password_encryption": {"default": "md5"}},
            "settings_removed_after": ["old_one"]})
        self.assertEqual(self.committed_files(), [FILE_14])
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("log", "-1", "--format=%an|%B"), """\
A Player|postgres: add 14 (14.25)

Proven by addition on postgres 0.10.0: 384 passed, 1 not applicable.""")
        self.assertEqual(self.world.built, [f"{IMAGE}-pg14.25"])
        self.assertEqual(self.world.test_env, {"GMTEST_ENGINE": "14"})
        inspected = [c for c in self.world.commands if c[0].endswith("inspect")]
        self.assertEqual(inspected, [["bricks/postgres/additions/inspect", f"{IMAGE}-pg14.25",
                                      IMAGE]])
        self.assertIn(["sh", "bricks/postgres/tests/run-stack-test.sh"], self.world.commands)

    def test_the_report(self):
        self.edit("bricks/postgres/brick.yaml",
                  lambda d: d["additions"].update(note="A sentence of the brick's."))
        self.edit("bricks/postgres-exporter/engines/0.21.yaml",
                  lambda d: d.update(reads={"postgresql": ">=15"}))
        self.commit_all()
        self.add()
        commit = self.git("rev-parse", "--short", "HEAD")
        text = re.sub(r"\d+ s\b", "N s", self.report())
        self.assertTrue(text.endswith(f"""
Added: postgres 0.10.0, engine 14, release 14.25, until 2026-11-12.
Commit {commit} on branch work: {FILE_14}. Not pushed.
A scenario names it: brick: {{id: postgres, version: 0.10.0, engine: "14", release: "14.25"}}
Tested: 384 passed, 1 not applicable; N s in all (resolve N s, build N s, test N s).
  N/A   the managed mode (engines >=15; this is 14)
It lacks: settings old_one; no managed mode.
Read by: postgres-exporter 0.20
Faults in range: fits. Out of range: too-new (>=17).
Note: A sentence of the brick's."""), text)
        self.assertIn("release 14.25, from pgdg\n  PG_PACKAGE=14.25-1.pgdg13+1\n", text)
        self.assertIn("\nstack test: 384 passed, 0 failed, 1 not applicable\ntest: N s\n", text)

    def test_the_report_when_no_tool_reads_it(self):
        for name, spec in (("0.20", ">=17"), ("0.21", ">=15")):
            self.edit(f"bricks/postgres-exporter/engines/{name}.yaml",
                      lambda d, spec=spec: d.update(reads={"postgresql": spec}))
        self.commit_all()
        self.add()
        self.assertIn("\nNo version of postgres-exporter here reads it (>=15; >=17).\n",
                      self.report())
        self.assertNotIn("Read by", self.report())

    def test_a_problem_in_the_report_does_not_undo_the_commit(self):
        (self.root / "faults/fits/fault.yaml").write_text("[")
        self.add()
        self.assertEqual(self.committed_files(), [FILE_14])
        self.assertIn("Not reported: ", self.report())

    def test_the_commit_holds_one_file_whatever_else_is_modified_or_staged(self):
        (self.root / "other.txt").write_text("staged\n")
        (self.root / "staged.txt").write_text("staged\n")
        self.git("add", "other.txt", "staged.txt")
        (self.root / "other.txt").write_text("then modified\n")
        (self.root / "untracked.txt").write_text("x\n")
        index = self.git("ls-files", "-s", "other.txt", "staged.txt")
        self.add()
        self.assertEqual(self.committed_files(), [FILE_14])
        self.assertEqual(self.git("ls-files", "-s", "other.txt", "staged.txt"), index)
        self.assertEqual(self.git("status", "--porcelain").splitlines(),
                         ["MM other.txt", "A  staged.txt", "?? untracked.txt"])

    def test_no_hook_of_the_users_runs(self):
        for name in ("pre-commit", "prepare-commit-msg", "commit-msg", "post-commit",
                     "post-checkout"):
            hook = self.root / ".git" / "hooks" / name
            hook.parent.mkdir(exist_ok=True)
            hook.write_text(f"#!/bin/sh\necho ran >> {self.tmp}/hooks\nexit 1\n")
            hook.chmod(0o755)
        self.git("-c", "core.hooksPath=/dev/null", "branch", "-m", "main")
        self.add()
        self.assertFalse((self.tmp / "hooks").exists())
        self.assertEqual(self.committed_files(), [FILE_14])

    def test_a_callers_git_variables_do_not_move_it(self):
        with mock.patch.dict(os.environ, {"GIT_DIR": str(self.tmp / "elsewhere"),
                                                   "GIT_INDEX_FILE": str(self.tmp / "index")}):
            self.add()
        self.assertEqual(self.committed_files(), [FILE_14])

    def test_a_release_asked_for(self):
        self.add(release="14.24")
        self.assertEqual(self.data(FILE_14)["minor"], "14.24")
        self.raise_brick()
        with self.leaves_nothing("step resolve: release 13.1 is not at", "it has 13.23",
                                 "its repository keeps a line's last releases only"):
            self.add(engine="13", release="13.1")

    def test_an_added_tool_has_the_reads_of_its_recipe(self):
        self.edit("bricks/postgres-exporter/brick.yaml", lambda d: d["additions"].update(reads={
            "postgresql": [{"engines": ">=0.21", "range": ">=13"},
                           {"range": ">=13,<19"}]}))
        (self.root / "bricks/postgres-exporter/engines/0.20.yaml").unlink()
        self.commit_all()
        self.world.images[f"{IMAGE}-pg17.12"] = "sha256:17"
        self.add("postgres-exporter", "0.20")
        data = self.data("bricks/postgres-exporter/engines/0.20.yaml")
        self.assertEqual(data["reads"], {"postgresql": ">=13,<19"})
        self.assertEqual((data["status"], data["upstream_eol"]), ("supported", None))
        # 19, the default, is out of its range: the newest proven one that fits
        self.assertEqual(self.world.test_env, {"GMTEST_ENGINE": "0.20",
                                               "GMTEST_READS_ENGINE": "17"})
        self.assertEqual(self.world.built, [f"{TOOL_IMAGE}-v0.20.1"])
        self.assertIn("release 0.20.1, end of life unknown.", self.report())
        self.assertIn("\nReads: postgresql >=13,<19; here: 17, 15, 13.", self.report())
        self.assertIn("end of life: unknown: the recipe names no", self.report())

    def test_a_tool_whose_recipe_says_nothing_of_it(self):
        (self.root / "bricks/postgres-exporter/engines/0.20.yaml").unlink()
        self.commit_all()
        self.add("postgres-exporter", "0.20")
        self.assertNotIn("reads", self.data("bricks/postgres-exporter/engines/0.20.yaml"))
        self.assertEqual(self.world.test_env, {"GMTEST_ENGINE": "0.20"})

    def test_missing_images_are_built_first_and_kept(self):
        self.world.images.clear()
        self.edit("bricks/postgres/brick.yaml",
                  lambda d: d["additions"]["test"].update(needs=["postgres-exporter"]))
        self.commit_all()
        self.world.test = runner.Done(1, "stack test: 1 passed, 1 failed, 0 not applicable\n")
        with self.assertRaises(GmError):
            self.add()
        self.assertEqual(self.world.built, [TOOL_IMAGE, IMAGE, f"{IMAGE}-pg14.25"])
        self.assertEqual(set(self.world.images), {TOOL_IMAGE, f"{TOOL_IMAGE}-v0.21.1", IMAGE,
                                                  f"{IMAGE}-pg19"})

    def test_a_planted_brick_with_a_recipe_needs_no_other_file(self):
        """Definition of done, item 12."""
        planted = self.root / "bricks" / "maria"
        shutil.copytree(self.root / "bricks" / "postgres", planted)
        for name in ("13", "13-19", "15-17", "15", "16", "17", "18"):
            (planted / "engines" / f"{name}.yaml").unlink()
        self.edit("bricks/maria/brick.yaml", lambda d: (
            d.update(id="maria", image="127.0.0.1:5000/dbagm/maria:0.10.0"),
            d["technology"].update(name="mariadb"), d["additions"].pop("inspect")))
        self.commit_all()
        self.add("maria", "14")
        self.assertEqual(self.committed_files(), ["bricks/maria/engines/14.yaml"])


class TestReplacing(CommandTest):

    def newer(self, release="19.1"):
        text = (f"Package: postgresql-19\nVersion: {release}-1\n\nPackage: pgcluu\n"
                "Version: 5.0-1\n")
        index = gzip.compress(text.encode())
        fetch = self.fetch
        self.fetch = lambda url: index if url == PG_INDEX else fetch(url)

    def test_the_current_version_of_a_raised_brick(self):
        """Capture W2 §1.4 and §1.6; master spec 4.6."""
        self.newer()
        with self.leaves_nothing("only with a newer version of the brick"):
            self.add(engine="19", release="19.1")
        self.raise_brick()
        before = self.data(FILE_19)
        self.world.inspected = runner.Done(0, "managed: false\nknobs: {a: {default: b}}\n")
        self.add(engine="19", release="19.1")
        after = self.data(FILE_19)
        self.assertEqual(after, {
            **before, "minor": "19.1", "image_suffix": "pg19.1",
            "source": {"kind": "pgdg", "packages": {"PG_PACKAGE": "19.1-1",
                                                    "PG_CLUU_PACKAGE": "5.0-1"}},
            "knobs": {"a": {"default": "b"}},
            "proven": {"by": "release", "brick": "0.11.0", "date": TODAY, "passed": 384,
                       "not_applicable": ["the managed mode (engines >=15; this is 14)"]}})
        self.assertEqual((after["status"], after["managed"], after["notes"]),
                         ("current", True, "#engine-19"))
        self.assertEqual(self.committed_files(), [FILE_19])
        self.assertEqual(self.git("log", "-1", "--format=%B"), """\
postgres: 19, 19.0 to 19.1

Proven by release on postgres 0.11.0: 384 passed, 1 not applicable.""")
        image = "127.0.0.1:5000/dbagm/postgres:0.11.0"   # both names the script gets
        self.assertIn(["bricks/postgres/additions/inspect", image, image], self.world.commands)
        self.assertEqual(self.world.built, [image])
        with self.leaves_nothing("only with a newer version of the brick"):
            self.add(engine="19", release="19.1")        # raised once, replaced once

    def test_a_failure_gives_the_file_and_the_images_name_back(self):
        self.newer()
        path = self.root / FILE_19
        path.write_bytes(b"# by hand: \xe2\x80\x94\r\n" + path.read_bytes())
        self.raise_brick()
        image = "127.0.0.1:5000/dbagm/postgres:0.11.0"
        self.world.images[image] = "sha256:before"
        self.world.test = runner.Done(1, "stack test: 1 passed, 2 failed, 0 not applicable\n")
        with self.leaves_nothing("step test: ", f"{FILE_19} is as it was, no commit"):
            self.add(engine="19", release="19.1")
        self.assertEqual(self.world.images[image], "sha256:before")

    def test_a_release_by_addition_or_stale_is_replaced_by_addition(self):
        self.add(engine="15", release="15.19")
        data = self.data("bricks/postgres/engines/15.yaml")
        self.assertEqual((data["minor"], data["proven"]["by"]), ("15.19", "addition"))
        self.assertEqual(self.git("log", "-1", "--format=%s"), "postgres: 15, 15.20 to 15.19")
        self.raise_brick()
        self.add(engine="15", release="15.18")
        self.assertEqual(self.data("bricks/postgres/engines/15.yaml")["proven"]["brick"],
                         "0.11.0")

    def test_an_interrupted_replacement_keeps_what_was_committed(self):
        """A leftover lost `proven`: the state is the committed one's, so a
        version by release stays so, and is refused as before."""
        self.newer()
        committed = (self.root / FILE_19).read_bytes()
        leftover = {**self.data(FILE_19), "minor": "19.1", "notes": "#lost"}
        leftover.pop("proven")
        (self.root / FILE_19).write_text(yaml.safe_dump(leftover))
        for release in (None, "19.1"):
            with self.leaves_nothing("19 is already usable"):
                self.add(engine="19", release=release)
        (self.root / FILE_19).write_bytes(committed)
        self.raise_brick()
        (self.root / FILE_19).write_text(yaml.safe_dump(leftover))
        self.world.build_fails = ("127.0.0.1:5000/dbagm/postgres:0.11.0",)
        with self.assertRaisesRegex(GmError, "step build: "):
            self.add(engine="19", release="19.1")
        self.assertEqual((self.root / FILE_19).read_bytes(), committed)
        (self.root / FILE_19).write_text(yaml.safe_dump(leftover))
        self.world.build_fails = ()
        self.add(engine="19", release="19.1")
        data = self.data(FILE_19)
        self.assertEqual((data["proven"]["by"], data["notes"]), ("release", "#engine-19"))


class TestFailures(CommandTest):
    """A failure at each step leaves no file, no commit, no image (§1.6)."""

    def fails(self, *texts, **request):
        with self.leaves_nothing("nothing added: no file, no commit",
                                 f"log: {self.root}/local/engine-logs/postgres-14.log", *texts):
            self.add(**request)

    def test_resolve(self):
        self.fetch = publishers(answers={PG_INDEX: b"no index"})
        self.fails("step resolve: ", "not an index of packages")

    def test_write_what_the_writer_accepts_and_the_loader_refuses(self):
        """Master spec D955: a file of its own right, wrong in the brick."""
        writer = engines.write_version_file

        def planted(**keys):
            def write(brick_dir, entry):
                return writer(brick_dir, {**entry, **keys})
            return mock.patch.object(engines, "write_version_file", write)
        source = {"kind": "mirror", "packages": {}}
        for keys, text in (({"source": source}, "source.kind: mirror is not one of pgdg"),
                           ({"image_suffix": "pg15.20"}, "image_suffix: pg15.20 is another"),
                           ({"status": "current"}, "2 entries of status current")):
            with self.subTest(keys=keys), planted(**keys):
                self.fails("step write: brick postgres 0.10.0 is incomplete:", text)
        self.edit("bricks/postgres/engines/15.yaml", lambda d: d.update(notes="#x"))
        self.commit_all()
        with planted(image_suffix="pg13"), \
                self.leaves_nothing("step write: ", "engines/15.yaml is as it was"):
            self.add(engine="15", release="15.19")

    def test_write_a_wrong_count_of_numbers(self):
        writer = engines.write_version_file

        def write(brick_dir, entry):    # the recipe changed under the run: a line of 2
            self.edit("bricks/postgres/brick.yaml", lambda d: d["additions"].update(line=2))
            return writer(brick_dir, entry)
        before = (self.root / "bricks/postgres/brick.yaml").read_bytes()
        with mock.patch.object(engines, "write_version_file", write), \
                self.assertRaisesRegex(GmError, "engine: 14 is not made of 2 number"):
            self.add()
        self.assertFalse((self.root / FILE_14).exists())
        (self.root / "bricks/postgres/brick.yaml").write_bytes(before)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_build(self):
        self.world.build_fails = (f"{IMAGE}-pg14.25",)
        self.fails("step build: ", "ERROR: failed to solve")

    def test_inspect(self):
        for done, text in ((runner.Done(3, "", "no such file"), "exit 3: no such file"),
                           (runner.Done(0, ""), "not a map of"),
                           (runner.Done(0, "[a]"), "not a map of"),
                           (runner.Done(0, "knobs: {}\nminor: '14.9'\n"), "not a map of"),
                           (runner.Done(0, "knobs: [a]\n"), "knobs: not a map of setting")):
            self.world.inspected = done
            with self.subTest(text=text):
                self.fails("step inspect: ", text)

    def test_test(self):
        counts = "stack test: {} passed, {} failed, {} not applicable\n"
        for done, text in (
                (runner.Done(1, "FAIL  x\n" + counts.format(3, 1, 0)), "3 passed, 1 failed"),
                (runner.Done(0, counts.format(3, 1, 0)), "3 passed, 1 failed"),
                (runner.Done(0, counts.format(0, 0, 0)), "0 passed, 0 failed"),
                (runner.Done(1, counts.format(1, 0, 0)), "exit 1"),
                (runner.Done(2, "", "a stack is there"), "could not run: a stack is there"),
                (runner.Done(0, "PASS  x\n"), "0 lines of counts"),
                (runner.Done(0, counts.format(1, 0, 0) * 2), "2 lines of counts"),
                (runner.Done(0, counts.format(1, 0, 1)), "1 not applicable, and names 0"),
                (runner.Done(-2, "", "", True), "it took more than 60 minutes")):
            self.world.test = done
            with self.subTest(text=text):
                self.fails("step test: ", text)
        self.assertIn("FAIL  x", self.said)

    def test_prove_when_the_brick_changed_since_the_start(self):
        path = self.root / "bricks/postgres/Dockerfile"
        before = path.read_bytes()

        def dirty():
            path.write_text("FROM other\n")

        def committed():
            dirty()
            self.git("commit", "-q", "-m", "meanwhile", "--", str(path))
        for change, text in ((dirty, "(bricks/postgres/Dockerfile)"), (committed, "(a commit)")):
            self.world.events = {"test": change}
            with self.subTest(text=text), self.assertRaises(GmError) as caught:
                self.add()
            self.assertIn("step prove: bricks/postgres changed during the run",
                          str(caught.exception))
            self.assertIn(text, str(caught.exception))
            self.assertFalse((self.root / FILE_14).exists())
            self.assertNotIn(f"{IMAGE}-pg14.25", self.world.images)
            path.write_bytes(before)

    def test_prove_when_the_branch_changed(self):
        self.world.events = {"test": lambda: self.git("switch", "-q", "-c", "elsewhere")}
        with self.assertRaisesRegex(GmError, "the branch changed during the run: work, now "
                                             "elsewhere"):
            self.add()
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("rev-parse", "elsewhere"), self.git("rev-parse", "work"))

    def test_commit(self):
        run = self.world.run

        def refuse(args, *rest, **more):
            if "commit" in args:
                return runner.Done(128, "", "fatal: no space left")
            return run(args, *rest, **more)
        self.world.run = refuse
        self.fails("step commit: git commit: fatal: no space left")

    def test_a_locked_index(self):
        lock = self.root / ".git" / "index.lock"
        self.world.events = {"test": lock.touch}
        with self.assertRaisesRegex(GmError, "step commit: git add: "):
            self.add()
        lock.unlink()
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_an_interruption(self):
        for number in (signal.SIGINT, signal.SIGTERM):
            for step in ("build", "inspect", "test"):
                self.world.events = {step: lambda n=number: os.kill(os.getpid(), n)}
                with self.subTest(number=number, step=step):
                    self.fails(f"step {step}: interrupted")
        self.assertIs(signal.getsignal(signal.SIGINT), signal.default_int_handler)

    def test_an_interruption_during_the_commit_waits_for_it(self):
        run = self.world.run

        def interrupted(args, *rest, **more):
            if "commit" in args:
                os.kill(os.getpid(), signal.SIGINT)
            return run(args, *rest, **more)
        self.world.run = interrupted
        self.add()
        self.assertEqual(self.committed_files(), [FILE_14])
        self.assertIn("Added: postgres 0.10.0, engine 14", self.report())

    def test_an_unexpected_error_puts_everything_back_too(self):
        def broken():
            raise RuntimeError("a bug")
        self.world.events = {"test": broken}
        before = self.everything()
        with self.assertRaisesRegex(RuntimeError, "a bug"):
            self.add()
        self.assertEqual(self.everything(), before)

    def test_what_could_not_be_put_back_is_said(self):
        docker = self.world.docker

        def stuck(args):
            if args[:2] == ["image", "rm"]:
                return runner.Done(1, "", "conflict: in use")
            return docker(args)
        self.world.docker = stuck
        self.world.test = runner.Done(2, "", "no")
        with self.assertRaises(GmError) as caught:
            self.add()
        self.assertIn("not put back: docker image rm: conflict: in use", str(caught.exception))
        self.assertNotIn("nothing added", str(caught.exception))
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_the_log_holds_every_command_and_its_output(self):
        self.world.test = runner.Done(1, "FAIL  the reason\n")
        with self.assertRaises(GmError):
            self.add()
        log = (self.root / "local/engine-logs/postgres-14.log").read_text()
        for text in ("$ docker info", "$ docker build -t", "$ sh bricks/postgres/tests/run-stack-",
                     "FAIL  the reason\n", "exit 1\n"):
            self.assertIn(text, log)


class TestLeftover(CommandTest):
    """A file without `proven`, left by an interrupted run (§1.4)."""

    def leave(self):
        entry = self.data("bricks/postgres/engines/15.yaml")
        entry.pop("proven")
        entry.update(engine="14", minor="14.1", image_suffix="pg14.1", notes="#stale")
        (self.root / FILE_14).write_text(yaml.safe_dump(entry))

    def test_it_is_replaced(self):
        self.leave()
        self.add()
        data = self.data(FILE_14)
        self.assertEqual((data["minor"], "notes" in data), ("14.25", False))
        self.assertEqual(self.git("log", "-1", "--format=%s"), "postgres: add 14 (14.25)")

    def test_a_failure_leaves_nothing_of_it(self):
        for staged in (False, True):
            self.leave()
            if staged:
                self.git("add", FILE_14)
            self.fetch = publishers(answers={PG_INDEX: b""})
            with self.subTest(staged=staged), self.assertRaisesRegex(GmError, "step resolve"):
                self.add()
            self.assertEqual(self.git("status", "--porcelain"), "")

    def test_a_refusal_leaves_it(self):
        self.leave()
        self.world.swarm = ""
        with self.leaves_nothing("no Docker engine"):
            self.add()

    def test_another_versions_is_a_change(self):
        self.leave()
        with self.leaves_nothing(f"uncommitted changes ({FILE_14})"):
            self.add(engine="15", release="15.19")


class TestTest(CommandTest):
    """`gmctl engine test` (§1.9)."""

    def test_a_stale_and_an_unproven_version(self):
        for engine, line in (("16", "postgres: test 16 (16.16) on 0.10.0"),
                             ("18", "postgres: test 18 (18.6) on 0.10.0")):
            path = f"bricks/postgres/engines/{engine}.yaml"
            before = self.data(path)
            self.again(engine=engine)
            after = self.data(path)
            self.assertEqual(after.pop("proven")["brick"], "0.10.0")
            before.pop("proven", None)
            self.assertEqual(after, before)             # the pins stay
            self.assertEqual(self.committed_files(), [path])
            self.assertEqual(self.git("log", "-1", "--format=%s"), line)
        self.assertFalse([c for c in self.world.commands if c[0].endswith("inspect")])

    def test_a_raised_bricks_version_by_release(self):
        self.raise_brick()
        self.again(engine="13")
        proven = self.data("bricks/postgres/engines/13.yaml")["proven"]
        self.assertEqual((proven["by"], proven["brick"], proven["passed"]),
                         ("release", "0.11.0", 384))
        self.assertEqual(self.committed_files(), ["bricks/postgres/engines/13.yaml"])

    def test_nothing_is_recorded_when_the_file_says_it(self):
        for engine, state in (("15", "addition on postgres 0.10.0"),
                              ("13", "release on postgres 0.10.0")):
            before = self.everything()
            self.world.test_env = None
            self.again(engine=engine)
            self.assertEqual(self.world.test_env, {"GMTEST_ENGINE": engine})
            self.assertEqual(self.everything()[:-1], before[:-1])
            self.assertIn(f"Nothing recorded, no commit: {engine} is already proven by {state}.",
                          self.report())

    def test_a_failure_leaves_the_file_and_says_its_state(self):
        self.world.test = runner.Done(1, "stack test: 1 passed, 1 failed, 0 not applicable\n")
        for engine, state in (("15", "proven by addition on postgres 0.10.0"),
                              ("16", "proven by addition on postgres 0.9.0"),
                              ("18", "not proven")):
            with self.subTest(engine=engine), \
                    self.leaves_nothing("step test: ", f"{engine} stays as it was: {state}"):
                self.again(engine=engine)

    def test_a_brick_without_a_recipe(self):
        self.edit("bricks/postgres/brick.yaml",
                  lambda d: d.update(additions={"none": "a reason"}))
        self.commit_all()
        self.again(engine="16")
        self.assertEqual(self.committed_files(), ["bricks/postgres/engines/16.yaml"])

    def test_what_is_refused(self):
        with self.leaves_nothing("14 is not an engine of brick postgres 0.10.0 (19, 18, "):
            self.again(engine="14")
        (self.root / "bricks/postgres/Dockerfile").write_text("FROM other\n")
        with self.leaves_nothing("uncommitted changes (bricks/postgres/Dockerfile)"):
            self.again()

    def test_the_database_the_version_reads(self):
        self.again("postgres-exporter", "0.20")
        self.assertEqual(self.world.test_env, {"GMTEST_ENGINE": "0.20",
                                               "GMTEST_READS_ENGINE": "17"})
        self.again("postgres-exporter", "0.21")
        self.assertEqual(self.world.test_env["GMTEST_READS_ENGINE"], "19")

    def test_a_leftover(self):
        path = "bricks/postgres/engines/14.yaml"
        TestLeftover.leave(self)
        self.world.test = runner.Done(2, "", "no")
        with self.leaves_nothing("14 stays as it was: not proven"):
            self.again(engine="14")
        self.world.test = runner.Done(0, PASSING)
        self.again(engine="14")
        self.assertEqual(self.committed_files(), [path])
        self.assertEqual(self.data(path)["minor"], "14.1")

    def test_a_leftover_never_takes_a_version_out_of_by_release(self):
        self.edit(FILE_19, lambda d: d.pop("proven"))
        with self.leaves_nothing("was left by an interrupted run", "git restore"):
            self.again(engine="19")


class TestNewer(CommandTest):
    """`gmctl engine list --newer` (§1.10)."""

    def test_the_versions_of_every_brick(self):
        for name in ("16", "17", "18"):
            self.edit(f"bricks/postgres/engines/{name}.yaml", lambda d: d.update(status="retired"))
        self.edit("bricks/postgres/engines/15.yaml", lambda d: d.update(minor="15.9"))
        shutil.copytree(REPO_ROOT / "bricks" / "pgbouncer", self.root / "bricks" / "pgbouncer")
        text, complete = engineadd.newer_text(None, self.outside)
        self.assertTrue(complete)
        lines = text.splitlines()
        self.assertEqual(lines[2:], """\
postgres 0.10.0 (postgresql)
  19        19.0            newest
  15        15.9            newer: 15.20
  13        13.23           newest
postgres-exporter 0.4.0 (postgres_exporter)
  0.21      0.21.1          newest
  0.20      0.20.1          newest""".splitlines())
        self.assertRegex(lines[0], r"^pgbouncer ")
        self.assertEqual(lines[1], "  no version may be added: brick.yaml says nothing of it")

    def test_a_publisher_that_cannot_be_read(self):
        asked = []

        def fetch(url):
            asked.append(url)
            if url == RELEASES:
                raise GmError("too many requests")
            return self.fetch(url)
        outside = engineadd.Outside(self.root, self.world.run, fetch, lambda: TODAY, print)
        text, complete = engineadd.newer_text(None, outside)
        self.assertFalse(complete)
        self.assertIn("  0.21      0.21.1          not read: too many requests\n", text)
        self.assertIn("  19        19.0            newest\n", text)
        self.assertEqual(len(asked), len(set(asked)), "an address asked twice")

    def test_the_command(self):
        for complete, code in ((True, 0), (False, 1)):
            with mock.patch.object(engineadd, "newer_text",
                                            lambda brick, c=complete: (f"of {brick}", c)), \
                    contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(["engine", "list", "postgres", "--newer"]), code)
            self.assertEqual(out.getvalue(), "of postgres\n")


class TestRunCommand(unittest.TestCase):

    def run_python(self, code, **more):
        return runner.run_command([sys.executable, "-c", code], "/", dict(os.environ), **more)

    def test_its_outputs_apart_and_its_lines_as_they_come(self):
        lines = []
        done = self.run_python("import sys; print('a'); print('b', file=sys.stderr); sys.exit(3)",
                               on_line=lines.append)
        self.assertEqual((done.code, done.stdout, done.stderr, done.timed_out),
                         (3, "a\n", "b\n", False))
        self.assertEqual(sorted(lines), ["a", "b"])

    def test_bytes_come_back_as_they_were(self):
        done = self.run_python("import sys; sys.stdout.buffer.write(b'\\xff\\r\\n\\x00')")
        self.assertEqual(done.stdout.encode("utf-8", "surrogateescape"), b"\xff\r\n\x00")

    def test_past_its_time_it_may_clean_up(self):
        done = self.run_python(
            "import time\ntry:\n    time.sleep(60)\n"
            "except KeyboardInterrupt:\n    print('cleaned')", timeout=1.5)
        self.assertEqual((done.stdout, done.timed_out), ("cleaned\n", True))

    def test_the_whole_group_ends(self):
        with mock.patch.object(runner, "CLEAN_UP_SECONDS", 1):
            done = self.run_python("import signal, time\n"
                                   "signal.signal(signal.SIGINT, signal.SIG_IGN)\n"
                                   "time.sleep(60)", timeout=1)
        self.assertEqual((done.code, done.timed_out), (-signal.SIGKILL, True))

    def test_a_command_that_is_not_there(self):
        with self.assertRaisesRegex(GmError, "^no-such-command: No such file"):
            runner.run_command(["no-such-command"], "/", {})


class TestNames(unittest.TestCase):

    def test_the_command_names_no_brick_and_no_product(self):
        """Master spec 5.2, capture W2 §1.1: what differs between bricks is in
        the brick. URLs are taken out first."""
        names = set()
        for path in (REPO_ROOT / "bricks").glob("*/brick.yaml"):
            names |= {path.parent.name, yaml.safe_load(path.read_text())["technology"]["name"]}
        self.assertIn("postgresql", names)
        for module in ("engineadd", "runner", "gitrepo", "images", "sources"):
            text = (REPO_ROOT / "tools" / "gm" / f"{module}.py").read_text()
            text = re.sub(r"https?://\S+", "", text)
            for name in sorted(names):
                with self.subTest(module=module, name=name):
                    self.assertNotRegex(text, rf"(?i)\b{re.escape(name)}\b")

    def test_the_command_writes_nothing_in_engines_itself(self):
        """engines.py is the folder's only writer (capture W1 §3.4)."""
        opened = {"engineadd": [], "gitrepo": [], "images": [],
                  "runner": ["self.path", 'folder / "lock"']}     # the log, the lock
        for module, expected in opened.items():
            text = (REPO_ROOT / "tools" / "gm" / f"{module}.py").read_text()
            with self.subTest(module=module):
                for word in ("write_text", "write_bytes", "unlink", "os.replace", "os.rename",
                             "shutil"):
                    self.assertNotIn(word, text)
                self.assertEqual(re.findall(r'open\(([^,)]+), "[wax]', text), expected)


if __name__ == "__main__":
    unittest.main()
