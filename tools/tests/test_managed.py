"""tools/gm/managed.py: a managed-db server's parameter set, extensions and
logs (v1.1 master spec 7.4 to 7.6, 6.8, 6.9; capture W2 §4.6, §7; spec
D689, D690, D694, D712).

The server is a stand-in (FakeServer, through `managed.server_for`): the
include as the provider writes it, PostgreSQL's reading of it (a reload
applies a dynamic setting; a static one differing from the running value
is `pending_restart` until a restart; a value it refuses is an error of
the file), the databases, the extensions created, the log files. The
context is the provider's (`provider.Context`'s fields) for fixture-fogbank's
db, a managed-db at mem.m. The whole is run on a throwaway server by the
chunk's Docker check."""

import datetime
import types
import unittest
from unittest import mock

import yaml

from tools.gm import fogbank, localimpl, managed, model, requests
from tools.gm.execnode import ExecResult
from tools.tests import FIXTURES

FIXTURE = FIXTURES / "fixture-fogbank"
UTC = datetime.timezone.utc
GAME = "fixture-fogbank-0a1b2c"
PATHS = ("/usr/lib/postgresql/19/bin", "/var/lib/postgresql/19/data")
SEED = {"shared_buffers": "256MB", "work_mem": "4MB", "max_connections": "100",
        "shared_preload_libraries": "", "wal_buffers": "-1", "wal_level": "replica",
        "max_wal_senders": "10", "max_replication_slots": "10"}
# What PostgreSQL applies only at a restart: the list's static settings but the switch, a
# placeholder it never marks pending (v1.3 capture W2 §2.2), and the switch's three.
STATIC = tuple(n for n in model.STATIC_SETTINGS if n != model.REPLICATION_SWITCH) + (
    "wal_level", "max_wal_senders", "max_replication_slots")
_MIB = 1024 ** 2


def db_node():
    data = yaml.safe_load((FIXTURE / "scenario.yaml").read_text())
    return next(n for n in data["nodes"] if n["name"] == "db")


class FakeServer:
    """A managed server as managed.Server reaches it."""

    def __init__(self, text=""):
        self.text = text
        self.running = dict(SEED)
        self.writes = []
        self.restarts = 0
        self.sqls = []
        self.databases = ["postgres", "shop"]
        self.logs = [{"file": "postgresql-2026-11-24_000000.log", "bytes": 120,
                      "modified": "2026-11-24T15:00:02"}]
        self.log_files = {"postgresql-2026-11-24_000000.log": b"LOG:  ready\n"}
        self.delivered = []
        self.sql_fails = False
        self.slots = []
        self.roles = []

    def file_values(self):
        values = {}
        for line in self.text.splitlines():
            m = managed._LINE_RE.match(line)
            if m:
                values[m.group(1)] = m.group(2)
        return values

    def effective(self):
        return dict(SEED, **self.file_values())

    def reload(self):
        for name, value in self.effective().items():
            if name not in STATIC and value != "banana":
                self.running[name] = value

    def status(self):
        eff = self.effective()
        pending = {n for n in STATIC if n in eff and eff[n] != self.running.get(n)}
        errors = [(n, managed.NOT_APPLIED) for n, v in self.file_values().items()
                  if v == "banana" or n in pending]
        settings = {"shared_buffers": model.pg_value(self.running["shared_buffers"])[1],
                    "wal_buffers": None if self.running["wal_buffers"] == "-1" else
                    model.pg_value(self.running["wal_buffers"])[1],
                    "shared_preload_libraries": self.running["shared_preload_libraries"]}
        settings = {k: int(v) if isinstance(v, float) else v for k, v in settings.items()}
        return managed.Status(managed.parse_include(self.text), self.text, pending, errors,
                              settings, list(self.databases), list(self.logs), "/pg/log",
                              [dict(s) for s in self.slots], list(self.roles))

    def write(self, text):
        self.writes.append(text)
        self.text = text
        self.reload()

    def restart(self):
        self.restarts += 1
        self.running = self.effective()

    def sql(self, sql, database):
        self.sqls.append((database, sql))
        return ExecResult("db", "postgres", "c", 3 if self.sql_fails else 0, "",
                          "ERROR:  boom\n" if self.sql_fails else "")

    def read_log(self, path):
        return self.log_files[path.rsplit("/", 1)[1]]

    def deliver(self, data, script):
        self.delivered.append((data, script))
        return ExecResult("bastion", "player", "c", 0, "", "")


