"""The control panel as declared (tools/gm/panelspec.py; v1.2 chunk 1b,
master spec 6.3 to 6.5, capture W1 §3): fixture-panel's expansion, the
`cutover` template with its overrides, computed choices, and the
loader's refusal of each panel check."""

import datetime
import shutil

from tools.gm import model, panelpage, panelspec
from tools.tests import FIXTURES, ScenarioCopyTest
from tools.tests.test_model import RefusalAsserts

FIXTURE_PANEL = FIXTURES / "fixture-panel"

CUTOVER_IDS = ["cutover-freeze", "cutover-stop", "cutover-start", "cutover-rollback",
               "cutover-close"]
BUTTON_KEYS = ["id", "team", "label", "description", "choice", "valid_in", "moves_to",
               "repeatable", "confirm", "actions", "delay", "ack", "template", "holds"]


def by_id(panel):
    return {b["id"]: b for b in panel["buttons"]}


def actions(button):
    return [(a["action"], a["args"]) for a in button["actions"]]


class TestFixturePanel(ScenarioCopyTest):

    def setUp(self):
        super().setUp()
        self.panel = panelspec.expand(model.load_scenario(FIXTURE_PANEL))

    def test_no_panel_expands_to_none(self):
        self.assertIsNone(panelspec.expand(model.load_scenario(self.scenario)))

    def test_teams_and_button_order(self):
        self.assertEqual(self.panel["teams"], {"ops": "Operations team",
                                               "app": "Order service team"})
        self.assertEqual([b["id"] for b in self.panel["buttons"]],
                         CUTOVER_IDS + ["run-job", "run-report"])
        for button in self.panel["buttons"]:
            self.assertEqual(list(button), BUTTON_KEYS)

    def test_cutover_states(self):
        self.assertEqual(self.panel["states"], {
            "initial": "not-started",
            "names": {"not-started": "Not started", "frozen": "Frozen",
                      "stopped": "Application stopped",
                      "running-on-target": "Running on db, upgraded", "closed": "Closed"}})

    def test_cutover_buttons_as_master_spec_6_5(self):
        b = by_id(self.panel)
        shape = {bid: (b[bid]["valid_in"], b[bid]["moves_to"], b[bid]["repeatable"],
                       b[bid]["confirm"] is not None, b[bid]["delay"]) for bid in CUTOVER_IDS}
        self.assertEqual(shape, {
            "cutover-freeze": (["not-started"], "frozen", False, False, 0),
            "cutover-stop": (["frozen"], "stopped", False, True, 60),
            "cutover-start": (["stopped"], "running-on-target", False, True, 120),
            "cutover-rollback": (["stopped", "running-on-target"], "frozen", True, True, 60),
            "cutover-close": (["frozen", "running-on-target"], "closed", False, False, 0)})
        self.assertEqual([b[bid]["label"] for bid in CUTOVER_IDS],
                         ["Freeze changes", "Stop the application",
                          "Start the application on db, upgraded", "Roll back to db",
                          "Close the change"])
        for bid in CUTOVER_IDS:
            self.assertEqual((b[bid]["team"], b[bid]["template"]), ("app", "cutover"))
        # spec D794: Freeze's held jobs, a player field; [] on every other button
        self.assertEqual({bid: b[bid]["holds"] for bid in b}, {
            "cutover-freeze": ["producer/close-day"], "cutover-stop": [], "cutover-start": [],
            "cutover-rollback": [], "cutover-close": [], "run-job": [], "run-report": []})

    def test_cutover_actions_in_place_with_releases(self):
        b = by_id(self.panel)
        self.assertEqual(actions(b["cutover-freeze"]), [
            ("freeze-releases", ["producer"]), ("pause-jobs", ["producer/close-day"])])
        self.assertEqual(actions(b["cutover-stop"]), [("maintenance-on", ["producer", "hold"])])
        # source and target the same node: no repoint-apps
        self.assertEqual(actions(b["cutover-start"]), [
            ("deploy-release", ["producer", "v2"]), ("maintenance-off", ["producer"])])
        self.assertEqual(actions(b["cutover-rollback"]), [
            ("deploy-release", ["producer", "legacy"]), ("maintenance-off", ["producer"])])
        self.assertEqual(actions(b["cutover-close"]), [
            ("resume-jobs", ["producer/close-day"]), ("unfreeze-releases", ["producer"])])

    def test_routine_buttons(self):
        b = by_id(self.panel)
        run_job = b["run-job"]
        self.assertEqual(run_job["choice"], {"name": "job", "label": "Job",
                                             "values": {"computed": "jobs"}})
        self.assertEqual((run_job["valid_in"], run_job["moves_to"], run_job["repeatable"]),
                         ("any", None, True))
        self.assertEqual(run_job["actions"], [{"action": "run-job", "args": ["{job}"],
                                               "options": {}}])
        report = b["run-report"]
        self.assertEqual(report["actions"], [{
            "action": "run-report", "args": ["producer/weekly-report"],
            "options": {"period": "{month}", "on": "db"}}])
        self.assertEqual(report["delay"], 120)
        self.assertEqual(report["ack"], panelspec.GENERIC_ACK)       # defaults filled in
        self.assertEqual(run_job["ack"]["done"], "{job} completed at {time}")

    def test_answer_key_panel_normalised(self):
        key = model.load_scenario(FIXTURE_PANEL).answer_key["panel"]
        self.assertEqual(key["cutover-stop"], {
            # a bare path: no change, so the scenario's only postgres node (W2 §11)
            "valid_when": [{"script": "checks/ready.sh", "on": "db"}],
            "expected": {"press": "after-ready"},
            "judged": "a stop once the target is ready; earlier is an outage for nothing"})
        self.assertEqual(key["run-report"]["valid_when"], [])
        self.assertIsNone(key["run-report"]["expected"])


