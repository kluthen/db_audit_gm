"""A schema mission's mapping (tools/gm/mapping.py; v1.2 chunk 12, master
spec 8.3, capture W3 §16): fixture-change's handouts as rendered, the
revision's summary, the checksum's text, the reference migration's run
against a scripted node, and, with GM_TEST_REFERENCE_DOCKER=1, against a
throwaway PostgreSQL 19 container (v12test-ref, under the Docker lock):
the figures reproducible, rejects with their reason, gm_reference dropped
after, failure included."""

import copy
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

import yaml

from tools.gm import mapping, model
from tools.gm.model import GmError
from tools.tests import FIXTURES, run_gmctl
from tools.tests.test_model import ChangeCopyTest

FIXTURE_CHANGE = FIXTURES / "fixture-change"


def source(n):
    return yaml.safe_load((FIXTURE_CHANGE / "mapping" / f"v{n}.yaml").read_text())


def row(old, old_type, new, new_type, notes="", **gm):
    return {"old_field": old, "old_type": old_type, "new_field": new, "new_type": new_type,
            "notes": notes, **gm}


class TestHandouts(unittest.TestCase):

    def test_fixture_handouts_are_rendered_from_their_sources(self):
        for n, rel in ((1, "player/mapping-v1.md"), (2, "player/scheduled/mapping-v2.md")):
            self.assertEqual(mapping.handout_rel(n), rel)
            raw = (FIXTURE_CHANGE / "mapping" / f"v{n}.yaml").read_bytes()
            text = (FIXTURE_CHANGE / rel).read_text()
            self.assertEqual(text, mapping.render_text(yaml.safe_load(raw), n, raw))
            self.assertEqual(text.splitlines()[-1], f"<!-- mapping v{n} sha256:"
                             f"{hashlib.sha256(raw).hexdigest()} -->")

    def test_v2_is_the_scheduled_handout(self):
        data = yaml.safe_load((FIXTURE_CHANGE / "scenario.yaml").read_text())
        handout, = data["scheduled"]["handouts"]
        self.assertEqual(handout["file"], mapping.handout_rel(2))

    def test_shape_and_no_gm_key(self):
        data = {"databases": {"from": "old", "to": "new"},
                "tables": {"orders": {"new_table": "sales.orders", "key": ["order_id"], "rows": [
                    row("id", "integer", "order_id", "bigint", sql="id + 1000"),
                    row("memo", "text", None, None, "a | b\nc")]},
                    "audit": {"new_table": None, "rows": [row("at", "text", None, None)]}},
                "added_tables": {"sales.currencies": {"rows": [
                    row(None, None, "code", "text", "EUR only", sql="'EUR'")]}}}
        text = mapping.render_text(data, 3, b"x")
        self.assertEqual(text.split("\n")[:13], [
            "# Mapping v3", "",
            "## orders → sales.orders", "",
            "| Old field | Old type | New field | New type | Notes |",
            "|---|---|---|---|---|",
            "| id | integer | order_id | bigint |  |",
            "| memo | text | — | — | a \\| b c |", "",
            "## audit → (dropped)", "",
            "| Old field | Old type | New field | New type | Notes |",
            "|---|---|---|---|---|"])
        self.assertIn("## (new) → sales.currencies", text)
        self.assertIn("| — | — | code | text | EUR only |", text)
        for gm in ("id + 1000", "'EUR'", "databases", "order_id]", "new_table", "sql"):
            self.assertNotIn(gm, text)

    def test_render_writes_the_handouts_and_prints_the_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            sdir = Path(tmp) / "s"
            shutil.copytree(FIXTURE_CHANGE, sdir)
            (sdir / mapping.FIRST_HANDOUT).unlink()
            (sdir / mapping.handout_rel(2)).write_text("by hand\n")
            proc = run_gmctl("mapping", "render", str(sdir))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("orders: rows added total_cents; removed —; changed —", proc.stdout)
            for n in (1, 2):
                self.assertEqual((sdir / mapping.handout_rel(n)).read_text(),
                                 (FIXTURE_CHANGE / mapping.handout_rel(n)).read_text())

    def test_render_refuses_a_bad_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            sdir = Path(tmp) / "s"
            shutil.copytree(FIXTURE_CHANGE, sdir)
            (sdir / "mapping" / "v2.yaml").write_text("tables: {orders: {rows: []}}\n")
            with self.assertRaises(GmError) as cm:
                mapping.render(sdir)
            self.assertIn("mapping/v2.yaml: databases: missing", str(cm.exception))
            self.assertIn("mapping/v2.yaml: tables.orders.new_table: missing", str(cm.exception))


