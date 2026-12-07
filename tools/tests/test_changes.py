"""A change's checks at `gmctl check` (tools/gm/changes.py; v1.2 chunk 11a,
master spec 7.2, capture W3 §15.1 and §15.2): fixture-change deployed on a
scripted Docker, its `end_state` run with the `CHANGE_*` variables, the
reference migration rerun first, the selections and the exit; and, with
GM_TEST_CHANGE_DOCKER=1, the standard checks of `checks/change/` each
passing and failing on a throwaway pair of PostgreSQL 19 nodes
(v12test-chg-*, under the Docker lock)."""

import datetime
import json
import os
import subprocess
import time
import unittest
from pathlib import Path
from unittest import mock

import tools.tests as tests_pkg
from tools.gm import changes, checks, localimpl, mapping, render
from tools.gm.model import GmError
from tools.tests import FIXTURES, REPO_ROOT
from tools.tests.test_inject import DeployedGame

UTC = datetime.timezone.utc
PLANNED = "2030-12-02T14:00Z"
HANDOVER = "2030-12-02T14:00:05Z"
NOW = datetime.datetime(2030, 12, 2, 14, 30, tzinfo=UTC)
CID = "orders-new-schema"
SCRIPT = "checks/rows-match.sh"
STANDARD = REPO_ROOT / "checks" / "change"
EXPECTED = {"tables": [{"target": "sales.orders", "rows": 19997,
                        "checksums": {"order_id": "a" * 32, "total_cents": "b" * 32}}]}


def reference_run(phase="check"):
    return {"phase": phase, "at": "2030-12-02T14:29:00Z", "seconds": 0.9, "tables": [
        {"legacy": "orders", "target": "sales.orders", "read": 20000, "written": 19997,
         "rejected": 3, "checksums": EXPECTED["tables"][0]["checksums"], "rejects": []}]}


class ChangeGame(DeployedGame):
    """fixture-change fitted, rendered with a planned hand-over, deployed on
    a ScriptedDocker and handed over at HANDOVER."""

    def setUp(self):
        fixture = mock.patch.object(tests_pkg, "FIXTURE_SCENARIO", FIXTURES / "fixture-change")
        fixture.start()
        self.addCleanup(fixture.stop)
        original = render.render
        rendering = mock.patch.object(render, "render", lambda s, pg, **kw: original(
            s, pg, handover=PLANNED, **kw))
        rendering.start()
        self.addCleanup(rendering.stop)
        super().setUp()
        for stage in ("data-loaded", "injected", "handed-over"):
            localimpl.set_stage(self.ldir, stage)

        def dated(state):
            for entry in state["history"]:
                if entry["stage"] == "handed-over":
                    entry["at"] = HANDOVER
        localimpl.update_state(self.ldir, dated)
        self.references = []

    def reference(self, ids):
        self.references.append(list(ids))
        for cid in ids:
            mapping.append_run(self.ldir, cid, 2, reference_run())

    def check(self, **kwargs):
        kwargs.setdefault("reference", self.reference)
        kwargs.setdefault("read_log", lambda node: "")
        return checks.check(self.scenario, "laptop", docker=self.fake, now=NOW, **kwargs)

    def change_runs(self):
        return [r for r in self.fake.runs if "CHANGE_ID" in (r["env"] or {})]

    def edit_change(self, **values):
        self.edit_yaml("gm/answer-key.yaml", lambda d: d["changes"][0].update(values))


