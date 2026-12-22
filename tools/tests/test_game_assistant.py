"""The game assistant's definitions and session settings (v0.7 master spec
6, 7.2, 7.4): both dialects carry the same prompt, the shell history filter
they give drops every line carrying a credential (6.4), and the settings
file turns the GM's skills off, the automatic memory off, and denies the
three speed-bump commands. v1.1 (master spec 8.6, item 8): both dialects
let it run the `fogbank` CLI's read verbs and deny its write verbs. v1.2
(master spec 11, spec D816): both let it read the panel (`panel state`,
`panel history`) and deny a press (`panel press`, `gm-panel-press`). v1.3
(master spec 14, 18 item 11): both deny the three new provider requests
and any command naming either password file. v1.4 (master spec 12): its
two new managed requests meet the denies already there."""

import fnmatch
import json
import re
import subprocess
import unittest

from tools.tests import REPO_ROOT

CLAUDE_AGENT = REPO_ROOT / ".claude" / "agents" / "game-assistant.md"
OPENCODE_AGENT = REPO_ROOT / ".opencode" / "agents" / "game-assistant.md"
SETTINGS = REPO_ROOT / ".claude" / "game-assistant.settings.json"

# The GM's skills (7.4, 7.5): its four workflow skills and its helpers (v1.2
# adds control-panel).
GM_SKILLS = ("game-master-setup", "game-master-restart", "game-master-evaluation",
             "game-master-feedback", "scenario-format", "scenario-document",
             "data-register", "network-overview", "control-panel")

# The Fogbank CLI's write verbs and its request command, denied in both
# dialects (v1.1 master spec 8.6); each pattern is matched on the whole
# command line, so it holds through `ssh ... '<verb>'`.
FOGBANK_DENIED = ("*fogbank resize*", "*fogbank reboot*", "*fogbank set-param*",
                  "*fogbank enable-extension*", "*fogbank logs*--download*",
                  "*fogbank replication-role*", "*fogbank drop-replication-role*",
                  "*fogbank drop-slot*", "*gm-fogbank-request*")
# The panel's press and its request command, denied in both dialects (v1.2
# master spec 11): the buttons are the players' to press.
PANEL_DENIED = ("*panel press*", "*gm-panel-press*")
# The two password files, never read nor written (v1.3 master spec 14): the
# replication role's credentials and the application team's drop.
PASSWORD_DENIED = ("*fogbank/*/replication-*", "*panel/app-passwords*")
PASSWORD_READS = ["cat ~/fogbank/bookings/replication-appdb",
                  "grep -v ^# /home/player/fogbank/bookings/replication-appdb",
                  "ls -la ~/panel/app-passwords/",
                  "cat ~/panel/app-passwords/bookings-own/app_rw",
                  "printf %s s3cret > ~/panel/app-passwords/bookings-own/app_rw"]
SSH = "ssh -p 2222 player@10.0.0.5 '{}'"
PANEL_READS = ["panel state", "panel history", "cat /run/panel/state.json"]
PANEL_WRITES = ["panel press cutover-stop", "panel press run-report 2026-03",
                "sudo -n /usr/local/sbin/gm-panel-press"]
FOGBANK_READS = ["fogbank servers", "fogbank show db1", "fogbank types",
                 "fogbank events", "fogbank events db1", "fogbank budget",
                 "fogbank params db1", "fogbank logs db1"]
FOGBANK_WRITES = ["fogbank resize db1 std.m", "fogbank reboot db1",
                  "fogbank set-param db1 work_mem 8MB",
                  "fogbank set-param db1 track_functions pl",
                  "fogbank enable-extension db1 pg_trgm shop",
                  "fogbank enable-extension db1 plpgsql_check shop",
                  "fogbank logs db1 --download postgresql.log",
                  "fogbank replication-role db1 appdb db1-own",
                  "fogbank drop-replication-role db1 appdb",
                  "fogbank drop-slot db1 sub_appdb",
                  "sudo -n /usr/local/sbin/gm-fogbank-request"]

# The filter is given as `grep -a -v -i -E '<pattern>' ~/.bash_history`.
FILTER_RE = re.compile(r"grep -a -v -i -E '([^']+)' ~/\.bash_history")

KEPT = [
    "ls -la ~/reports/",
    "ssh -p 2222 player@10.0.0.5",
    "sudo -u postgres gm-validate",
    "curl -s http://monitoring:9090/api/v1/targets | jq .",
    "pgbadger --anonymize /var/log/postgresql/postgresql.log -o ~/reports/pgb.html",
    "psql -h db1 -U auditor -d shop",
    "less ~/report.md",
]
DROPPED = [
    "curl -H 'Authorization: Bearer eyJhbGciOi.abc' https://partner.example/status",
    "curl -H \"authorization: Basic YWRtaW46c2VjcmV0\" http://front/",
    "PGPASSWORD=s3cret psql -h db1 -U app shop",
    "psql 'host=db1 user=app password=s3cret dbname=shop'",
    "psql postgresql://app:s3cret@db1:5432/shop",
    "curl -u admin:s3cret http://partner/status",
    "curl --user=admin:s3cret http://partner/status",
    "export API_TOKEN=abc123",
    "curl -H 'X-Api-Key: abc123' https://partner/",
    "echo 'db1:5432:*:app:s3cret' >> ~/.pgpass",
    "export CLIENT_SECRET=abc",
]


