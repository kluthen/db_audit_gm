"""tools/gm/requests.py: the kind-agnostic request machinery (v1.1 master
spec 8.5; capture W2 §5.2, §6). A second, test-only kind is registered
beside `fogbank` and run through the same claim, events and state file,
with no change to requests.py. The node is a temporary directory: the
runner runs the claim's and the state's shell scripts with the local `sh`,
as the exec runs them on the bastion."""

import contextlib
import datetime
import io
import json
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

from tools.gm import panel, provider, requests  # noqa: F401  (provider registers fogbank)
from tools.gm.execnode import ExecResult

REQUESTS_PY = Path(requests.__file__)
NODE_ROOT = Path(tempfile.mkdtemp(prefix="gmctl-requests-node-"))
UTC = datetime.timezone.utc
GAME_ZONE = datetime.timezone(datetime.timedelta(hours=2))
SEEN = []


def handle_press(request, context):
    SEEN.append((request.verb, dict(request.args), context))
    return requests.done(f"pressed {request.args['button']}", lamp="on")


def handle_refuse(request, context):
    raise requests.Refusal("the panel is locked")


def handle_crash(request, context):
    raise RuntimeError("boom")


# The test-only second kind: its own spool, state file and events file, its
# own subject; registered once, at import, as a kind's module does.
PANEL = requests.register(requests.Kind(
    name="test-panel",
    spool=str(NODE_ROOT / "var/spool/test-panel"),
    state_path=str(NODE_ROOT / "run/test-panel/state.json"),
    events_file="test-panel-events.yaml",
    subject="button",
    handlers={"press": handle_press, "refuse": handle_refuse, "crash": handle_crash},
))


class LocalRunner:
    """Runs the script with the local sh (the node's root filesystem being
    NODE_ROOT, whose paths the kind names), recording each call; `down`
    makes it fail as an exec on a node that is down."""

    def __init__(self):
        self.calls = []
        self.down = False

    def __call__(self, script, stdin):
        self.calls.append((script, stdin))
        if self.down:
            raise requests_error("node bastion: no running container")
        proc = subprocess.run(["sh", "-c", script], input=stdin, capture_output=True, text=True)
        return ExecResult("bastion", "root", "ctr", proc.returncode, proc.stdout, proc.stderr)


def requests_error(text):
    from tools.gm.execnode import ExecError
    return ExecError(text)


def file_id(n=1, when="20261124T150202Z"):
    return f"{when}-{n:06x}"


def request_bytes(kind="test-panel", ident=None, verb="press", args=None, origin="cli",
                  written_at="2026-11-24T15:02:02Z"):
    data = {"kind": kind, "id": ident or file_id(), "verb": verb,
            "args": {"button": "red"} if args is None else args,
            "origin": origin, "written_at": written_at}
    return json.dumps(data).encode()


