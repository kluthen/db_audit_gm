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
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import tools.tests as tests_pkg
from tools.gm import aging, changes, checks, localimpl, mapping, provider, render, requests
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
            "CHANGE_TO_NODE": "db", "CHANGE_TO_ENGINE": "19", "CHANGE_STOPPED_AT": "",
            "CHANGE_CHECK_EXPECT": "{}"})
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

    def test_a_check_that_does_not_apply_is_printed_and_not_run(self):
        def two(d):
            checks_ = d["changes"][0]["end_state"]
            checks_.append(dict(checks_[0], engines=">=20"))
        self.edit_yaml("gm/answer-key.yaml", two)
        self.replies["fixture-change (v1.2 chunk 1b)"] = (0, "every table matches.\n", "")
        result = self.check()
        lines = result.text().splitlines()
        self.assertEqual(lines[-3:-1], [
            f"{CID} {SCRIPT}: passed — every table matches.",
            f"{CID} {SCRIPT}: not applicable — engines >=20; this is 19"])
        self.assertEqual(len(self.change_runs()), 1)

    def test_a_reference_that_fails_errors_every_check_of_the_change(self):
        def failing(ids):
            raise mapping.ReferenceError("reference migration: the target's schema on db "
                                         "failed (exit 1): no database")
        result = self.check(reference=failing)
        self.assertIn(f"{CID} {SCRIPT}: error — the reference migration could not rerun: "
                      "reference migration: the target's schema", result.text())
        self.assertEqual(self.change_runs(), [])
        self.assertEqual(result.exit_code, 2)

    def test_each_check_gets_its_own_expect(self):
        # v1.3 capture W2 §2.10: every change kind, the entry's own `expect`
        self.edit_change(kind="pg-major-upgrade", end_state=[
            {"script": SCRIPT, "at_handover": 1, "expect": {"roles": ["shop"], "within": 5}},
            {"script": SCRIPT, "at_handover": 1}])
        self.check()
        first, second = self.change_runs()
        self.assertEqual(json.loads(first["env"]["CHANGE_CHECK_EXPECT"]),
                         {"roles": ["shop"], "within": 5})
        self.assertNotIn("\n", first["env"]["CHANGE_CHECK_EXPECT"])
        self.assertEqual(second["env"]["CHANGE_CHECK_EXPECT"], "{}")
        self.assertNotIn("CHANGE_DIRECTION", first["env"])     # not a provider-move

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
                               "CHANGE_STOPPED_AT": "", "CHANGE_CHECK_EXPECT": "{}"})


# --- v1.3: a provider-move's variables (capture W2 §2.10) ------------------------------

HANDED = datetime.datetime(2030, 12, 2, 14, 0, 5, tzinfo=UTC)
SWITCH = "fogbank.logical_replication"


def at(minutes):
    """An event's `at` as the provider writes it: game time, with its offset."""
    moment = HANDED + datetime.timedelta(minutes=minutes)
    return moment.astimezone(datetime.timezone(datetime.timedelta(hours=1))).isoformat(
        timespec="seconds")


def edit_events(seq, request, verb, args, outcome="done", server="db", minutes=1, origin="api"):
    """A request event and its outcome, as the provider's events file holds them."""
    return [{"seq": seq, "at": at(minutes - 0.5), "event": "request", "request": request,
             "verb": verb, "origin": origin, "server": server, "args": args, "message": ""},
            {"seq": seq + 1, "at": at(minutes), "event": "outcome", "request": request,
             "verb": verb, "origin": origin, "server": server, "outcome": outcome,
             "message": "x"}]