class TestChoiceValues(ScenarioCopyTest):

    def test_periods(self):
        today = datetime.date(2026, 3, 15)
        months = {"values": {"computed": "last-3-months"}}
        self.assertEqual(panelspec.choice_values(months, today), ["2026-02", "2026-01", "2025-12"])
        weeks = {"values": {"computed": "last-2-weeks"}}
        self.assertEqual(panelspec.choice_values(weeks, datetime.date(2026, 1, 7)),
                         ["2026-W01", "2025-W52"])          # 2026-01-07 is in 2026-W02
        years = {"values": {"computed": "last-2-years"}}
        self.assertEqual(panelspec.choice_values(years, today), ["2025", "2024"])

    def test_fixed_values(self):
        self.assertEqual(panelspec.choice_values({"values": ["a", "b"]}, None), ["a", "b"])

    def test_jobs(self):
        sc = model.load_scenario(FIXTURE_PANEL)
        jobs = ["producer/close-day", "producer/weekly-report", "producer/sweep"]
        self.assertEqual(panelspec.choice_values({"values": {"computed": "jobs"}}, None, sc), jobs)
        self.assertEqual(panelspec.choice_values({"values": {"computed": "jobs:producer"}},
                                                 None, sc), jobs)
        with self.assertRaises(ValueError):
            panelspec.choice_values({"values": {"computed": "jobs"}}, None)

    def test_parse_action(self):
        self.assertEqual(panelspec.parse_action("run-report r/m period={month} on=reports x"), {
            "action": "run-report", "args": ["r/m", "x"],
            "options": {"period": "{month}", "on": "reports"}})


class PanelCopyTest(RefusalAsserts, ScenarioCopyTest):
    """A fresh copy of fixture-panel per test."""

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-panel"
        shutil.copytree(FIXTURE_PANEL, self.scenario)

    def edit_yaml(self, relpath, change):
        """The edit, then the panel's page regenerated as the GM does (a
        panel that does not expand keeps the old one)."""
        super().edit_yaml(relpath, change)
        try:
            panelpage.generate(self.scenario)
        except panelpage.PageError:
            pass

    def panel(self, change):
        self.edit_yaml("scenario.yaml", lambda d: change(d["panel"]))

    def use(self, **change):
        def edit(panel):
            for key, value in change.items():
                if value is None:
                    panel["use"][0].pop(key, None)
                else:
                    panel["use"][0][key] = value
        self.panel(edit)

    def button(self, bid, **change):
        def edit(panel):
            button = next(b for b in panel["buttons"] if b["id"] == bid)
            for key, value in change.items():
                if value is None:
                    button.pop(key, None)
                else:
                    button[key] = value
        self.panel(edit)

    def expanded(self):
        return panelspec.expand(self.load())


