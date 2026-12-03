"""The scheduler's live operations (v1.2 build plan, chunk 3; capture W1,
specs/versions/v1.2/panel-interfaces.md section 6): the wrapper's
arguments, the live state, the per-second error count, and each operation
on a scheduler that keeps running (none restarts it)."""

import asyncio
import json
import os
import sys
import time
import unittest

import test_program as tp
from pgtest import admin

from gm_scheduler import control
from gm_scheduler.metrics import Stats


class TestParse(unittest.TestCase):
    def test_operations_and_arguments(self):
        p = control.parse
        self.assertEqual(p(["run-job", "close-day", "--on", "app=db-2", "period=2026-03", "n=3"]),
                         ("run-job", {"job": "close-day", "on": {"app": "db-2"},
                                      "options": {"period": "2026-03", "n": 3}}))
        self.assertEqual(p(["pause-streams"]), ("pause-streams", {"streams": []}))
        self.assertEqual(p(["resume-streams", "orders.insert"]), ("resume-streams", {"streams": ["orders.insert"]}))
        self.assertEqual(p(["hold-jobs", "a", "b"]), ("hold-jobs", {"jobs": ["a", "b"]}))
        self.assertEqual(p(["maintenance-on", "refuse"]), ("maintenance-on", {"mode": "refuse"}))
        self.assertEqual(p(["maintenance-on", "hold", "timeout=12"]),
                         ("maintenance-on", {"mode": "hold", "timeout": 12.0}))
        self.assertEqual(p(["maintenance-off"]), ("maintenance-off", {}))
        self.assertEqual(p(["status"]), ("status", {}))
        self.assertEqual(p(["freeze-releases"]), ("freeze-releases", {}))
        self.assertEqual(p(["deploy-release", "r2"]), ("deploy-release", {"release": "r2", "scheduled": False}))
        self.assertEqual(p(["deploy-release", "--scheduled", "r2"]),
                         ("deploy-release", {"release": "r2", "scheduled": True}))
        self.assertEqual(p(["repoint", "app", "db-2"]), ("repoint", {"connection": "app", "node": "db-2"}))

    def test_usage_errors(self):
        for argv in ([], ["restart"], ["run-job"], ["run-job", "x", "--on"], ["run-job", "x", "--on", "app"],
                     ["run-job", "x", "Bad=1"], ["hold-jobs"], ["maintenance-on"], ["maintenance-on", "drop"],
                     ["maintenance-on", "refuse", "timeout=3"], ["maintenance-off", "now"], ["status", "x"],
                     ["hold-jobs", "../x"], ["deploy-release"], ["deploy-release", "../r"], ["deploy-release", "a", "b"],
                     ["deploy-release", "r", "--now"], ["repoint", "app"], ["repoint", "app", "Db_2"],
                     ["repoint", "App", "db"]):
            with self.assertRaises(control.Usage, msg=argv):
                control.parse(argv)

    def test_root_only_and_no_program(self):
        code = control.main(["status"], {"status": "/nonexistent/status"})
        self.assertEqual(code, control.EXIT_REFUSED if os.geteuid() == 0 else control.EXIT_USAGE)


class TestLiveState(unittest.TestCase):
    def test_saved_and_loaded(self):
        import tempfile
        d = tempfile.mkdtemp()
        path = os.path.join(d, "control.json")
        s = control.LiveState(path)
        s.held, s.paused, s.maintenance, s.timeout, s.frozen = {"close-day"}, {"orders.insert"}, "hold", 12.0, True
        s.save()
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o640)
        t = control.LiveState.load(path)
        self.assertEqual((t.held, t.paused, t.maintenance, t.timeout, t.frozen, t.release),
                         ({"close-day"}, {"orders.insert"}, "hold", 12.0, True, None))
        self.assertEqual(t.lines(True), ["program running", "held-jobs close-day", "paused-streams orders.insert",
                                         "maintenance hold", "maintenance-timeout 12", "repointed -",
                                         "frozen yes", "release none"])
        with open(path, "w") as f:
            f.write("{not json")
        self.assertIsNone(control.LiveState.load(path).maintenance)
        self.assertEqual(control.LiveState.load(os.path.join(d, "none.json")).held, set())


