"""tools/gm/provider.py: Fogbank Cloud's provider (v1.1 master spec 6, 8.5;
capture W2 §1, §2, §4 to §7) against a recorded Docker.

The game is a fresh copy of fixture-fogbank (db, a managed-db at mem.m;
archive, a vm at std.s; a bastion), fitted and rendered, its stage set
by hand. RecordedDocker answers what the provider asks of the engine (a
service's spec, its running containers, their health and limits, the
updates and rollbacks, the samples) and records every call. The bastion's
spool and state file are a temporary directory: NodeRunner runs the
claim's and the state's scripts with the local `sh`, their absolute paths
moved under it. No wait is real: the provider's sleep advances a fake
monotonic clock."""

import contextlib
import datetime
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from pathlib import Path
from unittest import mock

import yaml

from tools.gm import aging, localimpl, provider, render, requests
from tools.gm.docker import DockerError
from tools.gm.execnode import ExecResult
from tools.gm.model import GmError
from tools.tests import api_answer, read_api_request, run_gmctl
from tools.tests.test_aging import FakeSystemd
from tools.tests.test_render import (MANAGED_KEYS, SERVER_KEYS, STATE_KEYS, TYPE_KEYS,
                                     FogbankCopyTest)

UTC = datetime.timezone.utc
REAL_NOW = datetime.datetime(2026, 11, 24, 15, 30, tzinfo=UTC)
HANDOVER = "2026-11-24T14:00:00Z"
SWARM_SERVICE = "label=com.docker.swarm.service.name="
HEALTH_FORMAT = "{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}"
LIMITS_FORMAT = "{{.HostConfig.NanoCpus}} {{.HostConfig.Memory}}"

# The keys of capture W2's example (§4.7), at the levels render leaves to
# the provider (§4.5) and the events' (§5.1), in order.
USE_KEYS = ["summary", "hours"]
SUMMARY_KEYS = ["cpu_avg", "cpu_peak", "memory_avg", "memory_peak", "oom_kills",
                "throttled_seconds"]
HOUR_KEYS = ["hour", "type", "samples", "cpu_avg", "cpu_peak", "memory_avg", "memory_peak",
             "oom_kills", "throttled_seconds", "storage_used_gib"]
STORAGE_KEYS = ["size", "gib", "class", "used_gib"]
PRICE_KEYS = ["compute", "storage", "total"]
BILL_KEYS = ["account", "budget", "period", "now", "monthly", "spend", "forecast", "status",
             "servers", "days", "dimensions", "changes"]
BILL_SERVER_KEYS = ["name", "kind", "type", "storage", "hours", "monthly", "spend", "forecast"]
REQUEST_EVENT = ["seq", "at", "event", "request", "verb", "origin", "server", "args", "message"]
STATUS_EVENT = ["seq", "at", "event", "request", "verb", "origin", "server", "status", "message"]
OUTCOME_EVENT = ["seq", "at", "event", "request", "verb", "origin", "server", "outcome",
                 "message"]