class TestCutoverOverrides(PanelCopyTest):

    def test_override_replaces_a_field_whole(self):
        self.use(override={"rollback": {"valid_in": ["stopped"], "repeatable": False,
                                        "ack": {"done": "Back at {time}"}}})
        rollback = by_id(self.expanded())["cutover-rollback"]
        self.assertEqual((rollback["valid_in"], rollback["repeatable"]), (["stopped"], False))
        self.assertEqual(rollback["ack"]["done"], "Back at {time}")
        self.assertEqual(rollback["ack"]["running"], panelspec.GENERIC_ACK["running"])

    def test_drop(self):
        # a blue/green cutover keeping Freeze and Close only (master spec 6.5): the
        # template's states no remaining button names go with the dropped buttons
        override = {name: {"drop": True} for name in ("stop", "start", "rollback")}
        self.use(override=override)
        self.edit_yaml("gm/answer-key.yaml", lambda d: d["panel"].pop("cutover-stop"))
        self.assertRefused("panel.states: running-on-target is never reached")
        override["close"] = {"valid_in": ["frozen"]}
        self.use(override=override)
        panel = self.expanded()
        self.assertEqual([b["id"] for b in panel["buttons"]],
                         ["cutover-freeze", "cutover-close", "run-job", "run-report"])
        self.assertEqual(list(panel["states"]["names"]), ["not-started", "frozen", "closed"])

    def test_another_node_repoints_and_no_releases_only_repoint(self):
        def edit(d):
            d["panel"]["use"][0]["target"] = {"node": "producer", "label": "the new one"}
            del d["panel"]["use"][0]["releases"]
            del d["panel"]["use"][0]["held_jobs"]
            del d["panel"]["use"][0]["maintenance"]
        self.edit_yaml("scenario.yaml", edit)
        b = by_id(self.expanded())
        self.assertEqual(actions(b["cutover-start"]), [
            ("repoint-apps", ["producer", "producer"]), ("maintenance-off", ["producer"])])
        self.assertEqual(actions(b["cutover-rollback"]), [
            ("repoint-apps", ["producer", "db"]), ("maintenance-off", ["producer"])])
        self.assertEqual(actions(b["cutover-freeze"]), [("freeze-releases", ["producer"])])
        self.assertEqual(actions(b["cutover-stop"]), [("maintenance-on", ["producer", "refuse"])])

    def test_override_refusals(self):
        self.use(override={"pause": {"drop": True}, "stop": {"id": "x", "colour": "red"},
                           "close": {"drop": True, "label": "x"}})
        self.assertRefused("panel.use[cutover].override.pause: not a button of cutover",
                           "panel.use[cutover].override.stop.id: not a field an override sets",
                           "panel.use[cutover].override.stop.colour: not a field",
                           "panel.use[cutover].override.close: drop: true with other fields")

    def test_parameter_refusals(self):
        self.use(apps=None, source={"node": "nowhere", "label": "x"}, maintenance="wait",
                 releases={"new": "releases/v3/", "old": "x"}, colour="red")
        self.assertRefused("panel.use[cutover].apps: missing (required by cutover)",
                           "panel.use[cutover].source.node: nowhere is not a node",
                           "panel.use[cutover].maintenance: 'wait' is not refuse or hold",
                           "panel.use[cutover].releases: not {legacy, new}",
                           "panel.use[cutover].colour: not a parameter of cutover")

    def test_unknown_template(self):
        self.use(template="blue-green")
        self.assertRefused("panel.use[0].template: 'blue-green' is not a template (cutover)")