class TestErrorSeconds(unittest.TestCase):
    def test_the_seconds_with_an_error(self):
        st = Stats()
        m = 1_800_000_000.0 - 1_800_000_000.0 % 60
        for i in range(10):                     # 10 errors a second over 10 s: 10 seconds
            for j in range(10):
                st.record("a", 0.001, True, m + 5 + i + j / 10)
        st.record("a", 0.001, False, m + 30)
        st.record("b", 0.001, True, m + 5.5)    # a second a already has
        st.record("b", 0.001, True, m + 50.2)
        lines = dict((f[1][1] if e == "key" else "summary", dict(f)) for e, f in st.summary(m))
        self.assertEqual(lines["summary"]["error_seconds"], 11)
        self.assertEqual(lines["a"]["error_seconds"], 10)
        self.assertEqual(lines["b"]["error_seconds"], 2)
        self.assertEqual(lines["a"]["errors"], 100)


class Sent:
    def __init__(self):
        self.msgs = []

    async def __call__(self, msg):
        self.msgs.append(msg)


class ControlBase(tp.ProgramBase):
    def op(self, s, op, **args):
        sent = Sent()
        asyncio.run(control.Controller(s).handle({"op": op, "args": args}, sent))
        return sent.msgs[-1]

    def stream_doc(self, rate="600/min"):
        return tp.schedule_doc([{"key": "orders.insert", "connection": "app", "rate": rate, "arrivals": "even",
                                 "concurrency": 4}])


