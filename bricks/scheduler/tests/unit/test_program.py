"""The scheduler program against the throwaway PostgreSQL: streams, jobs
(skipped while running, or when the connection is refused), builders,
transformer scripts, the program itself idle and running (standard input,
status, log, summaries, metrics, SIGHUP, a kill and a resume). Real time
throughout: the tests wait, they never move a clock; a script job runs
only at its time, which a test moves by editing jobs.yaml and reloading,
as a player would."""

import asyncio
import calendar
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

import yaml

from pgtest import (DB, DST_DB, DST_PASSWORD, DST_ROLE, HOST, PASSWORD, PORT, ROLE, SRC_PASSWORD, SRC_ROLE,
                    admin, needs_pg)

QUERIES = """\
queries:
  orders.insert:
    sql: INSERT INTO orders (order_no, amount, at) VALUES (%(order_no)s, %(amount)s, %(at)s)
    params:
      order_no: {sequence: [1, 1]}
      amount: {decimal: [5, 500, 2]}
      at: {now: utc}
  orders.insert-v2:
    sql: INSERT INTO orders (order_no, amount, at, v2) VALUES (%(order_no)s, %(amount)s, %(at)s, true)
    params:
      order_no: {sequence: [1000000, 1]}
      amount: {int: [1, 9]}
      at: {now: utc}
  slow.hold:
    transaction: {isolation: read committed, hold: 2s}
    steps:
      - sql: SELECT count(*) FROM orders
  reports.batch:
    builder: builders/batch.py:build
    options: {base: 2}
  reports.broken:
    builder: builders/batch.py:broken
"""

BUILDER = """\
def build(intensity, options, rng=None):
    n = int(options["base"] * intensity)
    return [("INSERT INTO batches (n) VALUES (%(n)s)", {"n": i}) for i in range(n)], True

def broken(intensity, options):
    raise ValueError("no data for this month")
"""


SCRIPT_KEYS = """\
  rollup.hourly:
    script: scripts/rollup.py:hourly
    options: {after: 1}
  rollup.broken:
    script: scripts/rollup.py:broken
  rollup.denied:
    script: scripts/rollup.py:denied
  rollup.slow:
    script: scripts/rollup.py:slow
    options: {seconds: 65}
"""

SCRIPT = """\
import time


def hourly(conns, options, log):
    src, dst = conns["source"], conns["target"]
    with src.cursor() as cur:
        cur.execute("SELECT current_user, id, amount FROM src_orders WHERE id > %s ORDER BY id", (options["after"],))
        rows = cur.fetchall()
    src.commit()
    with dst.cursor() as cur:
        cur.execute("SELECT current_user")
        dst_role = cur.fetchone()[0]
        for src_role, i, amount in rows:
            cur.execute("INSERT INTO moved (id, amount, src_role, dst_role) VALUES (%s, %s, %s, %s)",
                        (i, amount, src_role, dst_role))
    dst.commit()
    with dst.cursor() as cur:   # never committed: rolled back when the runner closes the connection
        cur.execute("INSERT INTO moved (id, amount, src_role, dst_role) VALUES (-1, 0, 'x', 'x')")
    log(f"moved {len(rows)} rows as {rows[0][0]} to {dst_role}, autocommit={src.autocommit}")
    return len(rows)


def broken(conns, options, log):
    log("starting")
    raise ValueError("no watermark")


def denied(conns, options, log):
    with conns["source"].cursor() as cur:
        cur.execute("SELECT * FROM src_secret")
    return 0


def slow(conns, options, log):
    time.sleep(options["seconds"])
    return 0
"""


def make_cfg(root, port=19120):
    paths = {
        "log": os.path.join(root, "log", "scheduler.log"),
        "status": os.path.join(root, "run", "status"),
        "loaded": os.path.join(root, "run", "loaded"),
        "marker": os.path.join(root, "state", "load-started"),
        "state": os.path.join(root, "lib"),
        "repository": os.path.join(root, "repository"),
        "jobs": os.path.join(root, "jobs", "jobs.yaml"),
        "schedule_seed": os.path.join(root, "seed", "schedule.yaml"),
        "metrics": {"listen": "127.0.0.1", "port": port, "path": "/metrics"},
    }
    for d in ("log", "run", "state", "lib", "repository/builders", "jobs", "seed"):
        os.makedirs(os.path.join(root, d), exist_ok=True)
    with open(os.path.join(root, "repository", "queries.yaml"), "w") as f:
        f.write(QUERIES)
    with open(os.path.join(root, "repository", "builders", "batch.py"), "w") as f:
        f.write(BUILDER)
    with open(paths["jobs"], "w") as f:
        f.write("jobs:\n  - name: close-day\n    key: slow.hold\n    connection: app\n    at: \"30 1 * * *\"\n")
    cfg_file = os.path.join(root, "scheduler.yaml")
    with open(cfg_file, "w") as f:
        yaml.safe_dump(paths, f)
    return paths, cfg_file