class TestPanelRefusals(PanelCopyTest):

    def test_team_not_declared(self):
        self.button("run-job", team="dba")
        self.assertRefused("panel: button run-job: team dba is not declared (panel.teams)")

    def test_action_not_in_catalogue(self):
        self.button("run-job", actions=["restart-node db"])
        self.assertRefused("panel: button run-job: action restart-node is not in the catalogue")

    def test_action_arguments_name_existing_things(self):
        self.button("run-report", actions=[
            "run-report producer/monthly period={month} on=nowhere",
            "run-job db/close-day", "pause-jobs producer/close-day producer/nightly",
            "freeze-releases db", "deploy-release producer v9", "repoint-apps producer nowhere",
            "pause-producer ghost", "run-report producer/sweep"])
        self.assertRefused(
            "action run-report: producer/monthly: monthly is not a job of producer's jobs.yaml",
            "action run-report: nowhere is not a node",
            "action run-job: db/close-day: db is not a scheduler node",
            "action pause-jobs: producer/nightly: nightly is not a job",
            "action freeze-releases: db is not a scheduler node",
            "action deploy-release: releases/v9/producer/: missing folder",
            "action repoint-apps: nowhere is not a node",
            "action pause-producer: ghost is not a node",
            "action run-report: period=<p> missing")

    def test_repoint_apps_needs_a_database_connection(self):
        # spec D792: an app with no sql/postgresql connection has nothing to repoint
        def edit(d):
            for conn in d["connections"].values():
                conn["driver"] = "http"
        self.edit_yaml("nodes/producer/schedule.yaml", edit)
        self.button("run-job", actions=["repoint-apps producer db"])
        self.assertRefused("panel: button run-job: action repoint-apps: producer has no "
                           "database connection")

    def test_cutover_apps_on_their_source(self):
        self.use(source={"node": "producer", "label": "the producer"})
        self.assertRefused("panel.use[cutover].apps: producer's database host is db, not the "
                           "source producer (spec D792)")

    def test_report_on_a_script_job_needs_its_source(self):
        def edit(d):
            d["jobs"].append({"name": "copy", "key": "orders.lookup", "at": "0 3 * * *",
                              "connections": {"target": "app"}})
        self.edit_yaml("nodes/producer/jobs.yaml", edit)
        self.button("run-report", actions=["run-report producer/copy period={month} on=db"])
        self.assertRefused("action run-report: on=: producer/copy is a script job without a "
                           "source connection to point")

    def test_app_database(self):
        sc = self.load()
        self.assertEqual(panelspec.app_database(sc, "producer"), ("db", ["app", "reports"]))
        self.assertEqual(panelspec.app_database(sc, "db"), (None, []))
        self.assertEqual(panelspec.scheduler_job(sc, "producer", "weekly-report")["connection"],
                         "reports")
        self.assertEqual(panelspec.scheduler_job(
            sc, "producer", "weekly-report",
            "jobs:\n  - {name: weekly-report, key: k, connection: app, at: '0 6 * * 1'}\n"
        )["connection"], "app")
        self.assertIsNone(panelspec.scheduler_job(sc, "producer", "absent"))

    def test_the_bastion_maps_the_panel_page(self):
        # capture W2 §12.3: a panel needs panel.md: player/panel.md on its bastion
        self.edit_yaml("scenario.yaml", lambda d: next(
            n for n in d["nodes"] if n["name"] == "bastion")["seed_files"].pop("panel.md"))
        self.assertRefused("scenario.yaml: nodes[bastion].seed_files.panel.md: a scenario with "
                           "a panel maps panel.md: player/panel.md")

    def test_a_missing_page_is_refused(self):
        (self.scenario / "player" / "panel.md").unlink()
        self.assertRefused("player/panel.md: missing file (nodes[bastion].seed_files.panel.md)")

    def test_a_spoiler_word_in_a_held_job(self):
        # spec D794: held jobs are a player field, so the lint checks them
        self.edit_yaml("nodes/producer/jobs.yaml", lambda d: d["jobs"].append(
            {"name": "planted-check", "key": "orders.lookup", "connection": "app",
             "at": "0 3 * * *"}))
        self.use(held_jobs=["producer/planted-check"])
        self.assertRefused("scenario.yaml: panel.buttons[cutover-freeze].holds: names the "
                           "spoiler word 'planted'")

    def test_release_folder_needs_a_repository(self):
        (self.scenario / "releases" / "v2" / "producer" / "queries.yaml").unlink()
        self.assertRefused("releases/v2/producer/queries.yaml: missing file")

    def test_template_parameters_checked_as_arguments(self):
        self.use(held_jobs=["producer/nightly"], apps=["db"])
        self.assertRefused("button cutover-freeze: action pause-jobs: producer/nightly",
                           "button cutover-freeze: action freeze-releases: db is not a "
                           "scheduler node")

    def test_placeholder_names_the_choice(self):
        self.button("run-job", actions=["run-job {task}"],
                    ack={"done": "{task} done at {time}"})
        self.assertRefused("action run-job: {task} is not the button's choice",
                           "ack.done: {task} is neither {time} nor the button's choice")

    def test_fixed_choice_values_checked_as_arguments(self):
        self.button("run-job", choice={"name": "job", "label": "Job",
                                       "values": ["producer/sweep", "producer/nightly"]})
        self.assertRefused("producer/nightly: nightly is not a job of producer's jobs.yaml")

    def test_states_declared_and_reachable(self):
        def edit(panel):
            panel["states"] = {"names": {"paused": "Paused", "orphan": "Orphan"}}
            panel["buttons"][0]["valid_in"] = ["unknown"]
            panel["buttons"][1]["moves_to"] = "paused"
        self.panel(edit)
        self.assertRefused("panel: button run-job: valid_in unknown is not a declared state",
                           "panel.states: orphan is never reached")

    def test_initial_required_with_states(self):
        def edit(panel):
            del panel["use"]
            panel["states"] = {"names": {"paused": "Paused"}}
            panel["buttons"][1]["moves_to"] = "paused"
        self.panel(edit)
        self.assertRefused("panel.states.initial: missing (the panel declares states)")

    def test_moves_to_undeclared(self):
        def edit(panel):
            del panel["use"]
            panel["buttons"][1]["moves_to"] = "paused"
        self.panel(edit)
        self.assertRefused("panel: button run-report: moves_to paused is not a declared state")

    def test_scenario_states_extend_a_template(self):
        def edit(panel):
            panel["states"] = {"names": {"reported": "Report sent"}}
            panel["buttons"][1]["moves_to"] = "reported"
        self.panel(edit)
        panel = self.expanded()
        self.assertEqual(panel["states"]["initial"], "not-started")
        self.assertEqual(panel["states"]["names"]["reported"], "Report sent")

    def test_button_field_refusals(self):
        self.button("run-report", delay="2h", repeatable="yes", valid_in="sometimes",
                    colour="red", choice={"name": "time", "label": "", "values": "last-30-days"},
                    ack={"started": "x"})
        self.assertRefused(
            "panel.buttons[run-report].delay: '2h' is not <n>s or <n>m",
            "panel.buttons[run-report].repeatable: not a boolean",
            "panel.buttons[run-report].valid_in: 'sometimes' is neither any nor a list",
            "panel.buttons[run-report].colour: not a field of a button",
            "panel.buttons[run-report].choice.name: 'time' is not a name",
            "panel.buttons[run-report].choice.label: not a text",
            "panel.buttons[run-report].choice.values: last-30-days is not a computed token",
            "panel.buttons[run-report].ack.started: not one of running, done, failed")

    def test_computed_token_range_and_jobs_node(self):
        self.button("run-report", choice={"name": "month", "label": "Month",
                                          "values": "last-25-months"})
        self.assertRefused("last-25-months: n from 1 to 24")
        self.button("run-report", choice={"name": "month", "label": "Month",
                                          "values": "jobs:db"})
        self.assertRefused("choice.values jobs:db: db is not a scheduler node")

    def test_duplicate_button(self):
        self.button("run-report", id="cutover-stop")
        self.assertRefused("panel: button cutover-stop: declared twice")

    def test_missing_button_field_and_teams(self):
        def edit(panel):
            del panel["teams"]
            del panel["buttons"][0]["label"]
        self.panel(edit)
        missing = self.assertRefused("panel.teams: missing",
                                     "panel.buttons[run-job].label: missing")
        self.assertEqual(len([m for m in missing if "run-job].label: missing" in m]), 1)
        self.assertEqual(len([m for m in missing if "panel.teams: missing" in m]), 1)

    def test_empty_panel(self):
        def edit(panel):
            del panel["use"]
            del panel["buttons"]
        self.panel(edit)
        self.assertRefused("panel: no button")


