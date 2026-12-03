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

    def test_usage_errors(self):
        for argv in ([], ["restart"], ["run-job"], ["run-job", "x", "--on"], ["run-job", "x", "--on", "app"],
                     ["run-job", "x", "Bad=1"], ["hold-jobs"], ["maintenance-on"], ["maintenance-on", "drop"],
                     ["maintenance-on", "refuse", "timeout=3"], ["maintenance-off", "now"], ["status", "x"],
                     ["hold-jobs", "../x"]):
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