class ManagedTest(unittest.TestCase):
    """db of fixture-fogbank, its include written for the game."""

    def setUp(self):
        self.node = db_node()
        self.engine = "19"
        self.stage = "handed-over"
        self.fake_game = False
        self.clean_restart = None
        self.server = FakeServer()
        self.statuses = []
        patch = mock.patch.object(managed, "server_for", lambda ctx: self.server)
        patch.start()
        self.addCleanup(patch.stop)
        patch = mock.patch.object(managed.localimpl, "read_state", lambda ldir: {
            "stage": self.stage, "clean_restart": self.clean_restart})
        patch.start()
        self.addCleanup(patch.stop)
        managed._WRITTEN.clear()
        managed._OTHER_TYPE.clear()
        self.ctx = self.context()

    def context(self, stype="mem.m"):
        timeline = {"virtual_t0": "2026-11-24T00:00:00Z"} if self.fake_game else {}
        nodes = {"db": {"brick": {"id": "postgres", "version": "0.8.0", "engine": self.engine}}}
        return types.SimpleNamespace(
            ldir="/tmp/no-such-game", impl={"game_id": GAME, localimpl.TIMELINE: timeline,
                                            "nodes": nodes},
            scenario=None, server="db", node=self.node, kind="managed-db", type=stype,
            zone="host-1", bastion="bastion", docker=None,
            now=lambda: datetime.datetime(2026, 11, 24, 15, 30, tzinfo=UTC), exec=None,
            status=lambda new, message="": self.statuses.append((new, message)))

    def initialized(self):
        """The include as initialize leaves it once the pending setting is planted, then
        rebooted (f4's preload applied)."""
        self.assertTrue(managed.initialize(self.ctx))
        self.server.restart()
        self.server.writes.clear()
        self.server.sqls.clear()
        self.statuses.clear()

    def request(self, verb, **args):
        return requests.Request("fogbank", "20261124T150202Z-3f9a1c", verb,
                                dict({"server": "db"}, **args), "cli", "2026-11-24T15:02:02Z",
                                "node")

    def set_param(self, setting, value):
        return managed.set_param(self.ctx, self.request("set-param", setting=setting,
                                                        value=value))

    def refused(self, call):
        with self.assertRaises(requests.Refusal) as caught:
            call()
        return str(caught.exception)

    def state(self):
        return managed.server_state(self.ctx)


# --- The writer -------------------------------------------------------------------------

class TestWriter(unittest.TestCase):

    def test_text_and_back(self):
        inc = managed.Include(game=GAME, params=[["shared_buffers", "{memory}/4"],
                                                 ["work_mem", "4MB"], ["max_connections", 100],
                                                 ["log_line_prefix", "%t [%p]: 'x' "]],
                              extensions=[["pg_stat_statements", None, False],
                                          ["pgaudit", "shop", True]],
                              gm=[["autovacuum_naptime", "1s", "fill"]])
        text = managed.include_text(inc, "mem.m")
        lines = text.splitlines()
        self.assertEqual(lines[:2], [managed.HEADER, "allow_alter_system = off"])
        self.assertIn("shared_buffers = '256MB'  # fogbank: {memory}/4", lines)
        self.assertIn("log_line_prefix = '%t [%p]: ''x'' '", lines)
        self.assertEqual(lines[-1], "autovacuum_naptime = '1s'  # gm: fill")
        back = managed.parse_include(text)
        self.assertEqual(back, dict_free(inc, type="mem.m"))
        self.assertIn("shared_buffers = '512MB'  # fogbank: {memory}/4",
                      managed.include_text(back, "mem.l").splitlines())

    def test_the_bricks_first_include_reads_as_an_empty_set(self):
        inc = managed.parse_include(f"{managed.HEADER}\nallow_alter_system = off\n")
        self.assertEqual((inc.game, inc.params, inc.extensions, inc.gm), (None, [], [], []))


def dict_free(inc, **change):
    out = inc.copy()
    for k, v in change.items():
        setattr(out, k, v)
    return out


# --- The parameter set (master spec 7.4) --------------------------------------------------