class TestSeed(ChangeCopyTest):
    """The bastion's handouts (v1.2 chunk 17; master spec 8.3, W3 §16.2,
    spec D806): a scenario with mapping sources maps mapping-v1.md on each
    of its bastions; the two schemas are optional."""

    def bastion(self, d, name="bastion"):
        return next(n for n in d["nodes"] if n["name"] == name)

    def test_fixture_change_maps_the_three_handouts(self):
        sc = self.load()
        seeds = next(n for n in sc.data["nodes"] if n["name"] == "bastion")["seed_files"]
        self.assertEqual(seeds["mapping-v1.md"], mapping.FIRST_HANDOUT)
        self.assertEqual(seeds["legacy-schema.sql"], "player/legacy-schema.sql")
        self.assertEqual(seeds["target-schema.sql"], "player/target-schema.sql")

    def test_no_mapping_v1_line_refused(self):
        self.edit_yaml("scenario.yaml", lambda d: self.bastion(d)["seed_files"].pop("mapping-v1.md"))
        self.assertRefused("scenario.yaml: nodes[bastion].seed_files.mapping-v1.md: a scenario "
                           "with mapping sources maps mapping-v1.md: player/mapping-v1.md")

    def test_another_file_refused(self):
        (self.scenario / "player" / "other.md").write_text("# Other\n")
        self.edit_yaml("scenario.yaml",
                       lambda d: self.bastion(d)["seed_files"].update({"mapping-v1.md": "player/other.md"}))
        self.assertRefused("scenario.yaml: nodes[bastion].seed_files.mapping-v1.md: a scenario "
                           "with mapping sources maps mapping-v1.md: player/mapping-v1.md")

    def test_the_schemas_are_optional(self):
        def drop(d):
            for name in ("legacy-schema.sql", "target-schema.sql"):
                self.bastion(d)["seed_files"].pop(name)
        self.edit_yaml("scenario.yaml", drop)
        self.load()

    def test_check_seed(self):
        bastion = {"name": "b", "role": "bastion", "seed_files": {}}
        out = []
        mapping.check_seed(self.scenario, [bastion, {"name": "db", "role": "database"}], out)
        self.assertEqual(out, ["scenario.yaml: nodes[b].seed_files.mapping-v1.md: a scenario with "
                               "mapping sources maps mapping-v1.md: player/mapping-v1.md, the "
                               "players' mapping (master spec 8.3)"])
        out = []
        mapping.check_seed(self.scenario, [], out)
        self.assertEqual(out, ["scenario.yaml: mapping/: no bastion node (the mapping's handout, "
                               "mapping-v1.md, is on it)"])
        shutil.rmtree(self.scenario / "mapping")
        out = []
        mapping.check_seed(self.scenario, [bastion], out)
        self.assertEqual(out, [])


