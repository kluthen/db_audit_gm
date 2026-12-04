"""The launcher, tools/play (v0.7 master spec 7.3, 7.6; captures W1 item 3
and W2 item 3): `assistant` and `gm` run their agent in Claude Code or
OpenCode, `gm` first writing its generated session settings, and the
launcher refuses a checkout on branch dev unless given --dev. Each test runs
a copy of the script in a fixture repository of its own (dev is never
created here), with a fixture home as HOME and the fake `claude` and
`opencode` of fakebin/ first on PATH."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.tests import FAKE_BIN, REPO_ROOT

PLAY = REPO_ROOT / "tools" / "play"

CLAUDE_ASSISTANT = ["claude", "--agent", "game-assistant",
                    "--settings", ".claude/game-assistant.settings.json"]
OPENCODE_ASSISTANT = ["opencode", "--agent", "game-assistant"]
GM_SETTINGS = ".claude/game-master.settings.json"
CLAUDE_GM = ["claude", "--agent", "game-master", "--settings", GM_SETTINGS]
OPENCODE_GM = ["opencode", "--agent", "game-master"]

DEV_REFUSAL = ("tools/play: this checkout is on branch dev; a game is played "
               "from a fresh clone of main (--dev overrides, for the build's tests)")

# The GM's own skills (capture W2 item 3): never set "off".
GM_WORKFLOWS = {"game-master-setup", "game-master-restart",
                "game-master-evaluation", "game-master-feedback"}
GM_HELPERS = {"scenario-format", "scenario-document", "data-register", "network-overview",
              "control-panel"}
GM_OWN = GM_WORKFLOWS | GM_HELPERS


def write_skill(directory, name=None):
    """A SKILL.md in `directory`, its frontmatter naming `name` (none: no
    frontmatter at all)."""
    directory.mkdir(parents=True, exist_ok=True)
    front = f"---\nname: {name}\ndescription: a fixture skill\n---\n" if name else ""
    (directory / "SKILL.md").write_text(front + "Fixture instructions.\n")


def git_env():
    """The environment without the caller's GIT_* variables (a hook's
    GIT_DIR would point the fixture's git at another repository)."""
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


class PlayTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="play-test-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.root = self.tmp / "clone"
        (self.root / "tools").mkdir(parents=True)
        shutil.copy2(PLAY, self.root / "tools" / "play")
        self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("-c", "user.name=test", "-c", "user.email=test@example.invalid",
                 "commit", "-q", "-m", "fixture")
        self.record = self.tmp / "record"
        self.home = self.tmp / "home"
        self.home.mkdir()

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, env=git_env(),
                       check=True, capture_output=True)

    def play(self, *args, cwd=None, exit_status=None, config_dir=None):
        env = git_env()
        env["PATH"] = f"{FAKE_BIN}{os.pathsep}{env.get('PATH', '')}"
        env["DBAGM_FAKE_RECORD"] = str(self.record)
        env["HOME"] = str(self.home)
        env.pop("CLAUDE_CONFIG_DIR", None)
        if config_dir is not None:
            env["CLAUDE_CONFIG_DIR"] = str(config_dir)
        if exit_status is not None:
            env["DBAGM_FAKE_EXIT"] = str(exit_status)
        return subprocess.run([str(self.root / "tools" / "play"), *args],
                              cwd=str(cwd or self.root), env=env,
                              capture_output=True, text=True)

    def recorded(self):
        """`(working directory, [tool, *arguments])` the fake ran with."""
        lines = self.record.read_text().splitlines()
        return lines[0], lines[1:]

    def assert_ran(self, proc, command):
        self.assertEqual(proc.returncode, 0, proc.stderr)
        cwd, ran = self.recorded()
        self.assertEqual(ran, command)
        self.assertEqual(cwd, str(self.root))

    def assert_usage_error(self, proc):
        self.assertEqual(proc.returncode, 2)
        self.assertIn("usage: tools/play <gm|assistant> [--opencode] [--dev]", proc.stderr)
        self.assertEqual(proc.stdout, "")
        self.assertFalse(self.record.exists())

    # assistant

    def test_assistant_runs_claude_with_its_settings(self):
        self.assert_ran(self.play("assistant"), CLAUDE_ASSISTANT)
        self.assertFalse((self.root / GM_SETTINGS).exists())

    def test_assistant_opencode_runs_opencode(self):
        self.assert_ran(self.play("assistant", "--opencode"), OPENCODE_ASSISTANT)

    def test_runs_from_the_repository_root(self):
        elsewhere = self.root / "deep" / "er"
        elsewhere.mkdir(parents=True)
        self.assert_ran(self.play("assistant", cwd=elsewhere), CLAUDE_ASSISTANT)
        self.assert_ran(self.play("assistant", "--opencode", cwd=self.tmp),
                        OPENCODE_ASSISTANT)

    def test_the_tools_exit_status_is_the_launchers(self):
        proc = self.play("assistant", exit_status=3)
        self.assertEqual(proc.returncode, 3)
        self.assertEqual(self.recorded()[1], CLAUDE_ASSISTANT)

    # the branch check

    def test_refuses_branch_dev_naming_why(self):
        self.git("checkout", "-q", "-b", "dev")
        for args in (["assistant"], ["assistant", "--opencode"], ["gm"]):
            with self.subTest(args=args):
                proc = self.play(*args)
                self.assertEqual(proc.returncode, 1)
                self.assertEqual(proc.stderr.strip(), DEV_REFUSAL)
                self.assertFalse(self.record.exists())

    def test_dev_flag_overrides_in_any_order(self):
        self.git("checkout", "-q", "-b", "dev")
        self.assert_ran(self.play("assistant", "--dev"), CLAUDE_ASSISTANT)
        self.assert_ran(self.play("assistant", "--dev", "--opencode"), OPENCODE_ASSISTANT)
        self.assert_ran(self.play("assistant", "--opencode", "--dev"), OPENCODE_ASSISTANT)

    def test_other_branches_and_detached_head_run(self):
        self.git("checkout", "-q", "-b", "develop")
        self.assert_ran(self.play("assistant"), CLAUDE_ASSISTANT)
        self.git("checkout", "-q", "--detach")
        self.assert_ran(self.play("assistant"), CLAUDE_ASSISTANT)

    # gm

    def skills_tree(self):
        """User, project and nested skills, as the GM's session would load
        them; returns every name the generated settings must turn off."""
        user = self.home / ".claude" / "skills"
        write_skill(user / "user-plain", "user-plain")
        write_skill(user / "user-dir", "user-renamed")      # either name invokes it
        write_skill(user / "user-bare")                     # no frontmatter: its directory
        target = self.tmp / "elsewhere" / "linked-target"
        write_skill(target, "linked-skill")
        (target / "back").symlink_to(self.tmp / "elsewhere")    # a loop, walked once
        (user / "linked").symlink_to(target)                # a symlinked skill directory
        write_skill(user / "synced" / "bucket" / "xlsx", "xlsx")    # nested
        write_skill(user / "scenario-format", "scenario-format")    # a GM helper, kept
        project = self.root / ".claude" / "skills"
        for name in GM_OWN | {"publish-main"}:
            write_skill(project / name, name)
        write_skill(project / "group" / "inner-skill", "inner-skill")
        write_skill(self.root / "scenarios" / "demo" / ".claude" / "skills" / "nested-skill",
                    "nested-skill")
        return {"user-plain", "user-dir", "user-renamed", "user-bare", "linked",
                "linked-skill", "xlsx", "publish-main", "inner-skill", "nested-skill"}

    def gm_settings(self):
        return json.loads((self.root / GM_SETTINGS).read_text())

    def test_gm_runs_claude_with_its_generated_settings(self):
        off = self.skills_tree()
        proc = self.play("gm")
        self.assert_ran(proc, CLAUDE_GM)
        self.assertEqual(proc.stderr, "")
        self.assertEqual(self.gm_settings(), {
            "skillOverrides": {name: "off" for name in sorted(off)},
            "disableBundledSkills": True,
            "autoMemoryEnabled": False,
        })

    def test_gm_settings_are_regenerated_at_each_launch(self):
        off = self.skills_tree()
        self.assert_ran(self.play("gm"), CLAUDE_GM)
        write_skill(self.home / ".claude" / "skills" / "installed-since", "installed-since")
        self.assert_ran(self.play("gm", cwd=self.root / "scenarios"), CLAUDE_GM)
        self.assertEqual(set(self.gm_settings()["skillOverrides"]), off | {"installed-since"})

    def test_gm_reads_the_user_skills_under_claude_config_dir(self):
        config = self.tmp / "config"
        write_skill(config / "skills" / "configured", "configured")
        write_skill(self.home / ".claude" / "skills" / "unused-home", "unused-home")
        self.assert_ran(self.play("gm", config_dir=config), CLAUDE_GM)
        self.assertEqual(self.gm_settings()["skillOverrides"], {"configured": "off"})

    def test_gm_with_no_skills_turns_none_off(self):
        self.assert_ran(self.play("gm"), CLAUDE_GM)
        self.assertEqual(self.gm_settings()["skillOverrides"], {})

    def test_gm_warns_of_every_enabled_plugin(self):
        (self.home / ".claude").mkdir()
        (self.home / ".claude" / "settings.json").write_text(json.dumps({"enabledPlugins": {
            "helper-kit@market": True, "idle-kit@market": False,
            "overridden-kit@market": True}}))
        (self.root / ".claude").mkdir()
        (self.root / ".claude" / "settings.local.json").write_text(json.dumps({
            "enabledPlugins": {"project-kit@team": True, "overridden-kit@market": False}}))
        proc = self.play("gm")
        self.assert_ran(proc, CLAUDE_GM)
        self.assertIn("warning: enabled plugins keep their skills visible to the GM",
                      proc.stderr)
        self.assertIn("helper-kit@market, project-kit@team;", proc.stderr)
        self.assertNotIn("idle-kit", proc.stderr)
        self.assertNotIn("overridden-kit", proc.stderr)

    def test_gm_opencode_runs_opencode_and_writes_no_settings(self):
        self.skills_tree()
        self.assert_ran(self.play("gm", "--opencode"), OPENCODE_GM)
        self.assertFalse((self.root / GM_SETTINGS).exists())

    def test_gm_runs_on_dev_with_the_dev_flag(self):
        self.git("checkout", "-q", "-b", "dev")
        self.assert_ran(self.play("gm", "--dev"), CLAUDE_GM)
        self.assert_ran(self.play("gm", "--opencode", "--dev"), OPENCODE_GM)

    def test_gm_settings_are_ignored_by_git(self):
        shutil.copy2(REPO_ROOT / ".gitignore", self.root / ".gitignore")
        self.git("add", ".gitignore")
        self.git("-c", "user.name=test", "-c", "user.email=test@example.invalid",
                 "commit", "-q", "-m", "gitignore")
        self.assert_ran(self.play("gm"), CLAUDE_GM)
        status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"],
                                cwd=self.root, env=git_env(), check=True,
                                capture_output=True, text=True).stdout
        self.assertEqual(status, "")

    def test_gm_stops_when_the_settings_cannot_be_written(self):
        (self.root / ".claude").mkdir()
        (self.root / (GM_SETTINGS + ".tmp")).mkdir()    # in the way of the write
        proc = self.play("gm")
        self.assertEqual(proc.returncode, 1)
        self.assertIn(f"tools/play gm: could not write {GM_SETTINGS}", proc.stderr)
        self.assertFalse(self.record.exists())

    # usage

    def test_unknown_verb_prints_the_usage(self):
        for args in (["referee"], [], ["--opencode", "assistant"], ["Assistant"]):
            with self.subTest(args=args):
                self.assert_usage_error(self.play(*args))

    def test_unknown_option_prints_the_usage(self):
        for args in (["assistant", "--claude"], ["assistant", "extra"],
                     ["gm", "--dev", "-x"]):
            with self.subTest(args=args):
                self.assert_usage_error(self.play(*args))

    def test_help_prints_the_usage_and_runs_nothing(self):
        for args in (["-h"], ["--help"], ["assistant", "--help"], ["gm", "-h"]):
            with self.subTest(args=args):
                proc = self.play(*args)
                self.assertEqual(proc.returncode, 0)
                self.assertIn("usage: tools/play <gm|assistant>", proc.stdout)
                self.assertEqual(proc.stderr, "")
                self.assertFalse(self.record.exists())