class TestAnswerKeyPanelRefusals(PanelCopyTest):

    def answer_panel(self, change):
        self.edit_yaml("gm/answer-key.yaml", lambda d: change(d["panel"]))

    def test_names_only_declared_buttons(self):
        self.answer_panel(lambda p: p.update({"cutover-pause": {"judged": "x"}}))
        self.assertRefused("gm/answer-key.yaml: panel.cutover-pause: not a button of "
                           "scenario.yaml's panel")

    def test_dropped_button_is_undeclared(self):
        self.use(override={"stop": {"drop": True}})
        self.assertRefused("panel.cutover-stop: not a button of scenario.yaml's panel")

    def test_valid_when_exists_under_gm(self):
        self.answer_panel(lambda p: p["cutover-stop"].update(
            valid_when=["checks/absent.sh", "../scenario.yaml"], verdict="x"))
        self.assertRefused("panel.cutover-stop.valid_when: gm/checks/absent.sh: missing file",
                           "panel.cutover-stop.valid_when: '../scenario.yaml' is not a path "
                           "under gm/",
                           "panel.cutover-stop.verdict: not one of valid_when, expected, judged")

    def test_valid_when_script_and_node(self):
        self.answer_panel(lambda p: p["cutover-stop"].update(
            valid_when=[{"script": "checks/ready.sh", "on": "producer"}, "checks/ready.sh",
                        {"script": "checks/ready.sh", "on": "ghost"}, {"path": "x"}]))
        self.assertRefused("panel.cutover-stop.valid_when: checks/ready.sh: on ghost is not a "
                           "node",
                           "panel.cutover-stop.valid_when: {'path': 'x'} is neither a path "
                           "under gm/ nor {script: <path under gm/>, on: <node>}")
        self.answer_panel(lambda p: p["cutover-stop"].update(
            valid_when=[{"script": "checks/ready.sh", "on": "producer"}, "checks/ready.sh"]))
        self.assertEqual(self.load().answer_key["panel"]["cutover-stop"]["valid_when"], [
            {"script": "checks/ready.sh", "on": "producer"},
            {"script": "checks/ready.sh", "on": "db"}])

    def test_a_bare_valid_when_with_no_node_to_default_to(self):
        # a second postgres node, and no change naming the button: refused
        def edit(d):
            db = next(n for n in d["nodes"] if n["name"] == "db")
            twin = dict(db, name="db2")
            twin.pop("data", None)
            d["nodes"].append(twin)
            d["designed_for"]["placement"]["db2"] = "host-1"
        self.edit_yaml("scenario.yaml", edit)
        self.assertRefused("panel.cutover-stop.valid_when: checks/ready.sh: no node to run it "
                           "on (no change's panel_path holds the button, and the scenario has "
                           "not exactly one postgres node): write {script: checks/ready.sh, "
                           "on: <node>}")

    def test_answer_panel_without_a_panel(self):
        self.edit_yaml("scenario.yaml", lambda d: d.pop("panel"))
        self.assertRefused("gm/answer-key.yaml: panel: but scenario.yaml declares no panel")