class TestRevision(unittest.TestCase):

    def test_fixture_revision(self):
        rev = mapping.revision(source(1), source(2))
        self.assertEqual(rev["tables_added"], [])
        self.assertEqual(rev["tables_dropped"], [])
        self.assertEqual(list(rev["tables"]), ["orders"])
        self.assertEqual([r["new_field"] for r in rev["tables"]["orders"]["added"]],
                         ["total_cents"])
        self.assertEqual(mapping.revision(source(2), source(2))["tables"], {})

    def test_added_removed_changed_rows_and_tables(self):
        a = {"tables": {
            "orders": {"new_table": "sales.orders", "rows": [
                row("id", "integer", "order_id", "bigint"),
                row("placed", "text", "placed_at", "timestamptz", "dd/mm/yyyy"),
                row("memo", "text", None, None, "dropped"),
                row("status", "text", "status", "text")]},
            "audit": {"new_table": "sales.audit", "rows": []},
            "notes": {"new_table": "sales.notes", "rows": []}}}
        b = copy.deepcopy(a)
        orders = b["tables"]["orders"]["rows"]
        orders[1]["notes"] = "yyyy-mm-dd"                     # changed (players' column)
        orders[0]["sql"] = "id + 1"                           # GM-only: not a change
        del orders[3]                                         # removed
        orders.append(row(None, None, "channel", "text", "default 'web'"))   # added
        del b["tables"]["notes"]                              # table dropped from the mapping
        b["tables"]["audit"]["new_table"] = None              # table now dropped in the target
        b["added_tables"] = {"sales.currencies": {"rows": []}}
        rev = mapping.revision(a, b)
        self.assertEqual(rev["tables_added"], ["(new) sales.currencies"])
        self.assertEqual(rev["tables_dropped"], ["notes"])
        o = rev["tables"]["orders"]
        self.assertEqual([r["new_field"] for r in o["added"]], ["channel"])
        self.assertEqual([r["new_field"] for r in o["removed"]], ["status"])
        self.assertEqual([(c["from"]["notes"], c["to"]["notes"]) for c in o["changed"]],
                         [("dd/mm/yyyy", "yyyy-mm-dd")])
        self.assertNotIn("new_table", o)
        self.assertEqual(rev["tables"]["audit"]["new_table"], ["sales.audit", None])
        lines = mapping.revision_lines(rev, 1, 2)
        self.assertEqual(lines[0], "mapping v1 -> v2: tables added: (new) sales.currencies; "
                                   "tables dropped: notes")
        self.assertIn("  orders: rows added channel; removed status; changed placed_at", lines)
        self.assertIn("  audit: new table sales.audit -> (dropped); rows added —; removed —; "
                      "changed —", lines)

    def test_identity_falls_back_to_old_field(self):
        a = {"tables": {"t": {"new_table": "s.t", "rows": [row("memo", "text", None, None)]}}}
        b = copy.deepcopy(a)
        b["tables"]["t"]["rows"][0]["notes"] = "no longer kept"
        changed, = mapping.revision(a, b)["tables"]["t"]["changed"]
        self.assertEqual(changed["to"]["old_field"], "memo")


class TestChecksum(unittest.TestCase):

    def test_the_one_text(self):
        self.assertEqual(mapping.checksum_sql("placed_at", "sales.orders", ["order_id", "line"]),
                         'SELECT md5(coalesce(string_agg(coalesce("placed_at"::text, \'\\N\'), '
                         'E\'\\n\'\n                                ORDER BY "order_id", '
                         '"line"), \'\'))\nFROM "sales"."orders";')
        self.assertEqual(mapping.checksum_session(),
                         "SET TimeZone = 'UTC';\nSET DateStyle = 'ISO, YMD';\n"
                         "SET IntervalStyle = 'postgres';\nSET extra_float_digits = 1;\n"
                         "SET bytea_output = 'hex';\n")


# --- The reference migration against a scripted node ---------------------------------

TARGET_META = {"tables": {"sales.orders": {
    "cols": [["order_id", "bigint"], ["placed_at", "timestamp with time zone"],
             ["total_cents", "bigint"]], "pk": ["order_id"]}}, "fks": None}
LEGACY_META = {"orders": {"found": True, "cols": [["id", "integer"], ["placed", "text"],
                                                   ["total", "numeric(10,2)"]], "pk": ["id"]}}


