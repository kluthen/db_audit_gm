"""tools/gm/panel.py: the control panel's loop (v1.2 master spec 6.4, 6.6,
6.7, 7.5; capture W2 §8 to §13; build plan chunk 5).

The game is a fresh copy of fixture-panel (a routine panel for the
operations team, the cutover template for the order service team), fitted
and rendered once per class, its stage set by hand. The bastion's spool
and state file are a temporary directory: NodeRunner runs the claim's and
the state's scripts with the local `sh`, their absolute paths moved under
it. The press rules' tests run the actions through a stub dispatch and
the `valid_when` checks through a stub; the 5b tests run both through
their real runners on a NodeExec, which stands for the nodes' exec, as do
the scheduled deliveries. No wait is real: the delay advances a fake
monotonic clock."""

import contextlib
import datetime
import io
import json
import shutil
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from tools.gm import (cleanrestart, deploy, fit, localimpl, panel, panelspec,  # noqa: F401
                      provider, render, requests, restart, snapshot, teardown)
from tools.gm.execnode import ExecResult
from tools.gm.model import GmError
from tools.tests import (FIXTURES, SUFFICIENT, FakeDocker, ScenarioCopyTest)
from tools.tests.test_aging import FakeSystemd
from tools.tests.test_inject import ScriptedDocker

UTC = datetime.timezone.utc
PLANNED = "2030-12-02T14:00Z"
HANDOVER = "2030-12-02T14:00:00Z"
REAL_NOW = datetime.datetime(2030, 12, 2, 14, 30, tzinfo=UTC)
STATE_KEYS = ["format", "kind", "source", "written_at", "now", "panel", "accepting", "teams",
              "state", "buttons", "running", "history", "handouts"]
BUTTON_KEYS = ["id", "team", "label", "description", "choice", "confirm", "repeatable",
               "available", "reason"]
HISTORY_KEYS = ["request", "at", "button", "team", "label", "choice", "origin", "status",
                "text", "ended_at"]
CHECKS = [{"check": "checks/caught-up.sh", "on": "db", "exit": 1, "reason": "lag 42 bytes"}]

_TEMPLATE = {}


def rendered_template():
    """fixture-panel fitted and rendered once, copied by each test."""
    if "dir" not in _TEMPLATE:
        tmp = tempfile.mkdtemp(prefix="gmctl-panel-template-")
        scenario = Path(tmp) / "fixture-panel"
        shutil.copytree(FIXTURES / "fixture-panel", scenario)
        with mock.patch("tools.gm.fit.Docker",
                        lambda endpoint=None: FakeDocker.from_environment(endpoint)):
            fit.fit(scenario, "laptop", **SUFFICIENT)
            render.render(scenario, "laptop", handover=PLANNED)
        _TEMPLATE["dir"] = scenario
        _TEMPLATE["tmp"] = tmp
    return _TEMPLATE["dir"]


def tearDownModule():
    if "tmp" in _TEMPLATE:
        shutil.rmtree(_TEMPLATE["tmp"], ignore_errors=True)


class FakeClock:
    def __init__(self):
        self.t = 1000.0
        self.waits = []

    def monotonic(self):
        return self.t

    def wait(self, event, seconds):
        self.waits.append(seconds)
        self.t += seconds
        return event.is_set()


class NodeRunner:
    """The bastion as the claim and the state file reach it."""

    def __init__(self, root):
        self.root = Path(root)
        self.calls = []

    def path(self, absolute):
        return self.root / absolute.lstrip("/")

    def __call__(self, script, stdin):
        self.calls.append((script, stdin))
        for absolute in (panel.SPOOL, str(Path(panel.STATE_PATH).parent)):
            script = script.replace(absolute, str(self.path(absolute)))
        proc = subprocess.run(["sh", "-c", script], input=stdin, capture_output=True, text=True)
        return ExecResult("bastion", "root", "ctr", proc.returncode, proc.stdout, proc.stderr)


class Dispatch:
    """The actions' stub: records each call; `fail` names the actions that
    fail, `block` an Event an action waits on."""

    def __init__(self):
        self.calls = []
        self.fail = set()
        self.block = None

    def __call__(self, p, action, press):
        self.calls.append((press.button["id"], action["action"],
                           [press.substitute(a) for a in action["args"]]))
        if self.block is not None:
            self.block.wait(10)
        if action["action"] in self.fail:
            return False, f"db: {action['action']} refused"
        return True, ""


def press_file(button, choice=None, origin="cli", ident=None):
    ident = ident or requests.new_id()
    args = {"button": button}
    if choice is not None:
        args["choice"] = choice
    data = {"kind": "panel", "id": ident, "verb": "press", "args": args, "origin": origin,
            "written_at": "2030-12-02T14:30:00Z"}
    return ident, json.dumps(data).encode()