class FakeClock:
    """The provider's monotonic clock and sleep: a sleep advances it."""

    def __init__(self):
        self.t = 1000.0

    def monotonic(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds


def nano(cpu):
    return int(round(float(cpu) * 1e9))


class RecordedDocker:
    """The game's engine as the provider sees it. `services`: service ->
    {labels, limits (nano CPUs, bytes), reservations, swap (`SwapBytes`,
    set through the Engine API; None: Docker's default), replicas, index
    (the spec's version), containers [{id, health, limits}], history (the
    specs a rollback goes back to)}. A CLI `service update` keeps the swap,
    as the CLI sends the spec back (interfaces §11.1).
    `next_health[service]`: the health of the next containers an update
    starts (a list, popped; "healthy" when empty); `fail_update`: the
    services whose `service update` fails; `samples[service]`: the cgroup
    figures the sampling script prints."""

    hosts = {}
    placement = {}

    def __init__(self, impl, ldir):
        self.calls = []
        self.services = {}
        self.next_health = {}
        self.fail_update = set()
        self.samples = {}
        self.counter = 0
        for name, node in impl["nodes"].items():
            res = node["resources"]
            limits = (nano(res["limits"]["cpu"]), _bytes(res["limits"]["memory"]))
            labels = dict(node.get("labels") or {})
            self.services[node["service"]] = {
                "node": name, "labels": labels, "limits": limits,
                "reservations": (nano(res["reservations"]["cpu"]),
                                 _bytes(res["reservations"]["memory"])),
                "swap": None, "replicas": 1, "index": 1, "containers": [], "history": []}
            self.start(node["service"], "healthy")
        stack = yaml.safe_load((Path(ldir) / localimpl.STACK_FILE).read_text())
        for name, node in impl["nodes"].items():
            labels = stack["services"][name]["deploy"].get("labels") or {}
            self.services[node["service"]]["labels"] = dict(labels)

    def describe(self):
        return "recorded engine"

    def on_host(self, host):
        return self

    def for_service(self, service):
        return self

    def start(self, service, health):
        self.counter += 1
        svc = self.services[service]
        svc["containers"] = [{"id": f"c{self.counter:04d}", "health": health,
                              "limits": svc["limits"]}]

    def container(self, cid):
        for svc in self.services.values():
            for c in svc["containers"]:
                if c["id"] == cid:
                    return c
        return None

    def called(self, *prefix):
        return [c for c in self.calls if tuple(c[:len(prefix)]) == prefix]

    def updates(self):
        return [c for c in self.calls if c[:2] == ["service", "update"]]

    def spec(self, service):
        svc = self.services[service]
        spec = {"Name": service, "Labels": dict(svc["labels"]),
                "TaskTemplate": {"Resources": {
                    "Limits": {"NanoCPUs": svc["limits"][0], "MemoryBytes": svc["limits"][1]},
                    "Reservations": {"NanoCPUs": svc["reservations"][0],
                                     "MemoryBytes": svc["reservations"][1]}}},
                "Mode": {"Replicated": {"Replicas": svc["replicas"]}}}
        if svc["swap"] is not None:
            spec["TaskTemplate"]["Resources"]["SwapBytes"] = svc["swap"]
        return spec

    def _push(self, svc):
        svc["history"].append((dict(svc["labels"]), svc["limits"], svc["reservations"],
                               svc["swap"], svc["replicas"]))
        svc["index"] += 1

    def _engine_api(self, stdin):
        method, path, query, body = read_api_request(stdin)
        service = path.split("/")[2].removeprefix("id-")
        svc = self.services[service]
        if method == "GET":
            return api_answer(200, {"ID": f"id-{service}", "Version": {"Index": svc["index"]},
                                    "Spec": self.spec(service)})
        assert (method, path.split("/")[3:], int(query["version"])) == \
            ("POST", ["update"], svc["index"]), (method, path, query)
        self._push(svc)
        svc["swap"] = body["TaskTemplate"]["Resources"].get("SwapBytes")
        svc["replicas"] = body["Mode"]["Replicated"]["Replicas"]
        self.start(service, "healthy")
        return api_answer(200, {"Warnings": None})


    def json(self, args):
        return json.loads(self.run(args).stdout or "null")

    def lines(self, args):
        return [line.strip() for line in (self.run(args).stdout or "").splitlines()
                if line.strip()]

    def _done(self, args, out="", rc=0, err=""):
        return subprocess.CompletedProcess(args, rc, out, err)

    def run(self, args, input=None, check=True, **kwargs):
        args = [str(a) for a in args]
        self.calls.append(args)
        if args == ["system", "dial-stdio"]:
            return self._done(args, self._engine_api(kwargs["stdin"]), err=b"")
        if args[:2] == ["service", "inspect"]:
            return self._done(args, json.dumps([{"Spec": self.spec(args[2])}]))
        if args[:2] == ["ps", "-q"]:
            service = next(a[len(SWARM_SERVICE):] for a in args if a.startswith(SWARM_SERVICE))
            svc = self.services.get(service)
            return self._done(args, "".join(f"{c['id']}\n" for c in (svc or {}).get(
                "containers", [])))
        if args[:2] == ["service", "update"]:
            service = args[-1]
            if service in self.fail_update:
                if check:
                    raise DockerError(args, 1, "Error response from daemon: rpc error")
                return self._done(args, rc=1, err="rpc error")
            svc = self.services[service]
            if "--force" not in args:
                self._push(svc)
                opt = {args[i]: args[i + 1] for i in range(len(args) - 1)
                       if args[i].startswith("--")}
                svc["limits"] = (nano(opt["--limit-cpu"]), _bytes(opt["--limit-memory"]))
                svc["reservations"] = (nano(opt["--reserve-cpu"]),
                                       _bytes(opt["--reserve-memory"]))
                key, _, value = opt["--label-add"].partition("=")
                svc["labels"][key] = value
            queue = self.next_health.get(service) or []
            self.start(service, queue.pop(0) if queue else "healthy")
            return self._done(args, service)
        if args[:2] == ["service", "rollback"]:
            service = args[-1]
            svc = self.services[service]
            (svc["labels"], svc["limits"], svc["reservations"], svc["swap"],
             svc["replicas"]) = svc["history"].pop()
            self.start(service, "healthy")
            return self._done(args, service)
        if args[0] == "inspect" and args[2] == HEALTH_FORMAT:
            c = self.container(args[3])
            return self._done(args, (c or {}).get("health", "") + "\n")
        if args[0] == "inspect" and args[2] == LIMITS_FORMAT:
            c = self.container(args[3])
            return self._done(args, f"{c['limits'][0]} {c['limits'][1]}\n")
        if args[0] == "exec" and args[-1] == "true":
            return self._done(args)
        if args[:2] == ["exec", "-i"]:
            cid = args[4]
            service = next(s for s, svc in self.services.items()
                           if any(c["id"] == cid for c in svc["containers"]))
            figures = self.samples.get(service)
            if figures is None:
                return self._done(args, rc=3, err="no cgroup")
            return self._done(args, "".join(f"{k} {v}\n" for k, v in figures.items()))
        raise AssertionError(f"unexpected docker call: {args}")


def _bytes(text):
    from tools.gm.model import parse_size
    return int(parse_size(text))


class NodeRunner:
    """The bastion as the claim and the state file reach it: the scripts run
    with the local sh, every absolute path of the kind moved under `root`.
    `down` fails as an exec on a node that is down."""

    def __init__(self, root):
        self.root = Path(root)
        self.calls = []
        self.down = False

    def path(self, absolute):
        return self.root / absolute.lstrip("/")

    def __call__(self, script, stdin):
        self.calls.append((script, stdin))
        if self.down:
            from tools.gm.execnode import ExecError
            raise ExecError("node bastion: no running container")
        for absolute in (provider.SPOOL, str(Path(provider.STATE_PATH).parent)):
            script = script.replace(absolute, str(self.path(absolute)))
        proc = subprocess.run(["sh", "-c", script], input=stdin, capture_output=True, text=True)
        return ExecResult("bastion", "root", "ctr", proc.returncode, proc.stdout, proc.stderr)


def request_file(verb, args, origin="cli", ident=None, kind="fogbank"):
    ident = ident or requests.new_id()
    data = {"kind": kind, "id": ident, "verb": verb, "args": args, "origin": origin,
            "written_at": "2026-11-24T15:02:02Z"}
    return ident, json.dumps(data).encode()


class ProviderTest(FogbankCopyTest):
    """fixture-fogbank, fitted, rendered and at stage `deployed` (or
    `handed-over` with `handed_over()`), and a Provider on RecordedDocker."""

    def setUp(self):
        super().setUp()
        self.fit()
        self.render()
        localimpl.set_stage(self.ldir, "deployed", "2026-11-24T13:00:00Z")
        node_root = tempfile.TemporaryDirectory(prefix="gmctl-provider-node-")
        self.addCleanup(node_root.cleanup)
        self.runner = NodeRunner(node_root.name)
        self.runner.path(provider.SPOOL).joinpath("requests").mkdir(parents=True)
        self.clock = FakeClock()
        for name, value in (("_sleep", self.clock.sleep), ("_monotonic", self.clock.monotonic)):
            patch = mock.patch.object(provider, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.real = REAL_NOW
        self.docker = RecordedDocker(self.impl, self.ldir)
        self.err = io.StringIO()
        self.p = self.new_provider()

    def new_provider(self):
        out = []
        self.out = out
        return provider.Provider(self.scenario, "laptop", docker=self.docker, runner=self.runner,
                                 real_clock=lambda: self.real, out=out.append)

    def handed_over(self):
        def change(st):
            localimpl.enter_stage(st, "handed-over", HANDOVER)
        localimpl.update_state(self.ldir, change)
        self.p.st = localimpl.read_state(self.ldir)

    def service(self, node):
        return self.impl["nodes"][node]["service"]

    def drop(self, verb, args, origin="cli", kind="fogbank", ident=None):
        """A request in the bastion's spool, as the wrapper writes it."""
        ident, raw = request_file(verb, args, origin, ident, kind)
        self.runner.path(provider.SPOOL).joinpath("requests", f"{ident}.json").write_bytes(raw)
        return ident

    def round(self):
        """One loop round, then every server's queue run to its end."""
        with contextlib.redirect_stderr(self.err):
            self.assertTrue(self.p.round())
            for q in list(self.p.queues.values()):
                q.join()

    def events(self):
        return requests.read_events(self.ldir / provider.EVENTS_FILE)

    def outcome(self, ident):
        found = [e for e in self.events() if e["event"] == "outcome" and e["request"] == ident]
        self.assertEqual(len(found), 1, self.events())
        return found[0]

    def statuses(self, server):
        return [e["status"] for e in self.events()
                if e["event"] == "status" and e["server"] == server]

    def state(self):
        path = self.runner.path(provider.STATE_PATH)
        return json.loads(path.read_text(encoding="utf-8"))

    def tearDown(self):
        self.p.stop()


# --- The registry (W2 §7; spec D701) ------------------------------------------------

class TestRegistry(unittest.TestCase):

    def test_the_actions_are_w2s_table(self):
        A = provider.Action
        both, managed = ("vm", "managed-db"), ("managed-db",)
        players = ("cli", "console", "gm")
        self.assertEqual(provider.ACTIONS, {
            "resize": A("tools.gm.provider:resize", both, True, True, players),
            "reboot": A("tools.gm.provider:reboot", both, True, True, players),
            "set-param": A("tools.gm.managed:set_param", managed, True, True, players),
            "enable-extension": A("tools.gm.managed:enable_extension", managed, True, True,
                                  players),
            "download-log": A("tools.gm.managed:download_log", managed, False, False,
                              ("cli", "console")),
            "params": A("tools.gm.managed:set_params", managed, True, True, ("gm",)),
            "replication-role": A("tools.gm.managed:replication_role", managed, True, True,
                                  players),
            "drop-replication-role": A("tools.gm.managed:drop_replication_role", managed, True,
                                       True, players),
            "drop-slot": A("tools.gm.managed:drop_slot", managed, True, True, players),
        })
        self.assertEqual(provider.HOOKS, {
            "initialize": "tools.gm.managed:initialize",
            "server_state": "tools.gm.managed:server_state",
            "before_resize": "tools.gm.managed:before_resize",
            "refresh_replication": "tools.gm.managed:refresh_replication"})

    def test_fogbank_is_registered_with_the_dispatcher_for_every_verb(self):
        kind = requests.registered("fogbank")
        self.assertEqual((kind.spool, kind.state_path, kind.events_file, kind.subject),
                         ("/var/spool/fogbank", "/run/fogbank/state.json",
                          "provider-events.yaml", "server"))
        self.assertEqual(set(kind.handlers), set(provider.ACTIONS))
        self.assertTrue(all(h is provider.dispatcher for h in kind.handlers.values()))

    def test_resolve_imports_at_first_use_and_a_missing_name_is_none(self):
        self.assertIs(provider.resolve("tools.gm.provider:resize"), provider.resize)
        self.assertIsNone(provider.resolve("tools.gm.no_such_module:anything"))
        self.assertIsNone(provider.resolve("tools.gm.provider:no_such_function"))

    def test_an_error_inside_an_existing_module_is_raised(self):
        with mock.patch("importlib.import_module",
                        side_effect=ModuleNotFoundError("No module named 'yaml2'", name="yaml2")):
            with self.assertRaises(ModuleNotFoundError):
                provider.resolve("tools.gm.broken_for_the_test:f")


# --- The checks (W2 §7, §5.1's messages) ---------------------------------------------

class TestChecks(ProviderTest):

    def refused(self, verb, args, origin="cli"):
        ident = self.drop(verb, args, origin)
        self.round()
        event = self.outcome(ident)
        self.assertEqual(event["outcome"], "refused")
        return event["message"]

    def test_a_players_request_before_the_hand_over_is_refused(self):
        self.assertEqual(self.refused("resize", {"server": "archive", "type": "std.m"}),
                         "requests open at the hand-over")
        self.assertEqual(self.docker.updates(), [])

    def test_the_gm_acts_before_the_hand_over(self):
        ident = self.p.spool.submit("resize", {"server": "archive", "type": "std.m"})
        self.round()
        self.assertEqual(self.outcome(ident)["outcome"], "done")
        self.assertEqual(self.outcome(ident)["origin"], "gm")

    def test_an_origin_outside_the_actions_is_refused(self):
        self.handed_over()
        self.assertEqual(self.refused("params", {"server": "db", "set": {"work_mem": "8MB"}}),
                         "params is not a verb of fogbank")
        ident = self.p.spool.submit("download-log", {"server": "db", "file": "x.log"})
        self.round()
        self.assertEqual(self.outcome(ident)["message"], "download-log is not a verb of fogbank")

    def test_a_node_that_is_no_server(self):
        self.handed_over()
        self.assertEqual(self.refused("reboot", {"server": "bastion"}),
                         "bastion is not a server")
        self.assertEqual(self.refused("reboot", {"server": "nowhere"}),
                         "nowhere is not a server")

    def test_a_verb_of_another_kind_of_server(self):
        self.handed_over()
        self.assertEqual(self.refused("set-param", {"server": "archive", "setting": "work_mem",
                                                    "value": "8MB"}),
                         "set-param does not apply to a vm server")

    def test_a_write_on_a_report_only_server_unless_from_the_gm(self):
        self.handed_over()
        self.p.servers["archive"] = dict(self.p.servers["archive"], write_policy="report-only")
        self.assertEqual(self.refused("reboot", {"server": "archive"}),
                         "not permitted on this server")
        ident = self.p.spool.submit("reboot", {"server": "archive"})
        self.round()
        self.assertEqual(self.outcome(ident)["outcome"], "done")

    def test_a_handler_that_does_not_resolve_is_not_available(self):
        self.handed_over()
        actions = dict(provider.ACTIONS, **{"set-param": provider.ACTIONS["set-param"]._replace(
            handler="tools.gm.not_built_yet:set_param")})
        with mock.patch.object(provider, "ACTIONS", actions):
            self.assertEqual(self.refused("set-param", {"server": "db", "setting": "work_mem",
                                                        "value": "8MB"}), "not available")

    @unittest.skipIf(provider.resolve("tools.gm.managed:set_param") is not None,
                     "chunk 7 has merged: its verbs are available")
    def test_chunk_7s_verbs_are_not_available_until_it_merges(self):
        self.handed_over()
        self.assertEqual(self.refused("set-param", {"server": "db", "setting": "work_mem",
                                                    "value": "8MB"}), "not available")
        self.assertEqual(self.refused("download-log", {"server": "db", "file": "x.log"}),
                         "not available")

    def test_a_type_outside_the_ladder_and_the_current_type(self):
        self.handed_over()
        self.assertEqual(self.refused("resize", {"server": "archive", "type": "std.3xl"}),
                         "std.3xl is not a type (std.s, std.m, std.l, std.xl, std.2xl, mem.s, "
                         "mem.m, mem.l, mem.xl)")
        self.assertEqual(self.refused("resize", {"server": "archive", "type": "std.s"}),
                         "archive is already std.s")
        self.assertEqual(self.docker.updates(), [])

    def test_a_resize_that_does_not_fit_is_refused_before_anything_changes(self):
        self.handed_over()
        # 4 CPUs on a host of 2: the limit exceeds the host
        self.assertEqual(self.refused("resize", {"server": "archive", "type": "std.2xl"}),
                         "insufficient capacity in zone gm-host")
        self.assertEqual(self.docker.updates(), [])
        self.assertEqual(self.statuses("archive"), [])
        self.assertEqual(self.docker.services[self.service("archive")]["labels"]["fogbank.type"],
                         "std.s")
        # Each limit within the host, the reservations not: db's 2 GiB at mem.xl
        # beside archive's 2 GiB, once archive runs at mem.xl
        ident = self.drop("resize", {"server": "archive", "type": "mem.xl"})
        self.round()
        self.assertEqual(self.outcome(ident)["outcome"], "done")
        self.assertEqual(self.refused("resize", {"server": "db", "type": "mem.xl"}),
                         "insufficient capacity in zone gm-host")
        self.assertEqual(len(self.docker.updates()), 1)
        self.assertEqual(self.statuses("db"), [])

    def test_the_live_fit_counts_the_other_servers_at_their_current_types(self):
        self.handed_over()
        ctx = self.p.context("archive")
        # archive at std.xl reserves 1 CPU: beside db's 0.25 at mem.m, the
        # bastion's 0.1 and the 0.2 headroom it fits in 2; beside db's 1 at
        # mem.xl it does not
        self.assertTrue(provider.live_fit(ctx, "std.xl", {"db": "mem.m"}))
        self.assertFalse(provider.live_fit(ctx, "std.xl", {"db": "mem.xl"}))


# --- The actions (master spec 6.7, 6.8) -----------------------------------------------

class TestResize(ProviderTest):

    def setUp(self):
        super().setUp()
        self.handed_over()

    def test_a_resize_updates_stop_first_with_the_new_resources_and_label(self):
        provider.start_servers(self.docker, self.impl)          # as deployed: swap 0
        ident = self.drop("resize", {"server": "archive", "type": "std.m"})
        self.round()
        self.assertEqual(self.docker.updates(), [[
            "service", "update", "--detach", "--update-order", "stop-first",
            "--rollback-order", "stop-first", "--limit-cpu", "0.5", "--limit-memory", "512M",
            "--reserve-cpu", "0.25", "--reserve-memory", "256M",
            "--label-add", "fogbank.type=std.m", self.service("archive")]])
        # no swap flag: the CLI sends the spec back, swap kept (interfaces §11.1)
        self.assertEqual(self.docker.services[self.service("archive")]["swap"], 0)
        event = self.outcome(ident)
        self.assertEqual((event["outcome"], event["message"], event["type"]),
                         ("done", "resized from std.s to std.m", "std.m"))
        self.assertEqual(self.statuses("archive"), ["modifying", "available"])
        self.assertEqual(self.docker.services[self.service("archive")]["labels"]["fogbank.type"],
                         "std.m")
        self.assertEqual(self.p.current_type("archive"), "std.m")

    def test_the_request_is_claimed_moved_and_removed(self):
        ident = self.drop("resize", {"server": "archive", "type": "std.m"})
        spool = self.runner.path(provider.SPOOL)
        self.round()
        self.assertEqual(list((spool / "requests").iterdir()), [])
        self.assertEqual(list((spool / "processing").iterdir()), [])
        kinds = [(e["event"], e.get("status") or e.get("outcome")) for e in self.events()]
        self.assertEqual(kinds, [("request", None), ("status", "modifying"),
                                 ("outcome", "done"), ("status", "available")])
        self.assertEqual(self.events()[0]["request"], ident)

    def test_a_managed_db_resize_calls_before_resize_first(self):
        seen = []
        hooks = types.SimpleNamespace(before_resize=lambda ctx, new: seen.append(
            (ctx.server, ctx.type, new, len(self.docker.updates()))))
        with mock.patch.dict(sys.modules, {"tools.gm.test_hooks": hooks}), \
                mock.patch.dict(provider.HOOKS, before_resize="tools.gm.test_hooks:before_resize"), \
                mock.patch.dict(provider._RESOLVED, clear=True):
            ident = self.drop("resize", {"server": "db", "type": "mem.l"})
            self.round()
        self.assertEqual(seen, [("db", "mem.m", "mem.l", 0)])
        self.assertEqual(self.outcome(ident)["outcome"], "done")

    def test_before_resize_refusing_changes_nothing(self):
        def refuse(ctx, new):
            raise requests.Refusal("shared_buffers 2048MB does not fit in 1 GiB")
        hooks = types.SimpleNamespace(before_resize=refuse)
        with mock.patch.dict(sys.modules, {"tools.gm.test_hooks": hooks}), \
                mock.patch.dict(provider.HOOKS, before_resize="tools.gm.test_hooks:before_resize"), \
                mock.patch.dict(provider._RESOLVED, clear=True):
            ident = self.drop("resize", {"server": "db", "type": "mem.s"})
            self.round()
        event = self.outcome(ident)
        self.assertEqual((event["outcome"], event["message"]),
                         ("refused", "shared_buffers 2048MB does not fit in 1 GiB"))
        self.assertNotIn("type", event)
        self.assertEqual(self.docker.updates(), [])
        self.assertEqual(self.statuses("db"), ["modifying", "available"])

    def test_a_resize_not_healthy_in_time_is_rolled_back(self):
        service = self.service("archive")
        provider.start_servers(self.docker, self.impl)          # as deployed: swap 0
        self.docker.next_health[service] = ["unhealthy"]
        began = self.clock.t
        ident = self.drop("resize", {"server": "archive", "type": "std.m"})
        self.round()
        self.assertGreaterEqual(self.clock.t - began, provider.HEALTH_TIMEOUT)
        self.assertEqual(self.docker.called("service", "rollback"),
                         [["service", "rollback", "--detach", service]])
        event = self.outcome(ident)
        self.assertEqual((event["outcome"], event["message"], event["type"]),
                         ("failed", "rolled back", "std.s"))
        self.assertEqual(self.statuses("archive"), ["modifying", "available"])
        self.assertEqual(self.docker.services[service]["labels"]["fogbank.type"], "std.s")
        self.assertEqual(self.docker.services[service]["swap"], 0)    # the spec, swap included
        self.assertIn("rolling back", self.err.getvalue())

    def test_a_rollback_that_does_not_come_back_leaves_it_failed(self):
        service = self.service("archive")
        self.docker.next_health[service] = ["unhealthy"]
        real_run = self.docker.run

        def rollback_unhealthy(args, **kw):
            result = real_run(args, **kw)
            if list(args[:2]) == ["service", "rollback"]:
                self.docker.services[service]["containers"][0]["health"] = "unhealthy"
            return result
        self.docker.run = rollback_unhealthy
        ident = self.drop("resize", {"server": "archive", "type": "std.m"})
        self.round()
        self.assertEqual(self.outcome(ident)["message"], "rolled back")
        self.assertEqual(self.statuses("archive"), ["modifying", "failed"])

    def test_an_update_that_fails_is_an_internal_error(self):
        self.docker.fail_update.add(self.service("archive"))
        ident = self.drop("resize", {"server": "archive", "type": "std.m"})
        self.round()
        event = self.outcome(ident)
        self.assertEqual((event["outcome"], event["message"]), ("failed", "internal error"))
        self.assertNotIn("type", event)
        self.assertEqual(self.statuses("archive"), ["modifying", "available"])
        self.assertIn("Traceback", self.err.getvalue())

    def test_one_change_at_a_time_per_server_in_arrival_order(self):
        first = self.drop("resize", {"server": "archive", "type": "std.m"},
                          ident="20261124T150202Z-000001")
        second = self.drop("resize", {"server": "archive", "type": "std.l"},
                           ident="20261124T150203Z-000002")
        self.round()
        outcomes = [e for e in self.events() if e["event"] == "outcome"]
        self.assertEqual([(e["request"], e["message"]) for e in outcomes],
                         [(first, "resized from std.s to std.m"),
                          (second, "resized from std.m to std.l")])
        self.assertEqual(self.statuses("archive"),
                         ["modifying", "available", "modifying", "available"])

    def test_the_queue_counts_the_requests_waiting_their_turn(self):
        gate = []
        held = threading.Event()
        real = provider.resize

        def slow(ctx, request):
            gate.append(request.id)
            held.wait(5)
            return real(ctx, request)
        with mock.patch.dict(provider._RESOLVED, {"tools.gm.provider:resize": slow}):
            self.drop("resize", {"server": "archive", "type": "std.m"},
                      ident="20261124T150202Z-000001")
            self.drop("resize", {"server": "archive", "type": "std.l"},
                      ident="20261124T150203Z-000002")
            with contextlib.redirect_stderr(self.err):
                self.p.round()
                for _ in range(200):
                    if gate:
                        break
                    time.sleep(0.01)
                self.assertEqual(self.p.queued("archive"), 1)
                self.assertEqual(self.p.queued("db"), 0)
                held.set()
                self.p.queues["archive"].join()
        self.assertEqual(self.p.queued("archive"), 0)


class TestRequestLimits(ProviderTest):
    """Master spec 8.7's per-server limit (interfaces §13.1)."""

    BUSY = "busy: db has 3 changes waiting; submit again once one is done"

    def setUp(self):
        super().setUp()
        self.handed_over()
        self.gate, self.held = [], threading.Event()

        def slow(ctx, request):
            self.gate.append(request.id)
            self.held.wait(5)
            return requests.done("rebooted")
        fast = lambda ctx, request: requests.done("downloaded")      # noqa: E731
        patch = mock.patch.dict(provider._RESOLVED, {"tools.gm.provider:reboot": slow,
                                                     "tools.gm.managed:download_log": fast})
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(self.held.set)

    def limits(self, on):
        impl = localimpl.read_implementation(self.ldir)
        impl["request_limits"] = on
        localimpl.write_implementation(self.ldir, impl)
        self.p.stop()
        self.p = self.new_provider()
        self.p.st = localimpl.read_state(self.ldir)

    def one_in_progress(self):
        """A reboot of db running, held: it does not count as waiting."""
        self.drop("reboot", {"server": "db"}, ident="20261124T150202Z-000000")
        with contextlib.redirect_stderr(self.err):
            self.p.round()
        for _ in range(500):
            if self.gate:
                break
            time.sleep(0.01)
        self.assertEqual(self.gate, ["20261124T150202Z-000000"])
        self.assertEqual(self.p.queued("db"), 0)

    def flood(self):
        """Five players' reboots of db, cli and console, then the GM's and
        a log download; returns their ids, the round run, nothing let go."""
        ids = [self.drop("reboot", {"server": "db"}, origin=("cli", "console")[k % 2],
                         ident=f"20261124T150203Z-00000{k}") for k in range(1, 6)]
        with contextlib.redirect_stderr(self.err):
            self.p.round()
        gm = self.p.spool.submit("reboot", {"server": "db"})
        log = self.drop("download-log", {"server": "db", "file": "postgresql.log"},
                        ident="20261124T150210Z-000009")
        with contextlib.redirect_stderr(self.err):
            self.p.round()
        return ids, gm, log

    def release(self):
        self.held.set()
        for q in list(self.p.queues.values()):
            q.join()

    def test_the_provider_reads_the_option(self):
        self.assertFalse(self.p.request_limits)
        self.limits(True)
        self.assertTrue(self.p.request_limits)
        impl = localimpl.read_implementation(self.ldir)
        del impl["request_limits"]          # a game fitted before chunk 13
        localimpl.write_implementation(self.ldir, impl)
        self.p.stop()
        self.p = self.new_provider()
        self.assertFalse(self.p.request_limits)

    def test_on_a_fourth_waiting_players_change_is_refused_busy(self):
        self.limits(True)
        self.one_in_progress()
        ids, gm, log = self.flood()
        refused = [e for e in self.events() if e["event"] == "outcome"
                   and e["outcome"] == "refused"]
        self.assertEqual([(e["request"], e["origin"], e["message"]) for e in refused],
                         [(ids[3], "cli", self.BUSY), (ids[4], "console", self.BUSY)])
        # the refusal is the request's event: its request event comes first
        self.assertEqual([e["event"] for e in self.events() if e["request"] == ids[3]],
                         ["request", "outcome"])
        self.assertEqual(self.p.queued("db"), 4)          # three players' and the GM's
        self.assertEqual(self.outcome(log)["outcome"], "done")
        self.release()
        for ident in ids[:3] + [gm]:
            self.assertEqual(self.outcome(ident)["outcome"], "done")
        # once one is done, the players may submit again
        again = self.drop("reboot", {"server": "db"}, ident="20261124T150300Z-00000a")
        self.round()
        self.assertEqual(self.outcome(again)["outcome"], "done")

    def test_the_gms_requests_are_never_refused(self):
        self.limits(True)
        self.one_in_progress()
        gms = [self.p.spool.submit("reboot", {"server": "db"}) for _ in range(5)]
        with contextlib.redirect_stderr(self.err):
            self.p.round()
        self.assertEqual(self.p.queued("db"), 5)
        self.release()
        for ident in gms:
            self.assertEqual(self.outcome(ident)["outcome"], "done")

    def test_off_nothing_is_refused(self):
        self.one_in_progress()
        ids, gm, log = self.flood()
        self.assertEqual(self.p.queued("db"), 6)
        self.release()
        for ident in ids + [gm, log]:
            self.assertEqual(self.outcome(ident)["outcome"], "done")


class TestReboot(ProviderTest):

    def setUp(self):
        super().setUp()
        self.handed_over()

    def test_a_reboot_is_a_forced_update(self):
        ident = self.drop("reboot", {"server": "db"})
        self.round()
        self.assertEqual(self.docker.updates(),
                         [["service", "update", "--detach", "--force", self.service("db")]])
        event = self.outcome(ident)
        self.assertEqual((event["outcome"], event["message"]), ("done", "rebooted"))
        self.assertNotIn("type", event)
        self.assertEqual(self.statuses("db"), ["rebooting", "available"])

    def test_a_reboot_not_healthy_in_time_fails(self):
        self.docker.next_health[self.service("db")] = ["unhealthy"]
        ident = self.drop("reboot", {"server": "db"})
        self.round()
        event = self.outcome(ident)
        self.assertEqual((event["outcome"], event["message"]),
                         ("failed", "not healthy 120 s after the reboot"))
        self.assertEqual(self.statuses("db"), ["rebooting", "failed"])
        self.assertEqual(self.docker.called("service", "rollback"), [])

    def test_a_finished_reboot_refreshes_the_parameter_state_in_the_next_round(self):
        # spec D764: not at the next minute's sample, and no sample taken
        for node in ("db", "archive"):
            self.docker.samples[self.service(node)] = dict(SAMPLE)
        setting = {"name": "shared_preload_libraries", "value": "pg_stat_statements"}
        pending = {"parameters": [setting], "pending_reboot": ["shared_preload_libraries"],
                   "extensions": [], "logs": []}
        applied = dict(pending, pending_reboot=[])
        reported = [pending]
        hooks = types.SimpleNamespace(server_state=lambda ctx: dict(reported[0]),
                                      initialize=lambda ctx: True)
        with mock.patch.dict(sys.modules, {"tools.gm.test_hooks": hooks}), \
                mock.patch.dict(provider.HOOKS, server_state="tools.gm.test_hooks:server_state",
                                initialize="tools.gm.test_hooks:initialize"), \
                mock.patch.dict(provider._RESOLVED, clear=True):
            self.round()                    # the minute's sample: the setting pending
            db = self.state()["servers"][0]
            self.assertEqual((db["status"], db["managed"]), ("pending reboot", pending))
            samples = self.p.hours["db"].record()["samples"]
            ident = self.drop("reboot", {"server": "db"})
            self.round()                    # the reboot runs to its end in this round
            self.assertEqual(self.outcome(ident)["outcome"], "done")
            reported[0] = applied           # the rebooted server: none pending
            self.clock.t += 5               # the next round, well within the minute
            self.real += datetime.timedelta(seconds=5)
            self.round()
        db = self.state()["servers"][0]
        self.assertEqual((db["status"], db["managed"]), ("available", applied))
        self.assertEqual(self.p.hours["db"].record()["samples"], samples)
        self.assertFalse((self.ldir / provider.USAGE_FILE).exists())
        self.assertEqual(self.statuses("db"), ["pending reboot", "rebooting", "available"])


# --- The destinations' addresses kept current (v1.3 capture W2 §2.5) ------------------

class TestRefreshReplication(ProviderTest):

    def run_round(self, managed_state, hold=False):
        called = []
        hooks = types.SimpleNamespace(initialize=lambda ctx: True,
                                      refresh_replication=lambda ctx: called.append(ctx.server))
        self.p.managed = managed_state
        with mock.patch.dict(sys.modules, {"tools.gm.test_hooks": hooks}), \
                mock.patch.dict(provider.HOOKS, initialize="tools.gm.test_hooks:initialize",
                                refresh_replication="tools.gm.test_hooks:refresh_replication"), \
                mock.patch.dict(provider._RESOLVED, clear=True):
            if hold:
                self.p.server_locks["db"].acquire()
            try:
                self.p.refresh_replication_round()
            finally:
                if hold:
                    self.p.server_locks["db"].release()
        return called

    def test_only_a_server_listing_a_role_and_never_during_a_change(self):
        role = {"replication": {"roles": [{"role": "fogbank_repl_shop"}]}}
        self.assertEqual(self.run_round({"db": {"replication": {"roles": []}}}), [])
        self.assertEqual(self.run_round({"db": role}), ["db"])
        self.assertEqual(self.run_round({"db": role}, hold=True), [])

    def test_a_turn_holds_its_servers_lock(self):
        held = []
        self.p.spool.run = lambda request, ctx: held.append(self.p.server_locks["db"].locked())
        self.p.run_turn("db", object())
        self.assertEqual(held, [True])
        self.assertFalse(self.p.server_locks["db"].locked())


# --- No swap on a server (master spec 6.3, 6.9; spec D718, D724; interfaces §11) -----

class TestStartServers(ProviderTest):

    def test_each_server_is_started_with_swap_0_through_the_engine_api(self):
        labels = {name: dict(self.docker.services[self.service(name)]["labels"])
                  for name in ("db", "archive")}
        self.assertEqual(provider.start_servers(self.docker, self.impl), ["db", "archive"])
        self.assertEqual(self.docker.updates(), [])             # no CLI update
        self.assertEqual(len(self.docker.called("system", "dial-stdio")), 6)  # GET, POST, GET
        for name in ("db", "archive"):
            svc = self.docker.services[self.service(name)]
            self.assertEqual((svc["swap"], svc["replicas"]), (0, 1))
            self.assertEqual(svc["labels"], labels[name])           # nothing else changed
        self.assertIsNone(self.docker.services[self.service("bastion")]["swap"])

    def test_a_held_server_stays_at_zero_with_its_swap_set(self):
        provider.start_servers(self.docker, self.impl, held=["archive"])
        svc = self.docker.services[self.service("archive")]
        self.assertEqual((svc["swap"], svc["replicas"]), (0, 0))
        self.assertEqual(self.docker.services[self.service("db")]["replicas"], 1)

    def test_no_server_no_call(self):
        self.assertEqual(provider.start_servers(self.docker, {"nodes": {}}), [])
        self.assertEqual(self.docker.calls, [])


class TestEngineFloor(unittest.TestCase):
    """The engine floor, API 1.52 (interfaces §11.3), the versions stubbed."""

    IMPL = {"provider": {"servers": {"db": {}, "archive": {}}},
            "nodes": {"db": {"service": "g_db", "host": "h1"},
                      "archive": {"service": "g_archive", "host": "h2"},
                      "bastion": {"service": "g_bastion", "host": "h3"}}}

    def cluster(self, manager=None, **hosts):
        """h1 the manager, h2 and h3 behind it, each at `versions` or the fakes'
        default (API 1.57)."""
        from tools.tests import FakeDocker
        return FakeDocker.cluster("h1", {h: {"versions": v} for h, v in
                                         dict({"h2": None, "h3": None}, **hosts).items()},
                                  versions=manager)

    @staticmethod
    def versions(client="1.57", server="1.57", engine="29.10.0"):
        return {"client": ("29.10.0", client), "server": (engine, server)}

    def test_at_or_above_the_floor_it_passes(self):
        docker = self.cluster(self.versions("1.52", "1.52", "29.0.0"),
                              h2=self.versions(server="1.52", engine="29.0.0"))
        self.assertIsNone(provider.engine_floor_refusal(docker, self.IMPL))

    def test_the_managers_client_below_is_refused(self):
        docker = self.cluster(self.versions(client="1.51"))
        why = provider.engine_floor_refusal(docker, self.IMPL)
        self.assertEqual(why, "local engine (its docker client): Docker Engine 29.10.0 (API "
                              "1.51) cannot run a server without swap; a game with servers "
                              "needs Docker Engine 29.0 (API 1.52) or later")

    def test_the_managers_server_below_is_refused(self):
        why = provider.engine_floor_refusal(
            self.cluster(self.versions(server="1.51", engine="28.5.2")), self.IMPL)
        self.assertRegex(why, r"^local engine: Docker Engine 28.5.2 \(API 1.51\) cannot run")

    def test_a_servers_host_below_is_refused_and_named(self):
        docker = self.cluster(h2=self.versions(server="1.47", engine="28.5.2"))
        docker.hosts["h2"].describe = lambda: "h2 (context dbagm-h2, ssh://h2)"
        why = provider.engine_floor_refusal(docker, self.IMPL)
        self.assertRegex(why, r"^h2 \(context dbagm-h2, ssh://h2\): Docker Engine 28.5.2 "
                              r"\(API 1.47\) cannot run a server without swap")
        self.assertEqual(why.count("cannot run"), 1)            # h1, h3 fine

    def test_a_host_with_no_server_is_not_checked(self):
        docker = self.cluster(h3=self.versions(server="1.40", engine="25.0.0"))
        self.assertIsNone(provider.engine_floor_refusal(docker, self.IMPL))
        self.assertEqual(docker.hosts["h3"].called("version"), [])

    def test_a_game_without_servers_is_not_checked(self):
        docker = self.cluster(self.versions("1.40", "1.40"))
        self.assertIsNone(provider.engine_floor_refusal(docker, {"nodes": self.IMPL["nodes"]}))
        self.assertEqual(docker.calls, [])


# --- The spool's claim and the events (W2 §5, §6) -----------------------------------------

class TestClaimAndEvents(ProviderTest):

    def setUp(self):
        super().setUp()
        self.handed_over()

    def test_the_events_carry_w2s_keys_in_order(self):
        self.drop("resize", {"server": "archive", "type": "std.m"})
        self.round()
        request, modifying, outcome, available = self.events()
        self.assertEqual(list(request), REQUEST_EVENT)
        self.assertEqual(list(modifying), STATUS_EVENT)
        self.assertEqual(list(outcome), OUTCOME_EVENT + ["type"])
        self.assertEqual([e["seq"] for e in self.events()], [1, 2, 3, 4])
        self.assertEqual(request["at"], "2026-11-24T15:30:00+00:00")
        self.assertEqual((modifying["request"], modifying["verb"], modifying["origin"],
                          modifying["message"]),
                         (None, None, None, "resizing from std.s to std.m"))
        self.assertEqual(request["args"], {"server": "archive", "type": "std.m"})

    def test_the_events_file_is_one_json_line_per_event(self):
        self.drop("reboot", {"server": "archive"})
        self.round()
        text = (self.ldir / provider.EVENTS_FILE).read_text()
        self.assertEqual(yaml.safe_load(text), self.events())
        for line in text.splitlines():
            self.assertTrue(line.startswith("- {"))
            json.loads(line[2:])

    def test_a_file_of_another_kind_is_refused_and_recorded(self):
        ident = self.drop("press", {"button": "red"}, kind="panel")
        self.round()
        event = self.outcome(ident)
        self.assertEqual((event["outcome"], event["message"]),
                         ("refused", "kind panel is not this spool's"))
        self.assertEqual([e["event"] for e in self.events()], ["outcome"])

    def test_a_malformed_request_is_refused(self):
        ident = self.drop("resize", {"server": "archive", "type": "std m"})
        self.round()
        self.assertEqual(self.outcome(ident)["message"],
                         "malformed request: type: 'std m' is not a name")

    def test_the_gm_side_spool_is_claimed_beside_the_bastions(self):
        gm = self.p.spool.submit("reboot", {"server": "db"})
        node = self.drop("reboot", {"server": "archive"})
        self.round()
        self.assertEqual(self.outcome(gm)["origin"], "gm")
        self.assertEqual(self.outcome(node)["origin"], "cli")
        self.assertEqual(list((self.ldir / "spool/fogbank/processing").iterdir()), [])

    def test_a_bastion_down_leaves_its_spool_and_runs_the_gms(self):
        node = self.drop("reboot", {"server": "archive"})
        gm = self.p.spool.submit("reboot", {"server": "db"})
        self.runner.down = True
        self.round()
        self.assertEqual(self.outcome(gm)["outcome"], "done")
        self.assertEqual([e for e in self.events() if e["request"] == node], [])
        self.runner.down = False
        self.round()
        self.assertEqual(self.outcome(node)["outcome"], "done")

    def test_an_interrupted_request_fails_at_the_next_start_and_is_never_reapplied(self):
        ident = self.drop("resize", {"server": "archive", "type": "std.m"})
        with mock.patch.object(provider.Provider, "route", lambda self, request: None):
            self.round()
        processing = self.runner.path(provider.SPOOL) / "processing" / f"{ident}.json"
        self.assertTrue(processing.exists())
        self.p = self.new_provider()
        self.p.st = localimpl.read_state(self.ldir)
        self.round()
        event = self.outcome(ident)
        self.assertEqual((event["outcome"], event["message"]), ("failed", requests.INTERRUPTED))
        self.assertFalse(processing.exists())
        self.assertEqual(self.docker.updates(), [])

    def test_a_restarted_provider_ends_a_change_left_in_flight(self):
        self.p.set_status("archive", "modifying", "resizing from std.s to std.m")
        self.p = self.new_provider()
        self.p.start()
        self.assertEqual(self.statuses("archive"), ["modifying", "available"])
        self.assertEqual(self.events()[-1]["message"], "the provider restarted during the change")


# --- Drift, sampling and the state file (master spec 6.9, 6.10; W2 §4) -------------------

class TestDrift(ProviderTest):

    def test_a_hand_made_update_is_drift_reported_to_the_gm_only(self):
        service = self.service("archive")
        self.round()
        self.assertIsNone(provider.read_status(self.ldir)["servers"]["archive"]["drift"])
        self.docker.services[service]["containers"][0]["limits"] = (nano(0.25), 402653184)
        self.round()
        drift = provider.read_status(self.ldir)["servers"]["archive"]["drift"]
        self.assertEqual(drift, {"service": {"cpu": 250000000, "memory": 268435456},
                                 "container": {"cpu": 250000000, "memory": 402653184}})
        self.assertIn("archive: drift:", "\n".join(self.out))
        self.assertNotIn("drift", json.dumps(self.state()))
        lines = provider.status_lines(self.ldir, self.impl, localimpl.read_state(self.ldir),
                                      now=REAL_NOW)
        self.assertIn("drift: service", "\n".join(lines))


SAMPLE = {"memory_current": 268435456, "memory_max": 1073741824, "oom_kill": 0,
          "usage_usec": 0, "throttled_usec": 0, "du_used_kib": 1468006}


class TestSampling(ProviderTest):

    def setUp(self):
        super().setUp()
        self.docker.samples[self.service("db")] = dict(SAMPLE)
        self.docker.samples[self.service("archive")] = dict(SAMPLE, memory_current=26843545,
                                                            du_used_kib=1153434)

    def advance(self, seconds, **figures):
        self.clock.t += seconds
        self.real += datetime.timedelta(seconds=seconds)
        self.docker.samples[self.service("db")].update(figures)

    def test_the_sampling_script_reads_the_cgroup_and_the_volume(self):
        self.round()
        # the sample's exec (chunk 7's hooks read db's status through psql first)
        call = [c for c in self.docker.calls if c[:2] == ["exec", "-i"] and "sh" in c][0]
        self.assertEqual(call[-4:], ["sh", "-s", "--", "/var/lib/postgresql/19/data"])

    def test_storage_use_is_the_volumes_own_bytes_by_du(self):
        # spec D751: `du -skx` on the mount path, never `df` (the host's filesystem)
        line = [l for l in provider.SAMPLE_SCRIPT.splitlines() if '"$1"' in l]
        self.assertEqual(len(line), 1)
        self.assertIn('du -skx "$1"', line[0])
        self.assertNotIn("df ", provider.SAMPLE_SCRIPT)
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "base").mkdir()
            (Path(tmp) / "base" / "1").write_bytes(os.urandom(3 * 1024 * 1024))
            (Path(tmp) / "pg_wal").mkdir()
            (Path(tmp) / "pg_wal" / "0001").write_bytes(os.urandom(1024 * 1024))
            out = subprocess.run(["sh", "-s", "--", tmp], input=line[0], text=True,
                                 capture_output=True, check=True).stdout
        used = provider.parse_sample(out)["du_used_kib"]
        self.assertGreaterEqual(used, 4096)            # data and WAL, everything under the mount
        self.assertLess(used, 4096 + 64)

    def test_every_minute_into_the_game_hours_record(self):
        self.round()
        self.advance(30, usage_usec=3_000_000)
        self.round()                                   # under a minute: no sample
        self.advance(30, usage_usec=6_000_000, throttled_usec=500_000, oom_kill=1,
                     memory_current=536870912)
        self.round()
        record = self.p.hours["db"].record()
        self.assertEqual(list(record), HOUR_KEYS)
        self.assertEqual(record["samples"], 2)
        self.assertEqual(record["hour"], "2026-11-24T15:00:00+00:00")
        self.assertEqual(record["type"], "mem.m")
        self.assertEqual(record["cpu_avg"], 0.2)       # 6 s of CPU in 60 s at 0.5 CPU
        self.assertEqual((record["memory_avg"], record["memory_peak"]), (0.375, 0.5))
        self.assertEqual((record["oom_kills"], record["throttled_seconds"]), (1, 0.5))
        self.assertEqual(record["storage_used_gib"], 1.4)
        self.assertEqual(self.p.use_since, "2026-11-24T15:30:00+00:00")

    def test_a_closed_hour_goes_to_the_usage_file(self):
        self.round()
        self.advance(31 * 60)
        self.round()
        lines = requests.read_events(self.ldir / provider.USAGE_FILE)
        self.assertEqual([(r["server"], r["hour"]) for r in lines],
                         [("db", "2026-11-24T15:00:00+00:00"),
                          ("archive", "2026-11-24T15:00:00+00:00")])
        self.assertEqual(list(lines[0]), ["server"] + HOUR_KEYS)
        self.assertTrue((self.ldir / provider.USAGE_FILE).read_text().startswith("- {"))
        hours = self.state()["servers"][0]["use"]["hours"]
        self.assertEqual([h["hour"] for h in hours],
                         ["2026-11-24T15:00:00+00:00", "2026-11-24T16:00:00+00:00"])

    def test_the_summary_weights_the_averages_by_samples(self):
        hours = [dict(cpu_avg=0.1, cpu_peak=0.3, memory_avg=0.2, memory_peak=0.4, oom_kills=1,
                      throttled_seconds=1.5, samples=60),
                 dict(cpu_avg=0.4, cpu_peak=0.5, memory_avg=0.5, memory_peak=0.6, oom_kills=0,
                      throttled_seconds=0.25, samples=20)]
        self.assertEqual(provider.summary(hours), {
            "cpu_avg": 0.175, "cpu_peak": 0.5, "memory_avg": 0.275, "memory_peak": 0.6,
            "oom_kills": 1, "throttled_seconds": 1.75})
        self.assertEqual(provider.summary([]), {k: None for k in SUMMARY_KEYS})

    def test_a_fake_game_samples_from_the_tails_start_only(self):
        self.impl["timeline"] = {"virtual_t0": "2026-11-17T12:00:00Z"}
        self.p.impl = self.impl
        self.round()
        self.assertEqual(self.p.hours, {})
        self.assertIsNone(self.state()["use_since"])
        localimpl.update_state(self.ldir, lambda st: st.update(clean_restart={"outcome": "ok"}))
        self.round()
        self.assertEqual(set(self.p.hours), {"db", "archive"})

    def test_a_server_that_cannot_be_sampled_is_skipped(self):
        del self.docker.samples[self.service("archive")]
        self.round()
        self.assertEqual(set(self.p.hours), {"db"})
        self.assertIn("sample of archive", "\n".join(self.out))


class TestStateFile(ProviderTest):

    def setUp(self):
        super().setUp()
        self.handed_over()
        for node in ("db", "archive"):
            self.docker.samples[self.service(node)] = dict(SAMPLE)

    def assert_keys(self, state):
        self.assertEqual(list(state), STATE_KEYS)
        for server in state["servers"]:
            self.assertEqual(list(server), SERVER_KEYS)
            self.assertEqual(list(server["storage"]), STORAGE_KEYS)
            self.assertEqual(list(server["price"]), PRICE_KEYS)
            self.assertEqual(list(server["use"]), USE_KEYS)
            self.assertEqual(list(server["use"]["summary"]), SUMMARY_KEYS)
            for hour in server["use"]["hours"]:
                self.assertEqual(list(hour), HOUR_KEYS)
            if server["kind"] == "managed-db":
                self.assertEqual(list(server["managed"]), MANAGED_KEYS)
            else:
                self.assertIsNone(server["managed"])
        for t in state["types"]:
            self.assertEqual(list(t), TYPE_KEYS)
        self.assertEqual([list(s) for s in state["storage"]], [["class", "monthly_per_gib"]])
        self.assertEqual(list(state["bill"]), BILL_KEYS)
        for server in state["bill"]["servers"]:
            self.assertEqual(list(server), BILL_SERVER_KEYS)

    def test_a_written_state_carries_exactly_w2s_keys(self):
        self.drop("resize", {"server": "archive", "type": "std.m"})
        self.round()
        self.round()
        state = self.state()
        self.assert_keys(state)
        self.assertEqual((state["source"], state["accepting"], state["now"]),
                         ("provider", True, "2026-11-24T15:30:00+00:00"))
        archive = state["servers"][1]
        self.assertEqual((archive["type"], archive["status"], archive["queued"]),
                         ("std.m", "available", 0))
        self.assertEqual(archive["price"],
                         render.initial_fogbank_state(self.p.scenario, self.impl, REAL_NOW)
                         ["servers"][1]["price"] | {"compute": 30.0, "total": 34.0})
        self.assertEqual(archive["storage"]["used_gib"], 1.4)
        self.assertEqual(state["events"], self.events())
        self.assertEqual(state["bill"]["changes"][0]["to"], "std.m")
        self.assertEqual(state["bill"]["period"]["start"], "2026-11-01T00:00:00+00:00")

    def test_the_state_file_is_root_0444_written_whole(self):
        self.round()
        path = self.runner.path(provider.STATE_PATH)
        self.assertEqual(path.stat().st_mode & 0o777, 0o444)
        self.assertEqual(path.parent.stat().st_mode & 0o777, 0o755)
        self.assertEqual([p.name for p in path.parent.iterdir()], ["state.json"])

    def test_no_bill_while_no_hand_over_time_is_known(self):
        localimpl.update_state(self.ldir, lambda st: st.update(
            stage="deployed", history=[h for h in st["history"] if h["stage"] != "handed-over"]))
        self.round()
        self.assertIsNone(self.state()["bill"])
        self.assertFalse(self.state()["accepting"])

    def test_written_at_most_once_a_round_and_again_when_due(self):
        def writes():
            return len([c for c in self.runner.calls if "mktemp" in c[0]])
        self.round()
        self.assertEqual(writes(), 1)                  # the first round, the bastion seen
        self.round()
        self.assertEqual(writes(), 1)                  # nothing changed
        held = threading.Event()
        real = provider.reboot

        def held_reboot(ctx, request):
            held.wait(5)
            return real(ctx, request)
        with mock.patch.dict(provider._RESOLVED, {"tools.gm.provider:reboot": held_reboot}):
            self.drop("reboot", {"server": "archive"})
            with contextlib.redirect_stderr(self.err):
                self.p.round()
            self.assertEqual(writes(), 2)              # its request event, in the claim's round
            held.set()
            self.p.queues["archive"].join()
        self.round()
        self.assertEqual(writes(), 3)                  # its worker's events, the next round
        self.round()
        self.assertEqual(writes(), 3)
        self.docker.start(self.service("bastion"), "healthy")    # a restart empties /run
        self.round()
        self.assertEqual(writes(), 4)
        self.advance_minute()
        self.round()
        self.assertEqual(writes(), 5)                  # each sampling round

    def advance_minute(self):
        self.clock.t += provider.SAMPLE_PERIOD
        self.real += datetime.timedelta(seconds=provider.SAMPLE_PERIOD)

    def test_a_failed_write_is_tried_again_next_round(self):
        self.runner.down = True
        self.round()
        self.runner.down = False
        self.round()
        self.assertTrue(self.runner.path(provider.STATE_PATH).exists())

    def test_a_gm_request_is_in_the_players_form_in_the_state_only(self):
        """Spec D712, W2 §5.1: a `gm` resize and a `gm` `params` of one
        setting read in the state as the `console` resize and `set-param`
        they amount to; the events file keeps `gm`."""
        def request(ident, verb, args, origin, outcome, message, **fields):
            server = args["server"]
            append = self.p.spool.append_event
            append({"event": "request", "request": ident, "verb": verb, "origin": origin,
                    "server": server, "args": args, "message": ""})
            append({"event": "status", "request": None, "verb": None, "origin": None,
                    "server": server, "status": "modifying", "message": f"modifying {server}"})
            append({"event": "outcome", "request": ident, "verb": verb, "origin": origin,
                    "server": server, "outcome": outcome, "message": message, **fields})
            append({"event": "status", "request": None, "verb": None, "origin": None,
                    "server": server, "status": "available", "message": ""})
        resize = {"server": "archive", "type": "std.m"}
        request("20261124T150202Z-00000a", "resize", resize, "gm", "done",
                "resized from std.s to std.m", type="std.m")
        request("20261124T150302Z-00000b", "resize", resize, "console", "done",
                "resized from std.s to std.m", type="std.m")
        request("20261124T150402Z-00000c", "params", {"server": "db", "set": {"work_mem": "8MB"}},
                "gm", "done", "work_mem set to 8MB")
        request("20261124T150502Z-00000d", "set-param",
                {"server": "db", "setting": "work_mem", "value": "8MB"}, "console", "done",
                "work_mem set to 8MB")
        path = self.ldir / provider.EVENTS_FILE
        before = path.read_bytes()
        state = self.p.build_state()
        self.assertEqual(path.read_bytes(), before)
        self.assertNotIn('"gm"', json.dumps(state, ensure_ascii=False))
        events = state["events"]
        self.assertEqual(len(events), 16)

        def players(event):
            return {k: v for k, v in event.items() if k not in ("seq", "at", "request")}
        written = self.events()
        for gm, console in ((events[0:4], events[4:8]), (events[8:12], events[12:16])):
            self.assertEqual([players(e) for e in gm], [players(e) for e in console])
            self.assertEqual([list(e) for e in gm], [list(e) for e in console])
            first = gm[0]["seq"] - 1
            self.assertEqual([(e["seq"], e["at"], e["request"]) for e in gm],
                             [(e["seq"], e["at"], e["request"]) for e in written[first:first + 4]])
        self.assertEqual(list(events[8]["args"]), ["server", "setting", "value"])
        self.assertEqual([e["origin"] for e in written if e["event"] != "status"],
                         ["gm", "gm", "console", "console", "gm", "gm", "console", "console"])
        self.assertEqual(written[8]["verb"], "params")
        self.assertEqual(state["bill"]["changes"][0]["to"], "std.m")

    def test_a_gm_params_of_several_settings_changes_its_origin_only(self):
        args = {"server": "db", "set": {"work_mem": "8MB", "maintenance_work_mem": "64MB"}}
        self.p.spool.append_event({"event": "request", "request": "20261124T150402Z-00000c",
                                   "verb": "params", "origin": "gm", "server": "db",
                                   "args": args, "message": ""})
        self.p.spool.append_event({"event": "outcome", "request": "20261124T150402Z-00000c",
                                   "verb": "params", "origin": "gm", "server": "db",
                                   "outcome": "refused", "message": "work_mem: from 1MB to 64MB"})
        written = self.events()
        events = self.p.build_state()["events"]
        self.assertEqual(events, [e | {"origin": "console"} for e in written])
        self.assertEqual([list(e) for e in events], [list(e) for e in written])

    def test_the_managed_hooks_state_replaces_renders(self):
        managed = {"parameters": [], "pending_reboot": ["shared_buffers"], "extensions": [],
                   "logs": []}
        hooks = types.SimpleNamespace(server_state=lambda ctx: dict(managed),
                                      initialize=lambda ctx: True)
        with mock.patch.dict(sys.modules, {"tools.gm.test_hooks": hooks}), \
                mock.patch.dict(provider.HOOKS, server_state="tools.gm.test_hooks:server_state",
                                initialize="tools.gm.test_hooks:initialize"), \
                mock.patch.dict(provider._RESOLVED, clear=True):
            self.round()
        db = self.state()["servers"][0]
        self.assertEqual(db["managed"], managed)
        self.assertEqual(db["status"], "pending reboot")
        self.assertEqual(self.p.initialized, {"db"})


class TestGameGone(ProviderTest):

    def test_the_loop_ends_when_the_game_is_torn_down_or_replaced(self):
        self.assertTrue(self.p.round())
        localimpl.update_state(self.ldir, lambda st: st.update(stage="torn-down"))
        self.assertFalse(self.p.round())
        localimpl.update_state(self.ldir, lambda st: st.update(stage="deployed",
                                                               game_id="other-game"))
        self.assertFalse(self.p.round())


# --- The GM side: status, apply, params, stop (master spec 6.11; spec D700) ----------------

class TestGmSide(ProviderTest):

    def test_status_lines_before_the_loop_ran(self):
        lines = provider.status_lines(self.ldir, self.impl, localimpl.read_state(self.ldir),
                                      now=REAL_NOW)
        self.assertEqual(lines[0], f"  provider: not started (unit dbagm-{self.gid}_provider"
                                   ".service)")
        self.assertEqual(lines[1:3], ["    db (managed-db): mem.m, unknown",
                                      "    archive (vm): std.s, unknown"])
        self.assertEqual(lines[3], "    bill: none yet (no hand-over time known)")

    def test_status_lines_of_a_running_loop_with_the_bill(self):
        self.handed_over()
        self.round()
        lines = provider.status_lines(self.ldir, self.impl, localimpl.read_state(self.ldir),
                                      now=REAL_NOW + datetime.timedelta(seconds=10))
        self.assertTrue(lines[0].startswith("  provider: running, last round "
                                            "2026-11-24T15:30:00Z; players' requests open"))
        self.assertEqual(lines[1], "    db (managed-db): mem.m, available")
        self.assertRegex(lines[3], r"^    bill: [0-9.]+ € a month; spend [0-9.]+ €, forecast "
                                   r"[0-9.]+ € of a budget of 100 € \(")
        later = provider.status_lines(self.ldir, self.impl, localimpl.read_state(self.ldir),
                                      now=REAL_NOW + datetime.timedelta(minutes=5))
        self.assertIn("provider: not running", later[0])

    def test_no_lines_in_a_game_with_no_server(self):
        self.assertEqual(provider.status_lines(self.ldir, {"game_id": "g"}, {}), [])

    def test_apply_is_refused_while_the_loop_is_not_running(self):
        with self.assertRaisesRegex(GmError, "is not running .*nothing submitted"):
            provider.apply(self.scenario, "laptop", "archive", "std.m")
        self.assertEqual(provider.gm_waiting(self.ldir), [])

    def test_apply_submits_a_gm_resize_and_waits_for_its_outcome(self):
        self.round()
        polls = []

        def sleep(seconds):
            polls.append(seconds)
            self.round()
        ident, event = provider.apply(self.scenario, "laptop", "archive", "std.m", now=REAL_NOW,
                                      sleep=sleep)
        self.assertEqual(event["request"], ident)
        self.assertEqual((event["origin"], event["outcome"], event["type"]),
                         ("gm", "done", "std.m"))
        self.assertEqual(provider.outcome_text(event), "done: resized from std.s to std.m")

    def test_params_reads_its_file_and_submits_the_gm_only_verb(self):
        self.round()
        path = self.tmp / "params.yaml"
        path.write_text("work_mem: 8MB\nautovacuum: on\nmax_connections: 50\n")
        self.assertEqual(provider.read_params_file(path),
                         {"work_mem": "8MB", "autovacuum": "on", "max_connections": "50"})
        ident, event = provider.params(self.scenario, "laptop", "db", path, now=REAL_NOW,
                                       timeout=0, sleep=lambda s: None)
        self.assertIsNone(event)
        raw = json.loads((self.ldir / "spool/fogbank/requests" / f"{ident}.json").read_text())
        self.assertEqual((raw["verb"], raw["origin"], raw["args"]),
                         ("params", "gm", {"server": "db", "set": {
                             "work_mem": "8MB", "autovacuum": "on", "max_connections": "50"}}))
        self.assertEqual(provider.gm_waiting(self.ldir), [ident])

    def test_a_malformed_gm_request_is_refused_before_the_spool(self):
        self.round()
        with self.assertRaisesRegex(GmError, "malformed request: type: 'std m' is not a name"):
            provider.apply(self.scenario, "laptop", "archive", "std m", now=REAL_NOW)

    def test_the_status_command(self):
        self.round()
        text = provider.status_text(self.scenario, "laptop", now=REAL_NOW)
        self.assertTrue(text.startswith(f"Game {self.gid}: Fogbank provider\n  provider: "
                                        "running"))
        self.assertTrue(text.endswith("GM-side requests not yet claimed: none"))

    def test_the_command_line(self):
        proc = run_gmctl("provider", "status", self.scenario, "--playground", "laptop")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("  provider: not started", proc.stdout)
        proc = run_gmctl("provider", "apply", self.scenario, "--playground", "laptop", "archive",
                         "std.m")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stderr.strip(),
                         f"gmctl provider: the provider of game {self.gid} is not running (unit "
                         f"dbagm-{self.gid}_provider.service): nothing submitted")

    def test_stop_stops_the_unit(self):
        systemd = FakeSystemd(self.tmp)
        self.assertEqual(provider.stop(self.scenario, "laptop", systemd=systemd),
                         f"dbagm-{self.gid}_provider.service")
        self.assertEqual(systemd.calls, [["stop", f"dbagm-{self.gid}_provider.service"]])

    def test_run_ends_at_once_on_a_game_not_deployed(self):
        localimpl.update_state(self.ldir, lambda st: st.update(stage="rendered"))
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(provider.run(self.scenario, "laptop"), 0)
        self.assertIn("nothing deployed, nothing run", err.getvalue())

    def test_run_ends_at_once_on_another_games_unit(self):
        err = io.StringIO()
        with mock.patch.dict("os.environ", {aging.GAME_ENV: "another-game"}), \
                contextlib.redirect_stderr(err):
            self.assertEqual(provider.run(self.scenario, "laptop"), 0)
        self.assertIn("the unit is game another-game's", err.getvalue())