class TestChangeChecks(ChangeGame):

    def test_end_state_runs_after_the_instances_with_its_variables(self):
        self.replies["fixture-change (v1.2 chunk 1b)"] = (0, "every table matches.\n", "")
        result = self.check()
        lines = result.text().splitlines()
        self.assertEqual(lines[-2], f"{CID} {SCRIPT}: passed — every table matches.")
        self.assertTrue(lines[-1].startswith(f"{CID} downtime: "))
        self.assertTrue(all(not line.startswith(CID) for line in lines[:-2]))
        run, = self.change_runs()
        self.assertEqual((run["container"], run["user"], run["argv"]),
                         (f"{self.gid}_db.1.ctr", "root", ["sh", "-s"]))
        self.assertEqual(run["stdin"], (FIXTURES / "fixture-change" / "gm" / SCRIPT).read_text())
        env = run["env"]
        self.assertEqual({k: v for k, v in env.items() if k != "CHANGE_EXPECTED"}, {
            "CHANGE_ID": CID, "CHANGE_KIND": "schema-mapping",
            "CHANGE_FROM_NODE": "db", "CHANGE_FROM_ENGINE": "19",
            "CHANGE_TO_NODE": "db", "CHANGE_TO_ENGINE": "19", "CHANGE_STOPPED_AT": ""})
        self.assertNotIn("\n", env["CHANGE_EXPECTED"])
        self.assertEqual(json.loads(env["CHANGE_EXPECTED"]), EXPECTED)
        self.assertEqual(self.references, [[CID]])

    def test_the_last_run_is_used(self):
        mapping.append_run(self.ldir, CID, 1, {**reference_run("setup"), "tables": []})
        self.check()
        run, = self.change_runs()
        self.assertEqual(json.loads(run["env"]["CHANGE_EXPECTED"]), EXPECTED)

    def test_failed_and_error_and_the_exit(self):
        for answer, verdict, code in (((1, "orders: 19990 rows, expected 19997\n", ""),
                                       "failed — orders: 19990 rows, expected 19997", 1),
                                      ((2, "", "psql: connection refused\n"),
                                       "error — psql: connection refused", 2),
                                      ((5, "", ""), "error — exit status 5, no output", 2)):
            with self.subTest(answer=answer):
                self.replies["fixture-change (v1.2 chunk 1b)"] = answer
                result = self.check()
                self.assertIn(f"{CID} {SCRIPT}: {verdict}", result.text())
                self.assertEqual(result.exit_code, code)

    def test_a_reference_that_fails_errors_every_check_of_the_change(self):
        def failing(ids):
            raise mapping.ReferenceError("reference migration: the target's schema on db "
                                         "failed (exit 1): no database")
        result = self.check(reference=failing)
        self.assertIn(f"{CID} {SCRIPT}: error — the reference migration could not rerun: "
                      "reference migration: the target's schema", result.text())
        self.assertEqual(self.change_runs(), [])
        self.assertEqual(result.exit_code, 2)

    def test_a_change_other_than_schema_mapping_has_no_expected_figures(self):
        self.edit_change(kind="pg-major-upgrade")
        self.check()
        run, = self.change_runs()
        self.assertEqual(run["env"]["CHANGE_EXPECTED"], "")
        self.assertEqual(self.references, [])

    def test_on_and_the_old_node(self):
        self.edit_change(end_state=[{"script": SCRIPT, "at_handover": 1},
                                    {"script": SCRIPT, "at_handover": 1, "on": "producer"}])
        self.check()
        self.assertEqual([r["container"] for r in self.change_runs()],
                         [f"{self.gid}_db.1.ctr", f"{self.gid}_producer.1.ctr"])

    def test_stopped_at_is_the_planned_outages_start(self):
        events = Path(self.ldir) / "panel-events.yaml"
        events.write_text(
            '- {"seq": 1, "at": "2030-12-02T14:12:04+00:00", "event": "action", '
            '"action": "maintenance-on", "status": "done", "outage": "start", "message": ""}\n'
            '- {"seq": 2, "at": "2030-12-02T14:13:30+00:00", "event": "action", '
            '"action": "maintenance-off", "status": "done", "outage": "end", "message": ""}\n')
        self.check()
        run, = self.change_runs()
        self.assertEqual(run["env"]["CHANGE_STOPPED_AT"], "2030-12-02T14:12:04Z")

    def test_the_downtime_window_counts_from_the_planned_hand_over(self):
        # rendered with PLANNED, handed over at HANDOVER (spec D839)
        self.check()
        figures = localimpl.read_yaml(self.ldir / f"downtime-{CID}.yaml")
        self.assertEqual(figures["window_anchor"],
                         {"at": "2030-12-02T14:00:00Z", "from": "planned"})
        self.assertEqual(figures["window"]["start"], HANDOVER)

    def test_selections(self):
        result = self.check(instances=["f1"])
        self.assertEqual([line.instance for line in result.lines], ["f1"])
        self.assertEqual(self.change_runs(), [])
        result = self.check(changes=[CID])
        self.assertTrue(all(isinstance(line, (changes.ChangeLine, changes.DowntimeLine))
                            for line in result.lines))
        self.assertEqual(len(result.lines), 2)
        result = self.check(changes=[CID], instances=["f2"])
        self.assertEqual(len(result.lines), 3)
        self.assertEqual(result.lines[0].instance, "f2")

    def test_refusals_run_nothing(self):
        for kwargs, message in (
                ({"changes": ["nope"]}, "--change nope: not a change of the answer key "
                                        f"\\({CID}\\)"),
                ({"changes": [CID], "since": "2030-12-02T14:10:00Z"},
                 "--change alone runs none")):
            with self.subTest(kwargs=kwargs):
                before = len(self.fake.runs)
                with self.assertRaisesRegex(GmError, message):
                    self.check(**kwargs)
                self.assertEqual(len(self.fake.runs), before)

    def test_a_missing_script_or_node_refuses(self):
        impl = localimpl.read_implementation(self.ldir)
        loaded = _loaded(self.scenario, self.ldir)
        (self.scenario / "gm" / SCRIPT).unlink()
        with self.assertRaisesRegex(GmError, f"change {CID}: check {SCRIPT}: cannot be read"):
            changes.plan(loaded, impl)
        loaded.answer_key["changes"][0]["end_state"] = [{"script": SCRIPT, "on": "elsewhere"}]
        with self.assertRaisesRegex(GmError, "runs on node 'elsewhere', which is not a node"):
            changes.plan(loaded, impl)

    def test_plan_only_changes_are_skipped_and_refused_by_name(self):
        loaded = _loaded(self.scenario, self.ldir)
        next(i for i in loaded.data["issues"] if i["id"] == "I2")["expected_resolution"] = \
            "propose"
        self.assertEqual(changes.selected(loaded), [])
        with self.assertRaisesRegex(GmError, f"--change {CID}: a plan-only change"):
            changes.selected(loaded, [CID])

    def test_no_changes_key(self):
        loaded = _loaded(self.scenario, self.ldir)
        del loaded.answer_key["changes"]
        self.assertEqual(changes.selected(loaded), [])
        with self.assertRaisesRegex(GmError, r"--change x: not a change of the answer key "
                                             r"\(none\)"):
            changes.selected(loaded, ["x"])