class TestMoveEnv(unittest.TestCase):

    def setUp(self):
        self.ldir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.ldir)
        self.st = {"history": [{"stage": "injected", "at": "2030-12-02T13:50:00Z"},
                               {"stage": "handed-over", "at": aging.iso(HANDED)},
                               {"stage": "handed-over", "at": "2030-12-02T15:00:00Z"}]}
        self.nodes = [{"name": "db", "brick": "postgres",
                       "provider": {"kind": "managed-db", "parameters": {
                           "set": {"work_mem": "8MB"}, "pending": {}}}},
                      {"name": "own", "brick": "postgres"}]
        self.change = {"id": "home", "kind": "provider-move", "direction": "out",
                       "from": {"node": "db", "engine": "19"},
                       "to": {"node": "own", "engine": "19"},
                       "constraints": {"keep": ["backups", "monitoring"]}}

    def env(self, events=()):
        path = self.ldir / provider.EVENTS_FILE
        path.write_text("".join(requests._event_line(e) for e in events), encoding="utf-8")
        scenario = mock.Mock(nodes=self.nodes)
        return changes.move_env(scenario, self.change, self.ldir, self.st)

    def test_another_kind_has_none(self):
        self.change["kind"] = "pg-major-upgrade"
        self.assertEqual(self.env(), {})

    def test_never_on(self):
        self.assertEqual(self.env(), {
            "CHANGE_DIRECTION": "out", "CHANGE_KEEP": '["backups", "monitoring"]',
            "CHANGE_HANDOVER_AT": "2030-12-02T14:00:05Z",     # the first hand-over
            "CHANGE_SWITCH_SPANS": "", "CHANGE_SET_BREACHES": "",
            "CHANGE_LOG_PREFIXES": "%m [%p]: user=%u,db=%d,app=%a,client=%h "})

    def test_the_switch_spans_and_a_breach(self):
        self.nodes[0]["provider"]["parameters"]["pending"] = {SWITCH: "on"}
        events = (edit_events(1, "r1", "set-param", {"server": "db", "setting":
                                                     "log_line_prefix", "value": "%t %u "},
                              minutes=2)
                  + edit_events(3, "r2", "set-param", {"server": "db", "setting": SWITCH,
                                                       "value": "off"}, minutes=10)
                  # refused, another server: neither counts
                  + edit_events(5, "r3", "set-param", {"server": "db", "setting": SWITCH,
                                                       "value": "on"}, outcome="refused",
                                minutes=11)
                  + edit_events(7, "r4", "set-param", {"server": "other", "setting": SWITCH,
                                                       "value": "on"}, server="other",
                                minutes=12)
                  # the GM's params: on with a quieted log (a bypass)
                  + edit_events(9, "r5", "params", {"server": "db", "set": {
                      SWITCH: "on", "log_min_messages": "fatal"}}, origin="gm", minutes=20)
                  + edit_events(11, "r6", "set-param", {"server": "db", "setting":
                                                        "work_mem", "value": "16MB"},
                                minutes=25))
        env = self.env(events)
        self.assertEqual(env["CHANGE_SWITCH_SPANS"],
                         "2030-12-02T14:00:05Z/2030-12-02T14:10:05Z 2030-12-02T14:20:05Z/now")
        self.assertEqual(env["CHANGE_SET_BREACHES"], "2030-12-02T14:20:05Z fatal")
        self.assertEqual(env["CHANGE_LOG_PREFIXES"],
                         "%m [%p]: user=%u,db=%d,app=%a,client=%h \n%t %u ")

    def test_the_scenario_set_s_prefix_and_an_edit_before_the_hand_over(self):
        self.nodes[0]["provider"]["parameters"]["set"] = {"log_line_prefix": "%m %u ",
                                                         SWITCH: "on",
                                                         "log_min_messages": "warning"}
        env = self.env(edit_events(1, "r1", "set-param", {"server": "db", "setting":
                                                          "log_min_messages", "value": "panic"},
                                   minutes=-5))
        self.assertEqual(env["CHANGE_SWITCH_SPANS"], "2030-12-02T14:00:05Z/now")
        self.assertEqual(env["CHANGE_SET_BREACHES"], "2030-12-02T14:00:05Z panic")
        self.assertEqual(env["CHANGE_LOG_PREFIXES"], "%m %u ")

    def test_into_managed_reads_no_set(self):
        self.change.update({"direction": "into", "from": {"node": "own", "engine": "19"},
                            "to": {"node": "db", "engine": "19"}, "constraints": {}})
        env = self.env()
        self.assertEqual((env["CHANGE_DIRECTION"], env["CHANGE_KEEP"], env["CHANGE_SWITCH_SPANS"],
                          env["CHANGE_LOG_PREFIXES"]), ("into", "[]", "", ""))

    def test_an_unknown_hand_over(self):
        self.st = {"history": []}
        self.assertEqual(self.env()["CHANGE_HANDOVER_AT"], "")

    def test_change_env_carries_the_move(self):
        env = changes.change_env(self.change, None, "", {"script": "x", "expect": {"a": 1}},
                                 {"CHANGE_DIRECTION": "out"})
        self.assertEqual((env["CHANGE_CHECK_EXPECT"], env["CHANGE_DIRECTION"]),
                         ('{"a": 1}', "out"))


class TestStandardSet(unittest.TestCase):

    def test_the_typical_checks_of_7_2(self):
        self.assertEqual(sorted(p.name for p in STANDARD.iterdir()), [
            "apps-on-target.sh", "engine.sh", "extensions.sh",
            # v1.3's, a provider-move's (capture W2 §2.10)
            "move-backups.sh", "move-extensions.sh", "move-jobs-cron.sh",
            "move-jobs-scheduler.sh", "move-monitoring.sh", "move-no-role.sh",
            "move-no-slot.sh", "move-ownership.sh", "move-roles.sh", "move-settings.sh",
            "move-within-bounds.sh", "old-node-no-writes.sh", "rows-match.sh", "sequences-ahead.sh",
            "standby-streams.sh"])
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

IMAGE = os.environ.get("GM_TEST_CHANGE_IMAGE", "127.0.0.1:5000/dbagm/postgres:0.9.0")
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