class PanelTest(unittest.TestCase):
    """fixture-panel, rendered, at stage `deployed` (or `handed-over` with
    `handed_over()`), and a Panel on a NodeRunner."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="gmctl-panel-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.scenario = self.tmp / "fixture-panel"
        shutil.copytree(rendered_template(), self.scenario)
        self.ldir = self.scenario / "local" / "laptop"
        self.impl = localimpl.read_implementation(self.ldir)
        self.gid = self.impl["game_id"]
        localimpl.set_stage(self.ldir, "deployed", "2030-12-02T13:00:00Z")
        self.runner = NodeRunner(self.tmp / "node")
        self.runner.path(panel.SPOOL).joinpath("requests").mkdir(parents=True)
        self.clock = FakeClock()
        for name, value in (("_monotonic", self.clock.monotonic), ("_wait", self.clock.wait)):
            patch = mock.patch.object(panel, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch.object(panel.Panel, "bastion_changed", lambda self: False)
        patch.start()
        self.addCleanup(patch.stop)
        self.real = REAL_NOW
        self.dispatch = Dispatch()
        self.err = io.StringIO()
        self.p = self.new_panel()

    def new_panel(self, checks=None):
        p = panel.Panel(self.scenario, "laptop", runner=self.runner,
                        real_clock=lambda: self.real, out=lambda text: None,
                        dispatch=self.dispatch, checks=checks or (lambda p, press: CHECKS))
        self.addCleanup(p.stop)
        return p

    def set_stage(self, stage):
        def change(st):
            if stage == "handed-over":
                localimpl.enter_stage(st, "handed-over", HANDOVER)
            else:
                localimpl.enter_stage(st, stage, "2030-12-02T16:00:00Z")
        localimpl.update_state(self.ldir, change)
        self.p.st = localimpl.read_state(self.ldir)

    def handed_over(self):
        self.set_stage("handed-over")

    def drop(self, button, choice=None, origin="cli", ident=None):
        ident, raw = press_file(button, choice, origin, ident)
        self.runner.path(panel.SPOOL).joinpath("requests", f"{ident}.json").write_bytes(raw)
        return ident

    def round(self, p=None):
        p = p or self.p
        with contextlib.redirect_stderr(self.err):
            self.assertTrue(p.round())
            for q in list(p.queues.values()):
                q.join()
            if p.state_due:
                p.write_state()
            p.write_status()

    def events(self, kind=None, ident=None):
        return [e for e in requests.read_events(self.ldir / panel.EVENTS_FILE)
                if (kind is None or e["event"] == kind)
                and (ident is None or e.get("request") == ident)]

    def outcome(self, ident):
        found = self.events("outcome", ident)
        self.assertEqual(len(found), 1, self.events())
        return found[0]

    def state(self):
        return json.loads(self.runner.path(panel.STATE_PATH).read_text(encoding="utf-8"))

    def button(self, state, bid):
        return next(b for b in state["buttons"] if b["id"] == bid)


# --- The kind, the loop's scope, the initial state ------------------------------------

class TestKindAndScope(unittest.TestCase):

    def test_the_kind_is_registered_beside_fogbank(self):
        kind = requests.registered("panel")
        self.assertEqual((kind.spool, kind.state_path, kind.events_file, kind.subject),
                         ("/var/spool/panel", "/run/panel/state.json", "panel-events.yaml",
                          "button"))
        self.assertEqual(list(kind.handlers), ["press"])
        self.assertEqual(requests.registered("fogbank").events_file, "provider-events.yaml")

    def test_needs_loop_a_panel_or_anything_scheduled(self):
        self.assertTrue(panel.needs_loop({"panel": {"teams": {}}}))
        self.assertTrue(panel.needs_loop({"scheduled": {"handouts": [
            {"id": "h", "at": "handover+10m", "file": "player/h.md", "name": "h.md"}]}}))
        self.assertTrue(panel.needs_loop({"scheduled": {"releases": [
            {"id": "r", "at": "handover+10m", "apps": ["producer"], "release": "v2"}]}}))
        self.assertFalse(panel.needs_loop({}))
        self.assertFalse(panel.needs_loop({"scheduled": {"handouts": [], "releases": []}}))
        self.assertTrue(panel.scenario_needs_loop(FIXTURES / "fixture-panel"))
        self.assertFalse(panel.scenario_needs_loop(FIXTURES / "fixture-audit"))

    def test_a_state_file_with_a_panel_or_a_scheduled_handout_only(self):
        self.assertTrue(panel.has_state({"panel": {"teams": {}}}))
        self.assertTrue(panel.has_state({"scheduled": {"handouts": [{"id": "h", "at": "x"}]}}))
        self.assertFalse(panel.has_state({"scheduled": {"releases": [{"id": "r", "at": "x"}]}}))


class TestInitialState(PanelTest):

    def test_keys_order_and_nothing_open_before_the_hand_over(self):
        sc = localimpl.load_game_scenario(self.scenario, self.ldir)
        state = panel.initial_state(sc, self.impl, panel.game_now(self.impl, REAL_NOW))
        self.assertEqual(list(state), STATE_KEYS)
        self.assertEqual((state["source"], state["panel"], state["accepting"]),
                         ("render", True, False))
        self.assertEqual(state["teams"], [
            {"id": "ops", "name": "Operations team", "busy": False},
            {"id": "app", "name": "Order service team", "busy": False}])
        self.assertEqual(state["state"], {"id": "not-started", "name": "Not started",
                                          "since": None})
        for button in state["buttons"]:
            self.assertEqual(list(button), BUTTON_KEYS)
            self.assertEqual((button["available"], button["reason"]),
                             (False, "the panel opens at the hand-over"))
        report = self.button(state, "run-report")
        self.assertEqual(report["choice"]["values"][:2], ["2030-11", "2030-10"])
        self.assertEqual(len(report["choice"]["values"]), 12)
        self.assertEqual((state["running"], state["history"], state["handouts"]), ([], [], []))

    def test_the_customers_date_is_the_planned_hand_over(self):
        self.assertEqual(panel.choice_date(self.impl), datetime.date(2030, 12, 2))
        impl = dict(self.impl, timeline={}, created_at="2029-05-06T23:30:00Z")
        self.assertEqual(panel.choice_date(impl), datetime.date(2029, 5, 6))


# --- The press rules (W2 §9.3; master spec 6.6) ---------------------------------------

class TestPressRules(PanelTest):

    def test_before_the_hand_over_a_press_is_refused(self):
        ident = self.drop("cutover-freeze")
        self.round()
        self.assertEqual(self.outcome(ident)["message"],
                         "not available: the panel opens at the hand-over")
        self.assertEqual(self.dispatch.calls, [])
        entry = self.state()["history"][0]
        self.assertEqual((entry["status"], entry["text"]),
                         ("refused", "not available: the panel opens at the hand-over"))

    def test_after_the_final_answer_the_panel_is_closed(self):
        self.handed_over()
        self.set_stage("final-answer")
        ident = self.drop("run-job", {"job": "producer/close-day"})
        self.round()
        self.assertEqual(self.outcome(ident)["message"], "not available: the panel is closed")
        state = self.state()
        self.assertFalse(state["accepting"])
        self.assertEqual(self.button(state, "run-job")["reason"], "the panel is closed")

    def test_an_accepted_press_its_course_and_its_events(self):
        self.handed_over()
        ident = self.drop("cutover-freeze")
        self.round()
        events = self.events(ident=ident)
        self.assertEqual([e["event"] for e in events],
                         ["request", "outcome", "press", "action", "action", "action", "action",
                          "state", "complete"])
        request, outcome, press = events[:3]
        self.assertEqual(list(request), ["seq", "at", "event", "request", "verb", "origin",
                                         "button", "args", "message"])
        self.assertEqual((outcome["outcome"], outcome["message"]),
                         ("done", "Freezing changes since 14:30"))
        self.assertEqual(press, {**press, "button": "cutover-freeze", "team": "app",
                                 "from": "not-started", "choice": None, "valid_when": CHECKS})
        actions = events[3:7]
        self.assertEqual([(a["action"], a["status"]) for a in actions],
                         [("freeze-releases", "started"), ("freeze-releases", "done"),
                          ("pause-jobs", "started"), ("pause-jobs", "done")])
        self.assertEqual(actions[0]["nodes"], ["producer"])
        self.assertTrue(all("outage" not in a for a in actions))
        self.assertEqual(events[7]["from"], "not-started")
        self.assertEqual(events[7]["state"], "frozen")
        self.assertEqual((events[8]["status"], events[8]["message"]),
                         ("done", "Changes frozen since 14:30"))
        self.assertEqual(self.dispatch.calls,
                         [("cutover-freeze", "freeze-releases", ["producer"]),
                          ("cutover-freeze", "pause-jobs", ["producer/close-day"])])
        state = self.state()
        self.assertEqual(state["state"]["id"], "frozen")
        self.assertEqual(state["history"][0]["status"], "done")
        self.assertEqual(list(state["history"][0]), HISTORY_KEYS)
        self.assertEqual(state["running"], [])

    def test_a_duplicate_press_is_refused_busy_then_already_pressed(self):
        self.handed_over()
        first = self.drop("cutover-freeze", ident="20301202T143000Z-000001")
        second = self.drop("cutover-freeze", ident="20301202T143000Z-000002")
        self.round()
        self.assertEqual(self.outcome(first)["outcome"], "done")
        self.assertEqual(self.outcome(second)["message"],
                         "not available: Order service team is busy")
        third = self.drop("cutover-freeze")
        self.round()
        self.assertEqual(self.outcome(third)["message"], "not available: already pressed")
        self.assertEqual(len(self.events("press")), 1)
        state = self.state()
        self.assertEqual(self.button(state, "cutover-freeze")["reason"], "already pressed")
        self.assertEqual([h["status"] for h in state["history"]], ["done", "refused", "refused"])

    def test_a_press_outside_its_valid_states_is_refused(self):
        self.handed_over()
        ident = self.drop("cutover-stop")
        self.round()
        self.assertEqual(self.outcome(ident)["message"],
                         'not available: not valid in the state "Not started"')
        self.assertEqual(self.button(self.state(), "cutover-stop")["reason"],
                         'not valid in the state "Not started"')

    def test_the_claims_checks_on_the_button_and_the_choice(self):
        self.handed_over()
        cases = [("no-such", None, "no-such is not a button of this panel"),
                 ("run-job", None, "this button takes a choice"),
                 ("run-job", {"month": "2030-11"}, "this button takes a choice"),
                 ("cutover-freeze", {"job": "x"}, "this button takes no choice"),
                 ("run-job", {"job": "producer/nope"},
                  "producer/nope is not a choice of this button"),
                 ("run-report", {"month": "2030-12"}, "2030-12 is not a choice of this button")]
        idents = [self.drop(b, c, ident=f"20301202T143000Z-00000{i}")
                  for i, (b, c, _) in enumerate(cases)]
        self.round()
        for ident, (_, _, text) in zip(idents, cases):
            self.assertEqual(self.outcome(ident)["message"], text)
        self.assertEqual(self.dispatch.calls, [])
        unknown = self.state()["history"][0]
        self.assertEqual((unknown["button"], unknown["team"], unknown["label"]),
                         ("no-such", None, None))

    def test_a_malformed_file_is_refused_and_shown_with_nulls(self):
        self.handed_over()
        ident = requests.new_id()
        self.runner.path(panel.SPOOL).joinpath("requests", f"{ident}.json").write_bytes(b"{")
        self.round()
        self.assertEqual(self.outcome(ident)["outcome"], "refused")
        entry = self.state()["history"][0]
        self.assertEqual((entry["button"], entry["team"], entry["label"], entry["status"]),
                         (None, None, None, "refused"))

    def test_the_gm_never_presses(self):
        self.handed_over()
        spool = requests.Spool(panel.KIND, self.ldir, None, lambda: REAL_NOW)
        ident = spool.submit("press", {"button": "cutover-freeze"})
        self.round()
        self.assertEqual(self.outcome(ident)["message"], "not available: the GM does not press")
        self.assertEqual(self.dispatch.calls, [])
        state = self.state()
        self.assertEqual(state["history"], [])
        self.assertNotIn('"gm"', json.dumps(state))

    def test_a_running_press_makes_its_team_busy_and_leaves_the_other_free(self):
        self.handed_over()
        self.dispatch.block = threading.Event()
        job = self.drop("run-job", {"job": "producer/close-day"})
        with contextlib.redirect_stderr(self.err):
            self.p.round()
        self.p.write_state()
        state = self.state()
        self.assertEqual([t["busy"] for t in state["teams"]], [True, False])
        self.assertEqual(self.button(state, "run-report")["reason"], "Operations team is busy")
        self.assertTrue(self.button(state, "cutover-freeze")["available"])
        self.assertEqual(state["running"], [{
            "request": job, "button": "run-job", "team": "ops",
            "text": "Running producer/close-day since 14:30",
            "since": "2030-12-02T14:30:00+00:00"}])
        other = self.drop("run-report", {"month": "2030-11"})
        freeze = self.drop("cutover-freeze")
        with contextlib.redirect_stderr(self.err):
            self.p.round()
        self.assertEqual(self.outcome(other)["message"],
                         "not available: Operations team is busy")
        self.dispatch.block.set()
        self.round()
        self.assertEqual(self.outcome(freeze)["outcome"], "done")
        self.assertEqual(self.events("complete", job)[0]["message"],
                         "producer/close-day completed at 14:30")

    def test_a_repeatable_button_is_pressed_again(self):
        self.handed_over()
        for value in ("producer/close-day", "producer/close-day"):
            self.drop("run-job", {"job": value})
            self.round()
        self.assertEqual([e["outcome"] for e in self.events("outcome")], ["done", "done"])
        self.assertTrue(self.button(self.state(), "run-job")["available"])

    def test_a_failed_action_ends_the_press_and_uses_the_button(self):
        self.handed_over()
        self.dispatch.fail = {"freeze-releases"}
        ident = self.drop("cutover-freeze")
        self.round()
        events = self.events(ident=ident)
        self.assertEqual([e["event"] for e in events],
                         ["request", "outcome", "press", "action", "action", "complete"])
        self.assertEqual((events[4]["status"], events[4]["message"]),
                         ("failed", "db: freeze-releases refused"))
        self.assertEqual((events[5]["status"], events[5]["message"]),
                         ("failed", "The freeze failed at 14:30"))
        self.assertEqual(len(self.dispatch.calls), 1)
        state = self.state()
        self.assertEqual(state["state"]["id"], "not-started")
        self.assertEqual(self.button(state, "cutover-freeze")["reason"], "already pressed")
        self.assertEqual(state["history"][0]["status"], "failed")

    def test_the_delay_after_the_last_action_and_the_outage_mark(self):
        self.handed_over()
        self.drop("cutover-freeze")
        self.round()
        ident = self.drop("cutover-stop")
        self.round()
        self.assertEqual(self.clock.waits, [60])
        actions = self.events("action", ident)
        self.assertEqual([a.get("outage") for a in actions], [None, "start"])
        self.assertEqual(actions[1]["nodes"], ["producer"])
        self.assertEqual(self.events("state", ident)[0]["state"], "stopped")

    def test_the_state_file_never_holds_the_gm_side(self):
        self.handed_over()
        self.drop("cutover-freeze")
        self.drop("run-report", {"month": "2030-11"})
        self.round()
        text = self.runner.path(panel.STATE_PATH).read_text()
        state = json.loads(text)
        self.assertEqual(list(state), STATE_KEYS)
        self.assertEqual(state["source"], "loop")
        for word in ("valid_when", "expected", "judged", "caught-up", "freeze-releases",
                     "pause-jobs", "run-report producer", "period=", "on=db", "actions",
                     '"args"', '"press"', '"action"', '"complete"'):
            self.assertNotIn(word, text)
        report = next(h for h in state["history"] if h["button"] == "run-report")
        self.assertEqual(report["choice"], {"month": "2030-11"})
        for button in state["buttons"]:
            self.assertEqual(list(button), BUTTON_KEYS)

    def test_the_state_file_since_and_the_status_file(self):
        self.handed_over()
        self.round()
        state = self.state()
        self.assertEqual(state["state"]["since"], "2030-12-02T14:00:00+00:00")
        self.assertTrue(state["accepting"])
        status = json.loads((self.ldir / panel.STATUS_FILE).read_text())
        self.assertEqual(list(status), ["game_id", "pid", "at", "accepting", "state", "busy",
                                        "running"])
        self.assertEqual((status["game_id"], status["state"]), (self.gid, "not-started"))

    def test_the_game_gone_ends_the_loop(self):
        localimpl.set_stage(self.ldir, localimpl.TORN_DOWN)
        self.assertFalse(self.p.round())


# --- A start after a stop (W2 §10.6; master spec 6.7) -------------------------------------

class TestRecovery(PanelTest):

    def log(self, *events, at=REAL_NOW):
        spool = requests.Spool(panel.KIND, self.ldir, None, lambda: at)
        for event in events:
            spool.append_event(event)

    def accepted(self, ident, button, team, text="since 14:20"):
        return [{"event": "request", "request": ident, "verb": "press", "origin": "cli",
                 "button": button, "args": {"button": button}, "message": ""},
                {"event": "outcome", "request": ident, "verb": "press", "origin": "cli",
                 "button": button, "outcome": "done", "message": text}]

    def press(self, ident, button, team, state):
        return {"event": "press", "request": ident, "button": button, "team": team,
                "from": state, "choice": None, "valid_when": []}

    def action(self, ident, button, name, status):
        return {"event": "action", "request": ident, "button": button, "action": name,
                "nodes": ["producer"], "status": status, "message": ""}

    def restart(self):
        self.handed_over()
        p = self.new_panel()
        p.st = localimpl.read_state(self.ldir)
        with contextlib.redirect_stderr(self.err):
            p.start()
            for q in list(p.queues.values()):
                q.join()
        return p

    def test_an_action_left_started_is_failed_interrupted_and_never_rerun(self):
        ident = "20301202T142000Z-00000a"
        self.log(*self.accepted(ident, "cutover-freeze", "app"),
                 self.press(ident, "cutover-freeze", "app", "not-started"),
                 self.action(ident, "cutover-freeze", "freeze-releases", "started"))
        p = self.restart()
        events = self.events(ident=ident)
        self.assertEqual([(e["event"], e.get("status")) for e in events[-2:]],
                         [("action", "failed"), ("complete", "failed")])
        self.assertEqual((events[-2]["action"], events[-2]["message"]),
                         ("freeze-releases", "interrupted"))
        self.assertEqual(self.dispatch.calls, [])
        self.assertEqual(p.view.busy, {})
        self.assertIn("cutover-freeze", p.view.used)

    def test_actions_all_ended_resume_the_delay_and_complete(self):
        ident = "20301202T142000Z-00000b"
        self.log(*self.accepted(ident, "cutover-freeze", "app"),
                 {"event": "state", "request": ident, "button": "cutover-freeze",
                  "from": "not-started", "state": "frozen"},
                 {"event": "complete", "request": ident, "button": "cutover-freeze",
                  "status": "done", "message": "frozen"},
                 at=REAL_NOW - datetime.timedelta(minutes=5))
        stop = "20301202T142900Z-00000c"
        self.log(*self.accepted(stop, "cutover-stop", "app"),
                 self.press(stop, "cutover-stop", "app", "frozen"),
                 self.action(stop, "cutover-stop", "maintenance-on", "started"),
                 at=REAL_NOW - datetime.timedelta(seconds=30))
        self.log(dict(self.action(stop, "cutover-stop", "maintenance-on", "done"),
                      outage="start"), at=REAL_NOW - datetime.timedelta(seconds=20))
        self.restart()
        self.assertEqual(self.clock.waits, [40])
        self.assertEqual(self.events("state", stop)[0]["state"], "stopped")
        self.assertEqual(self.events("complete", stop)[0]["status"], "done")
        self.assertEqual(self.dispatch.calls, [])

    def test_a_press_without_its_press_event_fails_and_gets_none(self):
        ident = "20301202T142000Z-00000d"
        self.log(*self.accepted(ident, "run-job", "ops"))
        self.restart()
        self.assertEqual([e["event"] for e in self.events(ident=ident)],
                         ["request", "outcome", "complete"])
        self.assertEqual(self.events("complete", ident)[0]["status"], "failed")

    def test_a_claimed_press_left_before_its_outcome_is_failed_by_the_library(self):
        self.handed_over()
        ident, raw = press_file("cutover-freeze", ident="20301202T142000Z-00000e")
        processing = self.runner.path(panel.SPOOL) / "processing"
        processing.mkdir(parents=True)
        (processing / f"{ident}.json").write_bytes(raw)
        self.log(self.accepted(ident, "cutover-freeze", "app")[0])
        p = self.new_panel()
        p.st = localimpl.read_state(self.ldir)
        with contextlib.redirect_stderr(self.err):
            p.start()
        self.round(p)
        self.assertEqual(self.outcome(ident)["outcome"], "failed")
        entry = self.state()["history"][0]
        self.assertEqual((entry["status"], entry["text"]),
                         ("failed", "interrupted before it was taken; press again"))
        self.assertEqual(self.dispatch.calls, [])

    def test_the_view_is_rebuilt_from_the_log(self):
        self.handed_over()
        self.drop("cutover-freeze")
        self.round()
        p = self.new_panel()
        p.st = localimpl.read_state(self.ldir)
        p.start()
        self.assertEqual(p.view.state, "frozen")
        self.assertIn("cutover-freeze", p.view.used)
        self.assertEqual(p.build_state()["history"], self.p.build_state()["history"])


# --- The unit and its lifecycle (W2 §10.1; spec D771) -------------------------------------

class TestUnit(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="gmctl-panel-unit-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.systemd = FakeSystemd(self.tmp)

    def test_install_restart_remove(self):
        unit = panel.install_unit(self.systemd, "g1", self.tmp / "sc", "laptop", start=False)
        self.assertEqual(unit, "dbagm-g1_panel.service")
        text = (self.systemd.unit_dir / unit).read_text()
        self.assertIn(f"panel run {(self.tmp / 'sc').resolve()} --playground laptop\n", text)
        self.assertIn("Environment=DBAGM_GAME=g1\n", text)
        self.assertNotIn(unit, self.systemd.active)
        panel.start_unit(self.systemd, "g1")
        self.assertIn(unit, self.systemd.active)
        self.assertEqual(panel.restart_unit(self.systemd, "g1"), unit)
        self.assertEqual(panel.remove_unit(self.systemd, "g1"), unit)
        self.assertEqual(self.systemd.files(), set())
        self.assertIsNone(panel.restart_unit(self.systemd, "g1"))
        self.assertIsNone(panel.remove_unit(self.systemd, "g1"))

    def test_set_aside_rotates_the_press_log_and_removes_the_status(self):
        (self.tmp / panel.EVENTS_FILE).write_text("- {}\n")
        (self.tmp / panel.STATUS_FILE).write_text("{}\n")
        kept = panel.set_aside(self.tmp)
        self.assertRegex(kept.name, r"^panel-events-\d{8}T\d{6}Z\.yaml$")
        self.assertFalse((self.tmp / panel.EVENTS_FILE).exists())
        self.assertFalse((self.tmp / panel.STATUS_FILE).exists())
        self.assertIsNone(panel.set_aside(self.tmp))


class TestLifecycle(ScenarioCopyTest):
    """deploy and teardown on a game with a panel, and one without."""

    def setUp(self):
        super().setUp()
        self.systemd = FakeSystemd(self.tmp)

    def deploy(self, scenario):
        return deploy.deploy(scenario, "laptop", docker=FakeDocker(), timeout=30,
                             sleep=lambda s: None, systemd=self.systemd)

    def test_a_game_with_a_panel_gets_its_unit_and_teardown_removes_it(self):
        scenario = self.tmp / "fixture-panel"
        shutil.copytree(rendered_template(), scenario)
        result = self.deploy(scenario)
        gid = localimpl.read_implementation(scenario / "local" / "laptop")["game_id"]
        unit = f"dbagm-{gid}_panel.service"
        self.assertEqual(self.systemd.files(), {unit})
        self.assertIn(unit, self.systemd.active)
        self.assertEqual(self.systemd.called("enable"), [["enable", unit]])
        self.assertIn(f"control panel: unit {unit} started", result.text())
        report = teardown.teardown(scenario, "laptop", docker=FakeDocker(),
                                   systemd=self.systemd, sleep=lambda s: None)
        self.assertEqual(self.systemd.files(), set())
        self.assertIn(unit, report.timers)

    def test_a_game_without_a_panel_or_a_schedule_installs_no_unit(self):
        fit.fit(self.scenario, "laptop", **SUFFICIENT)
        render.render(self.scenario, "laptop")
        self.deploy(self.scenario)
        self.assertEqual(self.systemd.files(), set())
        self.assertEqual(self.systemd.calls, [])

    def test_a_refused_deploy_when_the_manager_does_not_answer(self):
        scenario = self.tmp / "fixture-panel"
        shutil.copytree(rendered_template(), scenario)
        self.systemd.up = False
        with self.assertRaisesRegex(GmError, "panel's unit cannot be installed; nothing "
                                             "deployed"):
            self.deploy(scenario)

    def test_a_restart_carries_the_unit_to_the_new_game_and_a_new_press_log(self):
        scenario = self.tmp / "fixture-panel"
        shutil.copytree(rendered_template(), scenario)
        ldir = scenario / "local" / "laptop"
        fake = ScriptedDocker(reply=lambda run: (0, "done\n", ""))
        clock = [0.0]

        def tick(seconds):
            clock[0] += seconds
        deploy.deploy(scenario, "laptop", docker=fake, timeout=30, sleep=tick,
                      clock=lambda: clock[0], systemd=self.systemd)
        old = localimpl.read_implementation(ldir)["game_id"]
        impl = localimpl.read_implementation(ldir)
        impl["snapshot_fit"] = {"fits": False, "why": "host gm-host: disk short by 1G"}
        localimpl.write_implementation(ldir, impl)
        localimpl.update_state(ldir, lambda st: st.update(
            snapshot={"status": snapshot.NOT_FITTING}))
        localimpl.set_stage(ldir, "handed-over")
        (ldir / panel.EVENTS_FILE).write_text("- {}\n")
        result = restart.restart(scenario, "laptop",
                                 "Yes, restart the game, we accept losing our changes",
                                 docker=fake, systemd=self.systemd, out=lambda text: None,
                                 sleep=tick, clock=lambda: clock[0], timeout=30)
        new = result.to_game
        self.assertEqual(self.systemd.files(), {f"dbagm-{new}_panel.service"})
        self.assertEqual(self.systemd.active, {f"dbagm-{new}_panel.service"})
        self.assertNotIn(f"dbagm-{old}_panel.service", self.systemd.enabled)
        self.assertFalse((ldir / panel.EVENTS_FILE).exists())
        kept = [p.name for p in ldir.glob("panel-events-*.yaml")]
        self.assertEqual(len(kept), 1)
        self.assertIn(f"control panel: unit dbagm-{new}_panel.service started, the old press "
                      f"log kept as {kept[0]}", result.text())

    def test_a_clean_restart_restarts_the_unit(self):
        scenario = self.tmp / "fixture-panel"
        shutil.copytree(rendered_template(), scenario)
        sc = localimpl.load_game_scenario(scenario, scenario / "local" / "laptop")
        result = cleanrestart.CleanRestartResult("g1")
        result.ok = True
        cleanrestart.restart_panel(result, sc, {"game_id": "g1"}, self.systemd)
        self.assertEqual(result.panel_note,
                         "unit dbagm-g1_panel.service is not installed: nothing restarted")
        panel.install_unit(self.systemd, "g1", scenario, "laptop", start=False)
        self.systemd.calls.clear()
        result.panel_note = None
        cleanrestart.restart_panel(result, sc, {"game_id": "g1"}, self.systemd)
        self.assertEqual(self.systemd.calls, [["restart", "dbagm-g1_panel.service"]])
        self.assertIn("control panel: unit dbagm-g1_panel.service restarted", result.text())

    def test_a_new_game_sets_the_previous_press_log_aside(self):
        ldir = self.scenario / "local" / "laptop"
        first = fit.fit(self.scenario, "laptop", **SUFFICIENT).game_id
        (ldir / panel.EVENTS_FILE).write_text("- {}\n")
        (ldir / panel.STATUS_FILE).write_text("{}\n")
        localimpl.set_stage(ldir, localimpl.TORN_DOWN)
        self.assertNotEqual(fit.fit(self.scenario, "laptop").game_id, first)
        self.assertFalse((ldir / panel.EVENTS_FILE).exists())
        self.assertFalse((ldir / panel.STATUS_FILE).exists())
        self.assertEqual(len(list(ldir.glob("panel-events-*.yaml"))), 1)


class TestGmSide(PanelTest):

    def test_status_text_is_the_gms_view(self):
        self.handed_over()
        self.drop("cutover-freeze")
        self.round()
        with mock.patch.object(panel, "_real_now", lambda: REAL_NOW):
            text = panel.status_text(self.scenario, "laptop")
        self.assertIn("  loop: running, last round 2030-12-02T14:30:00Z; presses open", text)
        self.assertIn("  state: frozen", text)
        self.assertIn("cutover-freeze (cli): done: Freezing changes since 14:30", text)
        self.assertIn("cutover-freeze: done: Changes frozen since 14:30", text)
        later = REAL_NOW + datetime.timedelta(minutes=5)
        with mock.patch.object(panel, "_real_now", lambda: later):
            text = panel.status_text(self.scenario, "laptop")
        self.assertIn("not running", text)
        self.assertIn("no round within 60 s", text)

    def test_stop_stops_the_unit(self):
        systemd = FakeSystemd(self.tmp)
        self.assertEqual(panel.stop(self.scenario, "laptop", systemd=systemd),
                         f"dbagm-{self.gid}_panel.service")
        self.assertEqual(systemd.calls, [["stop", f"dbagm-{self.gid}_panel.service"]])



# --- 5b: the actions on the nodes, valid_when, the scheduled deliveries, render ---------

READY = "checks/ready.sh"


class NodeExec:
    """The nodes as the actions, the checks and the handouts reach them:
    records each call; `results[(node, op)]` is `(exit, stdout, stderr)` or
    an exception, `op` the control operation, `sh -s` for a check or `sh -c`
    for a handout, which writes the file under `home`."""

    def __init__(self, home):
        self.home = Path(home)
        self.home.mkdir(parents=True, exist_ok=True)
        self.calls = []
        self.results = {}

    def ops(self):
        return [(c[0], tuple(c[1][1:]), c[2]) for c in self.calls
                if c[1] and c[1][0] == panel.CONTROL and c[1][1] != "status"]

    def __call__(self, node, argv, timeout, stdin=None, env=None):
        self.calls.append((node, argv, timeout, stdin, env))
        if argv is None:
            op = "sh -s"
        elif argv[0] == "sh":
            op = "sh -c"
        else:
            op = argv[1]
        result = self.results.get((node, op), (0, "frozen no\n" if op == "status" else "", ""))
        if isinstance(result, Exception):
            raise result
        code, out, err = result
        if op == "sh -c" and code == 0:
            (self.home / argv[-1]).write_bytes(stdin)
        return ExecResult(node, "root", "ctr", code, out, err)


def a_press(button, value=None):
    args = {"button": button["id"]}
    if button["choice"] is not None:
        args["choice"] = {button["choice"]["name"]: value}
    request = requests.Request("panel", requests.new_id(), "press", args, "cli", "",
                               requests.NODE)
    return panel.Press(request, button, value, None)


class NodePanelTest(PanelTest):
    """A Panel whose actions and checks run through their real runners, on a
    NodeExec."""

    def setUp(self):
        super().setUp()
        self.node = NodeExec(self.tmp / "home")
        self.p = self.node_panel()

    def node_panel(self):
        p = panel.Panel(self.scenario, "laptop", runner=self.runner,
                        real_clock=lambda: self.real, out=lambda text: None,
                        node_exec=self.node)
        self.addCleanup(p.stop)
        return p

    def operations(self, text, button=None, value=None):
        button = button or {"id": "x", "choice": None}
        return self.p.operations(panelspec.parse_action(text), a_press(button, value))


class TestStageChange(PanelTest):

    def test_the_hand_over_rewrites_the_state_without_an_event(self):
        # the stack test's finding: `accepting` follows the stage at once
        with contextlib.redirect_stderr(self.err):
            self.assertTrue(self.p.round())
        self.assertFalse(self.state()["accepting"])
        self.handed_over()
        with contextlib.redirect_stderr(self.err):
            self.assertTrue(self.p.round())
        self.assertEqual(self.events(), [])
        state = self.state()
        self.assertTrue(state["accepting"])
        self.assertIsNone(self.button(state, "run-job")["reason"])
        self.set_stage("final-answer")
        with contextlib.redirect_stderr(self.err):
            self.assertTrue(self.p.round())
        self.assertEqual(self.button(self.state(), "run-job")["reason"], "the panel is closed")


class TestActions(NodePanelTest):

    def test_each_catalogue_action_on_its_operations(self):
        ops = self.operations
        self.assertEqual(ops("run-job producer/sweep x=1"),
                         [("producer", [("run-job", "sweep", "x=1")])])
        self.assertEqual(ops("run-report producer/weekly-report period=2030-11 on=db"),
                         [("producer", [("run-job", "weekly-report", "--on", "reports=db",
                                         "period=2030-11")])])
        self.assertEqual(ops("run-report producer/weekly-report period=2030-11"),
                         [("producer", [("run-job", "weekly-report", "period=2030-11")])])
        self.assertEqual(ops("pause-producer producer orders.insert"),
                         [("producer", [("pause-streams", "orders.insert")])])
        self.assertEqual(ops("resume-producer producer"), [("producer", [("resume-streams",)])])
        self.assertEqual(ops("pause-jobs producer/close-day producer/sweep"),
                         [("producer", [("hold-jobs", "close-day", "sweep")])])
        self.assertEqual(ops("resume-jobs producer/close-day"),
                         [("producer", [("release-jobs", "close-day")])])
        self.assertEqual(ops("freeze-releases producer"), [("producer", [("freeze-releases",)])])
        self.assertEqual(ops("unfreeze-releases producer"),
                         [("producer", [("unfreeze-releases",)])])
        self.assertEqual(ops("deploy-release producer v2"),
                         [("producer", [("deploy-release", "v2")])])
        # the app's database connections, both on db (spec D792)
        self.assertEqual(ops("repoint-apps producer db"),
                         [("producer", [("repoint", "app", "db"), ("repoint", "reports", "db")])])
        self.assertEqual(ops("maintenance-on producer"), [("producer", [("maintenance-on",
                                                                         "refuse")])])
        self.assertEqual(ops("maintenance-on producer hold"),
                         [("producer", [("maintenance-on", "hold")])])
        self.assertEqual(ops("maintenance-off producer"), [("producer", [("maintenance-off",)])])
        with self.assertRaisesRegex(GmError, "action restart-node is not built"):
            ops("restart-node producer")

    def test_a_choice_is_substituted(self):
        button = {"id": "run-job", "choice": {"name": "job"}}
        self.assertEqual(self.operations("run-job {job}", button, "producer/close-day"),
                         [("producer", [("run-job", "close-day")])])

    def test_a_press_runs_its_actions_as_root_on_the_node(self):
        self.handed_over()
        self.drop("cutover-freeze")
        self.round()
        self.assertEqual(self.node.ops(), [
            ("producer", ("freeze-releases",), 60), ("producer", ("hold-jobs", "close-day"), 60)])
        self.drop("run-report", {"month": "2030-11"})
        self.round()
        self.assertEqual(self.node.ops()[2:], [
            ("producer", ("run-job", "weekly-report", "--on", "reports=db", "period=2030-11"),
             1800)])
        complete = self.events("complete")
        self.assertEqual([c["status"] for c in complete], ["done", "done"])

    def test_every_node_even_after_one_fails_the_first_error_line(self):
        action = {"action": "freeze-releases", "args": ["db", "producer", "reports"],
                  "options": {}}
        self.node.results[("db", "freeze-releases")] = (
            1, "", "gm-scheduler-control: the program is not running\nmore\n")
        self.node.results[("producer", "freeze-releases")] = (3, "", "")
        self.node.results[("reports", "freeze-releases")] = GmError("node reports: no container")
        ok, message = self.p.dispatch(action, a_press({"id": "x", "choice": None}))
        self.assertFalse(ok)
        self.assertEqual(message, "db: gm-scheduler-control: the program is not running")
        self.assertEqual([c[0] for c in self.node.ops()], ["db", "producer", "reports"])
        self.node.results.pop(("db", "freeze-releases"))
        self.assertEqual(self.p.dispatch(action, a_press({"id": "x", "choice": None}))[1],
                         "producer: outcome unknown")
        self.node.results[("producer", "freeze-releases")] = (0, "", "")
        self.assertEqual(self.p.dispatch(action, a_press({"id": "x", "choice": None}))[1],
                         "reports: node reports: no container")

    def test_a_failed_action_is_logged_with_its_message_and_ends_the_press(self):
        self.handed_over()
        self.node.results[("producer", "freeze-releases")] = (
            1, "", "gm-scheduler-control: the program is not running\n")
        ident = self.drop("cutover-freeze")
        self.round()
        actions = self.events("action", ident)
        self.assertEqual([(a["action"], a["status"], a["message"]) for a in actions], [
            ("freeze-releases", "started", ""),
            ("freeze-releases", "failed",
             "producer: gm-scheduler-control: the program is not running")])
        self.assertEqual(self.events("complete", ident)[0]["status"], "failed")
        self.assertNotIn("program is not running", self.runner.path(panel.STATE_PATH).read_text())

    def test_the_outage_marks_on_maintenance_on_and_off(self):
        self.handed_over()
        for button in ("cutover-freeze", "cutover-stop", "cutover-start"):
            self.drop(button)
            self.round()
        done = [(a["action"], a.get("outage")) for a in self.events("action")
                if a["status"] == "done"]
        self.assertIn(("maintenance-on", "start"), done)
        self.assertIn(("maintenance-off", "end"), done)
        self.assertEqual(self.node.ops()[2:], [
            ("producer", ("maintenance-on", "hold"), 60),
            ("producer", ("deploy-release", "v2"), 60),
            ("producer", ("maintenance-off",), 60)])


class LocalDrop:
    """The bastion's exec for the drop reader, run with the local perl on a
    home under the test's directory, owned by the test's user; every other
    call goes to the NodeExec."""

    def __init__(self, home, node):
        import getpass
        self.home = Path(home)
        self.node = node
        self.user = getpass.getuser()

    def __call__(self, node, argv, timeout, stdin=None, env=None):
        if argv and argv[0] == "perl":
            script = argv[2].replace('("/home/player", "player")',
                                     f'("{self.home}", "{self.user}")')
            self.node.calls.append((node, ("perl", "-e", "<drop reader>", *argv[3:]), timeout,
                                    stdin, env))
            run = subprocess.run(["perl", "-e", script, *argv[3:]], capture_output=True,
                                 text=True, timeout=timeout)
            return ExecResult(node, "root", "ctr", run.returncode, run.stdout, run.stderr)
        return self.node(node, argv, timeout, stdin, env)


class TestSetAppPassword(NodePanelTest):
    """v1.3 capture W1 §1.5: the players' drop read and judged in one exec on
    the bastion, then each connection staged with the password on standard
    input; the marks of its events; no password anywhere it is written."""

    APP, REPORTS = "N3w-app!pass", "R3ports~pass"

    def setUp(self):
        super().setUp()
        self.home = self.tmp / "player-home"
        self.drop_dir = self.home / "panel" / "app-passwords" / "db"
        self.drop_dir.mkdir(parents=True)
        self.p.node_exec = LocalDrop(self.home, self.node)

    def write(self, role, text, mode=0o600):
        path = self.drop_dir / role
        path.write_text(text)
        path.chmod(mode)
        return path

    def good(self):
        self.write("shop_app", self.APP + "\n")
        self.write("shop_reports", self.REPORTS)

    def action(self):
        return panelspec.parse_action("set-app-password producer db")

    def button(self):
        return {"id": "cutover-password", "team": "app", "choice": None, "moves_to": None,
                "delay": 0, "actions": [self.action()],
                "ack": {"running": "Giving since {time}", "done": "Given since {time}",
                        "failed": "Giving the new password failed at {time}"}}

    def test_its_nodes_and_marks(self):
        press = a_press({"id": "x", "choice": None})
        self.assertEqual(panel.action_nodes(self.action(), press), ["producer"])
        self.assertEqual(self.p.password_marks(self.action(), press),
                         {"target": "db", "roles": ["shop_app", "shop_reports"]})
        self.assertEqual(self.p.password_marks(panelspec.parse_action("freeze-releases producer"),
                                               press), {})

    def test_staged_on_each_connection_the_password_on_standard_input(self):
        self.good()
        ok, message = self.p.dispatch(self.action(), a_press({"id": "x", "choice": None}))
        self.assertEqual((ok, message), (True, "the application team holds a new password for db"))
        reader = [c for c in self.node.calls if c[1][0] == "perl"]
        self.assertEqual([(c[0], c[1][3:]) for c in reader],
                         [("bastion", ("db", "shop_app", "shop_reports"))])
        staged = [(c[0], c[1], c[2], c[3]) for c in self.node.calls if c[1][0] == panel.CONTROL]
        self.assertEqual(staged, [
            ("producer", (panel.CONTROL, "stage-password", "app", "db"), 60, self.APP + "\n"),
            ("producer", (panel.CONTROL, "stage-password", "reports", "db"), 60,
             self.REPORTS + "\n")])
        for call in self.node.calls:            # never in an argument or the environment
            self.assertNotIn(self.APP, " ".join(call[1]) + json.dumps(call[4]))

    def test_every_problem_named_in_the_roles_order_and_nothing_staged(self):
        cases = {
            "missing": (None, "~/panel/app-passwords/db/shop_app is missing"),
            "open": ((self.APP, 0o640),
                     "~/panel/app-passwords/db/shop_app is readable by others than player "
                     "(chmod 600)"),
            "short": (("short1", 0o600), "~/panel/app-passwords/db/shop_app: the password must "
                      "be one line of 8 to 100 printable characters, without whitespace, ':' "
                      "or '\\'"),
            "colon": (("has:colon1", 0o600), None),
            "two lines": ((self.APP + "\nmore\n", 0o600), None),
            "too long": (("x" * 5000, 0o600), None),
            "two newlines": ((self.APP + "\n\n", 0o600), None),
        }
        malformed = cases["short"][1]
        for name, (content, text) in cases.items():
            for f in self.drop_dir.iterdir():
                f.unlink()
            self.write("shop_reports", self.REPORTS)
            if content is not None:
                self.write("shop_app", *content)
            press = a_press({"id": "x", "choice": None})
            ok, message = self.p.dispatch(self.action(), press)
            self.assertEqual((ok, message), (False, text or malformed), name)
            self.assertEqual(press.detail, message)
        self.assertEqual(self.node.ops(), [])

    def test_a_link_a_folder_or_not_a_regular_file(self):
        self.write("shop_reports", self.REPORTS)
        (self.drop_dir / "shop_app").symlink_to(self.drop_dir / "shop_reports")
        ok, message = self.p.dispatch(self.action(), a_press({"id": "x", "choice": None}))
        self.assertEqual(message, "~/panel/app-passwords/db/shop_app is not a file of player's")
        (self.drop_dir / "shop_app").unlink()
        (self.drop_dir / "shop_app").mkdir()
        self.assertEqual(self.p.dispatch(self.action(), a_press({"id": "x", "choice": None}))[1],
                         "~/panel/app-passwords/db/shop_app is not a file of player's")
        (self.drop_dir / "shop_app").rmdir()
        (self.drop_dir / "shop_reports").unlink()
        self.assertEqual(self.p.dispatch(self.action(), a_press({"id": "x", "choice": None}))[1],
                         "~/panel/app-passwords/db/shop_app is missing; "
                         "~/panel/app-passwords/db/shop_reports is missing")
        shutil.rmtree(self.home / "panel")
        (self.home / "elsewhere" / "db").mkdir(parents=True)
        (self.home / "panel").symlink_to(self.home / "elsewhere")
        self.assertTrue(self.p.dispatch(self.action(), a_press({"id": "x", "choice": None}))[1]
                        .startswith("~/panel/app-passwords/db/shop_app is not a file of player's"))

    def test_a_scheduler_refusal_keeps_its_first_line_and_every_app(self):
        self.good()
        self.node.results[("producer", "stage-password")] = (
            1, "", "gm-scheduler-control: the scheduler program is not running\n")
        ok, message = self.p.dispatch(self.action(), a_press({"id": "x", "choice": None}))
        self.assertEqual((ok, message),
                         (False, "producer: gm-scheduler-control: the scheduler program is not "
                                 "running"))
        self.node.results[("producer", "stage-password")] = (3, "", "")
        self.assertEqual(self.p.dispatch(self.action(), a_press({"id": "x", "choice": None}))[1],
                         "producer: outcome unknown")

    def test_the_press_log_names_roles_and_target_never_a_password(self):
        self.handed_over()
        press = a_press(self.button())
        self.p.run_press(press)                     # the drop is empty: a step 2 failure
        self.good()
        second = a_press(self.button())
        self.p.run_press(second)
        failed = self.events("action", press.id)
        self.assertEqual([(a["status"], a["target"], a["roles"], a["nodes"]) for a in failed],
                         [("started", "db", ["shop_app", "shop_reports"], ["producer"]),
                          ("failed", "db", ["shop_app", "shop_reports"], ["producer"])])
        problems = ("~/panel/app-passwords/db/shop_app is missing; "
                    "~/panel/app-passwords/db/shop_reports is missing")
        self.assertEqual(failed[1]["message"], problems)
        text = self.events("complete", press.id)[0]["message"]
        self.assertEqual(text, "Giving the new password failed at 14:30: " + problems)
        done = self.events("action", second.id)
        self.assertEqual([(a["status"], a["message"]) for a in done],
                         [("started", ""),
                          ("done", "the application team holds a new password for db")])
        self.assertEqual(self.events("complete", second.id)[0]["status"], "done")
        self.p.write_state()
        for path in (self.ldir / panel.EVENTS_FILE, self.runner.path(panel.STATE_PATH)):
            written = path.read_text(encoding="utf-8")
            self.assertNotIn(self.APP, written)
            self.assertNotIn(self.REPORTS, written)

    def test_a_failure_at_staging_keeps_the_plain_failed_ack(self):
        self.handed_over()
        self.good()
        self.node.results[("producer", "stage-password")] = (3, "", "")
        press = a_press(self.button())
        self.p.run_press(press)
        self.assertEqual(self.events("complete", press.id)[0]["message"],
                         "Giving the new password failed at 14:30")
        self.assertEqual(self.events("action", press.id)[-1]["message"],
                         "producer: outcome unknown")


class TestValidWhen(NodePanelTest):

    def stop_press(self):
        self.handed_over()
        self.drop("cutover-freeze")
        self.round()
        ident = self.drop("cutover-stop")
        self.round()
        return self.events("press", ident)[0]

    def test_a_check_runs_as_root_on_its_node_and_is_recorded(self):
        self.node.results[("db", "sh -s")] = (0, "ready: lag 0 bytes\nmore\n", "")
        press = self.stop_press()
        self.assertEqual(press["valid_when"], [
            {"check": READY, "on": "db", "exit": 0, "reason": "ready: lag 0 bytes"}])
        node, argv, timeout, stdin, env = next(c for c in self.node.calls if c[1] is None)
        self.assertEqual((node, timeout), ("db", 20))
        self.assertEqual(stdin, (self.scenario / "gm" / READY).read_text())
        self.assertEqual(env, {"PANEL_BUTTON": "cutover-stop", "PANEL_CHOICE": "",
                               "PANEL_FROM": "frozen"})

    def test_an_early_press_is_logged_with_its_failing_check_and_still_runs(self):
        self.node.results[("db", "sh -s")] = (1, "", "not ready: lag 42 bytes\n")
        press = self.stop_press()
        self.assertEqual(press["valid_when"][0]["exit"], 1)
        self.assertEqual(press["valid_when"][0]["reason"], "not ready: lag 42 bytes")
        self.assertIn(("producer", ("maintenance-on", "hold"), 60), self.node.ops())
        self.assertEqual(self.events("complete")[-1]["status"], "done")
        self.assertNotIn("lag 42", self.runner.path(panel.STATE_PATH).read_text())

    def test_a_check_timing_out_or_not_started(self):
        self.node.results[("db", "sh -s")] = GmError("docker exec -i -u: no answer within 20 s")
        self.assertEqual(self.stop_press()["valid_when"][0],
                         {"check": READY, "on": "db", "exit": None,
                          "reason": "timed out after 20 s"})
        self.node.results[("db", "sh -s")] = GmError("node db: cannot run as root: gone")
        button = next(b for b in self.p.expanded["buttons"] if b["id"] == "cutover-stop")
        self.assertEqual(self.p.valid_when(a_press(button))[0]["reason"],
                         "node db: cannot run as root: gone")

    def test_a_button_without_checks_records_none(self):
        self.handed_over()
        ident = self.drop("cutover-freeze")
        self.round()
        self.assertEqual(self.events("press", ident)[0]["valid_when"], [])
        self.assertFalse([c for c in self.node.calls if c[1] is None])


SCHEDULED = {"handouts": [{"id": "mapping-v2", "at": "handover+10m",
                           "file": "player/scheduled/mapping-v2.md", "name": "mapping-v2.md",
                           "announce": "The analysts sent a revised mapping: ~/mapping-v2.md"}],
             "releases": [{"id": "orders-v2", "at": "handover+20m", "apps": ["producer"],
                           "release": "v2"},
                          {"id": "orders-legacy", "at": "handover+45m", "apps": ["producer"],
                           "release": "legacy"}]}


class TestScheduled(NodePanelTest):

    def setUp(self):
        PanelTest.setUp(self)
        handout = self.scenario / "player" / "scheduled" / "mapping-v2.md"
        handout.parent.mkdir(parents=True)
        handout.write_text("# Mapping v2\n")
        text = (self.scenario / "scenario.yaml").read_text()
        (self.scenario / "scenario.yaml").write_text(
            text + "\nscheduled: " + json.dumps(SCHEDULED) + "\n")
        self.node = NodeExec(self.tmp / "home")
        self.p = self.node_panel()

    def kinds(self, kind):
        return [(e["scheduled"], e.get("node"), e["status"], e["message"])
                for e in self.events(kind)]

    def test_nothing_before_the_hand_over(self):
        self.round()
        self.assertEqual(self.events(), [])
        self.assertEqual(self.node.calls, [])

    def test_due_from_the_first_hand_over_each_once(self):
        self.handed_over()                          # at 14:00, now 14:30
        self.round()
        self.assertEqual(self.kinds("handout"), [("mapping-v2", None, "delivered", "")])
        self.assertEqual((self.tmp / "home" / "mapping-v2.md").read_text(), "# Mapping v2\n")
        handout = next(c for c in self.node.calls if c[1] and c[1][0] == "sh")
        self.assertEqual((handout[0], handout[1][-1]), ("bastion", "mapping-v2.md"))
        self.assertIn('chown player:player "$tmp"; chmod 0644 "$tmp"', handout[1][2])
        self.assertEqual(self.kinds("release"), [("orders-v2", "producer", "done", "")])
        self.assertIn(("producer", ("deploy-release", "v2", "--scheduled"), 60), self.node.ops())
        state = self.state()
        self.assertEqual(state["handouts"], [{
            "name": "mapping-v2.md", "path": "/home/player/mapping-v2.md",
            "announce": "The analysts sent a revised mapping: ~/mapping-v2.md",
            "at": "2030-12-02T14:30:00+00:00"}])
        self.round()
        self.assertEqual(len(self.events("handout")), 1)
        self.assertEqual(len(self.events("release")), 1)
        self.real = REAL_NOW + datetime.timedelta(minutes=20)       # 14:50: legacy is due
        self.round()
        self.assertEqual(self.kinds("release")[1], ("orders-legacy", "producer", "done", ""))
        # a start after a stop delivers nothing twice
        self.p.stop()
        self.p = self.node_panel()
        self.p.start()
        self.round()
        self.assertEqual(len(self.events("handout")), 1)
        self.assertEqual(len(self.events("release")), 2)
        self.assertEqual(self.p.deployed, {"producer": ["v2", "legacy"]})

    def test_a_frozen_node_holds_the_release_until_unfrozen(self):
        self.handed_over()
        self.node.results[("producer", "status")] = (0, "program running\nfrozen yes\n", "")
        self.round()
        self.round()
        self.assertEqual(self.kinds("release"),
                         [("orders-v2", "producer", "held", "the node's releases are frozen")])
        self.assertNotIn("deploy-release", [op[1][0] for op in self.node.ops()])
        self.node.results[("producer", "status")] = (0, "frozen no\n", "")
        self.round()
        self.assertEqual(self.kinds("release")[1:], [("orders-v2", "producer", "done", "")])

    def test_a_refused_release_fails_once(self):
        self.handed_over()
        self.node.results[("producer", "deploy-release")] = (
            1, "", "gm-scheduler-control: release v2: queries.yaml refused\n")
        self.round()
        self.round()
        self.assertEqual(self.kinds("release"), [
            ("orders-v2", "producer", "failed",
             "producer: gm-scheduler-control: release v2: queries.yaml refused")])

    def test_a_failed_handout_is_logged_once_and_tried_again(self):
        self.handed_over()
        self.node.results[("bastion", "sh -c")] = (1, "", "mv: cannot move\n")
        self.round()
        self.round()
        self.assertEqual(self.kinds("handout"), [("mapping-v2", None, "failed", "mv: cannot move")])
        self.assertEqual(self.state()["handouts"], [])
        del self.node.results[("bastion", "sh -c")]
        self.round()
        self.assertEqual([k[2] for k in self.kinds("handout")], ["failed", "delivered"])
        self.assertEqual(len(self.state()["handouts"]), 1)


class TestDeployedRelease(NodePanelTest):

    def test_a_report_reads_the_last_deployed_releases_jobs(self):
        (self.scenario / "releases" / "v2" / "producer" / "jobs.yaml").write_text(
            "jobs:\n  - {name: weekly-report, key: reports.revenue, connection: app, "
            "at: '0 6 * * 1'}\n")
        self.assertEqual(self.p.report_connection("producer", "weekly-report"), "reports")
        self.handed_over()
        for button in ("cutover-freeze", "cutover-stop", "cutover-start"):
            self.drop(button)
            self.round()
        self.assertEqual(self.p.deployed, {"producer": ["v2"]})
        self.assertEqual(self.p.report_connection("producer", "weekly-report"), "app")
        # rebuilt from the press log at a start
        self.p.stop()
        self.p = self.node_panel()
        self.p.start()
        self.assertEqual(self.p.deployed, {"producer": ["v2"]})
        self.drop("run-report", {"month": "2030-11"})
        self.round()
        self.assertEqual(self.node.ops()[-1][1][:4],
                         ("run-job", "weekly-report", "--on", "app=db"))


class TestRenderAndFit(PanelTest):
    """What fit declares and render writes for a panel (capture W2 §8.5, §12)."""

    def test_the_panel_state_config_and_file(self):
        configs = self.impl["nodes"]["bastion"]["configs"]
        state = next(c for c in configs if c["kind"] == "panel_state")
        self.assertEqual(state, {"kind": "panel_state", "name": f"{self.gid}_bastion_panel_state",
                                 "file": "local/laptop/panel-state.json",
                                 "path": "/opt/gm/panel/initial-state.json", "uid": 0, "gid": 0,
                                 "mode": "0444"})
        written = json.loads((self.ldir / "panel-state.json").read_text())
        self.assertEqual(list(written), STATE_KEYS)
        self.assertEqual((written["source"], written["panel"], written["accepting"]),
                         ("render", True, False))
        self.assertEqual(written["buttons"], panel.initial_state(
            localimpl.load_game_scenario(self.scenario, self.ldir), self.impl,
            None)["buttons"])
        stack = (self.ldir / localimpl.STACK_FILE).read_text()
        self.assertIn("/opt/gm/panel/initial-state.json", stack)

    def test_the_release_folders_mounted_on_their_node(self):
        configs = [c for c in self.impl["nodes"]["producer"]["configs"] if c["kind"] == "release"]
        self.assertEqual([(c["file"], c["path"], c["mode"], c["uid"], c["gid"]) for c in configs],
                         [("releases/legacy/producer/builders/revenue.py",
                           "/opt/gm/releases/legacy/builders/revenue.py", "0400", 0, 0),
                          ("releases/legacy/producer/queries.yaml",
                           "/opt/gm/releases/legacy/queries.yaml", "0400", 0, 0),
                          ("releases/v2/producer/builders/revenue.py",
                           "/opt/gm/releases/v2/builders/revenue.py", "0400", 0, 0),
                          ("releases/v2/producer/queries.yaml",
                           "/opt/gm/releases/v2/queries.yaml", "0400", 0, 0)])
        import hashlib
        digest = hashlib.sha256(b"v2/queries.yaml").hexdigest()[:10]
        self.assertEqual(configs[3]["name"], f"{self.gid}_producer_rel-{digest}")
        self.assertFalse([c for n in ("bastion", "db") for c in self.impl["nodes"][n]["configs"]
                          if c["kind"] == "release"])
        parts = [p for p, _ in localimpl._derived_lengths(
            localimpl.load_game_scenario(self.scenario, self.ldir))]
        self.assertIn("_bastion_panel_state", parts)
        self.assertIn("_producer_rel-0000000000", parts)

    def test_an_empty_release_file_is_refused(self):
        (self.scenario / "releases" / "v2" / "producer" / "empty.sql").write_text("")
        with self.assertRaisesRegex(GmError, "releases/v2/producer/empty.sql is empty"):
            localimpl.release_configs(localimpl.load_game_scenario(self.scenario, self.ldir), "g")

    def test_a_release_folder_changed_since_fit_is_refused(self):
        (self.scenario / "releases" / "v2" / "producer" / "jobs.yaml").write_text("jobs: []\n")
        localimpl.set_stage(self.ldir, "rendered", "2030-12-02T13:00:00Z")
        with self.assertRaisesRegex(GmError, "release folders .* changed since gmctl fit"):
            render.render(self.scenario, "laptop", handover=PLANNED)

    def test_the_request_limits_with_a_panel_and_no_servers(self):
        self.assertIs(self.impl["request_limits"], False)
        self.assertNotIn("provider", self.impl)
        localimpl.set_stage(self.ldir, "rendered", "2030-12-02T13:00:00Z")
        with mock.patch("tools.gm.fit.Docker",
                        lambda endpoint=None: FakeDocker.from_environment(endpoint)):
            result = fit.fit(self.scenario, "laptop", request_limits="on", **SUFFICIENT)
            self.assertIn("Request limits: on (--request-limits)", result.text())
            render.render(self.scenario, "laptop", handover=PLANNED)
        impl = localimpl.read_implementation(self.ldir)
        self.assertIs(impl["request_limits"], True)
        self.assertTrue(localimpl.request_limits(impl))
        stack = (self.ldir / localimpl.STACK_FILE).read_text()
        self.assertIn("GM_REQUEST_LIMITS: 'on'", stack)


if __name__ == "__main__":
    unittest.main()