# --- v1.3: the set-app-password action and cutover's credentials (chunk 1b;
# v1.3 master spec 7, 12; capture W1 §1.4) ---------------------------------------

PASSWORD_IDS = ["cutover-freeze", "cutover-stop", "cutover-password", "cutover-start",
                "cutover-rollback", "cutover-close"]


class TestCutoverCredentials(PanelCopyTest):

    def moving(self, **change):
        """fixture-panel's cutover, its target another node (producer, as
        test_another_node_repoints...), then `change` on its use: entry."""
        def edit(d):
            use = d["panel"]["use"][0]
            use["target"] = {"node": "producer", "label": "the new one"}
            for key in ("releases", "held_jobs", "maintenance"):
                use.pop(key, None)
            for key, value in change.items():
                use[key] = value
        self.edit_yaml("scenario.yaml", edit)

    def test_without_credentials_v1_2_buttons_exactly(self):
        self.moving()
        without = self.expanded()
        self.assertEqual([b["id"] for b in without["buttons"]],
                         CUTOVER_IDS + ["run-job", "run-report"])
        self.moving(credentials=False)
        self.assertEqual(self.expanded(), without)

    def test_credentials_adds_the_password_button(self):
        self.moving(credentials=True)
        panel = self.expanded()
        self.assertEqual([b["id"] for b in panel["buttons"]],
                         PASSWORD_IDS + ["run-job", "run-report"])
        self.assertEqual(by_id(panel)["cutover-password"], {
            "id": "cutover-password", "team": "app",
            "label": "Give the application team the new password for the new one",
            "description": "The team takes the new password you left for each of its roles in "
                           "~/panel/app-passwords/producer/ and uses it from its next start on "
                           "the new one. The application keeps running meanwhile.",
            "choice": None, "valid_in": ["not-started", "frozen", "stopped"], "moves_to": None,
            "repeatable": True, "confirm": None,
            "actions": [{"action": "set-app-password", "args": ["producer", "producer"],
                         "options": {}}],
            "delay": 0,
            "ack": {"running": "Giving the application team the new password since {time}",
                    "done": "The application team holds a new password for the new one since "
                            "{time}",
                    "failed": "Giving the new password failed at {time}"},
            "template": "cutover", "holds": []})
        # the other buttons as without it
        self.moving(credentials=False)
        plain = by_id(self.expanded())
        self.assertEqual({bid: b for bid, b in by_id(panel).items() if bid != "cutover-password"},
                         plain)

    def test_blue_green_keeps_the_states_still_reached(self):
        override = {name: {"drop": True} for name in ("stop", "start", "rollback")}
        override["close"] = {"valid_in": ["frozen"]}
        self.edit_yaml("gm/answer-key.yaml", lambda d: d["panel"].pop("cutover-stop"))
        self.moving(credentials=True, override=override)
        panel = self.expanded()
        self.assertEqual([b["id"] for b in panel["buttons"]],
                         ["cutover-freeze", "cutover-password", "cutover-close", "run-job",
                          "run-report"])
        self.assertEqual(by_id(panel)["cutover-password"]["valid_in"], ["not-started", "frozen"])

    def test_an_override_valid_in_is_taken_as_written(self):
        self.moving(credentials=True, override={"password": {"valid_in": ["stopped"],
                                                             "label": "Hand over"}})
        password = by_id(self.expanded())["cutover-password"]
        self.assertEqual((password["valid_in"], password["label"]), (["stopped"], "Hand over"))

    def test_password_override_needs_credentials(self):
        self.moving(override={"password": {"label": "Hand over"}})
        self.assertRefused("panel.use[cutover].override.password: not a button of cutover "
                           "(freeze, stop, start, rollback, close)")

    def test_credentials_refusals(self):
        self.moving(credentials="yes")
        self.assertRefused("panel.use[cutover].credentials: 'yes' is not true or false")
        self.use(credentials=True, target={"node": "db", "label": "db, upgraded"})
        self.assertRefused("panel.use[cutover].credentials: the target is the source (db): no "
                           "repoint takes a staged password")