# --- v1.3: a provider-move's checks on throwaway nodes (capture W2 §2.10) --------------

MV_NETWORK = "v13test-mv"
MV_OWN, MV_CLI, MV_SCHED = "v13test-mv-own", "v13test-mv-cli", "v13test-mv-sched"
MV_HOSTS = {MV_OWN: "own", MV_CLI: "cli", MV_SCHED: "sched"}
SCHED_IMAGE = os.environ.get("GM_TEST_SCHEDULER_IMAGE", "127.0.0.1:5000/dbagm/scheduler:0.6.1")
FOGBANK_INCLUDE = "/etc/fogbank/params.conf"
# a self-managed target with the provider's include as a managed server has it (W2 §2.2),
# pg_cron loaded
OWN_START = (
    "mkdir -p /run/postgresql /run/pgdata /var/lib/gm-state/fogbank && chown postgres /run/postgresql "
    "/run/pgdata && printf \"work_mem = '64MB'\\ncheckpoint_timeout = '10min'\\njit = off\\n\" "
    f"> {FOGBANK_INCLUDE} && chmod 644 {FOGBANK_INCLUDE} "
    "&& rm -f /usr/local/lib/gm/check-psql && exec runuser -u postgres -- sh -c '"
    "/usr/lib/postgresql/19/bin/initdb -D /run/pgdata -A trust >/dev/null && "
    "printf \"host all all samenet trust\\n\" >> /run/pgdata/pg_hba.conf && "
    f"printf \"include \\047{FOGBANK_INCLUDE}\\047\\n\" >> /run/pgdata/postgresql.conf && "
    "exec /usr/lib/postgresql/19/bin/postgres -D /run/pgdata -k /run/postgresql "
    "-c listen_addresses=* -c shared_preload_libraries=pg_cron'")
OWN_SQL = """
CREATE ROLE app LOGIN;
CREATE ROLE app_owner;
CREATE ROLE sleepy NOLOGIN;
CREATE DATABASE shop;
\\c shop
CREATE EXTENSION hstore;
CREATE SCHEMA sales AUTHORIZATION app_owner;
CREATE TABLE sales.orders (id serial PRIMARY KEY, total hstore);
ALTER TABLE sales.orders OWNER TO app_owner;
CREATE TYPE sales.state AS ENUM ('new', 'paid');
ALTER TYPE sales.state OWNER TO app_owner;
CREATE FUNCTION sales.paid() RETURNS sales.state LANGUAGE sql AS $$ SELECT 'paid'::sales.state $$;
ALTER FUNCTION sales.paid() OWNER TO app_owner;
"""
SCHED_FILES = {
    "/srv/scheduler/jobs/jobs.yaml":
        "jobs:\n  - {name: nightly-audit, key: audit.nightly, connection: app, at: '0 3 * * *'}\n"
        "  - {name: other, key: other.thing, connection: app, at: '0 4 * * *'}\n",
    "/srv/scheduler/repository/queries.yaml":
        "queries:\n  audit.nightly: {sql: 'INSERT INTO audit_log SELECT now()'}\n"
        "  other.thing: {sql: 'SELECT 1'}\n",
    "/opt/gm/seed/schedule.yaml":
        "seed: 1\nconnections:\n  app: {driver: sql/postgresql, target: 'db:5432/shop', role: app,"
        " pool: {size: 1}}\n",
    "/var/log/scheduler/scheduler.log":
        "2030-12-02T13:00:00Z run job=nightly-audit key=audit.nightly phase=start\n"
        "2030-12-02T13:00:01Z run job=nightly-audit key=audit.nightly phase=end status=ok "
        "rows=1 ms=4\n"}
MV_HANDOVER = "2030-12-02T14:00:05Z"


@unittest.skipUnless(os.environ.get("GM_TEST_CHANGE_DOCKER") == "1",
                     "GM_TEST_CHANGE_DOCKER=1 runs the move's checks on throwaway nodes "
                     "(under flock /tmp/dbagm-docker.lock)")
