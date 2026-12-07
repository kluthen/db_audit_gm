"""The downtime measure of a change (tools/gm/downtime.py; v1.2 chunk 11b,
master spec 7.4, capture W3 §15.3 and §15.4, spec D786): a recorded
producer log with a known planned outage, an unplanned error minute and an
outage minute, read to the second and split by the minute; the press log's
marks; the figures file and the check's line."""

import datetime
import json
import tempfile
import unittest
from pathlib import Path

import yaml

from tools.gm import downtime, localimpl
from tools.gm.model import GmError

UTC = datetime.timezone.utc
HANDOVER = "2030-12-02T14:00:05Z"
NOW = datetime.datetime(2030, 12, 2, 14, 30, tzinfo=UTC)
STATE = {"game_id": "g", "stage": "handed-over",
         "history": [{"stage": "injected", "at": "2030-12-02T13:00:00Z"},
                     {"stage": "handed-over", "at": HANDOVER}]}
# The planned outage: maintenance-on done at 14:12:04.3, maintenance-off done
# at 14:13:30.6: 86.3 s.
EVENTS = [
    {"seq": 1, "at": "2030-12-02T14:11:03+00:00", "event": "action", "request": "r1",
     "button": "cutover-stop", "action": "maintenance-on", "nodes": ["producer"],
     "status": "started", "message": ""},
    {"seq": 2, "at": "2030-12-02T14:12:04.300000+00:00", "event": "action", "request": "r1",
     "button": "cutover-stop", "action": "maintenance-on", "nodes": ["producer"],
     "status": "done", "outage": "start", "message": ""},
    {"seq": 3, "at": "2030-12-02T14:13:30.600000+00:00", "event": "action", "request": "r2",
     "button": "cutover-start", "action": "maintenance-off", "nodes": ["producer"],
     "status": "done", "outage": "end", "message": ""},
    {"seq": 4, "at": "2030-12-02T14:20:00+00:00", "event": "action", "request": "r3",
     "button": "cutover-stop", "action": "maintenance-on", "nodes": ["producer"],
     "status": "done", "outage": "start", "message": ""},
]


def minute_lines(minute, errors=0, error_seconds=0, p95="3.1", p99="8.0", calls=120):
    """A minute's summary and key lines as the scheduler writes them."""
    after = datetime.datetime.fromisoformat(minute[:16] + ":00+00:00") \
        + datetime.timedelta(minutes=1)
    stamp = after.strftime("%Y-%m-%dT%H:%M:") + ("07Z" if errors else "05Z")
    return [f"{stamp} summary minute={minute} keys=2 calls={calls} errors={errors} "
            f"error_seconds={error_seconds}",
            f"{stamp} key minute={minute} key=orders.insert calls={calls // 3} errors="
            f"{errors // 3} p50_ms=1.2 p95_ms={p95} p99_ms={p99} error_seconds={error_seconds}",
            f"{stamp} key minute={minute} key=orders.lookup calls={calls - calls // 3} "
            f"errors={errors - errors // 3} p50_ms=0.9 p95_ms=2.0 p99_ms=4.4 "
            f"error_seconds={error_seconds}"]


def producer_log():
    """14:00 to 14:29: the planned outage's 86.3 s read 56 + 31 = 87 s
    (every second a call ended in, D786); 3 unplanned error seconds at
    14:20; no summary at 14:25 (the program down: 60 s); a slow minute at
    14:22; a failed run of close-day."""
    lines = ["2030-12-02T13:59:58Z state state=running t0=2030-12-02T13:59:00Z"]
    for m in range(0, 30):
        minute = f"2030-12-02T14:{m:02d}Z"
        if m == 12:
            lines += minute_lines(minute, errors=112, error_seconds=56)
        elif m == 13:
            lines += minute_lines(minute, errors=62, error_seconds=31)
        elif m == 20:
            lines += minute_lines(minute, errors=4, error_seconds=3)
        elif m == 22:
            lines += minute_lines(minute, p95="420.0", p99="910.5")
        elif m == 25:
            continue
        else:
            lines += minute_lines(minute)
    lines += ["2030-12-02T14:12:30Z run job=close-day key=close.day phase=start",
              "2030-12-02T14:12:31Z run job=close-day key=close.day phase=end status=error "
              "sqlstate=57P01 ms=12.0",
              "2030-12-02T13:40:00Z run job=sweep key=sweep phase=end status=error "
              "sqlstate=57P01 ms=3.0",
              "2030-12-02T14:15:00Z run job=sweep key=sweep phase=end status=ok rows=3 ms=2.0"]
    return "\n".join(lines) + "\n"