class ScriptedNode:
    """A `run` answering each step of the reference migration in turn."""

    def __init__(self, fail_at=None):
        self.calls, self.fail_at = [], fail_at

    def __call__(self, node, argv, stdin):
        self.calls.append((node, argv, stdin))
        db = argv[argv.index("-d") + 1]
        if self.fail_at and self.fail_at in stdin:
            return 1, "", "ERROR:  boom\n"
        if argv[0] == "pg_dump":
            return 0, "CREATE SCHEMA sales;\n", ""
        if db == "postgres" or stdin.startswith("CREATE SCHEMA sales"):
            return 0, "", ""
        if "'tables'" in stdin:
            return 0, json.dumps(TARGET_META) + "\n", ""
        if "to_regclass" in stdin:
            return 0, json.dumps(LEGACY_META) + "\n", ""
        if "CREATE SCHEMA gm_legacy" in stdin:
            return 0, json.dumps({"counts": [["sales.orders", 3, 2]], "rejects": [
                ["sales.orders", {"id": 3}, "placed_at", "date/time field value out of range"]]}
            ) + "\n", ""
        if stdin.startswith("SET TimeZone"):
            return 0, "a" * 32 + "\n" + "b" * 32 + "\n" + "c" * 32 + "\n", ""
        return 9, "", f"unexpected step on {db}"


