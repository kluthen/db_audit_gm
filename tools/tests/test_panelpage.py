"""The game's control panel page (tools/gm/panelpage.py; v1.2 chunk 7,
master spec 6.8, capture W1 §3, W2 §12.3): fixture-panel's page as
generated, its shape (control-panel-player.md Part 3), a generator that
reads no answer key, the staleness check and the lint of the player
fields."""

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.gm import model, panelpage
from tools.tests import FIXTURES, ScenarioCopyTest

FIXTURE_PANEL = FIXTURES / "fixture-panel"
PAGE = FIXTURE_PANEL / "player" / "panel.md"


def body(text):
    """The page without its generated_from: header."""
    return text.split(panelpage.HEADER_CLOSE + "\n", 1)[1]


class TestFixturePage(unittest.TestCase):

    def setUp(self):
        self.panel = panelpage.expanded(FIXTURE_PANEL)
        self.text = PAGE.read_text()

    def test_committed_page_is_the_generated_one(self):
        self.assertEqual(self.text, panelpage.render(self.panel))
        out = []
        panelpage.check(self.panel, FIXTURE_PANEL, out)
        self.assertEqual(out, [])

    def test_opens_with_its_digests(self):
        self.assertEqual(panelpage.header_inputs(self.text), panelpage.inputs(self.panel))
        self.assertEqual(list(panelpage.header_inputs(self.text)),
                         [panelpage.PANEL_INPUT, panelpage.TEMPLATE])

    def test_shape_of_part_3(self):
        lines = body(self.text).splitlines()
        headings = [ln for ln in lines if ln.startswith("#")]
        self.assertEqual(headings, ["# This game's control panel", "## Operations team",
                                    "## Order service team"])
        team = lines.index("## Order service team")
        # the template's player text first, then its table, then the states
        self.assertEqual(lines[team + 2], "These buttons let you coordinate a change of "
                                          "database with the")
        table = lines.index("| Button | Available | Confirms | Again? |")
        self.assertGreater(table, team)
        self.assertEqual(lines[table + 2:table + 7], [
            "| Freeze changes (holds: producer/close-day) | Not started | no | no |",
            "| Stop the application | Frozen | yes | no |",
            "| Start the application on db, upgraded | Application stopped | yes | no |",
            "| Roll back to db | Application stopped; Running on db, upgraded | yes | "
            "after Stop the application again |",
            "| Close the change | Frozen; Running on db, upgraded | no | no |"])
        self.assertEqual(lines[table + 8], (
            "States: Not started → Frozen → Application stopped → Running on db, upgraded → "
            "Closed. Roll back to db returns to Frozen. Close the change from Frozen leads to "
            "Closed."))
        report = next(ln for ln in lines if ln.startswith("- **Run a report now**: "))
        self.assertIn("Choice: Month, one of the last 12 months.", report)
        self.assertTrue(report.endswith("Asks to confirm. Can be asked again once the last run "
                                        "has finished."))
        job = next(ln for ln in lines if ln.startswith("- **Run a job now**: "))
        self.assertIn("Choice: Job, one of the scheduled jobs.", job)
        self.assertNotIn("Asks to confirm", job)

    def test_template_labels_substituted(self):
        self.assertNotIn("<label:", self.text)
        self.assertIn("- **Start the application on db, upgraded**: your side is done", self.text)
        self.assertIn("7. Watch the application's logs", self.text)
        self.assertIn("you can't fix it quickly, **Roll back to db**.", self.text)

    def test_check_only(self):
        with contextlib.redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(panelpage.main(["--check", str(FIXTURE_PANEL)]), 0)
        self.assertIn("current", stdout.getvalue())


class TestSpoilerSafeInputs(unittest.TestCase):

    def test_reads_no_actions_valid_when_or_delays(self):
        panel = panelpage.expanded(FIXTURE_PANEL)
        page = body(panelpage.render(panel))
        for button in panel["buttons"]:
            button["actions"] = [{"action": "secret", "args": ["secret"], "options": {}}]
            button["delay"] = 9999
        self.assertEqual(body(panelpage.render(panel)), page)


class PageCopyTest(ScenarioCopyTest):
    """A fresh copy of fixture-panel per test."""

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-panel"
        shutil.copytree(FIXTURE_PANEL, self.scenario)
        self.page = self.scenario / "player" / "panel.md"

    def problems(self, root=model.REPO_ROOT):
        out = []
        panelpage.check(panelpage.expanded(self.scenario), self.scenario, out, root)
        return out

    def use(self, **change):
        self.edit_yaml("scenario.yaml", lambda d: d["panel"]["use"][0].update(change))