class TestOperations(ControlBase):
    def test_hold_and_release_a_job(self):
        s = self.scheduler(tp.schedule_doc([]))
        job = s.jobs[0]
        msg = self.op(s, "hold-jobs", jobs=["close-day"])
        self.assertEqual(msg, {"exit": 0, "line": "control op=hold-jobs status=done jobs=close-day"})
        self.assertEqual(self.op(s, "hold-jobs", jobs=["close-day"])["line"],
                         "control op=hold-jobs status=done jobs=close-day message=already")
        self.assertEqual(self.op(s, "hold-jobs", jobs=["nope"])["exit"], control.EXIT_USAGE)

        async def fire():
            t = s.fire_job(job, time.time())
            if t is not None:
                await t
            return t
        self.assertIsNone(asyncio.run(fire()))
        self.assertEqual(self.op(s, "release-jobs", jobs=["close-day"])["exit"], 0)
        self.assertIsNotNone(asyncio.run(fire()))
        log = tp.read_log(self.paths)
        self.assertTrue(any(" skip job=close-day key=slow.hold at=" in l and l.endswith(" reason=held") for l in log),
                        log)
        self.assertEqual(sum(" run job=close-day key=slow.hold phase=end status=ok" in l for l in log), 1, log)
        self.assertTrue(any(l.endswith(' control op=hold-jobs status=refused message="job nope is not in jobs.yaml"')
                            for l in log), log)
        with open(os.path.join(self.paths["state"], "control.json")) as f:
            self.assertEqual(json.load(f)["held_jobs"], [])

    def test_freeze(self):
        s = self.scheduler(tp.schedule_doc([]))
        self.assertEqual(self.op(s, "freeze-releases")["line"], "control op=freeze-releases status=done")
        self.assertTrue(s.live.frozen)
        self.assertEqual(self.op(s, "unfreeze-releases")["exit"], 0)
        self.assertFalse(s.live.frozen)
        self.assertIn("frozen no", self.op(s, "status")["lines"])

    def test_pause_shows_as_idle_minutes_then_resume(self):
        s = self.scheduler(self.stream_doc())
        self.assertEqual(self.op(s, "pause-streams")["line"], "control op=pause-streams status=done streams=all")
        self.assertEqual(self.op(s, "pause-streams", streams=["nope"])["exit"], control.EXIT_USAGE)

        async def go(seconds):
            task = asyncio.ensure_future(s.run_stream(s.schedule.streams[0], []))
            await asyncio.sleep(seconds)
            task.cancel()
            await asyncio.gather(task, *s.calls, return_exceptions=True)
        asyncio.run(go(1.2))
        self.assertEqual(admin("SELECT count(*) FROM orders")[0][0], 0)
        paused = s.stats.totals.get("orders.insert")
        self.assertTrue(paused is None or paused.calls == 0)
        self.assertEqual(self.op(s, "resume-streams", streams=["orders.insert"])["exit"], 0)
        asyncio.run(go(1.2))
        self.assertGreaterEqual(admin("SELECT count(*) FROM orders")[0][0], 10)
        self.assertEqual(s.stats.totals["orders.insert"].errors, 0)

    def test_maintenance_refuse_fails_calls_at_once_and_skips_jobs(self):
        s = self.scheduler(self.stream_doc())
        self.assertEqual(self.op(s, "maintenance-on", mode="refuse")["line"],
                         "control op=maintenance-on status=done mode=refuse")

        async def go():
            task = asyncio.ensure_future(s.run_stream(s.schedule.streams[0], []))
            await asyncio.sleep(1.05)
            skipped = s.fire_job(s.jobs[0], time.time())
            task.cancel()
            await asyncio.gather(task, *s.calls, return_exceptions=True)
            return skipped
        self.assertIsNone(asyncio.run(go()))
        t = s.stats.totals["orders.insert"]
        self.assertGreaterEqual(t.errors, 9)
        self.assertEqual(t.calls, t.errors)
        self.assertEqual(admin("SELECT count(*) FROM orders")[0][0], 0)
        log = tp.read_log(self.paths)
        self.assertTrue(any(l.endswith(' error key=orders.insert sqlstate=- message="application in maintenance"')
                            for l in log), log[-3:])
        self.assertTrue(any(" skip job=close-day " in l and l.endswith(" reason=maintenance") for l in log))
        self.assertEqual(self.op(s, "maintenance-off")["line"], "control op=maintenance-off status=done")
        self.assertEqual(self.op(s, "maintenance-off")["line"], "control op=maintenance-off status=done message=already")

    def test_maintenance_hold_waits_then_none_lost(self):
        s = self.scheduler(self.stream_doc("120/min"))
        self.op(s, "maintenance-on", mode="hold", timeout=30)

        async def go():
            task = asyncio.ensure_future(s.run_stream(s.schedule.streams[0], []))
            await asyncio.sleep(1.6)                 # 2 a second, 4 slots: three or four calls wait
            waiting = len(s.calls)
            rows = await asyncio.to_thread(admin, "SELECT count(*) FROM orders")
            await control.Controller(s).handle({"op": "maintenance-off", "args": {}}, Sent())
            await asyncio.sleep(0.5)
            task.cancel()
            await asyncio.gather(task, *s.calls, return_exceptions=True)
            return waiting, rows[0][0]
        waiting, rows_held = asyncio.run(go())
        self.assertGreaterEqual(waiting, 3)
        self.assertEqual(rows_held, 0)
        t = s.stats.totals["orders.insert"]
        self.assertEqual(t.errors, 0)
        self.assertEqual(admin("SELECT count(*) FROM orders")[0][0], t.calls)
        self.assertGreaterEqual(t.calls, waiting)

    def test_maintenance_hold_times_out(self):
        s = self.scheduler(self.stream_doc("120/min"))
        self.assertEqual(self.op(s, "maintenance-on", mode="hold", timeout=0.5)["line"],
                         "control op=maintenance-on status=done mode=hold timeout=0.5s")

        async def go():
            task = asyncio.ensure_future(s.run_stream(s.schedule.streams[0], []))
            await asyncio.sleep(1.3)
            task.cancel()
            await asyncio.gather(task, *s.calls, return_exceptions=True)
        asyncio.run(go())
        log = tp.read_log(self.paths)
        self.assertTrue(any(l.endswith(' error key=orders.insert sqlstate=- message="application in maintenance '
                                       '(held 0.5s)"') for l in log), log[-3:])
        self.assertEqual(admin("SELECT count(*) FROM orders")[0][0], 0)

    def test_run_job_on_request(self):
        doc = tp.schedule_doc([])
        s = self.scheduler(doc)
        with open(self.paths["jobs"], "w") as f:
            f.write("jobs:\n  - name: batch\n    key: reports.batch\n    connection: app\n    at: \"0 0 1 1 *\"\n"
                    "  - name: close-day\n    key: slow.hold\n    connection: app\n    at: \"30 1 * * *\"\n"
                    "  - name: far\n    key: slow.hold\n    connection: nowhere\n    at: \"30 1 * * *\"\n")
        s.repo, s.jobs = s.load_files()
        self.assertEqual(self.op(s, "run-job", job="batch")["error"],
                         "the scheduler is not running its schedule (idle)")
        s.running = True
        msg = self.op(s, "run-job", job="batch", options={"base": 3})
        self.assertEqual(msg, {"exit": 0, "line": 'control op=run-job status=done job=batch result=ok '
                                                  'options="base=3"'})
        self.assertEqual(admin("SELECT count(*) FROM batches")[0][0], 3)    # base 3, not the key's 2
        self.assertEqual(s.repo.get("reports.batch").options, {"base": 2})
        self.assertEqual(self.op(s, "run-job", job="close-day", options={"x": 1})["exit"], control.EXIT_USAGE)
        self.assertEqual(self.op(s, "run-job", job="nope")["exit"], control.EXIT_USAGE)
        self.assertEqual(self.op(s, "run-job", job="batch", on={"other": "db"})["exit"], control.EXIT_USAGE)
        msg = self.op(s, "run-job", job="far")
        self.assertEqual((msg["exit"], msg["error"]), (1, "job far: the run ended in skipped"))
        s.live.held.add("close-day")
        s.live.maintenance = "refuse"                  # neither stops a run on request

        async def twice():
            sent = Sent()
            first = asyncio.ensure_future(control.Controller(s).handle({"op": "run-job", "args": {"job": "close-day"}},
                                                                        sent))
            await asyncio.sleep(0.3)
            second = Sent()
            await control.Controller(s).handle({"op": "run-job", "args": {"job": "close-day"}}, second)
            await first
            return sent.msgs, second.msgs
        first, second = asyncio.run(twice())
        self.assertEqual(first[0], {"ack": True})
        self.assertEqual(first[-1]["exit"], 0)
        self.assertEqual(second[-1], {"exit": 1, "error": "job close-day is already running"})
        log = tp.read_log(self.paths)
        self.assertTrue(any(l.endswith(" run job=close-day key=slow.hold phase=start trigger=request") for l in log))
        self.assertTrue(any(" run job=close-day key=slow.hold phase=end status=ok rows=1 ms=" in l
                            and l.endswith(" trigger=request") for l in log), log)
        self.assertEqual(s.stats.job_runs[("slow.hold", "close-day")], 1)