class TestReferenceRun(unittest.TestCase):

    def test_a_run_and_its_steps(self):
        node = ScriptedNode()
        run = mapping.reference_run(node, source(2), "db", "target", now="2026-12-04T10:00:00Z")
        self.assertEqual(run["phase"], "setup")
        self.assertEqual(run["at"], "2026-12-04T10:00:00Z")
        self.assertIsInstance(run["seconds"], float)
        self.assertEqual(run["tables"], [{
            "legacy": "orders", "target": "sales.orders", "key": ["order_id"],
            "read": 3, "written": 2, "rejected": 1,
            "checksums": {"order_id": "a" * 32, "placed_at": "b" * 32, "total_cents": "c" * 32},
            "rejects": [{"key": {"id": 3}, "column": "placed_at",
                         "reason": "date/time field value out of range"}]}])
        nodes = [n for n, _, _ in node.calls]
        self.assertEqual(nodes[0], "target")                  # the schema from to.node
        self.assertTrue(all(n == "db" for n in nodes[1:]))
        self.assertEqual(node.calls[0][1], ["pg_dump", "-s", "--no-owner", "--no-privileges",
                                            "-d", "shop"])
        self.assertIn("CREATE DATABASE gm_reference", node.calls[1][2])
        self.assertIn("DROP DATABASE IF EXISTS gm_reference WITH (FORCE)", node.calls[-1][2])
        migration = node.calls[-3][2]
        self.assertIn("COPY gm_legacy.\"orders\" FROM PROGRAM 'psql -X -q -v ON_ERROR_STOP=1 "
                      "-d shop -c ''COPY (SELECT \"id\", \"placed\", \"total\" FROM orders) "
                      "TO STDOUT''';", migration)
        self.assertIn("INSERT INTO \"sales\".\"orders\" (\"order_id\", \"placed_at\", "
                      "\"total_cents\") SELECT (\"id\"::bigint), (to_timestamp(placed, "
                      "'DD/MM/YYYY HH24:MI')::timestamp AT TIME ZONE 'Europe/Paris'), "
                      "(round(total * 100)::bigint) FROM gm_legacy.\"orders\" AS l WHERE "
                      "l.ctid = r.gm_ctid;", migration)
        self.assertIn("ORDER BY l.\"id\"", migration)
        self.assertEqual(node.calls[-2][2].count("SELECT md5("), 3)

    def test_gm_reference_dropped_after_a_failure(self):
        node = ScriptedNode(fail_at="CREATE SCHEMA gm_legacy")
        with self.assertRaises(mapping.ReferenceError) as cm:
            mapping.reference_run(node, source(2), "db", "db")
        self.assertIn("the migration on db failed (exit 1): ERROR:  boom", str(cm.exception))
        self.assertIn("DROP DATABASE IF EXISTS gm_reference", node.calls[-1][2])
        self.assertNotIn("CREATE DATABASE", node.calls[-1][2])

    def test_a_target_lacking_a_column_is_refused(self):
        src = source(2)
        src["tables"]["orders"]["rows"][2]["new_field"] = "total_eur"
        node = ScriptedNode()
        with self.assertRaises(mapping.ReferenceError) as cm:
            mapping.reference_run(node, src, "db", "db")
        self.assertIn("sales.orders.total_eur: no such column", str(cm.exception))
        self.assertIn("DROP DATABASE", node.calls[-1][2])

    def test_parents_first(self):
        P = mapping.Plan
        plans = [P("orders", "s.orders", [], [], []), P("lines", "s.lines", [], [], []),
                 P("customers", "s.customers", [], [], [])]
        fks = [["s.orders", "s.customers"], ["s.lines", "s.orders"], ["s.lines", "s.lines"]]
        self.assertEqual([p.target for p in mapping._parents_first(plans, fks)],
                         ["s.customers", "s.orders", "s.lines"])

    def test_the_file_appended_and_the_expected_figures(self):
        with tempfile.TemporaryDirectory() as ldir:
            self.assertIsNone(mapping.expected_figures(ldir, "c1"))
            first = mapping.reference_run(ScriptedNode(), source(2), "db", "db")
            second = mapping.reference_run(ScriptedNode(), source(2), "db", "db", phase="check")
            mapping.append_run(ldir, "c1", 2, first)
            mapping.append_run(ldir, "c1", 2, second)
            doc = yaml.safe_load((Path(ldir) / "reference-c1.yaml").read_text())
            self.assertEqual((doc["format"], doc["change"], doc["mapping"]), (1, "c1", "v2"))
            self.assertEqual([r["phase"] for r in doc["runs"]], ["setup", "check"])
            self.assertEqual(mapping.expected_figures(ldir, "c1"), {"tables": [{
                "target": "sales.orders", "rows": 2, "key": ["order_id"], "checksums": {
                    "order_id": "a" * 32, "placed_at": "b" * 32, "total_cents": "c" * 32}}]})

    def test_a_key_other_than_the_primary_key_is_kept(self):
        # spec D809: a natural key over the generated primary key, written as resolved and
        # carried into the expected figures, the checksums ordered by it
        src = source(2)
        src["tables"]["orders"]["key"] = ["placed_at", "total_cents"]
        node = ScriptedNode()
        run = mapping.reference_run(node, src, "db", "db")
        self.assertEqual(run["tables"][0]["key"], ["placed_at", "total_cents"])
        self.assertIn('ORDER BY "placed_at", "total_cents"', node.calls[-2][2])
        with tempfile.TemporaryDirectory() as ldir:
            mapping.append_run(ldir, "c1", 2, run)
            self.assertEqual(mapping.expected_figures(ldir, "c1")["tables"][0]["key"],
                             ["placed_at", "total_cents"])

    def test_the_key_resolved_without_a_mapping_key(self):
        src = source(2)
        del src["tables"]["orders"]["key"]
        run = mapping.reference_run(ScriptedNode(), src, "db", "db")
        self.assertEqual(run["tables"][0]["key"], ["order_id"])       # the target's primary key

    def test_a_run_written_before_the_key_has_none_in_the_figures(self):
        with tempfile.TemporaryDirectory() as ldir:
            run = mapping.reference_run(ScriptedNode(), source(2), "db", "db")
            del run["tables"][0]["key"]
            mapping.append_run(ldir, "c1", 2, run)
            self.assertNotIn("key", mapping.expected_figures(ldir, "c1")["tables"][0])

    def test_mapping_changes(self):
        key = {"changes": [{"id": "up", "kind": "pg-major-upgrade"},
                           {"id": "mv", "kind": "schema-mapping"}]}
        self.assertEqual([c["id"] for c in mapping.mapping_changes(key)], ["mv"])
        with self.assertRaises(GmError):
            mapping.mapping_changes(key, ["up"])
        with self.assertRaises(GmError):
            mapping.mapping_changes({"changes": []})

    def test_reference_needs_the_data_loaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            sdir = Path(tmp) / "s"
            shutil.copytree(FIXTURE_CHANGE, sdir)
            ldir = sdir / "local" / "pg"
            ldir.mkdir(parents=True)
            (ldir / "state.yaml").write_text("game_id: g1\nstage: deployed\n")
            with mock_local_dir(ldir):
                with self.assertRaises(GmError) as cm:
                    mapping.reference(sdir, "pg")
            self.assertIn("the reference migration needs the data loaded", str(cm.exception))


def mock_local_dir(ldir):
    from unittest import mock
    return mock.patch("tools.gm.localimpl.local_dir", return_value=ldir)