class TestParameterSet(ManagedTest):

    def setUp(self):
        super().setUp()
        self.initialized()

    def test_a_dynamic_change_applies(self):
        outcome = self.set_param("work_mem", "8MB")
        self.assertEqual((outcome.outcome, outcome.message), ("done", "work_mem set to 8MB"))
        self.assertEqual(self.server.running["work_mem"], "8MB")
        self.assertEqual(self.statuses, [("modifying", "modifying work_mem"), ("available", "")])
        self.assertEqual(self.state()["pending_reboot"], [])

    def test_a_static_change_is_pending_reboot_until_a_reboot(self):
        outcome = self.set_param("max_connections", "150")
        self.assertEqual(outcome.message, "max_connections set to 150, pending reboot")
        self.assertEqual(self.statuses[-1], ("pending reboot", ""))
        state = self.state()
        self.assertEqual(state["pending_reboot"], ["max_connections"])
        entry = next(p for p in state["parameters"] if p["name"] == "max_connections")
        self.assertEqual((entry["context"], entry["state"]), ("static", "pending"))
        self.server.restart()                       # the provider's reboot
        self.assertEqual(self.state()["pending_reboot"], [])

    def test_a_setting_off_the_list_refused_nothing_written(self):
        for setting in ("fsync", "archive_command", "allow_alter_system", "log_directory"):
            self.assertEqual(self.refused(lambda: self.set_param(setting, "off")),
                             f"{setting} is not modifiable")
        self.assertEqual((self.server.writes, self.statuses), ([], []))

    def test_cron_settings_never_modifiable(self):
        # spec D689, D690: even with pg_cron recorded and preloaded
        self.server.text = self.server.text.replace(
            "# fogbank: extension pg_stat_statements -",
            "# fogbank: extension pg_stat_statements -\n# fogbank: extension pg_cron -")
        self.server.text += "shared_preload_libraries = 'pg_cron'\n"
        for setting in ("cron.enable_superuser_jobs", "cron.log_run", "cron.max_running_jobs",
                        "cron.database_name"):
            self.assertEqual(self.refused(lambda: self.set_param(setting, "on")),
                             f"{setting} is not modifiable")
        self.assertEqual(self.server.writes, [])

    def test_a_value_out_of_its_envelope_refused_with_the_bound(self):
        self.assertEqual(self.refused(lambda: self.set_param("work_mem", "128MB")),
                         "work_mem: from 1MB to 64MB")
        self.assertEqual(self.refused(lambda: self.set_param("autovacuum", "off")),
                         "autovacuum: one of on")
        self.assertEqual(self.refused(lambda: self.set_param("shared_buffers", "{memory}/2")),
                         "shared_buffers: from 64MB to 256MB")
        self.assertEqual((self.server.writes, self.statuses), ([], []))

    def test_a_preload_off_the_list_refused(self):
        self.assertEqual(self.refused(lambda: self.set_param("shared_preload_libraries",
                                                             "pg_stat_statements, pg_cron")),
                         "shared_preload_libraries: pg_cron is not one of pg_stat_statements, "
                         "pgaudit, auto_explain")
        self.assertEqual(self.server.writes, [])

    def test_a_formula_outside_the_grammar_refused(self):
        self.assertIn("outside the grammar",
                      self.refused(lambda: self.set_param("effective_cache_size", "{disk}/2")))

    def test_shared_memory_within_half_the_type(self):
        node = dict(self.node, knobs=[])            # no envelope: shared memory alone
        self.ctx.node = node
        self.assertEqual(self.refused(lambda: self.set_param("shared_buffers", "600MB")),
                         "shared_buffers plus wal_buffers: at most 512MB at mem.m")
        self.set_param("wal_buffers", "16MB")
        self.assertEqual(self.refused(lambda: self.set_param("shared_buffers", "500MB")),
                         "shared_buffers plus wal_buffers: at most 512MB at mem.m")

    def test_a_value_postgresql_refuses_puts_the_include_back(self):
        before = self.server.text
        self.assertEqual(self.refused(lambda: self.set_param("random_page_cost", "banana")),
                         "random_page_cost: banana is not a valid value")
        self.assertEqual(self.server.text, before)
        self.assertEqual(self.statuses, [("modifying", "modifying random_page_cost"),
                                         ("available", "")])

    def test_the_set_kept_in_order_and_formulas_shown_computed(self):
        self.set_param("random_page_cost", "1.1")
        params = self.state()["parameters"]
        self.assertEqual([p["name"] for p in params],
                         ["shared_buffers", "work_mem", "log_min_duration_statement",
                          "shared_preload_libraries", "random_page_cost"])
        self.assertEqual((params[0]["value"], params[0]["computed"]), ("{memory}/4", "256MB"))
        self.assertEqual(params[-1]["value"], 1.1)


class TestSetParams(ManagedTest):
    """spec D712: a one-setting params is the set-param it amounts to."""

    def setUp(self):
        super().setUp()
        self.initialized()

    def run_both(self, setting, value):
        self.setUp()
        first = self.set_param(setting, value)
        events = list(self.statuses)
        self.setUp()
        second = managed.set_params(self.ctx, self.request("params", set={setting: value}))
        return (first, events), (second, list(self.statuses))

    def test_one_setting_matches_set_param(self):
        for setting, value in (("work_mem", "8MB"), ("max_connections", "120")):
            one, two = self.run_both(setting, value)
            self.assertEqual(one, two)

    def test_one_setting_refused_as_set_param(self):
        msg = self.refused(lambda: managed.set_params(
            self.ctx, self.request("params", set={"fsync": "off"})))
        self.assertEqual(msg, self.refused(lambda: self.set_param("fsync", "off")))

    def test_several_settings_one_edit(self):
        outcome = managed.set_params(self.ctx, self.request(
            "params", set={"work_mem": "8MB", "max_connections": "120"}))
        self.assertEqual(outcome.message, "2 parameters set: work_mem, max_connections; "
                                          "pending reboot: max_connections")
        self.assertEqual(len(self.server.writes), 1)