def _loaded(scenario_dir, ldir):
    return localimpl.load_game_scenario(scenario_dir, ldir)



class TestLineText(unittest.TestCase):

    def test_read_line(self):
        self.assertEqual(changes.read_line("c", "s.sh", 0, ["ok.", "more"]).text(),
                         "c s.sh: passed — ok.")
        self.assertEqual(changes.read_line("c", "s.sh", 1, []).text(), "c s.sh: failed — no output")
        self.assertEqual(changes.read_line("c", "s.sh", 3, []).text(),
                         "c s.sh: error — exit status 3, no output")

    def test_change_env_without_ends(self):
        env = changes.change_env({"id": "c", "kind": None, "from": None, "to": None}, None, "")
        self.assertEqual(env, {"CHANGE_ID": "c", "CHANGE_KIND": "", "CHANGE_FROM_NODE": "",
                               "CHANGE_FROM_ENGINE": "", "CHANGE_TO_NODE": "",
                               "CHANGE_TO_ENGINE": "", "CHANGE_EXPECTED": "",
                               "CHANGE_STOPPED_AT": ""})


class TestStandardSet(unittest.TestCase):

    def test_the_typical_checks_of_7_2(self):
        self.assertEqual(sorted(p.name for p in STANDARD.iterdir()), [
            "apps-on-target.sh", "engine.sh", "extensions.sh", "old-node-no-writes.sh",
            "rows-match.sh", "sequences-ahead.sh", "standby-streams.sh"])
        for path in STANDARD.iterdir():
            with self.subTest(script=path.name):
                self.assertEqual(subprocess.run(["sh", "-n", str(path)]).returncode, 0)
                self.assertTrue(path.read_text().startswith("#!/bin/sh\n"))

    def test_rows_match_shares_the_checksum_text(self):
        # §16.3: the same text in mapping.py and in rows-match.sh
        text = (STANDARD / "rows-match.sh").read_text()
        self.assertIn("md5(coalesce(string_agg(coalesce(%I::text, '\\N'), E'\\n' ORDER BY %s), "
                      "''))", text)
        self.assertIn("md5(coalesce(string_agg(coalesce({column}::text, '\\N'), E'\\n'",
                      mapping.CHECKSUM_SQL)
        for name, value in mapping.CHECKSUM_SETTINGS:
            self.assertIn(f"SET {name} = {value};", text)


# --- The standard checks on a throwaway pair of nodes ----------------------------------