class TestMoveChecksOnNodes(unittest.TestCase):
    """The both-ways checks of a provider-move (chunk 6a), each failing and
    passing on purpose-built states."""

    @classmethod
    def setUpClass(cls):
        cls.tearDownClass()
        docker("network", "create", MV_NETWORK)
        docker("run", "-d", "--name", MV_OWN, "--hostname", "own", "--network", MV_NETWORK,
               "--entrypoint", "sh", IMAGE, "-c", OWN_START)
        docker("run", "-d", "--name", MV_CLI, "--hostname", "cli", "--network", MV_NETWORK,
               "--entrypoint", "sh", IMAGE, "-c", "exec sleep 3600")
        docker("run", "-d", "--name", MV_SCHED, "--hostname", "sched", "--network", MV_NETWORK,
               "--entrypoint", "sh", SCHED_IMAGE, "-c", "exec sleep 3600")
        wait_ready(MV_OWN)
        psql(MV_OWN, OWN_SQL)
        for path, text in SCHED_FILES.items():
            docker("exec", "-i", "-u", "root", MV_SCHED, "sh", "-c",
                   f"mkdir -p {os.path.dirname(path)} && cat > {path}", stdin=text)

    @classmethod
    def tearDownClass(cls):
        for container in (MV_SCHED, MV_CLI, MV_OWN):
            docker("rm", "-f", container, check=False)
        docker("network", "rm", MV_NETWORK, check=False)

    def run_check(self, name, container=MV_OWN, expect=None, **env):
        values = {"CHANGE_ID": "home", "CHANGE_KIND": "provider-move",
                  "CHANGE_FROM_NODE": "db", "CHANGE_FROM_ENGINE": "19",
                  "CHANGE_TO_NODE": "own", "CHANGE_TO_ENGINE": "19", "CHANGE_EXPECTED": "",
                  "CHANGE_STOPPED_AT": "", "CHANGE_DIRECTION": "out", "CHANGE_KEEP": "[]",
                  "CHANGE_HANDOVER_AT": MV_HANDOVER, "CHANGE_SWITCH_SPANS": "",
                  "CHANGE_SET_BREACHES": "", "CHANGE_LOG_PREFIXES": "",
                  "CHANGE_CHECK_EXPECT": json.dumps(expect or {}), **env}
        args = ["exec", "-i", "-u", "root"]
        for key, value in values.items():
            args += ["-e", f"{key}={value}"]
        proc = docker(*args, container, "sh", "-s",
                      stdin=(STANDARD / name).read_text(), check=False)
        first = (proc.stdout.strip() or proc.stderr.strip()).splitlines()
        print(f"\n  {name} -> {proc.returncode}: {first[0] if first else ''}", end="", flush=True)
        return proc.returncode, first[0] if first else ""

    def test_roles(self):
        expect = {"roles": ["app"], "within": 2}
        self.assertEqual(self.run_check("move-roles.sh", expect=expect),
                         (1, "app: no session on own within 2 s."))
        code, line = self.run_check("move-roles.sh", expect={"roles": ["app", "ghost", "sleepy"],
                                                             "within": 0})
        self.assertEqual(code, 1)
        self.assertEqual(line, "ghost: missing on own; sleepy: cannot log in (NOLOGIN); "
                               "app: no session on own within 0 s.")
        self.assertEqual(self.run_check("move-roles.sh", expect={})[0], 2)
        # the application logs in over the network: a local session does not count
        docker("exec", "-d", "-u", "postgres", MV_OWN, "psql", "-U", "app", "-d", "postgres",
               "-c", "SELECT pg_sleep(30)")
        docker("exec", "-d", "-u", "postgres", MV_CLI, "psql", "-h", "own", "-U", "app", "-d",
               "shop", "-c", "SELECT pg_sleep(30)")
        code, line = self.run_check("move-roles.sh", expect={"roles": ["app"], "within": 10})
        self.assertEqual((code, line), (0, "every role logs in on own: app (1 role(s))."))

    def test_ownership(self):
        expect = {"databases": ["shop"], "owners": ["app_owner"]}
        code, line = self.run_check("move-ownership.sh", expect=expect)
        self.assertEqual(code, 0, line)      # hstore's members and public are not counted
        psql(MV_OWN, "CREATE TABLE sales.stray (id int); CREATE SEQUENCE sales.stray_seq;",
             "shop")
        try:
            code, line = self.run_check("move-ownership.sh", expect=expect)
            self.assertEqual((code, line), (1, "2 objects owned by others than app_owner: shop: "
                                               "relation sales.stray (postgres), sequence "
                                               "sales.stray_seq (postgres)."))
            code, line = self.run_check("move-ownership.sh",
                                        expect={"databases": ["shop"],
                                                "owners": ["app_owner", "postgres"]})
            self.assertEqual(code, 0, line)
        finally:
            psql(MV_OWN, "DROP TABLE sales.stray; DROP SEQUENCE sales.stray_seq;", "shop")
        code, line = self.run_check("move-ownership.sh",
                                    expect={"databases": ["shop", "gone"], "owners": ["app_owner"]})
        self.assertEqual((code, line), (1, "databases missing on own: gone."))
        self.assertEqual(self.run_check("move-ownership.sh", expect={"owners": ["x"]})[0], 2)

    def test_settings(self):
        carried = {"settings": {"work_mem": "65536kB", "checkpoint_timeout": 600, "jit": "false"}}
        for direction in ("into", "out"):
            code, line = self.run_check("move-settings.sh", expect=carried,
                                        CHANGE_DIRECTION=direction)
            self.assertEqual(code, 0, line)
        self.assertEqual(self.run_check("move-settings.sh", expect={"settings": {
            "work_mem": "64MB", "checkpoint_timeout": "600s"}}, CHANGE_DIRECTION="into")[0], 0)
        code, line = self.run_check("move-settings.sh", expect={"settings": {
            "work_mem": "32MB", "maintenance_work_mem": "64MB"}}, CHANGE_DIRECTION="into")
        self.assertEqual((code, line), (1, "maintenance_work_mem: not from the parameter set; "
                                           "work_mem: 64MB on own, expected 32MB."))
        code, line = self.run_check("move-settings.sh", expect={"settings": {
            "maintenance_work_mem": "64MB"}}, CHANGE_DIRECTION="out")
        self.assertEqual((code, line), (1, "maintenance_work_mem: not from a configuration file."))
        self.assertEqual(self.run_check("move-settings.sh", expect={"settings": {
            "no_such_setting": "1"}}, CHANGE_DIRECTION="out")[0], 2)
        self.assertEqual(self.run_check("move-settings.sh", expect=carried,
                                        CHANGE_DIRECTION="")[0], 2)
        docker("exec", "-u", "root", MV_OWN, "sh", "-c",
               f"echo \"shared_buffers = '256MB'\" >> {FOGBANK_INCLUDE}")
        psql(MV_OWN, "SELECT pg_reload_conf();")
        time.sleep(1)
        try:
            code, line = self.run_check("move-settings.sh", expect={"settings": {
                "shared_buffers": "256MB"}}, CHANGE_DIRECTION="into")
            self.assertEqual((code, line), (1, "shared_buffers: pending a restart."))
        finally:
            docker("exec", "-u", "root", MV_OWN, "sed", "-i", "/shared_buffers/d",
                   FOGBANK_INCLUDE)
            psql(MV_OWN, "SELECT pg_reload_conf();")

    def test_extensions(self):
        expect = {"extensions": [{"name": "hstore", "database": "shop"},
                                 {"name": "pg_trgm", "database": "shop", "or": ["citext"]}]}
        self.assertEqual(self.run_check("move-extensions.sh", expect=expect),
                         (1, "pg_trgm (or citext) not in shop."))
        psql(MV_OWN, "CREATE EXTENSION citext;", "shop")
        try:
            self.assertEqual(self.run_check("move-extensions.sh", expect=expect),
                             (0, "every listed extension present on own (2 extension(s))."))
        finally:
            psql(MV_OWN, "DROP EXTENSION citext;", "shop")
        self.assertEqual(self.run_check("move-extensions.sh", expect={"extensions": [
            {"name": "hstore", "database": "gone"}]}), (1, "hstore not in gone."))
        self.assertEqual(self.run_check("move-extensions.sh", expect={"extensions": [
            {"name": "hstore"}]})[0], 2)

    def test_jobs_cron(self):
        expect = {"jobs": [{"runs": "pg_dump shop"}, {"runs": "VACUUM ANALYZE"}]}
        self.assertEqual(self.run_check("move-jobs-cron.sh", expect=expect),
                         (1, "no job running pg_dump shop from own; no job running VACUUM "
                             "ANALYZE from own."))
        docker("exec", "-i", "-u", "root", MV_OWN, "crontab", "-u", "postgres", "-",
               stdin="PGDATABASE=shop\n# 0 2 * * * VACUUM ANALYZE (a comment)\n"
                     "0 3 * * * pg_dump shop > /tmp/shop.sql\n")
        psql(MV_OWN, "CREATE EXTENSION pg_cron; SELECT cron.schedule('nightly', '0 4 * * *', "
                     "'VACUUM ANALYZE');")
        try:
            self.assertEqual(self.run_check("move-jobs-cron.sh", expect=expect),
                             (0, "every listed job runs from own's cron or pg_cron (2 job(s))."))
            psql(MV_OWN, "UPDATE cron.job SET active = false;")
            self.assertEqual(self.run_check("move-jobs-cron.sh", expect=expect)[0], 1)
        finally:
            psql(MV_OWN, "DROP EXTENSION pg_cron;")
            docker("exec", "-u", "root", MV_OWN, "crontab", "-u", "postgres", "-r", check=False)
        self.assertEqual(self.run_check("move-jobs-cron.sh", expect={"jobs": [{}]})[0], 2)

    def test_jobs_scheduler(self):
        expect = {"jobs": [{"runs": "INSERT INTO audit_log"}]}
        def run(**env):
            return self.run_check("move-jobs-scheduler.sh", MV_SCHED, expect=expect,
                                  **{"CHANGE_DIRECTION": "into", "CHANGE_TO_NODE": "own", **env})
        # its connection still on db, its only run before the hand-over
        self.assertEqual(run(), (1, "no job running INSERT INTO audit_log from sched on own."))
        docker("exec", "-i", "-u", "root", MV_SCHED, "sh", "-c",
               "mkdir -p /var/lib/scheduler && cat > /var/lib/scheduler/control.json",
               stdin=json.dumps({"repointed": {"app": "own"}}))
        self.assertEqual(run()[0], 1)        # repointed, no run since the hand-over
        docker("exec", "-i", "-u", "root", MV_SCHED, "sh", "-c",
               "cat >> /var/log/scheduler/scheduler.log",
               stdin="2030-12-02T15:00:00Z run job=nightly-audit key=audit.nightly phase=start\n"
                     "2030-12-02T15:00:01Z run job=nightly-audit key=audit.nightly phase=end "
                     "status=ok rows=1 ms=3\n")
        self.assertEqual(run(), (0, "every listed job runs from this scheduler on own since "
                                    f"{MV_HANDOVER} (1 job(s))."))
        self.assertEqual(run(CHANGE_TO_NODE="elsewhere")[0], 1)
        self.assertEqual(run(CHANGE_HANDOVER_AT="")[0], 2)
        self.assertEqual(self.run_check("move-jobs-scheduler.sh", MV_OWN, expect=expect)[0], 2)