# --- On a throwaway PostgreSQL 19 node -----------------------------------------------

IMAGE = os.environ.get("GM_TEST_REFERENCE_IMAGE", "127.0.0.1:5000/dbagm/postgres:0.8.0")
CONTAINER = "v12test-ref"
ORDERS = 20000

SETUP_SQL = f"""
CREATE DATABASE shop;
\\connect shop
CREATE TABLE customers (id integer PRIMARY KEY, name text, extra_info jsonb);
CREATE TABLE orders (id integer PRIMARY KEY, customer_id integer, placed text,
                     total numeric(10,2));
CREATE TABLE audit (at text);
INSERT INTO customers
SELECT g, 'customer ' || g, jsonb_build_object('phone', '+33 1 ' || g)
  FROM generate_series(1, 500) g;
INSERT INTO orders
SELECT g, 1 + g % 500,
       to_char(timestamp '2026-01-01' + g * interval '7 minutes', 'DD/MM/YYYY HH24:MI'),
       (g % 97) + 0.99
  FROM generate_series(1, {ORDERS}) g;
UPDATE orders SET placed = '31/02/2026 10:00' WHERE id = 7;    -- no such date
UPDATE orders SET placed = NULL WHERE id = 8;                  -- the target's NOT NULL
UPDATE orders SET customer_id = 9999 WHERE id = 9;             -- the target's foreign key
CREATE SCHEMA sales;
CREATE TABLE sales.customers (customer_id bigint PRIMARY KEY, full_name text NOT NULL,
                              phone text, segment text NOT NULL DEFAULT 'retail');
CREATE TABLE sales.orders (order_id bigint PRIMARY KEY,
                           customer_id bigint NOT NULL REFERENCES sales.customers,
                           placed_at timestamptz NOT NULL, total_cents bigint NOT NULL,
                           loaded_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE sales.currencies (code text PRIMARY KEY);
"""

SOURCE = {
    "databases": {"from": "shop", "to": "shop"},
    "tables": {
        "orders": {"new_table": "sales.orders", "rows": [   # listed before its parent
            row("id", "integer", "order_id", "bigint"),
            row("customer_id", "integer", "customer_id", "bigint"),
            row("placed", "text", "placed_at", "timestamptz", "dd/mm/yyyy hh:mi",
                sql="to_timestamp(placed, 'DD/MM/YYYY HH24:MI')::timestamp "
                    "AT TIME ZONE 'Europe/Paris'"),
            row("total", "numeric", "total_cents", "bigint", sql="round(total * 100)::bigint")]},
        "customers": {"new_table": "sales.customers", "key": ["customer_id"], "rows": [
            row("id", "integer", "customer_id", "bigint"),
            row("name", "text", "full_name", "text"),
            row("extra_info", "jsonb", "phone", "text", "extra_info's phone",
                sql="extra_info->>'phone'"),
            row(None, None, "segment", "text", "new, default retail")]},
        "audit": {"new_table": None, "rows": [row("at", "text", None, None)]}},
    "added_tables": {"sales.currencies": {"rows": [
        row(None, None, "code", "text", "EUR and GBP",
            sql="unnest(ARRAY['EUR', 'GBP'])")]}},
}


def docker(*args, stdin="", check=True):
    proc = subprocess.run(["docker", *args], input=stdin, capture_output=True, text=True,
                          timeout=600)
    if check and proc.returncode != 0:
        raise AssertionError(f"docker {' '.join(args[:3])}: {proc.stderr}")
    return proc


def run_on_container(node, argv, stdin):
    proc = docker("exec", "-i", "-u", "postgres", CONTAINER, *argv, stdin=stdin, check=False)
    return proc.returncode, proc.stdout, proc.stderr


@unittest.skipUnless(os.environ.get("GM_TEST_REFERENCE_DOCKER") == "1",
                     "GM_TEST_REFERENCE_DOCKER=1 runs it on a throwaway container (under "
                     "flock /tmp/dbagm-docker.lock)")