# --- Extensions (master spec 7.5) ------------------------------------------------------

class TestExtensions(ManagedTest):

    def setUp(self):
        super().setUp()
        self.initialized()

    def enable(self, name, database=None):
        args = {"extension": name}
        if database:
            args["database"] = database
        return managed.enable_extension(self.ctx, self.request("enable-extension", **args))

    def test_an_extension_enabled(self):
        outcome = self.enable("pgstattuple", "shop")
        self.assertEqual(outcome.message, "pgstattuple enabled in shop")
        self.assertEqual(self.server.sqls[-1][0], "shop")
        self.assertIn('CREATE EXTENSION IF NOT EXISTS "pgstattuple";', self.server.sqls[-1][1])
        self.assertIn({"name": "pgstattuple", "database": "shop"}, self.state()["extensions"])

    def test_pg_cron_and_others_off_the_allowlist_refused(self):
        for name in ("pg_cron", "plpython3u"):
            self.assertEqual(self.refused(lambda: self.enable(name)),
                             f"{name} is not on the allowlist (pg_stat_statements, pgaudit, "
                             "pg_buffercache, pgstattuple, pg_prewarm)")
        self.assertEqual((self.server.writes, self.server.sqls), ([], []))

    def test_an_unknown_database_and_a_second_enable_refused(self):
        self.assertEqual(self.refused(lambda: self.enable("pg_prewarm", "nope")),
                         "nope is not a database of db")
        self.assertEqual(self.refused(lambda: self.enable("pg_stat_statements")),
                         "pg_stat_statements is already enabled")

    def test_one_needing_a_preload_waits_for_a_reboot(self):
        outcome = self.enable("pgaudit")
        self.assertEqual(outcome.message, "pgaudit enabled, pending reboot")
        self.assertEqual(managed.parse_include(self.server.text).value(
            "shared_preload_libraries"), "pg_stat_statements, pgaudit")
        self.assertEqual(self.server.sqls, [])          # not loaded: CREATE would fail
        self.assertEqual(self.statuses[-1], ("pending reboot", ""))
        self.server.restart()
        self.state()
        self.assertIn('CREATE EXTENSION IF NOT EXISTS "pgaudit";', self.server.sqls[-1][1])
        self.assertEqual(managed.parse_include(self.server.text).extensions[-1],
                         ["pgaudit", None, False])

    def test_pg_stat_statements_grants_its_reset(self):
        sql = managed.create_extension_sql("pg_stat_statements")
        self.assertIn("pg_stat_statements_reset", sql)
        self.assertIn("GRANT EXECUTE ON FUNCTION %s TO %I", sql)


# --- The hooks (W2 §7) -------------------------------------------------------------------

# --- The replication switch and the log rules (v1.3 master spec 6.1, 6.4; W2 §2.2, §2.3) ---

SWITCH = "fogbank.logical_replication"
REVOKE = "REVOKE SET ON PARAMETER log_min_messages FROM fogbank_admin;\n"
GRANT = "GRANT SET ON PARAMETER log_min_messages TO fogbank_admin;\n"


def provider_lines(text):
    return [line for line in text.splitlines() if "  # provider: " in line]