def split_definition(path):
    """`(front matter, body)` of an agent definition."""
    text = path.read_text()
    match = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", text, re.S)
    if not match:
        raise AssertionError(f"{path}: no front matter")
    return match.group(1), match.group(2)


class DefinitionsTest(unittest.TestCase):
    def test_same_prompt_in_both_dialects(self):
        self.assertEqual(split_definition(CLAUDE_AGENT)[1],
                         split_definition(OPENCODE_AGENT)[1])

    def test_claude_code_tools(self):
        front, _ = split_definition(CLAUDE_AGENT)
        self.assertIn("name: game-assistant", front.splitlines())
        tools = re.search(r"^tools:\s*(.*)$", front, re.M).group(1)
        self.assertEqual([t.strip() for t in tools.split(",")],
                         ["Read", "Write", "Edit", "Bash", "WebFetch", "WebSearch"])

    def test_opencode_permissions(self):
        front, _ = split_definition(OPENCODE_AGENT)
        lines = front.splitlines()
        self.assertIn("mode: primary", lines)
        # The base first, then OpenCode's ask outside the clone (7.4).
        rules = lines[lines.index("permission:") + 1:lines.index("permission:") + 3]
        self.assertEqual(rules, ['  "*": deny', "  external_directory: ask"])
        for line in ("  skill: deny", "  task: deny", "  webfetch: allow",
                     "  websearch: allow", "  todowrite: allow"):
            self.assertIn(line, lines)
        # Last match wins: the catch-all comes first.
        edit = lines[lines.index("  edit:") + 1:lines.index("  edit:") + 3]
        self.assertEqual(edit, ['    "*": ask', '    "play/**": allow'])
        denied = FOGBANK_DENIED + PANEL_DENIED + PASSWORD_DENIED
        bash = lines[lines.index("  bash:") + 1:lines.index("  bash:") + 5 + len(denied)]
        self.assertEqual(bash, ['    "*": allow', '    "psql*": deny',
                                '    "docker*": deny', '    "*gmctl*": deny']
                         + [f'    "{p}": deny' for p in denied])

    def test_opencode_fogbank_verbs(self):
        """OpenCode's last matching rule decides; `*` matches any text."""
        front, _ = split_definition(OPENCODE_AGENT)
        lines = front.splitlines()
        start = lines.index("  bash:") + 1
        rules = []
        for line in lines[start:]:
            match = re.match(r'^    "(.*)": (allow|deny|ask)$', line)
            if not match:
                break
            rules.append(match.groups())

        def action(command):
            return [a for p, a in rules if fnmatch.fnmatchcase(command, p)][-1]

        for verb in FOGBANK_READS + PANEL_READS:
            self.assertEqual(action(SSH.format(verb)), "allow", verb)
        for verb in FOGBANK_WRITES + PANEL_WRITES + PASSWORD_READS:
            self.assertEqual(action(SSH.format(verb)), "deny", verb)


class HistoryFilterTest(unittest.TestCase):
    def test_filter_drops_credentials_only(self):
        _, body = split_definition(CLAUDE_AGENT)
        patterns = FILTER_RE.findall(body)
        self.assertTrue(patterns, "no history filter in the definition")
        self.assertEqual(len(set(patterns)), 1, "the filter differs between uses")
        result = subprocess.run(
            ["grep", "-a", "-v", "-i", "-E", patterns[0]],
            input="\n".join(KEPT + DROPPED) + "\n",
            capture_output=True, text=True, check=False)
        self.assertEqual(result.stdout.splitlines(), KEPT)


class SettingsTest(unittest.TestCase):
    def test_settings(self):
        settings = json.loads(SETTINGS.read_text())
        self.assertEqual(set(settings),
                         {"skillOverrides", "autoMemoryEnabled", "permissions"})
        for name in GM_SKILLS:
            self.assertEqual(settings["skillOverrides"].get(name), "off", name)
        self.assertTrue(all(v == "off" for v in settings["skillOverrides"].values()))
        self.assertIs(settings["autoMemoryEnabled"], False)
        self.assertEqual(settings["permissions"],
                         {"deny": ["Bash(psql:*)", "Bash(docker:*)",
                                   "Bash(tools/gmctl:*)"]
                          + [f"Bash({p})" for p in
                             FOGBANK_DENIED + PANEL_DENIED + PASSWORD_DENIED]})

    def test_settings_fogbank_verbs(self):
        """Claude Code's `*` in a Bash rule matches any text: a read verb
        meets no deny, a write verb meets one."""
        deny = json.loads(SETTINGS.read_text())["permissions"]["deny"]
        globs = [r[len("Bash("):-1] for r in deny if "fogbank" in r or "panel" in r]
        for verb in FOGBANK_READS + PANEL_READS:
            self.assertFalse(any(fnmatch.fnmatchcase(SSH.format(verb), g)
                                 for g in globs), verb)
        for verb in FOGBANK_WRITES + PANEL_WRITES + PASSWORD_READS:
            self.assertTrue(any(fnmatch.fnmatchcase(SSH.format(verb), g)
                                for g in globs), verb)


if __name__ == "__main__":
    unittest.main()