class TestReferenceOnANode(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        docker("rm", "-f", CONTAINER, check=False)
        start = ("mkdir -p /run/postgresql /run/pgdata && chown postgres /run/postgresql "
                 "/run/pgdata && exec runuser -u postgres -- sh -c '/usr/lib/postgresql/19/bin/"
                 "initdb -D /run/pgdata -A trust >/dev/null && exec /usr/lib/postgresql/19/bin/"
                 "postgres -D /run/pgdata -k /run/postgresql'")
        docker("run", "-d", "--name", CONTAINER, "--network", "none", "--entrypoint", "sh",
               IMAGE, "-c", start)
        for _ in range(60):
            if docker("exec", "-u", "postgres", CONTAINER, "pg_isready", "-q",
                      check=False).returncode == 0:
                break
            time.sleep(1)
        docker("exec", "-i", "-u", "postgres", CONTAINER, "psql", "-X", "-q", "-v",
               "ON_ERROR_STOP=1", "-d", "postgres", stdin=SETUP_SQL)

    @classmethod
    def tearDownClass(cls):
        docker("rm", "-f", CONTAINER, check=False)

    def databases(self):
        return docker("exec", "-u", "postgres", CONTAINER, "psql", "-XAtc",
                      "SELECT datname FROM pg_database ORDER BY 1").stdout.split()

    def test_reproducible_figures_and_rejects(self):
        first = mapping.reference_run(run_on_container, SOURCE, "db", "db")
        self.assertNotIn("gm_reference", self.databases())
        second = mapping.reference_run(run_on_container, SOURCE, "db", "db", phase="check")
        print(f"\nreference migration on {ORDERS} orders and 500 customers: "
              f"{first['seconds']} s, then {second['seconds']} s", flush=True)
        self.assertEqual([t["checksums"] for t in first["tables"]],
                         [t["checksums"] for t in second["tables"]])
        tables = {t["target"]: t for t in first["tables"]}
        self.assertEqual(list(tables), ["sales.customers", "sales.orders", "sales.currencies"])
        c, o, cur = tables["sales.customers"], tables["sales.orders"], tables["sales.currencies"]
        self.assertEqual((c["legacy"], c["read"], c["written"], c["rejected"]),
                         ("customers", 500, 500, 0))
        self.assertEqual(list(c["checksums"]), ["customer_id", "full_name", "phone", "segment"])
        self.assertEqual((o["read"], o["written"], o["rejected"]), (ORDERS, ORDERS - 3, 3))
        self.assertEqual(list(o["checksums"]),
                         ["order_id", "customer_id", "placed_at", "total_cents"])
        by_id = {r["key"]["id"]: r for r in o["rejects"]}
        self.assertEqual(sorted(by_id), [7, 8, 9])
        self.assertEqual(by_id[7]["column"], "placed_at")
        self.assertIn("out of range", by_id[7]["reason"])
        self.assertEqual(by_id[8]["column"], "placed_at")
        self.assertIn("not-null", by_id[8]["reason"])
        self.assertIsNone(by_id[9]["column"])
        self.assertIn("foreign key", by_id[9]["reason"])
        self.assertEqual((cur["legacy"], cur["read"], cur["written"]), (None, 2, 2))
        # the checksum is §16.3's: recomputed by hand on the legacy side for one column
        want = docker("exec", "-u", "postgres", CONTAINER, "psql", "-XAt", "-d", "shop", "-c",
                      "SET TimeZone = 'UTC'; SELECT md5(coalesce(string_agg(coalesce("
                      "(id::bigint)::text, '\\N'), E'\\n' ORDER BY id), '')) FROM customers"
                      ).stdout.split()[-1]
        self.assertEqual(c["checksums"]["customer_id"], want)

    def test_a_failure_drops_gm_reference(self):
        bad = copy.deepcopy(SOURCE)
        bad["tables"]["orders"]["rows"][3]["sql"] = "no_such_function(total)"
        with self.assertRaises(mapping.ReferenceError):
            mapping.reference_run(run_on_container, {
                **bad, "tables": {**bad["tables"], "gone": {"new_table": "sales.gone",
                                                              "rows": []}}}, "db", "db")
        self.assertNotIn("gm_reference", self.databases())


if __name__ == "__main__":
    unittest.main()