class TestRelease(ControlBase):
    """deploy-release: the wrapper's files, the program's reload, the
    previous files back on a refusal (panel-interfaces.md 6.2, 5.2)."""

    NEW_QUERIES = tp.QUERIES + "  reports.new:\n    builder: builders/batch.py:build\n    options: {base: 1}\n"
    NEW_JOBS = "jobs:\n  - name: nightly\n    key: reports.new\n    connection: app\n    at: \"0 2 * * *\"\n"

    def setUp(self):
        super().setUp()
        self.releases = os.path.join(self.root, "releases")
        r2 = os.path.join(self.releases, "r2")
        os.makedirs(os.path.join(r2, "builders"))
        with open(os.path.join(r2, "queries.yaml"), "w") as f:
            f.write(self.NEW_QUERIES)
        with open(os.path.join(r2, "builders", "batch.py"), "w") as f:
            f.write(tp.BUILDER)
        with open(os.path.join(r2, "jobs.yaml"), "w") as f:
            f.write(self.NEW_JOBS)
        bad = os.path.join(self.releases, "nokeys")             # loads, but lacks the stream's key
        os.makedirs(bad)
        with open(os.path.join(bad, "queries.yaml"), "w") as f:
            f.write("queries:\n  slow.hold:\n    sql: SELECT 1\n")

    def deploy(self, s, release, scheduled=False, problems=()):
        def send(path, req):
            sent = Sent()
            asyncio.run(control.Controller(s).handle(req, sent))
            return sent.msgs[-1]
        return control.deploy("unused", {"release": release, "scheduled": scheduled}, self.paths,
                              releases=self.releases, checks=lambda cfg: list(problems), restore=lambda cfg: None,
                              send=send)

    def files(self):
        repo = self.paths["repository"]
        with open(os.path.join(repo, "queries.yaml")) as f, open(self.paths["jobs"]) as g:
            return f.read(), g.read(), sorted(os.listdir(os.path.join(repo, "builders")))

    def test_deploy_reloads_the_release_without_a_restart(self):
        s = self.scheduler(self.stream_doc())
        before = self.files()
        outside = os.path.join(self.root, "outside.txt")
        with open(outside, "w") as f:
            f.write("not the repository's\n")
        os.symlink(outside, os.path.join(self.paths["repository"], "builders", "planted.py"))
        msg = self.deploy(s, "r2")
        self.assertEqual(msg, {"exit": 0, "line": "control op=deploy-release status=done release=r2"})
        self.assertEqual(self.files(), (self.NEW_QUERIES, self.NEW_JOBS, ["batch.py"]))
        self.assertEqual([j.name for j in s.jobs], ["nightly"])
        self.assertIn("reports.new", s.repo)
        self.assertEqual(s.live.release, "r2")
        with open(outside) as f:
            self.assertEqual(f.read(), "not the repository's\n")          # the link was removed, never followed
        self.assertEqual(self.deploy(s, "r2")["line"], "control op=deploy-release status=done release=r2 "
                                                       "message=already")
        self.assertNotEqual(before, self.files())
        log = tp.read_log(self.paths)
        self.assertEqual(sum(" reload status=ok " in l for l in log), 2, log)

    def test_a_refused_release_puts_the_previous_files_back(self):
        s = self.scheduler(self.stream_doc())
        before = self.files()
        msg = self.deploy(s, "r2", problems=["queries.yaml: reports.new: builder does not import"])
        self.assertEqual(msg["exit"], control.EXIT_REFUSED)
        self.assertEqual(msg["error"], "release r2: refused by the reload's checks; the previous files are back: "
                                       "queries.yaml: reports.new: builder does not import")
        self.assertEqual(self.files(), before)
        msg = self.deploy(s, "nokeys")                               # the program's reload refuses it
        self.assertEqual(msg["exit"], control.EXIT_REFUSED)
        self.assertEqual(self.files(), before)
        self.assertIsNone(s.live.release)
        self.assertEqual([j.name for j in s.jobs], ["close-day"])
        with self.assertRaises(control.Usage):
            self.deploy(s, "none")
        log = tp.read_log(self.paths)
        self.assertTrue(any(" reload status=refused " in l for l in log), log)
        self.assertTrue(any(l.endswith(' control op=deploy-release status=refused message="release nokeys: refused by '
                                       'the reload; the previous files are put back"') for l in log), log)

    def test_a_scheduled_release_waits_for_the_unfreeze(self):
        s = self.scheduler(self.stream_doc())
        before = self.files()
        self.op(s, "freeze-releases")
        msg = self.deploy(s, "r2", scheduled=True)
        self.assertEqual((msg["exit"], msg["error"]), (1, "release r2: the node's releases are frozen"))
        self.assertEqual(self.files(), before)
        self.assertEqual(self.deploy(s, "r2")["exit"], 0)          # a press's deploy is not frozen
        self.op(s, "unfreeze-releases")
        self.assertEqual(self.deploy(s, "r2", scheduled=True)["line"],
                         "control op=deploy-release status=done release=r2 scheduled=yes message=already")