# --- The unit (master spec 6.11) ----------------------------------------------------------

class TestUnit(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="gmctl-provider-unit-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.systemd = FakeSystemd(self.root)

    def test_the_units_text(self):
        text = provider.unit_text("g1-abc", "/srv/my scenario", "laptop")
        self.assertIn("Description=db_audit_gm game g1-abc: Fogbank provider\n", text)
        self.assertIn("Type=simple\nEnvironment=DBAGM_GAME=g1-abc\n", text)
        self.assertIn(' provider run "/srv/my scenario" --playground laptop\n', text)
        self.assertIn("Restart=on-failure\n", text)
        self.assertIn("WantedBy=default.target\n", text)

    def test_install_restart_and_remove(self):
        unit = provider.install_unit(self.systemd, "g1-abc", "/srv/s", "laptop")
        self.assertEqual(unit, "dbagm-g1-abc_provider.service")
        self.assertEqual(self.systemd.files(), {unit})
        self.assertIn(unit, self.systemd.active)
        self.assertIn(unit, self.systemd.enabled)
        self.assertEqual(provider.restart_unit(self.systemd, "g1-abc"), unit)
        self.assertIsNone(provider.restart_unit(self.systemd, "other"))
        self.assertEqual(provider.remove_unit(self.systemd, "g1-abc"), unit)
        self.assertEqual(self.systemd.files(), set())
        self.assertNotIn(unit, self.systemd.active | self.systemd.enabled)
        self.assertIsNone(provider.remove_unit(self.systemd, "g1-abc"))

    def test_remove_does_nothing_when_the_manager_does_not_answer(self):
        provider.install_unit(self.systemd, "g1-abc", "/srv/s", "laptop")
        self.systemd.up = False
        self.assertIsNone(provider.remove_unit(self.systemd, "g1-abc"))
        self.assertEqual(self.systemd.files(), {"dbagm-g1-abc_provider.service"})


if __name__ == "__main__":
    unittest.main()