class TestReplicationSwitch(ManagedTest):

    def setUp(self):
        super().setUp()
        self.initialized()

    def sql_sent(self):
        return [sql for _, sql in self.server.sqls]

    def test_on_writes_its_lines_and_the_bounds_pending_reboot(self):
        outcome = self.set_param(SWITCH, "on")
        self.assertEqual(outcome.message, f"{SWITCH} set to on, pending reboot")
        self.assertEqual(provider_lines(self.server.text), [
            "log_line_prefix = '%m [%p]: user=%u,db=%d,app=%a,client=%h '  # provider: default",
            "wal_level = 'logical'  # provider: switch",
            "max_wal_senders = '10'  # provider: switch",
            "max_replication_slots = '10'  # provider: switch",
            "max_slot_wal_keep_size = '5120MB'  # provider: default",      # 20G / 4
            "idle_replication_slot_timeout = '1d'  # provider: default"])
        self.assertIn(f"{SWITCH} = 'on'", self.server.text.splitlines())
        self.assertEqual(self.statuses[-1], ("pending reboot", ""))
        self.assertEqual(self.sql_sent(), [REVOKE])            # at the edit, not the reboot
        state = self.state()
        self.assertEqual(state["pending_reboot"], [SWITCH])
        entry = next(p for p in state["parameters"] if p["name"] == SWITCH)
        self.assertEqual((entry["value"], entry["context"], entry["state"]),
                         ("on", "static", "pending"))
        self.assertNotIn("wal_level", [p["name"] for p in state["parameters"]])
        self.server.restart()
        self.assertEqual(self.server.running["wal_level"], "logical")
        self.assertEqual(self.state()["pending_reboot"], [])

    def test_the_providers_lines_sit_before_the_set(self):
        self.set_param(SWITCH, "on")
        lines = self.server.text.splitlines()
        self.assertLess(lines.index("wal_level = 'logical'  # provider: switch"),
                        lines.index("shared_buffers = '256MB'  # fogbank: {memory}/4"))
        self.assertGreater(lines.index("wal_level = 'logical'  # provider: switch"),
                           lines.index("# fogbank: extension pg_stat_statements -"))
        inc = managed.parse_include(self.server.text)
        self.assertNotIn("wal_level", [n for n, _ in inc.params])
        self.assertEqual(managed.include_text(inc, "mem.m"), self.server.text)

    def test_off_writes_replica_removes_the_bounds_and_grants_back(self):
        self.set_param(SWITCH, "on")
        self.server.restart()
        self.server.sqls.clear()
        outcome = self.set_param(SWITCH, "off")
        self.assertEqual(outcome.message, f"{SWITCH} set to off, pending reboot")
        self.assertEqual(provider_lines(self.server.text)[1:],
                         ["wal_level = 'replica'  # provider: switch"])
        self.assertEqual(self.sql_sent(), [GRANT])
        self.server.restart()
        self.assertEqual(self.state()["pending_reboot"], [])

    def test_a_yaml_boolean_reads_as_on(self):
        managed.set_params(self.ctx, self.request("params", set={SWITCH: True}))
        self.assertIn(f"{SWITCH} = 'on'", self.server.text.splitlines())
        self.assertIn("wal_level = 'logical'  # provider: switch", self.server.text.splitlines())

    def test_no_idle_timeout_below_18(self):
        self.engine = "17"
        self.ctx = self.context()
        self.set_param(SWITCH, "on")
        self.assertNotIn("idle_replication_slot_timeout",
                         " ".join(provider_lines(self.server.text)))
        self.assertEqual(self.refused(lambda: self.set_param(
            "idle_replication_slot_timeout", "2h")),
            "idle_replication_slot_timeout: 2h does not exist on engine 17 (from 18)")

    def test_the_players_bound_replaces_the_default_and_the_envelope_holds(self):
        self.set_param(SWITCH, "on")
        self.set_param("max_slot_wal_keep_size", "1GB")
        self.assertNotIn("max_slot_wal_keep_size = '5120MB'  # provider: default",
                         self.server.text.splitlines())
        self.assertIn("max_slot_wal_keep_size = '1GB'", self.server.text.splitlines())
        self.server.writes.clear()
        for setting, value, reason in (
                ("max_slot_wal_keep_size", "-1", "is -1 (unlimited), which the provider refuses"),
                ("max_slot_wal_keep_size", "30GB", "lies above the server's allocated storage 20G"),
                ("max_slot_wal_keep_size", "32MB", "lies below the envelope's min 64MB"),
                ("idle_replication_slot_timeout", "0", "is not a time with a unit (1h, 1d)"),
                ("idle_replication_slot_timeout", "8d", "lies above the envelope's max 7d"),
                (SWITCH, "maybe", "is not on or off")):
            self.assertEqual(self.refused(lambda: self.set_param(setting, value)),
                             f"{setting}: {value} {reason}")
        self.assertEqual(self.server.writes, [])

    def test_off_refused_while_a_logical_slot_or_a_role_exists(self):
        self.set_param(SWITCH, "on")
        self.server.restart()
        self.server.writes.clear()
        self.server.slots = [{"slot": "sub", "type": "logical", "database": "shop",
                              "active": False, "retained_bytes": 0, "wal_status": "reserved"}]
        self.assertEqual(self.refused(lambda: self.set_param(SWITCH, "off")),
                         "logical slots exist on db: drop them first")
        self.server.slots = [dict(self.server.slots[0], type="physical")]
        self.server.roles = ["fogbank_repl_shop"]
        self.assertEqual(self.refused(lambda: self.set_param(SWITCH, "off")),
                         "replication roles exist on db: drop them first")
        self.assertEqual(self.server.writes, [])

    def test_log_min_messages_bounded_at_log_while_on(self):
        self.set_param("log_min_messages", "fatal")            # the switch off: any level
        self.assertEqual(self.refused(lambda: self.set_param(SWITCH, "on")),
                         "log_min_messages is fatal, above log: set it to log or below before "
                         "turning logical replication on")
        # judged whole: one edit lowering the level and turning the switch on
        managed.set_params(self.ctx, self.request("params", set={"log_min_messages": "warning",
                                                                 SWITCH: "on"}))
        for value in ("panic", "fatal", "warning,checkpointer:fatal"):
            self.assertEqual(self.refused(lambda: self.set_param("log_min_messages", value)),
                             "log_min_messages: at most log while logical replication is on")
        self.assertEqual(self.set_param("log_min_messages", "log").outcome, "done")

    def test_log_line_prefix_keeps_a_timestamp_and_the_user(self):
        for value in ("%t [%p] ", "user=%u ", "[%p] ", "%%t %%u "):
            self.assertEqual(self.refused(lambda: self.set_param("log_line_prefix", value)),
                             managed.PREFIX_REFUSAL)
        self.assertEqual(self.set_param("log_line_prefix", "%t %u ").outcome, "done")
        lines = self.server.text.splitlines()
        # the players' prefix after the provider's default: theirs wins
        self.assertLess(lines.index("log_line_prefix = '%m [%p]: user=%u,db=%d,app=%a,"
                                    "client=%h '  # provider: default"),
                        lines.index("log_line_prefix = '%t %u '"))

    def test_a_failed_revoke_fails_the_edit(self):
        self.server.sql_fails = True
        with self.assertRaises(model.GmError):
            self.set_param(SWITCH, "on")
        self.assertEqual(self.statuses[-1], ("pending reboot", ""))