def schedule_doc(streams, timeline=(), port=PORT):
    return {
        "seed": 4815162342,
        "intensity": 1.0,
        "connections": {
            "app": {"driver": "sql/postgresql", "target": f"{HOST}:{port}/{DB}", "role": ROLE, "pool": {"size": 2}},
            "nowhere": {"driver": "sql/postgresql", "target": f"{HOST}:1/{DB}", "role": ROLE, "pool": {"size": 1}},
        },
        "streams": list(streams),
        "shapes": {"flat": {"utc": {d: [1.0] * 24 for d in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")}}},
        "timeline": list(timeline),
    }


def stdin_for(doc, password=PASSWORD):
    return f"gm-scheduler-input 1\npassword {ROLE} {password}\nschedule\n" + yaml.safe_dump(doc)


def read_log(paths):
    try:
        with open(paths["log"]) as f:
            return f.read().splitlines()
    except FileNotFoundError:
        return []


@needs_pg
class ProgramBase(unittest.TestCase):
    def setUp(self):
        admin("DROP TABLE IF EXISTS orders, batches")
        admin("CREATE TABLE orders (order_no bigint PRIMARY KEY, amount numeric, at timestamptz, v2 bool)")
        admin("CREATE TABLE batches (n int)")
        admin("GRANT ALL ON orders, batches TO shop_app")
        self.root = tempfile.mkdtemp(prefix="gm-scheduler-test-")
        self.paths, self.cfg_file = make_cfg(self.root)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def scheduler(self, doc, stdin=None):
        from gm_scheduler.runner import Scheduler, load_config
        from gm_scheduler.schedule import read_schedule
        from gm_scheduler.textlog import Log
        schedule, passwords, credentials = read_schedule(stdin if stdin is not None else stdin_for(doc))
        s = Scheduler(load_config(self.cfg_file), schedule, passwords, Log(self.paths["log"]), "unit-host",
                      credentials)
        s.repo, s.jobs = s.load_files()
        s.started = time.time()
        self.addCleanup(s.log.close)
        self.addCleanup(lambda: asyncio.run(s.close_pools()))
        return s


class TestTasks(ProgramBase):
    def test_a_stream_calls_at_its_rate_with_its_key(self):
        doc = schedule_doc([{"key": "orders.insert", "connection": "app", "rate": "600/min", "arrivals": "even",
                             "shape": "flat", "concurrency": 2}])
        s = self.scheduler(doc)

        async def go():
            task = asyncio.ensure_future(s.run_stream(s.schedule.streams[0], []))
            await asyncio.sleep(3.05)
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            await asyncio.gather(*s.calls, return_exceptions=True)
        asyncio.run(go())
        n = admin("SELECT count(*), count(DISTINCT order_no), min(order_no) FROM orders")[0]
        self.assertTrue(28 <= n[0] <= 31, n)        # 10 a second, even
        self.assertEqual(n[0], n[1])
        self.assertEqual(n[2], 1)
        self.assertEqual(s.stats.totals["orders.insert"].calls, n[0])

    def test_a_timeline_change_switches_the_key_at_its_moment(self):
        from gm_scheduler.schedule import TimelineChange
        doc = schedule_doc([{"key": "orders.insert", "connection": "app", "rate": "600/min", "arrivals": "even"}])
        s = self.scheduler(doc)
        stream = s.schedule.streams[0]
        change = TimelineChange(time.time() + 1.5, stream, {"key": "orders.insert-v2"})

        async def go():
            task = asyncio.ensure_future(s.run_stream(stream, [change]))
            await asyncio.sleep(3.0)
            task.cancel()
            await asyncio.gather(task, *s.calls, return_exceptions=True)
        asyncio.run(go())
        before, after = admin("SELECT count(*) FILTER (WHERE v2 IS NULL), count(*) FILTER (WHERE v2) FROM orders")[0]
        self.assertTrue(before >= 12 and after >= 12, (before, after))
        self.assertEqual(stream.key, "orders.insert-v2")

    def test_concurrency_and_pool_size_bound_the_sessions(self):
        doc = schedule_doc([{"key": "slow.hold", "connection": "app", "rate": "600/min", "arrivals": "even",
                             "concurrency": 3}])
        doc["connections"]["app"]["pool"] = {"size": 1}
        s = self.scheduler(doc)

        async def go():
            task = asyncio.ensure_future(s.run_stream(s.schedule.streams[0], []))
            await asyncio.sleep(1.5)
            n = await asyncio.to_thread(admin, "SELECT count(*) FROM pg_stat_activity "
                                               "WHERE application_name = 'unit-host'")
            task.cancel()
            for c in list(s.calls):
                c.cancel()
            await asyncio.gather(task, *s.calls, return_exceptions=True)
            return n[0][0]
        self.assertEqual(asyncio.run(go()), 1)

    def test_a_job_is_skipped_while_its_previous_run_goes(self):
        s = self.scheduler(schedule_doc([]))
        job = s.jobs[0]

        async def go():
            first = s.fire_job(job, time.time())
            await asyncio.sleep(0.5)
            second = s.fire_job(job, time.time())
            await first
            third = s.fire_job(job, time.time())
            await third
            return second
        self.assertIsNone(asyncio.run(go()))
        log = read_log(self.paths)
        self.assertEqual(sum(" skip job=close-day key=slow.hold " in l and l.endswith("reason=still-running")
                             for l in log), 1, log)
        starts = [l for l in log if " run job=close-day key=slow.hold phase=start" in l]
        ends = [l for l in log if " run job=close-day key=slow.hold phase=end status=ok rows=1 ms=" in l]
        self.assertEqual((len(starts), len(ends)), (2, 2), log)
        self.assertEqual(s.stats.job_skips[("slow.hold", "close-day", "still-running")], 1)

    def test_a_job_is_skipped_when_its_connection_is_refused(self):
        from gm_scheduler.jobs import parse_jobs
        s = self.scheduler(schedule_doc([]))
        job = parse_jobs({"jobs": [{"name": "far", "key": "slow.hold", "connection": "nowhere",
                                    "at": "0 0 * * *"}]})[0]
        asyncio.run(s.job_run(job, time.time()))
        log = read_log(self.paths)
        self.assertTrue(any(" error key=slow.hold job=far sqlstate=08" in l for l in log), log)
        self.assertTrue(any(" skip job=far key=slow.hold " in l and l.endswith("reason=connection-refused")
                            for l in log), log)
        self.assertFalse(any(" run job=far" in l for l in log))

    def test_builders_are_called_with_the_intensity_and_options(self):
        doc = schedule_doc([])
        doc["intensity"] = 3.0
        s = self.scheduler(doc)
        from gm_scheduler.jobs import parse_jobs
        job = parse_jobs({"jobs": [{"name": "b", "key": "reports.batch", "connection": "app", "at": "0 0 * * *"}]})[0]
        bad = parse_jobs({"jobs": [{"name": "c", "key": "reports.broken", "connection": "app",
                                    "at": "0 0 * * *"}]})[0]
        asyncio.run(s.job_run(job, time.time()))
        asyncio.run(s.job_run(bad, time.time()))
        self.assertEqual(admin("SELECT count(*) FROM batches")[0][0], 6)
        log = read_log(self.paths)
        self.assertTrue(any("run job=b key=reports.batch phase=end status=ok rows=6" in l for l in log), log)
        self.assertTrue(any('error key=reports.broken job=c sqlstate=- message="builder: ValueError: no data for '
                            'this month"' in l for l in log), log)


class ProgramRun(ProgramBase):
    """The program as a process: start, status, metrics, stop."""

    def start(self, doc, stdin=None):
        p = subprocess.Popen([sys.executable, "-I", "-m", "gm_scheduler", "run", "--config", self.cfg_file],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        p.stdin.write((stdin if stdin is not None else stdin_for(doc)).encode())
        p.stdin.close()
        p.stdin = None
        return p

    def wait_for(self, predicate, timeout=20.0):
        end = time.time() + timeout
        while time.time() < end:
            if predicate():
                return True
            time.sleep(0.2)
        return False

    def status(self):
        try:
            with open(self.paths["status"]) as f:
                return f.read().split()
        except FileNotFoundError:
            return []

    def metrics(self):
        with urllib.request.urlopen("http://127.0.0.1:19120/metrics", timeout=5) as r:
            return r.read().decode()

    def stop(self, p):
        if p.poll() is None:
            p.send_signal(signal.SIGTERM)
        return self.finish(p)

    def finish(self, p):
        """Waits for the program to exit on its own; (exit code, its output)."""
        out = p.communicate(timeout=20)[0].decode()
        return p.returncode, out

    def write_marker(self):
        with open(self.paths["marker"], "w") as f:
            f.write(time.strftime("%Y-%m-%dT%H:%M:%SZ\n", time.gmtime()))


class TestProgram(ProgramRun):
    def test_idle_without_the_marker_and_sighup_reloads(self):
        doc = schedule_doc([{"key": "orders.insert", "connection": "app", "rate": "600/min", "arrivals": "even"}])
        p = self.start(doc)
        try:
            self.assertTrue(self.wait_for(lambda: self.status()[:1] == ["idle"]), self.status())
            self.assertIn("scheduler_running 0\n", self.metrics())
            time.sleep(1.5)
            self.assertEqual(admin("SELECT count(*) FROM orders")[0][0], 0)
            with open(self.paths["jobs"], "a") as f:
                f.write("  - name: extra\n    key: orders.insert\n    connection: app\n    at: \"*/5 * * * *\"\n")
            p.send_signal(signal.SIGHUP)
            self.assertTrue(self.wait_for(lambda: any(" reload status=ok keys=5 jobs=2" in l
                                                      for l in read_log(self.paths))))
            with open(self.paths["loaded"]) as f:
                loaded = f.read()
            self.assertIn("generation=2\n", loaded)
            self.assertRegex(loaded, r"job extra next=\d{4}-\d\d-\d\dT\d\d:\d[05]:00Z")
            self.assertIn("\ncron close-day UTC 30 1 * * *\ncron extra UTC */5 * * * *\n", loaded)
            with open(self.paths["jobs"], "a") as f:
                f.write("  - name: bad\n    key: no.such.key\n    connection: app\n    at: \"0 1 * * *\"\n")
            p.send_signal(signal.SIGHUP)
            self.assertTrue(self.wait_for(lambda: any(
                ' reload status=refused message="jobs.yaml: job bad: key no.such.key is not in queries.yaml"' in l
                for l in read_log(self.paths))), read_log(self.paths))
        finally:
            code, out = self.stop(p)
        self.assertEqual(code, 0, out)
        log = read_log(self.paths)
        self.assertTrue(log[0].endswith(" state state=idle"), log)
        self.assertTrue(log[-1].endswith(" state state=stopping"), log)

    def test_running_summaries_metrics_and_a_resume_without_replay(self):
        now = time.time()
        doc = schedule_doc(
            [{"key": "orders.insert", "connection": "app", "rate": "240/min", "arrivals": "poisson",
              "shape": "flat", "concurrency": 2},
             {"key": "slow.hold", "connection": "app", "rate": "2/h", "arrivals": "even"}],
            timeline=[{"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - 60)), "stream": "orders.insert",
                       "set": {"key": "orders.insert-v2"}}])
        self.write_marker()
        p = self.start(doc)
        try:
            self.assertTrue(self.wait_for(lambda: self.status()[:1] == ["running"]), self.status())
            # the next minute boundary, then its summary within ten seconds
            boundary = (int(time.time()) // 60 + 1) * 60
            minute = time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime(boundary - 60))
            self.assertTrue(self.wait_for(lambda: any(f" summary minute={minute} " in l for l in read_log(self.paths)),
                                          timeout=boundary - time.time() + 10), read_log(self.paths))
            log = read_log(self.paths)
            summary = [l for l in log if f" summary minute={minute} " in l][0]
            self.assertLessEqual(calendar.timegm(time.strptime(summary[:20], "%Y-%m-%dT%H:%M:%SZ")) - boundary, 10)
            keys = [l for l in log if f" key minute={minute} " in l]
            self.assertEqual([l.split(" key=")[1].split()[0] for l in keys], ["orders.insert-v2", "slow.hold"])
            self.assertRegex(keys[0], r"calls=[1-9][0-9]* errors=0 p50_ms=[0-9.]+ p95_ms=[0-9.]+ p99_ms=[0-9.]+ "
                                      r"error_seconds=0$")
            self.assertRegex(keys[1], r"key=slow.hold calls=0 errors=0 p50_ms=- p95_ms=- p99_ms=- error_seconds=0$")
            m = self.metrics()
            self.assertIn("scheduler_running 1\n", m)
            self.assertRegex(m, r'scheduler_calls_total\{key="orders.insert-v2"\} [1-9]')
            self.assertIn('scheduler_calls_total{key="orders.insert"} 0\n', m)
            self.assertEqual(admin("SELECT count(*) FROM orders WHERE v2 IS NULL")[0][0], 0)
            self.assertFalse(any(" rate=" in l or "flat" in l for l in log))
            # killed: comes back running, the sequence goes on without reusing a value
            p.kill()
            p.communicate()
            before = admin("SELECT count(*), max(order_no) FROM orders")[0]
            p = self.start(doc)
            self.assertTrue(self.wait_for(lambda: sum(" state state=running" in l for l in read_log(self.paths)) == 2))
            self.assertTrue(self.wait_for(lambda: admin("SELECT count(*) FROM orders")[0][0] > before[0] + 5))
            after = admin("SELECT min(order_no) FROM orders WHERE order_no > %s", (before[1],))[0][0]
            self.assertEqual(after, 1000000 + 1000)      # the next block of the sequence
            self.assertFalse(any(" run job=" in l for l in read_log(self.paths)))
        finally:
            code, out = self.stop(p)
        self.assertEqual(code, 0, out)
        self.assertNotIn("Traceback", out)

    def test_refusals_at_start(self):
        with open(os.path.join(self.paths["repository"], "queries.yaml"), "a") as f:
            f.write("  broken: {sql: ''}\n")
        p = self.start(schedule_doc([]))
        code, out = self.finish(p)
        self.assertEqual(code, 3, out)
        self.assertTrue(read_log(self.paths)[-1].endswith(' fatal message="not started: queries.yaml: broken.sql: '
                                                          'sql is a non-empty string"'), read_log(self.paths))
        with open(os.path.join(self.paths["repository"], "queries.yaml"), "w") as f:
            f.write(QUERIES)
        doc = schedule_doc([{"key": "orders.insert", "connection": "app", "rate": "secret-7/min", "arrivals": "even"}])
        p = self.start(doc)
        code, out = self.finish(p)
        self.assertEqual(code, 2, out)
        self.assertIn("streams[0].rate", out)
        self.assertNotIn("secret", "\n".join(read_log(self.paths)))
        p = self.start(None, stdin="seed: 1\n")
        self.assertEqual(self.finish(p)[0], 2)
        # a stream naming a script key, and a script key's job with connection:, refused at start
        with open(os.path.join(self.paths["repository"], "queries.yaml"), "a") as f:
            f.write(SCRIPT_KEYS)
        os.makedirs(os.path.join(self.paths["repository"], "scripts"))
        with open(os.path.join(self.paths["repository"], "scripts", "rollup.py"), "w") as f:
            f.write(SCRIPT)
        p = self.start(schedule_doc([{"key": "rollup.hourly", "connection": "app", "rate": "1/min",
                                      "arrivals": "even"}]))
        code, out = self.finish(p)
        self.assertEqual(code, 3, out)
        self.assertIn("queries.yaml: key rollup.hourly is named by the schedule but is a script: "
                      "a script runs only as a job", read_log(self.paths)[-1])
        with open(self.paths["jobs"], "w") as f:
            f.write("jobs:\n  - {name: r, key: rollup.hourly, connection: app, at: '0 1 * * *'}\n")
        code, out = self.finish(self.start(schedule_doc([])))
        self.assertEqual(code, 3, out)
        self.assertIn("jobs.yaml: job r: key rollup.hourly is a script: name its connections with connections:",
                      read_log(self.paths)[-1])


@needs_pg
class TestChecks(ProgramBase):
    def check(self, command):
        return subprocess.run([sys.executable, "-I", "-m", "gm_scheduler", command, "--config", self.cfg_file],
                              capture_output=True, text=True)

    def test_check_and_check_keys(self):
        with open(self.paths["schedule_seed"], "w") as f:
            yaml.safe_dump(schedule_doc([{"key": "orders.insert", "connection": "app", "rate": "1/min",
                                          "arrivals": "even"}]), f)
        self.assertEqual(self.check("check").returncode, 0)
        self.assertEqual(self.check("check-keys").returncode, 0)
        q = os.path.join(self.paths["repository"], "queries.yaml")
        with open(q, "w") as f:
            f.write(QUERIES.replace("orders.insert:", "orders.renamed:"))
        r = self.check("check-keys")
        self.assertEqual((r.returncode, r.stdout),
                         (1, "queries.yaml: key orders.insert is named by the schedule but is missing\n"))
        with open(self.paths["jobs"], "w") as f:
            f.write("jobs:\n  - {name: j, key: slow.hold, connection: elsewhere, at: '0 1 * * *'}\n")
        r = self.check("check-keys")
        self.assertIn("jobs.yaml: job j: connection elsewhere is not one of the schedule's\n", r.stdout)
        self.assertEqual(self.check("check").returncode, 0)
        with open(self.paths["jobs"], "w") as f:
            f.write("jobs:\n  - {name: j, key: nope, connection: app, at: '0 1 * * *'}\n")
        r = self.check("check")
        self.assertEqual((r.returncode, r.stdout), (1, "jobs.yaml: job j: key nope is not in queries.yaml\n"))

    def test_pending(self):
        os.makedirs(os.path.join(self.paths["repository"], "scripts"))
        script = os.path.join(self.paths["repository"], "scripts", "rollup.py")
        with open(script, "w") as f:
            f.write(SCRIPT)
        s = self.scheduler(schedule_doc([]))
        s.write_loaded()
        with open(self.paths["loaded"]) as f:
            self.assertRegex(f.read(), r"\nfile [0-9a-f]{64} " + script + "\n")
        self.assertEqual(self.check("pending").returncode, 0)
        with open(self.paths["jobs"], "a") as f:
            f.write("# moved\n")
        with open(script, "a") as f:
            f.write("# fixed\n")
        r = self.check("pending")
        self.assertEqual(r.returncode, 1)
        self.assertIn("jobs.yaml changed since the program loaded its files", r.stdout)
        self.assertIn("scripts/rollup.py changed since the program loaded its files", r.stdout)

    def test_check_and_check_keys_on_script_keys(self):
        with open(os.path.join(self.paths["repository"], "queries.yaml"), "a") as f:
            f.write(SCRIPT_KEYS)
        os.makedirs(os.path.join(self.paths["repository"], "scripts"))
        with open(os.path.join(self.paths["repository"], "scripts", "rollup.py"), "w") as f:
            f.write(SCRIPT)
        doc = schedule_doc([{"key": "orders.insert", "connection": "app", "rate": "1/min", "arrivals": "even"}])
        with open(self.paths["schedule_seed"], "w") as f:
            yaml.safe_dump(doc, f)
        with open(self.paths["jobs"], "w") as f:
            f.write("jobs:\n  - {name: r, key: rollup.hourly, connections: {source: app, target: nowhere}, "
                    "at: '5 * * * *'}\n")
        self.assertEqual((self.check("check").returncode, self.check("check-keys").returncode), (0, 0))
        with open(self.paths["jobs"], "w") as f:
            f.write("jobs:\n  - {name: r, key: rollup.hourly, connection: app, at: '5 * * * *'}\n"
                    "  - {name: q, key: slow.hold, connections: {source: app}, at: '5 * * * *'}\n")
        r = self.check("check")
        self.assertEqual((r.returncode, r.stdout), (1,
            "jobs.yaml: job r: key rollup.hourly is a script: name its connections with connections:, not connection:\n"
            "jobs.yaml: job q: key slow.hold is not a script: it takes connection:, not connections:\n"))
        with open(self.paths["jobs"], "w") as f:
            f.write("jobs:\n  - {name: r, key: rollup.hourly, connections: {source: app, target: elsewhere}, "
                    "at: '5 * * * *'}\n")
        doc["timeline"] = [{"at": "2026-10-24T08:00:00Z", "stream": "orders.insert", "set": {"key": "rollup.slow"}}]
        with open(self.paths["schedule_seed"], "w") as f:
            yaml.safe_dump(doc, f)
        r = self.check("check-keys")
        self.assertEqual((r.returncode, r.stdout), (1,
            "queries.yaml: key rollup.slow is named by the schedule but is a script: a script runs only as a job\n"
            "jobs.yaml: job r: connections.target: connection elsewhere is not one of the schedule's\n"))


class TestScripts(ProgramRun):
    """Transformer scripts in the running program, on a node with no
    stream (D219): each job runs at its time, moved by an edit of
    jobs.yaml and a reload."""

    def setUp(self):
        super().setUp()
        admin("DROP TABLE IF EXISTS src_orders, src_secret")
        admin("CREATE TABLE src_orders (id int PRIMARY KEY, amount numeric)")
        admin("INSERT INTO src_orders SELECT i, i * 10 FROM generate_series(1, 4) i")
        admin("CREATE TABLE src_secret (id int)")
        admin(f"GRANT SELECT ON src_orders TO {SRC_ROLE}")
        admin("DROP TABLE IF EXISTS moved", db=DST_DB)
        admin("CREATE TABLE moved (id int, amount numeric, src_role text, dst_role text)", db=DST_DB)
        admin(f"GRANT SELECT, INSERT ON moved TO {DST_ROLE}", db=DST_DB)
        with open(os.path.join(self.paths["repository"], "queries.yaml"), "a") as f:
            f.write(SCRIPT_KEYS)
        os.makedirs(os.path.join(self.paths["repository"], "scripts"))
        with open(os.path.join(self.paths["repository"], "scripts", "rollup.py"), "w") as f:
            f.write(SCRIPT)
        self.write_jobs("0 3 * * *", "0 3 * * *")

    def write_jobs(self, at, slow_at):
        with open(self.paths["jobs"], "w") as f:
            f.write(f"""jobs:
  - {{name: rollup, key: rollup.hourly, connections: {{source: shop, target: reporting}}, at: "{at}"}}
  - {{name: broken, key: rollup.broken, connections: {{source: shop}}, at: "{at}"}}
  - {{name: denied, key: rollup.denied, connections: {{source: shop}}, at: "{at}"}}
  - {{name: far, key: rollup.hourly, connections: {{source: shop, target: nowhere}}, at: "{at}"}}
  - {{name: slow, key: rollup.slow, connections: {{source: shop}}, at: "{slow_at}"}}
""")

    def test_script_jobs_run_at_their_moved_time(self):
        doc = schedule_doc([])
        doc["connections"]["shop"] = {"driver": "sql/postgresql", "target": f"{HOST}:{PORT}/{DB}", "role": SRC_ROLE,
                                      "pool": {"size": 1}}
        doc["connections"]["reporting"] = {"driver": "sql/postgresql", "target": f"{HOST}:{PORT}/{DST_DB}",
                                           "role": DST_ROLE, "pool": {"size": 1}}
        doc["shapes"] = {}
        stdin = (f"gm-scheduler-input 1\npassword {ROLE} {PASSWORD}\npassword {SRC_ROLE} {SRC_PASSWORD}\n"
                 f"password {DST_ROLE} {DST_PASSWORD}\nschedule\n" + yaml.safe_dump(doc))
        self.write_marker()
        p = self.start(None, stdin=stdin)
        try:
            self.assertTrue(self.wait_for(lambda: self.status()[:1] == ["running"]), self.status())
            # moved to the next minute at least 8 s ahead, the slow job to every minute; then reloaded
            m = (int(time.time()) + 8) // 60 * 60 + 60
            at = time.strftime("%-M %-H * * *", time.gmtime(m))
            self.write_jobs(at, "* * * * *")
            p.send_signal(signal.SIGHUP)
            self.assertTrue(self.wait_for(lambda: any(" reload status=ok keys=9 jobs=5" in l
                                                      for l in read_log(self.paths))), read_log(self.paths))
            minute = time.strftime("%Y-%m-%dT%H:%M", time.gmtime(m))
            self.assertTrue(self.wait_for(lambda: sum(" phase=end " in l for l in read_log(self.paths)) >= 3,
                                          timeout=m - time.time() + 20), read_log(self.paths))
            log = read_log(self.paths)
            # rows moved between the two databases, each connection as the schedule's role for it
            starts = [l for l in log if " run job=rollup key=rollup.hourly phase=start" in l]
            self.assertEqual(len(starts), 1, log)
            self.assertTrue(starts[0].startswith(minute), (minute, starts))
            self.assertTrue(any(" run job=rollup key=rollup.hourly phase=end status=ok rows=3 ms=" in l for l in log),
                            log)
            self.assertTrue(any(l.endswith(f" script job=rollup moved 3 rows as {SRC_ROLE} to {DST_ROLE}, "
                                           "autocommit=False") for l in log), log)
            self.assertEqual(admin("SELECT id, src_role, dst_role FROM moved ORDER BY id", db=DST_DB),
                             [(2, SRC_ROLE, DST_ROLE), (3, SRC_ROLE, DST_ROLE), (4, SRC_ROLE, DST_ROLE)])
            # an exception ends its run with status=error; a database error carries its sqlstate
            self.assertTrue(any(l.endswith(" script job=broken starting") for l in log), log)
            self.assertTrue(any(' error key=rollup.broken job=broken sqlstate=- message="script: ValueError: '
                                'no watermark"' in l for l in log), log)
            self.assertTrue(any(" run job=broken key=rollup.broken phase=end status=error error=ValueError ms=" in l
                                for l in log), log)
            self.assertTrue(any(" error key=rollup.denied job=denied sqlstate=42501 message=" in l for l in log), log)
            self.assertTrue(any(" run job=denied key=rollup.denied phase=end status=error sqlstate=42501 ms=" in l
                                for l in log), log)
            # a connection refused: an error and a skip, never a run
            self.assertTrue(any(" error key=rollup.hourly job=far sqlstate=08" in l for l in log), log)
            self.assertTrue(any(" skip job=far key=rollup.hourly " in l and l.endswith("reason=connection-refused")
                                for l in log), log)
            self.assertFalse(any(" run job=far " in l for l in log), log)
            # the slow run goes on past the next minute: that run is skipped, then the first ends
            self.assertTrue(self.wait_for(lambda: any(" run job=slow key=rollup.slow phase=end status=ok rows=0" in l
                                                      for l in read_log(self.paths)),
                                          timeout=m + 75 - time.time()), read_log(self.paths))
            log = read_log(self.paths)
            skip_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(m + 60))
            self.assertTrue(any(f" skip job=slow key=rollup.slow at={skip_at} reason=still-running" in l for l in log),
                            log)
            self.assertEqual(sum(" run job=slow key=rollup.slow phase=start" in l for l in log), 1, log)
            # nothing else stopped: still running, the counters per job
            self.assertEqual(self.status()[:1], ["running"])
            metrics = self.metrics()
            self.assertIn('scheduler_job_runs_total{key="rollup.hourly",job="rollup"} 1\n', metrics)
            self.assertIn('scheduler_job_skips_total{key="rollup.slow",job="slow",reason="still-running"} 1\n',
                          metrics)
            self.assertIn('scheduler_errors_total{key="rollup.broken"} 1\n', metrics)
        finally:
            code, out = self.stop(p)
        self.assertEqual(code, 0, out)
        self.assertNotIn("Traceback", out)
        self.assertNotIn(SRC_PASSWORD, "\n".join(read_log(self.paths)))


class Stub:
    """A stand-in HTTP/1.1 server on 127.0.0.1 (v0.5): records every request
    (method, path, headers, body, the client's port); /fail answers 503 with a
    long body, /missing 404 with none, /slow after 2.5 s, anything else 201
    with a small JSON body. `idle` closes a kept connection idle that long."""

    def __init__(self, idle=None):
        import http.server
        import json
        import threading
        self.requests = []
        stub = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            timeout = idle

            def log_message(self, *args):
                pass

            def answer(self):
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n) if n else b""
                stub.requests.append({"method": self.command, "path": self.path, "headers": dict(self.headers),
                                      "body": body, "peer": self.client_address[1]})
                if self.path.startswith("/slow"):
                    time.sleep(2.5)
                    status, out = 200, b"{}"
                elif self.path.startswith("/fail"):
                    status, out = 503, ("lab closed for maintenance; " * 20).encode()
                elif self.path.startswith("/missing"):
                    status, out = 404, b""
                else:
                    status, out = 201, json.dumps({"accession": len(stub.requests), "path": self.path}).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = answer

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def of(self, prefix):
        return [r for r in self.requests if r["path"].startswith(prefix)]


CALL_KEYS = """\
  lab.order:
    call: POST /orders/%(lab)s
    params:
      lab: {choice: [north]}
      species: {choice: {dog: 3, cat: 1}}
      amount: {decimal: [5, 500, 2]}
      at: {now: utc}
  lab.fail:
    call: POST /fail
  lab.missing:
    call: GET /missing/%(n)s
    params: {n: {int: [1, 9]}, full: true}
  lab.slow:
    call: GET /slow
"""


def http_stdin(doc, credentials=(("interfaces_lab", "t0k3n-lab"),)):
    lines = "".join(f"credential {n} {v}\n" for n, v in credentials)
    return f"gm-scheduler-input 1\npassword {ROLE} {PASSWORD}\n{lines}schedule\n" + yaml.safe_dump(doc)


class TestHttpStreams(ProgramBase):
    """v0.5: streams on HTTP connections (master spec 7.2; capture W1 items 3
    and 4): one request per call, its status and latency counted as a
    statement's, a non-2xx answer, a timeout or no connection an error."""

    def setUp(self):
        super().setUp()
        with open(os.path.join(self.paths["repository"], "queries.yaml"), "a") as f:
            f.write(CALL_KEYS)
        self.stub = Stub()
        self.addCleanup(self.stub.close)

    def doc(self, streams):
        doc = schedule_doc(streams)
        doc["connections"]["lab"] = {"driver": "http", "target": f"127.0.0.1:{self.stub.port}",
                                     "credential": "interfaces_lab", "pool": 1}
        doc["connections"]["slowlab"] = {"driver": "http", "target": f"127.0.0.1:{self.stub.port}", "pool": 1,
                                         "timeout": "1s"}
        doc["connections"]["down"] = {"driver": "http", "target": "127.0.0.1:1", "pool": 1}
        return doc

    def run_streams(self, s, seconds):
        async def go():
            tasks = [asyncio.ensure_future(s.run_stream(st, [])) for st in s.schedule.streams]
            await asyncio.sleep(seconds)
            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            await asyncio.gather(*s.calls, return_exceptions=True)
        asyncio.run(go())

    def test_a_stream_calls_an_http_connection(self):
        import json
        doc = self.doc([{"key": "lab.order", "connection": "lab", "rate": "600/min", "arrivals": "even"},
                        {"key": "lab.fail", "connection": "lab", "rate": "120/min", "arrivals": "even"},
                        {"key": "lab.missing", "connection": "lab", "rate": "120/min", "arrivals": "even"},
                        {"key": "lab.slow", "connection": "slowlab", "rate": "120/min", "arrivals": "even"}])
        s = self.scheduler(doc, stdin=http_stdin(doc))
        self.run_streams(s, 3.05)
        orders = self.stub.of("/orders/")
        self.assertTrue(25 <= len(orders) <= 31, len(orders))      # 10 a second, even
        r = orders[0]
        self.assertEqual((r["method"], r["path"]), ("POST", "/orders/north"))
        h = {k.lower(): v for k, v in r["headers"].items()}
        self.assertEqual(h["host"], f"127.0.0.1:{self.stub.port}")           # the target as written
        self.assertEqual(h["authorization"], "Bearer t0k3n-lab")
        self.assertEqual(h["user-agent"], "unit-host")                       # the caller's hostname
        self.assertEqual(h["content-type"], "application/json")
        body = json.loads(r["body"])
        self.assertEqual(set(body), {"species", "amount", "at"})
        self.assertIn(body["species"], ("dog", "cat"))
        self.assertRegex(body["at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z$")
        t = s.stats.totals
        self.assertEqual((t["lab.order"].calls, t["lab.order"].errors), (len(orders), 0))
        # a non-2xx answer is an error, its status and the answer's first 200 characters logged
        self.assertGreaterEqual(t["lab.fail"].calls, 5)
        self.assertEqual(t["lab.fail"].errors, t["lab.fail"].calls)
        log = read_log(self.paths)
        fail = [l for l in log if " error key=lab.fail status=503 " in l]
        self.assertTrue(fail, log)
        self.assertEqual(fail[0].split(' message="', 1)[1][:-1], ("lab closed for maintenance; " * 20)[:200].strip())
        self.assertTrue(any(l.endswith(' error key=lab.missing status=404 message="404 Not Found"') for l in log), log)
        get = self.stub.of("/missing/")[0]
        self.assertEqual(get["method"], "GET")
        self.assertRegex(get["path"], r"^/missing/[1-9]\?full=true$")
        self.assertEqual(get["body"], b"")
        # kept alive: the one connection of `lab`'s pool in each stream carried all its calls
        self.assertEqual(len({r["peer"] for r in orders}), 1)
        # a timeout is an error: 1 s on slowlab, the stub answering after 2.5 s
        self.assertGreaterEqual(t["lab.slow"].calls, 1)
        self.assertEqual(t["lab.slow"].errors, t["lab.slow"].calls)
        self.assertTrue(any(l.endswith(' error key=lab.slow status=timeout message="no answer within 1s"')
                            for l in log), log)
        self.assertNotIn("t0k3n-lab", "\n".join(log))

    def test_no_connection_is_an_error_and_the_minute_counts_it(self):
        from gm_scheduler.textlog import format_line
        doc = self.doc([{"key": "lab.order", "connection": "down", "rate": "300/min", "arrivals": "even"}])
        s = self.scheduler(doc, stdin=http_stdin(doc))
        self.run_streams(s, 1.05)
        t = s.stats.totals["lab.order"]
        self.assertGreaterEqual(t.calls, 4)
        self.assertEqual(t.errors, t.calls)
        log = read_log(self.paths)
        self.assertTrue(any(" error key=lab.order status=refused message=" in l and "ConnectionRefusedError" in l
                            for l in log), log)
        calls = sum(v.get("lab.order", [0])[0] for v in s.stats.minutes.values())
        self.assertEqual(calls, t.calls)
        lines = []
        for minute in sorted(s.stats.minutes):
            lines += [format_line(0, e, f) for e, f in s.stats.summary(minute)]
        self.assertTrue(any(" key=lab.order calls=" in l and " errors=" in l for l in lines), lines)

    def test_a_kept_connection_the_server_closed_is_opened_again(self):
        self.stub.close()
        self.stub = Stub(idle=0.3)
        self.addCleanup(self.stub.close)
        doc = self.doc([{"key": "lab.order", "connection": "lab", "rate": "120/min", "arrivals": "even"}])
        s = self.scheduler(doc, stdin=http_stdin(doc))
        self.run_streams(s, 3.05)
        t = s.stats.totals["lab.order"]
        self.assertGreaterEqual(t.calls, 5)
        self.assertEqual(t.errors, 0, read_log(self.paths))
        self.assertGreater(len({r["peer"] for r in self.stub.requests}), 1)    # opened again after each idle close

    def test_the_bounded_wait_for_the_targets_names(self):
        from gm_scheduler import runner
        doc = self.doc([])
        doc["connections"]["lab"]["target"] = f"localhost:{self.stub.port}"
        s = self.scheduler(doc, stdin=http_stdin(doc))
        old = runner.NAME_WAIT, runner.NAME_PROBE
        runner.NAME_WAIT, runner.NAME_PROBE = 2.0, 1.0

        def restore():
            runner.NAME_WAIT, runner.NAME_PROBE = old
        self.addCleanup(restore)
        self.assertEqual(asyncio.run(s.wait_for_names()), [])
        self.assertRegex(read_log(self.paths)[-1], r" wait status=resolved ms=[0-9]+ connections=down,lab,slowlab$")
        doc["connections"]["far"] = {"driver": "http", "target": "gm-no-such-host.invalid:8000", "pool": 1}
        s = self.scheduler(doc, stdin=http_stdin(doc))
        start = time.monotonic()
        self.assertEqual(asyncio.run(s.wait_for_names()), ["far"])
        took = time.monotonic() - start
        self.assertTrue(2.0 <= took <= 6.0, took)                    # bounded, then it runs anyway
        log = read_log(self.paths)
        self.assertTrue(log[-2].endswith(" wait status=waiting bound=2s connections=far"), log)
        self.assertRegex(log[-1], r" wait status=unresolved ms=[0-9]+ connections=far$")


HTTP_SCRIPT_KEYS = """\
  relay.orders:
    script: scripts/relay.py:relay
  relay.unhandled:
    script: scripts/relay.py:unhandled
  relay.forbidden:
    script: scripts/relay.py:forbidden
"""

HTTP_SCRIPT = """\
import decimal


def relay(conns, options, log):
    db, lab, slow, down = conns["db"], conns["lab"], conns["slow"], conns["down"]
    with db.cursor() as cur:                  # reads a database ...
        cur.execute("SELECT 41 + 1")
        n = cur.fetchone()[0]
    db.rollback()
    a = lab.post("/orders/north", {"n": n, "price": decimal.Decimal("1.50")})   # ... calls an API with it
    b = lab.post("/shipments", b'{"a":1}\\n{"a":2}\\n',
                 headers={"Content-Type": "application/x-ndjson", "Shipment-Id": "s-1"})
    c = lab.post("/fail")                      # an answer whatever its status
    d = lab.get("/missing/3", {"full": True, "tag": ["a", "b"]})
    try:
        slow.get("/slow")
    except slow.HttpError as exc:
        log(f"slow: {exc.status}")
    try:
        down.get("/x")
    except down.HttpError as exc:
        log(f"down: {exc.status}")
    log(f"{a.status} {a.json()['accession']} {b.status} {c.status} {c.text[:10]} {d.status} {d.headers.get('content-type')}")
    return 2


def unhandled(conns, options, log):
    conns["down"].get("/x")
    return 0


def forbidden(conns, options, log):
    conns["lab"].get("/orders/x", headers={"Authorization": "Bearer stolen"})
    return 0
"""


class TestHttpScripts(ProgramBase):
    """v0.5: a script job's HTTP connections (capture W1 item 4): the small
    client beside its psycopg connections, an answer whatever its status,
    HttpError on a timeout or no connection, each call an `http` line and
    counted under `<key>/<name>`."""

    def setUp(self):
        super().setUp()
        with open(os.path.join(self.paths["repository"], "queries.yaml"), "a") as f:
            f.write(HTTP_SCRIPT_KEYS)
        os.makedirs(os.path.join(self.paths["repository"], "scripts"))
        with open(os.path.join(self.paths["repository"], "scripts", "relay.py"), "w") as f:
            f.write(HTTP_SCRIPT)
        self.stub = Stub()
        self.addCleanup(self.stub.close)
        conns = {"db": "app", "lab": "lab", "slow": "slowlab", "down": "down"}
        with open(self.paths["jobs"], "w") as f:
            yaml.safe_dump({"jobs": [
                {"name": "relay", "key": "relay.orders", "connections": conns, "at": "0 3 * * *"},
                {"name": "unhandled", "key": "relay.unhandled", "connections": {"down": "down"}, "at": "0 3 * * *"},
                {"name": "forbidden", "key": "relay.forbidden", "connections": {"lab": "lab"}, "at": "0 3 * * *"}]}, f)

    def test_a_script_calls_an_api_beside_its_database(self):
        import json
        doc = TestHttpStreams.doc(self, [])
        s = self.scheduler(doc, stdin=http_stdin(doc))
        s.declare_http_series()
        self.assertIn("relay.orders/lab", s.stats.totals)       # its series from the start, at 0
        jobs = {j.name: j for j in s.jobs}
        for name in ("relay", "unhandled", "forbidden"):
            asyncio.run(s.job_run(jobs[name], time.time()))
        log = read_log(self.paths)
        # the run itself: ok, its rows, as any script's
        self.assertTrue(any(" run job=relay key=relay.orders phase=end status=ok rows=2 ms=" in l for l in log), log)
        self.assertTrue(any(l.endswith(" script job=relay 201 1 201 503 lab closed 404 application/json")
                            for l in log), log)
        self.assertTrue(any(l.endswith(" script job=relay slow: timeout") for l in log), log)
        self.assertTrue(any(l.endswith(" script job=relay down: refused") for l in log), log)
        # one http line per call, the path last
        http = [l for l in log if " http job=relay " in l]
        self.assertEqual(len(http), 6, http)
        self.assertRegex(http[0], r" http job=relay connection=lab method=POST status=201 ms=[0-9.]+ path=/orders/north$")
        self.assertRegex(http[2], r" http job=relay connection=lab method=POST status=503 ms=[0-9.]+ path=/fail$")
        self.assertRegex(http[3], r' http job=relay connection=lab method=GET status=404 ms=[0-9.]+ '
                                  r'path="/missing/3\?full=true&tag=a&tag=b"$')
        self.assertRegex(http[4], r" http job=relay connection=slow method=GET status=timeout ms=[0-9.]+ path=/slow$")
        self.assertRegex(http[5], r" http job=relay connection=down method=GET status=refused ms=[0-9.]+ path=/x$")
        # counted under <key>/<name>, apart from the run's own count
        t = s.stats.totals
        self.assertEqual((t["relay.orders/lab"].calls, t["relay.orders/lab"].errors), (4, 2))
        self.assertEqual((t["relay.orders/slow"].calls, t["relay.orders/slow"].errors), (1, 1))
        self.assertEqual((t["relay.orders/down"].calls, t["relay.orders/down"].errors), (1, 1))
        self.assertEqual((t["relay.orders"].calls, t["relay.orders"].errors), (1, 0))
        # on the wire: the credential, the caller, JSON or bytes as given
        order = self.stub.of("/orders/north")[0]
        h = {k.lower(): v for k, v in order["headers"].items()}
        self.assertEqual((h["authorization"], h["user-agent"], h["content-type"]),
                         ("Bearer t0k3n-lab", "unit-host", "application/json"))
        self.assertEqual(order["body"], b'{"n":42,"price":1.50}')
        ship = self.stub.of("/shipments")[0]
        h = {k.lower(): v for k, v in ship["headers"].items()}
        self.assertEqual((h["content-type"], h["shipment-id"]), ("application/x-ndjson", "s-1"))
        self.assertEqual(ship["body"], b'{"a":1}\n{"a":2}\n')
        self.assertEqual(json.loads(self.stub.of("/orders/north")[0]["body"])["n"], 42)
        self.assertEqual(len({r["peer"] for r in self.stub.requests if r["path"] != "/slow"}), 1)   # kept alive
        # an HttpError not handled ends the run as any exception does
        self.assertTrue(any(" run job=unhandled key=relay.unhandled phase=end status=error error=HttpError ms=" in l
                            for l in log), log)
        self.assertTrue(any(' error key=relay.unhandled job=unhandled sqlstate=- message="script: HttpError: refused: '
                            in l for l in log), log)
        # headers never sets Authorization or Host
        self.assertTrue(any(" run job=forbidden key=relay.forbidden phase=end status=error error=ValueError " in l
                            for l in log), log)
        self.assertFalse(any("stolen" in l for l in log))
        self.assertFalse(self.stub.of("/orders/x"))
        self.assertNotIn("t0k3n-lab", "\n".join(log))


class TestHttpProgram(ProgramRun):
    """v0.5: an HTTP credential arrives on standard input; one not passed
    refuses the schedule, as a role without its password does."""

    def test_a_credential_not_passed_refuses_the_schedule(self):
        doc = schedule_doc([])
        doc["connections"]["lab"] = {"driver": "http", "target": "lab-api:8000", "credential": "interfaces_lab",
                                     "pool": 1}
        code, out = self.finish(self.start(doc))
        self.assertEqual(code, 2, out)
        self.assertIn("schedule.connections.lab: no credential was passed for it", out)
        self.assertNotIn("Traceback", out)


@unittest.skipUnless(os.geteuid() == 0, "restore needs root")
class TestRestore(unittest.TestCase):
    def test_owner_and_modes_by_policy_never_through_a_link(self):
        from gm_scheduler import policy as wp
        root = tempfile.mkdtemp()
        try:
            repo, jobs = os.path.join(root, "repository"), os.path.join(root, "jobs")
            os.makedirs(os.path.join(repo, "builders"))
            os.makedirs(os.path.join(repo, "scripts"))
            os.makedirs(jobs)
            outside = os.path.join(root, "outside")
            for path in (os.path.join(repo, "queries.yaml"), os.path.join(repo, "builders", "b.py"),
                         os.path.join(repo, "scripts", "s.py"), os.path.join(jobs, "jobs.yaml"), outside):
                with open(path, "w") as f:
                    f.write("x\n")
                os.chmod(path, 0o600)
            os.symlink(outside, os.path.join(repo, "builders", "link.py"))
            uid = gid = 65534

            def modes():
                return [oct(os.stat(p).st_mode & 0o7777) for p in
                        (repo, os.path.join(repo, "builders"), jobs, os.path.join(repo, "queries.yaml"),
                         os.path.join(repo, "builders", "b.py"), os.path.join(jobs, "jobs.yaml"),
                         os.path.join(repo, "scripts"), os.path.join(repo, "scripts", "s.py"))]
            notes = wp.restore("report-only", [], repo, jobs, uid, gid)
            self.assertEqual(modes(), ["0o2755", "0o2755", "0o2755", "0o644", "0o644", "0o644", "0o2755", "0o644"])
            self.assertEqual(os.stat(os.path.join(repo, "scripts", "s.py")).st_uid, uid)
            self.assertEqual(os.stat(os.path.join(jobs, "jobs.yaml")).st_uid, uid)
            self.assertEqual(oct(os.stat(outside).st_mode & 0o777), "0o600")
            self.assertEqual(os.stat(outside).st_uid, 0)
            self.assertTrue(any("link.py: a symbolic link" in n for n in notes), notes)
            # the override names directories as the brick's writable_paths do
            wp.restore("report-only", [jobs], repo, jobs, uid, gid)
            self.assertEqual(modes(), ["0o2755", "0o2755", "0o2775", "0o644", "0o644", "0o664", "0o2755", "0o644"])
            wp.restore("fixable", [], repo, jobs, uid, gid)
            self.assertEqual(modes(), ["0o2775", "0o2775", "0o2775", "0o664", "0o664", "0o664", "0o2775", "0o664"])
            with open(os.path.join(jobs, "jobs.yaml")) as f:
                self.assertEqual(f.read(), "x\n")
        finally:
            shutil.rmtree(root)

    def test_policy_checks(self):
        from gm_scheduler import policy as wp
        self.assertIsNone(wp.check_policy("report-only", ["/srv/scheduler/jobs"]))
        self.assertIn("not one of", wp.check_policy("read-only", []))
        self.assertIn("writable_paths", wp.check_policy("report-only", ["/srv/scheduler/jobs/jobs.yaml"]))
        self.assertTrue(wp.is_fixable("/srv/scheduler/jobs/jobs.yaml", "report-only", ["/srv/scheduler/jobs"]))
        self.assertFalse(wp.is_fixable("/srv/scheduler/jobsx/a", "report-only", ["/srv/scheduler/jobs"]))
        self.assertFalse(wp.any_fixable("no-access", []))
        self.assertTrue(wp.any_fixable("report-only", ["/srv/scheduler/repository"]))


if __name__ == "__main__":
    unittest.main()
