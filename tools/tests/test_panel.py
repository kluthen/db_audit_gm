"""tools/gm/panel.py: the control panel's loop, first half (v1.2 master spec
6.6, 6.7; capture W2 §8 to §10, §13; build plan chunk 5a).

The game is a fresh copy of fixture-panel (a routine panel for the
operations team, the cutover template for the order service team), fitted
and rendered once per class, its stage set by hand. The bastion's spool
and state file are a temporary directory: NodeRunner runs the claim's and
the state's scripts with the local `sh`, their absolute paths moved under
it. The actions run through a stub dispatch (their runners on the nodes
are 5b's), the `valid_when` checks through a stub. No wait is real: the
delay advances a fake monotonic clock."""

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

from tools.gm import (cleanrestart, deploy, fit, localimpl, panel, provider,  # noqa: F401
                      render, requests, restart, snapshot, teardown)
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


if __name__ == "__main__":
    unittest.main()