def consumer_log():
    lines = []
    for m in range(0, 30):
        minute = f"2030-12-02T14:{m:02d}Z"
        lines += minute_lines(minute, errors=10 if m == 12 else 0,
                              error_seconds=5 if m == 12 else 0)[:1]
    return "\n".join(lines) + "\n"


def change(**downtime_keys):
    figures = {"budget": 120, "best": 20, "producers": ["producer"], "consumers": [],
               "degraded_p99_ms": None, **downtime_keys}
    return {"id": "db-cutover", "constraints": {
        "window": {"start": "handover+10m", "end": "handover+20m"}, "downtime": figures}}


# The live run of 2026-12-04 (chunk 11, v12test-chg on postgres 0.7.0 / scheduler 0.5.0):
# the producer's summary lines and the 04:42 key lines; the cutover marked 04:38:38 to
# 04:39:43 (65 s); postgres stopped by hand from 04:42:23.8 to about 04:42:34.0; the
# fixture's orders.insert failing outside the outage too.
RECORDED_LOG = """\
2026-12-04T04:37:01Z summary minute=2026-12-04T04:36Z keys=3 calls=3 errors=0 error_seconds=0
2026-12-04T04:38:01Z summary minute=2026-12-04T04:37Z keys=3 calls=56 errors=8 error_seconds=8
2026-12-04T04:39:01Z summary minute=2026-12-04T04:38Z keys=3 calls=59 errors=28 error_seconds=23
2026-12-04T04:40:01Z summary minute=2026-12-04T04:39Z keys=3 calls=62 errors=49 error_seconds=40
2026-12-04T04:41:01Z summary minute=2026-12-04T04:40Z keys=3 calls=65 errors=17 error_seconds=17
2026-12-04T04:42:01Z summary minute=2026-12-04T04:41Z keys=3 calls=62 errors=14 error_seconds=11
2026-12-04T04:43:01Z summary minute=2026-12-04T04:42Z keys=3 calls=61 errors=22 error_seconds=19
2026-12-04T04:43:01Z key minute=2026-12-04T04:42Z key=orders.insert calls=13 errors=13 p50_ms=1.1 p95_ms=8.9 p99_ms=8.9 error_seconds=10
2026-12-04T04:43:01Z key minute=2026-12-04T04:42Z key=orders.lookup calls=48 errors=9 p50_ms=1.7 p95_ms=3.2 p99_ms=17.4 error_seconds=9
2026-12-04T04:43:01Z key minute=2026-12-04T04:42Z key=reports.revenue calls=0 errors=0 p50_ms=- p95_ms=- p99_ms=- error_seconds=0
2026-12-04T04:44:01Z summary minute=2026-12-04T04:43Z keys=3 calls=64 errors=16 error_seconds=12
2026-12-04T04:45:01Z summary minute=2026-12-04T04:44Z keys=3 calls=59 errors=11 error_seconds=11
"""