class LauncherFileTest(unittest.TestCase):
    def test_posix_shell_and_executable(self):
        self.assertTrue(PLAY.read_text().startswith("#!/bin/sh\n"))
        self.assertTrue(os.access(PLAY, os.X_OK))
        subprocess.run(["sh", "-n", str(PLAY)], check=True)

    def test_the_settings_it_passes_exist(self):
        self.assertTrue((REPO_ROOT / ".claude" / "game-assistant.settings.json").is_file())
        for agent in ("game-assistant", "game-master"):
            self.assertTrue((REPO_ROOT / ".claude" / "agents" / f"{agent}.md").is_file())
            self.assertTrue((REPO_ROOT / ".opencode" / "agents" / f"{agent}.md").is_file())

    def test_its_gm_skills_are_the_gms_own(self):
        """The fixed list matches the clone: a workflow skill renamed or added
        under .claude/skills/game-master-*/ fails here."""
        listed = re.search(r"^gm_skills='([^']*)'$", PLAY.read_text(), re.M)
        self.assertIsNotNone(listed)
        names = listed.group(1).split()
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(set(names), GM_OWN)
        skills = REPO_ROOT / ".claude" / "skills"
        self.assertEqual({p.name for p in skills.glob("game-master-*")}, GM_WORKFLOWS)
        for name in names:
            with self.subTest(skill=name):
                text = (skills / name / "SKILL.md").read_text()
                self.assertRegex(text, rf"\A---\n(?:.*\n)*?name: {re.escape(name)}\n")

    def test_the_generated_settings_are_ignored_by_git(self):
        subprocess.run(["git", "check-ignore", "-q", GM_SETTINGS], cwd=REPO_ROOT,
                       env=git_env(), check=True)


if __name__ == "__main__":
    unittest.main()
