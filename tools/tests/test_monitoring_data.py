"""A monitoring tool with no data fails the hand-over (v1.4.1 capture W2 §4):
the in-node script run here with a stand-in `curl` or results file, and the
records, lines and failures made of what the nodes answer."""

import dataclasses
import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tools.gm import model, monitoring
from tools.gm.execnode import ExecError, ExecResult

# Gives the pages of $PAGES one a call, the last one again after that; a
# missing page is a refused connection.
CURL = """#!/bin/sh
n=$(($(cat "$PAGES/count" 2>/dev/null || echo 0) + 1))
echo "$n" > "$PAGES/count"
while [ "$n" -gt 1 ] && [ ! -e "$PAGES/$n" ]; do n=$((n - 1)); done
[ -e "$PAGES/$n" ] || exit 7
cat "$PAGES/$n"
"""


class ScriptTest(unittest.TestCase):
    """The node's script, as `sh -s` would run it."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="gm-monitoring-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        (self.tmp / "curl").write_text(CURL, encoding="utf-8")
        (self.tmp / "curl").chmod(0o755)

    def run_way(self, brick, sources, pages=(), limit=1, read=None):
        """{index: (data, seen)} and the number of readings."""
        folder = Path(tempfile.mkdtemp(dir=self.tmp))
        for n, page in enumerate(pages, 1):
            (folder / str(n)).write_text(page, encoding="utf-8")
        way = dataclasses.replace(monitoring.WAYS[brick], every=0.05, limit=limit)
        if read is not None:
            way = dataclasses.replace(way, read=read)
        env = dict(os.environ, PATH=f"{self.tmp}:{os.environ['PATH']}", PAGES=str(folder),
                   **way.env(sources))
        done = subprocess.run(["sh", "-s"], input=way.script(), capture_output=True, text=True,
                              env=env, timeout=60)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        answers = {}
        for line in done.stdout.splitlines():
            _, i, kind, seen = line.split(" ", 3)
            answers[int(i)] = (kind == "data", seen)
        count = folder / "count"
        return answers, int(count.read_text()) if count.exists() else 0


REFUSED_EXPORTER = """# HELP pg_up up
pg_exporter_last_scrape_duration_seconds 0.1
pg_exporter_last_scrape_error 1
pg_exporter_scrapes_total 3
pg_scrape_collector_success{collector="database"} 0
go_goroutines 8
pg_up 0
"""


class TestExporter(ScriptTest):
    def test_data(self):
        page = 'pg_up 1\npg_database_size_bytes{datname="shop"} 8.5e+06\n'
        answers, _ = self.run_way("postgres-exporter", [("db", False)], [page])
        self.assertEqual(answers, {0: (True, "pg_database_size_bytes")})

    def test_a_refused_login_is_no_data(self):
        answers, _ = self.run_way("postgres-exporter", [("db", False)], [REFUSED_EXPORTER])
        self.assertEqual(answers, {0: (False, "only pg_up 0, in 1 s")})

    def test_a_page_that_does_not_answer(self):
        answers, readings = self.run_way("postgres-exporter", [("db", False)])
        self.assertEqual(answers, {0: (False, "its page does not answer, in 1 s")})
        self.assertGreater(readings, 1)

    def test_a_blind_source_is_settled_by_one_page_without_data(self):
        answers, readings = self.run_way("postgres-exporter", [("db", True)],
                                         [REFUSED_EXPORTER], limit=20)
        self.assertEqual((answers, readings), ({0: (False, "only pg_up 0")}, 1))


def series(name, dbname, value=1, stamp="", extra=""):
    return f'pgwatch_{name}{{{extra}dbname="{dbname}",sys_id="7"}} {value}{stamp}\n'


OWN = 'pgwatch_exporter_total_scrapes 4\npgwatch_exporter_last_scrape_errors{source="x"} 0\n'


class TestPgwatch(ScriptTest):
    def test_series_given_once_each_add_up(self):
        """pgwatch 4.2: a page gives a series once, then is emptied."""
        now = f" {int(time.time() * 1000)}"
        pages = [OWN, OWN + series("db_stats_numbackends", "a", stamp=now), OWN,
                 OWN + series("wal_value", "b", stamp=now), OWN]
        answers, readings = self.run_way("pgwatch", [("a", False), ("b", False)], pages,
                                         limit=20)
        self.assertEqual(answers, {0: (True, "pgwatch_db_stats_numbackends"),
                                   1: (True, "pgwatch_wal_value")})
        self.assertEqual(readings, 4)

    def test_instance_up_and_its_own_series_are_no_data(self):
        page = OWN + series("instance_up", "db", 0)
        answers, _ = self.run_way("pgwatch", [("db", False)], [page, OWN])
        self.assertEqual(answers, {0: (False, "only pgwatch_instance_up 0, in 1 s")})

    def test_only_the_label_dbname_counts(self):
        page = (series("db_size_b", "other", extra='real_dbname="db",')
                + series("db_size_b", "db2"))
        answers, _ = self.run_way("pgwatch", [("db", False)], [page])
        self.assertEqual(answers, {0: (False, "no series about it, in 1 s")})

    def test_old_series_are_no_data(self):
        old = f" {int((time.time() - 660) * 1000)}"
        answers, _ = self.run_way("pgwatch", [("db", False)],
                                  [series("db_size_b", "db", stamp=old)])
        self.assertEqual(answers, {0: (False, "only series older than ten minutes, in 1 s")})

    def test_one_reading_never_decides_for_a_blind_source(self):
        page = series("instance_up", "db", 0)
        answers, readings = self.run_way("pgwatch", [("db", True)], [page])
        self.assertEqual(answers, {0: (False, "only pgwatch_instance_up 0, in 1 s")})
        self.assertGreater(readings, 1)
        answers, _ = self.run_way("pgwatch", [("db", True)],
                                  [page, page, series("db_size_b", "db")], limit=20)
        self.assertEqual(answers, {0: (True, "pgwatch_db_size_b")})


def results(at=None, items=()):
    at = at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    return json.dumps({"at": at, "items": [
        {"instance": i, "check": c, "state": s, "at": at, "line": "x"} for i, c, s in items]})


class TestHealthCheck(ScriptTest):
    def ask(self, text, blind=False, limit=1):
        path = self.tmp / "checks.json"
        if text is None:
            path = self.tmp / "none.json"
        else:
            path.write_text(text, encoding="utf-8")
        answers, _ = self.run_way("health-check", [("db", blind)], limit=limit, read=str(path))
        return answers[0]

    def test_a_threshold_passed_is_data(self):
        self.assertEqual(self.ask(results(items=[("db", "connection", "OK"),
                                                 ("db", "backends", "CRITICAL")])),
                         (True, "backends"))

    def test_connection_standby_delay_and_unknown_are_no_data(self):
        page = results(items=[("db", "connection", "OK"), ("db", "hot_standby_delay", "OK"),
                              ("db", "locks", "UNKNOWN"), ("other", "locks", "OK")])
        reason = "nothing but connection, hot_standby_delay and UNKNOWN states"
        self.assertEqual(self.ask(page), (False, reason + ", in 1 s"))
        self.assertEqual(self.ask(page, blind=True, limit=20), (False, reason))

    def test_old_readings_are_no_data(self):
        page = results("2020-01-01T00:00:00Z", [("db", "locks", "OK")])
        data, seen = self.ask(page, blind=True)
        self.assertFalse(data)
        self.assertEqual(seen, "results older than ten minutes (at 2020-01-01T00:00:00Z), "
                               "in 1 s")

    def test_no_results_and_no_item(self):
        self.assertEqual(self.ask(None), (False, "no results file, in 1 s"))
        self.assertEqual(self.ask(results(items=[("other", "locks", "OK")])),
                         (False, "no item about it in the results, in 1 s"))


class TestCheck(unittest.TestCase):
    """What the nodes answer, made into records, lines and failures."""

    def scenario(self, blind=()):
        nodes = [{"name": n} for n in ("db", "exporter", "pgwatch", "health")]
        bricks = {"db": "postgres", "exporter": "postgres-exporter", "pgwatch": "pgwatch",
                  "health": "health-check"}
        key = {"blind_monitoring": [{"node": n, "database": d, "why": "no role (s10)"}
                                    for n, d in blind]}
        return SimpleNamespace(nodes=nodes, dir=Path("."), answer_key=key,
                               bricks={n: SimpleNamespace(id=b) for n, b in bricks.items()})

    def check(self, answers, blind=(), sources=None):
        """`answers`: {node: the script's stdout, or an exception}."""
        sources = sources or {"postgres-exporter": [("db", "db")], "pgwatch": [("shop", "db")],
                              "health-check": [("db", "db")]}
        self.asked = []

        def fake(ldir, node, user, **kwargs):
            self.asked.append((node, user, kwargs["timeout"], kwargs["env"]["GM_SOURCES"]))
            answer = answers[node]
            if isinstance(answer, Exception):
                raise answer
            return ExecResult(node, user, "c", 0, answer, "")

        with mock.patch.object(monitoring, "exec_node", fake), \
                mock.patch.object(model, "monitor_sources",
                                  lambda node, brick, sdir: sources[brick.id]):
            return monitoring.check(self.scenario(blind), {}, "ldir", None)

    def test_every_monitoring_brick_has_a_way(self):
        self.assertEqual(sorted(monitoring.WAYS), sorted(model.MONITOR_SEEDS))

    def test_data_none_and_unasked(self):
        found = self.check({"exporter": "GM 0 data pg_database_size_bytes\n",
                            "pgwatch": "GM 0 none only pgwatch_instance_up 1, in 75 s\n",
                            "health": ExecError("node health: no running container")})
        self.assertEqual(found.lines, [
            "exporter: postgres-exporter has data from db (pg_database_size_bytes)",
            "pgwatch: pgwatch has NO data from db (source shop): only pgwatch_instance_up 1, "
            "in 75 s",
            "health: health-check could not be asked about db: node health: no running "
            "container"])
        self.assertEqual(found.failures, [
            "pgwatch: pgwatch collects nothing from db (source shop): only pgwatch_instance_up "
            "1, in 75 s",
            "health: health-check could not be asked about db: node health: no running "
            "container"])
        self.assertEqual(found.records[0], {
            "node": "exporter", "brick": "postgres-exporter", "database": "db", "source": "db",
            "data": True, "seen": "pg_database_size_bytes", "blind": False, "passed": True})
        self.assertEqual([r["data"] for r in found.records], [True, False, None])
        self.assertEqual([a[:3] for a in self.asked],
                         [("exporter", "root", 90), ("pgwatch", "root", 135),
                          ("health", "root", 360)])

    def test_a_blind_tool_passes_with_no_data_and_fails_with_some(self):
        found = self.check({"exporter": "GM 0 none only pg_up 0\n",
                            "pgwatch": "GM 0 data pgwatch_db_size_b\n",
                            "health": "nothing\n"},
                           blind=[("exporter", "db"), ("pgwatch", "db"), ("health", "db")])
        self.assertEqual(found.lines[0], "exporter: postgres-exporter has no data from db, as "
                                         "the answer key says: no role (s10)")
        self.assertEqual([r["passed"] for r in found.records], [True, False, False])
        self.assertEqual(found.failures, [
            "pgwatch: pgwatch has data from db (source shop), and gm/answer-key.yaml says it is "
            "blind on purpose",
            "health: health-check could not be asked about db: the script did not answer for "
            "every source"])
        self.assertEqual(self.asked[0][3], "1\tdb")

    def test_no_node_watching_a_database(self):
        found = self.check({}, sources={"postgres-exporter": [], "pgwatch": [],
                                        "health-check": []})
        self.assertEqual((found.records, found.lines, found.failures, self.asked),
                         ([], [], [], []))


if __name__ == "__main__":
    unittest.main()