class TestDowntime(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="gmctl-downtime-")
        self.addCleanup(self._tmp.cleanup)
        self.ldir = Path(self._tmp.name)
        (self.ldir / "panel-events.yaml").write_text(
            "".join(f"- {json.dumps(e)}\n" for e in EVENTS))
        self.logs = {"producer": producer_log(), "slow": consumer_log(), "reader": consumer_log()}

    def read(self, node):
        if node not in self.logs:
            raise GmError(f"{node}: its log could not be read: no such container")
        return self.logs[node]

    def measure(self, ch=None, st=STATE, now=NOW):
        return downtime.measure(ch or change(), self.ldir, st, None, now, read=self.read)

    def test_a_known_outage_read_to_the_second(self):
        f = self.measure()
        producer, = f["nodes"]
        # 86.3 s of planned outage read 87 s: within D786's bound (about 1.5 s)
        planned = [m for m in producer["error_minutes"] if m["planned"]]
        self.assertEqual(sum(m["error_seconds"] for m in planned), 87)
        self.assertLessEqual(87 - 86.3, 1.5)
        self.assertEqual(f["planned"], {"start": "2030-12-02T14:12:04Z",
                                        "end": "2030-12-02T14:13:30Z", "seconds": 86})
        self.assertEqual(producer["error_seconds"], 87 + 3 + 60)
        self.assertEqual(f["write_seconds"], 150)
        self.assertEqual(f["unplanned_seconds"], 63)
        self.assertEqual(producer["outage_minutes"], ["2030-12-02T14:25Z"])
        self.assertEqual([(m["minute"], m["error_seconds"], m["errors"], m["planned"])
                          for m in producer["error_minutes"]],
                         [("2030-12-02T14:12Z", 56, 112, True),
                          ("2030-12-02T14:13Z", 31, 62, True),
                          ("2030-12-02T14:20Z", 3, 4, False)])
        self.assertEqual((producer["error_minutes"][0]["p95_ms"],
                          producer["error_minutes"][0]["p99_ms"]), (3.1, 8.0))
        self.assertEqual(producer["failed_calls"], 112 + 62 + 4)
        self.assertEqual(producer["failed_jobs"], [{"job": "close-day",
                                                    "at": "2030-12-02T14:12:31Z"}])
        self.assertIsNone(producer["degraded_minutes"])
        self.assertEqual((f["first_error"], f["last_error"]),
                         ("2030-12-02T14:12Z", "2030-12-02T14:25Z"))
        self.assertIs(f["in_window"], False)        # 14:25 is past handover+20m
        self.assertEqual(f["verdict"], "over")      # 150 s, budget 120 s
        self.assertIn("from about 1.5 s above its length to about 2 s below it, further below "
                      "for a producer calling less than once a second", f["note"])

    def test_planned_and_unplanned_split_by_the_minute(self):
        # an unplanned error in a minute the planned outage touches counts as planned
        self.logs["producer"] = self.logs["producer"].replace(
            "minute=2030-12-02T14:11Z keys=2 calls=120 errors=0 error_seconds=0",
            "minute=2030-12-02T14:11Z keys=2 calls=120 errors=2 error_seconds=2")
        f = self.measure()
        self.assertEqual(f["unplanned_seconds"], 63 + 2)
        self.logs["producer"] = self.logs["producer"].replace(
            "minute=2030-12-02T14:12Z keys=2 calls=120 errors=112 error_seconds=56",
            "minute=2030-12-02T14:12Z keys=2 calls=120 errors=112 error_seconds=58")
        self.assertEqual(self.measure()["unplanned_seconds"], 65)

    def test_no_outage_mark_everything_unplanned(self):
        (self.ldir / "panel-events.yaml").unlink()
        f = self.measure()
        self.assertEqual(f["planned"], {"start": None, "end": None, "seconds": None})
        self.assertEqual(f["unplanned_seconds"], 150)
        self.assertTrue(all(not m["planned"] for m in f["nodes"][0]["error_minutes"]))

    def test_an_open_outage_runs_to_the_check(self):
        (self.ldir / "panel-events.yaml").write_text(f"- {json.dumps(EVENTS[1])}\n")
        f = self.measure()
        self.assertEqual(f["planned"]["end"], None)
        self.assertEqual(f["planned"]["seconds"], int((NOW - datetime.datetime(
            2030, 12, 2, 14, 12, 4, 300000, tzinfo=UTC)).total_seconds()))
        self.assertEqual(f["unplanned_seconds"], 0)    # every later minute is planned

    def test_within_the_budget_and_the_window(self):
        self.logs["producer"] = producer_log().replace(
            "errors=4 error_seconds=3", "errors=0 error_seconds=0")
        lines = self.logs["producer"].splitlines()
        lines += [line.replace("2030-12-02T14:24Z", "2030-12-02T14:25Z")
                  .replace("14:25:05Z", "14:26:05Z") for line in lines if "minute=2030-12-02T14:24Z" in line]
        self.logs["producer"] = "\n".join(lines) + "\n"
        f = self.measure()
        self.assertEqual((f["write_seconds"], f["verdict"], f["in_window"]), (87, "within", True))
        self.assertEqual((f["first_error"], f["last_error"]),
                         ("2030-12-02T14:12Z", "2030-12-02T14:13Z"))
        f = self.measure(change(budget=86))
        self.assertEqual(f["verdict"], "over")             # no tolerance at the budget (O363)

    def test_degraded_and_consumers(self):
        f = self.measure(change(degraded_p99_ms=500, consumers=["reader"]))
        producer, reader = f["nodes"]
        self.assertEqual((producer["role"], producer["degraded_minutes"]), ("producer", 1))
        self.assertEqual((reader["role"], reader["error_seconds"]), ("consumer", 5))
        self.assertEqual(f["read_seconds"], 5)
        self.assertEqual(f["write_seconds"], 150)

    def test_the_largest_producer_is_the_headline(self):
        f = self.measure(change(producers=["slow", "producer"]))
        self.assertEqual([n["error_seconds"] for n in f["nodes"]], [5, 150])
        self.assertEqual(f["write_seconds"], 150)

    def test_unknown_when_no_producer_is_read(self):
        f = self.measure(change(producers=["gone"]))
        self.assertEqual((f["verdict"], f["write_seconds"], f["nodes"]), ("unknown", None, []))
        self.assertTrue(f["note"].startswith("not read: gone: its log could not be read"))
        self.assertIn("unknown — write ? s (budget 120 s, best 20 s), planned 86 s, unplanned "
                      "? s", downtime.line_text(f))
        f = self.measure(change(producers=["gone", "producer"]))
        self.assertEqual((f["verdict"], f["write_seconds"]), ("over", 150))
        self.assertIn("not read: gone", f["note"])

    def test_unknown_before_the_hand_over(self):
        st = {"game_id": "g", "stage": "injected", "history": STATE["history"][:1]}
        f = self.measure(st=st)
        self.assertEqual((f["verdict"], f["window"]["start"]), ("unknown", None))

    def test_the_window_of_play(self):
        f = self.measure()
        self.assertEqual(f["window"], {"start": HANDOVER, "end": "2030-12-02T14:30:00Z"})
        minutes = downtime.window_minutes(datetime.datetime(2030, 12, 2, 14, 0, 5, tzinfo=UTC),
                                          NOW)
        # 14:29's summary is not due before 14:30:15
        self.assertEqual((minutes[0].minute, minutes[-1].minute, len(minutes)), (0, 28, 29))
        # a log line before the hand-over is outside the window
        self.assertNotIn("2030-12-02T13:40:00Z", json.dumps(f))

    def test_the_file_and_the_line(self):
        f = self.measure()
        path = downtime.write_figures(self.ldir, f)
        self.assertEqual(path.name, "downtime-db-cutover.yaml")
        data = localimpl.read_yaml(path)
        self.assertEqual(list(data), ["format", "change", "computed_at", "window", "budget",
                                      "best", "verdict", "write_seconds", "read_seconds",
                                      "planned", "unplanned_seconds", "first_error",
                                      "last_error", "in_window", "window_anchor", "nodes",
                                      "note"])
        self.assertEqual(list(data["nodes"][0]), [
            "node", "role", "error_seconds", "outage_minutes", "error_minutes", "failed_calls",
            "failed_jobs", "degraded_minutes"])
        self.assertEqual(list(data["nodes"][0]["error_minutes"][0]),
                         ["minute", "error_seconds", "errors", "p95_ms", "p99_ms", "planned"])
        self.assertEqual(data, yaml.safe_load(path.read_text()))
        self.assertEqual(downtime.line_text(f),
                         "db-cutover downtime: over — write 150 s (budget 120 s, best 20 s), "
                         "planned 86 s, unplanned 63 s")

    def test_the_live_runs_recorded_log(self):
        (self.ldir / "panel-events.yaml").write_text(
            '- {"seq": 14, "at": "2026-12-03T21:38:38-07:00", "event": "action", "status": '
            '"done", "action": "maintenance-on", "outage": "start", "message": ""}\n'
            '- {"seq": 21, "at": "2026-12-03T21:39:43-07:00", "event": "action", "status": '
            '"done", "action": "maintenance-off", "outage": "end", "message": ""}\n')
        self.logs["producer"] = RECORDED_LOG
        st = {"history": [{"stage": "handed-over", "at": "2026-12-04T04:36:56Z"}]}
        f = self.measure(change(budget=300), st=st,
                         now=datetime.datetime(2026, 12, 4, 4, 45, 4, tzinfo=UTC))
        self.assertEqual(f["planned"], {"start": "2026-12-04T04:38:38Z",
                                        "end": "2026-12-04T04:39:43Z", "seconds": 65})
        minutes = {m["minute"]: m for m in f["nodes"][0]["error_minutes"]}
        # the marked 65 s read 23 + 40 = 63 s: the maintenance acts before its done
        # mark, and only a second a call ended in counts (D786)
        self.assertEqual([(k, m["error_seconds"]) for k, m in minutes.items() if m["planned"]],
                         [("2026-12-04T04:38Z", 23), ("2026-12-04T04:39Z", 40)])
        self.assertEqual(f["write_seconds"], 130)
        self.assertEqual(f["unplanned_seconds"], 67)
        self.assertEqual(f["verdict"], "within")
        self.assertEqual(minutes["2026-12-04T04:42Z"]["p99_ms"], 17.4)

    def game_b(self, planned_handover):
        """Game B's times (spec D839): planned hand-over 07:00:00, actual
        07:01:47, the outage marked 07:30:43 to 07:32:08, brackwater's window
        handover+30m to handover+90m."""
        (self.ldir / "panel-events.yaml").write_text(
            '- {"seq": 1, "at": "2030-12-09T07:30:43+00:00", "event": "action", "status": '
            '"done", "action": "maintenance-on", "outage": "start", "message": ""}\n'
            '- {"seq": 2, "at": "2030-12-09T07:32:08+00:00", "event": "action", "status": '
            '"done", "action": "maintenance-off", "outage": "end", "message": ""}\n')
        lost = {30: 17, 31: 60, 32: 8}
        lines = []
        for m in range(0, 45):
            minute = f"2030-12-09T07:{m:02d}Z"
            lines += minute_lines(minute, errors=lost.get(m, 0) * 2,
                                  error_seconds=lost.get(m, 0))
        self.logs["producer"] = "\n".join(lines) + "\n"
        ch = change()
        ch["constraints"]["window"] = {"start": "handover+30m", "end": "handover+90m"}
        st = {"history": [{"stage": "handed-over", "at": "2030-12-09T07:01:47Z"}]}
        return downtime.measure(ch, self.ldir, st, None,
                                datetime.datetime(2030, 12, 9, 7, 45, tzinfo=UTC),
                                read=self.read, planned_handover=planned_handover)

    def test_the_window_counts_from_the_planned_hand_over(self):
        f = self.game_b(datetime.datetime(2030, 12, 9, 7, 0, tzinfo=UTC))
        self.assertEqual((f["first_error"], f["last_error"]),
                         ("2030-12-09T07:30Z", "2030-12-09T07:32Z"))
        self.assertIs(f["in_window"], True)
        self.assertEqual(f["window_anchor"], {"at": "2030-12-09T07:00:00Z", "from": "planned"})
        # only the window moves: the window of play and the planned outage keep
        # the first hand-over
        self.assertEqual(f["window"]["start"], "2030-12-09T07:01:47Z")
        self.assertEqual(f["planned"], {"start": "2030-12-09T07:30:43Z",
                                        "end": "2030-12-09T07:32:08Z", "seconds": 85})

    def test_the_window_falls_back_on_the_first_hand_over(self):
        f = self.game_b(None)
        self.assertIs(f["in_window"], False)        # 07:30 is before 07:31:47
        self.assertEqual(f["window_anchor"], {"at": "2030-12-09T07:01:47Z", "from": "handover"})

    def test_no_window_no_anchor(self):
        ch = change()
        del ch["constraints"]["window"]
        f = downtime.measure(ch, self.ldir, STATE, None, NOW, read=self.read,
                             planned_handover=datetime.datetime(2030, 12, 2, 14, tzinfo=UTC))
        self.assertEqual((f["in_window"], f["window_anchor"]), (None, None))

    def test_stopped_at(self):
        self.assertEqual(downtime.stopped_at(self.ldir, STATE, NOW), "2030-12-02T14:12:04Z")
        self.assertEqual(downtime.stopped_at(self.ldir, {"history": []}, NOW), "")
        (self.ldir / "panel-events.yaml").unlink()
        self.assertEqual(downtime.stopped_at(self.ldir, STATE, NOW), "")


if __name__ == "__main__":
    unittest.main()