class TestInitializeTheSwitch(ManagedTest):

    def test_no_default_prefix_when_the_set_names_one(self):
        self.node = dict(self.node, provider=dict(self.node["provider"], parameters={
            "set": {"log_line_prefix": "%t %u "}}))
        self.ctx = self.context()
        managed.initialize(self.ctx)
        self.assertEqual(provider_lines(self.server.text), [])

    def test_a_set_holding_the_switch_on_is_applied_by_a_restart_and_revokes(self):
        self.node = dict(self.node, provider=dict(self.node["provider"], parameters={
            "set": {SWITCH: True}}))
        self.ctx = self.context()
        self.assertTrue(managed.initialize(self.ctx))
        self.assertEqual(self.server.restarts, 1)
        self.assertEqual(self.server.running["wal_level"], "logical")
        self.assertIn(REVOKE, [sql for _, sql in self.server.sqls])
        self.assertEqual(self.state()["pending_reboot"], [])

    def test_a_planted_pending_switch_is_pending_reboot_and_revokes(self):
        self.node = dict(self.node, provider=dict(self.node["provider"], parameters={
            "set": {}, "pending": {SWITCH: "on"}}))
        self.ctx = self.context()
        self.assertTrue(managed.initialize(self.ctx))
        self.assertEqual(self.server.restarts, 0)
        self.assertEqual(self.state()["pending_reboot"], [SWITCH])
        self.assertEqual([sql for _, sql in self.server.sqls][-1], REVOKE)