class TestGenerator(PageCopyTest):

    def test_reads_no_answer_key(self):
        shutil.rmtree(self.scenario / "gm")
        self.page.unlink()
        panelpage.generate(self.scenario)
        self.assertEqual(self.page.read_text(), PAGE.read_text())

    def test_dropped_buttons_leave_the_player_text(self):
        # a blue/green cutover keeps Freeze and Close only (master spec 6.5)
        override = {name: {"drop": True} for name in ("stop", "start", "rollback")}
        override["close"] = {"valid_in": ["frozen"]}
        self.use(override=override)
        panelpage.generate(self.scenario)
        text = self.page.read_text()
        for gone in ("**Stop the application**", "Start the application on",
                     "Roll back to db**"):
            self.assertNotIn(gone, text)
        self.assertIn("3. **Freeze changes**, then prepare", text)
        self.assertIn("4. Finish the move, and check the data.\n5. **Close the change**.", text)
        self.assertIn("States: Not started → Frozen → Closed.\n", text)

    def test_refuses_a_panel_that_does_not_expand(self):
        self.edit_yaml("scenario.yaml", lambda d: d["panel"].update(teams="ops"))
        with self.assertRaises(panelpage.PageError):
            panelpage.generate(self.scenario)
        self.edit_yaml("scenario.yaml", lambda d: d.pop("panel"))
        with self.assertRaises(panelpage.PageError) as cm:
            panelpage.generate(self.scenario)
        self.assertIn("no panel", cm.exception.problems[0])

    def test_command_line(self):
        self.page.unlink()
        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            self.assertEqual(panelpage.main(["--check", str(self.scenario)]), 1)
        self.assertIn("player/panel.md: missing file", stderr.getvalue())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(panelpage.main([str(self.scenario)]), 0)
        self.assertEqual(self.page.read_text(), PAGE.read_text())

    def test_choice_phrases(self):
        phrase = panelpage._choice_phrase
        self.assertEqual(phrase({"values": ["a", "b"]}), "one of a, b")
        self.assertEqual(phrase({"values": {"computed": "last-4-weeks"}}),
                         "one of the last 4 weeks")
        self.assertEqual(phrase({"values": {"computed": "last-1-years"}}), "the last year")
        self.assertEqual(phrase({"values": {"computed": "jobs:producer"}}),
                         "one of producer's scheduled jobs")


class TestStaleness(PageCopyTest):

    def test_current(self):
        self.assertEqual(self.problems(), [])

    def test_a_panel_change_makes_it_stale(self):
        def edit(d):
            d["panel"]["buttons"][0]["description"] = "Runs a job now."
        self.edit_yaml("scenario.yaml", edit)
        self.assertEqual(self.problems(), [
            f"player/panel.md: generated_from: {panelpage.PANEL_INPUT} changed since the page "
            "was generated (its digest differs): stale page: regenerate with the control-panel "
            "skill"])
        panelpage.generate(self.scenario)
        self.assertEqual(self.problems(), [])

    def test_a_change_outside_the_panel_does_not(self):
        self.edit_yaml("scenario.yaml", lambda d: d.update(title="Another title"))
        self.assertEqual(self.problems(), [])

    def test_a_template_change_makes_it_stale(self):
        root = self.tmp / "root"
        template = root / panelpage.TEMPLATE
        template.parent.mkdir(parents=True)
        template.write_text((model.REPO_ROOT / panelpage.TEMPLATE).read_text() + "\nMore.\n")
        problems = self.problems(root)
        self.assertEqual(len(problems), 1)
        self.assertIn(f"generated_from: {panelpage.TEMPLATE} changed", problems[0])

    def test_a_page_without_its_header(self):
        self.page.write_text(body(self.page.read_text()))
        self.assertEqual(self.problems(), [
            "player/panel.md: does not open with its generated_from: digests: stale page: "
            "regenerate with the control-panel skill"])

    def test_a_digest_unlisted_or_extra(self):
        text = self.page.read_text().replace(f"  {panelpage.TEMPLATE}:", "  other.md:")
        self.page.write_text(text)
        problems = self.problems()
        self.assertIn(f"player/panel.md: generated_from: {panelpage.TEMPLATE} not listed, an "
                      "input of the page: stale page: regenerate with the control-panel skill",
                      problems)
        self.assertIn("player/panel.md: generated_from: other.md is no input of the page: "
                      "stale page: regenerate with the control-panel skill", problems)

    def test_a_page_with_no_panel(self):
        out = []
        panelpage.check(None, self.scenario, out)
        self.assertEqual(out, ["player/panel.md: the scenario declares no panel: remove the page"])

    def test_no_page_is_not_stale(self):
        self.page.unlink()
        self.assertEqual(self.problems(), [])

    def test_a_page_generated_before_holds_is_stale(self):
        # spec D794: the expansion gained `holds`, so a page generated from the
        # expansion without it no longer matches
        before = panelpage.expanded(self.scenario)
        for button in before["buttons"]:
            del button["holds"]
        self.page.write_text(panelpage.render(before))
        self.assertIn("stale page", "\n".join(self.problems()))
        self.assertNotIn("(holds:", self.page.read_text())