class TestSetAppPassword(PanelCopyTest):

    def test_in_the_catalogue(self):
        self.assertEqual(panelspec.ACTIONS["set-app-password"], "password")
        self.button("run-job", actions=["set-app-password producer db"])
        self.assertEqual(by_id(self.expanded())["run-job"]["actions"], [
            {"action": "set-app-password", "args": ["producer", "db"], "options": {}}])

    def test_checked_as_repoint_apps(self):
        self.button("run-job", actions=["set-app-password producer", "set-app-password db db",
                                        "set-app-password producer nowhere",
                                        "set-app-password producer db force=yes"])
        self.assertRefused("action set-app-password: takes <apps> and a node",
                           "action set-app-password: db is not a scheduler node",
                           "action set-app-password: nowhere is not a node",
                           "action set-app-password: option force= is not one it takes")

    def test_needs_a_database_connection(self):
        def edit(d):
            for conn in d["connections"].values():
                conn["driver"] = "http"
        self.edit_yaml("nodes/producer/schedule.yaml", edit)
        self.button("run-job", actions=["set-app-password producer db"])
        self.assertRefused("panel: button run-job: action set-app-password: producer has no "
                           "database connection")

    def test_app_connections(self):
        sc = self.load()
        self.assertEqual(panelspec.app_connections(sc, "producer"),
                         [("app", "shop_app"), ("reports", "shop_reports")])
        self.assertEqual(panelspec.app_connections(sc, "db"), [])