class TestRepoint(ControlBase):
    def test_repoint_moves_new_sessions_and_back(self):
        s = self.scheduler(self.stream_doc())
        stream = s.schedule.streams[0]

        async def go():
            """One stream, never restarted: its open pool is repointed under it."""
            def rows():
                return asyncio.to_thread(lambda: admin("SELECT count(*) FROM orders")[0][0])
            task = asyncio.ensure_future(s.run_stream(stream, []))
            await asyncio.sleep(0.8)
            before = (await rows(), s.stats.totals["orders.insert"].errors)
            sent = Sent()
            await control.Controller(s).handle({"op": "repoint", "args": {"connection": "app",
                                                                          "node": "no-such-node.invalid"}}, sent)
            await asyncio.sleep(0.8)
            moved = (await rows(), s.stats.totals["orders.insert"].errors)
            await control.Controller(s).handle({"op": "repoint", "args": {"connection": "app", "node": tp.HOST}},
                                               Sent())
            await asyncio.sleep(0.8)
            back = await rows()
            task.cancel()
            await asyncio.gather(task, *s.calls, return_exceptions=True)
            return before, sent.msgs[-1], moved, back

        before, msg, moved, back = asyncio.run(go())
        self.assertGreaterEqual(before[0], 4)
        self.assertEqual(before[1], 0)
        self.assertEqual(msg["line"], "control op=repoint status=done connection=app node=no-such-node.invalid")
        self.assertLessEqual(moved[0] - before[0], 4)                  # at most the calls already in flight
        self.assertGreater(moved[1], 0)                                 # new sessions went to the new node
        self.assertGreater(back, moved[0])
        self.assertEqual(s.live.repointed, {})
        self.assertEqual(s.schedule.connections["app"].port, tp.PORT)
        self.assertEqual(self.op(s, "repoint", connection="nope", node="db")["exit"], control.EXIT_USAGE)
        self.assertEqual(self.op(s, "repoint", connection="app", node="db-2")["exit"], 0)
        self.assertIn("repointed app=db-2", self.op(s, "status")["lines"])

    def test_a_saved_repoint_applies_at_start(self):
        s = self.scheduler(self.stream_doc())
        self.op(s, "repoint", connection="nowhere", node="db-9")
        t = self.scheduler(self.stream_doc())
        self.assertEqual(t.schedule.connections["nowhere"].host, "db-9")
        self.assertEqual(t.origin_hosts["nowhere"], tp.HOST)


