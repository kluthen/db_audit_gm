"""The game master's definitions and skills (v0.7 master spec 7.1, 7.5;
capture W2): both dialects carry the same prompt, the Claude Code one the
tools its work needs with `Skill`, the OpenCode one exactly the GM's eight
skills allowed; the workflow skills are named `game-master-<workflow>` and
the old `game-master` skill is gone."""

import re
import unittest

import yaml

from tools.tests import REPO_ROOT

CLAUDE_AGENT = REPO_ROOT / ".claude" / "agents" / "game-master.md"
OPENCODE_AGENT = REPO_ROOT / ".opencode" / "agents" / "game-master.md"
SKILLS = REPO_ROOT / ".claude" / "skills"

# Capture W2 items 1 and 3: the four workflow skills, then the five helpers
# (control-panel from v1.2, spec D816).
WORKFLOWS = ("game-master-setup", "game-master-restart",
             "game-master-evaluation", "game-master-feedback")
HELPERS = ("scenario-format", "scenario-document", "data-register",
           "network-overview", "control-panel")


def split_definition(path):
    """`(front matter, body)` of an agent definition or a skill."""
    text = path.read_text()
    match = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", text, re.S)
    if not match:
        raise AssertionError(f"{path}: no front matter")
    return yaml.safe_load(match.group(1)), match.group(2)


class DefinitionsTest(unittest.TestCase):
    def test_same_prompt_in_both_dialects(self):
        claude_front, claude_body = split_definition(CLAUDE_AGENT)
        opencode_front, opencode_body = split_definition(OPENCODE_AGENT)
        self.assertEqual(claude_body, opencode_body)
        self.assertEqual(claude_front["description"], opencode_front["description"])

    def test_claude_code_tools(self):
        front, _ = split_definition(CLAUDE_AGENT)
        self.assertEqual(front["name"], "game-master")
        self.assertEqual([t.strip() for t in front["tools"].split(",")],
                         ["Read", "Write", "Edit", "Bash", "Skill"])

    def test_opencode_permissions(self):
        front, _ = split_definition(OPENCODE_AGENT)
        self.assertEqual(front["mode"], "primary")
        # The base first, and no ask outside the clone: the base refuses it (7.5).
        self.assertEqual(next(iter(front["permission"].items())), ("*", "deny"))
        self.assertNotIn("external_directory", front["permission"])
        skill = front["permission"]["skill"]
        # Last match wins: the catch-all comes first.
        self.assertEqual(list(skill), ["*", *WORKFLOWS, *HELPERS])
        self.assertEqual(skill["*"], "deny")
        self.assertTrue(all(skill[name] == "allow" for name in (*WORKFLOWS, *HELPERS)))


class SkillsTest(unittest.TestCase):
    def test_workflow_skills(self):
        found = sorted(p.name for p in SKILLS.glob("game-master-*") if p.is_dir())
        self.assertEqual(found, sorted(WORKFLOWS))
        for name in WORKFLOWS:
            front, _ = split_definition(SKILLS / name / "SKILL.md")
            self.assertEqual(front["name"], name)
            self.assertNotIn("disable-model-invocation", front)

    def test_old_skill_removed(self):
        self.assertFalse((SKILLS / "game-master").exists())

    def test_command_reference_is_no_skill(self):
        # Capture W2 item 2: gmctl.md is a reference beside the setup skill.
        self.assertTrue((SKILLS / "game-master-setup" / "gmctl.md").is_file())


if __name__ == "__main__":
    unittest.main()