class TestInitialize(ManagedTest):

    def test_the_set_then_the_pending_settings_once_inject_has_run(self):
        self.stage = "data-loaded"
        self.assertFalse(managed.initialize(self.ctx))
        inc = managed.parse_include(self.server.text)
        self.assertEqual((inc.game, inc.type, inc.pending_planted), (GAME, "mem.m", False))
        self.assertEqual([n for n, _ in inc.params],
                         ["shared_buffers", "work_mem", "log_min_duration_statement"])
        self.assertEqual(inc.extensions, [["pg_stat_statements", None, False]])
        self.assertIn('CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";',
                      self.server.sqls[0][1])
        writes = len(self.server.writes)
        self.assertFalse(managed.initialize(self.ctx))  # not yet: no exec, nothing written
        self.assertEqual(len(self.server.writes), writes)
        self.stage = "injected"
        self.assertTrue(managed.initialize(self.ctx))
        self.assertEqual(self.state()["pending_reboot"], ["shared_preload_libraries"])
        self.assertEqual(self.server.restarts, 0)       # planted by a reload alone
        writes = len(self.server.writes)
        self.assertTrue(managed.initialize(self.ctx))   # idempotent
        self.assertEqual(len(self.server.writes), writes)

    def test_a_fake_game_plants_after_the_clean_restart(self):
        self.fake_game = True
        self.ctx = self.context()
        self.stage = "injected"
        self.assertFalse(managed.initialize(self.ctx))
        self.clean_restart = {"outcome": "ok"}
        self.assertTrue(managed.initialize(self.ctx))
        self.assertTrue(managed.parse_include(self.server.text).pending_planted)

    def test_a_static_setting_the_server_does_not_hold_is_applied_by_a_restart(self):
        self.server.running["shared_buffers"] = "128MB"
        managed.initialize(self.ctx)
        self.assertEqual(self.server.restarts, 1)
        self.assertEqual(self.server.running["shared_buffers"], "256MB")

    def test_a_new_game_reverts_the_set_and_keeps_the_gm_lines(self):
        self.initialized()
        self.set_param("work_mem", "8MB")
        self.server.text += "autovacuum_naptime = '1s'  # gm: fill\n"
        self.ctx.impl = dict(self.ctx.impl, game_id="fixture-fogbank-ffffff")
        self.assertTrue(managed.initialize(self.ctx))
        inc = managed.parse_include(self.server.text)
        self.assertEqual((inc.game, inc.value("work_mem")), ("fixture-fogbank-ffffff", "4MB"))
        self.assertEqual(inc.gm, [["autovacuum_naptime", "1s", "fill"]])


class TestResize(ManagedTest):

    def setUp(self):
        super().setUp()
        self.initialized()

    def test_the_formulas_recomputed_for_the_new_type(self):
        managed.before_resize(self.ctx, "mem.l")
        self.assertIn("shared_buffers = '512MB'  # fogbank: {memory}/4",
                      self.server.text.splitlines())
        self.assertIn("# fogbank: type mem.l", self.server.text.splitlines())

    def test_a_downsize_whose_shared_memory_wont_fit_refused_nothing_written(self):
        self.ctx.node = dict(self.node, knobs=[])
        self.set_param("shared_buffers", "256MB")       # no formula: 256MB at any type
        self.server.writes.clear()
        self.assertEqual(self.refused(lambda: managed.before_resize(self.ctx, "mem.s")),
                         "shared_buffers plus wal_buffers: at most 256MB at mem.s")
        self.assertEqual(self.server.writes, [])

    def test_a_rolled_back_resize_recomputed_after_two_rounds(self):
        managed.before_resize(self.ctx, "mem.l")        # then rolled back: still mem.m
        self.server.writes.clear()
        self.state()
        self.assertEqual(self.server.writes, [])        # once: maybe a resize in flight
        self.state()
        self.assertIn("shared_buffers = '256MB'  # fogbank: {memory}/4",
                      self.server.text.splitlines())


class TestServerState(ManagedTest):

    def test_w2s_keys_and_no_gm_line(self):
        self.initialized()
        self.server.text += "autovacuum_naptime = '1s'  # gm: fill\n"
        state = self.state()
        self.assertEqual(list(state), ["parameters", "pending_reboot", "extensions", "logs"])
        for p in state["parameters"]:
            self.assertEqual(list(p), ["name", "value", "computed", "context", "state"])
        self.assertNotIn("autovacuum_naptime", [p["name"] for p in state["parameters"]])
        self.assertEqual(state["extensions"], [{"name": "pg_stat_statements", "database": None}])

    def test_a_rewrite_keeps_the_gm_lines_last(self):
        self.initialized()
        self.server.text += "autovacuum_naptime = '1s'  # gm: fill\n"
        self.set_param("autovacuum_naptime", "30s")
        lines = self.server.text.splitlines()
        self.assertEqual(lines[-1], "autovacuum_naptime = '1s'  # gm: fill")
        self.assertIn("autovacuum_naptime = '30s'", lines)


# --- The GM's lines (master spec 6.9; spec D694) ---------------------------------------