class SpoolTest(unittest.TestCase):

    def setUp(self):
        for sub in ("var", "run"):
            shutil.rmtree(NODE_ROOT / sub, ignore_errors=True)
        self.node_spool = Path(PANEL.spool)
        (self.node_spool / "requests").mkdir(parents=True)
        tmp = tempfile.TemporaryDirectory(prefix="gmctl-requests-")
        self.addCleanup(tmp.cleanup)
        self.ldir = Path(tmp.name)
        self.runner = LocalRunner()
        self.now = datetime.datetime(2026, 11, 24, 17, 2, 3, tzinfo=GAME_ZONE)
        self.spool = self.new_spool()
        SEEN.clear()

    def new_spool(self):
        return requests.Spool("test-panel", self.ldir, "bastion", lambda: self.now, self.runner)

    def drop(self, raw, name=None, where="requests"):
        """A file in the node's spool, as the kind's wrapper writes it."""
        name = name or f"{json.loads(raw)['id']}.json"
        path = self.node_spool / where / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return path

    def claim(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            got = self.spool.claim()
        return got, err.getvalue()

    # --- the registry ---------------------------------------------------

    def test_two_kinds_registered_side_by_side(self):
        self.assertIs(requests.registered("test-panel"), PANEL)
        fogbank = requests.registered("fogbank")
        self.assertEqual(fogbank.spool, "/var/spool/fogbank")
        self.assertEqual(fogbank.state_path, "/run/fogbank/state.json")
        self.assertEqual(fogbank.events_file, "provider-events.yaml")
        self.assertEqual(fogbank.subject, "server")
        real_panel = requests.registered("panel")       # v1.2's second kind (W2 §8.1)
        self.assertEqual(real_panel.spool, "/var/spool/panel")
        self.assertEqual(real_panel.state_path, "/run/panel/state.json")
        self.assertEqual(real_panel.events_file, "panel-events.yaml")
        self.assertEqual(real_panel.subject, "button")
        self.assertEqual(list(real_panel.handlers), ["press"])
        with self.assertRaises(KeyError):
            requests.registered("no-such-kind")

    def test_register_refuses_a_bad_name_a_duplicate_or_a_taken_path(self):
        def kind(name="other", spool="/var/spool/other", state="/run/other/state.json",
                 events="other-events.yaml"):
            return requests.Kind(name, spool, state, events, None, {})
        for bad in ("Panel", "9panel", "pa_nel", "p" * 32, ""):
            with self.subTest(name=bad), self.assertRaises(ValueError):
                requests.register(kind(name=bad))
        with self.assertRaisesRegex(ValueError, "already registered"):
            requests.register(kind(name="test-panel"))
        with self.assertRaisesRegex(ValueError, "spool"):
            requests.register(kind(spool=PANEL.spool))
        with self.assertRaisesRegex(ValueError, "state path"):
            requests.register(kind(state="/run/fogbank/state.json"))
        with self.assertRaisesRegex(ValueError, "events file"):
            requests.register(kind(events="provider-events.yaml"))

    def test_requests_py_names_no_kind(self):
        text = REQUESTS_PY.read_text().lower()
        # W2 §6.3's recovery message names "the provider"; nothing else does.
        text = text.replace(requests.INTERRUPTED, "")
        for word in ("fogbank", "provider", "/var/spool/", "/run/", "resize", "reboot",
                     "set-param", "enable-extension", "download-log", "server", "bastion"):
            with self.subTest(word=word):
                self.assertNotIn(word, text)

    # --- the claim --------------------------------------------------------

    def test_claim_moves_checks_and_records_a_request_event(self):
        self.drop(request_bytes())
        got, err = self.claim()
        self.assertEqual(err, "")
        self.assertEqual(len(got), 1)
        req = got[0]
        self.assertEqual((req.kind, req.id, req.verb, req.args, req.origin, req.side),
                         ("test-panel", file_id(), "press", {"button": "red"}, "cli", "node"))
        self.assertEqual(list((self.node_spool / "requests").iterdir()), [])
        self.assertTrue((self.node_spool / "processing" / f"{file_id()}.json").exists())
        self.assertEqual(self.spool.events(), [
            {"seq": 1, "at": "2026-11-24T17:02:03+02:00", "event": "request",
             "request": file_id(), "verb": "press", "origin": "cli", "button": "red",
             "args": {"button": "red"}, "message": ""}])
        self.assertEqual(self.claim()[0], [])          # claimed once

    def test_claim_ignores_other_names_and_treats_a_missing_spool_as_empty(self):
        self.drop(request_bytes(), name=f".{file_id()}.tmp")
        self.drop(request_bytes(), name="notes.json")
        self.assertEqual(self.claim(), ([], ""))
        self.assertEqual(len(list((self.node_spool / "requests").iterdir())), 2)
        shutil.rmtree(self.node_spool)
        self.assertEqual(self.claim(), ([], ""))

    def test_a_file_of_another_kind_is_refused_and_recorded(self):
        self.drop(request_bytes(kind="fogbank", verb="resize",
                                args={"server": "db", "type": "mem.m"}))
        got, _ = self.claim()
        self.assertEqual(got, [])
        self.assertEqual(list((self.node_spool / "processing").iterdir()), [])
        [event] = self.spool.events()
        self.assertEqual(event["event"], "outcome")
        self.assertEqual(event["outcome"], "refused")
        self.assertEqual(event["message"], "kind fogbank is not this spool's")
        self.assertEqual(event["request"], file_id())
        self.assertEqual(event["verb"], "resize")
        self.assertEqual(event["button"], None)

    def test_malformed_requests_are_refused_with_their_reason(self):
        cases = {
            1: (b"{not json", "malformed request: not UTF-8 JSON"),
            2: (b"[1, 2]", "malformed request: not a JSON object"),
            3: (request_bytes(args={"button": "red", "pad": "x" * 4100}),
                "malformed request: more than 4096 bytes"),
            4: (json.dumps({"id": file_id(4), "kind": "test-panel", "verb": "press",
                            "args": {}, "origin": "cli",
                            "written_at": "2026-11-24T15:02:02Z"}).encode(),
                "malformed request: its keys are not kind, id, verb, args, origin, "
                "written_at, in that order"),
            5: (request_bytes(args={"button": "Red Button"}),
                "malformed request: button: 'Red Button' is not a name"),
            6: (request_bytes(args={"button": "red", "value": ""}),
                "malformed request: value: 1 to 256 printable characters"),
            7: (request_bytes(args={"button": "red", "value": "a\nb"}),
                "malformed request: value: 1 to 256 printable characters"),
            8: (request_bytes(origin="root"),
                "malformed request: origin 'root' is not cli, console, gm"),
            9: (request_bytes(origin="gm"),
                "malformed request: origin gm comes only from the GM side"),
            10: (request_bytes(written_at="yesterday"),
                 "malformed request: written_at 'yesterday' is not a UTC instant"),
            11: (request_bytes(verb="Press!"), "malformed request: verb 'Press!' is not a name"),
            12: (request_bytes(args={"button": "red", "set": {"work_mem": "8MB",
                                                               "Bad Name": "1"}}),
                 "malformed request: set: 'Bad Name' is not a name"),
        }
        for n, (raw, _) in cases.items():
            ident = file_id(n)
            if raw.startswith(b"{\"kind\""):
                data = json.loads(raw)
                data["id"] = ident
                raw = json.dumps(data).encode()
            self.drop(raw, name=f"{ident}.json")
        self.drop(request_bytes(ident=file_id(99)), name=f"{file_id(98)}.json")
        self.assertEqual(self.claim()[0], [])
        events = {e["request"]: e for e in self.spool.events()}
        self.assertTrue(all(e["event"] == "outcome" and e["outcome"] == "refused"
                            for e in events.values()))
        for n, (_, message) in cases.items():
            with self.subTest(case=n):
                self.assertEqual(events[file_id(n)]["message"], message)
        self.assertEqual(events[file_id(98)]["message"],
                         f"malformed request: id {file_id(99)} is not the file's name "
                         f"({file_id(98)}.json)")
        self.assertEqual(list((self.node_spool / "processing").iterdir()), [])
        self.assertNotIn("event", [e["event"] for e in events.values() if e["event"] == "request"])

    def test_an_unknown_verb_is_refused(self):
        self.drop(request_bytes(verb="pull"))
        self.assertEqual(self.claim()[0], [])
        [event] = self.spool.events()
        self.assertEqual(event["message"], "pull is not a verb of test-panel")
        self.assertEqual(event["button"], "red")

    def test_both_sides_come_back_together_in_id_order(self):
        self.drop(request_bytes(ident=file_id(3, "20261124T150205Z")))
        gm_id = self.spool.submit("press", {"button": "blue"})
        self.drop(request_bytes(ident=file_id(1, "20261124T150201Z"), origin="console"))
        got, _ = self.claim()
        ids = [r.id for r in got]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(got), 3)
        gm = next(r for r in got if r.id == gm_id)
        self.assertEqual((gm.origin, gm.side, gm.args), ("gm", "gm", {"button": "blue"}))
        self.assertTrue((self.ldir / "spool/test-panel/processing" / f"{gm_id}.json").exists())

    def test_submit_writes_the_gm_side_spool_and_refuses_a_malformed_request(self):
        ident = self.spool.submit("press", {"button": "green"})
        self.assertRegex(ident, r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}$")
        path = self.ldir / "spool/test-panel/requests" / f"{ident}.json"
        data = json.loads(path.read_text())
        self.assertEqual(list(data), list(requests.KEYS))
        self.assertEqual((data["kind"], data["origin"]), ("test-panel", "gm"))
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE((self.ldir / "spool/test-panel/requests").stat().st_mode),
                         0o700)
        for verb, args in (("press", {"button": "Big Red"}), ("pull", {"button": "red"}),
                           ("press", {"button": "red", "value": "x" * 257})):
            with self.subTest(verb=verb, args=args), self.assertRaises(ValueError):
                self.spool.submit(verb, args)
        self.assertEqual(len(list((self.ldir / "spool/test-panel/requests").iterdir())), 1)

    def test_an_exec_failure_returns_the_gm_side_only_and_moves_nothing(self):
        self.drop(request_bytes())
        gm_id = self.spool.submit("press", {"button": "blue"})
        self.runner.down = True
        got, err = self.claim()
        self.assertEqual([r.id for r in got], [gm_id])
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertIn("no running container", err)
        self.assertTrue((self.node_spool / "requests" / f"{file_id()}.json").exists())
        self.runner.down = False
        got, _ = self.claim()
        self.assertEqual([r.id for r in got], [file_id()])

    # --- recovery (spec D702) --------------------------------------------

    def test_recovery_on_the_first_claim(self):
        first = self.new_spool()
        done_id, waiting_id, fresh_id = file_id(1), file_id(2), file_id(3)
        for ident in (done_id, waiting_id):
            self.drop(request_bytes(ident=ident))
        claimed = first.claim()
        first.finish(claimed[0], requests.done("pressed"))
        # a crash: done_id's file left after its outcome; waiting_id claimed, never run
        self.drop(request_bytes(ident=done_id), where="processing")
        self.drop(request_bytes(ident=fresh_id), where="processing")   # moved, no event yet
        restarted = self.new_spool()
        self.spool = restarted
        got, _ = self.claim()
        self.assertEqual([r.id for r in got], [fresh_id])
        events = restarted.events()
        interrupted = [e for e in events if e["request"] == waiting_id and e["event"] == "outcome"]
        self.assertEqual(len(interrupted), 1)
        self.assertEqual(interrupted[0]["outcome"], "failed")
        self.assertEqual(interrupted[0]["message"], requests.INTERRUPTED)
        self.assertEqual(interrupted[0]["button"], "red")
        self.assertEqual(sorted(p.name for p in (self.node_spool / "processing").iterdir()),
                         [f"{fresh_id}.json"])
        self.assertEqual(len([e for e in events if e["request"] == done_id]), 2)
        # recovery runs once: a later claim leaves processing/ alone
        self.assertEqual(self.claim()[0], [])
        self.assertTrue((self.node_spool / "processing" / f"{fresh_id}.json").exists())

    def test_gm_side_recovery(self):
        first = self.new_spool()
        ident = first.submit("press", {"button": "blue"})
        first.claim()
        restarted = self.new_spool()
        restarted.claim()
        [outcome] = [e for e in restarted.events() if e["event"] == "outcome"]
        self.assertEqual((outcome["request"], outcome["outcome"], outcome["origin"]),
                         (ident, "failed", "gm"))
        self.assertEqual(list((self.ldir / "spool/test-panel/processing").iterdir()), [])

    # --- run, finish and the events -------------------------------------

    def test_run_records_the_handlers_outcome(self):
        for n, verb in enumerate(("press", "refuse", "crash"), 1):
            self.drop(request_bytes(ident=file_id(n), verb=verb))
        got, _ = self.claim()
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            outcomes = [self.spool.run(r, "the context") for r in got]
        self.assertEqual(SEEN, [("press", {"button": "red"}, "the context")])
        self.assertEqual([(o["outcome"], o["message"]) for o in outcomes],
                         [("done", "pressed red"), ("refused", "the panel is locked"),
                          ("failed", "internal error")])
        self.assertEqual(outcomes[0]["lamp"], "on")
        self.assertIn("RuntimeError: boom", err.getvalue())
        self.assertEqual(list((self.node_spool / "processing").iterdir()), [])
        self.assertEqual(list(outcomes[0]), ["seq", "at", "event", "request", "verb", "origin",
                                             "button", "outcome", "message", "lamp"])

    def test_the_events_file_is_yaml_and_json_lines(self):
        self.spool.append_event({"event": "status", "request": None, "verb": None,
                                 "origin": None, "button": "red", "status": "lit",
                                 "message": "ünïcode"})
        self.drop(request_bytes())
        self.claim()
        text = self.spool.events_path.read_text(encoding="utf-8")
        lines = text.splitlines()
        self.assertTrue(all(line.startswith("- {") for line in lines))
        self.assertEqual(yaml.safe_load(text), [json.loads(line[2:]) for line in lines])
        self.assertEqual([e["seq"] for e in self.spool.events()], [1, 2])
        self.assertTrue((self.ldir / ".test-panel-events.yaml.lock").exists())
        self.assertIn("ünïcode", text)

    def test_rotate_starts_a_new_file(self):
        self.assertIsNone(self.spool.rotate_events())
        self.spool.append_event({"event": "status", "message": ""})
        rotated = self.spool.rotate_events()
        self.assertRegex(rotated.name, r"^test-panel-events-[0-9]{8}T[0-9]{6}Z\.yaml$")
        self.assertEqual(len(requests.read_events(rotated)), 1)
        self.assertEqual(self.spool.append_event({"event": "status", "message": ""})["seq"], 1)

    # --- the state file -----------------------------------------------------

    def test_write_state_writes_whole_and_read_only(self):
        self.assertTrue(self.spool.write_state({"format": 1, "kind": "test-panel",
                                                "lamp": "ön"}))
        path = Path(PANEL.state_path)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")),
                         {"format": 1, "kind": "test-panel", "lamp": "ön"})
        self.assertNotIn(" ", path.read_text(encoding="utf-8"))
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o444)
        self.assertEqual(stat.S_IMODE(path.parent.stat().st_mode), 0o755)
        self.assertTrue(self.spool.write_state({"format": 1, "lamp": "off"}))
        self.assertEqual(json.loads(path.read_text())["lamp"], "off")
        self.assertEqual([p.name for p in path.parent.iterdir()], ["state.json"])
        self.runner.down = True
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertFalse(self.spool.write_state({"format": 1}))
        self.assertEqual(len(err.getvalue().strip().splitlines()), 1)


def tearDownModule():
    shutil.rmtree(NODE_ROOT, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