IMAGE = os.environ.get("GM_TEST_CHANGE_IMAGE", "127.0.0.1:5000/dbagm/postgres:0.7.0")
NETWORK = "v12test-chg"
OLD, NEW, STANDBY = "v12test-chg-old", "v12test-chg-new", "v12test-chg-standby"
HOSTS = {OLD: "old", NEW: "new", STANDBY: "standby"}
START = ("mkdir -p /run/postgresql /run/pgdata && chown postgres /run/postgresql /run/pgdata "
         "&& rm -f /usr/local/lib/gm/check-psql && exec runuser -u postgres -- sh -c '"
         "/usr/lib/postgresql/19/bin/initdb -D /run/pgdata -A trust >/dev/null && "
         "printf \"host all all samenet trust\\nhost replication all samenet trust\\n\" "
         ">> /run/pgdata/pg_hba.conf && exec /usr/lib/postgresql/19/bin/postgres -D /run/pgdata "
         "-k /run/postgresql -c listen_addresses=*'")
STANDBY_START = (
    "mkdir -p /run/postgresql /run/pgdata && chown postgres /run/postgresql /run/pgdata "
    "&& chmod 700 /run/pgdata && exec runuser -u postgres -- sh -c '"
    "until /usr/lib/postgresql/19/bin/pg_basebackup -h new -U postgres -D /run/pgdata -R -c fast "
    "2>/dev/null; do rm -rf /run/pgdata/*; sleep 1; done; exec /usr/lib/postgresql/19/bin/"
    "postgres -D /run/pgdata -k /run/postgresql -c listen_addresses=*'")
TARGET_SQL = """
CREATE DATABASE shop_new;
\\c shop_new
CREATE SCHEMA sales;
CREATE TABLE sales.orders (order_id bigserial PRIMARY KEY, placed_at timestamptz,
                           total_cents bigint);
INSERT INTO sales.orders (order_id, placed_at, total_cents)
SELECT g, timestamptz '2026-01-01 10:00+01' + g * interval '1 hour', g * 7
  FROM generate_series(1, 200) g;
CREATE TABLE sales.currencies (code text);
INSERT INTO sales.currencies VALUES ('GBP'), ('EUR');
CREATE TABLE sales.lines (line_id integer PRIMARY KEY, ref text NOT NULL UNIQUE);
INSERT INTO sales.lines SELECT g, md5(g::text) FROM generate_series(1, 50) g;
CREATE EXTENSION hstore VERSION '1.4';
"""


def docker(*args, stdin="", check=True):
    proc = subprocess.run(["docker", *args], input=stdin, capture_output=True, text=True,
                          timeout=600)
    if check and proc.returncode != 0:
        raise AssertionError(f"docker {' '.join(args[:3])}: {proc.stderr}")
    return proc


def psql(container, sql, db="postgres"):
    return docker("exec", "-i", "-u", "postgres", container, "psql", "-XAtq", "-v",
                  "ON_ERROR_STOP=1", "-d", db, stdin=sql).stdout


def wait_ready(container):
    for _ in range(90):
        if docker("exec", "-u", "postgres", container, "pg_isready", "-q",
                   check=False).returncode == 0:
            return
        time.sleep(1)
    raise AssertionError(f"{container} not ready")


@unittest.skipUnless(os.environ.get("GM_TEST_CHANGE_DOCKER") == "1",
                     "GM_TEST_CHANGE_DOCKER=1 runs the standard checks on throwaway nodes "
                     "(under flock /tmp/dbagm-docker.lock)")