class TestControlSocket(tp.ProgramRun):
    """The program's socket, as the wrapper reaches it: the operations on a
    running program, its live state kept across a reload and a restart."""

    def test_the_socket_and_a_restart(self):
        doc = tp.schedule_doc([{"key": "orders.insert", "connection": "app", "rate": "120/min", "arrivals": "even"}])
        self.write_marker()
        p = self.start(doc)
        cfg = {"status": self.paths["status"]}
        path = control.socket_path(cfg)
        try:
            self.assertTrue(self.wait_for(lambda: self.status()[:1] == ["running"]), self.status())
            self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)
            msg = control.request(path, {"op": "hold-jobs", "args": {"jobs": ["close-day"]}})
            self.assertEqual(msg["exit"], 0)
            msg = control.request(path, {"op": "maintenance-on", "args": {"mode": "refuse"}})
            self.assertEqual(msg["line"], "control op=maintenance-on status=done mode=refuse")
            time.sleep(1.5)
            msg = control.request(path, {"op": "run-job", "args": {"job": "close-day"}})
            self.assertEqual(msg["exit"], 0, msg)
            if os.geteuid() == 0:
                self.assertEqual(control.main(["maintenance-off"], cfg), 0)
                self.assertEqual(control.main(["run-job", "nope"], cfg), control.EXIT_USAGE)
            else:
                control.request(path, {"op": "maintenance-off", "args": {}})
            os.kill(p.pid, 1)                                       # SIGHUP: a reload keeps the state
            time.sleep(1.0)
            lines = control.request(path, {"op": "status", "args": {}})["lines"]
            self.assertIn("held-jobs close-day", lines)
            self.assertIn("program running", lines)
        finally:
            code, out = self.stop(p)
        self.assertEqual(code, 0, out)
        with self.assertRaises(control.NotRunning):
            control.request(path, {"op": "status", "args": {}})
        os.unlink(self.paths["status"])            # as the run script does before every start
        p = self.start(doc)
        try:
            self.assertTrue(self.wait_for(lambda: self.status()[:1] == ["running"]), self.status())
            lines = control.request(path, {"op": "status", "args": {}})["lines"]
            self.assertEqual(lines[:4], ["program running", "held-jobs close-day", "paused-streams -",
                                         "maintenance off"])
        finally:
            self.stop(p)
        log = tp.read_log(self.paths)
        errors = [l for l in log if 'message="application in maintenance"' in l]
        self.assertGreaterEqual(len(errors), 2, log)
        self.assertTrue(any(" run job=close-day key=slow.hold phase=end status=ok" in l and l.endswith("trigger=request")
                            for l in log), log)
        self.assertEqual(sum(" state state=running " in l for l in log), 2)


if __name__ == "__main__":
    sys.exit(unittest.main())