class TestGmLines(unittest.TestCase):
    """managed.gm_lines_script and its removal, run with the local sh on a
    temporary include (its directory moved, the reload a no-op)."""

    def setUp(self):
        import tempfile
        self.dir = tempfile.mkdtemp(prefix="gmtest-fogbank.")
        self.addCleanup(__import__("shutil").rmtree, self.dir, ignore_errors=True)
        inc = managed.Include(game=GAME, params=[["autovacuum_naptime", "30s"],
                                                 ["work_mem", "4MB"]])
        self.path = f"{self.dir}/params.conf"
        with open(self.path, "w") as handle:
            handle.write(managed.include_text(inc, "mem.m"))

    def run_script(self, script):
        import subprocess
        script = script.replace(managed.PARAMS_DIR, self.dir).replace(
            managed.reload_line(PATHS), ":\n")
        subprocess.run(["sh", "-c", script], check=True)
        with open(self.path) as handle:
            return handle.read()

    def test_written_last_then_removed_the_set_untouched(self):
        with open(self.path) as handle:
            before = handle.read()
        text = self.run_script(managed.gm_lines_script({"autovacuum_naptime": "1s"}, PATHS))
        self.assertEqual(text, before + "autovacuum_naptime = '1s'  # gm: fill\n")
        text = self.run_script(managed.gm_lines_script({"autovacuum_naptime": "2s"}, PATHS))
        self.assertEqual(text, before + "autovacuum_naptime = '2s'  # gm: fill\n")
        inc = managed.parse_include(text)
        self.assertEqual(inc.value("autovacuum_naptime"), "30s")   # the set's, never the GM's
        self.assertEqual(inc.gm, [["autovacuum_naptime", "2s", "fill"]])
        self.assertEqual(self.run_script(managed.gm_lines_removal_script(["autovacuum_naptime"], PATHS)),
                         before)
        self.assertEqual(self.run_script(managed.gm_lines_removal_script(["autovacuum_naptime"], PATHS)),
                         before)                              # nothing to remove: unchanged

    def test_the_reload_names_the_engine_and_data_of_the_pin(self):
        # capture W1 §2.3: the major from implementation.yaml's pin, never the image
        impl = {"game_id": "g1", "nodes": {"db": {
            "brick": {"id": "postgres", "version": "0.6.0", "engine": "13"},
            "volumes": [{"name": "g1_db_pgdata", "path": "/var/lib/postgresql/13/data"}]}}}
        calls = []

        def run(node, user, stdin, argv=None, **kw):
            calls.append(argv)
            return ExecResult(node, user, "c", 0, "", "")
        ctx = types.SimpleNamespace(impl=impl, scenario=None, server="db", exec=run)
        managed.Server(ctx).write("x")
        self.assertIn("runuser -u postgres -- /usr/lib/postgresql/13/bin/pg_ctl reload -s -D "
                      "/var/lib/postgresql/13/data\n", calls[0][-1])
        self.assertIn("/usr/lib/postgresql/13/bin/pg_ctl reload -s -D /var/lib/postgresql/13/data",
                      managed.gm_lines_script({"work_mem": "8MB"}, localimpl.pg_paths(impl, "db")))

    def test_is_managed(self):
        self.assertTrue(managed.is_managed(db_node()))
        self.assertFalse(managed.is_managed({"name": "archive", "provider": {"kind": "vm"}}))
        self.assertFalse(managed.is_managed({"name": "bastion"}))


# --- Logs (master spec 7.6) ------------------------------------------------------------

class TestLogs(ManagedTest):

    def test_listed_in_game_time(self):
        self.ctx.impl[localimpl.TIMELINE] = {"shift": 2}
        self.assertEqual(self.state()["logs"], [{"file": "postgresql-2026-11-24_000000.log",
                                                 "bytes": 120,
                                                 "modified": "2026-11-24T17:00:02+02:00"}])

    def test_downloaded_into_the_players_home(self):
        outcome = managed.download_log(self.ctx, self.request(
            "download-log", file="postgresql-2026-11-24_000000.log"))
        self.assertEqual(outcome.message, "downloaded to ~/fogbank-logs/db/"
                                          "postgresql-2026-11-24_000000.log (12 bytes)")
        (data, script), = self.server.delivered
        self.assertEqual(data, b"LOG:  ready\n")
        self.assertIn("d=/home/player/fogbank-logs/db", script)
        self.assertIn('mv -f "$t" "$d/postgresql-2026-11-24_000000.log"', script)
        self.assertEqual(self.statuses, [])            # no turn, no status

    def test_a_file_not_listed_refused(self):
        self.assertEqual(self.refused(lambda: managed.download_log(
            self.ctx, self.request("download-log", file="postgresql.conf"))),
            "postgresql.conf is not a log file of db")
        self.assertEqual(self.server.delivered, [])

    def test_the_delivery_script_runs_as_written(self):
        import subprocess
        import tempfile
        home = tempfile.mkdtemp(prefix="gmtest-player.")
        self.addCleanup(__import__("shutil").rmtree, home, ignore_errors=True)
        script = managed.deliver_script("db", "x.log").replace(managed.PLAYER_HOME, home)
        subprocess.run(["sh", "-c", script], input=b"line\n", check=True)
        path = f"{home}/fogbank-logs/db/x.log"
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(), b"line\n")
        import os
        self.assertEqual(oct(os.stat(path).st_mode & 0o777), "0o644")


if __name__ == "__main__":
    unittest.main()