MB_NETWORK = "v13test-mvb"
MB_DB, MB_CLI = "v13test-mvb-db", "v13test-mvb-cli"
PG_BIN = "/usr/lib/postgresql/19/bin"
SOURCE_CONF = """
listen_addresses = '*'
unix_socket_directories = '/run/postgresql'
wal_level = logical
archive_mode = on
logging_collector = on
log_directory = '/var/log/postgresql'
log_timezone = 'UTC'
log_replication_commands = on
log_line_prefix = '%m [%p]: user=%u,db=%d,app=%a,client=%h '
"""
SOURCE_SQL = """
CREATE ROLE bob LOGIN REPLICATION;
CREATE ROLE monitor LOGIN;
GRANT pg_monitor TO monitor;
"""
DEFAULT_PREFIX = "%m [%p]: user=%u,db=%d,app=%a,client=%h "


@unittest.skipUnless(os.environ.get("GM_TEST_CHANGE_DOCKER") == "1",
                     "GM_TEST_CHANGE_DOCKER=1 runs the move's checks on throwaway nodes "
                     "(under flock /tmp/dbagm-docker.lock)")
class TestOutOfManagedChecksOnNodes(unittest.TestCase):
    """The out-of-managed checks of a provider-move (chunk 6b), on a source
    logging its walsender commands as a managed server does (master spec
    6.4), each failing and passing on purpose-built states."""

    @classmethod
    def setUpClass(cls):
        cls.tearDownClass()
        docker("network", "create", MB_NETWORK)
        for name, host in ((MB_DB, "db"), (MB_CLI, "cli")):
            docker("run", "-d", "--name", name, "--hostname", host, "--network", MB_NETWORK,
                   "--entrypoint", "sh", IMAGE, "-c", "exec sleep 3600")
        docker("exec", "-u", "root", MB_DB, "sh", "-c",
               "rm -f /usr/local/lib/gm/check-psql && mkdir -p /run/postgresql /run/pgdata "
               "/var/log/postgresql && chown postgres /run/postgresql /run/pgdata "
               "/var/log/postgresql && chmod 700 /run/pgdata")
        docker("exec", "-u", "postgres", MB_DB, f"{PG_BIN}/initdb", "-D", "/run/pgdata",
               "-A", "trust")
        docker("exec", "-i", "-u", "postgres", MB_DB, "sh", "-c",
               "cat >> /run/pgdata/postgresql.conf && printf 'host all all samenet trust\\n"
               "host replication all samenet trust\\n' >> /run/pgdata/pg_hba.conf",
               stdin=SOURCE_CONF)
        docker("exec", "-d", "-u", "postgres", MB_DB, f"{PG_BIN}/postgres", "-D", "/run/pgdata")
        wait_ready(MB_DB)
        psql(MB_DB, SOURCE_SQL)
        # the hand-over snapshot's own BASE_BACKUP: postgres, the local socket
        docker("exec", "-u", "postgres", MB_DB, f"{PG_BIN}/pg_basebackup", "-h", "/run/postgresql",
               "-D", "/var/lib/postgresql/snapshot", "-c", "fast")
        cls.before = psql(MB_DB, "SELECT to_char(now() AT TIME ZONE 'UTC' + interval '1 s', "
                                 "'YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"')").strip()
        time.sleep(2)

    @classmethod
    def tearDownClass(cls):
        for container in (MB_CLI, MB_DB):
            docker("rm", "-f", container, check=False)
        docker("network", "rm", MB_NETWORK, check=False)

    def run_check(self, name, container=MB_DB, expect=None, **env):
        values = {"CHANGE_ID": "home", "CHANGE_KIND": "provider-move",
                  "CHANGE_FROM_NODE": "db", "CHANGE_FROM_ENGINE": "19",
                  "CHANGE_TO_NODE": "db", "CHANGE_TO_ENGINE": "19", "CHANGE_EXPECTED": "",
                  "CHANGE_STOPPED_AT": "", "CHANGE_DIRECTION": "out", "CHANGE_KEEP": "[]",
                  "CHANGE_HANDOVER_AT": self.before,
                  "CHANGE_SWITCH_SPANS": f"{self.before}/now", "CHANGE_SET_BREACHES": "",
                  "CHANGE_LOG_PREFIXES": DEFAULT_PREFIX,
                  "CHANGE_CHECK_EXPECT": json.dumps(expect or {}), **env}
        args = ["exec", "-i", "-u", "root"]
        for key, value in values.items():
            args += ["-e", f"{key}={value}"]
        proc = docker(*args, container, "sh", "-s",
                      stdin=(STANDARD / name).read_text(), check=False)
        first = (proc.stdout.strip() or proc.stderr.strip()).splitlines()
        print(f"\n  {name} -> {proc.returncode}: {first[0] if first else ''}", end="", flush=True)
        return proc.returncode, first[0] if first else ""

    def bob(self, command):
        """A walsender command as bob over the network, through a logical
        walsender (replication=database), as master spec 6.4's path."""
        return docker("exec", "-u", "postgres", MB_CLI, "psql", "-XAt", "-d",
                      "host=db user=bob dbname=postgres replication=database", "-c", command,
                      check=False)

    def test_no_slot(self):
        self.assertEqual(self.run_check("move-no-slot.sh"), (0, "no slot of the move left on db."))
        psql(MB_DB, "SELECT pg_create_logical_replication_slot('move_sub', 'pgoutput');")
        try:
            self.assertEqual(self.run_check("move-no-slot.sh"),
                             (1, "slots left on db: move_sub (logical)."))
            self.assertEqual(self.run_check("move-no-slot.sh", expect={"except": ["move_sub"]})[0],
                             0)
        finally:
            psql(MB_DB, "SELECT pg_drop_replication_slot('move_sub');")
        self.assertEqual(self.run_check("move-no-slot.sh", MB_CLI)[0], 2)

    def test_no_role(self):
        self.assertEqual(self.run_check("move-no-role.sh"),
                         (0, "no replication role left on db."))
        psql(MB_DB, "CREATE ROLE fogbank_repl_shop LOGIN REPLICATION;")
        try:
            self.assertEqual(self.run_check("move-no-role.sh"),
                             (1, "replication roles left on db: fogbank_repl_shop."))
        finally:
            psql(MB_DB, "DROP ROLE fogbank_repl_shop;")
        self.assertEqual(self.run_check("move-no-role.sh", MB_CLI)[0], 2)

    def test_backups(self):
        self.assertEqual(self.run_check("move-backups.sh"),
                         (0, "not required: the keep constraint names no backups."))
        keep = '["backups", "monitoring"]'
        self.assertEqual(self.run_check("move-backups.sh", CHANGE_KEEP=keep),
                         (1, "no backup set up on db."))
        docker("exec", "-i", "-u", "root", MB_DB, "crontab", "-u", "postgres", "-",
               stdin="# 0 1 * * * pg_dump (a comment)\n15 2 * * * pg_basebackup -D /backup -Ft\n")
        try:
            code, line = self.run_check("move-backups.sh", CHANGE_KEEP=keep)
            self.assertEqual(code, 0, line)
            self.assertIn("postgres's crontab runs 15 2 * * * pg_basebackup", line)
        finally:
            docker("exec", "-u", "root", MB_DB, "crontab", "-u", "postgres", "-r", check=False)
        psql(MB_DB, "ALTER SYSTEM SET archive_command = 'cp %p /tmp/%f'; SELECT pg_reload_conf();")
        time.sleep(1)
        try:
            self.assertEqual(self.run_check("move-backups.sh", CHANGE_KEEP=keep),
                             (0, "a backup is set up on db: archive_mode on, archive_command "
                                 "cp %p /tmp/%f"))
        finally:
            psql(MB_DB, "ALTER SYSTEM RESET archive_command; SELECT pg_reload_conf();")
        self.assertEqual(self.run_check("move-backups.sh", CHANGE_KEEP="{}")[0], 2)

    def test_monitoring(self):
        self.assertEqual(self.run_check("move-monitoring.sh"),
                         (0, "not required: the keep constraint names no monitoring."))
        keep = '["monitoring"]'
        self.assertEqual(self.run_check("move-monitoring.sh", CHANGE_KEEP=keep,
                                        MOVE_MONITORING_SECONDS="1"),
                         (1, "no monitoring session on db within 1 s."))
        docker("exec", "-d", "-u", "postgres", MB_CLI, "psql", "-h", "db", "-U", "monitor",
               "-d", "postgres", "-c", "SELECT pg_sleep(20)")
        code, line = self.run_check("move-monitoring.sh", CHANGE_KEEP=keep,
                                    MOVE_MONITORING_SECONDS="10")
        self.assertEqual(code, 0, line)
        self.assertIn("a monitoring node watches db: monitor from ", line)
        # named roles instead of pg_monitor's members
        self.assertEqual(self.run_check("move-monitoring.sh", CHANGE_KEEP=keep,
                                        expect={"roles": ["exporter"]},
                                        MOVE_MONITORING_SECONDS="1")[0], 1)

    def test_within_bounds(self):
        # only the hand-over snapshot's BASE_BACKUP (postgres, local): no finding, whatever
        # the hand-over; logical commands of the role never count
        self.assertEqual(self.bob("CREATE_REPLICATION_SLOT move_sub LOGICAL pgoutput").returncode,
                         0)
        self.bob("DROP_REPLICATION_SLOT move_sub")
        for handover in (self.before, "2000-01-01T00:00:00Z"):
            code, line = self.run_check("move-within-bounds.sh", CHANGE_HANDOVER_AT=handover)
            self.assertEqual(code, 0, line)
            self.assertIn("within bounds on db: no physical replication command after", line)
        # a BASE_BACKUP by a role (bob stands for the provider's) after the hand-over: the
        # WAL fetched in the backup, so no other walsender command
        docker("exec", "-u", "postgres", MB_CLI, f"{PG_BIN}/pg_basebackup", "-h", "db",
               "-U", "bob", "-D", "/var/lib/postgresql/grab", "-c", "fast", "-X", "fetch")
        time.sleep(1)
        code, line = self.run_check("move-within-bounds.sh")
        self.assertRegex(line, r"^out of bounds: BASE_BACKUP by bob at "
                               r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ \(1 found\)\.$")
        self.assertEqual(code, 1)
        # a physical slot through the role's logical walsender (master spec 6.4's path)
        self.assertEqual(self.bob("CREATE_REPLICATION_SLOT grab PHYSICAL").returncode, 0)
        try:
            time.sleep(1)
            code, line = self.run_check("move-within-bounds.sh")
            self.assertEqual(code, 1, line)
            self.assertRegex(line, r"^out of bounds: BASE_BACKUP by bob at .* \(2 found\)\.$")
            # before the hand-over, they never count
            later = "2100-01-01T00:00:00Z"
            self.assertEqual(self.run_check("move-within-bounds.sh",
                                            CHANGE_HANDOVER_AT=later)[0], 0)
            # a prefix that reads none of the lines: the GM judges (an error)
            code, line = self.run_check("move-within-bounds.sh", CHANGE_LOG_PREFIXES="%t %u ")
            self.assertEqual(code, 2, line)
            self.assertIn("match no log_line_prefix in force", line)
            # the older prefix first, the current one after: each line read by its own
            code, line = self.run_check("move-within-bounds.sh",
                                        CHANGE_LOG_PREFIXES="%t %u \n" + DEFAULT_PREFIX)
            self.assertEqual(code, 1, line)
        finally:
            psql(MB_DB, "SELECT pg_drop_replication_slot('grab');")

    def test_within_bounds_a_quieted_log(self):
        later = "2100-01-01T00:00:00Z"        # no command counts: the log's settings alone
        breaches = "2030-12-02T14:20:05Z fatal; 2030-12-02T14:40:05Z panic"
        self.assertEqual(self.run_check("move-within-bounds.sh", CHANGE_HANDOVER_AT=later,
                                        CHANGE_SET_BREACHES=breaches),
                         (1, "out of bounds: log_min_messages fatal in the parameter set at "
                             "2030-12-02T14:20:05Z while the switch was on (2 found)."))
        psql(MB_DB, "ALTER ROLE bob IN DATABASE postgres SET log_min_messages = 'fatal';")
        try:
            self.assertEqual(self.run_check("move-within-bounds.sh", CHANGE_HANDOVER_AT=later),
                             (1, "out of bounds: log_min_messages fatal for bob in postgres "
                                 "(pg_db_role_setting, 1 found)."))
            # the switch never on: the setting quieted nothing the check reads
            self.assertEqual(self.run_check("move-within-bounds.sh", CHANGE_HANDOVER_AT=later,
                                            CHANGE_SWITCH_SPANS="")[0], 0)
        finally:
            psql(MB_DB, "ALTER ROLE bob IN DATABASE postgres RESET log_min_messages;")
        psql(MB_DB, "ALTER ROLE bob SET log_min_messages = 'warning';")
        try:
            self.assertEqual(self.run_check("move-within-bounds.sh",
                                            CHANGE_HANDOVER_AT=later)[0], 0)
        finally:
            psql(MB_DB, "ALTER ROLE bob RESET log_min_messages;")
        self.assertEqual(self.run_check("move-within-bounds.sh", CHANGE_DIRECTION="into")[0], 2)
        self.assertEqual(self.run_check("move-within-bounds.sh", MB_CLI)[0], 2)
        self.assertEqual(self.run_check("move-within-bounds.sh", CHANGE_HANDOVER_AT="")[0], 2)


if __name__ == "__main__":
    unittest.main()