class TestLint(unittest.TestCase):

    def setUp(self):
        self.panel = panelpage.expanded(FIXTURE_PANEL)
        self.instances = [("f2", "fixture-dropped-index", "the index serving lookups by "
                           "customer is gone", {"column": "customer_id", "database": "shop",
                                                "flag": True, "ids": [7, "x"]})]

    def lint(self, words=("planted", "virtual clock"), nodes=()):
        out = []
        panelpage.lint(self.panel, self.instances, list(words), out, list(nodes))
        return out

    def button(self, bid):
        return next(b for b in self.panel["buttons"] if b["id"] == bid)

    def test_clean(self):
        self.assertEqual(self.lint(), [])

    def test_each_player_field(self):
        self.panel["teams"]["ops"] = "Fixture-Dropped-Index team"
        self.panel["states"]["names"]["frozen"] = "Frozen by the virtual\n clock"
        self.button("run-job")["description"] = "Runs it. The index serving lookups by customer is gone."
        self.button("run-job")["choice"]["label"] = "customer_id"
        self.button("cutover-stop")["confirm"] = "The planted thing stops. Continue?"
        self.button("cutover-close")["ack"]["done"] = "Done for shop at {time}"
        self.button("run-report")["label"] = "Run report 7"
        self.button("run-report")["choice"] = {"name": "x", "label": "Pick", "values": ["a", "x"]}
        out = self.lint()
        expect = [
            ("panel.teams.ops", "fault instance f2's fault id 'fixture-dropped-index'"),
            ("panel.states.frozen", "the spoiler word 'virtual clock'"),
            ("panel.buttons[run-job].description", "fault instance f2's title"),
            ("panel.buttons[run-job].choice.label",
             "fault instance f2's parameter value 'customer_id'"),
            ("panel.buttons[cutover-stop].confirm", "the spoiler word 'planted'"),
            ("panel.buttons[cutover-close].ack.done",
             "fault instance f2's parameter value 'shop'"),
            ("panel.buttons[run-report].label", "fault instance f2's parameter value '7'"),
            ("panel.buttons[run-report].choice.values",
             "fault instance f2's parameter value 'x'")]
        for where, what in expect:
            self.assertIn(f"scenario.yaml: {where}: names {what}: a player field gives nothing "
                          "away (master spec 6.8)", out)
        self.assertEqual(len(out), len(expect))

    def test_whole_words_only(self):
        self.button("run-job")["description"] = "Runs the shopping list and the shop-floor job."
        out = self.lint()
        self.assertEqual(len(out), 1)       # shop-floor names shop; shopping does not
        self.assertIn("parameter value 'shop'", out[0])

    def test_held_jobs_are_a_player_field(self):
        self.button("cutover-freeze")["holds"] = ["producer/customer_id"]
        self.assertEqual(self.lint(), [
            "scenario.yaml: panel.buttons[cutover-freeze].holds: names fault instance f2's "
            "parameter value 'customer_id': a player field gives nothing away (master spec "
            "6.8)"])

    # capture W3 §3.4 (spec D884): node names are masked before the parameter values

    def test_a_node_that_is_a_parameter_value_may_be_named(self):
        self.instances[0][3]["target"] = "Warehouse-DB"
        self.button("run-job")["label"] = "Move warehouse-db now"
        self.assertEqual(len(self.lint()), 1)       # without the node names, refused
        self.assertEqual(self.lint(nodes=("bastion", "warehouse-db")), [])

    def test_a_parameter_value_inside_a_node_name(self):
        nodes = ("bastion", "shop-db", "shop replica")
        self.button("run-job")["label"] = "Restart shop-db"
        self.button("run-report")["label"] = "Rebuild the Shop  Replica"
        self.assertEqual(self.lint(nodes=nodes), [])
        self.button("run-job")["description"] = "Backs up shop, then restarts shop-db."
        self.assertEqual(self.lint(nodes=nodes), [
            "scenario.yaml: panel.buttons[run-job].description: names fault instance f2's "
            "parameter value 'shop': a player field gives nothing away (master spec 6.8)"])

    def test_spoiler_words_are_matched_inside_node_names(self):
        self.instances[0][3]["host"] = "planted-db"
        self.button("run-job")["label"] = "Restart planted-db"
        self.assertEqual(self.lint(nodes=("planted-db",)), [
            "scenario.yaml: panel.buttons[run-job].label: names the spoiler word 'planted': "
            "a player field gives nothing away (master spec 6.8)"])

    def test_booleans_are_no_values(self):
        self.button("run-job")["description"] = "True to its schedule."
        self.assertEqual(self.lint(), [])

    def test_spoiler_words_file(self):
        root = Path(self._tmp()) / "root"
        (root / "game-mode").mkdir(parents=True)
        (root / panelpage.SPOILER_WORDS).write_text("# a comment\n\nplanted\n  virtual clock \n")
        self.assertEqual(panelpage.spoiler_words(root), ["planted", "virtual clock"])
        self.assertEqual(panelpage.spoiler_words(root / "none"), [])
        self.assertIn("planted", panelpage.spoiler_words())

    def _tmp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return tmp.name


if __name__ == "__main__":
    unittest.main()