class TestStandardChecksOnNodes(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tearDownClass()
        docker("network", "create", NETWORK)
        for container in (OLD, NEW):
            docker("run", "-d", "--name", container, "--hostname", HOSTS[container],
                   "--network", NETWORK, "--entrypoint", "sh", IMAGE, "-c", START)
        for container in (OLD, NEW):
            wait_ready(container)
        psql(OLD, "CREATE TABLE ledger (id serial PRIMARY KEY, note text);")
        psql(NEW, TARGET_SQL)
        sums = [psql(NEW, mapping.checksum_session()
                     + mapping.checksum_sql(c, "sales.orders", ["order_id"]), "shop_new").split()[-1]
                for c in ("order_id", "placed_at", "total_cents")]
        currency = psql(NEW, mapping.checksum_session()
                        + mapping.checksum_sql("code", "sales.currencies", ["code"]),
                        "shop_new").split()[-1]
        cls.expected = {"tables": [
            {"target": "sales.orders", "rows": 200, "key": ["order_id"],
             "checksums": dict(zip(("order_id", "placed_at", "total_cents"), sums))},
            {"target": "sales.currencies", "rows": 2, "checksums": {"code": currency}}]}
        # spec D809: a natural key (ref) over the primary key (line_id), the two orders
        # differing, so that a checksum ordered by the wrong one differs
        cls.lines = {c: psql(NEW, mapping.checksum_session()
                             + mapping.checksum_sql(c, "sales.lines", ["ref"]),
                             "shop_new").split()[-1] for c in ("line_id", "ref")}

    @classmethod
    def tearDownClass(cls):
        for container in (STANDBY, NEW, OLD):
            docker("rm", "-f", container, check=False)
        docker("network", "rm", NETWORK, check=False)

    def run_check(self, name, container=NEW, **env):
        values = {"CHANGE_ID": "c", "CHANGE_KIND": "pg-major-upgrade", "CHANGE_FROM_NODE": "old",
                  "CHANGE_FROM_ENGINE": "13", "CHANGE_TO_NODE": "new",
                  "CHANGE_TO_ENGINE": "19", "CHANGE_EXPECTED": "", "CHANGE_STOPPED_AT": "",
                  **env}
        args = ["exec", "-i", "-u", "root"]
        for key, value in values.items():
            args += ["-e", f"{key}={value}"]
        proc = docker(*args, container, "sh", "-s",
                      stdin=(STANDARD / name).read_text(), check=False)
        first = (proc.stdout.strip() or proc.stderr.strip()).splitlines()
        print(f"\n  {name} -> {proc.returncode}: {first[0] if first else ''}", end="", flush=True)
        return proc.returncode, first[0] if first else ""

    def test_engine(self):
        self.assertEqual(self.run_check("engine.sh")[0], 0)
        code, line = self.run_check("engine.sh", CHANGE_TO_ENGINE="13")
        self.assertEqual(code, 1)
        self.assertIn("not the target engine 13", line)

    def test_rows_match(self):
        expected = json.dumps(self.expected)
        code, line = self.run_check("rows-match.sh", CHANGE_EXPECTED=expected)
        self.assertEqual((code, line), (0, "every table's rows and checksums match the source "
                                           "in database shop_new (2 table(s), 6 figure(s))."))
        psql(NEW, "UPDATE sales.orders SET total_cents = total_cents + 1 WHERE order_id = 7;"
                  "DELETE FROM sales.currencies WHERE code = 'EUR';", "shop_new")
        try:
            code, line = self.run_check("rows-match.sh", CHANGE_EXPECTED=expected)
            self.assertEqual(code, 1)
            self.assertIn("sales.orders.total_cents: checksum differs", line)
            self.assertIn("sales.currencies: 1 rows, expected 2", line)
            gone = json.dumps({"tables": [{"target": "sales.gone", "rows": 0, "checksums": {}}]})
            code, line = self.run_check("rows-match.sh", CHANGE_EXPECTED=gone)
            self.assertEqual(code, 1)
            self.assertIn("holds every target table", line)
            self.assertEqual(self.run_check("rows-match.sh")[0], 2)
        finally:
            psql(NEW, "UPDATE sales.orders SET total_cents = total_cents - 1 WHERE order_id = 7;"
                      "INSERT INTO sales.currencies VALUES ('EUR');", "shop_new")

    def test_rows_match_orders_by_the_key(self):
        table = {"target": "sales.lines", "rows": 50, "key": ["ref"], "checksums": self.lines}
        code, line = self.run_check("rows-match.sh",
                                    CHANGE_EXPECTED=json.dumps({"tables": [table]}))
        self.assertEqual(code, 0, line)
        # without its key (figures written before D809) the primary key orders: line_id's
        # checksum differs, ref's too
        del table["key"]
        code, line = self.run_check("rows-match.sh",
                                    CHANGE_EXPECTED=json.dumps({"tables": [table]}))
        self.assertEqual(code, 1)
        self.assertIn("sales.lines.line_id: checksum differs", line)

    def test_sequences_ahead(self):
        code, line = self.run_check("sequences-ahead.sh")
        self.assertEqual(code, 1)          # rows copied with their ids: the sequence never moved
        self.assertIn("sales.orders_order_id_seq (sales.orders.order_id) next 1, column max 200",
                      line)
        psql(NEW, "SELECT setval('sales.orders_order_id_seq', 200);", "shop_new")
        try:
            code, line = self.run_check("sequences-ahead.sh")
            self.assertEqual(code, 0, line)
        finally:
            psql(NEW, "SELECT setval('sales.orders_order_id_seq', 1, false);", "shop_new")

    def test_sequences_ahead_restarted_unused(self):
        # G5 play 3: restarted and not used since, pg_sequences.last_value reads NULL; the
        # sequence's own last_value (is_called false) is its next value
        psql(NEW, "ALTER SEQUENCE sales.orders_order_id_seq RESTART WITH 201;", "shop_new")
        try:
            self.assertEqual(psql(NEW, "SELECT last_value, is_called FROM "
                                       "sales.orders_order_id_seq;", "shop_new").strip(),
                             "201|f")
            code, line = self.run_check("sequences-ahead.sh")
            self.assertEqual(code, 0, line)
            psql(NEW, "ALTER SEQUENCE sales.orders_order_id_seq RESTART WITH 150;", "shop_new")
            code, line = self.run_check("sequences-ahead.sh")
            self.assertEqual(code, 1)
            self.assertIn("sales.orders_order_id_seq (sales.orders.order_id) next 150, "
                          "column max 200", line)
        finally:
            psql(NEW, "SELECT setval('sales.orders_order_id_seq', 1, false);", "shop_new")

    def test_extensions(self):
        code, line = self.run_check("extensions.sh")
        self.assertEqual(code, 1)
        self.assertIn("shop_new: hstore 1.4 (target 1.8)", line)
        psql(NEW, "ALTER EXTENSION hstore UPDATE;", "shop_new")
        try:
            self.assertEqual(self.run_check("extensions.sh")[0], 0)
        finally:
            psql(NEW, "DROP EXTENSION hstore; CREATE EXTENSION hstore VERSION '1.4';", "shop_new")

    def test_standby_streams(self):
        code, line = self.run_check("standby-streams.sh")
        self.assertEqual((code, line), (1, "no standby connected to new."))
        docker("run", "-d", "--name", STANDBY, "--hostname", "standby", "--network", NETWORK,
               "--entrypoint", "sh", IMAGE, "-c", STANDBY_START)
        try:
            for _ in range(60):
                code, line = self.run_check("standby-streams.sh")
                if code == 0:
                    break
                time.sleep(1)
            self.assertEqual(code, 0, line)
            self.assertIn("standby(s) streaming from new", line)
        finally:
            docker("rm", "-f", STANDBY, check=False)

    def test_apps_on_target(self):
        code, line = self.run_check("apps-on-target.sh")
        self.assertEqual((code, line), (1, "no application session on new."))
        docker("exec", "-d", "-u", "postgres", OLD, "sh", "-c",
               "PGAPPNAME=psql psql -h new -d postgres -c 'SELECT pg_sleep(40)' & "
               "PGAPPNAME=producer psql -h new -d shop_new -c 'SELECT pg_sleep(40)'")
        for _ in range(20):
            code, line = self.run_check("apps-on-target.sh")
            if code == 0:
                break
            time.sleep(0.5)
        self.assertEqual((code, line), (0, "1 application session(s) on new: producer (shop_new)."))

    def test_old_node_no_writes(self):
        code, line = self.run_check("old-node-no-writes.sh", OLD, OLD_NODE_SAMPLE_SECONDS="3")
        self.assertEqual(code, 0, line)
        self.assertIn("old took no write in 3 s", line)
        docker("exec", "-d", "-u", "postgres", OLD, "sh", "-c",
               "for i in $(seq 1 60); do psql -XAtq -c \"INSERT INTO ledger (note) VALUES "
               "('late')\"; sleep 0.2; done")
        time.sleep(1)
        code, line = self.run_check("old-node-no-writes.sh", OLD, OLD_NODE_SAMPLE_SECONDS="3")
        self.assertEqual(code, 1, line)
        self.assertIn("old still takes writes", line)
        # its entry must run it on the old node
        self.assertEqual(self.run_check("old-node-no-writes.sh", NEW,
                                        OLD_NODE_SAMPLE_SECONDS="1")[0], 2)
        # a pair node upgraded in place: the old major's server must be gone
        code, line = self.run_check("old-node-no-writes.sh", NEW, CHANGE_FROM_NODE="new")
        self.assertEqual((code, line), (0, "no PostgreSQL 13 server runs on new: the old "
                                           "cluster takes no writes."))
        code, line = self.run_check("old-node-no-writes.sh", NEW, CHANGE_FROM_NODE="new",
                                    CHANGE_FROM_ENGINE="19", CHANGE_TO_ENGINE="20")
        self.assertEqual(code, 1, line)
        self.assertIn("a PostgreSQL 19 server still runs on new", line)


if __name__ == "__main__":
    unittest.main()
