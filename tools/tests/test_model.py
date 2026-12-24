"""Scenario loading and completeness (tools/gm/model.py)."""

import copy
import datetime
import shutil
import tempfile
import types
import unittest
import unittest.mock
from pathlib import Path

import yaml

from tools.gm import coherence, fit, fogbank, localimpl, mapping, model, render
from tools.tests import REPO_ROOT, FIXTURES, FIXTURE_SCENARIO, ScenarioCopyTest
from tools.tests.test_compose import OwnersAloneCase

FIXTURE_MOUNTED = FIXTURES / "fixture-mounted"
FIXTURE_MONITORING = FIXTURES / "fixture-monitoring"


def repo_yaml_files():
    """Every YAML file in the repository, local implementations aside."""
    skip = {".git", "local", "__pycache__"}
    for path in sorted(REPO_ROOT.rglob("*")):
        if path.suffix in (".yaml", ".yml") and path.is_file() \
                and not skip.intersection(path.relative_to(REPO_ROOT).parts):
            yield path


class TestRepositoryYaml(unittest.TestCase):

    def test_every_yaml_file_loads(self):
        files = list(repo_yaml_files())
        names = {p.name for p in files}
        # templates, brick.yaml, fault.yaml and scenario.yaml are all covered
        for expected in ("scenario.yaml", "brick.yaml", "fault.yaml", "answer-key.yaml"):
            self.assertIn(expected, names)
        for path in files:
            with self.subTest(path=str(path.relative_to(REPO_ROOT))):
                with path.open() as fh:
                    list(yaml.safe_load_all(fh))

    def test_catalog_bricks_are_complete(self):
        for brick_dir in sorted(p for p in (REPO_ROOT / "bricks").iterdir() if p.is_dir()):
            with self.subTest(brick=brick_dir.name):     # beside them, CATALOGUE.md (v1.2 5.7)
                self.assertEqual(model.check_brick_dir(brick_dir), [])

    def test_catalog_faults_are_complete(self):
        faults = REPO_ROOT / "faults"
        for fault_dir in sorted(faults.iterdir()) if faults.is_dir() else []:
            with self.subTest(fault=fault_dir.name):
                self.assertEqual(model.check_fault_dir(fault_dir), [])

    def test_catalog_purposes_are_complete(self):
        purposes = REPO_ROOT / "purposes"
        for purpose_dir in sorted(purposes.iterdir()) if purposes.is_dir() else []:
            with self.subTest(purpose=purpose_dir.name):
                self.assertEqual(model.check_purpose_dir(purpose_dir), [])

    def test_catalog_domains_are_complete(self):
        domains = REPO_ROOT / "domains"
        self.assertTrue((domains / "shop" / "domain.yaml").is_file())
        for domain_dir in sorted(domains.iterdir()) if domains.is_dir() else []:
            with self.subTest(domain=domain_dir.name):
                self.assertEqual(model.check_domain_dir(domain_dir), [])

    def test_repo_scenarios_load(self):
        scenarios = REPO_ROOT / "scenarios"
        for sdir in sorted(scenarios.iterdir()) if scenarios.is_dir() else []:
            with self.subTest(scenario=sdir.name):
                model.load_scenario(sdir)


class TestTemplateSchema(unittest.TestCase):

    def test_required_keys_come_from_the_template(self):
        schema = model.template_schema("scenario.yaml")
        self.assertIn("session_length_minutes", schema.fields)
        node = schema.fields["nodes"].child.item
        self.assertFalse(node.fields["name"].optional)
        # from v1.1 resources: is optional in the template, a server's being derived; the
        # loader still requires it on every other node (TestServerRefusals)
        self.assertTrue(node.fields["resources"].optional)
        self.assertFalse(node.fields["resources"].child.fields["limits"].optional)
        self.assertTrue(node.fields["data"].optional)
        self.assertTrue(node.fields["published_ports"].allow_empty)
        self.assertTrue(node.fields["parameters"].allow_empty)
        self.assertFalse(schema.fields["fault_instances"].allow_empty)

    def test_commented_out_keys_are_not_required(self):
        schema = model.template_schema("brick.yaml")
        self.assertNotIn("footprint_ranges", schema.fields)
        self.assertNotIn("extra", schema.fields)
        self.assertIn("processes", schema.fields)
        params = schema.fields["parameters"].child
        self.assertIn("default", params.free.child.fields)
        self.assertTrue(params.free.child.fields["default"].allow_null)

    def test_continuation_comment_marks_optional(self):
        schema = model.template_schema("answer-key.yaml")
        acceptable = schema.fields["instances"].child.item.fields["acceptable"].child
        self.assertFalse(acceptable.fields["diagnosis"].optional)
        self.assertTrue(acceptable.fields["proposal"].optional)
        self.assertTrue(acceptable.fields["fix"].optional)


class TestLoadFixture(unittest.TestCase):

    def test_fixture_loads(self):
        sc = model.load_scenario(FIXTURE_SCENARIO)
        self.assertEqual(sc.id, "fixture-audit")
        self.assertEqual([n["name"] for n in sc.nodes], ["bastion", "db"])
        self.assertEqual(sc.bricks["db"].id, "postgres")
        self.assertEqual(sc.bricks["db"].source, "catalog")
        self.assertEqual(sc.bricks["bastion"].dir, REPO_ROOT / "bricks" / "bastion")
        fault = sc.faults["f1"]
        self.assertEqual(fault.source, "scenario")
        self.assertEqual(fault.dir, FIXTURE_SCENARIO / "faults" / "fixture-random-page-cost")
        state_fault = sc.faults["f2"]
        self.assertEqual(state_fault.data["injection"]["kind"], "state")
        self.assertEqual(sc.node("db")["data"]["file"], "data/db.sql")


class RefusalAsserts:

    catalog_root = None                 # the repository's, unless a test sets its own

    def load(self):
        return model.load_scenario(self.scenario, self.catalog_root or model.REPO_ROOT)

    def assertRefused(self, *fragments):
        with self.assertRaises(model.IncompleteScenario) as cm:
            self.load()
        text = "\n".join(cm.exception.missing)
        for fragment in fragments:
            self.assertIn(fragment, text)
        return cm.exception.missing


class TestRefusals(RefusalAsserts, ScenarioCopyTest):

    def test_every_missing_item_is_listed(self):
        def change(d):
            del d["title"]
            del self.node(d, "db")["resources"]["reservations"]["disk"]
            d["background"] = "<Short GM-facing summary>"
        self.edit_yaml("scenario.yaml", change)
        (self.scenario / "player" / "story.md").unlink()
        missing = self.assertRefused(
            "scenario.yaml: title",
            "nodes[db].resources.reservations.disk",
            "background",
            "player/story.md",
        )
        self.assertGreaterEqual(len(missing), 4)
        self.assertIn("placeholder", "\n".join(missing))

    def test_empty_list_only_where_allowed(self):
        self.edit_yaml("scenario.yaml", lambda d: d.update(flows=[]))
        self.assertRefused("scenario.yaml: flows")

    def test_pinned_version_mismatch(self):
        self.edit_yaml("scenario.yaml",
                       lambda d: self.node(d, "db")["brick"].update(version="0.10.0"))
        self.assertRefused("nodes[db].brick", "0.10.0", "0.9.0")

    def test_unknown_brick(self):
        self.edit_yaml("scenario.yaml",
                       lambda d: self.node(d, "db")["brick"].update(id="mysql"))
        self.assertRefused("nodes[db].brick", "mysql")

    def test_scenario_local_brick_resolved_first(self):
        local = self.scenario / "bricks" / "bastion"
        shutil.copytree(REPO_ROOT / "bricks" / "bastion", local)
        sc = model.load_scenario(self.scenario)
        self.assertEqual(sc.bricks["bastion"].source, "scenario")
        self.assertEqual(sc.bricks["bastion"].dir, local)

    def test_incomplete_local_brick_makes_scenario_incomplete(self):
        local = self.scenario / "bricks" / "bastion"
        shutil.copytree(REPO_ROOT / "bricks" / "bastion", local)
        (local / "docs" / "gm.md").unlink()
        self.assertRefused("bricks/bastion", "docs/gm.md")

    def test_seed_files_must_cover_brick_seed(self):
        self.edit_yaml("scenario.yaml",
                       lambda d: self.node(d, "db")["seed_files"].pop("pg_hba.conf"))
        self.assertRefused("nodes[db].seed_files", "pg_hba.conf")

    def test_widened_envelope_refused(self):
        def change(d):
            self.node(d, "db")["knobs"][0]["envelope"] = {"min": "16MB", "max": "256MB"}
        self.edit_yaml("scenario.yaml", change)
        self.assertRefused("shared_buffers", "widen")

    def test_knob_initial_must_match_seed(self):
        def change(d):
            self.node(d, "db")["knobs"][1]["initial"] = "8MB"
        self.edit_yaml("scenario.yaml", change)
        self.assertRefused("work_mem", "seed")

    def test_missing_knob_refused(self):
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "db")["knobs"].pop())
        self.assertRefused("autovacuum")

    def test_role_and_write_policy_checked(self):
        def change(d):
            self.node(d, "bastion")["write_policy"] = "fixable"
            self.node(d, "db")["role"] = "bastion"
        self.edit_yaml("scenario.yaml", change)
        self.assertRefused("nodes[bastion].write_policy", "nodes[db].role")

    def test_answer_key_one_entry_per_instance(self):
        self.edit_yaml("gm/answer-key.yaml", lambda d: d.update(instances=[]))
        self.assertRefused("answer-key.yaml", "f1")

    def test_known_instance_needs_an_issue(self):
        def change(d):
            d["fault_instances"][0]["visibility"] = "known"
        self.edit_yaml("scenario.yaml", change)
        self.assertRefused("f1", "known")

    def test_session_length_at_most_240(self):
        self.edit_yaml("scenario.yaml", lambda d: d.update(session_length_minutes=300))
        self.assertRefused("session_length_minutes")

    def test_placement_covers_every_node(self):
        self.edit_yaml("scenario.yaml",
                       lambda d: d["designed_for"]["placement"].pop("db"))
        self.assertRefused("designed_for.placement", "db")

    def test_incomplete_local_fault(self):
        (self.scenario / "faults" / "fixture-random-page-cost" / "checks" / "fixed.sh").unlink()
        self.assertRefused("faults/fixture-random-page-cost", "checks/fixed.sh")

    def test_fault_parameter_env_names(self):
        self.assertEqual(model.fault_env_name("table-name"), "FAULT_TABLE_NAME")
        self.assertEqual(model.fault_env_name("db2_name"), "FAULT_DB2_NAME")
        for bad in ("2nd", "_x", "a.b", "naïve", "a b", ""):
            self.assertIsNone(model.fault_env_name(bad), bad)

    def test_invalid_parameter_name_refused_at_load(self):
        def change(d):
            d["parameters"]["a.b"] = {"description": "x", "default": 1, "required": False}
            d["parameters"]["table_name"] = {"description": "x", "default": "t",
                                             "required": False}
        self.edit_yaml("faults/fixture-dropped-index/fault.yaml", change)
        self.assertRefused("fault.yaml: parameters.a.b: not a valid environment name",
                           "parameters.table_name: same environment name FAULT_TABLE_NAME")

    def test_list_or_map_parameter_refused_at_load(self):
        def fault(d):
            d["parameters"]["database"]["default"] = ["shop"]
        def scenario(d):
            d["fault_instances"][1]["parameters"]["column"] = {"name": "customer_id"}
        self.edit_yaml("faults/fixture-dropped-index/fault.yaml", fault)
        self.edit_yaml("scenario.yaml", scenario)
        self.assertRefused("parameters.database.default: a list or map",
                           "fault_instances[f2].parameters.column: a list or map")

    def test_yaml_syntax_error_is_reported(self):
        (self.scenario / "scenario.yaml").write_text("id: [unclosed\n")
        self.assertRefused("scenario.yaml")


class MountedCopyTest(RefusalAsserts, ScenarioCopyTest):
    """Each test works on a fresh copy of the fixture-mounted scenario:
    scenario-local bricks that mount and receive material, and a web front
    (v0.2 capture W1, items 3 to 6)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="gmctl-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.scenario = self.tmp / "fixture-mounted"
        shutil.copytree(FIXTURE_MOUNTED, self.scenario)

    def brick(self, brick_id, change):
        self.edit_yaml(f"bricks/{brick_id}/brick.yaml", change)

    def monitor_item(self, d):
        return d["companion"]["mounted"][0]

    def node_health(self, change):
        self.edit_yaml("scenario.yaml",
                       lambda d: change(self.node(d, "monitor")["parameters"]["node_health"]))

    def web_routes(self, routes):
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "bastion")["parameters"]
                       .update(web_routes=routes))


class TestMountedFixture(MountedCopyTest):

    def test_fixture_loads(self):
        sc = model.load_scenario(FIXTURE_MOUNTED)
        self.assertEqual(sc.id, "fixture-mounted")
        self.assertEqual({n: b.source for n, b in sc.bricks.items()},
                         {"bastion": "scenario", "app": "scenario", "monitor": "scenario"})
        self.assertEqual(sc.node("monitor")["parameters"]["node_health"],
                         {"bastion": "default", "app": ["app", "sshd"], "monitor": "default"})
        self.assertEqual(model.mounted_items(sc.bricks["monitor"].data)[0]["name"],
                         "node-health")

    def test_fixture_bricks_are_complete(self):
        for brick_dir in sorted((FIXTURE_MOUNTED / "bricks").iterdir()):
            with self.subTest(brick=brick_dir.name):
                self.assertEqual(model.check_brick_dir(brick_dir), [])


class TestMonitoringFixture(ScenarioCopyTest):
    """The v0.2 integration fixture (build plan chunk 11; capture W3, "For
    chunk 11"): every v0.2 brick at its v0.2 version. smoke-monitoring.sh
    deploys it on the real engine; here it loads, and fits on the fake
    engine at the laptop playground's capacity."""

    NODES = ["bastion", "db", "prometheus", "exporter", "grafana"]

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-monitoring"
        shutil.copytree(FIXTURE_MONITORING, self.scenario)

    def test_fixture_loads(self):
        sc = model.load_scenario(FIXTURE_MONITORING)
        self.assertEqual(sc.id, "fixture-monitoring")
        self.assertEqual([n["name"] for n in sc.nodes], self.NODES)
        self.assertEqual({n: (b.id, b.version, b.source) for n, b in sc.bricks.items()}, {
            "bastion": ("bastion", "0.11.1", "catalog"),
            "db": ("postgres", "0.9.0", "catalog"),
            "prometheus": ("prometheus", "0.2.4", "catalog"),
            "exporter": ("postgres-exporter", "0.4.0", "catalog"),
            "grafana": ("grafana", "0.5.0", "catalog")})
        self.assertEqual(sc.node("prometheus")["parameters"]["node_health"],
                         {n: "default" for n in self.NODES})
        self.assertEqual(sc.node("bastion")["parameters"]["web_routes"],
                         {"grafana": "grafana:3000", "prometheus": "prometheus:9090"})
        self.assertEqual(sc.node("bastion")["published_ports"],
                         [{"port": 22, "default": 2222}, {"port": 8080, "default": 8080}])

    def test_fits_the_laptop_playground_and_renders(self):
        result = fit.fit(self.scenario, "laptop", cpu="2", memory="4G", disk="8G")
        self.assertTrue(result.ok, result.text())
        rendered = render.render(self.scenario, "laptop")
        self.assertEqual(sorted(p.name for p in rendered.node_config_files),
                         sorted(f"{n}.conf" for n in self.NODES))

    def test_grafana_seeds_are_the_companion_files(self):
        companion = REPO_ROOT / "bricks" / "grafana" / "companion"
        seeds = model.load_scenario(FIXTURE_MONITORING).node("grafana")["seed_files"]
        # every companion file, an optional one (grafana 0.3.0's pgwatch.json,
        # for a game with a pgwatch node) only where the fixture maps it
        optional = model.seed_optional(yaml.safe_load(
            (REPO_ROOT / "bricks" / "grafana" / "brick.yaml").read_text()))
        self.assertEqual(sorted(seeds), sorted(p.name for p in companion.iterdir()
                                               if p.name in seeds or p.name not in optional))
        for name, path in seeds.items():
            with self.subTest(seed=name):
                self.assertEqual((FIXTURE_MONITORING / path).read_bytes(),
                                 (companion / name).read_bytes())

    def test_prometheus_scrapes_every_node_and_the_exporter(self):
        conf = yaml.safe_load((FIXTURE_MONITORING / "nodes/prometheus/prometheus.yml").read_text())
        targets = {job["job_name"]: [t for sc in job["static_configs"] for t in sc["targets"]]
                   for job in conf["scrape_configs"]}
        self.assertEqual(targets, {"prometheus": ["localhost:9090"],
                                   "postgres": ["exporter:9187"],
                                   "node-health": [f"{n}:9110" for n in self.NODES]})


FIXTURE_LOAD = FIXTURES / "fixture-load"


class TestLoadFixture(ScenarioCopyTest):
    """The v0.3 load fixture (build plan chunk 12): every v0.3 brick, a
    producer and a consumer, prometheus report-only, write overrides on the
    producer, a scenario-local behavioural fault (f1) and a catalog state
    fault due during the aging (f2), aging at its floor. smoke-load.sh
    deploys it on the real engine; here it loads, and fits and renders on
    the fake engine on a one-host playground, both designed hosts mapped
    onto it (capture W3 item 1)."""

    NODES = ["bastion", "db", "pooler", "producer", "consumer", "prometheus", "exporter",
             "grafana"]

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-load"
        shutil.copytree(FIXTURE_LOAD, self.scenario)

    def test_fixture_loads(self):
        sc = model.load_scenario(FIXTURE_LOAD)
        self.assertEqual(sc.id, "fixture-load")
        self.assertEqual([n["name"] for n in sc.nodes], self.NODES)
        self.assertEqual({n: (b.id, b.version, b.source) for n, b in sc.bricks.items()}, {
            "bastion": ("bastion", "0.11.1", "catalog"),
            "db": ("postgres", "0.9.0", "catalog"),
            "pooler": ("pgbouncer", "0.1.3", "catalog"),
            "producer": ("scheduler", "0.6.1", "catalog"),
            "consumer": ("scheduler", "0.6.1", "catalog"),
            "prometheus": ("prometheus", "0.2.4", "catalog"),
            "exporter": ("postgres-exporter", "0.4.0", "catalog"),
            "grafana": ("grafana", "0.5.0", "catalog")})
        self.assertTrue(model.has_scheduler_nodes(sc.data))
        self.assertEqual(sc.data["aging"], {"minimum": "8h", "handover_at": "14:00"})
        self.assertEqual([n["name"] for n in sc.nodes if n["write_policy"] == "report-only"],
                         ["bastion", "producer", "consumer", "prometheus"])
        self.assertEqual(sc.node("producer")["write_overrides"], ["/srv/scheduler/jobs"])
        self.assertEqual(sc.node("prometheus")["parameters"]["node_health"],
                         {n: "default" for n in self.NODES})
        self.assertEqual([(i["id"], i["fault"]["id"], i.get("plant_at", "T0"))
                          for i in sc.data["fault_instances"]],
                         [("f1", "fixture-job-every-minute", "T0"),
                          ("f2", "pg-table-autovacuum-off", "handover-4h")])
        designed = sc.data["designed_for"]
        self.assertEqual([h["name"] for h in designed["hosts"]], ["host-1", "host-2"])
        self.assertEqual(designed["placement"]["bastion"], "host-1")

    def test_the_fixture_fault_is_behavioural(self):
        fault = yaml.safe_load((FIXTURE_LOAD / "faults/fixture-job-every-minute/fault.yaml")
                               .read_text())
        self.assertTrue(fault["sealed_check"]["behavioural"])
        key = yaml.safe_load((FIXTURE_LOAD / "gm/answer-key.yaml").read_text())
        f1 = next(i for i in key["instances"] if i["instance"] == "f1")
        self.assertEqual((f1["sealed_check"]["window"], f1["sealed_check"]["threshold"]),
                         ("2m", 1))

    def test_fits_a_one_host_playground_and_renders_with_a_handover(self):
        result = fit.fit(self.scenario, "host-1", cpu="2", memory="4G", disk="10G")
        self.assertTrue(result.ok, result.text())
        tomorrow = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
        rendered = render.render(self.scenario, "host-1",
                                 handover=tomorrow.strftime("%Y-%m-%dT09:00Z"))
        self.assertIn("shift +5", rendered.text())
        out = self.scenario / "local" / "host-1" / "rendered"
        self.assertEqual(sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file()),
                         ["bastion/story.md", "consumer/jobs.yaml", "consumer/schedule.yaml",
                          "producer/jobs.yaml", "producer/schedule.yaml"])

    def test_grafana_seeds_are_the_companion_files(self):
        companion = REPO_ROOT / "bricks" / "grafana" / "companion"
        seeds = model.load_scenario(FIXTURE_LOAD).node("grafana")["seed_files"]
        # every companion file, an optional one (grafana 0.3.0's pgwatch.json)
        # only where the fixture maps it
        optional = model.seed_optional(yaml.safe_load(
            (REPO_ROOT / "bricks" / "grafana" / "brick.yaml").read_text()))
        self.assertEqual(sorted(seeds), sorted(p.name for p in companion.iterdir()
                                               if p.name in seeds or p.name not in optional))
        for name, path in seeds.items():
            with self.subTest(seed=name):
                self.assertEqual((FIXTURE_LOAD / path).read_bytes(),
                                 (companion / name).read_bytes())

    def test_prometheus_scrapes_every_node_the_exporter_and_the_schedulers(self):
        conf = yaml.safe_load((FIXTURE_LOAD / "nodes/prometheus/prometheus.yml").read_text())
        targets = {job["job_name"]: [t for sc in job["static_configs"] for t in sc["targets"]]
                   for job in conf["scrape_configs"]}
        self.assertEqual(targets, {"prometheus": ["localhost:9090"],
                                   "postgres": ["exporter:9187"],
                                   "scheduler": ["producer:9120", "consumer:9120"],
                                   "node-health": [f"{n}:9110" for n in self.NODES]})


class TestMountedBrickRefusals(MountedCopyTest):

    def test_mounted_file_missing_from_companion(self):
        (self.scenario / "bricks/fixture-monitor/companion/node-health/s6/run").unlink()
        self.assertRefused("bricks/fixture-monitor/companion/node-health/s6/run: missing file "
                           "(companion.mounted[node-health].files)")

    def test_mounted_source_outside_companion(self):
        def change(d):
            self.monitor_item(d)["files"][0]["source"] = "docs/gm.md"
            self.monitor_item(d)["files"][1]["source"] = "companion/../../x"
        self.brick("fixture-monitor", change)
        self.assertRefused("companion.mounted[node-health].files[docs/gm.md].source: docs/gm.md "
                           "is not under companion/",
                           "files[companion/../../x].source: companion/../../x is not under "
                           "companion/")

    def test_mounted_target_not_absolute(self):
        def change(d):
            self.monitor_item(d)["files"][0]["target"] = "usr/local/lib/node-health.sh"
            self.monitor_item(d)["node_config"]["target"] = "node.conf"
        self.brick("fixture-monitor", change)
        self.assertRefused("files[companion/node-health/node-health.sh].target: "
                           "usr/local/lib/node-health.sh is not an absolute path",
                           "companion.mounted[node-health].node_config.target: node.conf is "
                           "not an absolute path")

    def test_mounted_mode_has_no_write_bit(self):
        def change(d):
            self.monitor_item(d)["files"][0]["mode"] = "0755"
            self.monitor_item(d)["node_config"]["mode"] = "0644"
        self.brick("fixture-monitor", change)
        self.assertRefused("files[companion/node-health/node-health.sh].mode: 0755 has a write "
                           "bit (mounted material is read-only)",
                           "node_config.mode: 0644 has a write bit")

    def test_mounted_parameter_not_declared(self):
        self.brick("fixture-monitor",
                   lambda d: self.monitor_item(d).update(parameter="health_map"))
        self.assertRefused("companion.mounted[node-health].parameter: health_map is not a "
                           "parameter of the brick")

    def test_mounted_parameter_not_a_node_map(self):
        self.brick("fixture-monitor", lambda d: d["parameters"]["node_health"].pop("shape"))
        self.assertRefused("companion.mounted[node-health].parameter: node_health is not a "
                           "node-map parameter (shape: node-map)")

    def test_unknown_shape(self):
        self.brick("fixture-monitor",
                   lambda d: d["parameters"]["node_health"].update(shape="list"))
        self.assertRefused("parameters.node_health.shape: list is not node-map or web-routes")

    def test_mounted_requirements_well_formed(self):
        def change(d):
            self.monitor_item(d)["requires"] = {"s6_overlay": 3, "commands": ["sh", "curl"]}
        self.brick("fixture-monitor", change)
        self.assertRefused("companion.mounted[node-health].requires.s6_overlay: 3 is not a "
                           "quoted version string",
                           "requires.commands: curl is not in the command vocabulary")

    def test_receives_well_formed(self):
        self.brick("fixture-app", lambda d: d.update(
            receives={"s6_overlay": "v3", "commands": ["sh", "bash"]}))
        self.assertRefused("fixture-app/brick.yaml: receives.s6_overlay: v3 is not a version "
                           "(digits and dots)",
                           "receives.commands: bash is not in the command vocabulary")

    def test_receives_needs_its_keys(self):
        self.brick("fixture-app", lambda d: d.update(receives={"commands": ["sh"]}))
        self.assertRefused("fixture-app/brick.yaml: receives.s6_overlay: missing")

    def test_footprint_units(self):
        def change(d):
            d["footprint"]["limits"]["memory"] = "lots"
            self.monitor_item(d)["footprint"]["reservations"]["cpu"] = "some"
        self.brick("fixture-monitor", change)
        self.assertRefused("fixture-monitor/brick.yaml: footprint.limits.memory: not a size",
                           "companion.mounted[node-health].footprint.reservations.cpu: not a "
                           "CPU count")

    def test_web_path_shape(self):
        self.brick("fixture-monitor",
                   lambda d: d["interfaces"]["provides"][0].update(web_path="/a/b/"))
        self.assertRefused("interfaces.provides[ui].web_path: /a/b/ is not /<route>/")


class TestNodeMapRefusals(MountedCopyTest):

    def test_map_required_with_a_mounting_brick(self):
        self.edit_yaml("scenario.yaml",
                       lambda d: self.node(d, "monitor")["parameters"].pop("node_health"))
        self.assertRefused("nodes[monitor].parameters.node_health: missing (required by brick "
                           "fixture-monitor)")

    def test_map_required_even_when_the_brick_says_optional(self):
        self.brick("fixture-monitor",
                   lambda d: d["parameters"]["node_health"].update(required=False))
        self.edit_yaml("scenario.yaml",
                       lambda d: self.node(d, "monitor")["parameters"].pop("node_health"))
        self.assertRefused("nodes[monitor].parameters.node_health: missing (brick "
                           "fixture-monitor mounts node-health into the nodes it lists)")

    def test_map_lists_every_node(self):
        self.node_health(lambda m: m.pop("app"))
        self.assertRefused("nodes[monitor].parameters.node_health: node app is missing (the map "
                           "lists every node of the topology)")

    def test_map_lists_its_own_node(self):
        self.node_health(lambda m: m.pop("monitor"))
        self.assertRefused("node_health: node monitor is missing")

    def test_map_key_not_a_node(self):
        self.node_health(lambda m: m.update(ghost="default"))
        self.assertRefused("nodes[monitor].parameters.node_health.ghost: not a node of the "
                           "topology")

    def test_map_entries(self):
        self.node_health(lambda m: m.update(app=["app", "nginx"], bastion=[], monitor="all"))
        self.assertRefused("node_health.app: nginx is not a process of brick fixture-app "
                           "(app, sshd)",
                           "node_health.bastion: [] is not default or a non-empty list",
                           "node_health.monitor: 'all' is not default or a non-empty list")

    def test_map_not_a_map(self):
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "monitor")["parameters"]
                       .update(node_health="default"))
        self.assertRefused("nodes[monitor].parameters.node_health: not a map (shape node-map "
                           "of brick fixture-monitor)")

    def test_scalar_parameter_given_a_map(self):
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "app")["parameters"]
                       .update(listen_port={"port": 8000}))
        self.assertRefused("nodes[app].parameters.listen_port: a list or map, but brick "
                           "fixture-app declares it a scalar (no shape)")


class TestReceivingRefusals(MountedCopyTest):

    def test_receiver_without_receives(self):
        self.brick("fixture-app", lambda d: d.pop("receives"))
        self.assertRefused("scenario.yaml: nodes[app]: brick fixture-app 0.1.0 declares no "
                           "receives, but brick fixture-monitor 0.1.0's node-health is mounted "
                           "into it")

    def test_mounting_node_receives_too(self):
        self.brick("fixture-monitor", lambda d: d.pop("receives"))
        self.assertRefused("nodes[monitor]: brick fixture-monitor 0.1.0 declares no receives")

    def test_s6_overlay_version_prefix(self):
        for have in ("2.2.0.3", "30.1", "3x"):
            with self.subTest(have=have):
                self.setUp()
                self.brick("fixture-app", lambda d: d["receives"].update(s6_overlay=have))
                self.assertRefused(f"nodes[app]: brick fixture-app 0.1.0 receives s6-overlay "
                                   f"{have}, but brick fixture-monitor 0.1.0's node-health "
                                   "requires 3")

    def test_s6_overlay_prefix_accepted(self):
        for need in ("3", "3.2", "3.2.3.2"):
            with self.subTest(need=need):
                self.setUp()
                self.brick("fixture-monitor",
                           lambda d: self.monitor_item(d)["requires"].update(s6_overlay=need))
                model.load_scenario(self.scenario)

    def test_missing_commands(self):
        self.brick("fixture-app", lambda d: d["receives"].update(commands=["sh", "cat"]))
        self.assertRefused("nodes[app]: brick fixture-app 0.1.0 lacks command(s) du, "
                           "s6-svstat, s6-setuidgid, which brick fixture-monitor 0.1.0's "
                           "node-health requires")

    def test_unlisted_node_is_not_checked(self):
        # Leaving a node out exists only as a parameter fault; the map is
        # refused for it, not the node's receiving declaration.
        self.brick("fixture-app", lambda d: d.pop("receives"))
        self.node_health(lambda m: m.pop("app"))
        missing = self.assertRefused("node app is missing")
        self.assertNotIn("declares no receives", "\n".join(missing))


class TestWebRouteRefusals(MountedCopyTest):

    def test_route_to_an_unknown_node(self):
        self.web_routes({"monitor": "ghost:9090"})
        self.assertRefused("nodes[bastion].parameters.web_routes.monitor: ghost is not a node",
                           "nodes[monitor]: web interface ui (port 9090, /monitor/) has no "
                           "route in a web-routes parameter")

    def test_route_target_shape(self):
        self.web_routes({"monitor": "monitor"})
        self.assertRefused("web_routes.monitor: 'monitor' is not \"<node>:<port>\"")

    def test_route_to_a_port_without_web_interface(self):
        self.web_routes({"monitor": "monitor:9091", "app": "app:8000"})
        self.assertRefused("web_routes.monitor: brick fixture-monitor of node monitor provides "
                           "no web interface on port 9091",
                           "web_routes.app: brick fixture-app of node app provides no web "
                           "interface on port 8000")

    def test_route_name_is_the_web_path(self):
        self.web_routes({"grafana": "monitor:9090"})
        self.assertRefused("web_routes.grafana: monitor:9090 is served under /monitor/, not "
                           "/grafana/")

    def test_one_route_per_web_interface(self):
        self.web_routes({"monitor": "monitor:9090", "mon": "monitor:9090"})
        self.assertRefused("nodes[monitor]: web interface ui (port 9090, /monitor/) has 2 "
                           "routes (mon, monitor); one route per web interface")

    FRONT_PORT_MISSING = ("nodes[bastion].published_ports: no {port: 8080, default: 8080}, "
                          "which the web front needs (it runs in every game, routes or none)")

    def test_front_port_when_routes(self):
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "bastion")
                       .update(published_ports=[{"port": 22, "default": 2222},
                                                {"port": 8080, "default": 8081}]))
        self.assertRefused(self.FRONT_PORT_MISSING)

    def drop_ui_evidence(self):
        self.edit_yaml("gm/answer-key.yaml", lambda d: d["instances"][1]["evidence"][0]
                       .update(where="node:monitor"))

    def without_web_interface(self):
        self.brick("fixture-monitor", lambda d: d["interfaces"]["provides"][0].pop("web_path"))
        self.drop_ui_evidence()

    def test_front_port_without_routes(self):
        # v0.4 (D224): the front runs in every game, so empty routes still
        # need the port; v0.3 refused it published.
        self.without_web_interface()
        def change(d):
            self.node(d, "bastion")["parameters"].update(web_routes={})
            self.node(d, "bastion")["published_ports"] = [{"port": 22, "default": 2222}]
        self.edit_yaml("scenario.yaml", change)
        missing = self.assertRefused(self.FRONT_PORT_MISSING)
        self.assertEqual(len(missing), 1, missing)

    def test_front_port_published_with_empty_routes(self):
        self.without_web_interface()
        self.web_routes({})
        model.load_scenario(self.scenario)

    def test_empty_routes_by_default(self):
        self.without_web_interface()
        self.edit_yaml("scenario.yaml",
                       lambda d: self.node(d, "bastion")["parameters"].pop("web_routes"))
        model.load_scenario(self.scenario)
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "bastion")
                       .update(published_ports=[{"port": 22, "default": 2222}]))
        self.assertRefused(self.FRONT_PORT_MISSING)


class TestParameterFaultRefusals(MountedCopyTest):
    """The `parameter` injection kind and faults about mounted material
    (v0.2 capture W1, item 8; master spec 6.4)."""

    FAULT = "faults/fixture-node-left-out/fault.yaml"

    def fault(self, change):
        self.edit_yaml(self.FAULT, change)

    def first_change(self, d):
        return d["injection"]["parameter_changes"][0]

    def test_parameter_fault_accepted(self):
        sc = model.load_scenario(self.scenario)
        self.assertEqual(sc.faults["f2"].data["injection"]["kind"], "parameter")

    def test_unknown_kind(self):
        self.fault(lambda d: d["injection"].update(kind="script"))
        self.assertRefused("fault.yaml: injection.kind: script is not seed-file, state, "
                           "parameter, topology or provider")

    def test_changes_required(self):
        self.fault(lambda d: d["injection"].pop("parameter_changes"))
        self.assertRefused("fixture-node-left-out/fault.yaml: injection.parameter_changes: "
                           "missing (kind parameter)")

    def test_planted_at_render(self):
        self.fault(lambda d: d["injection"].update(stage="after-data-load"))
        self.assertRefused("fault.yaml: injection.stage: after-data-load, but a parameter fault "
                           "is planted at render (seed)")

    def test_unknown_op(self):
        self.fault(lambda d: self.first_change(d).update(op="rename"))
        self.assertRefused("injection.parameter_changes[0].op: rename is not one of set, "
                           "remove-entry, remove-from-entry")

    def test_op_keys(self):
        def change(d):
            d["injection"]["parameter_changes"] = [
                {"parameter": "node_health", "op": "remove-entry", "change": "x"},
                {"parameter": "node_health", "op": "set", "entry": "{NODE}", "change": "x"},
                {"parameter": "node_health", "op": "remove-from-entry", "entry": "{NODE}",
                 "item": ["sshd"], "change": "x"}]
        self.fault(change)
        self.assertRefused("parameter_changes[0].entry: missing (op remove-entry)",
                           "parameter_changes[1].value: missing (op set)",
                           "parameter_changes[1].entry: not used by op set",
                           "parameter_changes[2].item: a list or map; use a scalar")

    def test_substitution_names_a_fault_parameter(self):
        self.fault(lambda d: self.first_change(d).update(entry="{HOST}"))
        self.assertRefused("injection.parameter_changes[0].entry: {HOST} names no parameter of "
                           "the fault")

    def test_versions_one_by_one(self):
        self.fault(lambda d: d["applies_to"]["bricks"][0].update(
            versions=["0.1.0", ">=0.1.0", "0.1.x", 0.1]))
        missing = self.assertRefused(
            "applies_to.bricks[fixture-monitor].versions: '>=0.1.0' is not an exact version "
            "string (one by one, never a range)",
            "versions: '0.1.x' is not an exact version string",
            "versions: 0.1 is not an exact version string")
        self.assertNotIn("'0.1.0' is not", "\n".join(missing))

    def test_changed_parameter_belongs_to_the_target_brick(self):
        self.fault(lambda d: self.first_change(d).update(parameter="node_map"))
        self.assertRefused("scenario.yaml: fault_instances[f2]: fault fixture-node-left-out "
                           "changes parameter node_map, not a parameter of brick "
                           "fixture-monitor")

    def test_mounted_material_fault_targets_the_mounting_node(self):
        self.edit_yaml("scenario.yaml",
                       lambda d: d["fault_instances"][1].update(node="app"))
        self.assertRefused("fault_instances[f2].node: app runs fixture-app 0.1.0, which fault "
                           "fixture-node-left-out does not apply to",
                           "fault_instances[f2]: fault fixture-node-left-out changes parameter "
                           "node_health, not a parameter of brick fixture-app")

    def test_op_matches_the_parameter_shape(self):
        def fault(d):
            d["applies_to"]["bricks"] = [{"id": "fixture-app", "versions": ["0.1.0"]}]
            d["injection"]["parameter_changes"] = [
                {"parameter": "listen_port", "op": "remove-entry", "entry": "x", "change": "x"},
                {"parameter": "listen_port", "op": "remove-from-entry", "entry": "x",
                 "item": "y", "change": "x"}]
        self.fault(fault)
        self.edit_yaml("scenario.yaml",
                       lambda d: d["fault_instances"][1].update(node="app"))
        self.assertRefused("fault fixture-node-left-out removes an entry of listen_port, a "
                           "scalar parameter of brick fixture-app",
                           "removes an item from an entry of listen_port, not a node-map "
                           "parameter of brick fixture-app")

    def test_set_takes_a_scalar_parameter(self):
        self.fault(lambda d: d["injection"].update(parameter_changes=[
            {"parameter": "node_health", "op": "set", "value": "x", "change": "x"}]))
        self.assertRefused("fault fixture-node-left-out sets node_health, a node-map parameter "
                           "of brick fixture-monitor (set takes a scalar parameter)")

    def test_set_on_a_scalar_parameter_accepted(self):
        def fault(d):
            d["applies_to"]["bricks"] = [{"id": "fixture-app", "versions": ["0.1.0"]}]
            d["injection"]["parameter_changes"] = [
                {"parameter": "listen_port", "op": "set", "value": 9000, "change": "x"}]
        self.fault(fault)
        self.edit_yaml("scenario.yaml",
                       lambda d: d["fault_instances"][1].update(node="app"))
        model.load_scenario(self.scenario)

    def test_mounted_material_fault_names_only_the_mounting_brick(self):
        self.fault(lambda d: d["applies_to"]["bricks"].append(
            {"id": "fixture-app", "versions": ["0.1.0"]}))
        self.assertRefused("fault_instances[f2]: fault fixture-node-left-out is about material "
                           "brick fixture-monitor mounts, so its applies_to names only "
                           "fixture-monitor (it names fixture-monitor, fixture-app)")

    def test_mounted_material_fault_needs_the_node_parameter(self):
        def fault(d):
            d["parameters"] = {"host": d["parameters"].pop("node")}
            self.first_change(d)["entry"] = "{HOST}"
        self.fault(fault)
        self.edit_yaml("scenario.yaml", lambda d: d["fault_instances"][1].update(
            parameters={"host": "app"}))
        self.assertRefused("fault_instances[f2]: fault fixture-node-left-out is about mounted "
                           "material, so it needs a required parameter node, the affected node")

    def test_node_parameter_must_be_required(self):
        self.fault(lambda d: d["parameters"]["node"].update(required=False))
        self.assertRefused("so it needs a required parameter node")

    def test_node_parameter_names_a_node(self):
        self.edit_yaml("scenario.yaml", lambda d: d["fault_instances"][1].update(
            parameters={"node": "ghost"}))
        self.assertRefused("scenario.yaml: fault_instances[f2].parameters.node: ghost is not a "
                           "node of the topology")

    def test_map_checked_before_the_fault_applies(self):
        # f2 leaves app out at render; the map as scenario.yaml states it
        # still lists every node.
        self.node_health(lambda m: m.pop("app"))
        self.assertRefused("nodes[monitor].parameters.node_health: node app is missing")


class TestAnswerKeyRefusals(MountedCopyTest):
    """Evidence `where` and `source` (spec D101) and tooling expectations
    (v0.2 capture W1, items 9 and 10)."""

    KEY = "gm/answer-key.yaml"

    def evidence(self, index, change):
        self.edit_yaml(self.KEY, lambda d: change(d["instances"][index]["evidence"][0]))

    def test_where_and_source_required(self):
        def change(d):
            d["instances"][0]["evidence"][0].pop("where")
            d["instances"][1]["evidence"][0].pop("source")
        self.edit_yaml(self.KEY, change)
        self.assertRefused("gm/answer-key.yaml: instances[f1].evidence[0].where: missing",
                           "gm/answer-key.yaml: instances[f2].evidence[0].source: missing")

    def test_where_forms(self):
        cases = {
            "the database node": "instances[f1].evidence[0].where: 'the database node' is not "
                                 "bastion, node:<name>, ui:<name>, report:<tool> or "
                                 "console:<page>",
            "node:ghost": "instances[f1].evidence[0].where: node:ghost: ghost is not a node of "
                          "the topology",
            "node:bastion": "instances[f1].evidence[0].where: node:bastion is the bastion; "
                            "write bastion",
            "ui:grafana": "instances[f1].evidence[0].where: ui:grafana: grafana is not a route "
                          "of the topology's web-routes parameter",
            "report:PgBadger": "instances[f1].evidence[0].where: report:PgBadger: the tool is "
                               "written in lowercase",
            "node:": "'node:' is not bastion",
        }
        for where, message in cases.items():
            with self.subTest(where=where):
                self.setUp()
                self.evidence(0, lambda e: e.update(where=where))
                self.assertRefused(message)

    def test_where_accepted(self):
        for where in ("bastion", "node:app", "node:monitor", "ui:monitor", "report:pgbadger"):
            with self.subTest(where=where):
                self.setUp()
                self.evidence(0, lambda e: e.update(where=where))
                model.load_scenario(self.scenario)

    def test_fault_evidence_where_is_a_location(self):
        # O78 option (b), v0.3 master spec 6.3: fault.yaml's evidence names a
        # location in `where`, v0.2's free text moving to `source`.
        sc = model.load_scenario(self.scenario)
        evidence = sc.faults["f2"].data["evidence"][0]
        self.assertEqual(evidence["where"], "node")
        self.assertEqual(evidence["source"],
                         "the monitor's node-health view, read on the monitor node")

    def test_tooling_expectations_required(self):
        self.edit_yaml(self.KEY, lambda d: d.pop("tooling_expectations"))
        self.assertRefused("gm/answer-key.yaml: tooling_expectations: missing")

    def test_tooling_expectation_keys(self):
        self.edit_yaml(self.KEY, lambda d: d["tooling_expectations"][0].pop("acceptable"))
        self.assertRefused("gm/answer-key.yaml: tooling_expectations[t1].acceptable: missing")

    def test_expectation_ids_unique_across_instances(self):
        def change(d):
            t1 = d["tooling_expectations"][0]
            d["tooling_expectations"] += [dict(t1), dict(t1, id="f1")]
        self.edit_yaml(self.KEY, change)
        self.assertRefused("tooling_expectations[t1].id: duplicate expectation id",
                           "tooling_expectations[f1].id: f1 is also a fault instance id")

    def test_expectation_has_no_visibility_nor_sealed_check(self):
        self.edit_yaml(self.KEY, lambda d: d["tooling_expectations"][0].update(
            visibility="known", sealed_check={"script": "x"}))
        self.assertRefused("tooling_expectations[t1].visibility: a tooling expectation has no "
                           "visibility",
                           "tooling_expectations[t1].sealed_check: a tooling expectation has "
                           "no sealed check")

    def test_issue_covers_unknown_id(self):
        self.edit_yaml("scenario.yaml", lambda d: d["issues"][0].update(covers=["t9"]))
        self.assertRefused("scenario.yaml: issues[I1].covers: t9 is not a fault instance or a "
                           "tooling expectation")

    def test_issue_covering_only_expectations(self):
        self.edit_yaml("scenario.yaml",
                       lambda d: d["issues"][0].update(expected_resolution="fix"))
        self.assertRefused("scenario.yaml: issues[I1].expected_resolution: fix, but the issue "
                           "covers only tooling expectations (report or propose)")

    def test_issue_covering_an_expectation_and_a_fault(self):
        def change(d):
            d["issues"][0].update(covers=["f2", "t1"], expected_resolution="propose")
            d["fault_instances"][1]["visibility"] = "known"
        self.edit_yaml("scenario.yaml", change)
        model.load_scenario(self.scenario)


class TestUnits(unittest.TestCase):

    def test_parse_size(self):
        self.assertEqual(model.parse_size("512M"), 512 * 1024 ** 2)
        self.assertEqual(model.parse_size("1G"), 1024 ** 3)
        self.assertEqual(model.parse_size("1.5G"), int(1.5 * 1024 ** 3))
        self.assertEqual(model.parse_size("256MB"), 256 * 1024 ** 2)
        self.assertEqual(model.parse_size(1024), 1024)
        with self.assertRaises(ValueError):
            model.parse_size("lots")

    def test_pg_value_comparison(self):
        self.assertTrue(model.pg_equal("1GB", "1024MB"))
        self.assertTrue(model.pg_equal("on", True))
        self.assertTrue(model.pg_equal("4.0", 4))
        self.assertTrue(model.pg_less("64MB", "1GB"))
        self.assertTrue(model.pg_less("30s", "5min"))

    def test_parse_duration(self):
        self.assertEqual(model.parse_duration("16h"), 16 * 3600)
        self.assertEqual(model.parse_duration("30m"), 1800)
        self.assertEqual(model.parse_duration("2d"), 2 * 86400)
        self.assertEqual(model.parse_duration("0m"), 0)
        for bad in ("16", "1h30m", "2 hours", 16, "1.5h", ""):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                model.parse_duration(bad)

    def test_parse_prometheus_duration(self):
        self.assertEqual(model.parse_prometheus_duration("1d"), 86400)
        self.assertEqual(model.parse_prometheus_duration("1h30m"), 5400)
        self.assertEqual(model.parse_prometheus_duration("2w"), 14 * 86400)
        for bad in ("", "1 day", "30", "h"):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                model.parse_prometheus_duration(bad)


# --- v0.3 (build plan chunk 2; capture W1 of specs/versions/v0.3/wave-log.md) ---

FIXTURE_V03 = FIXTURES / "fixture-v03-refusals"


class V03CopyTest(RefusalAsserts, ScenarioCopyTest):
    """Each test works on a fresh copy of fixture-v03-refusals: a scenario
    with a scheduler node (a scenario-local `scheduler` brick, W1 item 9),
    so it ages; f1 a seed-file fault at T0, f2 a state fault planted at
    handover-6h, f3 a fault in the scheduler's jobs.yaml, fixable on the
    report-only producer through its override."""

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-v03-refusals"
        shutil.copytree(FIXTURE_V03, self.scenario)

    def instance(self, iid, change):
        self.edit_yaml("scenario.yaml", lambda d: change(
            next(i for i in d["fault_instances"] if i["id"] == iid)))

    def fault(self, fault_id, change):
        self.edit_yaml(f"faults/{fault_id}/fault.yaml", change)

    def brick_problems(self, change, brick="bricks/scheduler"):
        self.edit_yaml(f"{brick}/brick.yaml", change)
        return "\n".join(model.check_brick_dir(self.scenario / brick))


class TestV03Fixtures(unittest.TestCase):
    """The valid fixtures: one with scheduler nodes, one without."""

    def test_fixture_with_scheduler_nodes_loads(self):
        sc = model.load_scenario(FIXTURE_V03)
        self.assertTrue(model.has_scheduler_nodes(sc.data))
        self.assertEqual(sc.bricks["producer"].id, "scheduler")
        self.assertEqual(sc.bricks["producer"].source, "scenario")
        self.assertEqual(sc.data["aging"], {"minimum": "16h", "handover_at": "14:00"})
        self.assertEqual(sc.node("producer")["write_overrides"], ["/srv/scheduler/jobs"])

    def test_fixture_without_scheduler_nodes_loads(self):
        sc = model.load_scenario(FIXTURE_SCENARIO)
        self.assertFalse(model.has_scheduler_nodes(sc.data))
        self.assertNotIn("aging", sc.data)

    def test_fixture_scheduler_brick_is_complete(self):
        self.assertEqual(model.check_brick_dir(FIXTURE_V03 / "bricks" / "scheduler"), [])


class TestAgingRefusals(V03CopyTest):
    """aging:, plant_at and aging_minimum with scheduler nodes (master spec
    6.1; W1 items 0 and 1; D150, D157)."""

    def test_aging_required_with_a_scheduler_node(self):
        self.edit_yaml("scenario.yaml", lambda d: d.pop("aging"))
        self.assertRefused("scenario.yaml: aging: missing (required with scheduler node(s) "
                           "producer; master spec 6.1, D157)")

    def test_aging_minimum_at_least_eight_hours(self):
        self.edit_yaml("scenario.yaml", lambda d: d["aging"].update(minimum="7h"))
        self.assertRefused("scenario.yaml: aging.minimum: 7h is less than 8h")

    def test_aging_minimum_is_a_duration(self):
        self.edit_yaml("scenario.yaml", lambda d: d["aging"].update(minimum="16 hours"))
        self.assertRefused("scenario.yaml: aging.minimum: '16 hours' is not a duration")

    def test_handover_at_is_quoted_hh00(self):
        for value, message in ((840, "840 is not a quoted \"HH:00\", 24-hour, minutes 00 "
                                     "(unquoted, YAML reads HH:MM as a number)"),
                               ("14:30", "'14:30' is not a quoted \"HH:00\""),
                               ("24:00", "'24:00' is not a quoted \"HH:00\"")):
            with self.subTest(value=value):
                self.setUp()
                self.edit_yaml("scenario.yaml", lambda d: d["aging"].update(handover_at=value))
                self.assertRefused(f"scenario.yaml: aging.handover_at: {message}")

    def test_aging_minimum_covers_every_instance(self):
        self.instance("f3", lambda i: i.update(aging_minimum="20h"))
        self.assertRefused("scenario.yaml: fault_instances[f3]: aging.minimum 16h does not cover "
                           "it: planted at T0, its own aging minimum is 20h")

    def test_definition_minimum_counted(self):
        self.fault("fixture-job-timezone", lambda d: d["aging"].update(minimum="1d"))
        self.assertRefused("fault_instances[f3]: aging.minimum 16h does not cover it: planted at "
                           "T0, its own aging minimum is 1d")

    def test_instance_minimum_at_least_the_definition(self):
        self.instance("f3", lambda i: i.update(aging_minimum="30m"))
        self.assertRefused("fault_instances[f3].aging_minimum: 30m is less than fault "
                           "fixture-job-timezone's aging.minimum 1h")

    def test_instance_minimum_is_a_duration(self):
        self.instance("f3", lambda i: i.update(aging_minimum=4))
        self.assertRefused("fault_instances[f3].aging_minimum: 4 is not a duration")

    def test_plant_at_forms(self):
        for value in ("handover-0h", "T1", "handover+2h", "handover-1.5h", "handover-90m"):
            with self.subTest(value=value):
                self.setUp()
                self.instance("f2", lambda i: i.update(plant_at=value))
                self.assertRefused(f"fault_instances[f2].plant_at: {value!r} is not T0 or "
                                   "handover-<N>h")

    def test_plant_at_after_t0_only_for_a_state_fault(self):
        self.instance("f1", lambda i: i.update(plant_at="handover-2h"))
        self.assertRefused("fault_instances[f1].plant_at: handover-2h, but fault "
                           "fixture-random-page-cost is a seed-file fault, planted at render: "
                           "only a state fault is planted after T0")

    def test_plant_at_t0_accepted_for_any_fault(self):
        self.instance("f1", lambda i: i.update(plant_at="T0"))
        model.load_scenario(self.scenario)

    def test_plant_at_at_most_the_aging_minimum(self):
        self.instance("f2", lambda i: i.update(plant_at="handover-20h"))
        self.assertRefused("fault_instances[f2].plant_at: handover-20h is further before "
                           "hand-over than aging.minimum 16h")

    def test_plant_at_at_least_the_instance_minimum(self):
        self.instance("f2", lambda i: i.update(plant_at="handover-1h"))
        self.assertRefused("fault_instances[f2].plant_at: handover-1h leaves less than the "
                           "instance's own aging minimum 2h before hand-over")


class TestStaticScenarioRefusals(RefusalAsserts, ScenarioCopyTest):
    """A scenario with no scheduler node does not age (D157, D158, D160):
    fixture-audit."""

    def test_aging_refused(self):
        self.edit_yaml("scenario.yaml",
                       lambda d: d.update(aging={"minimum": "16h", "handover_at": "14:00"}))
        self.assertRefused("scenario.yaml: aging: a scenario with no scheduler node does not "
                           "age, so it has no aging:")

    def test_plant_at_other_than_t0_refused(self):
        self.edit_yaml("scenario.yaml",
                       lambda d: d["fault_instances"][1].update(plant_at="handover-2h"))
        self.assertRefused("fault_instances[f2].plant_at: handover-2h, but a scenario with no "
                           "scheduler node plants every fault at T0 (D158)")

    def test_plant_at_t0_accepted(self):
        self.edit_yaml("scenario.yaml", lambda d: d["fault_instances"][1].update(plant_at="T0"))
        model.load_scenario(self.scenario)

    def test_aging_minimum_refused(self):
        self.edit_yaml("scenario.yaml",
                       lambda d: d["fault_instances"][0].update(aging_minimum="2h"))
        self.assertRefused("fault_instances[f1].aging_minimum: a scenario with no scheduler node "
                           "does not age, so an instance has no aging minimum (D158)")

    def test_customer_timezone_refused(self):
        story = self.scenario / "player" / "story.md"
        story.write_text(story.read_text() + "\nThe shop is in {{customer_timezone}}.\n")
        self.assertRefused("player/story.md: {{customer_timezone}}: a scenario with no scheduler "
                           "node has no customer's time zone; its times stay UTC")

    def test_definition_minima_not_counted(self):
        self.edit_yaml("faults/fixture-dropped-index/fault.yaml",
                       lambda d: d["aging"].update(minimum="3d"))
        model.load_scenario(self.scenario)


class TestDifficultyRefusals(V03CopyTest):

    def test_score_equals_the_instances(self):
        self.edit_yaml("scenario.yaml", lambda d: d["difficulty"].update(score=5))
        self.assertRefused("scenario.yaml: difficulty.score: 5, but the scenario has 3 fault "
                           "instance(s), each worth 1")

    def test_score_is_an_integer(self):
        self.edit_yaml("scenario.yaml", lambda d: d["difficulty"].update(score="3"))
        self.assertRefused("scenario.yaml: difficulty.score: '3' is not an integer")

    def test_level(self):
        self.edit_yaml("scenario.yaml", lambda d: d["difficulty"].update(level="medium"))
        self.assertRefused("scenario.yaml: difficulty.level: medium is not one of easy, normal, "
                           "hard")

    def test_difficulty_required(self):
        self.edit_yaml("scenario.yaml", lambda d: d.pop("difficulty"))
        self.assertRefused("scenario.yaml: difficulty: missing")


class TestWriteOverrideRefusals(V03CopyTest):
    """write_overrides and the per-file fix (master spec 6.1, D143; W1 items 1
    and 3, D170)."""

    def overrides(self, node, paths):
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, node).update(
            write_overrides=paths))

    def test_on_a_report_only_node_only(self):
        self.overrides("db", ["/etc/postgresql"])
        self.assertRefused("scenario.yaml: nodes[db].write_overrides: only a report-only node "
                           "has overrides (its write_policy is fixable)")

    def test_among_the_writable_paths(self):
        self.overrides("producer", ["/srv/scheduler/jobs/jobs.yaml"])
        self.assertRefused("nodes[producer].write_overrides: /srv/scheduler/jobs/jobs.yaml is "
                           "not one of brick scheduler's writable_paths (/srv/scheduler/"
                           "repository, /srv/scheduler/jobs, /home/player)")

    def test_no_whitespace(self):
        self.overrides("producer", ["/srv/scheduler/jobs /etc"])
        self.assertRefused("nodes[producer].write_overrides: '/srv/scheduler/jobs /etc' contains "
                           "whitespace")

    def test_non_empty(self):
        self.overrides("producer", [])
        self.assertRefused("scenario.yaml: nodes[producer].write_overrides: empty")

    def test_fix_needs_the_file_fixable(self):
        for paths in (None, ["/srv/scheduler/repository"]):
            with self.subTest(overrides=paths):
                self.setUp()
                if paths is None:
                    self.edit_yaml("scenario.yaml",
                                   lambda d: self.node(d, "producer").pop("write_overrides"))
                else:
                    self.overrides("producer", paths)
                self.assertRefused("scenario.yaml: issues[I1].expected_resolution: fix is not "
                                   "possible under node producer's write policy report-only for "
                                   "the file(s) the fault changes (no write_overrides entry makes "
                                   "them fixable) (f3)")

    def test_fix_of_a_state_fault_keeps_the_node_policy(self):
        def change(d):
            self.node(d, "db")["write_policy"] = "report-only"
            d["issues"].append({"id": "I2", "complaint": "Customer lookups are slow.",
                                "expected_resolution": "fix", "covers": ["f2"]})
            d["fault_instances"][1]["visibility"] = "known"
        self.edit_yaml("scenario.yaml", change)
        self.assertRefused("issues[I2].expected_resolution: fix is not possible under node db's "
                           "write policy report-only (f2)")

    def test_acceptable_fix_follows_the_file_policy(self):
        def hide(d):
            d["issues"] = []
            d["fault_instances"][2]["visibility"] = "hidden"
        self.edit_yaml("scenario.yaml", hide)
        self.edit_yaml("gm/answer-key.yaml",
                       lambda d: d["instances"][2]["acceptable"].pop("fix"))
        self.assertRefused("gm/answer-key.yaml: instances[f3].acceptable.fix: missing")
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "producer").pop("write_overrides"))
        model.load_scenario(self.scenario)


class TestFaultV03Refusals(V03CopyTest):
    """aging:, evidence locations and the behavioural flag (master spec 6.3,
    D145; W1 item 2)."""

    LABEL = "faults/fixture-job-timezone/fault.yaml"

    def evidence(self, change):
        self.fault("fixture-job-timezone", lambda d: change(d["evidence"][0]))

    def test_aging_required(self):
        self.fault("fixture-job-timezone", lambda d: d.pop("aging"))
        self.assertRefused(f"{self.LABEL}: aging: missing")

    def test_aging_technique(self):
        self.fault("fixture-job-timezone", lambda d: d["aging"].update(technique="sped-up"))
        self.assertRefused(f"{self.LABEL}: aging.technique: sped-up is not real-time")

    def test_aging_minimum_is_a_duration(self):
        self.fault("fixture-job-timezone", lambda d: d["aging"].update(minimum="2 hours"))
        self.assertRefused(f"{self.LABEL}: aging.minimum: '2 hours' is not a duration")

    def test_where_forms(self):
        cases = {
            "ui:grafana": "evidence[0].where: ui:grafana: a fault never reads through a web "
                          "interface",
            "node:db": "evidence[0].where: node:db: a fault reads at node (its target node)",
            "the producer": "evidence[0].where: 'the producer' is not node, bastion or "
                            "report:<tool>",
            "report:PgBadger": "evidence[0].where: 'report:PgBadger' is not node, bastion or "
                               "report:<tool>",
        }
        for where, message in cases.items():
            with self.subTest(where=where):
                self.setUp()
                self.evidence(lambda e: e.update(where=where))
                self.assertRefused(f"{self.LABEL}: {message}")

    def test_source_required(self):
        self.evidence(lambda e: e.pop("source"))
        self.assertRefused(f"{self.LABEL}: evidence[0].source: missing")

    def test_report_tool_shipped_by_the_target_brick(self):
        self.evidence(lambda e: e.update(where="report:pgbadger"))
        self.assertRefused("scenario.yaml: fault_instances[f3]: fault fixture-job-timezone's "
                           "evidence[0] reads report:pgbadger, but brick scheduler 0.1.0 ships "
                           "no pgbadger (report_tools: none)")

    def test_report_tool_accepted(self):
        self.edit_yaml("faults/fixture-random-page-cost/fault.yaml",
                       lambda d: d["evidence"][0].update(where="report:pgbadger"))
        model.load_scenario(self.scenario)

    def test_behavioural_is_a_boolean(self):
        self.fault("fixture-job-timezone", lambda d: d["sealed_check"].update(behavioural="yes"))
        self.assertRefused(f"{self.LABEL}: sealed_check.behavioural: 'yes' is not a boolean")


class TestBehaviouralCheckRefusals(V03CopyTest):
    """A behavioural check's window and threshold (master spec 6.2, 11; W1
    item 4)."""

    KEY = "gm/answer-key.yaml"

    def behavioural(self):
        self.fault("fixture-job-timezone", lambda d: d["sealed_check"].update(behavioural=True))

    def check(self, **values):
        self.edit_yaml(self.KEY, lambda d: d["instances"][2]["sealed_check"].update(values))

    def test_window_and_threshold_required(self):
        self.behavioural()
        self.assertRefused("gm/answer-key.yaml: instances[f3].sealed_check.window: missing "
                           "(fault fixture-job-timezone's sealed check is behavioural)",
                           "gm/answer-key.yaml: instances[f3].sealed_check.threshold: missing")

    def test_window_and_threshold_accepted(self):
        self.behavioural()
        self.check(window="30m", threshold=0)
        model.load_scenario(self.scenario)

    def test_only_for_a_behavioural_check(self):
        self.check(window="30m", threshold=0)
        self.assertRefused("instances[f3].sealed_check.window: fault fixture-job-timezone's "
                           "sealed check is not behavioural",
                           "instances[f3].sealed_check.threshold: fault fixture-job-timezone's "
                           "sealed check is not behavioural")

    def test_window_is_a_duration_threshold_a_number(self):
        self.behavioural()
        self.check(window="half an hour", threshold="low")
        self.assertRefused("instances[f3].sealed_check.window: 'half an hour' is not a duration",
                           "instances[f3].sealed_check.threshold: 'low' is not a number")


class TestBrickV03Refusals(V03CopyTest):
    """v0.3's brick keys (master spec 6.4, 7.3 "Snapshot"; W1 items 3 and 5;
    D167), on the fixture's scheduler brick."""

    LABEL = "bricks/scheduler/brick.yaml"

    def assertBrickRefused(self, change, *fragments):
        problems = self.brick_problems(change)
        for fragment in fragments:
            self.assertIn(fragment, problems)

    def test_roles_from_the_closed_list(self):
        self.assertBrickRefused(lambda d: d.update(roles=["producer", "metrics-store"]),
                                f"{self.LABEL}: roles: metrics-store is not in the roles list "
                                "(bastion producer queue database pooler transformer consumer "
                                "monitoring backup api; master spec 6.4)")

    def test_disk_growth_per_hour(self):
        self.assertBrickRefused(lambda d: d["footprint"].pop("disk_growth_per_hour"),
                                f"{self.LABEL}: footprint.disk_growth_per_hour: missing")
        self.setUp()
        self.assertBrickRefused(lambda d: d["footprint"].update(disk_growth_per_hour="lots"),
                                f"{self.LABEL}: footprint.disk_growth_per_hour: not a size: "
                                "'lots'")

    def test_writable_paths(self):
        self.assertBrickRefused(
            lambda d: d.update(writable_paths=["srv/jobs", "/srv/my jobs", "/srv/jobs/"]),
            f"{self.LABEL}: writable_paths: 'srv/jobs' is not an absolute path",
            f"{self.LABEL}: writable_paths: '/srv/my jobs' contains whitespace",
            f"{self.LABEL}: writable_paths: /srv/jobs/ ends with /")

    def test_seed_paths_cover_the_seed_files(self):
        def change(d):
            d["seed"]["paths"].pop("jobs.yaml")
            d["seed"]["paths"]["extra.yaml"] = "/srv/extra.yaml"
        self.assertBrickRefused(change,
                                f"{self.LABEL}: seed.paths: no entry for the seed file jobs.yaml",
                                f"{self.LABEL}: seed.paths.extra.yaml: not a seed file of the "
                                "brick (seed.files)")

    def test_seed_modes(self):
        def change(d):
            d["seed"]["modes"] = {"schedule.yaml": "0o400", "other.yaml": "0400"}
        self.assertBrickRefused(change,
                                f"{self.LABEL}: seed.modes.schedule.yaml: mode '0o400' is not a "
                                "quoted octal string",
                                f"{self.LABEL}: seed.modes.other.yaml: not a seed file of the "
                                "brick (seed.files)")

    def test_only_with_role(self):
        self.assertBrickRefused(lambda d: d["secrets"][0].update(only_with_role="proxy"),
                                f"{self.LABEL}: secrets[player_ssh_pubkey].only_with_role: proxy "
                                "is not in the roles list")

    def test_only_with_provider_kind(self):
        """v1.1 capture W2 §8: a kind of server, vm or managed-db."""
        self.assertBrickRefused(
            lambda d: d["secrets"][0].update(only_with_provider_kind="managed-pg"),
            f"{self.LABEL}: secrets[player_ssh_pubkey].only_with_provider_kind: managed-pg is "
            "not a kind of server (vm, managed-db)")
        for kind in ("vm", "managed-db"):
            self.setUp()
            problems = self.brick_problems(
                lambda d: d["secrets"][0].update(only_with_provider_kind=kind))
            self.assertNotIn("only_with_provider_kind", problems)

    def test_report_tools(self):
        self.assertBrickRefused(lambda d: d.update(report_tools=["PgBadger"]),
                                f"{self.LABEL}: report_tools: 'PgBadger' is not a tool name in "
                                "lowercase")

    def test_reserved_parameter_names(self):
        self.assertBrickRefused(
            lambda d: d.update(parameters={"write_policy": {
                "description": "x", "default": None, "required": False}}),
            f"{self.LABEL}: parameters.write_policy: a reserved name: render passes the node's "
            "write policy and overrides as GM_WRITE_POLICY and GM_WRITE_OVERRIDES")

    def test_snapshot_methods_and_volumes(self):
        def change(d):
            d["snapshot"].pop("home")
            d["snapshot"].update(jobs="rsync", run="copy", spool="copy")
        self.assertBrickRefused(
            change,
            f"{self.LABEL}: snapshot.jobs: rsync is not one of pg_basebackup, copy, stop",
            f"{self.LABEL}: snapshot.run: the volume at /run is never copied",
            f"{self.LABEL}: snapshot.spool: not a volume of the brick",
            f"{self.LABEL}: snapshot: volume home is not named (snapshot names every volume but "
            "the one at /run)")

    def test_snapshot_one_pg_basebackup_volume(self):
        self.assertBrickRefused(
            lambda d: d["snapshot"].update(repository="pg_basebackup", jobs="pg_basebackup"),
            f"{self.LABEL}: snapshot: repository, jobs: at most one pg_basebackup volume per "
            "brick")

    def test_snapshot_absent_accepted(self):
        self.assertEqual(self.brick_problems(lambda d: d.pop("snapshot")), "")

    def test_snapshot_pg_basebackup_needs_no_helper_check(self):
        # D167: whether the brick ships gm-snapshot-db is its stack test's.
        self.assertEqual(self.brick_problems(
            lambda d: d["snapshot"].update(schedstate="pg_basebackup")), "")


class TestSeedFolderEntry(V03CopyTest):
    """A seed entry ending in / (builders/): optional; a folder of files
    (W1 item 3)."""

    BUILDERS = "nodes/producer/builders"

    def test_entry_optional(self):
        self.edit_yaml("scenario.yaml",
                       lambda d: self.node(d, "producer")["seed_files"].pop("builders/"))
        problems = "\n".join(model.check_scenario(self.scenario)[1])
        self.assertNotIn("no entry for the brick's seed file builders/", problems)

    def test_folder_missing(self):
        shutil.rmtree(self.scenario / self.BUILDERS)
        self.assertRefused("nodes/producer/builders/: missing folder "
                           "(nodes[producer].seed_files.builders/)")

    def test_folder_holds_files_only(self):
        (self.scenario / self.BUILDERS / "lib").mkdir()
        (self.scenario / self.BUILDERS / ".hidden").write_text("x\n")
        self.assertRefused("nodes/producer/builders/lib: a subfolder; a folder seed entry holds "
                           "files only",
                           "nodes/producer/builders/.hidden: not a seed file name")

    def test_folder_not_empty(self):
        for path in (self.scenario / self.BUILDERS).iterdir():
            path.unlink()
        self.assertRefused("nodes/producer/builders/: holds no file")


class TestRetentionRefusals(RefusalAsserts, ScenarioCopyTest):
    """Prometheus' retention by time (master spec 6.1; W1 item 2), on
    fixture-monitoring: 4h with no aging, aging.minimum plus 4h with."""

    PROM = "nodes/prometheus/prometheus.yml"

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-monitoring"
        shutil.copytree(FIXTURE_MONITORING, self.scenario)

    def retention(self, change):
        self.edit_yaml(self.PROM, lambda d: change(d["storage"]["tsdb"]["retention"]))

    def add_scheduler_node(self):
        """fixture-v03-refusals' producer node, so the scenario ages (16h)."""
        shutil.copytree(FIXTURE_V03 / "bricks", self.scenario / "bricks")
        shutil.copytree(FIXTURE_V03 / "nodes" / "producer", self.scenario / "nodes" / "producer")
        self.edit_yaml("nodes/producer/jobs.yaml",
                       lambda d: d["jobs"][0].pop("timezone_offset"))
        producer = yaml.safe_load((FIXTURE_V03 / "scenario.yaml").read_text())["nodes"][2]
        producer.pop("write_overrides")

        def change(d):
            d["nodes"].append(producer)
            d["aging"] = {"minimum": "16h", "handover_at": "14:00"}
            self.node(d, "prometheus")["parameters"]["node_health"]["producer"] = "default"
            d["designed_for"]["placement"]["producer"] = d["designed_for"]["hosts"][0]["name"]
        self.edit_yaml("scenario.yaml", change)

    def test_four_hours_with_no_aging(self):
        self.retention(lambda r: r.update(time="3h"))
        self.assertRefused(f"{self.PROM}: storage.tsdb.retention.time: 3h is less than 4h (the "
                           "game, with no aging) (node prometheus; master spec 6.1)")

    def test_four_hours_accepted(self):
        self.retention(lambda r: r.update(time="4h"))
        model.load_scenario(self.scenario)

    def test_time_bound_required(self):
        self.retention(lambda r: r.pop("time"))
        self.assertRefused(f"{self.PROM}: storage.tsdb.retention.time: missing")

    def test_time_is_a_prometheus_duration(self):
        self.retention(lambda r: r.update(time="one day"))
        self.assertRefused(f"{self.PROM}: storage.tsdb.retention.time: 'one day' is not a "
                           "Prometheus duration")

    def test_aging_minimum_plus_four_hours(self):
        self.add_scheduler_node()
        model.load_scenario(self.scenario)             # 1d covers 16h + 4h
        self.retention(lambda r: r.update(time="18h"))
        self.assertRefused(f"{self.PROM}: storage.tsdb.retention.time: 18h is less than "
                           "aging.minimum 16h plus 4h")

    def test_fault_about_retention_exempts(self):
        local = self.scenario / "faults" / "fixture-short-retention"
        shutil.copytree(FIXTURE_MONITORING / "faults" / "fixture-random-page-cost", local)

        def fault(d):
            d.update(id="fixture-short-retention", family="retention")
            d["applies_to"]["bricks"] = [{"id": "prometheus", "versions": ["0.2.4"]}]
            d["injection"]["seed_changes"] = [{"file": "prometheus.yml",
                                               "change": "retention.time: 2h"}]
        self.edit_yaml("faults/fixture-short-retention/fault.yaml", fault)

        def scenario(d):
            d["fault_instances"].append({
                "id": "f2", "fault": {"id": "fixture-short-retention", "version": "0.1.0"},
                "node": "prometheus", "parameters": {}, "visibility": "hidden"})
            d["difficulty"]["score"] = 2
        self.edit_yaml("scenario.yaml", scenario)
        self.edit_yaml("gm/answer-key.yaml", lambda d: d["instances"].append(
            dict(d["instances"][0], instance="f2")))
        self.retention(lambda r: r.update(time="2h"))
        model.load_scenario(self.scenario)


class TestPostgresSeedRefusals(RefusalAsserts, ScenarioCopyTest):
    """A postgres seed lets pg_basebackup in as postgres and the GM check
    role in by password or trust (master spec 7.3; W1 item 8; D164, D171)."""

    HBA = "nodes/db/pg_hba.conf"
    CONF = "nodes/db/postgresql.conf"
    HEAD = "# TYPE  DATABASE  USER  ADDRESS  METHOD\n# DO NOT TAMPER\n"

    def hba(self, *lines):
        (self.scenario / self.HBA).write_text(self.HEAD + "\n".join(lines) + "\n")

    def test_replication_line_required(self):
        self.hba("local all postgres peer", "local all gm_check scram-sha-256",
                 "local all all scram-sha-256")
        self.assertRefused(f"{self.HBA}: no local line allows a replication connection for "
                           "postgres (local replication postgres peer")

    def test_replication_by_peer_or_trust(self):
        self.hba("local all postgres peer", "local replication postgres scram-sha-256",
                 "local all gm_check scram-sha-256")
        self.assertRefused(f"{self.HBA}: line 4: local replication postgres scram-sha-256: the "
                           "hand-over snapshot's pg_basebackup connects as postgres over the local "
                           "socket by peer or trust")

    def test_replication_by_trust_for_all_accepted(self):
        self.hba("local all postgres peer", "local replication all trust",
                 "local all gm_check scram-sha-256")
        model.load_scenario(self.scenario)

    def test_gm_check_admitted_before_any_reject(self):
        self.hba("local all postgres peer", "local replication postgres peer",
                 "local all all reject", "local all gm_check scram-sha-256")
        self.assertRefused(f"{self.HBA}: line 5: local all all reject: comes before any local line "
                           "admitting gm_check by password or trust")

    def test_gm_check_by_a_general_line_accepted(self):
        self.hba("local all postgres peer", "local replication postgres peer",
                 "local all all scram-sha-256")
        model.load_scenario(self.scenario)

    def test_gm_check_by_trust_accepted(self):
        self.hba("local all postgres peer", "local replication postgres peer",
                 "local all gm_check trust", "local all all reject")
        model.load_scenario(self.scenario)

    def test_gm_check_needs_a_line(self):
        self.hba("local all postgres peer", "local replication postgres peer",
                 "local shop gm_check scram-sha-256", "host all all 0.0.0.0/0 scram-sha-256")
        self.assertRefused(f"{self.HBA}: no local line admits gm_check by password or trust "
                           "(local all gm_check scram-sha-256")

    def test_gm_check_by_peer_refused(self):
        self.hba("local all postgres peer", "local replication postgres peer",
                 "local all all peer", "local all gm_check scram-sha-256")
        self.assertRefused(f"{self.HBA}: line 5: local all all peer: comes before any local line "
                           "admitting gm_check")

    def test_settings_allow_replication(self):
        conf = self.scenario / self.CONF
        conf.write_text(conf.read_text() + "max_wal_senders = 0\nwal_level = minimal\n")
        self.assertRefused(f"{self.CONF}: max_wal_senders: 0 refuses the hand-over snapshot's "
                           "pg_basebackup",
                           f"{self.CONF}: wal_level: minimal refuses the hand-over snapshot's "
                           "pg_basebackup")


class SchedulerFilesTest(V03CopyTest):
    """The scheduler's files of fixture-v03-refusals' producer node (master
    spec 7.1; W1 item 7; D168)."""

    Q = "nodes/producer/queries.yaml"
    S = "nodes/producer/schedule.yaml"
    J = "nodes/producer/jobs.yaml"

    def queries(self, change):
        self.edit_yaml(self.Q, lambda d: change(d["queries"]))

    def schedule(self, change):
        self.edit_yaml(self.S, change)

    def jobs(self, change):
        self.edit_yaml(self.J, lambda d: change(d["jobs"]))


class TestSchedulerTemplates(unittest.TestCase):
    """The format skill's templates for the scheduler's files are the
    loader's schema (master spec 7.1)."""

    def test_required_keys(self):
        schedule = model.template_schema("schedule.yaml")
        self.assertFalse(schedule.fields["streams"].optional)
        self.assertTrue(schedule.fields["timeline"].optional)
        self.assertTrue(schedule.fields["shapes"].optional)
        stream = schedule.fields["streams"].child.item
        self.assertTrue(stream.fields["shape"].optional)
        self.assertFalse(stream.fields["rate"].optional)
        job = model.template_schema("jobs.yaml").fields["jobs"]
        self.assertTrue(job.allow_empty)
        self.assertTrue(job.child.item.fields["timezone_offset"].optional)
        self.assertIsNone(model.template_schema("queries.yaml").fields["queries"].child)


class TestQueryRefusals(SchedulerFilesTest):

    def test_key_shape(self):
        self.queries(lambda q: q.update({"Orders Insert": q["orders.insert"]}))
        self.assertRefused(f"{self.Q}: queries.Orders Insert: 'Orders Insert' is not a key "
                           "([a-z0-9][a-z0-9._-]*)")

    def test_entry_forms(self):
        self.queries(lambda q: q.update({"orders.odd": {"statement": "SELECT 1"},
                                         "orders.empty": []}))
        self.assertRefused(f"{self.Q}: queries.orders.odd: not a query (sql), a pool (a list of "
                           "queries), a sequence (steps), a builder (builder), a script "
                           "(script) or a call (call)",
                           f"{self.Q}: queries.orders.empty: a pool lists at least one query")

    def test_query_keys(self):
        self.queries(lambda q: q["orders.insert"].update(retries=3, sql=""))
        self.assertRefused(f"{self.Q}: queries.orders.insert.retries: not a key of a query (sql, "
                           "params, transaction)",
                           f"{self.Q}: queries.orders.insert.sql: not a statement")

    def test_generators(self):
        cases = {
            "{'between': [1, 5]}": {"between": [1, 5]},
            "int: [5, 1] is not [lo, hi], integers, lo <= hi": {"int": [5, 1]},
            "decimal: [5, 500] is not [lo, hi, places]": {"decimal": [5, 500]},
            "choice: [] is not a non-empty list of values": {"choice": []},
            "sequence: [1, 0] is not [start, step], integers, step not 0": {"sequence": [1, 0]},
            "now: 'local' is not utc": {"now": "local"},
        }
        for message, generator in cases.items():
            with self.subTest(generator=generator):
                self.setUp()
                self.queries(lambda q: q["orders.insert"]["params"].update(customer_id=generator))
                self.assertRefused(f"{self.Q}: queries.orders.insert.params.customer_id",
                                   message)

    def test_transaction(self):
        self.queries(lambda q: q["orders.insert-v2"].update(
            transaction={"isolation": "snapshot", "hold": "2 seconds"}))
        self.assertRefused(f"{self.Q}: queries.orders.insert-v2.transaction.isolation: 'snapshot' "
                           "is not one of read committed, repeatable read, serializable",
                           f"{self.Q}: queries.orders.insert-v2.transaction.hold: '2 seconds' is "
                           "not a duration")

    def test_pool_weight(self):
        self.queries(lambda q: q["orders.lookup"][0].update(weight=0))
        self.assertRefused(f"{self.Q}: queries.orders.lookup[0].weight: 0 is not a positive "
                           "integer")

    def test_sequence_steps(self):
        self.queries(lambda q: q["orders.close-day"].update(steps=[]))
        self.assertRefused(f"{self.Q}: queries.orders.close-day.steps: not a non-empty list")
        self.setUp()
        self.queries(lambda q: q["orders.close-day"]["steps"][0].update(
            transaction={"isolation": "serializable"}))
        self.assertRefused(f"{self.Q}: queries.orders.close-day.steps[0].transaction: not a key "
                           "of a step (sql, params)")

    def test_builder_reference(self):
        self.queries(lambda q: q["reports.revenue"].update(builder="revenue.py:build"))
        self.assertRefused(f"{self.Q}: queries.reports.revenue.builder: 'revenue.py:build' is not "
                           "builders/<file>:<function>")

    def test_builder_file_exists(self):
        self.queries(lambda q: q["reports.revenue"].update(builder="builders/sales.py:build"))
        self.assertRefused(f"{self.Q}: queries.reports.revenue.builder: builders/sales.py:build: "
                           "nodes/producer/builders/sales.py does not exist")

    def test_builder_function_exists(self):
        self.queries(lambda q: q["reports.revenue"].update(builder="builders/revenue.py:report"))
        self.assertRefused(f"{self.Q}: queries.reports.revenue.builder: builders/revenue.py:"
                           "report: nodes/producer/builders/revenue.py defines no function report "
                           "at its top level")

    def test_builder_file_parses(self):
        (self.scenario / "nodes/producer/builders/revenue.py").write_text("def build(:\n")
        self.assertRefused("nodes/producer/builders/revenue.py: cannot be parsed as Python")

    def test_builder_needs_the_folder(self):
        self.edit_yaml("scenario.yaml",
                       lambda d: self.node(d, "producer")["seed_files"].pop("builders/"))
        self.assertRefused(f"{self.Q}: queries.reports.revenue.builder: builders/revenue.py:build, "
                           "but the node has no builders/ seed folder")

    def test_sql_is_not_a_placeholder(self):
        self.queries(lambda q: q["orders.insert"].update(
            sql="SELECT 1 WHERE %(a)s <> 0 AND <b> > 1"))
        problems = "\n".join(model.check_scenario(self.scenario)[1])
        self.assertNotIn("placeholder", problems)

    def test_placeholder_left(self):
        self.queries(lambda q: q["reports.revenue"].update(options={"months": "<3>"}))
        self.assertRefused(f"{self.Q}: queries.reports.revenue.options.months: placeholder <3> "
                           "left")


class TestScheduleRefusals(SchedulerFilesTest):

    def test_required_keys(self):
        self.schedule(lambda d: [d.pop("intensity"), d["streams"][0].pop("rate")])
        self.assertRefused(f"{self.S}: intensity: missing",
                           f"{self.S}: streams[orders.insert].rate: missing")

    def test_no_other_key(self):
        self.schedule(lambda d: d.update(seed=42))
        self.assertRefused(f"{self.S}: seed: not a key of a schedule (intensity, connections, "
                           "streams, shapes, timeline); the game's seed is render's")

    def test_intensity_positive(self):
        self.schedule(lambda d: d.update(intensity=0))
        self.assertRefused(f"{self.S}: intensity: 0 is not a positive number")

    def test_connection(self):
        self.schedule(lambda d: d["connections"]["app"].update(
            driver="sql/mysql", target="cache:5432/shop", role="gm_check",
            pool={"size": 0}))
        self.assertRefused(f"{self.S}: connections.app.driver: sql/mysql is not a known driver "
                           "(sql/postgresql, http)",
                           f"{self.S}: connections.app.target: cache:5432/shop: cache is not a "
                           "node of the topology",
                           f"{self.S}: connections.app.role: gm_check is reserved",
                           f"{self.S}: connections.app.pool: {{'size': 0}} is not {{size: N}}")

    def test_connection_target_and_role_shapes(self):
        self.schedule(lambda d: d["connections"]["app"].update(
            target="db/shop", role="pg_monitor", pool={"size": 2, "per-call": True}))
        self.assertRefused(f"{self.S}: connections.app.target: 'db/shop' is not "
                           "<node>:<port>/<database>",
                           f"{self.S}: connections.app.role: pg_monitor is reserved",
                           f"{self.S}: connections.app.pool:")

    def test_stream_references(self):
        self.schedule(lambda d: d["streams"][0].update(
            key="orders.delete", connection="batch", shape="night"))
        self.assertRefused(f"{self.S}: streams[orders.delete].key: orders.delete is not a key of "
                           "the node's queries.yaml",
                           f"{self.S}: streams[orders.delete].connection: batch is not a "
                           "connection of the schedule",
                           f"{self.S}: streams[orders.delete].shape: night is not a shape of the "
                           "schedule")

    def test_stream_values(self):
        self.schedule(lambda d: d["streams"][0].update(
            rate="40 per minute", arrivals="burst", concurrency=0))
        self.assertRefused(f"{self.S}: streams[orders.insert].rate: '40 per minute' is not a rate",
                           f"{self.S}: streams[orders.insert].arrivals: burst is not poisson or "
                           "even",
                           f"{self.S}: streams[orders.insert].concurrency: 0 is not a positive "
                           "integer")

    def test_stream_identity(self):
        self.schedule(lambda d: d["streams"].append(dict(d["streams"][0])))
        self.assertRefused(f"{self.S}: streams[orders.insert]: another stream starts with key "
                           "orders.insert; a stream is known by its initial key")

    def test_hours_cover_the_day_once(self):
        self.schedule(lambda d: d["shapes"]["business-hours"].update(
            hours={"00-06": 0.1, "06-11": 1.0, "13-23": 1.0}))
        self.assertRefused(f"{self.S}: shapes.business-hours.hours: hour(s) 12 not covered",
                           f"{self.S}: shapes.business-hours.hours: hour(s) 06 covered more than "
                           "once")

    def test_hours_forms(self):
        self.schedule(lambda d: d["shapes"]["business-hours"].update(
            hours={12: 1.0, "22-02": 0.1, "00-23": -1}))
        self.assertRefused(f"{self.S}: shapes.business-hours.hours: 12: hours are quoted strings",
                           f"{self.S}: shapes.business-hours.hours: '22-02' is not an hour or a "
                           "range of hours (00 to 23, never wrapping)",
                           f"{self.S}: shapes.business-hours.hours.00-23: -1 is not a multiplier")

    def test_days_cover_the_week_once(self):
        self.schedule(lambda d: d["shapes"]["weekly"]["days"].update(
            {"sat-sun": {"hours": {"00-23": 0.3}}, "fri-sat": {"hours": {"00-23": 0.5}},
             "sun-mon": {"hours": {"00-23": 0.1}}}))
        self.assertRefused(f"{self.S}: shapes.weekly.days: 'sun-mon' is not a day or a range of "
                           "days",
                           f"{self.S}: shapes.weekly.days: day(s) fri, sat covered more than once")

    def test_shape_form(self):
        self.schedule(lambda d: d["shapes"].update(night={"minutes": {}}))
        self.assertRefused(f"{self.S}: shapes.night: a shape is {{hours: ...}} or {{days: ...}}")

    def test_timeline_before_hand_over_within_the_aging(self):
        for at, message in (("handover-20h", "handover-20h is further before hand-over than "
                                             "aging.minimum 16h"),
                            ("handover-0h", "'handover-0h' is not T0 or handover-<N>h"),
                            ("handover+1h", "'handover+1h' is not T0 or handover-<N>h")):
            with self.subTest(at=at):
                self.setUp()
                self.schedule(lambda d: d["timeline"][0].update(at=at))
                self.assertRefused(f"{self.S}: timeline[0].at: {message}")

    def test_timeline_at_t0_accepted(self):
        self.schedule(lambda d: d["timeline"][0].update(at="T0"))
        model.load_scenario(self.scenario)

    def test_timeline_references(self):
        self.schedule(lambda d: d["timeline"][0].update(
            stream="orders.insert-v2", set={"key": "orders.nope", "rate": "fast",
                                            "connection": "batch", "shape": "x"}))
        self.assertRefused(f"{self.S}: timeline[0].stream: orders.insert-v2 is not a stream of the "
                           "schedule (a stream is named by its initial key)",
                           f"{self.S}: timeline[0].set.key: orders.nope is not a key of the "
                           "node's queries.yaml",
                           f"{self.S}: timeline[0].set.rate: 'fast' is not a rate",
                           f"{self.S}: timeline[0].set.connection: batch is not a connection",
                           f"{self.S}: timeline[0].set.shape: not a key of a change (key, rate, "
                           "connection)")

    def test_timeline_set_not_empty(self):
        self.schedule(lambda d: d["timeline"][0].update(set={}))
        self.assertRefused(f"{self.S}: timeline[0].set: empty")


class TestJobsRefusals(SchedulerFilesTest):

    def test_references(self):
        self.jobs(lambda j: j[1].update(key="reports.daily", connection="batch"))
        self.assertRefused(f"{self.J}: jobs[weekly-report].key: reports.daily is not a key of the "
                           "node's queries.yaml",
                           f"{self.J}: jobs[weekly-report].connection: batch is not a connection "
                           "of the node's schedule.yaml")

    def test_no_timezone(self):
        self.jobs(lambda j: j[1].update(timezone="Europe/Paris"))
        self.assertRefused(f"{self.J}: jobs[weekly-report].timezone: a scenario's job carries no "
                           "timezone:")

    def test_unknown_key_and_duplicate_name(self):
        self.jobs(lambda j: j.append(dict(j[1], retries=2)))
        self.assertRefused(f"{self.J}: jobs[weekly-report].retries: not a key of a job",
                           f"{self.J}: jobs[weekly-report]: duplicate job name")

    def test_cron_subset(self):
        cases = {
            "30 1 * *": "is not a 5-field cron expression",
            "61 1 * * *": "minute 61 is not a numeric cron form",
            "30 24 * * *": "hour 24 is not *, or a comma list of n, a-b, */s or a-b/s within "
                           "0-23 (a <= b, never wrapping; s >= 1)",
            "30 20-8 * * *": "hour 20-8 is not *, or a comma list",
            "30 */0 * * *": "hour */0 is not *, or a comma list",
            "30 1-3/0 * * *": "hour 1-3/0 is not *, or a comma list",
            "30 *,3 * * *": "hour *,3 is not *, or a comma list",
            "30 5/2 * * *": "hour 5/2 is not *, or a comma list",
            "30 1-24 * * *": "hour 1-24 is not *, or a comma list",
            "30 1 1 * *": "day of month and month are *",
            "30 1 * 6 *": "day of month and month are *",
            "30 1 * * 7": "day of week 7 is not *, a number or a list of numbers (0-6)",
            "30 1,13 * * 1": "a day of week needs a single-number hour (it is 1,13)",
        }
        for at, message in cases.items():
            with self.subTest(at=at):
                self.setUp()
                self.jobs(lambda j: j[1].update(at=at))
                self.assertRefused(f"{self.J}: jobs[weekly-report].at: {at!r}", message)

    def test_cron_accepted(self):
        for at in ("*/15 * * * *", "0-30/10 8,12 * * *", "5 6 * * 0,6", "1,31 23 * * *",
                   "*/15 8-20 * * *", "30 */2 * * *", "0 1-3,8-20/2,23 * * *", "0 0-23 * * *"):
            with self.subTest(at=at):
                self.setUp()
                self.jobs(lambda j: j[1].update(at=at))
                model.load_scenario(self.scenario)

    def test_timezone_offset_needs_a_jobs_fault_on_the_node(self):
        def drop(d):
            d["fault_instances"].pop()
            d["issues"] = []
            d["difficulty"]["score"] = 2
        self.edit_yaml("scenario.yaml", drop)
        self.edit_yaml("gm/answer-key.yaml", lambda d: d["instances"].pop())
        self.assertRefused(f"{self.J}: jobs[close-day].timezone_offset: only on a node where a "
                           "fault instance's seed change edits jobs.yaml (the wrong-time-zone "
                           "fault, spec D168)")

    def test_timezone_offset_non_zero_whole_hours(self):
        for offset in (0, 1.5, "-2"):
            with self.subTest(offset=offset):
                self.setUp()
                self.jobs(lambda j: j[0].update(timezone_offset=offset))
                self.assertRefused(f"{self.J}: jobs[close-day].timezone_offset: {offset!r} is not "
                                   "a non-zero whole number of hours")

    def test_no_job_accepted(self):
        self.jobs(lambda j: j.clear())
        model.load_scenario(self.scenario)


# --- v0.4 (build plan chunk 2; capture W1 of specs/versions/v0.4/wave-log.md) ---

FIXTURE_V04 = FIXTURES / "fixture-v04-refusals"


class V04CopyTest(RefusalAsserts, ScenarioCopyTest):
    """Each test works on a fresh copy of fixture-v04-refusals: scenario-local
    postgres 0.4.0, scheduler 0.2.0 and bastion 0.4.0 bricks (W1 item 9), a
    purpose and a domain under its test catalog root catalog/ (W1 item 0),
    governance:, f1 a seed-file fault on db, f2 a purpose fault on the
    runner bi whose sealed check judges runs."""

    PURPOSE = "catalog/purposes/fixture-sales-copy"
    DOMAIN = "catalog/domains/fixture-shop"

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-v04-refusals"
        shutil.copytree(FIXTURE_V04, self.scenario)
        self.catalog_root = self.scenario / "catalog"

    def scenario_yaml(self, change):
        self.edit_yaml("scenario.yaml", change)

    def governance(self, change):
        self.scenario_yaml(lambda d: change(d["governance"]))

    def classes(self, change):
        self.governance(lambda g: change(g["classes"]))

    def parts(self, change):
        self.scenario_yaml(lambda d: change(d["purposes"][0]["parts"]))

    def purpose(self, change):
        self.edit_yaml(f"{self.PURPOSE}/purpose.yaml", change)

    def purpose_problems(self, change=None):
        if change is not None:
            self.purpose(change)
        return "\n".join(model.check_purpose_dir(self.scenario / self.PURPOSE))

    def domain_problems(self, change=None):
        if change is not None:
            self.edit_yaml(f"{self.DOMAIN}/domain.yaml", change)
        return "\n".join(model.check_domain_dir(self.scenario / self.DOMAIN))

    def assertProblems(self, text, *fragments):
        for fragment in fragments:
            self.assertIn(fragment, text)


class TestV04Fixture(unittest.TestCase):
    """The valid fixture, its test catalog and its bricks."""

    def test_fixture_loads(self):
        sc = model.load_scenario(FIXTURE_V04, FIXTURE_V04 / "catalog")
        self.assertEqual(sc.data["domain"], "fixture-shop")
        self.assertEqual(sc.data["purposes"][0]["parts"]["runner"], "bi")
        self.assertEqual(sc.bricks["bi"].version, "0.2.0")
        self.assertEqual(sc.bricks["db"].source, "scenario")
        self.assertNotIn("crontab", sc.node("db")["seed_files"])
        self.assertEqual(sc.answer_key["instances"][1]["sealed_check"]["judges"], "runs")

    def test_test_catalog_is_complete(self):
        catalog = FIXTURE_V04 / "catalog"
        self.assertEqual(model.check_purpose_dir(catalog / "purposes" / "fixture-sales-copy"), [])
        self.assertEqual(model.check_domain_dir(catalog / "domains" / "fixture-shop"), [])

    def test_fixture_bricks_are_complete(self):
        for brick in ("bastion", "postgres", "scheduler"):
            with self.subTest(brick=brick):
                self.assertEqual(model.check_brick_dir(FIXTURE_V04 / "bricks" / brick), [])

    def test_repository_catalog_lacks_the_test_purpose(self):
        with self.assertRaises(model.IncompleteScenario) as cm:
            model.load_scenario(FIXTURE_V04)
        self.assertIn("scenario.yaml: purposes[fixture-sales-copy].id: purpose fixture-sales-copy "
                      "not found (looked in purposes/fixture-sales-copy/ of the catalog)",
                      cm.exception.missing)

    def test_template_comment_after_an_apostrophe(self):
        # `consumer: <the back office's dashboards>  # optional: ...`
        parts = model.template_schema("purpose.yaml").fields["parts"].child
        self.assertTrue(parts.fields["consumer"].optional)
        self.assertTrue(parts.fields["receiver"].optional)
        self.assertFalse(parts.fields["source"].optional)

    def test_data_file_reading(self):
        created = model.data_file_creates(
            "CREATE DATABASE shop OWNER shop;\n  create role bi_etl LOGIN;\nCreate User u1;\n"
            "-- CREATE ROLE commented;\nCREATE ROLE \"Quoted\";\nCREATE ROLE Mixed;\n"
            "SELECT 1; CREATE ROLE inline;\nCREATE EXTENSION IF NOT EXISTS pg_cron;\n", "x.sql")
        self.assertEqual(created.databases, {"shop"})
        self.assertEqual(created.roles, {"bi_etl", "u1"})
        self.assertTrue(created.pg_cron)
        self.assertFalse(model.data_file_creates("-- CREATE EXTENSION pg_cron;\n"
                                                 "CREATE EXTENSION pg_cronx;\n", "y").pg_cron)


class TestModuleMaterial(V04CopyTest):
    """`module_material:` in a domain and a purpose (v1.4 capture W1 §1.3;
    master spec 5.2, 6.2)."""

    D = "catalog/domains/fixture-shop"
    P = "catalog/purposes/fixture-sales-copy"
    HEALTHY = ("CREATE FUNCTION shop.touch() RETURNS trigger LANGUAGE plpgsql\n"
               "SECURITY DEFINER SET search_path = shop, pg_catalog AS $$ BEGIN RETURN NEW; END $$;\n")

    def write(self, relpath, text):
        path = self.scenario / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def domain_module(self, text=HEALTHY, rel="data/plpgsql.sql"):
        self.write(f"{self.D}/{rel}", text)
        return self.domain_problems(lambda d: d.update(module_material={"plpgsql": rel}))

    def test_domain_module_file_accepted(self):
        self.assertEqual(self.domain_module(), "")

    def test_domain_missing_file_refused(self):
        problems = self.domain_problems(
            lambda d: d.update(module_material={"plpgsql": "data/absent.sql"}))
        self.assertIn("domains/fixture-shop/data/absent.sql: missing file "
                      "(domains/fixture-shop/domain.yaml module_material.plpgsql)", problems)

    def test_domain_unknown_module_refused(self):
        problems = self.domain_problems(lambda d: d.update(module_material={"plperl": "x.sql"}))
        self.assertIn("module_material.plperl: not a module (plpgsql)", problems)

    def test_domain_file_must_be_sql_inside_the_folder(self):
        self.assertIn("module_material.plpgsql: 'data/plpgsql.txt' is not a path inside the "
                      "folder ending in .sql", self.domain_module(rel="data/plpgsql.txt"))
        self.assertIn("module_material.plpgsql: '../outside.sql' is not a path",
                      self.domain_problems(
                          lambda d: d.update(module_material={"plpgsql": "../outside.sql"})))

    def test_domain_with_databases_refused(self):
        self.write(f"{self.D}/data/plpgsql.sql", self.HEALTHY)
        problems = self.domain_problems(lambda d: d.update(
            databases=["shop"], module_material={"plpgsql": "data/plpgsql.sql"}))
        self.assertIn("module_material: a domain with databases: has no module material yet; "
                      "one file runs in one database", problems)

    def test_domain_unpinned_security_definer_refused(self):
        problems = self.domain_module("CREATE FUNCTION f() RETURNS int LANGUAGE sql "
                                      "SECURITY DEFINER AS 'select 1';\n")
        self.assertIn("SECURITY DEFINER without SET search_path", problems)

    def test_domain_module_creates_no_role_or_database(self):
        problems = self.domain_module("-- header\nCREATE ROLE shop_ops;\n")
        self.assertIn("plpgsql.sql:2: the module material creates no role or database "
                      "(master spec 5.2); its grants go to the domain's roles", problems)
        self.assertIn("plpgsql.sql:1: the module material", self.domain_module(
            "CREATE DATABASE other;\n"))

    def purpose_module(self, material, files=()):
        for rel, text in files:
            self.write(f"{self.P}/{rel}", text)
        return self.purpose_problems(lambda d: d.update(module_material={"plpgsql": material}))

    def test_purpose_parts_accepted(self):
        problems = self.purpose_module(
            {"target": "material/target/plpgsql.sql", "runner": "material/runner/plpgsql.yaml"},
            [("material/target/plpgsql.sql", self.HEALTHY),
             ("material/runner/plpgsql.yaml",
              "jobs:\n  - name: purge\n    key: x.purge\nqueries:\n  x.purge: {}\n")])
        self.assertEqual(problems, "")

    def test_purpose_unknown_part_refused(self):
        problems = self.purpose_module({"consumer": "material/c.sql", "nowhere": "material/n.sql"})
        for part in ("consumer", "nowhere"):
            self.assertIn(f"module_material.plpgsql.{part}: not a database or runner part of "
                          "the purpose", problems)

    def test_purpose_missing_file_refused(self):
        problems = self.purpose_module({"target": "material/target/absent.sql"})
        self.assertIn("material/target/absent.sql: missing file", problems)

    def test_purpose_sql_checks(self):
        problems = self.purpose_module({"target": "material/target/plpgsql.sql"}, [
            ("material/target/plpgsql.sql",
             "CREATE USER x;\nCREATE FUNCTION f() RETURNS int LANGUAGE sql SECURITY DEFINER "
             "AS 'select 1';\n")])
        self.assertIn("plpgsql.sql:1: the module material creates no role or database", problems)
        self.assertIn("SECURITY DEFINER without SET search_path", problems)

    def test_purpose_runner_file_shape(self):
        for text in ("jobs: []\nextra: 1\n", "{}\n", "- a\n", "jobs: x\n", "queries: [a]\n"):
            with self.subTest(text=text):
                problems = self.purpose_module({"runner": "material/runner/plpgsql.yaml"},
                                               [("material/runner/plpgsql.yaml", text)])
                self.assertIn("plpgsql.yaml: ", problems)
        problems = self.purpose_module({"runner": "material/runner/plpgsql.sql"},
                                       [("material/runner/plpgsql.sql", "")])
        self.assertIn("ending in .yaml", problems)


class TestScenarioPurposeRefusals(V04CopyTest):
    """purposes: (master spec 6.1, 6.9; W1 item 1)."""

    P = "scenario.yaml: purposes[fixture-sales-copy]"

    def test_unknown_purpose(self):
        self.scenario_yaml(lambda d: d["purposes"].append({"id": "nope", "parts": {
            "source": "db/shop", "target": "db/shop", "runner": "bi"}}))
        self.assertRefused("scenario.yaml: purposes[nope].id: purpose nope not found (looked in "
                           "purposes/nope/ of the catalog)")

    def test_purpose_listed_twice(self):
        self.scenario_yaml(lambda d: d["purposes"].append(dict(d["purposes"][0])))
        self.assertRefused(f"{self.P}: purpose fixture-sales-copy listed more than once")

    def test_empty_purposes(self):
        self.scenario_yaml(lambda d: d.update(purposes=[]))
        self.assertRefused("scenario.yaml: purposes: empty")

    def test_parts_mapped_exactly(self):
        self.parts(lambda p: (p.pop("target"), p.update(consumer="bi")))
        self.assertRefused(f"{self.P}.parts.target: missing (purpose fixture-sales-copy declares "
                           "it)",
                           f"{self.P}.parts.consumer: not a part purpose fixture-sales-copy "
                           "declares (source, target, runner)")

    def test_locations(self):
        cases = {
            "db": "'db' is not a location <node>/<database>",
            "db/Shop": "'db/Shop' is not a location <node>/<database>",
            "nowhere/shop": "nowhere/shop: nowhere is not a node",
            "bi/shop": "bi/shop: bi is not a database node (its role is transformer)",
            "db/reporting": "db/reporting: reporting is not a database node db's data file "
                            "(data/db.sql) creates (CREATE DATABASE reporting)",
        }
        for value, message in cases.items():
            with self.subTest(value=value):
                self.setUp()
                self.parts(lambda p: p.update(source=value))
                self.assertRefused(f"{self.P}.parts.source: {message}")

    def test_location_needs_a_data_file(self):
        self.scenario_yaml(lambda d: self.node(d, "reporting").pop("data"))
        self.assertRefused(f"{self.P}.parts.target: reporting/reporting: node reporting has no "
                           "data file to create database reporting")

    def test_source_and_target_may_be_equal(self):
        self.parts(lambda p: p.update(target="db/shop"))
        self.load()

    def test_runner_role(self):
        self.parts(lambda p: p.update(runner="db"))
        self.assertRefused(f"{self.P}.parts.runner: db is not a node of role transformer (its "
                           "role is database)")
        self.setUp()
        self.parts(lambda p: p.update(runner="nobody"))
        self.assertRefused(f"{self.P}.parts.runner: nobody is not a node")

    def test_jobs_on_the_runner(self):
        self.edit_yaml("nodes/bi/jobs.yaml", lambda d: d["jobs"][0].update(name="copy"))
        self.assertRefused(f"{self.P}.parts.runner: bi's jobs.yaml (nodes/bi/jobs.yaml) has no "
                           "job copy-hourly (a job of purpose fixture-sales-copy)")

    def test_job_key_on_the_runner(self):
        self.edit_yaml("nodes/bi/queries.yaml", lambda d: d["queries"].update(
            {"sales.other": {"sql": "SELECT 1"}}))
        self.edit_yaml("nodes/bi/jobs.yaml", lambda d: d["jobs"][0].update(key="sales.other"))
        self.assertRefused(f"{self.P}.parts.runner: bi's jobs.yaml (nodes/bi/jobs.yaml): job "
                           "copy-hourly has key sales.other, but purpose fixture-sales-copy's "
                           "job copy-hourly has key sales.copy")

    def test_purpose_problems_make_the_scenario_incomplete(self):
        self.purpose(lambda d: d.update(kind="streamed"))
        self.assertRefused("purposes/fixture-sales-copy/purpose.yaml: kind: streamed is not one "
                           "of pulled, transformed-in-place, pushed, pushed-obligation")


class TestPurposeDefinitionRefusals(V04CopyTest):
    """A purpose folder (master spec 6.7, 8; W1 item 5)."""

    L = "purposes/fixture-sales-copy/purpose.yaml"

    def test_identity_and_files(self):
        (self.scenario / self.PURPOSE / "gm.md").unlink()
        text = self.purpose_problems(lambda d: d.update(id="other"))
        self.assertProblems(text, f"{self.L}: id: other is not the folder name fixture-sales-copy",
                            "purposes/fixture-sales-copy/gm.md: missing file")

    def test_template(self):
        text = self.purpose_problems(lambda d: (d.pop("trace"), d["jobs"][0].pop("cadence"),
                                                d.update(title="<one line>")))
        self.assertProblems(text, f"{self.L}: trace: missing",
                            f"{self.L}: jobs[copy-hourly].cadence: missing",
                            f"{self.L}: title: placeholder <one line> left")

    def test_domains(self):
        text = self.purpose_problems(lambda d: d.update(domains=["nope", "Bad"]))
        self.assertProblems(text, f"{self.L}: domains: nope is not a domain (no "
                            "domains/nope/domain.yaml in the catalog)",
                            f"{self.L}: domains: 'Bad' is not a domain id")
        self.setUp()
        self.edit_yaml(f"{self.DOMAIN}/domain.yaml", lambda d: d.update(purposes=[]))
        self.assertProblems(self.purpose_problems(), f"{self.L}: domains: domain fixture-shop "
                            "does not list fixture-sales-copy in its domain.yaml purposes")

    def test_closed_values(self):
        def change(d):
            d["kind"] = "streamed"
            d["parts"]["sink"] = "somewhere"
            d["jobs"][0].update(method="magic", part="source", source="runner")
            d["trace"][0]["kind"] = "logs"
        text = self.purpose_problems(change)
        self.assertProblems(text, f"{self.L}: kind: streamed is not one of pulled",
                            f"{self.L}: parts.sink: not a part (source, target, runner, "
                            "consumer, receiver, api, partner, source_<w>, runner_<w>; <w> "
                            "[a-z][a-z0-9]*)",
                            f"{self.L}: jobs[copy-hourly].method: magic is not one of sql, script",
                            f"{self.L}: jobs[copy-hourly].part: source is not a declared runner "
                            "part (runner; a runner part is runner or runner_<w>); only a pg_cron "
                            "job runs in a database part",
                            f"{self.L}: jobs[copy-hourly].source: runner is not a declared "
                            "database part (source, target)",
                            f"{self.L}: trace[0].kind: logs is not one of outbox-rows")

    def test_jobs(self):
        def change(d):
            d["jobs"][0]["cadence"] = "5 * 1 * *"
            d["jobs"].append(dict(d["jobs"][0]))
        text = self.purpose_problems(change)
        self.assertProblems(text, f"{self.L}: jobs[copy-hourly]: duplicate job name",
                            f"{self.L}: jobs[copy-hourly].cadence: '5 * 1 * *': day of month and "
                            "month are *")

    def test_trace(self):
        def change(d):
            d["trace"][0]["file"] = "/var/log/x.log"
            d["trace"][1].update(part="consumer", file="log/scheduler.log")
            d["trace"].append({"kind": "definitions", "part": "source", "run_column": "x"})
        text = self.purpose_problems(change)
        self.assertProblems(text, f"{self.L}: trace[0]: exactly one of table and file (it has "
                            "both)",
                            f"{self.L}: trace[1].part: consumer is not a declared part",
                            f"{self.L}: trace[1].file: 'log/scheduler.log' is not an absolute path",
                            f"{self.L}: trace[2]: exactly one of table and file (it has neither)",
                            f"{self.L}: trace[2].run_column: only with table")

    def test_invariants(self):
        def change(d):
            d["invariants"].append(dict(d["invariants"][0], check="checks/missing.sh"))
            d["invariants"].append(dict(d["invariants"][0], id="r2", check="gm.md"))
        text = self.purpose_problems(change)
        self.assertProblems(text, f"{self.L}: invariants[R1]: duplicate invariant id",
                            "purposes/fixture-sales-copy/checks/missing.sh: missing file "
                            "(invariants[R1].check, a file of checks/)",
                            f"{self.L}: invariants[r2].id: 'r2' is not [A-Z]{{1,2}}[0-9]+",
                            "purposes/fixture-sales-copy/gm.md: missing file (invariants[r2].check")

    def test_data_moved(self):
        def change(d):
            d["data_moved"][0].update(reads=["customers.email"],
                                      writes=["sales_hourly", "consumer:x"])
            d["data_moved"].append({"job": "nightly", "reads": [], "writes": ["target:t"]})
        text = self.purpose_problems(change)
        self.assertProblems(text, f"{self.L}: data_moved[copy-hourly].reads: 'customers.email' is "
                            "not a classification key <database>.<table>.<column>",
                            f"{self.L}: data_moved[copy-hourly].writes: 'sales_hourly' is not "
                            "<part>:<table>",
                            f"{self.L}: data_moved[copy-hourly].writes: consumer:x: consumer is "
                            "not a declared part",
                            f"{self.L}: data_moved[nightly].job: nightly is not a job of the "
                            "purpose")
        self.setUp()
        self.assertProblems(self.purpose_problems(lambda d: d["data_moved"][0].update(
            job="other")), f"{self.L}: data_moved: no entry for job copy-hourly (one entry per "
            "job)")

    def test_roles(self):
        text = self.purpose_problems(lambda d: d["roles"][0].update(part="runner"))
        self.assertProblems(text, f"{self.L}: roles[shop_etl].part: runner is not a declared "
                            "database part (source, target)")


class TestDomainRefusals(V04CopyTest):
    """domain: and a domain folder (master spec 6.1, 6.8; W1 item 6)."""

    L = "domains/fixture-shop/domain.yaml"

    def test_unknown_domain(self):
        self.scenario_yaml(lambda d: d.update(domain="nope"))
        self.assertRefused("scenario.yaml: domain: domain nope not found (looked in "
                           "domains/nope/ of the catalog)")

    def test_domain_problems_make_the_scenario_incomplete(self):
        self.edit_yaml(f"{self.DOMAIN}/domain.yaml", lambda d: d.update(id="other"))
        self.assertRefused(f"{self.L}: id: other is not the folder name fixture-shop")

    def test_static_scenario_has_none(self):
        self.scenario_yaml(lambda d: d.pop("domain"))
        self.load()

    def test_files(self):
        (self.scenario / self.DOMAIN / "data" / "load.sql").unlink()
        text = self.domain_problems(lambda d: d.update(producers="feeds/", notes="docs/none.md"))
        self.assertProblems(text, f"domains/fixture-shop/data/load.sql: missing file ({self.L} "
                            "load)",
                            f"domains/fixture-shop/docs/none.md: missing file ({self.L} notes)",
                            f"domains/fixture-shop/feeds/: missing folder ({self.L} producers)")

    def test_purposes_form_only(self):
        text = self.domain_problems(lambda d: d.update(purposes=["not-yet-written", "Bad_Id"]))
        self.assertNotIn("not-yet-written", text)
        self.assertIn(f"{self.L}: purposes: 'Bad_Id' is not a purpose id", text)

    def test_producer_fragments(self):
        producers = self.scenario / self.DOMAIN / "producers"
        node = producers / "producer"
        (node / "notes.txt").write_text("x\n")
        (node / "routes").mkdir()
        (node / "builders").mkdir()
        self.edit_yaml(f"{self.DOMAIN}/producers/producer/schedule.yaml",
                       lambda d: d.update(intensity=1.0))
        self.edit_yaml(f"{self.DOMAIN}/producers/producer/queries.yaml",
                       lambda d: d["queries"].update({"odd": {"statement": "SELECT 1"}}))
        (node / "jobs.yaml").write_text("jobs: []\nconnections: {}\n")
        text = self.domain_problems()
        f = "domains/fixture-shop/producers/producer"
        self.assertProblems(text, f"{f}/notes.txt: not a fragment "
                            "(queries.yaml, schedule.yaml, jobs.yaml, builders/, scripts/)",
                            f"{f}/routes/: not a fragment",
                            f"{f}/schedule.yaml: intensity: not a key "
                            "of a schedule.yaml fragment (connections, streams, shapes); "
                            "intensity and timeline are the scenario's",
                            f"{f}/jobs.yaml: connections: not a key of "
                            "a jobs.yaml fragment (jobs)",
                            f"{f}/queries.yaml: queries.odd: not a query")
        self.assertNotIn("producer/builders", text)

    def test_fragment_at_producers_root(self):
        producers = self.scenario / self.DOMAIN / "producers"
        shutil.copy(producers / "producer" / "queries.yaml", producers / "queries.yaml")
        (producers / "Bad_Node").mkdir()
        self.assertProblems(self.domain_problems(),
                            "domains/fixture-shop/producers/queries.yaml: a fragment at "
                            "producers/' root: fragments sit in producers/<node>/, one folder "
                            "per node they target (D344)",
                            "domains/fixture-shop/producers/Bad_Node/: Bad_Node is not a node "
                            "name")

    def test_api_and_partner_folders(self):
        producers = self.scenario / self.DOMAIN / "producers"
        api = producers / "api" / "shop-api"
        partner = producers / "partners" / "carriers"
        for folder in (api / "routes", api / "db", partner / "routes", partner / "db"):
            folder.mkdir(parents=True)
        (api / "api.yaml").write_text(
            "endpoints:\n  orders: {hosts: [shop-api], credentials: [shop_api]}\n"
            "  Bad-Name: {hosts: [], port: 80}\n"
            "connections:\n  shop: {driver: sql/postgresql, target: db:5432/shop, "
            "role: shop_api, pool: {size: 2}, retries: 3}\nstreams: []\n")
        (api / "queries.yaml").write_text("queries: {}\n")
        (partner / "api.yaml").write_text("endpoints:\n  carriers_events: {hosts: [carrier]}\n")
        shutil.copy(producers / "producer" / "schedule.yaml", partner / "schedule.yaml")
        (producers / "partners" / "stray.yaml").write_text("x: 1\n")
        text = self.domain_problems()
        a = "domains/fixture-shop/producers/api/shop-api"
        self.assertProblems(text, f"{a}/queries.yaml: not a fragment (api.yaml, routes/, db/)",
                            f"{a}/api.yaml: streams: not a key of a api.yaml fragment "
                            "(endpoints, connections)",
                            f"{a}/api.yaml: endpoints.Bad-Name: 'Bad-Name' is not an endpoint "
                            "name",
                            f"{a}/api.yaml: endpoints.Bad-Name.hosts: not a non-empty list",
                            f"{a}/api.yaml: endpoints.Bad-Name.port: not a key of an endpoint",
                            f"{a}/api.yaml: connections.shop.retries: not a key of a "
                            "connection",
                            "domains/fixture-shop/producers/partners/stray.yaml: not a folder")
        self.assertNotIn("partners/carriers", text)
        self.assertNotIn("endpoints.orders", text)

    def test_classification(self):
        self.edit_yaml(f"{self.DOMAIN}/data/classification.yaml", lambda d: d["columns"].update(
            {"customers": "personal", "customers.phone": "secret",
             "sales.customers.region": "internal", "public.customers.city": "internal"}))
        text = self.domain_problems()
        c = "domains/fixture-shop/data/classification.yaml: columns"
        self.assertProblems(text, f"{c}.customers: 'customers' is not <table>.<column>",
                            f"{c}.customers.phone: 'secret' is not a class (personal, "
                            "customer-linked, internal; master spec 11.2)",
                            f"{c}.public.customers.city: schema public is never written")
        self.assertNotIn("sales.customers.region", text)      # another schema's table

    def test_classification_keyed_with_its_database(self):
        self.edit_yaml(f"{self.DOMAIN}/data/classification.yaml",
                       lambda d: d["columns"].update({"shop.customers.email": "personal"}))
        self.assertIn("domains/fixture-shop/data/classification.yaml: columns.shop.customers."
                      "email: keyed with its database shop: a domain keys <table>.<column> "
                      "(<schema>.<table>.<column> outside public), the scenario's copy adds "
                      "the database (master spec 6.1)", self.domain_problems())

    def test_scenario_copy_keeps_the_database(self):
        self.edit_yaml("data/classification.yaml", lambda d: d["columns"].update(
            {"shop.sales.customers.region": "internal", "customers.city": "internal"}))
        with self.assertRaises(model.IncompleteScenario) as cm:
            self.load()
        text = "\n".join(cm.exception.missing)
        self.assertIn("data/classification.yaml: columns.customers.city: 'customers.city' is "
                      "not <database>.<table>.<column>", text)
        self.assertNotIn("shop.sales.customers.region", text)

    def test_register(self):
        self.edit_yaml(f"{self.DOMAIN}/data/register.yaml", lambda d: d["activities"].extend([
            {**d["activities"][0], "id": "fixture-shop-again", "tables": ["customers", "nope"]},
            {**d["activities"][0], "id": "fixture-shop-again",
             "retention": {"period": "1 day", "then": "kept"}}]))
        schema = self.scenario / self.DOMAIN / "data" / "schema.sql"
        schema.write_text(schema.read_text() + "CREATE TABLE IF NOT EXISTS public.notes "
                          "(id integer);\nCREATE TABLE notes_2026 PARTITION OF notes "
                          "FOR VALUES IN (1);\n")
        text = self.domain_problems()
        r = "domains/fixture-shop/data/register.yaml"
        self.assertProblems(text, f"{r}: activities: table notes is in no activity (every "
                            "table belongs to exactly one, D334)",
                            f"{r}: activities: table customers is in 3 activities "
                            "(fixture-shop-customers, fixture-shop-again, fixture-shop-again)",
                            f"{r}: activities[fixture-shop-again].id: fixture-shop-again twice",
                            f"{r}: activities[fixture-shop-again].tables: 'nope' is not a table",
                            f"{r}: activities[fixture-shop-again].retention.then: 'kept' is "
                            "not erased or anonymised")
        self.assertNotIn("notes_2026", text)

    def test_register_and_variants_required(self):
        shutil.rmtree(self.scenario / self.DOMAIN / "variants")
        text = self.domain_problems(lambda d: d.pop("register"))
        self.assertProblems(text, f"{self.L}: register: missing",
                            "domains/fixture-shop/variants/: missing folder (a domain has at "
                            "least one variant")

    def test_variant(self):
        self.edit_yaml(f"{self.DOMAIN}/variants/small.yaml", lambda d: d.update(
            tags=["homebrewed", "industrial", "planetary"], purposes=["elsewhere"],
            parts=["fixture-nothing"],
            scale={"population": {}, "history": {"days": [1]}, "size": {"x": 1}}))
        (self.scenario / self.DOMAIN / "variants" / "big").mkdir()
        text = self.domain_problems()
        v = "domains/fixture-shop/variants/small.yaml"
        self.assertProblems(text, f"{v}: tags: 'planetary' is not a tag of the vocabulary "
                            "(maturity homebrewed, managed, industrial; reach local, regional, "
                            "national, global; traits regulated, multi-site, 24/7, seasonal; "
                            "D263)",
                            f"{v}: tags: 2 maturity tags (homebrewed, industrial): a setup has "
                            "at most one",
                            f"{v}: purposes: 'elsewhere' is not among {self.L}'s purposes",
                            f"{v}: parts: 'fixture-nothing' is not a domain of the catalogue",
                            f"{v}: scale.population: empty",
                            f"{v}: scale.history: not a non-empty map of name -> number or text",
                            f"{v}: scale.size: not a scale axis",
                            f"{v}: scale.throughput: missing",
                            "domains/fixture-shop/variants/big/: no manifest big.yaml beside it")

    def make_part(self, name="fixture-lab", **keys):
        """A part of fixture-shop beside it, copied from it."""
        catalog = self.scenario / "catalog" / "domains"
        part = catalog / name
        shutil.copytree(catalog / "fixture-shop", part)
        self.edit_yaml(f"catalog/domains/{name}/domain.yaml", lambda d: d.update(
            id=name, requires=["fixture-shop"], **keys))
        self.edit_yaml(f"catalog/domains/{name}/variants/small.yaml",
                       lambda d: [d.pop(k) for k in ("parts", "tags")])
        self.edit_yaml(f"{self.DOMAIN}/variants/small.yaml", lambda d: d["parts"].append(name))
        return part

    def part_problems(self, name="fixture-lab"):
        return "\n".join(model.check_domain_dir(self.scenario / "catalog" / "domains" / name))

    def test_part(self):
        part = self.make_part(lands_with="fixture-shop", derive={"after": ["fixture-shop"]})
        (part / "data" / "derive.sql").write_text("SELECT 1;\n")
        self.assertEqual(self.part_problems(), "")
        self.assertEqual(self.domain_problems(), "")

    def test_part_without_its_core(self):
        self.make_part()
        self.edit_yaml("catalog/domains/fixture-lab/domain.yaml",
                       lambda d: d.update(requires=["fixture-core"], lands_with="fixture-shop"))
        text = self.part_problems()
        p = "domains/fixture-lab/domain.yaml"
        self.assertProblems(text, f"{p}: requires: fixture-core: no domain fixture-core beside "
                            "it (domains/fixture-core/domain.yaml): a part is taken only with "
                            "its core",
                            f"{p}: lands_with: 'fixture-shop' is not its core fixture-core")

    def test_part_keys_and_one_level(self):
        self.make_part()
        self.make_part("fixture-imaging", databases=["pacs", "Bad"], derive={"after": []})
        self.edit_yaml("catalog/domains/fixture-imaging/domain.yaml",
                       lambda d: d.update(requires=["fixture-lab"]))
        text = self.part_problems("fixture-imaging")
        p = "domains/fixture-imaging/domain.yaml"
        self.assertProblems(text, f"{p}: requires: fixture-lab is itself a part (requires "
                            "['fixture-shop']): a part requires a core, one level only",
                            f"{p}: databases: ['pacs', 'Bad'] is not a list of unique database",
                            f"{p}: schema: absent with databases",
                            "domains/fixture-imaging/data/pacs/schema.sql: missing file",
                            f"{p}: derive: {{'after': []}} is not {{after: [<domain>, ...]}}",
                            "domains/fixture-imaging/data/derive.sql: missing file")
        text = self.domain_problems(lambda d: d.update(lands_with="fixture-shop"))
        self.assertIn(f"{self.L}: lands_with: a part's key, but fixture-shop requires no core",
                      text)

    def test_part_manifest(self):
        self.make_part()
        self.edit_yaml("catalog/domains/fixture-lab/variants/small.yaml",
                       lambda d: d.update(tags=["local"]))
        self.edit_yaml(f"{self.DOMAIN}/variants/small.yaml", lambda d: d.update(parts=[]))
        text = self.part_problems()
        v = "domains/fixture-lab/variants/small.yaml"
        self.assertProblems(text, f"{v}: tags: a part's manifest holds scale and purposes only",
                            f"{v}: fixture-shop's variant small does not name fixture-lab")

    def test_policy_with_governance(self):
        (self.scenario / self.DOMAIN / "docs" / "policy.md").write_text("# Policy\n")
        text = self.domain_problems(lambda d: d.update(policy="docs/policy.md"))
        self.assertIn(f"{self.L}: policy: without governance: a domain's default policy comes "
                      "with its governance fragment, both or neither", text)


class TestGovernanceRefusals(V04CopyTest):
    """governance: (master spec 6.1, 6.9, 11.3, 11.4; W1 item 1; D223)."""

    P = "scenario.yaml: governance.classes"

    def test_files(self):
        (self.scenario / "data" / "classification.yaml").unlink()
        self.governance(lambda g: g.update(policy="player/policy.md"))
        self.assertRefused("player/policy.md: missing file (scenario.yaml governance.policy)",
                           "data/classification.yaml: missing file (scenario.yaml "
                           "governance.classification)")

    def test_classes_closed_list(self):
        self.classes(lambda c: c.update(secret={"locations": "any"}))
        self.assertRefused(f"{self.P}.secret: secret is not a class (personal, customer-linked, "
                           "internal; master spec 11.2)")

    def test_every_class_used_has_rules(self):
        self.classes(lambda c: (c.pop("customer-linked"), c.pop("internal")))
        missing = self.assertRefused("scenario.yaml: governance.classes: no entry for class "
                                     "customer-linked, which data/classification.yaml uses "
                                     "(master spec 6.1)")
        self.assertNotIn("class internal", "\n".join(missing))

    def test_classification_file(self):
        self.edit_yaml("data/classification.yaml", lambda d: d["columns"].update(
            {"shop.orders": "internal", "shop.orders.placed_at": "public"}))
        self.assertRefused("data/classification.yaml: columns.shop.orders: 'shop.orders' is not "
                           "<database>.<table>.<column>",
                           "data/classification.yaml: columns.shop.orders.placed_at: 'public' is "
                           "not a class")

    def test_any_takes_no_readers_or_outbound(self):
        self.classes(lambda c: c["internal"].update(readers=["shop_app"], outbound=[
            {"to": "x", "outbox": "db/shop/mail_outbox", "fields": ["a"]}]))
        self.assertRefused(f"{self.P}.internal.readers: refused with locations: any",
                           f"{self.P}.internal.outbound: refused with locations: any")

    def test_readers_required_unless_any(self):
        self.classes(lambda c: c["customer-linked"].pop("readers"))
        self.assertRefused(f"{self.P}.customer-linked.readers: missing (required unless "
                           "locations is any; may be [])")

    def test_readers_may_be_empty(self):
        self.classes(lambda c: c["customer-linked"].update(readers=[]))
        self.load()

    def test_locations(self):
        cases = {"everywhere": "'everywhere' is not a non-empty list of locations "
                               "<node>/<database> or the word any",
                 ("bi/shop",): "bi/shop: bi is not a database node (its role is transformer)",
                 ("reporting/shop",): "reporting/shop: shop is not a database node reporting's "
                                      "data file (data/reporting.sql) creates"}
        for value, message in cases.items():
            with self.subTest(value=value):
                self.setUp()
                self.classes(lambda c: c["personal"].update(
                    locations=list(value) if isinstance(value, tuple) else value))
                self.assertRefused(f"{self.P}.personal.locations: {message}")
        self.setUp()
        self.classes(lambda c: c["personal"].update(locations=[]))
        self.assertRefused(f"{self.P}.personal.locations: empty")

    def test_readers(self):
        self.classes(lambda c: c["personal"].update(readers=["shop_app", "gm_check", "nobody"]))
        self.assertRefused(f"{self.P}.personal.readers: gm_check is one of the game's own "
                           "roles, never a reader",
                           f"{self.P}.personal.readers: nobody is not a role a data file of the "
                           "scenario creates (CREATE ROLE nobody)")

    def test_reader_from_another_data_file(self):
        self.classes(lambda c: c["personal"]["readers"].append("bi_etl"))
        self.load()

    def test_outbound(self):
        def change(c):
            flow = c["personal"]["outbound"][0]
            c["personal"]["outbound"] = [
                flow, dict(flow), dict(flow, to="Mail_Provider"),
                dict(flow, to="a", outbox="db/shop"), dict(flow, to="b", outbox="db/nope/t"),
                dict(flow, to="c", fields=[])]
        self.classes(change)
        self.assertRefused(f"{self.P}.personal.outbound[mail-provider].to: mail-provider "
                           "receives the class more than once",
                           f"{self.P}.personal.outbound[Mail_Provider].to: 'Mail_Provider' is "
                           "not a receiver's label",
                           f"{self.P}.personal.outbound[a].outbox: 'db/shop' is not "
                           "<node>/<database>/<table>",
                           f"{self.P}.personal.outbound[b].outbox: db/nope: nope is not a "
                           "database node db's data file",
                           "governance.classes.personal.outbound[5].fields: empty")

    def test_separation(self):
        self.classes(lambda c: c["personal"].update(separation="database"))
        self.assertRefused(f"{self.P}.personal.separation: 'database' is not instance")
        self.setUp()
        self.classes(lambda c: c["personal"].update(separation="instance"))
        self.load()

    def test_separation_refused_with_any(self):
        self.classes(lambda c: c["internal"].update(separation="instance"))
        self.assertRefused(f"{self.P}.internal.separation: refused with locations: any (the "
                           "class is not restricted)")

    def test_policy_mapped_to_the_bastion(self):
        self.scenario_yaml(lambda d: self.node(d, "bastion")["seed_files"].pop("data-policy.md"))
        self.assertRefused("scenario.yaml: nodes[bastion].seed_files.data-policy.md: missing (a "
                           "scenario with governance: maps the bastion's data-policy.md to "
                           "governance.policy player/data-policy.md; spec D223)")

    def test_policy_mapped_to_another_file(self):
        self.scenario_yaml(lambda d: self.node(d, "bastion")["seed_files"].update(
            {"data-policy.md": "player/story.md"}))
        self.assertRefused("scenario.yaml: nodes[bastion].seed_files.data-policy.md: "
                           "player/story.md, not governance.policy player/data-policy.md "
                           "(spec D223)")

    def test_no_governance_maps_no_policy(self):
        self.scenario_yaml(lambda d: d.pop("governance"))
        self.assertRefused("scenario.yaml: nodes[bastion].seed_files.data-policy.md: a scenario "
                           "without governance: hands the players no data policy, so its bastion "
                           "maps none (spec D223)")
        self.setUp()
        self.scenario_yaml(lambda d: (d.pop("governance"),
                                      self.node(d, "bastion")["seed_files"].pop("data-policy.md")))
        self.load()


class TestFaultV04Refusals(V04CopyTest):
    """v0.4's fault keys (master spec 6.3; W1 item 3)."""

    L = "faults/fixture-copy-runs/fault.yaml"

    def problems(self, change):
        self.edit_yaml(f"faults/fixture-copy-runs/fault.yaml", change)
        return "\n".join(model.check_fault_dir(self.scenario / "faults" / "fixture-copy-runs",
                                               catalog_root=self.catalog_root))

    def test_purposes(self):
        text = self.problems(lambda d: d["applies_to"].update(purposes=["nope", "Bad"]))
        self.assertProblems(text, f"{self.L}: applies_to.purposes: nope is not a purpose (no "
                            "purposes/nope/purpose.yaml in the catalog)",
                            f"{self.L}: applies_to.purposes: 'Bad' is not a purpose id")
        self.setUp()
        self.assertIn(f"{self.L}: applies_to.purposes: empty",
                      self.problems(lambda d: d["applies_to"].update(purposes=[])))

    def test_purposes_through_the_scenario(self):
        self.edit_yaml("faults/fixture-copy-runs/fault.yaml",
                       lambda d: d["applies_to"].update(purposes=["nope"]))
        self.assertRefused(f"{self.L}: applies_to.purposes: nope is not a purpose")

    def test_judges(self):
        text = self.problems(lambda d: d["sealed_check"].update(judges="outputs"))
        self.assertIn(f"{self.L}: sealed_check.judges: 'outputs' is not runs or triggers", text)
        self.setUp()
        text = self.problems(lambda d: d["sealed_check"].update(behavioural=True))
        self.assertIn(f"{self.L}: sealed_check.judges: never with behavioural: true", text)
        self.setUp()
        self.assertEqual(self.problems(lambda d: d["sealed_check"].update(judges="triggers")), "")

    def test_state_seed_changes_materials(self):
        """A state fault's seed_changes materials are checked as a seed-file
        fault's (spec D254)."""
        def state(material):
            def change(d):
                d["injection"].update(kind="state", stage="after-data-load",
                                      scripts=["checks/fixed.sh"])
                d["injection"]["seed_changes"][0]["material"] = material
            return change
        text = self.problems(state("inject/rollup.sql.snippet"))
        self.assertIn("faults/fixture-copy-runs/inject/rollup.sql.snippet: missing file", text)
        self.setUp()
        self.assertEqual(self.problems(state("checks/probe.md")), "")
        self.setUp()
        self.assertEqual(self.problems(lambda d: (d["injection"].update(
            kind="state", stage="after-data-load", scripts=["checks/fixed.sh"]),
            d["injection"].pop("seed_changes"))), "")

    def test_needs_unshared_host(self):
        text = self.problems(lambda d: d.update(needs_unshared_host="yes"))
        self.assertIn(f"{self.L}: needs_unshared_host: 'yes' is not a boolean", text)
        self.setUp()
        self.assertEqual(self.problems(lambda d: d.pop("needs_unshared_host")), "")


class TestJudgesAnswerKeyRefusals(V04CopyTest):
    """A sealed check judging runs or triggers in the answer key (master
    spec 6.2, 12; W1 item 2)."""

    KEY = "gm/answer-key.yaml"
    P = "gm/answer-key.yaml: instances[f2].sealed_check"

    def check(self, change, index=1):
        self.edit_yaml(self.KEY, lambda d: change(d["instances"][index]["sealed_check"]))

    def test_judges_and_threshold_required(self):
        self.check(lambda c: (c.pop("judges"), c.pop("threshold")))
        self.assertRefused(f"{self.P}.judges: missing (fault fixture-copy-runs's sealed check "
                           "judges runs)",
                           f"{self.P}.threshold: missing (fault fixture-copy-runs's sealed check "
                           "judges runs: the violations tolerated)")

    def test_judges_equal_to_the_fault(self):
        self.check(lambda c: c.update(judges="triggers"))
        self.assertRefused(f"{self.P}.judges: triggers, but fault fixture-copy-runs's sealed "
                           "check judges runs")

    def test_threshold_a_non_negative_integer(self):
        for value in (-1, 1.5, "0"):
            with self.subTest(threshold=value):
                self.setUp()
                self.check(lambda c: c.update(threshold=value))
                self.assertRefused(f"{self.P}.threshold: {value!r} is not a non-negative integer")
        self.setUp()
        self.check(lambda c: c.update(threshold=3))
        self.load()

    def test_no_window(self):
        self.check(lambda c: c.update(window="30m"))
        self.assertRefused(f"{self.P}.window: fault fixture-copy-runs's sealed check judges runs, "
                           "which takes no window (master spec 6.2)")

    def test_judges_only_for_a_judging_fault(self):
        self.check(lambda c: c.update(judges="runs", threshold=0), index=0)
        self.assertRefused("gm/answer-key.yaml: instances[f1].sealed_check.judges: fault "
                           "fixture-random-page-cost's sealed check judges no runs or triggers",
                           "gm/answer-key.yaml: instances[f1].sealed_check.threshold: fault "
                           "fixture-random-page-cost's sealed check is not behavioural")


class TestSeedOptionalRefusals(V04CopyTest):
    """brick.yaml seed.optional (master spec 6.4; W1 item 4)."""

    LABEL = "bricks/postgres/brick.yaml"

    def test_optional_entries(self):
        text = self.brick_problems_v04(lambda d: d["seed"].update(
            optional=["crontab", "pgbouncer.ini", "builders/"]))
        self.assertIn(f"{self.LABEL}: seed.optional: pgbouncer.ini is not a seed file of the "
                      "brick (seed.files)", text)
        self.assertIn(f"{self.LABEL}: seed.optional: builders/ is a directory entry, optional "
                      "already", text)

    def brick_problems_v04(self, change):
        self.edit_yaml(f"{self.LABEL}", change)
        return "\n".join(model.check_brick_dir(self.scenario / "bricks" / "postgres"))

    def test_optional_file_left_out_and_required_ones_kept(self):
        self.load()                          # db and reporting seed no crontab
        self.scenario_yaml(lambda d: self.node(d, "db")["seed_files"].pop("pg_hba.conf"))
        self.assertRefused("scenario.yaml: nodes[db].seed_files: no entry for the brick's seed "
                           "file pg_hba.conf")

    def test_without_optional_every_file_is_required(self):
        self.edit_yaml(self.LABEL, lambda d: d["seed"].pop("optional"))
        missing = self.assertRefused("scenario.yaml: nodes[db].seed_files: no entry for the "
                                     "brick's seed file crontab")
        self.assertNotIn("nodes[reporting].seed_files: no entry", "\n".join(missing))


class V04SchedulerTest(V04CopyTest):
    """The runner bi's files: a transformer script (master spec 7.1; W1 item
    7)."""

    Q = "nodes/bi/queries.yaml"
    S = "nodes/bi/schedule.yaml"
    J = "nodes/bi/jobs.yaml"

    def queries(self, change):
        self.edit_yaml(self.Q, lambda d: change(d["queries"]))

    def jobs(self, change):
        self.edit_yaml(self.J, lambda d: change(d["jobs"]))


class TestScriptRefusals(V04SchedulerTest):

    def test_script_entry_accepted(self):
        sc = self.load()
        self.assertIn("scripts/", sc.node("bi")["seed_files"])

    def test_script_reference(self):
        cases = {
            "rollup.py:hourly": "queries.sales.rollup.script: 'rollup.py:hourly' is not "
                                "scripts/<file>:<function>",
            "scripts/none.py:hourly": "queries.sales.rollup.script: scripts/none.py:hourly: "
                                      "nodes/bi/scripts/none.py does not exist",
            "scripts/rollup.py:daily": "queries.sales.rollup.script: scripts/rollup.py:daily: "
                                       "nodes/bi/scripts/rollup.py defines no function daily at "
                                       "its top level",
        }
        for ref, message in cases.items():
            with self.subTest(ref=ref):
                self.setUp()
                self.queries(lambda q: q["sales.rollup"].update(script=ref))
                self.assertRefused(f"{self.Q}: {message}")

    def test_script_keys_and_options(self):
        self.queries(lambda q: q["sales.rollup"].update(options=[1], sql="SELECT 1"))
        self.assertRefused(f"{self.Q}: queries.sales.rollup.sql: not a key of a script (script, "
                           "options)",
                           f"{self.Q}: queries.sales.rollup.options: not a map")

    def test_script_needs_the_scripts_folder(self):
        self.scenario_yaml(lambda d: self.node(d, "bi")["seed_files"].pop("scripts/"))
        self.assertRefused(f"{self.Q}: queries.sales.rollup.script: scripts/rollup.py:hourly, "
                           "but the node has no scripts/ seed folder")

    def test_script_file_parses(self):
        (self.scenario / "nodes" / "bi" / "scripts" / "rollup.py").write_text("def hourly(:\n")
        self.assertRefused("nodes/bi/scripts/rollup.py: cannot be parsed as Python")

    def test_no_stream_names_a_script_key(self):
        self.edit_yaml(self.S, lambda d: d.update(streams=[
            {"key": "sales.rollup", "connection": "source", "rate": "1/min"}]))
        self.assertRefused(f"{self.S}: streams[sales.rollup].key: sales.rollup is a script key, "
                           "which runs only as a job (jobs.yaml; master spec 7.1)")

    def test_no_timeline_change_names_a_script_key(self):
        self.edit_yaml(self.S, lambda d: d.update(
            streams=[{"key": "sales.copy", "connection": "target", "rate": "1/min"}],
            timeline=[{"at": "handover-2h", "stream": "sales.copy",
                       "set": {"key": "sales.rollup"}}]))
        self.assertRefused(f"{self.S}: timeline[0].set.key: sales.rollup is a script key, which "
                           "runs only as a job")

    def test_script_job_names_connections(self):
        self.jobs(lambda j: j[1].update(connection="target"))
        self.assertRefused(f"{self.J}: jobs[rollup-daytime].connection: sales.rollup is a script "
                           "key, whose job names connections: instead (master spec 7.1)")
        self.setUp()
        self.jobs(lambda j: j[1].pop("connections"))
        self.assertRefused(f"{self.J}: jobs[rollup-daytime].connections: missing (the job of "
                           "script key sales.rollup names each of the script's connections")

    def test_other_job_names_one_connection(self):
        self.jobs(lambda j: j[0].update(connections={"target": "target"}))
        self.assertRefused(f"{self.J}: jobs[copy-hourly].connections: only a script key's job "
                           "names connections: (sales.copy is not a script key)")
        self.setUp()
        self.jobs(lambda j: j[0].pop("connection"))
        self.assertRefused(f"{self.J}: jobs[copy-hourly].connection: missing (every job but a "
                           "script key's names one connection of the schedule)")

    def test_unknown_key_takes_exactly_one(self):
        self.jobs(lambda j: (j[0].pop("connection"), j[0].update(key="sales.none")))
        self.assertRefused(f"{self.J}: jobs[copy-hourly]: exactly one of connection: and "
                           "connections:")

    def test_connections_names_and_values(self):
        self.jobs(lambda j: j[1].update(connections={"Source": "source", "target": "warehouse"}))
        self.assertRefused(f"{self.J}: jobs[rollup-daytime].connections.Source: 'Source' is not a "
                           "script's connection name ([a-z][a-z0-9_]*)",
                           f"{self.J}: jobs[rollup-daytime].connections.target: warehouse is not "
                           "a connection of the node's schedule.yaml")
        self.setUp()
        self.jobs(lambda j: j[1].update(connections={}))
        self.assertRefused(f"{self.J}: jobs[rollup-daytime].connections: empty")

    def test_v03_producer_jobs_still_load(self):
        model.load_scenario(FIXTURE_V03)


class TestCrontabRefusals(V04CopyTest):
    """postgres 0.4.0's optional crontab and crontab_roles (master spec 6.1,
    7.2; W1 items 0, 1 and 8)."""

    C = "nodes/reporting/crontab"
    P = "scenario.yaml: nodes[reporting].crontab_roles"

    def roles(self, value):
        self.scenario_yaml(lambda d: self.node(d, "reporting").update(crontab_roles=value))

    def crontab(self, *lines):
        (self.scenario / self.C).write_text("PGPASSFILE=/run/gm-cron/pgpass\n"
                                            + "".join(line + "\n" for line in lines))

    def test_roles_required_with_a_crontab(self):
        self.scenario_yaml(lambda d: self.node(d, "reporting").pop("crontab_roles"))
        self.assertRefused(f"{self.P}: missing (the node seeds a crontab")

    def test_roles_refused_without_a_crontab(self):
        self.scenario_yaml(lambda d: self.node(d, "db").update(crontab_roles=[]))
        self.assertRefused("scenario.yaml: nodes[db].crontab_roles: the node seeds no crontab (no "
                           "crontab in its seed_files), so it names no crontab role")

    def test_roles_may_be_empty(self):
        self.roles([])
        self.load()

    def test_roles(self):
        self.roles(["bi_etl", "bi_etl", "Bad-Role", "postgres", "shop_app"])
        self.assertRefused(f"{self.P}: bi_etl listed more than once",
                           f"{self.P}: 'Bad-Role' is not a role name",
                           f"{self.P}: postgres is reserved",
                           f"{self.P}: shop_app is not a role node reporting's own data file "
                           "creates (its data file (data/reporting.sql); CREATE ROLE shop_app)")

    def test_entries_in_the_cron_subset(self):
        self.crontab("# a comment", "", "@reboot psql -c 'SELECT 1'", "0 25 * * * psql",
                     "0 1 1 * * psql", "*/5 * * *")
        self.assertRefused(f"{self.C}: line 4: @reboot: no @ form in a crontab",
                           f"{self.C}: line 5: '0 25 * * *': hour 25 is not *",
                           f"{self.C}: line 6: '0 1 1 * *': day of month and month are *",
                           f"{self.C}: line 7: not a crontab entry (five time fields, then the "
                           "command)")

    def test_widened_entries_accepted(self):
        self.crontab("*/15 8-20 * * * psql -c 'SELECT 1'", "0 3 * * 0 psql -c 'SELECT 2'",
                     "SHELL=/bin/sh")
        self.load()

    def test_crontab_fault_on_a_node_seeding_one(self):
        self.edit_yaml("faults/fixture-random-page-cost/fault.yaml", lambda d: d["injection"][
            "seed_changes"][0].update(file="crontab"))
        self.assertRefused("scenario.yaml: fault_instances[f1]: fault fixture-random-page-cost "
                           "changes crontab, which node db does not seed (an optional seed file "
                           "of brick postgres")
        self.setUp()
        self.edit_yaml("faults/fixture-random-page-cost/fault.yaml", lambda d: d["injection"][
            "seed_changes"][0].update(file="crontab"))
        self.scenario_yaml(lambda d: d["fault_instances"][0].update(node="reporting"))
        self.load()


class TestDataSeedChange(V04CopyTest):
    """A seed change naming `data`, the target node's data.file (master spec
    6.3, spec D226)."""

    def data_change(self):
        self.edit_yaml("faults/fixture-random-page-cost/fault.yaml", lambda d: d["injection"][
            "seed_changes"][0].update(file="data"))

    def test_data_on_a_node_with_a_data_file(self):
        self.data_change()
        self.load()
        self.setUp()
        self.data_change()
        self.scenario_yaml(lambda d: d["fault_instances"][0].update(node="reporting"))
        self.load()

    def test_data_refused_on_a_node_without_one(self):
        self.data_change()
        self.scenario_yaml(lambda d: self.node(d, "db").pop("data"))
        missing = self.assertRefused(
            "scenario.yaml: fault_instances[f1]: fault fixture-random-page-cost changes data, "
            "the node's data file, but node db has none (no data.file; v0.4 master spec 6.3, "
            "spec D226)")
        self.assertFalse([m for m in missing if "not a seed file of brick" in m], missing)

    def test_data_is_no_seed_file_name(self):
        self.edit_yaml("faults/fixture-random-page-cost/fault.yaml", lambda d: d["injection"][
            "seed_changes"][0].update(file="data.sql"))
        self.assertRefused("scenario.yaml: fault_instances[f1]: fault fixture-random-page-cost "
                           "changes data.sql, not a seed file of brick postgres")


class TestPgCronRefusals(V04CopyTest):
    """A data file creating pg_cron (master spec 7.2; W1 item 0)."""

    CONF = "nodes/reporting/postgresql.conf"

    def conf(self, old, new):
        path = self.scenario / self.CONF
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new))

    def test_preload_required(self):
        self.conf("shared_preload_libraries = 'pg_cron'",
                  "shared_preload_libraries = 'pg_stat_statements'")
        self.assertRefused("data/reporting.sql: creates the extension pg_cron, but node "
                           "reporting's seed postgresql.conf (nodes/reporting/postgresql.conf) "
                           "does not preload it (shared_preload_libraries; master spec 7.2)")

    def test_last_assignment_counts(self):
        self.conf("cron.timezone", "shared_preload_libraries = ''\ncron.timezone")
        self.assertRefused("does not preload it")
        self.setUp()
        self.conf("shared_preload_libraries = 'pg_cron'",
                  "#shared_preload_libraries = 'pg_cron'\n"
                  "shared_preload_libraries = 'pg_stat_statements, pg_cron'")
        self.load()

    def test_database_name(self):
        self.conf("cron.database_name = 'reporting'", "cron.database_name = 'shop'")
        self.assertRefused(f"{self.CONF}: cron.database_name: shop is not a database node "
                           "reporting's data file (data/reporting.sql) creates (master spec 7.2)")
        self.setUp()
        self.conf("cron.database_name = 'reporting'", "")
        self.assertRefused(f"{self.CONF}: cron.database_name: missing (node reporting's data "
                           "file creates pg_cron")

    def test_preload_without_the_extension_loads(self):
        path = self.scenario / "data" / "reporting.sql"
        path.write_text(path.read_text().replace("CREATE EXTENSION pg_cron;", "-- no pg_cron"))
        self.load()


class TestPurposeCadence(V04CopyTest):
    """A purpose job's cadence in W1 item 0's subset (spec D219)."""

    def test_widened_cadence_accepted(self):
        self.assertEqual(self.purpose_problems(), "")
        self.assertIn("*/15 8-20", (self.scenario / self.PURPOSE / "purpose.yaml").read_text())

    def test_cadence_outside_the_subset(self):
        text = self.purpose_problems(lambda d: d["jobs"][1].update(cadence="*/15 20-8 * * *"))
        self.assertIn("purposes/fixture-sales-copy/purpose.yaml: jobs[rollup-daytime].cadence: "
                      "'*/15 20-8 * * *': hour 20-8 is not *", text)


# --- v0.4 chunk 13: the campaign topology (capture W3-b) ----------------------

FIXTURE_CAMPAIGN = FIXTURES / "fixture-campaign"


class TestCampaignFixture(ScenarioCopyTest):
    """fixture-campaign (build plan chunk 13, capture W3-b of
    specs/versions/v0.4/wave-log.md): master spec 16.1's topology with the
    four purposes, the shop domain, governance, two instances each seeding
    a crontab (reporting preloading pg_cron, nothing scheduled) and one
    harmless instance f0. It loads against the repository's catalog, its
    scheduler files are the purposes' and the domain's fragments unchanged,
    and it fits and renders on the fake engine on armenelos alone and on
    armenelos and the VPS declared shared, reporting on the manager."""

    NODES = ["bastion", "db", "pooler", "producer", "consumer", "reporting", "bi", "crm",
             "gateway", "prometheus", "exporter", "grafana"]
    VPS = "vps-5718ad52"

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-campaign"
        shutil.copytree(FIXTURE_CAMPAIGN, self.scenario)

    def test_fixture_loads(self):
        sc = model.load_scenario(FIXTURE_CAMPAIGN)
        self.assertEqual(sc.id, "fixture-campaign")
        self.assertEqual([n["name"] for n in sc.nodes], self.NODES)
        self.assertEqual({n: (b.id, b.version) for n, b in sc.bricks.items()}, {
            "bastion": ("bastion", "0.11.1"), "db": ("postgres", "0.9.0"),
            "pooler": ("pgbouncer", "0.1.3"), "producer": ("scheduler", "0.6.1"),
            "consumer": ("scheduler", "0.6.1"), "reporting": ("postgres", "0.9.0"),
            "bi": ("scheduler", "0.6.1"), "crm": ("scheduler", "0.6.1"),
            "gateway": ("scheduler", "0.6.1"), "prometheus": ("prometheus", "0.2.4"),
            "exporter": ("postgres-exporter", "0.4.0"), "grafana": ("grafana", "0.5.0")})
        self.assertTrue(all(b.source == "catalog" for b in sc.bricks.values()))
        self.assertEqual({n["name"]: n["role"] for n in sc.nodes
                          if n["brick"]["id"] == "scheduler"},
                         {"producer": "producer", "consumer": "consumer", "bi": "transformer",
                          "crm": "transformer", "gateway": "producer"})
        self.assertEqual(sc.data["domain"], "shop")
        self.assertEqual([p["id"] for p in sc.data["purposes"]],
                         ["shop-sales-reporting", "shop-winback-leads", "shop-customer-mailing",
                          "shop-export-declarations"])
        self.assertEqual(sc.data["purposes"][0]["parts"],
                         {"source": "db/shop", "target": "reporting/reporting", "runner": "bi",
                          "consumer": "consumer"})
        self.assertEqual(sc.data["purposes"][3]["parts"]["receiver"], "gateway")
        self.assertEqual(sc.data["governance"]["classes"]["personal"]["locations"], ["db/shop"])
        self.assertEqual(sc.data["aging"], {"minimum": "8h", "handover_at": "14:00"})
        self.assertEqual(sc.node("db")["crontab_roles"], ["shop_refresh"])
        self.assertEqual(sc.node("reporting")["crontab_roles"], ["bi_etl"])
        self.assertEqual(sc.node("reporting")["resources"]["limits"]["memory"], "640M")
        self.assertEqual(sc.node("reporting")["resources"]["reservations"]["memory"], "256M")
        self.assertEqual(sc.node("bastion")["seed_files"]["data-policy.md"],
                         "player/data-policy.md")
        self.assertEqual([(i["id"], i["fault"]["id"], i["node"])
                          for i in sc.data["fault_instances"]],
                         [("f0", "fixture-random-page-cost", "db")])
        placement = sc.data["designed_for"]["placement"]
        self.assertEqual(sorted(n for n, h in placement.items() if h == "host-2"),
                         ["bi", "gateway"])
        self.assertEqual(placement["reporting"], "host-1")

    def test_scheduler_files_are_the_fragments_unchanged(self):
        def load(path):
            return yaml.safe_load(path.read_text())
        nodes = FIXTURE_CAMPAIGN / "nodes"
        domain = REPO_ROOT / "domains" / "shop" / "producers" / "producer"
        purposes = REPO_ROOT / "purposes"
        p1 = purposes / "shop-sales-reporting" / "material"
        p5 = purposes / "shop-export-declarations" / "material"
        for node, source in [("producer", domain), ("consumer", p1 / "consumer"),
                             ("bi", p1 / "runner"), ("gateway", p5 / "receiver")]:
            with self.subTest(node=node):
                self.assertEqual(load(nodes / node / "schedule.yaml"),
                                 {"intensity": 1.0, **load(source / "schedule.yaml")})
                self.assertEqual(load(nodes / node / "queries.yaml"),
                                 load(source / "queries.yaml"))
                if (source / "jobs.yaml").exists():
                    self.assertEqual(load(nodes / node / "jobs.yaml"), load(source / "jobs.yaml"))
                else:
                    self.assertEqual(load(nodes / node / "jobs.yaml"), {"jobs": []})
        crm = [purposes / p / "material" / "runner" for p in
               ("shop-winback-leads", "shop-customer-mailing", "shop-export-declarations")]
        queries, jobs, connections = {}, [], {}
        for runner in crm:
            queries.update(load(runner / "queries.yaml")["queries"])
            jobs += load(runner / "jobs.yaml")["jobs"]
            connections.update(load(runner / "schedule.yaml")["connections"])
        self.assertEqual(load(nodes / "crm" / "queries.yaml"), {"queries": queries})
        self.assertEqual(load(nodes / "crm" / "jobs.yaml"), {"jobs": jobs})
        self.assertEqual(load(nodes / "crm" / "schedule.yaml"),
                         {"intensity": 1.0, "connections": connections, "streams": []})
        self.assertEqual((nodes / "bi" / "scripts" / "rollup.py").read_bytes(),
                         (p1 / "runner" / "scripts" / "rollup.py").read_bytes())

    def test_data_files_are_the_domains_and_the_purposes(self):
        data = FIXTURE_CAMPAIGN / "data"
        shop = REPO_ROOT / "domains" / "shop" / "data"
        self.assertEqual((data / "db.sql").read_text(),
                         (shop / "schema.sql").read_text() + (shop / "load.sql").read_text())
        # the scenario's copy adds the database to the domain's keys (v0.5 W1 item 7)
        copy = yaml.safe_load((data / "classification.yaml").read_text())["columns"]
        domain = yaml.safe_load((shop / "classification.yaml").read_text())["columns"]
        self.assertEqual(copy, {f"shop.{key}": cls for key, cls in domain.items()})
        target = (REPO_ROOT / "purposes" / "shop-sales-reporting" / "material" / "target"
                  / "data.sql").read_text()
        reporting = (data / "reporting.sql").read_text()
        self.assertTrue(reporting.startswith(target))
        self.assertIn("\n\\connect reporting\nCREATE EXTENSION pg_cron;\n", reporting[len(target):])
        self.assertNotIn("cron.schedule", reporting)

    def test_database_seeds(self):
        nodes = FIXTURE_CAMPAIGN / "nodes"
        for node in ("db", "reporting"):
            with self.subTest(node=node):
                hba = (nodes / node / "pg_hba.conf").read_text()
                self.assertIn("host    all         gm_check    samenet     scram-sha-256", hba)
                self.assertIn("host    all         all         0.0.0.0/0   scram-sha-256", hba)
        self.assertEqual([l for l in (nodes / "db" / "crontab").read_text().splitlines()
                          if not l.startswith("#")],
                         ["PGPASSFILE=/run/gm-cron/pgpass",
                          '17 * * * * psql -X -w -h /run/postgresql -U shop_refresh -d shop -c '
                          '"REFRESH MATERIALIZED VIEW popular_products" >> '
                          '/var/log/postgresql/cron/popular-products.log 2>&1'])
        self.assertEqual([l for l in (nodes / "reporting" / "crontab").read_text().splitlines()
                          if not l.startswith("#")], ["PGPASSFILE=/run/gm-cron/pgpass"])
        conf = (nodes / "reporting" / "postgresql.conf").read_text()
        self.assertIn("shared_preload_libraries = 'pg_stat_statements,pg_cron'\n", conf)
        self.assertIn("cron.timezone = '{{customer_timezone}}'\n", conf)

    def handover(self):
        tomorrow = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
        return tomorrow.strftime("%Y-%m-%dT09:00Z")

    def test_fits_and_renders_on_armenelos_alone(self):
        result = fit.fit(self.scenario, "armenelos", cpu="12", memory="4.7G", disk="10G")
        self.assertTrue(result.ok, result.text())
        rendered = render.render(self.scenario, "armenelos", handover=self.handover())
        self.assertIn("shift +5", rendered.text())
        out = self.scenario / "local" / "armenelos" / "rendered"
        files = sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file())
        for name in ("db/crontab", "reporting/crontab", "reporting/postgresql.conf",
                     "bi/jobs.yaml", "crm/jobs.yaml", "gateway/schedule.yaml",
                     "bastion/README.md"):
            self.assertIn(name, files)
        self.assertIn("cron.timezone = 'Etc/GMT-5'",
                      (out / "reporting" / "postgresql.conf").read_text())
        self.assertIn("\n17 * * * * psql", (out / "db" / "crontab").read_text())

    def test_fits_and_renders_on_armenelos_and_the_vps_declared_shared(self):
        from tools.tests.test_render import MANAGER, two_host_engine
        hosts = [f"{MANAGER},manager,cpu=12,memory=4.7G,disk=10G",
                 f"{self.VPS},shared,endpoint=ssh://dbagm-vps,cpu=2,memory=1G,disk=8G"]
        result = fit.fit(self.scenario, "duo", hosts=hosts,
                         mapping=[f"host-1={MANAGER}", f"host-2={self.VPS}"],
                         docker=two_host_engine())
        self.assertTrue(result.ok, result.text())
        impl = localimpl.read_implementation(self.scenario / "local" / "duo")
        placed = {n: node["host"] for n, node in impl["nodes"].items()}
        self.assertEqual(sorted(n for n, h in placed.items() if h == self.VPS), ["bi", "gateway"])
        self.assertEqual(placed["reporting"], MANAGER)
        render.render(self.scenario, "duo", handover=self.handover())
        stack = (self.scenario / "local" / "duo" / "stack.yml").read_text()
        self.assertIn(f"node.hostname == {self.VPS}", stack)



# --- v0.5 (build plan chunk 6; capture W2 item 1 of specs/versions/v0.5/wave-log.md) ---

FIXTURE_V05 = FIXTURES / "fixture-v05-refusals"


class V05CopyTest(RefusalAsserts, ScenarioCopyTest):
    """Each test works on a fresh copy of fixture-v05-refusals: db choosing
    monitoring with a vault on cold storage's hostname, its standby, the
    exporter on db, the producer's SQL and HTTP connections (a call with the
    weighted choice), the order API lab-api, and the partners' api and
    database nodes (no-access) under three third parties."""

    S = "scenario.yaml"
    SCHEDULE = "nodes/producer/schedule.yaml"
    QUERIES = "nodes/producer/queries.yaml"
    JOBS = "nodes/producer/jobs.yaml"
    LAB = "nodes/lab-api/api.yaml"
    PARTNERS = "nodes/partners-api/api.yaml"

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-v05-refusals"
        shutil.copytree(FIXTURE_V05, self.scenario)

    def scenario_yaml(self, change):
        self.edit_yaml("scenario.yaml", change)

    def on_node(self, name, change):
        self.scenario_yaml(lambda d: change(self.node(d, name)))

    def assertProblems(self, text, *fragments):
        for fragment in fragments:
            self.assertIn(fragment, text)

    def append(self, relpath, text):
        with (self.scenario / relpath).open("a") as f:
            f.write(text)

    def local_fault(self, fid, change):
        """A scenario-local copy of fixture-job-every-minute named fid, changed."""
        src = self.scenario / "faults" / "fixture-job-every-minute"
        shutil.copytree(src, self.scenario / "faults" / fid)
        def edit(d):
            d["id"] = fid
            d["applies_to"]["bricks"] += [{"id": "postgres", "versions": ["0.9.0"]},
                                          {"id": "bastion", "versions": ["0.11.1"]}]
            d["parameters"] = {}
            d["injection"]["seed_changes"] = [{"file": "postgresql.conf",
                                               "change": "random_page_cost = 4.0"}]
            change(d)
        self.edit_yaml(f"faults/{fid}/fault.yaml", edit)

    def instance(self, iid, fid, node):
        """A fault instance iid of local fault fid on node, with its answer-key entry."""
        self.scenario_yaml(lambda d: d["fault_instances"].append(
            {"id": iid, "fault": {"id": fid, "version": "0.1.0"}, "node": node,
             "parameters": {}, "visibility": "hidden"}))
        def key(k):
            entry = dict(k["instances"][0], instance=iid)
            entry["sealed_check"] = dict(entry["sealed_check"],
                                         script=f"faults/{fid}/checks/fixed.sh")
            k["instances"].append(entry)
        self.edit_yaml("gm/answer-key.yaml", key)
        self.scenario_yaml(lambda d: d["difficulty"].update(score=d["difficulty"]["score"] + 1))


class TestV05Fixture(unittest.TestCase):

    def test_fixture_loads(self):
        sc = model.load_scenario(FIXTURE_V05)
        self.assertEqual(sc.id, "fixture-v05-refusals")
        self.assertEqual(len(sc.nodes), 8)            # eight nodes at most (plan, Read first)
        self.assertEqual(sc.node("standby")["standby_of"], "db")
        self.assertEqual(sc.node("db")["options"], ["monitoring"])
        self.assertEqual(sc.bricks["partners-api"].id, "api")

    def test_reserved_names(self):
        self.assertIn("options", model.RESERVED_PARAMETERS)
        self.assertIn("standby_of", model.RESERVED_PARAMETERS)
        self.assertIn("replicator", model.RESERVED_DB_ROLES)
        self.assertIn("http", model.DRIVERS)

    def test_register_diff_true_reads_both_forms(self):
        self.assertEqual(model.register_diff_true({True: ["a"], "entry": "e"}), ["a"])
        self.assertEqual(model.register_diff_true({"true": ["b"]}), ["b"])
        self.assertEqual(model.register_diff_true(yaml.safe_load("true: [c]")), ["c"])
        self.assertEqual(model.register_diff_true(yaml.safe_load("'true': [d]")), ["d"])
        self.assertIsNone(model.register_diff_true({1: "one"}))
        self.assertIsNone(model.register_diff_true("absent"))

    def test_node_creates(self):
        data = yaml.safe_load((FIXTURE_V05 / "scenario.yaml").read_text())
        node = lambda name: next(n for n in data["nodes"] if n["name"] == name)
        created = model.node_creates(FIXTURE_V05, data, node("db"))
        self.assertEqual(created.databases, {"shop"})
        self.assertEqual(created.logins, ["shop_app", "lab_api"])
        self.assertEqual(model.node_creates(FIXTURE_V05, data, "partners-db").roles, {"xlab"})
        self.assertIsNone(model.node_creates(FIXTURE_V05, data, node("standby")))

    def test_a_standby_is_no_location(self):
        data = yaml.safe_load((FIXTURE_V05 / "scenario.yaml").read_text())
        by_name = {n["name"]: n for n in data["nodes"]}
        self.assertIn("standby is a standby (standby_of db): a standby is no location",
                      model._location_problem("standby/shop", by_name, {}))

    def test_monitor_targets(self):
        sc = model.load_scenario(FIXTURE_V05)
        self.assertEqual(model.monitor_targets(sc.node("exporter"), sc.bricks["exporter"],
                                               FIXTURE_V05), ["db"])
        self.assertEqual(model._uri_host("postgresql://monitoring@records:5432/postgres"),
                         "records")


class TestOptionRefusals(V05CopyTest):
    """options:, no-access and a fault's option (master spec 6.2, 6.4, 7.1, 15)."""

    def test_options_against_the_brick(self):
        self.on_node("db", lambda n: n.update(options=[]))
        self.on_node("exporter", lambda n: n.update(options=["monitoring"]))
        self.assertRefused(f"{self.S}: nodes[db].options: [] is not a non-empty list",
                           f"{self.S}: nodes[exporter].options: monitoring is not an option of "
                           "brick postgres-exporter 0.4.0 (it declares none")

    def test_unknown_and_twice(self):
        self.on_node("db", lambda n: n.update(options=["monitoring", "pgcluu", "monitoring"]))
        self.assertRefused(f"{self.S}: nodes[db].options: monitoring listed more than once",
                           f"{self.S}: nodes[db].options: pgcluu is not an option of brick "
                           "postgres 0.9.0 (it declares monitoring")

    def test_standby_build_loads(self):
        """postgres 0.7.0's option standby_build (v1.2 capture §18.1): chosen as
        any option, beside monitoring; the loader adds no rule for it."""
        self.on_node("db", lambda n: n.update(options=["monitoring", "standby_build"]))
        sc = model.load_scenario(self.scenario)
        self.assertEqual(sc.node("db")["options"], ["monitoring", "standby_build"])
        self.assertEqual(model.brick_options(sc.bricks["db"].data), ["monitoring", "standby_build", "plpgsql"])

    def test_plpgsql_on_engine_19_loads(self):
        """v1.4 capture W1 §1.2: plpgsql runs on engine 19 only; 19 is accepted."""
        self.on_node("db", lambda n: n.update(options=["monitoring", "plpgsql"]))
        sc = model.load_scenario(self.scenario)
        self.assertEqual(sc.bricks["db"].engine, "19")
        self.assertEqual(sc.node("db")["options"], ["monitoring", "plpgsql"])

    def test_plpgsql_refused_on_engine_13(self):
        self.on_node("db", lambda n: (n.update(options=["plpgsql"]),
                                      n["brick"].update(engine="13")))
        self.assertRefused(f"{self.S}: nodes[db].options: plpgsql runs on engine 19 only (master "
                           "spec 5.2), but the node runs engine 13")

    def test_plpgsql_refused_on_a_pair(self):
        self.on_node("db", lambda n: (n.update(options=["plpgsql"]),
                                      n["brick"].update(engine="13", pair="19")))
        self.assertRefused(f"{self.S}: nodes[db].options: plpgsql runs on engine 19 only (master "
                           "spec 5.2), but the node runs the pair image 13-19")

    def test_fault_requiring_plpgsql(self):
        self.local_fault("fx-plpgsql", lambda d: d.update(requires_option="plpgsql"))
        self.instance("f9", "fx-plpgsql", "db")
        self.assertRefused(f"{self.S}: fault_instances[f9].node: fault fx-plpgsql requires "
                           "option plpgsql, which node db does not choose")
        self.on_node("db", lambda n: n.update(options=["monitoring", "plpgsql"]))
        model.load_scenario(self.scenario)

    def test_no_access_only_on_a_brick_declaring_it(self):
        self.on_node("exporter", lambda n: n.update(write_policy="no-access"))
        self.assertRefused(f"{self.S}: nodes[exporter].write_policy: no-access is not supported "
                           "by brick postgres-exporter")

    def test_fault_requiring_an_option(self):
        self.local_fault("fx-lost-grant", lambda d: d.update(requires_option="monitoring"))
        self.instance("f9", "fx-lost-grant", "standby")
        self.assertRefused(f"{self.S}: fault_instances[f9].node: fault fx-lost-grant requires "
                           "option monitoring, which node standby does not choose")

    def test_fault_planting_an_absence_on_a_node_choosing_it(self):
        self.local_fault("fx-gap", lambda d: d.update(option_absent="monitoring"))
        self.instance("f9", "fx-gap", "db")
        self.assertRefused(f"{self.S}: fault_instances[f9].node: fault fx-gap plants the absence "
                           "of option monitoring, which node db chooses")

    def test_fault_naming_an_option_the_brick_lacks(self):
        self.local_fault("fx-other", lambda d: d.update(requires_option="pgcluu"))
        self.instance("f9", "fx-other", "db")
        self.assertRefused("fault fx-other requires option pgcluu, which brick postgres 0.9.0 "
                           "of node db does not declare")

    def test_fault_definition_never_both(self):
        self.local_fault("fx-both", lambda d: d.update(requires_option="monitoring",
                                                       option_absent="monitoring"))
        problems = "\n".join(model.check_fault_dir(self.scenario / "faults" / "fx-both"))
        self.assertIn("option_absent: monitoring is also requires_option", problems)


class TestMonitorRefusals(V05CopyTest):
    """A monitoring node's targets choose monitoring (master spec 7.1 item 3;
    W2 item 1)."""

    E = "nodes/exporter/exporter.conf"

    def target(self, host):
        path = self.scenario / self.E
        path.write_text(path.read_text().replace("DATA_SOURCE_URI=db:", f"DATA_SOURCE_URI={host}:"))

    def test_target_without_the_option(self):
        self.on_node("db", lambda n: n.pop("options"))
        self.assertRefused(f"{self.E}: node exporter (postgres-exporter) monitors db, but node db "
                           "does not choose option monitoring")

    def test_the_gap_a_fault_plants(self):
        self.on_node("db", lambda n: n.pop("options"))
        self.local_fault("fx-gap", lambda d: d.update(option_absent="monitoring"))
        self.instance("f9", "fx-gap", "db")
        self.assertRefused("blind_monitoring: no entry for node exporter on db: fault instance "
                           "f9 (fx-gap)")
        self.edit_yaml("gm/answer-key.yaml", lambda d: d.update(blind_monitoring=[
            {"node": "exporter", "database": "db", "why": "db has no role (f9)"}]))
        self.load()

    def test_a_standby_and_its_primary(self):
        self.target("standby")
        self.on_node("db", lambda n: n.pop("options"))
        self.assertRefused("monitors standby, but node standby does not choose option monitoring",
                           "monitors standby, but node db, the primary of the standby standby it "
                           "monitors, does not choose option monitoring")

    def test_a_monitored_standby(self):
        self.target("standby")
        self.on_node("standby", lambda n: n.update(options=["monitoring"]))
        self.load()

    def test_never_a_third_party(self):
        self.target("partners-db")
        self.assertRefused(f"{self.E}: node exporter (postgres-exporter) monitors partners-db, a "
                           "third party's node")


class TestStandbyRefusals(V05CopyTest):
    """standby_of (master spec 6.2, 7.1; W1 items 2 and 6; spec D350)."""

    P = "scenario.yaml: nodes[standby]"

    def test_primary_a_postgres_node(self):
        self.on_node("standby", lambda n: n.update(standby_of="exporter"))
        self.assertRefused(f"{self.P}.standby_of: exporter runs postgres-exporter, not postgres")

    def test_primary_a_node(self):
        self.on_node("standby", lambda n: n.update(standby_of="records"))
        self.assertRefused(f"{self.P}.standby_of: records is not a node")

    def test_itself(self):
        self.on_node("standby", lambda n: n.update(standby_of="standby"))
        self.assertRefused(f"{self.P}.standby_of: names the node itself")

    def test_no_chain(self):
        def chain(d):
            extra = dict(self.node(d, "standby"), name="standby2", standby_of="standby")
            d["nodes"].append(extra)
            d["designed_for"]["placement"]["standby2"] = "host-1"
        self.scenario_yaml(chain)
        self.assertRefused("nodes[standby2].standby_of: standby is itself a standby (standby_of "
                           "db)")

    def test_only_a_postgres_standby(self):
        self.on_node("exporter", lambda n: n.update(standby_of="db"))
        self.assertRefused("nodes[exporter].standby_of: node exporter runs postgres-exporter: only "
                           "a postgres node is a standby")

    def test_no_data(self):
        self.scenario_yaml(lambda d: self.node(d, "standby").update(data=self.node(d, "db")["data"]))
        self.assertRefused(f"{self.P}.data: a standby has no data: entry")

    def test_the_primarys_replication_line(self):
        path = self.scenario / "nodes/db/pg_hba.conf"
        path.write_text(path.read_text().replace("host    replication replicator", "# gone"))
        self.assertRefused("nodes/db/pg_hba.conf: no line host replication replicator samenet "
                           "scram-sha-256: node db is the primary of standby")


class TestThirdPartyRefusals(V05CopyTest):
    """third_parties: (master spec 6.2, 6.3, 10.2; W1 item 2, W2 items 0 and 1)."""

    P = "scenario.yaml: third_parties"

    def parties(self, change):
        self.scenario_yaml(lambda d: change(d["third_parties"]))

    def test_entries(self):
        def change(t):
            t[0]["hostname"] = "db"
            t[1]["id"] = "owners"
            t[2]["hostname"] = "cold-storage"
            t[2]["role"] = "sideways"
            t[2]["nodes"] = ["nowhere"]
        self.parties(change)
        self.assertRefused(f"{self.P}[northfield-lab].hostname: db is a node's name",
                           f"{self.P}[owners].id: owners is reserved",
                           f"{self.P}[authority].hostname: cold-storage is another third "
                           "party's hostname",
                           f"{self.P}[authority].role: 'sideways' is not one of",
                           f"{self.P}[authority].nodes: nowhere is not a node")

    def test_out_of_reach(self):
        self.on_node("partners-db", lambda n: n.update(write_policy="fixable"))
        self.assertRefused(f"{self.P}[northfield-lab].nodes: node partners-db has write_policy "
                           "fixable, not no-access")

    def test_one_shared_database(self):
        self.parties(lambda t: t[1].update(nodes=["partners-api", "partners-db", "standby"]))
        self.on_node("standby", lambda n: n.update(write_policy="no-access"))
        self.assertRefused(f"{self.P}: 2 postgres nodes (partners-db, standby): every partner "
                           "shares one postgres node")

    def test_not_on_the_bastions_routes(self):
        self.on_node("bastion", lambda n: n.update(parameters={"web_routes": {
            "lab": "partners-api:8000", "vault": "cold-storage:8000"}}))
        self.assertRefused("web_routes.lab: partners-api is a third party's node: no third party "
                           "is on the bastion's routes",
                           "web_routes.vault: cold-storage is a third party's hostname")

    def test_not_in_the_starter_pack(self):
        self.append("player/README.md", "\nThe lab's database is `partners-db`.\n")
        self.assertRefused("player/README.md: names node partners-db, a third party's")

    def test_no_expected_fix(self):
        self.scenario_yaml(lambda d: d["fault_instances"][0].update(node="partners-db"))
        self.local_fault("fx-gap", lambda d: None)
        self.assertRefused("gm/answer-key.yaml: instances[f1]: an expected fix on node "
                           "partners-db, a third party's")

    def test_their_roles_theirs_alone(self):
        self.edit_yaml(self.SCHEDULE, lambda d: d["connections"]["app"].update(role="xlab"))
        self.assertRefused("scenario.yaml: nodes[producer]: names role xlab, a third party's "
                           "(node partners-api's connection)")

    def test_their_database_admits_their_roles_only(self):
        path = self.scenario / "nodes/partners-db/pg_hba.conf"
        text = path.read_text().replace(
            "host    all       all         all         reject",
            "host    partners  shop_app    samenet     scram-sha-256\n"
            "host    all       all         0.0.0.0/0   trust")
        path.write_text(text)
        self.assertRefused(
            "nodes/partners-db/pg_hba.conf: line 11: host partners shop_app samenet "
            "scram-sha-256: a third party's database admits no role but the partners' own (xlab)",
            "nodes/partners-db/pg_hba.conf: line 12: host all all 0.0.0.0/0 trust",
            "nodes/partners-db/pg_hba.conf: its last line is not host all all all reject")

    def test_their_database_admits_no_gm_check_host_line(self):
        path = self.scenario / "nodes/partners-db/pg_hba.conf"
        text = path.read_text().replace(
            "local   all       gm_check                scram-sha-256\n",
            "local   all       gm_check                scram-sha-256\n"
            "host    all       gm_check    samenet     scram-sha-256\n")
        path.write_text(text)
        missing = "\n".join(self.assertRefused(
            "nodes/partners-db/pg_hba.conf: line 9: host all gm_check samenet scram-sha-256: a "
            "third party's database admits gm_check over its own socket only (its local line), "
            "never from the network: no host line names gm_check (spec D383, access model 8)"))
        self.assertNotIn("pg_hba.conf: line 8:", missing)
        self.assertNotIn("line 9: host all gm_check samenet scram-sha-256: a third party's "
                         "database admits no role", missing)

    def test_a_composed_partner_state_needs_their_database(self):
        out = []
        third = model.ThirdParties()
        catalog = self.tmp / "catalog"
        (catalog / "domains/fx/producers/partners/xlab").mkdir(parents=True)
        (catalog / "domains/fx/producers/partners/xlab/data.sql").write_text("SELECT 1;\n")
        model._check_domains_v05({"domains": [{"id": "fx", "at": "db/clinic"}]}, [], third,
                                 None, catalog, out)
        self.assertIn("scenario.yaml: domains[fx]: domains/fx/producers/partners/xlab/data.sql "
                      "plants a partner's state, but no third_parties: entry lists a postgres "
                      "node", "\n".join(out))

    def test_a_left_out_partner_state_needs_no_database(self):
        """Chunk 29's (b): composition.yaml's left_out names the folder."""
        out = []
        catalog = self.tmp / "catalog"
        (catalog / "domains/fx/producers/partners/xlab").mkdir(parents=True)
        (catalog / "domains/fx/producers/partners/xlab/data.sql").write_text("SELECT 1;\n")
        sdir = self.tmp / "composed"
        sdir.mkdir()
        (sdir / "composition.yaml").write_text(
            "left_out:\n  - {domain: fx, producer: partners/xlab, reason: no partner nodes}\n")
        model._check_domains_v05({"domains": [{"id": "fx", "at": "db/clinic"}]}, [],
                                 model.ThirdParties(), sdir, catalog, out)
        self.assertEqual(out, [])
        (sdir / "composition.yaml").write_text(
            "left_out:\n  - {domain: fx, producer: partners/ylab, reason: another}\n")
        model._check_domains_v05({"domains": [{"id": "fx", "at": "db/clinic"}]}, [],
                                 model.ThirdParties(), sdir, catalog, out)
        self.assertIn("domains/fx/producers/partners/xlab/data.sql plants a partner's state",
                      "\n".join(out))


class TestHttpRefusals(V05CopyTest):
    """HTTP connections, calls and the weighted choice (master spec 6.8, 7.2;
    W1 item 3, W1-y, W2 item 1; spec D354, D358)."""

    def connection(self, name, **change):
        self.edit_yaml(self.SCHEDULE, lambda d: d["connections"][name].update(change))

    def test_connection(self):
        self.connection("lab-api", target="lab-api:9000", credential="public", timeout="61s",
                        pool={"size": 2}, role="shop_app", verify=True)
        self.connection("xlab", target="vault:8000", credential="Bad-Name")
        c = f"{self.SCHEDULE}: connections"
        self.assertRefused(f"{c}.lab-api.target: lab-api:9000: lab-api is an api node or an "
                           "alias, which answers on port 8000",
                           f"{c}.lab-api.credential: public is never a credential's name",
                           f"{c}.lab-api.timeout: '61s' is not <n>s, 1s to 60s",
                           f"{c}.lab-api.pool: {{'size': 2}} is not a positive integer",
                           f"{c}.lab-api.role: an http connection has no role",
                           f"{c}.lab-api.verify: not a key of an http connection",
                           f"{c}.xlab.target: vault:8000: vault is neither a node of the "
                           "topology nor an alias",
                           f"{c}.xlab.credential: 'Bad-Name' is not a credential name")

    def test_a_partners_alias_on_port_8000(self):
        self.connection("xlab", target="northfield-lab:80")
        self.assertRefused("northfield-lab is an api node or an alias, which answers on port 8000")

    def test_owners_is_an_alias_when_served(self):
        self.connection("xlab", target="owners:8000", credential="xlab_results")
        self.load()

    def test_drivers(self):
        def streams(d):
            d["streams"][0]["connection"] = "lab-api"      # orders.insert, SQL, on HTTP
            d["streams"][1]["connection"] = "app"          # orders.post, a call, on SQL
        self.edit_yaml(self.SCHEDULE, streams)
        self.edit_yaml(self.JOBS, lambda d: d["jobs"].extend([
            {"name": "post", "key": "orders.post", "connection": "app", "at": "5 * * * *"},
            {"name": "ask", "key": "stats.refresh", "connection": "xlab", "at": "5 * * * *"}]))
        self.assertRefused(f"{self.SCHEDULE}: streams[orders.insert]: key orders.insert is not a "
                           "call, but runs on connection lab-api, an http connection",
                           f"{self.SCHEDULE}: streams[orders.post]: key orders.post is a call, "
                           "but runs on connection app, which is not an http connection",
                           f"{self.JOBS}: jobs[post].key: orders.post is a call: a call runs "
                           "only in a stream",
                           f"{self.JOBS}: jobs[ask].connection: xlab is an http connection")

    def test_call(self):
        def queries(d):
            q = d["queries"]
            q["orders.post"]["call"] = "POST /orders/%(customer)s/%(lab)s"
            q["results.ask"] = {"call": "FETCH /results", "params": {}}
            q["a.b"] = {"call": "GET /x%zz#y", "options": {"a": 1}}
        self.edit_yaml(self.QUERIES, queries)
        q = f"{self.QUERIES}: queries"
        self.assertRefused(f"{q}.orders.post.params: no parameter for the path's %(lab)s",
                           f"{q}.results.ask.call: 'FETCH /results' is not \"<METHOD> <path>\"",
                           f"{q}.a.b.call: in the path, a % is %(name)s or a %XX escape, and no #",
                           f"{q}.a.b.options: only with a builder")

    def test_call_with_a_builder(self):
        self.edit_yaml(self.QUERIES, lambda d: d["queries"]["orders.post"].update(
            builder="builders/orders.py:order"))
        self.assertRefused(f"{self.QUERIES}: queries.orders.post.params: with a builder, params "
                           "holds only the path's names, not priority",
                           "builder: builders/orders.py:order, but the node has no builders/ "
                           "seed folder")

    def test_weighted_choice(self):
        self.edit_yaml(self.QUERIES, lambda d: d["queries"]["orders.post"]["params"].update(
            priority={"choice": {"routine": 0, "urgent": 1.5}}, other={"choice": {}}))
        p = f"{self.QUERIES}: queries.orders.post.params"
        self.assertRefused(f"{p}.priority.choice: {{'routine': 0, 'urgent': 1.5}} is not a "
                           "weighted choice: a non-empty map of values to weights, each a whole "
                           "number at least 1",
                           f"{p}.other.choice: {{}} is not a weighted choice")

    def test_replicator_is_reserved(self):
        self.connection("app", role="replicator")
        self.assertRefused(f"{self.SCHEDULE}: connections.app.role: replicator is reserved")

    def test_vault(self):
        self.on_node("db", lambda n: n.update(parameters={"vault_target": "cold-storage:9000",
                                                          "vault_credential": "public"}))
        p = "scenario.yaml: nodes[db].parameters"
        self.assertRefused(f"{p}.vault_target: cold-storage:9000: cold-storage is an api node or "
                           "an alias, which answers on port 8000",
                           f"{p}.vault_credential: public is never a credential's name")

    def test_vault_on_an_unknown_host(self):
        self.on_node("db", lambda n: n.update(parameters={"vault_target": "vault:8000"}))
        self.assertRefused("nodes[db].parameters.vault_target: vault:8000: vault is neither a "
                           "node of the topology nor an alias")


class TestApiNodeRefusals(V05CopyTest):
    """An api node's api.yaml (master spec 6.5, 7.2; W1 item 5, W1-w, W1-z,
    W2 item 1; spec D345)."""

    def test_two_files_per_endpoint(self):
        (self.scenario / "nodes/lab-api/db/orders.py").unlink()
        self.edit_yaml(self.PARTNERS, lambda d: d["endpoints"].update(
            xlab_status={"hosts": ["northfield-lab"]}))
        self.assertRefused(f"{self.LAB}: endpoints.orders: nodes/lab-api/db/orders.py does not "
                           "exist (each endpoint is served by routes/<name>.py and db/<name>.py",
                           f"{self.PARTNERS}: endpoints.xlab_status: "
                           "nodes/partners-api/routes/xlab_status.py does not exist")

    def test_hosts_in_the_players_scope(self):
        self.edit_yaml(self.LAB, lambda d: d["endpoints"]["orders"].update(
            hosts=["lab-api", "lab"]))
        self.assertRefused(f"{self.LAB}: endpoints.orders.hosts: ['lab-api', 'lab']: a node in "
                           "the players' scope answers under its own name only ([lab-api]")

    def test_hosts_on_the_partners_node(self):
        def change(d):
            d["endpoints"]["coldstore_shipments"]["hosts"] = ["partners-api"]
            d["endpoints"]["owners_home"]["hosts"] = ["owners", "practices"]
        self.edit_yaml(self.PARTNERS, change)
        self.assertRefused(f"{self.PARTNERS}: endpoints.coldstore_shipments.hosts: partners-api "
                           "is the partners' node's own name",
                           f"{self.PARTNERS}: no endpoint answers under cold-storage, a third "
                           "party's hostname",
                           f"{self.PARTNERS}: endpoints answer under practices, which no "
                           "third_parties: entry naming nodes declares")

    def test_credentials_and_connections(self):
        def change(d):
            d["endpoints"]["orders"]["credentials"] = ["public"]
            d["connections"]["lab"]["role"] = "replicator"
            d["connections"]["back"] = {"driver": "http", "target": "nowhere:8000", "pool": 1}
            d["extra"] = True
        self.edit_yaml(self.LAB, change)
        self.assertRefused(f"{self.LAB}: endpoints.orders.credentials: public is never a "
                           "credential's name",
                           f"{self.LAB}: connections.lab.role: replicator is reserved",
                           f"{self.LAB}: connections.back.target: nowhere:8000: nowhere is "
                           "neither a node",
                           f"{self.LAB}: extra: not a key of api.yaml")


class TestOwnersAloneLoader(OwnersAloneCase):
    """The loader with no third_parties: entry listing a scheduler or api
    node (spec D421; build plan chunk 31): partners-api and partners-backend,
    composed with a domain's owners' route alone, are the partners' shared
    nodes, partners-api serving exactly owners, both out of the players'
    reach; with an entry listing them, every rule as before."""

    API = "nodes/partners-api/api.yaml"

    def setUp(self):
        super().setUp()
        self.compose()
        self.assertEqual(self.problems(), "")

    def edit_api(self, change):
        path = self.scenario / self.API
        data = model.strict_load(path.read_text())
        change(data)
        path.write_text(yaml.safe_dump(data, sort_keys=False))

    def test_answering_under_another_hostname(self):
        self.edit_api(lambda d: d["endpoints"]["owners_tick"].update(hosts=["owners", "practices"]))
        self.assertIn(f"{self.API}: endpoints answer under practices: the partners' node serving "
                      "the owners alone (no third_parties: entry lists it) answers under owners "
                      "only (spec D421)", self.problems())

    def test_not_answering_under_owners(self):
        self.edit_api(lambda d: d["endpoints"]["owners_tick"].update(hosts=["northfield-lab"]))
        problems = self.problems()
        self.assertIn(f"{self.API}: no endpoint answers under owners: the partners' node serving "
                      "the owners alone (no third_parties: entry lists it) serves exactly owners "
                      "(spec D421)", problems)
        self.assertIn(f"{self.API}: endpoints answer under northfield-lab: the partners' node",
                      problems)

    def test_a_bastion_seed_file_naming_partners_api(self):
        with (self.scenario / "player" / "README.md").open("a") as f:
            f.write("\nThe owners' portal traffic comes from partners-api.\n")
        self.assertIn("player/README.md: names node partners-api, a third party's: the partners' "
                      "nodes are not among the starter pack's nodes", self.problems())

    def test_a_bastion_route_to_partners_api(self):
        self.scenario_yaml(lambda d: self.node(d, "bastion")["parameters"].update(
            web_routes={"owners": "partners-api:8000"}))
        self.assertIn("scenario.yaml: nodes[bastion].parameters.web_routes.owners: partners-api "
                      "is a third party's node", self.problems())

    def test_either_node_missing_or_unfit(self):
        def drop(d):
            d["nodes"] = [n for n in d["nodes"] if n["name"] != "partners-backend"]
            d["designed_for"]["placement"].pop("partners-backend")
        self.scenario_yaml(drop)
        self.scenario_yaml(lambda d: self.node(d, "partners-api").update(
            write_policy="read-only"))
        problems = self.problems()
        self.assertIn("scenario.yaml: nodes: no node partners-backend: the owners' route "
                      "(domains/vet-lab/producers/partners/owners/) goes onto the partners' "
                      "shared nodes partners-backend and partners-api", problems)
        self.assertIn("scenario.yaml: nodes[partners-api]: write_policy read-only, not "
                      "no-access", problems)
        # not the partners' node: in the players' scope, it answers under its own name only
        self.assertIn(f"{self.API}: endpoints.owners_tick.hosts: ['owners']: a node in the "
                      "players' scope answers under its own name only", problems)

    def test_with_an_entry_listing_them_every_rule_as_before(self):
        def list_them(d):
            for entry in d["third_parties"]:
                entry["nodes"] = ["partners-api", "partners-backend", "partners-db"]
        self.scenario_yaml(list_them)
        problems = self.problems()
        for host in ("northfield-lab", "practices"):
            self.assertIn(f"{self.API}: no endpoint answers under {host}, a third party's "
                          "hostname (third_parties:)", problems)
        self.assertNotIn("spec D421", problems)


class BastionV05Test(V05CopyTest):
    """fixture-v05-refusals with what bastion 0.5.0 serves (build plan chunk
    17a; master spec 7.3; spec D363, D365, D433; capture W4 item 1): cold
    storage's read endpoint on the partners' node, and the external lab's
    own customer credential handed over with partners.md."""

    PARTNERS_MD = "player/partners.md"

    def console_endpoint(self):
        self.edit_yaml(self.PARTNERS, lambda d: d["endpoints"].update(
            coldstore_manifests={"hosts": ["cold-storage"]}))
        for folder in ("routes", "db"):
            source = self.scenario / "nodes/partners-api" / folder / "coldstore_shipments.py"
            (source.parent / "coldstore_manifests.py").write_text(
                source.read_text().replace("coldstore_shipments", "coldstore_manifests"))

    def routes(self, routes):
        self.on_node("bastion", lambda n: n["parameters"].update(web_routes=routes))

    def hand_over(self, names=("xlab_customer",), entry="northfield-lab", text=None):
        """names listed by entry, accepted by xlab_results, and partners.md
        mapped on the bastion naming them (or holding `text`)."""
        def listed(d):
            next(t for t in d["third_parties"] if t["id"] == entry)["credentials"] = list(names)
            self.node(d, "bastion")["seed_files"]["partners.md"] = self.PARTNERS_MD
        self.scenario_yaml(listed)
        self.edit_yaml(self.PARTNERS, lambda d: d["endpoints"]["xlab_results"].update(
            credentials=["xlab_results", "xlab_customer"]))
        if text is None:
            text = "".join(f"- key: {{{{credential:{n}}}}}\n" for n in names)
        (self.scenario / self.PARTNERS_MD).write_text("# Partners\n\n" + text)


class TestBastionConsoleRoute(BastionV05Test):
    """The one third party on the bastion's routes: cold storage's console
    (master spec 7.3, spec D363; W4 item 1)."""

    def test_the_console_route_accepted(self):
        self.console_endpoint()
        self.routes({"cold-storage": "cold-storage:8000"})
        self.assertIn("cold-storage", self.load().data["nodes"][0]["parameters"]["web_routes"])

    def test_the_console_on_another_port_refused(self):
        self.console_endpoint()
        self.routes({"cold-storage": "cold-storage:9000"})
        self.assertRefused("nodes[bastion].parameters.web_routes.cold-storage: cold-storage is "
                           "cold storage's hostname, which answers on port 8000")

    def test_cold_storage_without_its_read_endpoint_refused(self):
        self.routes({"cold-storage": "cold-storage:8000"})
        self.assertRefused("web_routes.cold-storage: cold-storage is a third party's hostname "
                           "(an alias on the partners' api node): no third party is on the "
                           "bastion's routes but cold storage's console")

    def test_another_partners_hostname_refused(self):
        self.console_endpoint()
        self.routes({"northfield-lab": "northfield-lab:8000"})
        self.assertRefused("web_routes.northfield-lab: northfield-lab is a third party's "
                           "hostname")

    def test_a_third_partys_node_refused(self):
        self.console_endpoint()
        self.routes({"partners": "partners-api:8000"})
        self.assertRefused("web_routes.partners: partners-api is a third party's node: no third "
                           "party is on the bastion's routes")


class TestHandedOverCredentials(BastionV05Test):
    """third_parties[].credentials, partners.md's placeholders (access model
    3 and 6; spec D365, D433; W4 item 1)."""

    def test_handed_over_accepted(self):
        self.hand_over()
        sc = self.load()
        self.assertEqual(model.handed_over_credentials(sc.data), ["xlab_customer"])
        self.assertEqual(model.partners_placeholders(
            (self.scenario / self.PARTNERS_MD).read_text()), {"xlab_customer": 3})

    def test_a_placeholder_no_entry_lists_refused(self):
        self.hand_over(text="- {{credential:xlab_customer}}\n- {{credential:lab_secret}}\n")
        self.assertRefused("player/partners.md:4: {{credential:lab_secret}} names a credential "
                           "no third_parties: entry lists")

    def test_a_listed_credential_partners_md_does_not_name_refused(self):
        self.hand_over(text="No key here.\n")
        self.assertRefused("third_parties[northfield-lab].credentials: xlab_customer is not "
                           "named in partners.md (player/partners.md) as "
                           "{{credential:xlab_customer}}")

    def test_without_partners_md_refused(self):
        self.hand_over()
        self.on_node("bastion", lambda n: n["seed_files"].pop("partners.md"))
        self.assertRefused("xlab_customer is not named in partners.md (the bastion maps no "
                           "partners.md)")

    def test_one_no_endpoint_under_the_hostname_accepts_refused(self):
        self.hand_over(names=("xlab_customer",), entry="cold-storage")
        self.assertRefused("third_parties[cold-storage].credentials: xlab_customer: no endpoint "
                           "answering under cold-storage accepts it")

    def test_partners_backend_refused(self):
        self.hand_over(names=("partners_backend",))
        self.assertRefused("third_parties[northfield-lab].credentials: partners_backend is the "
                           "partners' back end's own credential")

    def test_a_vault_credential_refused(self):
        self.hand_over(names=("cold_storage",), entry="cold-storage")
        self.assertRefused("third_parties[cold-storage].credentials: cold_storage is node db's "
                           "vault_credential")

    def test_public_and_an_empty_list_refused(self):
        self.hand_over(names=("public",))
        self.assertRefused("third_parties[northfield-lab].credentials: public is never a "
                           "credential's name")
        self.scenario_yaml(lambda d: d["third_parties"][0].update(credentials=[]))
        self.assertRefused("third_parties[northfield-lab].credentials: not a non-empty list")


class TestRegisterDiffRefusals(V05CopyTest):
    """register_diff: (master spec 6.3, 6.8; spec D353)."""

    def diff(self, value, index=0):
        self.edit_yaml("gm/answer-key.yaml",
                       lambda k: k["instances"][index].update(register_diff=value))

    def test_only_on_a_register_fault(self):
        self.diff([{"absent": True}])
        self.assertRefused("gm/answer-key.yaml: instances[f1].register_diff: fault "
                           "fixture-job-every-minute is no register fault")

    def register_fault(self):
        self.local_fault("governance-register-fx", lambda d: d["injection"].update(
            kind="seed-file", seed_changes=[{"file": "data-register.md", "change": "x"}]))
        self.instance("f9", "governance-register-fx", "bastion")

    def test_required_on_a_register_fault(self):
        self.register_fault()
        self.assertRefused("instances[f9].register_diff: missing (fault governance-register-fx "
                           "is a register fault")

    def test_items(self):
        self.register_fault()
        self.diff([{"entry": "core-owners", "field": "shared_with", True: ["a"], "true": ["b"],
                    "handed_out": ["a"]},
                   {"entry": "core-owners", "shown": 1},
                   {"absent": True}], index=2)
        p = "gm/answer-key.yaml: instances[f9].register_diff"
        self.assertRefused(f"{p}[0]: true twice, as YAML's boolean key and as \"true\"",
                           f"{p}[1].field: missing", f"{p}[1].true: missing",
                           f"{p}[1].shown: not a key of a register_diff item",
                           f"{p}[2]: {{absent: true}} is the one item of a register left out")

    def test_the_bare_true_key_is_read(self):
        self.register_fault()
        self.diff([{"entry": "core-owners", "field": "shared_with", True: ["a", "b"],
                    "handed_out": ["a"]}], index=2)
        missing = "\n".join(self.assertRefused("register_diff") if False else
                            model.check_scenario(self.scenario)[1])
        self.assertNotIn("register_diff", missing)



class V05ComposedTest(V05CopyTest):
    """fixture-v05-refusals composed: its catalog's core fx-clinic placed on
    db/clinic, a database db's data file never creates, and its round-trip
    purpose fx-lab-orders run by the producer (made a transformer) on that
    location, calling lab-api and the external lab. The test catalog holds
    the fixture's domains and purposes beside the repository's bricks and
    faults."""

    DOMAIN = "domains/fx-clinic"
    PURPOSE = "purposes/fx-lab-orders"

    def setUp(self):
        super().setUp()
        self.catalog_root = self.tmp / "catalog"
        shutil.copytree(self.scenario / "catalog", self.catalog_root)
        for unit in ("bricks", "faults"):
            (self.catalog_root / unit).symlink_to(REPO_ROOT / unit)
        def compose(d):
            d["domains"] = [{"id": "fx-clinic", "variant": "base", "at": "db/clinic"}]
            d["purposes"] = [{"id": "fx-lab-orders", "parts": {
                "source": "db/clinic", "target": "db/clinic", "runner": "producer",
                "api": "lab-api", "partner": "partners-api"}}]
            producer = self.node(d, "producer")
            producer["role"] = "transformer"
            producer["seed_files"]["scripts/"] = "nodes/producer/scripts/"
        self.scenario_yaml(compose)
        (self.scenario / "composition.yaml").write_text(yaml.safe_dump({
            "domains": [{"id": "fx-clinic", "variant": "base", "at": "db/clinic"}], "keys": {},
            "scale": {"checked": True, "note": "ten owners"}, "order": ["fx-clinic"]}))
        self.edit_yaml(self.QUERIES, lambda d: d["queries"].update({
            "lab.orders.post": {"script": "scripts/orders.py:post"},
            "lab.orders.weekly": {"sql": "SELECT 1"}}))
        self.edit_yaml(self.JOBS, lambda d: d["jobs"].extend([
            {"name": "post-lab-orders", "key": "lab.orders.post", "at": "*/5 * * * *",
             "connections": {"clinic": "app", "api": "lab-api", "partner": "xlab"}},
            {"name": "weekly-orders", "key": "lab.orders.weekly", "connection": "app",
             "at": "30 6 * * 1"}]))
        (self.scenario / "nodes/producer/scripts").mkdir()
        (self.scenario / "nodes/producer/scripts/orders.py").write_text(
            "def post(conns, options, log):\n    return None\n")

    def catalog_yaml(self, relpath, change):
        path = self.catalog_root / relpath
        data = yaml.safe_load(path.read_text())
        change(data)
        path.write_text(yaml.safe_dump(data, sort_keys=False))

    def purpose_problems(self, change=None):
        if change is not None:
            self.catalog_yaml(f"{self.PURPOSE}/purpose.yaml", change)
        return "\n".join(model.check_purpose_dir(self.catalog_root / self.PURPOSE))

    def domain_problems(self):
        return "\n".join(model.check_domain_dir(self.catalog_root / self.DOMAIN))


class TestV05Composed(V05ComposedTest):
    """A location in a database a composed domain creates (W2 item 1; spec D360)."""

    def test_loads(self):
        sc = self.load()
        self.assertEqual(sc.data["purposes"][0]["parts"]["source"], "db/clinic")
        created = model.node_creates(self.scenario, sc.data, "db", self.catalog_root)
        self.assertEqual(created.databases, {"shop", "clinic"})
        self.assertIn("clinic_app", created.logins)
        self.assertEqual(created.sources, ["data/db.sql", "domains/fx-clinic/data/schema.sql",
                                           "domains/fx-clinic/data/load.sql"])
        partners = model.node_creates(self.scenario, sc.data, "partners-db", self.catalog_root)
        self.assertEqual(partners.sources, ["data/partners.sql",
                                            "domains/fx-clinic/producers/partners/xlab/data.sql"])

    def test_without_the_domain_the_location_is_refused(self):
        self.scenario_yaml(lambda d: d.pop("domains"))
        (self.scenario / "composition.yaml").unlink()
        self.assertRefused("scenario.yaml: purposes[fx-lab-orders].parts.source: db/clinic: "
                           "clinic is not a database node db's data file (data/db.sql) creates")

    def test_a_standby_is_no_location(self):
        def change(d):
            d["purposes"][0]["parts"]["target"] = "standby/clinic"
            d["domains"][0]["at"] = "standby/clinic"
        self.scenario_yaml(change)
        self.assertRefused("purposes[fx-lab-orders].parts.target: standby/clinic: standby is a "
                           "standby (standby_of db): a standby is no location",
                           "scenario.yaml: domains[fx-clinic].at: standby/clinic: standby is a "
                           "standby")

    def test_parts(self):
        self.scenario_yaml(lambda d: d["purposes"][0]["parts"].update(
            api="producer", partner="lab-api"))
        p = "scenario.yaml: purposes[fx-lab-orders].parts"
        self.assertRefused(f"{p}.api: producer is not a node of role api",
                           f"{p}.partner: lab-api is not a node a third_parties: entry lists")

    def test_a_receiver_is_a_declared_third_party(self):
        self.catalog_yaml(f"{self.PURPOSE}/purpose.yaml",
                          lambda d: d["parts"].update(receiver="the lab's inbox"))
        self.scenario_yaml(lambda d: d["purposes"][0]["parts"].update(receiver="lab-api"))
        self.assertRefused("purposes[fx-lab-orders].parts.receiver: lab-api is not a node a "
                           "third_parties: entry lists")

    def test_http_credentials_mapped(self):
        def change(d):
            d["jobs"][0]["connections"]["api"] = "other_key"
            d["jobs"][0]["connections"]["partner"] = "public"
        self.catalog_yaml(f"{self.PURPOSE}/purpose.yaml", change)
        p = "scenario.yaml: purposes[fx-lab-orders].parts.runner"
        self.assertRefused(f"{p}: purpose fx-lab-orders's job post-lab-orders maps api to "
                           "other_key, but producer's job post-lab-orders connection api (lab-api) "
                           "calls with interfaces_lab_api",
                           "maps partner to public, but producer's job post-lab-orders connection "
                           "partner (xlab) calls with xlab_results")

    def test_an_http_connection_per_hostname(self):
        """Chunk 33's (c) (spec D438): partner_central, one of the partner
        part's hostnames, checked as partner is against the runner's job."""
        def purpose(d):
            conns = d["jobs"][0]["connections"]
            conns["partner_central"] = conns.pop("partner")
        def runner(conn):
            def change(d):
                conns = next(j for j in d["jobs"] if j["name"] == "post-lab-orders")[
                    "connections"]
                conns.pop("partner", None)
                conns["partner_central"] = conn
            return change
        self.catalog_yaml(f"{self.PURPOSE}/purpose.yaml", purpose)
        self.edit_yaml(self.JOBS, runner("xlab"))
        self.load()
        p = "scenario.yaml: purposes[fx-lab-orders].parts.runner"
        self.edit_yaml(self.JOBS, runner("app"))
        self.assertRefused(f"{p}: producer's job post-lab-orders connection partner_central (app) "
                           "is not an http connection, but purpose fx-lab-orders names "
                           "partner_central for the partner part it reaches")
        self.edit_yaml(self.JOBS, runner("xlab"))
        self.catalog_yaml(f"{self.PURPOSE}/purpose.yaml", lambda d: d["jobs"][0][
            "connections"].update(partner_central="centres_customer"))
        self.assertRefused(f"{p}: purpose fx-lab-orders's job post-lab-orders maps "
                           "partner_central to centres_customer, but producer's job "
                           "post-lab-orders connection partner_central (xlab) calls with "
                           "xlab_results")

    def test_public_for_an_endpoint_with_no_credential(self):
        self.catalog_yaml(f"{self.PURPOSE}/purpose.yaml",
                          lambda d: d["jobs"][0]["connections"].update(partner="public"))
        self.edit_yaml(self.SCHEDULE, lambda d: d["connections"]["xlab"].pop("credential"))
        self.load()

    def test_the_ops_schema(self):
        self.catalog_yaml(f"{self.PURPOSE}/purpose.yaml",
                          lambda d: d["trace"][0].update(table="lab_orders_sent"))
        self.assertRefused("purposes[fx-lab-orders]: trace[0].table lab_orders_sent lies in "
                           "db/clinic, a domain's database: a purpose's own tables there live in "
                           "schema ops")


class TestPurposeV05Refusals(V05ComposedTest):
    """The purpose format's extensions (master spec 6.6, 12.1; formats.md)."""

    L = "purposes/fx-lab-orders/purpose.yaml"

    def test_valid(self):
        self.assertEqual(self.purpose_problems(), "")

    def test_round_trips_and_kind(self):
        self.assertIn(f"{self.L}: round_trips: only on a round-trip purpose (kind pulled)",
                      self.purpose_problems(lambda d: d.update(kind="pulled")))
        self.assertIn(f"{self.L}: round_trips: missing (a round-trip purpose",
                      self.purpose_problems(lambda d: (d.update(kind="round-trip"),
                                                       d.pop("round_trips"))))

    def test_a_round_trip(self):
        def change(d):
            trip = d["round_trips"][0]
            trip.update(asks="lab", answers=[])
            d["round_trips"].append(dict(trip, asks="customer",
                                         request=dict(trip["request"], job="nope")))
        text = self.purpose_problems(change)
        self.assertProblems(text, f"{self.L}: round_trips[0].asks: 'lab' is not customer or "
                            "partner", f"{self.L}: round_trips[0].answers: not a non-empty list",
                            f"{self.L}: round_trips[1].request.job: nope is not a job of the "
                            "purpose",
                            f"{self.L}: invariants: 1 judged end-to-end (E1) for 2 round trip(s)")

    def test_judged(self):
        self.assertIn(f"{self.L}: invariants[E1].judged: 'by-hand' is not one of runs, triggers, "
                      "end-to-end, code, definition",
                      self.purpose_problems(lambda d: d["invariants"][0].update(judged="by-hand")))

    def test_http_connections(self):
        def change(d):
            d["jobs"][0]["connections"]["receiver"] = "a_key"
            d["jobs"][0]["connections"]["api"] = "Not-A-Key"
        text = self.purpose_problems(change)
        self.assertProblems(text, f"{self.L}: jobs[post-lab-orders].connections.receiver: an HTTP "
                            "connection is named for the part it reaches (receiver, or "
                            "receiver_<w> for one of its hostnames), and the purpose declares "
                            "no receiver part",
                            f"{self.L}: jobs[post-lab-orders].connections.api: 'Not-A-Key' is "
                            "not the HTTP credential it calls with")

    def test_an_http_connection_per_hostname(self):
        """Chunk 33's (c) (spec D438): <part>_<w>, one connection per hostname
        of a part, checked as its part; any other name a database's."""
        def change(conns):
            def apply(d):
                d["jobs"][0]["connections"].update(conns)
            return apply
        p = f"{self.L}: jobs[post-lab-orders].connections"
        self.assertEqual(self.purpose_problems(change({
            "partner_central": "centres_customer", "partner_south": "centres_customer",
            "api_lookup": "public", "partners": "Not-Checked", "partner_": "x-y",
            "receivers_x": "a-b"})), "")
        self.setUp()
        text = self.purpose_problems(lambda d: (change({
            "partner_central": "centres_customer", "receiver_authority": "authority_customer"})(d),
            d["parts"].pop("partner"), d["jobs"][0]["connections"].pop("partner")))
        self.assertProblems(text, f"{p}.partner_central: an HTTP connection is named for the part "
                            "it reaches (partner, or partner_<w> for one of its hostnames), and "
                            "the purpose declares no partner part",
                            f"{p}.receiver_authority: an HTTP connection is named for the part "
                            "it reaches (receiver, or receiver_<w>")
        self.setUp()
        self.assertIn(f"{p}.partner_central: 'Centres-Key' is not the HTTP credential it calls "
                      "with", self.purpose_problems(change({"partner_central": "Centres-Key"})))

    def test_invariant_ids(self):
        """Chunk 33's (a) (spec D438): one or two capitals, then digits."""
        def ids(*values):
            def apply(d):
                first = d["invariants"][0]
                d["invariants"] = [dict(first, id=values[0])] + [
                    dict(first, id=v, judged="runs") for v in values[1:]]
            return apply
        self.assertEqual(self.purpose_problems(ids("LO1", "EX5", "R1")), "")
        text = self.purpose_problems(ids("E1", "r2", "ABC1", "EX"))
        self.assertProblems(text, f"{self.L}: invariants[r2].id: 'r2' is not [A-Z]{{1,2}}[0-9]+, "
                            "one or two capitals then digits (LO1, R1)",
                            f"{self.L}: invariants[ABC1].id: 'ABC1' is not",
                            f"{self.L}: invariants[EX].id: 'EX' is not")

    def test_data_moved_reads(self):
        """Chunk 33's (b) (spec D438): the scenario's classification key, an
        ops column's four parts included."""
        def reads(*keys):
            return lambda d: d["data_moved"][0].update(reads=list(keys))
        self.assertEqual(self.purpose_problems(reads("clinic.ops.notifications.payload",
                                                     "clinic.owners.name")), "")
        text = self.purpose_problems(reads("owners.name", "a.b.c.d.e"))
        self.assertProblems(text, f"{self.L}: data_moved[post-lab-orders].reads: 'owners.name' is "
                            "not a classification key <database>.<table>.<column> "
                            "(<database>.<schema>.<table>.<column> outside public",
                            f"{self.L}: data_moved[post-lab-orders].reads: 'a.b.c.d.e' is not")

    def test_periodic(self):
        self.assertIn(f"{self.L}: jobs[weekly-orders].feeder: weekly-orders is not another job",
                      self.purpose_problems(lambda d: d["jobs"][1].update(feeder="weekly-orders")))
        self.assertIn(f"{self.L}: history: missing (a periodic purpose",
                      self.purpose_problems(lambda d: d.pop("history")))
        # chunk 29b's (c): a history with no feeder is accepted (spec D366, D404)
        self.assertNotIn("history",
                         self.purpose_problems(lambda d: (d.update(history="material/history.sql"),
                                                          d["jobs"][1].pop("feeder"))))

    def test_a_history_targeting_the_partners_database(self):
        """Chunk 29b's (c): its target on the partners' database accepted."""
        self.scenario_yaml(lambda d: d["purposes"][0]["parts"].update(
            target="partners-db/partners"))
        self.assertEqual(self.load().data["purposes"][0]["parts"]["target"],
                         "partners-db/partners")

    def test_ddl(self):
        """Chunk 29b's (e): ddl:, a map of the purpose's database parts to
        files of material/."""
        ddl = self.catalog_root / self.PURPOSE / "material/target-ddl.sql"
        ddl.write_text("CREATE ROLE lab_watch LOGIN;\n")
        self.assertEqual(self.purpose_problems(lambda d: d.update(
            ddl={"target": "material/target-ddl.sql"})), "")
        text = self.purpose_problems(lambda d: d.update(ddl={
            "target": "material/missing.sql", "runner": "material/target-ddl.sql",
            "receiver": "material/target-ddl.sql", "source": "checks/e1-results-released.sh"}))
        self.assertProblems(text,
                            "purposes/fx-lab-orders/material/missing.sql: missing file "
                            "(ddl.target, a file of material/)",
                            f"{self.L}: ddl.runner: not a database part the purpose declares "
                            "(source, target)",
                            f"{self.L}: ddl.receiver: not a database part",
                            "purposes/fx-lab-orders/checks/e1-results-released.sh: missing file "
                            "(ddl.source, a file of material/)")
        self.assertIn(f"{self.L}: ddl: [] is not a non-empty map",
                      self.purpose_problems(lambda d: d.update(ddl=[])))

    def test_history_file(self):
        (self.catalog_root / self.PURPOSE / "material/history.sql").unlink()
        self.assertIn("purposes/fx-lab-orders/material/history.sql: missing file (history",
                      self.purpose_problems())

    def test_endpoint_material(self):
        (self.catalog_root / self.PURPOSE / "material/api/lab-api/db/orders.py").unlink()
        (self.catalog_root / self.PURPOSE / "material/api/lab-api/notes.txt").write_text("x")
        text = self.purpose_problems(lambda d: d["parts"].pop("api"))
        self.assertProblems(text, "purposes/fx-lab-orders/material/api/: endpoint material, but "
                            "the purpose declares no api part",
                            "purposes/fx-lab-orders/material/api/lab-api/db/orders.py: missing",
                            "purposes/fx-lab-orders/material/api/lab-api/notes.txt: not endpoint "
                            "material")

    def test_endpoint_api_yaml(self):
        """Chunk 33's (d) (spec D438, capture W4 item 0): material/api/<node>/
        api.yaml, optional, checked as a domain's, naming exactly routes/."""
        node = self.catalog_root / self.PURPOSE / "material/api/lab-api"
        for folder in ("routes", "db"):
            (node / folder / "orders.py").rename(node / folder / "exchanges.py")
        api = {"endpoints": {"exchanges": {"hosts": ["lab-api"],
                                           "credentials": ["clinic_centres"]}},
               "connections": {"clinic-exchanges": {
                   "driver": "sql/postgresql", "target": "db:5432/clinic",
                   "role": "vet_exchange", "pool": {"size": 2}}}}
        (node / "api.yaml").write_text(yaml.safe_dump(api))
        self.assertEqual(self.purpose_problems(), "")
        rel = "purposes/fx-lab-orders/material/api/lab-api"
        api["streams"] = {}
        api["endpoints"]["ghost"] = {"hosts": ["lab-api"]}
        (node / "api.yaml").write_text(yaml.safe_dump(api))
        for folder in ("routes", "db"):
            (node / folder / "extra.py").write_text("")
        (node / "README.md").write_text("x")
        text = self.purpose_problems()
        self.assertProblems(text, f"{rel}/api.yaml: streams: not a key of a api.yaml fragment "
                            "(endpoints, connections)",
                            f"{rel}/api.yaml: endpoints.ghost: routes/ghost.py does not exist "
                            "(api.yaml names exactly the endpoints of routes/)",
                            f"{rel}/routes/extra.py: not an endpoint of api.yaml",
                            f"{rel}/README.md: not endpoint material (api.yaml, routes/, db/)")
        self.assertNotIn("exchanges", text)
        (node / "api.yaml").write_text("endpoints:\n  exchanges: {hosts: lab-api}\n"
                                       "endpoints: {}\n")
        self.assertIn(f"{rel}/api.yaml: cannot be read", self.purpose_problems())
        (node / "api.yaml").write_text("endpoints:\n  exchanges: {hosts: lab-api}\n")
        self.assertIn(f"{rel}/api.yaml: endpoints.exchanges.hosts: not a non-empty list",
                      self.purpose_problems())

    def test_classification(self):
        text = self.purpose_problems(lambda d: d["classification"]["columns"].update(
            {"lab_orders_sent.client_ref": "secret"}))
        self.assertProblems(text, f"{self.L}: classification.columns.lab_orders_sent.client_ref: "
                            "'lab_orders_sent.client_ref' is not <database>.<table>.<column>",
                            "'secret' is not a class")


class TestPurposeDdlInScenario(V05ComposedTest):
    """A purpose's ddl: in a scenario (chunk 29b's (e), capture W3 addendum):
    only for a part mapped to a database a domains: entry's at: holds; its
    roles counted by node_creates on that node."""

    def setUp(self):
        super().setUp()
        (self.catalog_root / self.PURPOSE / "material/target-ddl.sql").write_text(
            "DO $g$ BEGIN\n  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'lab_watch') "
            "THEN\n    CREATE ROLE lab_watch LOGIN;\n  END IF;\nEND $g$;\n"
            "CREATE SCHEMA IF NOT EXISTS ops;\n")
        self.catalog_yaml(f"{self.PURPOSE}/purpose.yaml",
                          lambda d: d.update(ddl={"target": "material/target-ddl.sql"}))

    def test_in_a_composed_domains_database(self):
        sc = self.load()
        created = model.node_creates(self.scenario, sc.data, "db", self.catalog_root)
        self.assertIn("lab_watch", created.logins)
        self.assertIn("purposes/fx-lab-orders/material/target-ddl.sql", created.sources)
        self.assertNotIn("purposes/fx-lab-orders/material/target-ddl.sql",
                         model.node_creates(self.scenario, sc.data, "partners-db",
                                            self.catalog_root).sources)

    def test_refused_in_a_database_no_domain_holds(self):
        self.scenario_yaml(lambda d: d["purposes"][0]["parts"].update(target="db/shop"))
        self.assertRefused("scenario.yaml: purposes[fx-lab-orders].parts.target: db/shop: purpose "
                           "fx-lab-orders's ddl.target runs only in a database a domains: "
                           "entry's at: holds; for a database no domain holds, its DDL stays in "
                           "the node's data file")

    def test_purpose_ddl_in_parts_order(self):
        self.assertEqual(model.purpose_ddl({"parts": {"source": "s", "target": "t"},
                                            "ddl": {"target": "material/t.sql",
                                                    "source": "material/s.sql"}}),
                         [("source", "material/s.sql"), ("target", "material/t.sql")])


class TestExtraParts(V05ComposedTest):
    """Parts beyond v0.4's (chunk 32b; capture W4 item 0, spec D431): more
    database parts source_<w>, more runners runner_<w>, each checked as its
    base part, and pg_cron jobs run in a database part, scheduled by its
    ddl:, in no runner's jobs.yaml."""

    L = "purposes/fx-lab-orders/purpose.yaml"
    P = "scenario.yaml: purposes[fx-lab-orders].parts"

    def setUp(self):
        super().setUp()
        for name in ("source-lab-ddl.sql", "target-ddl.sql"):
            (self.catalog_root / self.PURPOSE / "material" / name).write_text(
                "CREATE SCHEMA IF NOT EXISTS ops;\n")

    def extra_parts(self, d):
        """The purpose with source_lab (its ddl:, a role, a trace and a write
        there) and runner_reports running weekly-orders."""
        d["parts"].update(source_lab="the lab's database", runner_reports="the back office")
        d["ddl"] = {"source_lab": "material/source-lab-ddl.sql"}
        d["jobs"][1].update(part="runner_reports", source="source_lab")
        d["trace"].append({"kind": "run-ledger", "part": "source_lab", "table": "ops.runs",
                           "run_column": "id"})
        d["data_moved"][1]["writes"].append("source_lab:ops.runs")
        d["roles"].append({"name": "lab_reports", "part": "source_lab", "reads": [],
                           "writes": ["ops.runs"]})

    def reports_node(self, d, role="transformer"):
        """A second scheduler node, reports, seeding its own files."""
        node = dict(self.node(d, "producer"), name="reports", role=role)
        node["seed_files"] = {k: v.replace("nodes/producer/", "nodes/reports/")
                              for k, v in node["seed_files"].items()}
        d["nodes"].append(node)
        d["designed_for"]["placement"]["reports"] = "host-1"

    def compose_extra(self, reports_jobs=("weekly-orders",), role="transformer",
                      source_lab="db/clinic"):
        shutil.copytree(self.scenario / "nodes/producer", self.scenario / "nodes/reports")
        self.edit_yaml("nodes/reports/jobs.yaml", lambda d: d.update(
            jobs=[j for j in d["jobs"] if j["name"] in reports_jobs]))
        self.catalog_yaml(f"{self.PURPOSE}/purpose.yaml", self.extra_parts)
        def scenario(d):
            self.reports_node(d, role)
            d["purposes"][0]["parts"].update(source_lab=source_lab, runner_reports="reports")
        self.scenario_yaml(scenario)

    def pg_cron(self, d, ddl=True):
        """weekly-orders made a pg_cron job in target, scheduled by its ddl:."""
        d["jobs"][1].update(part="target", method="pg_cron")
        if ddl:
            d["ddl"] = {"target": "material/target-ddl.sql"}

    # --- the purpose definition

    def test_the_extra_parts_valid(self):
        self.assertEqual(self.purpose_problems(self.extra_parts), "")

    def test_part_names(self):
        text = self.purpose_problems(lambda d: d["parts"].update(
            {"source_Lab": "x", "runner_": "x", "target_lab": "x", "api_lab": "x"}))
        for part in ("source_Lab", "runner_", "target_lab", "api_lab"):
            self.assertIn(f"{self.L}: parts.{part}: not a part (source, target, runner, consumer, "
                          "receiver, api, partner, source_<w>, runner_<w>; <w> [a-z][a-z0-9]*)",
                          text)

    def test_the_extra_parts_used_as_their_base(self):
        def change(d):
            self.extra_parts(d)
            d["parts"].pop("source_lab")
            d["parts"].pop("runner_reports")
        text = self.purpose_problems(change)
        self.assertProblems(text,
                            f"{self.L}: jobs[weekly-orders].part: runner_reports is not a "
                            "declared runner part (runner;",
                            f"{self.L}: jobs[weekly-orders].source: source_lab is not a declared "
                            "database part (source, target)",
                            f"{self.L}: trace[1].part: source_lab is not a declared part",
                            f"{self.L}: data_moved[weekly-orders].writes: source_lab:ops.runs: "
                            "source_lab is not a declared part",
                            f"{self.L}: roles[lab_reports].part: source_lab is not a declared "
                            "database part (source, target)",
                            f"{self.L}: ddl.source_lab: not a database part the purpose declares "
                            "(source, target)")
        # a runner part is no database part, a database part no runner
        text = self.purpose_problems(lambda d: (self.extra_parts(d), d.update(
            ddl={"runner_reports": "material/target-ddl.sql"}),
            d["jobs"][1].update(source="runner_reports")))
        self.assertProblems(text, f"{self.L}: ddl.runner_reports: not a database part the "
                            "purpose declares (source, target, source_lab)",
                            f"{self.L}: jobs[weekly-orders].source: runner_reports is not a "
                            "declared database part (source, target, source_lab)")

    def test_a_pg_cron_job_in_a_database_part(self):
        self.assertEqual(self.purpose_problems(self.pg_cron), "")
        self.assertIn(f"{self.L}: jobs[weekly-orders].part: target: a pg_cron job is scheduled "
                      "by its part's ddl:, and the purpose has no ddl.target",
                      self.purpose_problems(lambda d: (self.pg_cron(d, ddl=False),
                                                       d.pop("ddl", None))))
        self.assertIn(f"{self.L}: jobs[weekly-orders].part: runner is not a declared database "
                      "part (source, target): a pg_cron job names the database part it runs in, "
                      "never a runner",
                      self.purpose_problems(lambda d: (self.pg_cron(d),
                                                       d["jobs"][1].update(part="runner"))))
        self.assertIn(f"{self.L}: jobs[post-lab-orders].part: source is not a declared runner "
                      "part (runner; a runner part is runner or runner_<w>); only a pg_cron job "
                      "runs in a database part",
                      self.purpose_problems(lambda d: d["jobs"][0].update(part="source")))

    def test_all_pg_cron_jobs_declare_no_runner(self):
        def all_pg_cron(d):
            self.pg_cron(d)
            d["jobs"][0].update(part="target", method="pg_cron")
        self.assertIn(f"{self.L}: parts.runner: every job of the purpose is a pg_cron job, run in "
                      "a database part, so it declares no runner",
                      self.purpose_problems(all_pg_cron))
        self.assertEqual(self.purpose_problems(lambda d: (all_pg_cron(d),
                                                          d["parts"].pop("runner"))), "")

    # --- in a scenario

    def test_the_extra_parts_in_a_scenario(self):
        self.compose_extra()
        sc = self.load()
        self.assertEqual(sc.data["purposes"][0]["parts"]["source_lab"], "db/clinic")
        created = model.node_creates(self.scenario, sc.data, "db", self.catalog_root)
        self.assertIn("purposes/fx-lab-orders/material/source-lab-ddl.sql", created.sources)

    def test_a_source_w_on_a_standby(self):
        self.compose_extra(source_lab="standby/clinic")
        self.assertRefused(f"{self.P}.source_lab: standby/clinic: standby is a standby "
                           "(standby_of db): a standby is no location")

    def test_a_runner_w_not_a_transformer(self):
        self.compose_extra(role="producer")
        self.assertRefused(f"{self.P}.runner_reports: reports is not a node of role transformer "
                           "(its role is producer)")
        self.setUp()
        self.compose_extra()
        self.scenario_yaml(lambda d: d["purposes"][0]["parts"].update(runner_reports="lab-api"))
        self.assertRefused(f"{self.P}.runner_reports: lab-api is not a node of role transformer")

    def test_a_runner_w_job_in_its_own_jobs_yaml(self):
        self.compose_extra(reports_jobs=())
        self.assertRefused(f"{self.P}.runner_reports: reports's jobs.yaml (nodes/reports/"
                           "jobs.yaml) has no job weekly-orders (a job of purpose fx-lab-orders)")
        # each runner's jobs in its own: post-lab-orders is runner's, not runner_reports'
        missing = self.assertRefused(f"{self.P}.runner_reports")
        self.assertFalse([m for m in missing if "post-lab-orders" in m and "runner_reports" in m])

    def test_a_runner_w_with_no_jobs_yaml(self):
        self.compose_extra()
        self.scenario_yaml(lambda d: self.node(d, "reports")["seed_files"].pop("jobs.yaml"))
        self.assertRefused(f"{self.P}.runner_reports: reports seeds no jobs.yaml to run purpose "
                           "fx-lab-orders's jobs")

    def test_a_pg_cron_job_with_no_runner(self):
        def all_pg_cron(d):
            self.pg_cron(d)
            d["jobs"][0].update(part="target", method="pg_cron")
            d["parts"].pop("runner")
        self.catalog_yaml(f"{self.PURPOSE}/purpose.yaml", all_pg_cron)
        self.scenario_yaml(lambda d: d["purposes"][0]["parts"].pop("runner"))
        self.edit_yaml(self.JOBS, lambda d: d.update(jobs=[
            j for j in d["jobs"] if j["name"] not in ("post-lab-orders", "weekly-orders")]))
        sc = self.load()
        self.assertNotIn("runner", sc.data["purposes"][0]["parts"])

    def test_a_pg_cron_job_listed_in_a_runners_jobs_yaml(self):
        self.catalog_yaml(f"{self.PURPOSE}/purpose.yaml", self.pg_cron)
        self.assertRefused(f"{self.P}.runner: producer's jobs.yaml (nodes/producer/jobs.yaml) has "
                           "job weekly-orders, purpose fx-lab-orders's pg_cron job, which runs in "
                           "its database part target, scheduled by its ddl:, never on a runner")
        self.edit_yaml(self.JOBS, lambda d: d.update(jobs=[
            j for j in d["jobs"] if j["name"] != "weekly-orders"]))
        self.load()


class TestDomainV05Refusals(V05ComposedTest):
    """SECURITY DEFINER at a domain's build (master spec 6.1, 15) and a
    partner folder's data.sql (W2 items 0 and 1)."""

    def write(self, relpath, text):
        (self.catalog_root / self.DOMAIN / relpath).write_text(text)

    def test_valid(self):
        self.assertEqual(self.domain_problems(), "")

    def test_security_definer(self):
        self.write("data/load.sql", (
            "-- load\nCREATE FUNCTION a() RETURNS int LANGUAGE sql SECURITY DEFINER\n"
            "AS $$ SELECT 1; $$;\n"
            "CREATE OR REPLACE PROCEDURE b() LANGUAGE sql\n  SECURITY DEFINER\n"
            "  SET search_path = \"$user\", public\nAS 'SELECT 1';\n"
            "CREATE FUNCTION c() RETURNS int LANGUAGE sql SECURITY DEFINER SET search_path FROM "
            "CURRENT AS $x$ SELECT 1 $x$;\n"
            "CREATE FUNCTION d() RETURNS int LANGUAGE sql SECURITY INVOKER AS $$ SELECT 1 $$;\n"))
        text = self.domain_problems()
        rel = "domains/fx-clinic/data/load.sql"
        self.assertProblems(text, f"{rel}: line 2: FUNCTION a: SECURITY DEFINER without SET "
                            "search_path", f"{rel}: line 4: PROCEDURE b: SECURITY DEFINER with a "
                            "search_path naming \"$user\"", f"{rel}: line 8: FUNCTION c: SECURITY "
                            "DEFINER without SET search_path")
        self.assertNotIn("FUNCTION d", text)

    def test_security_definer_behind_a_meta_command(self):
        """A psql meta-command line without a `;` ends its statement: the
        routine behind `\\if` is still seen."""
        self.write("data/load.sql", (
            "SELECT true AS x \\gset\n\\if :x\nCREATE FUNCTION e() RETURNS int LANGUAGE sql\n"
            "SECURITY DEFINER AS $$ SELECT 1 $$;\n\\endif\n"))
        self.assertIn("domains/fx-clinic/data/load.sql: line 3: FUNCTION e: SECURITY DEFINER "
                      "without SET search_path", self.domain_problems())

    def test_in_a_partner_data_file(self):
        self.write("producers/partners/xlab/data.sql",
                   "CREATE FUNCTION xlab.f() RETURNS int LANGUAGE sql SECURITY DEFINER "
                   "AS $$ SELECT 1 $$;\n")
        self.assertIn("domains/fx-clinic/producers/partners/xlab/data.sql: line 1: FUNCTION "
                      "xlab.f: SECURITY DEFINER without SET search_path", self.domain_problems())

    def test_partner_folder(self):
        self.write("producers/partners/xlab/extra.sql", "SELECT 1;\n")
        shutil.copytree(self.catalog_root / self.DOMAIN / "producers/partners/xlab",
                        self.catalog_root / self.DOMAIN / "producers/partners/north-lab")
        text = self.domain_problems()
        self.assertProblems(text, "producers/partners/xlab/extra.sql: not a fragment",
                            "producers/partners/north-lab/: north-lab is not a partner's prefix")
        self.assertNotIn("xlab/data.sql: not a fragment", text)

    def test_cron_file(self):
        """Chunk 29's (d): data/cron.sql holds cron.schedule_in_database calls
        only, at least one."""
        rel = "domains/fx-clinic/data/cron.sql"
        self.write("data/cron.sql", "-- jobs\nSELECT cron.schedule_in_database('a', '0 3 * * *',"
                   " $$DELETE FROM x; DELETE FROM y$$, 'clinic', 'clinic_app');\n"
                   "select cron . schedule_in_database('b', '5 3 * * *', 'SELECT 1;', 'clinic');\n")
        self.write("data/overview.yaml", "roles:\n  - {role: clinic_app, who: the practice "
                   "software, reads: the clinic, writes: the clinic}\njobs:\n  - {job: a, what: "
                   "the first job}\n  - {job: b, what: the second job}\n")
        self.assertEqual(self.domain_problems(), "")
        self.write("data/cron.sql", "SELECT cron.schedule('a', '0 3 * * *', 'SELECT 1');\n"
                   "\\connect clinic\nSELECT cron.schedule_in_database('b', '* * * * *', "
                   "'SELECT 1', 'clinic');\nDELETE FROM cron.job;\n")
        text = self.domain_problems()
        self.assertProblems(text, f"{rel}:1: SELECT cron.schedule('a', '0 3 * * *', 'SELECT 1'): "
                            "a cron.sql holds SELECT cron.schedule_in_database(...) calls only",
                            f"{rel}:2: \\connect clinic: a cron.sql holds",
                            f"{rel}:4: DELETE FROM cron.job: a cron.sql holds")
        self.write("data/cron.sql", "-- nothing\n")
        self.assertIn(f"{rel}: schedules no job", self.domain_problems())

    def test_partners_is_no_domain_id(self):
        folder = self.catalog_root / "domains/partners"
        shutil.copytree(self.catalog_root / self.DOMAIN, folder)
        self.catalog_yaml("domains/partners/domain.yaml", lambda d: d.update(id="partners"))
        text = "\n".join(model.check_domain_dir(folder))
        self.assertIn("domains/partners/domain.yaml: id: partners is reserved: it names the "
                      "partners' database (a coherence check's reads), never a domain (W2 item "
                      "0)", text)
        self.assertNotIn("is not the folder name", text)


class TestSqlStatements(unittest.TestCase):
    """The SQL splitter: `;` and psql meta-command lines end a statement."""

    def test_meta_commands_are_statements_of_their_own(self):
        got = model.sql_statements("SELECT 1 \\gset\n\\if :x\nSELECT 2;\n\\endif\n")
        self.assertEqual([(n, s.strip()) for n, s in got],
                         [(1, "SELECT 1"), (1, "\\gset"), (2, "\\if :x"), (3, "SELECT 2"),
                          (4, "\\endif")])

    def test_backslash_in_a_string_or_a_body_does_not_split(self):
        text = "SELECT E'a\\nb', 'c\\d';\nCREATE FUNCTION f() RETURNS text AS $$ \\if x $$;\n" \
               "-- \\if\nSELECT 3 /* \\if */;\n"
        got = model.sql_statements(text)
        self.assertEqual(len(got), 3)
        self.assertTrue(all("\\if" not in s or s.startswith("SELECT E") or "$body$" in s
                            for _, s in got))
        self.assertEqual([n for n, _ in got], [1, 2, 4])

    def test_shop_order_backlog_is_a_routine_statement(self):
        text = (REPO_ROOT / "domains/shop/data/plpgsql.sql").read_text()
        names = [m.group(2) for _, s in model.sql_statements(text)
                 if (m := model._ROUTINE_RE.match(s))]
        self.assertIn("public.order_backlog", names)

    def test_cron_file_refuses_a_meta_command(self):
        problems = model.check_cron_file(
            "\\if :x\nSELECT cron.schedule_in_database('a', '* * * * *', 'SELECT 1', 'd');\n"
            "\\endif\n", "cron.sql")
        self.assertEqual(len(problems), 2)
        self.assertIn("cron.sql:1: \\if :x: a cron.sql holds", problems[0])
        self.assertIn("cron.sql:3: \\endif", problems[1])


class TestPartKeys(unittest.TestCase):
    """A part's data/keys.sql (capture W3 item 0, chunk 29's (a)), on a copy
    of fixture-composed's catalogue: pg_temp.<its prefix>_* only."""

    def setUp(self):
        tmp = Path(tempfile.mkdtemp(prefix="gmtest-partkeys."))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        self.catalog = tmp / "catalog"
        shutil.copytree(FIXTURES / "fixture-composed" / "catalog", self.catalog)
        self.keys = self.catalog / "domains/fx-docs/data/keys.sql"

    def problems(self, domain="fx-docs"):
        return "\n".join(model.check_domain_dir(self.catalog / "domains" / domain))

    def test_valid(self):
        self.assertTrue(self.keys.is_file())
        self.assertEqual(self.problems(), "")

    def test_refusals(self):
        rel = "domains/fx-docs/data/keys.sql"
        self.keys.write_text(
            "CREATE FUNCTION pg_temp.docs_a(n integer) RETURNS integer LANGUAGE sql IMMUTABLE "
            "AS 'SELECT n';\n"
            "CREATE TABLE docs_seen (n integer);\n"
            "CREATE FUNCTION public.docs_b(n integer) RETURNS integer LANGUAGE sql AS 'SELECT n';\n"
            "create or replace function pg_temp.dox_c(n integer) returns integer language sql "
            "as 'SELECT n';\n"
            "CREATE FUNCTION pg_temp.core_d(n integer) RETURNS integer LANGUAGE sql AS 'SELECT n';\n"
            "-- CREATE TABLE in a comment\n")
        text = self.problems()
        for fragment in (f"{rel}:2: CREATE TABLE docs_seen (n integer);: a part's keys.sql "
                         "creates pg_temp.<its prefix>_* functions only",
                         f"{rel}:3: CREATE FUNCTION public.docs_b",
                         f"{rel}: functions under 3 prefixes (docs, dox, core)",
                         f"{rel}: pg_temp.core_*: the core's prefix"):
            self.assertIn(fragment, text)
        self.assertNotIn(":6:", text)

    def test_a_prefix_of_the_cores_keys(self):
        core = self.catalog / "domains/fx-core/data/keys.sql"
        core.write_text(core.read_text() + "CREATE FUNCTION pg_temp.docs_x(n integer) RETURNS "
                        "integer LANGUAGE sql IMMUTABLE AS 'SELECT n';\n")
        self.assertIn("domains/fx-docs/data/keys.sql: pg_temp.docs_*: the core's prefix; a "
                      "part's keys take its own", self.problems())
        self.assertEqual(self.problems("fx-core"), "")     # a core's keys.sql: unchecked

    def test_a_part_without_keys(self):
        self.keys.unlink()
        self.assertEqual(self.problems(), "")


class TestLeftOut(unittest.TestCase):
    """composition.yaml's left_out: (capture W3 item 0, chunk 29's (b)), on a
    copy of fixture-composed: each a producer folder of a composed domain."""

    def setUp(self):
        tmp = Path(tempfile.mkdtemp(prefix="gmtest-leftout."))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        shutil.copytree(FIXTURES / "fixture-composed", tmp / "fixture")
        self.fixture = tmp / "fixture"
        self.record = self.fixture / "scenario/composition.yaml"
        self.data = yaml.safe_load((self.fixture / "scenario/scenario.yaml").read_text())

    def problems(self, left_out):
        content = yaml.safe_load(self.record.read_text())
        content["left_out"] = left_out
        self.record.write_text(yaml.safe_dump(content, sort_keys=False))
        return "\n".join(model.check_composition(self.data, self.fixture / "scenario",
                                                 self.fixture / "catalog"))

    def test_valid(self):
        self.assertEqual(self.problems([
            {"domain": "fx-docs", "producer": "desk", "reason": "no desk node"},
            {"domain": "fx-core", "producer": "partners/xlab", "reason": "no partner nodes"}]),
            "")
        self.assertEqual(model.left_out_of(yaml.safe_load(self.record.read_text())),
                         {("fx-docs", "desk"), ("fx-core", "partners/xlab")})

    def test_refusals(self):
        text = self.problems([
            {"domain": "fx-lab", "producer": "desk", "reason": "not composed"},
            {"domain": "fx-docs", "producer": "pms", "reason": "no such folder"},
            {"domain": "fx-core", "producer": "partners", "reason": "a reserved folder"},
            {"domain": "fx-core", "producer": "partners/ylab", "reason": "no such partner"},
            {"domain": "fx-ward", "producer": "desk"},
            {"domain": "fx-ward", "producer": "desk", "reason": "twice", "why": "unknown"},
            "desk"])
        for fragment in ("composition.yaml: left_out[0].domain: fx-lab is not a domain of "
                         "domains:",
                         "composition.yaml: left_out[1].producer: pms: not a folder of "
                         "domains/fx-docs/producers/ (a producer folder of the composed domain)",
                         "composition.yaml: left_out[2].producer: 'partners' is not a producer "
                         "folder (<node>, api/<node>, partners/<prefix> or public/<name>)",
                         "left_out[3].producer: partners/ylab: not a folder of",
                         "composition.yaml: left_out[4].reason: missing or empty",
                         "composition.yaml: left_out[5]: fx-ward desk left out twice",
                         "left_out[5].why",
                         "composition.yaml: left_out[6]: not a mapping"):
            self.assertIn(fragment, text)
        self.assertIn("composition.yaml: left_out: [] is not a non-empty list",
                      self.problems([]))


class TestDomainCron(V05ComposedTest):
    """A composed domain's data/cron.sql on a node that preloads pg_cron and
    whose data file creates it (chunk 29's (d), spec D405)."""

    CONF = "nodes/db/postgresql.conf"

    def setUp(self):
        super().setUp()
        (self.catalog_root / self.DOMAIN / "data/cron.sql").write_text(
            "SELECT cron.schedule_in_database('fx-tidy', '0 3 * * *', 'SELECT 1', 'clinic', "
            "'clinic_app');\n")
        (self.catalog_root / self.DOMAIN / "data/overview.yaml").write_text(
            "roles:\n  - {role: clinic_app, who: the practice software, reads: the clinic, "
            "writes: the clinic}\njobs:\n  - {job: fx-tidy, what: the nightly tidy-up}\n")

    def preload(self, extension=True):
        with (self.scenario / self.CONF).open("a") as f:
            f.write("shared_preload_libraries = 'pg_cron'\ncron.database_name = 'shop'\n"
                    "cron.timezone = 'UTC'\n")
        if extension:
            self.append("data/db.sql", "\\connect shop\nCREATE EXTENSION pg_cron;\n")

    def test_refused_without_the_preload(self):
        self.assertRefused("scenario.yaml: domains[fx-clinic]: domains/fx-clinic/data/cron.sql "
                           "schedules pg_cron jobs on node db, which does not preload pg_cron "
                           "(its seed postgresql.conf (nodes/db/postgresql.conf); "
                           "shared_preload_libraries")

    def test_refused_without_the_extension(self):
        self.preload(extension=False)
        self.assertRefused("domains/fx-clinic/data/cron.sql schedules pg_cron jobs on node db, "
                           "whose data file does not create the extension pg_cron")

    def test_accepted_on_a_node_preloading_it(self):
        self.preload()
        sc = self.load()
        self.assertEqual(model.node_pg_cron(sc.node("db"), self.scenario),
                         (True, "shop", "nodes/db/postgresql.conf"))

    def test_a_job_in_a_database_at_does_not_place_refused(self):
        """W4 item 2: read from the catalogue, never renamed."""
        self.preload()
        (self.catalog_root / self.DOMAIN / "data/cron.sql").write_text(
            "-- two jobs\nSELECT cron.schedule_in_database('fx-tidy', '0 3 * * *', 'SELECT 1', "
            "'clinic', 'clinic_app');\nSELECT cron.schedule_in_database(\n  'fx-purge', "
            "'0 4 * * *', $job$SELECT f(1, 2)$job$,\n  database => 'archive');\n")
        self.assertRefused("scenario.yaml: domains[fx-clinic]: domains/fx-clinic/data/cron.sql:3: "
                           "job fx-purge runs in database archive, which this entry's at: does "
                           "not place on db (it places clinic): a cron.sql is read from the "
                           "catalogue and names its jobs' databases as written, so at: must "
                           "name them so")

    def test_a_non_literal_database_refused_by_check_domain_dir(self):
        (self.catalog_root / self.DOMAIN / "data/cron.sql").write_text(
            "SELECT cron.schedule_in_database('fx-tidy', '0 3 * * *', 'SELECT 1', "
            "current_database(), 'clinic_app');\n")
        self.assertIn("domains/fx-clinic/data/cron.sql:1: job fx-tidy: its database "
                      "current_database() is not a single-quoted literal", self.domain_problems())

    def test_the_catalogues_cron_files_name_their_databases(self):
        self.assertEqual([(job, db) for _, job, db, _ in model.cron_jobs(
            (REPO_ROOT / "domains/vet-machinery/data/cron.sql").read_text())],
            [("vitals-partitions", "vitals"), ("readings-partitions", "biomed"),
             ("events-partitions", "biomed")])
        self.assertEqual([(job, db) for _, job, db, _ in model.cron_jobs(
            (REPO_ROOT / "domains/vet-portal/data/cron.sql").read_text())],
            [("portal.sessions.purge", "portal")])


class TestPublicFolder(V05ComposedTest):
    """A public endpoint's folder plants no state (spec D369)."""

    def test_a_public_data_sql_refused(self):
        public = self.catalog_root / self.DOMAIN / "producers/public/site"
        public.mkdir(parents=True)
        (public / "data.sql").write_text("CREATE TABLE x (id int);\n")
        self.assertIn("domains/fx-clinic/producers/public/site/data.sql: a public endpoint's "
                      "folder plants no state: a partner's data.sql lives in "
                      "producers/partners/<prefix>/ (spec D369)", self.domain_problems())
        self.assertFalse([p for p in model._partner_data_files(self.catalog_root / self.DOMAIN)
                          if "public" in p.parts])


FIXTURE_REGISTER = FIXTURES / "fixture-register"
FIXTURE_CLINIC_LOAD = FIXTURES / "fixture-clinic-load"


class RegisterCopyTest(RefusalAsserts, ScenarioCopyTest):
    """A fresh copy of fixture-register: the six clinic domains composed,
    with the data register the data-register skill generated (build plan
    chunk 17b; master spec 13.2, 13.3; capture W4 item 1; spec D434)."""

    REGISTER = "gm/data-register.yaml"
    HANDOUT = "player/data-register.md"

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-register"
        shutil.copytree(FIXTURE_REGISTER, self.scenario)

    def register(self):
        return yaml.safe_load((self.scenario / self.REGISTER).read_text())

    def write_register(self, change):
        reg = self.register()
        change(reg)
        (self.scenario / self.REGISTER).write_text(yaml.safe_dump(reg, sort_keys=False))

    def redigest(self):
        """The skill's step 3 again: every input's digest, after an edit
        made on purpose."""
        sc = yaml.safe_load((self.scenario / "scenario.yaml").read_text())
        inputs = model.register_inputs(sc, self.scenario)
        self.write_register(lambda r: r.update(generated_from={
            rel: model.register_digest(rel, path) for rel, path in inputs.items()}))

    def entry(self, reg, eid):
        return next(e for e in reg["entries"] if e["id"] == eid)


class TestRegisterFixture(RegisterCopyTest):

    def test_loads_checked_in_full(self):
        sc = self.load()
        self.assertTrue(sc.data["id"].startswith("fixture-"))
        reg = self.register()
        self.assertTrue(15 <= len(reg["entries"]) <= 25, len(reg["entries"]))
        self.assertTrue(reg["internal"])
        self.assertEqual(sorted(reg["generated_from"]),
                         sorted(model.register_inputs(sc.data, self.scenario)))
        self.assertIn("catalog/domains/vet-core/data/register.yaml", reg["generated_from"])
        handout = (self.scenario / self.HANDOUT).read_text()
        for e in reg["entries"]:
            self.assertIn(f"### {e['id']}: ", handout)
        self.assertEqual(self.node_seed("data-register.md"), self.HANDOUT)

    def node_seed(self, fname):
        sc = yaml.safe_load((self.scenario / "scenario.yaml").read_text())
        return self.node(sc, "bastion")["seed_files"].get(fname)

    def test_every_classified_column_in_exactly_one_entry(self):
        reg = self.register()
        classes = yaml.safe_load((self.scenario / "data/classification.yaml").read_text())[
            "columns"]
        listed = [k for e in reg["entries"] for cls in ("personal", "customer-linked")
                  for k in e["data"].get(cls) or []]
        self.assertEqual(sorted(listed), sorted(k for k, v in classes.items()
                                                if v in ("personal", "customer-linked")))


class TestRegisterRefusals(RegisterCopyTest):

    STALE = "stale register: regenerate with the data-register skill"

    def test_a_stale_digest_refused(self):
        with (self.scenario / "scenario.yaml").open("a") as f:
            f.write("# an edit after the register was generated\n")
        self.assertRefused("gm/data-register.yaml: generated_from: scenario.yaml changed since "
                           f"the register was generated (its digest differs): {self.STALE}")

    def test_an_answer_key_edit_makes_it_stale(self):
        with (self.scenario / "gm/answer-key.yaml").open("a") as f:
            f.write("# edited\n")
        self.assertRefused(f"generated_from: gm/answer-key.yaml changed since the register was "
                           f"generated (its digest differs): {self.STALE}")

    def test_an_input_not_listed_refused(self):
        self.write_register(lambda r: r["generated_from"].pop("composition.yaml"))
        self.assertRefused(f"generated_from: composition.yaml not listed, an input of the "
                           f"register: {self.STALE}")
        self.write_register(lambda r: r["generated_from"].update(
            {"player/story.md": "sha256:" + "0" * 64}))
        self.assertRefused(f"generated_from: player/story.md is no input of the register")

    def test_a_column_in_no_entry_refused(self):
        def drop(r):
            e = self.entry(r, "vet-core-owners")
            self.dropped = e["data"]["personal"].pop(0)
        self.write_register(drop)
        self.assertRefused(f"gm/data-register.yaml: personal column {self.dropped} is in no "
                           "entry: a generation error")

    def test_a_column_under_another_class_refused(self):
        def move(r):
            e = self.entry(r, "vet-core-owners")
            self.moved = e["data"]["personal"].pop(0)
            e["data"].setdefault("customer-linked", []).append(self.moved)
        self.write_register(move)
        self.assertRefused(f"entries[vet-core-owners].data: {self.moved} listed as "
                           "customer-linked, which the classification classes personal")

    def test_an_activity_left_out_refused(self):
        self.write_register(lambda r: r.update(internal=[
            i for i in r["internal"] if i["id"] != "vet-core-operations"]))
        self.assertRefused("activity vet-core-operations (domains/vet-core) is in no entry or "
                           "internal line")

    def test_a_location_in_no_where_refused(self):
        def drop(r):
            for record in r["entries"] + r["internal"]:
                record["where"] = [w for w in record["where"] if w.get("at") != "records/portal"]
            r["index"].pop("records/portal")
        self.write_register(drop)
        self.assertRefused("governance.classes.personal location records/portal is in no "
                           "entry's where", "records/portal holds classified tables but is in "
                           "no entry's where")

    def test_an_outbound_flow_missing_refused(self):
        def drop(r):
            for e in r["entries"]:
                for s in e["shared_with"]:
                    s.pop("flow", None)
        self.write_register(drop)
        self.assertRefused("governance.classes.personal's outbound flow to messaging is no "
                           "entry's shared_with flow")

    def test_the_index_against_the_wheres(self):
        self.write_register(lambda r: r["index"]["records/clinic"].pop())
        self.assertRefused("gm/data-register.yaml: index.records/clinic:")

    def test_the_handout_missing_refused(self):
        (self.scenario / self.HANDOUT).unlink()
        self.assertRefused("player/data-register.md: missing file (the data register handout")

    def test_the_handout_unmapped_refused(self):
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "bastion")["seed_files"].pop(
            "data-register.md"))
        self.redigest()
        self.assertRefused("nodes[bastion].seed_files.data-register.md: missing (the bastion maps "
                           "data-register.md to governance.register player/data-register.md")

    def register_fault(self, diff):
        """A local register fault (a seed-file change of the bastion's
        data-register.md) planted on the bastion, its answer-key entry
        carrying `diff`."""
        src = self.scenario / "faults/fixture-random-page-cost"
        dst = self.scenario / "faults/fixture-register-change"
        shutil.copytree(src, dst)
        def fault(d):
            d["id"] = "fixture-register-change"
            d["family"] = "security"
            d["applies_to"]["bricks"] = [{"id": "bastion", "versions": ["0.11.1"]}]
            d["injection"]["seed_changes"] = [{"file": "data-register.md",
                                               "change": "the handout as the skill wrote it"}]
        self.edit_yaml("faults/fixture-register-change/fault.yaml", fault)
        def scen(d):
            d["fault_instances"].append({"id": "f2", "fault": {
                "id": "fixture-register-change", "version": "0.1.0"}, "node": "bastion",
                "parameters": {}, "visibility": "hidden"})
            d["difficulty"]["score"] += 1
        self.edit_yaml("scenario.yaml", scen)
        def key(k):
            entry = dict(k["instances"][0], instance="f2", register_diff=diff)
            entry["sealed_check"] = dict(entry["sealed_check"],
                                         script="faults/fixture-register-change/checks/fixed.sh")
            k["instances"].append(entry)
        self.edit_yaml("gm/answer-key.yaml", key)

    def test_a_declared_absence_passes(self):
        self.register_fault([{"absent": True}])
        (self.scenario / self.HANDOUT).unlink()
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "bastion")["seed_files"].pop(
            "data-register.md"))
        self.redigest()
        self.assertTrue(model.register_absent(self.load().answer_key))

    def test_a_register_fault_unmapped_without_a_declared_absence_refused(self):
        self.register_fault([{"entry": "vet-core-owners", "field": "shared_with", "true": "a",
                              "handed_out": "b"}])
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "bastion")["seed_files"].pop(
            "data-register.md"))
        self.redigest()
        self.assertRefused("nodes[bastion].seed_files.data-register.md: missing (the bastion maps "
                           "data-register.md to governance.register")

    def test_a_declared_absence_with_the_handout_mapped_refused(self):
        self.register_fault([{"absent": True}])
        self.redigest()
        self.assertRefused("nodes[bastion].seed_files.data-register.md: mapped, but the answer "
                           "key declares the register absent",
                           "player/data-register.md: present, but the answer key declares the "
                           "register absent")

    def test_a_register_diff_against_the_true_register(self):
        self.register_fault([{"entry": "vet-core-nothing", "field": "where", "true": "a",
                              "handed_out": "b"},
                             {"entry": "vet-core-owners", "field": "tables", "true": "a",
                              "handed_out": "b"}])
        self.redigest()
        missing = self.assertRefused(
            "register_diff[0].entry: 'vet-core-nothing' is no entry of gm/data-register.yaml",
            "register_diff[1].field: 'tables' is not one of purpose, people, data, where, "
            "shared_with, kept_for")
        self.assertFalse([m for m in missing if "stale" in m], missing)


class TestGovernanceOnThirdParties(RegisterCopyTest):
    """No governance: location or outbox on a third party's node (master
    spec 10.2, spec D469): the customer's governance judges its own estate;
    what it sends a partner is an outbound flow."""

    P = "scenario.yaml: governance.classes.personal"
    WHY = ("partners-db is a third party's node: the customer's governance holds no location "
           "there; what it sends the partner is an outbound flow (master spec 10.2, spec D469)")

    def classes(self, change):
        self.edit_yaml("scenario.yaml", lambda d: change(d["governance"]["classes"]))

    def test_a_location_refused(self):
        self.classes(lambda c: c["personal"]["locations"].append("partners-db/partners"))
        self.assertRefused(f"{self.P}.locations: partners-db/partners: {self.WHY}")

    def test_an_outbox_refused(self):
        self.classes(lambda c: c["personal"]["outbound"][0].update(
            outbox="partners-db/partners/portal_outbox"))
        self.assertRefused(f"{self.P}.outbound[messaging].outbox: "
                           f"partners-db/partners/portal_outbox: {self.WHY}")

    def test_the_helper_counts_the_owners_shared_nodes(self):
        data = yaml.safe_load((self.scenario / "scenario.yaml").read_text())
        self.assertEqual(model.third_party_nodes(data, self.scenario), {"partners-db"})
        data["nodes"] += [
            {"name": "partners-backend", "brick": {"id": "scheduler", "version": "0.1.0"},
             "write_policy": "no-access"},
            {"name": "partners-api", "brick": {"id": "api", "version": "0.1.2"},
             "write_policy": "no-access"}]
        self.assertEqual(model.third_party_nodes(data),     # no left_out: the owners' route
                         {"partners-db", "partners-backend", "partners-api"})
        self.assertEqual(model.third_party_nodes({}), set())


class TestRegisterCoherenceRecord(RegisterCopyTest):
    """The register's digest of composition.yaml leaves out its top-level
    `coherence:` key and the lines indented under it, the record load-data
    rewrites; any other byte still makes it stale (build plan chunk 37;
    spec D465)."""

    STALE = ("generated_from: composition.yaml changed since the register was generated "
             "(its digest differs): stale register: regenerate with the data-register skill")
    BLOCK = "coherence:\n  run_at: '2026-11-04T09:30:00Z'\n  result: pass\n"

    def composition(self):
        return self.scenario / "composition.yaml"

    def edit(self, change):
        path = self.composition()
        path.write_text(change(path.read_text()))

    def test_the_record_added_keeps_it_current(self):
        original = self.composition().read_text()
        self.edit(lambda t: t + self.BLOCK)
        self.load()
        self.edit(lambda t: self.BLOCK + original)          # anywhere at the top level
        self.load()
        self.edit(lambda t: original.replace(
            "order:", "coherence: {run_at: 't', result: fail}\norder:"))
        self.load()

    def test_the_record_rewritten_by_load_data_keeps_it_current(self):
        coherence.record_composition(self.composition(), "2026-11-04T09:30:00Z", "pass")
        self.assertEqual(model.strict_load(self.composition().read_text())["coherence"],
                         {"run_at": "2026-11-04T09:30:00Z", "result": "pass"})
        self.load()
        coherence.record_composition(self.composition(), "2026-11-05T00:10:00Z", "fail")
        self.load()

    def test_any_other_byte_changed_makes_it_stale(self):
        coherence.record_composition(self.composition(), "t", "pass")
        for change in (lambda t: t.replace("records/portal}", "records/portal }", 1),
                       lambda t: t + "# edited after the record\n",
                       lambda t: t.replace("coherence:", "# a comment\ncoherence:"),
                       lambda t: t.replace("\n", "\n\n", 1)):
            with self.subTest(change=change):
                before = self.composition().read_text()
                self.edit(change)
                self.assertRefused(self.STALE)
                self.composition().write_text(before)
                self.load()

    def test_without_the_key_the_digest_is_the_files_bytes(self):
        path = self.composition()
        self.assertEqual(model.register_digest("composition.yaml", path),
                         model.file_digest(path))
        reg = self.register()
        self.assertEqual(reg["generated_from"]["composition.yaml"], model.file_digest(path))
        self.edit(lambda t: t + self.BLOCK)
        self.assertEqual(model.register_digest("composition.yaml", path),
                         reg["generated_from"]["composition.yaml"])
        self.assertNotEqual(model.file_digest(path), reg["generated_from"]["composition.yaml"])
        scenario = self.scenario / "scenario.yaml"        # any other input: its bytes
        scenario.write_text(scenario.read_text() + self.BLOCK)
        self.assertEqual(model.register_digest("scenario.yaml", scenario),
                         model.file_digest(scenario))
        self.assertIsNone(model.register_digest("composition.yaml", self.tmp / "none.yaml"))


class TestCoherenceSpan(unittest.TestCase):
    """The one finder of composition.yaml's `coherence:` record, shared by
    coherence.rewrite_record and the register's digest (spec D465)."""

    def span(self, text):
        return model.coherence_span(text.splitlines(keepends=True))

    def test_block_flow_and_absent(self):
        self.assertEqual(self.span("a: 1\ncoherence:\n  run_at: t\n\tresult: pass\nb: 2\n"),
                         (1, 4))
        self.assertEqual(self.span("coherence: {run_at: t, result: pass}\nb: 2\n"), (0, 1))
        self.assertEqual(self.span("coherence :\n  result: pass"), (0, 2))
        self.assertIsNone(self.span("a: 1\n  coherence: x\ncoherences: y\n# coherence: z\n"))
        self.assertIsNone(self.span(""))

    def test_ends_at_a_blank_line_or_a_top_level_line(self):
        self.assertEqual(self.span("coherence:\n  result: pass\n\n  x: 1\n"), (0, 2))
        self.assertEqual(self.span("coherence:\n  result: pass\n# c\n  x: 1\n"), (0, 2))


class TestRegisterRequired(RefusalAsserts, ScenarioCopyTest):
    """A played scenario listing domains: has a register; a fixture- one is
    exempt (spec D434)."""

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-clinic-load"
        shutil.copytree(FIXTURE_CLINIC_LOAD, self.scenario)

    def test_a_fixture_without_a_register_accepted(self):
        # governance: since chunk 27 (the clinic's), without its register
        self.assertNotIn("register", self.load().data["governance"])

    def test_a_played_scenario_without_one_refused(self):
        self.edit_yaml("scenario.yaml", lambda d: d.update(id="clinic-load"))
        self.edit_yaml("gm/answer-key.yaml", lambda d: d["scenario"].update(id="clinic-load"))
        self.assertRefused("scenario.yaml: governance.register: missing: a scenario listing "
                           "domains: hands the players a data register, generated with the "
                           "data-register skill")

    def test_a_handout_mapped_without_a_register_refused(self):
        (self.scenario / "player/data-register.md").write_text("# Register\n")
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "bastion")["seed_files"].update(
            {"data-register.md": "player/data-register.md"}))
        self.assertRefused("nodes[bastion].seed_files.data-register.md: a scenario without "
                           "governance.register hands the players no data register")


class TestPartsNodeCreates(V05ComposedTest):
    """model.node_creates counts a left-out partner's data.sql on the
    partners' node (chunk 29's (b)): it still runs there."""

    def test_a_left_out_partner_still_counted(self):
        record = yaml.safe_load((self.scenario / "composition.yaml").read_text())
        record["left_out"] = [{"domain": "fx-clinic", "producer": "partners/xlab",
                               "reason": "no partner nodes"}]
        (self.scenario / "composition.yaml").write_text(yaml.safe_dump(record))
        sc = self.load()
        partners = model.node_creates(self.scenario, sc.data, "partners-db", self.catalog_root)
        self.assertIn("domains/fx-clinic/producers/partners/xlab/data.sql", partners.sources)
        self.assertIn("xlab", partners.roles)



class TestFaultForms(V05CopyTest):
    """The three fault forms of chunk 36 (capture W5, Preflight corrections
    item 1; spec D459): a state script run on another node, a topology
    fault, a false alarm."""

    def elsewhere_fault(self, fid="fx-elsewhere", item=None, required=True, declared=True):
        """A state fault fid: inject/10-here.sh on the instance's node, then
        inject/20-there.sh on the node its parameter `feeder` names."""
        def change(d):
            d["injection"] = {"kind": "state", "stage": "after-data-load",
                              "scripts": ["inject/10-here.sh",
                                          item or {"script": "inject/20-there.sh",
                                                   "on": "feeder"}],
                              "run_as": "root"}
            if declared:
                d["parameters"] = {"feeder": {"description": "the node the report is rewritten on",
                                              "default": None, "required": required}}
        self.local_fault(fid, change)
        for name in ("10-here.sh", "20-there.sh"):
            path = self.scenario / "faults" / fid / "inject" / name
            path.parent.mkdir(exist_ok=True)
            path.write_text("#!/bin/sh\nexit 0\n")

    def plant_elsewhere(self, feeder, fid="fx-elsewhere"):
        self.instance("f9", fid, "db")
        self.scenario_yaml(lambda d: d["fault_instances"][-1].update(
            parameters={"feeder": feeder}))

    def fault_problems(self, fid):
        return "\n".join(model.check_fault_dir(self.scenario / "faults" / fid,
                                                catalog_root=model.REPO_ROOT))

    # (a) a state script run on another node

    def test_script_on_another_node_accepted(self):
        self.elsewhere_fault()
        self.plant_elsewhere("producer")
        self.assertEqual(self.fault_problems("fx-elsewhere"), "")
        sc = self.load()
        item = sc.faults["f9"].data["injection"]["scripts"][1]
        inst = next(i for i in sc.data["fault_instances"] if i["id"] == "f9")
        self.assertEqual(model.script_node(item, inst, sc.faults["f9"]), "producer")
        self.assertEqual(model.script_node("inject/10-here.sh", inst, sc.faults["f9"]), "db")

    def test_script_on_a_parameter_not_declared_refused(self):
        self.elsewhere_fault(declared=False)
        self.plant_elsewhere("producer")
        self.assertIn("injection.scripts[1].on: feeder is not a parameter of the fault",
                      self.fault_problems("fx-elsewhere"))
        self.assertRefused("injection.scripts[1].on: feeder is not a parameter of the fault")

    def test_script_on_a_parameter_not_required_refused(self):
        self.elsewhere_fault(required=False)
        self.plant_elsewhere("producer")
        self.assertRefused("injection.scripts[1].on: parameter feeder is not required "
                           "(required: true)")

    def test_script_on_a_value_naming_no_node_refused(self):
        self.elsewhere_fault()
        self.plant_elsewhere("nowhere")
        self.assertRefused(f"{self.S}: fault_instances[f9].parameters.feeder: nowhere is not a "
                           "node of the topology (fault fx-elsewhere runs inject/20-there.sh on "
                           "it)")

    def test_script_on_a_node_whose_brick_applies_to_omits_refused(self):
        self.elsewhere_fault()
        self.plant_elsewhere("lab-api")
        self.assertRefused(f"{self.S}: fault_instances[f9].parameters.feeder: lab-api runs api "
                           "0.1.2, which fault fx-elsewhere does not apply to")

    def test_script_item_malformed_refused(self):
        self.elsewhere_fault(item={"on": "feeder", "as": "postgres"})
        problems = self.fault_problems("fx-elsewhere")
        self.assertIn("injection.scripts[1]: as: not a key of a script item", problems)
        self.assertIn("injection.scripts[1].script: missing", problems)

    def test_a_missing_script_file_on_another_node_refused(self):
        self.elsewhere_fault(item={"script": "inject/30-gone.sh", "on": "feeder"})
        self.assertIn("faults/fx-elsewhere/inject/30-gone.sh: missing file",
                      self.fault_problems("fx-elsewhere"))

    # a sealed check run on another node (v1.1 capture W3 §10.6, spec D715)

    def check_elsewhere(self, on="feeder", **kwargs):
        self.elsewhere_fault(**kwargs)
        self.edit_yaml("faults/fx-elsewhere/fault.yaml",
                       lambda d: d["sealed_check"].update(on=on))

    def test_sealed_check_on_another_node_accepted(self):
        self.check_elsewhere()
        self.plant_elsewhere("producer")
        self.assertEqual(self.fault_problems("fx-elsewhere"), "")
        sc = self.load()
        inst = next(i for i in sc.data["fault_instances"] if i["id"] == "f9")
        self.assertEqual(model.check_node(inst, sc.faults["f9"]), "producer")
        f1 = next(i for i in sc.data["fault_instances"] if i["id"] == "f1")
        self.assertEqual(model.check_node(f1, sc.faults["f1"]), f1["node"])   # no on:

    def test_sealed_check_on_refused_as_a_scripts_on(self):
        for kwargs, on, fragment in (
                ({"declared": False}, "feeder", "sealed_check.on: feeder is not a parameter of "
                                                "the fault (the parameter whose value names the "
                                                "node the sealed check runs on)"),
                ({"required": False}, "feeder", "sealed_check.on: parameter feeder is not "
                                                "required (required: true): the node the sealed "
                                                "check runs on is the instance's choice"),
                ({}, "", "sealed_check.on: missing (the fault parameter naming the node the "
                         "sealed check runs on)")):
            with self.subTest(fragment=fragment):
                shutil.rmtree(self.scenario / "faults" / "fx-elsewhere", ignore_errors=True)
                self.check_elsewhere(on=on, **kwargs)
                self.assertIn(fragment, self.fault_problems("fx-elsewhere"))

    def test_sealed_check_on_unquoted_refused(self):
        self.check_elsewhere()
        path = self.scenario / "faults" / "fx-elsewhere" / "fault.yaml"
        path.write_text(path.read_text().replace("'on': feeder", "on: feeder"))
        self.assertIn('sealed_check: a key YAML read as true: a bare on: is a boolean; write '
                      '"on": <parameter>', self.fault_problems("fx-elsewhere"))

    def test_sealed_check_on_a_value_naming_no_node_refused(self):
        self.check_elsewhere()
        self.edit_yaml("faults/fx-elsewhere/fault.yaml", lambda d: d["injection"].update(
            scripts=["inject/10-here.sh"]))
        self.plant_elsewhere("nowhere")
        self.assertRefused(f"{self.S}: fault_instances[f9].parameters.feeder: nowhere is not a "
                           "node of the topology (fault fx-elsewhere runs its sealed check on "
                           "it)")

    def test_sealed_check_on_a_node_whose_brick_applies_to_omits_refused(self):
        self.check_elsewhere()
        self.plant_elsewhere("lab-api")
        self.assertRefused(f"{self.S}: fault_instances[f9].parameters.feeder: lab-api runs api "
                           "0.1.2, which fault fx-elsewhere does not apply to (it runs its "
                           "sealed check there")

    # (b) a topology fault

    def topology_fault(self, fid="fx-absent", **extra):
        def change(d):
            d["option_absent"] = "monitoring"
            d["injection"] = {"kind": "topology", "stage": "seed", "run_as": "root"}
            d["injection"].update(extra)
        self.local_fault(fid, change)

    def test_topology_fault_with_option_absent_accepted(self):
        self.topology_fault()
        self.on_node("db", lambda n: n.pop("options"))
        self.instance("f9", "fx-absent", "db")
        self.edit_yaml("gm/answer-key.yaml", lambda d: d.update(blind_monitoring=[
            {"node": "exporter", "database": "db", "why": "db has no role (f9)"}]))
        self.assertEqual(self.fault_problems("fx-absent"), "")
        self.assertEqual(self.load().faults["f9"].data["injection"]["kind"], "topology")

    def test_topology_fault_without_option_absent_refused(self):
        self.topology_fault()
        self.edit_yaml("faults/fx-absent/fault.yaml", lambda d: d.pop("option_absent"))
        self.assertIn("injection.kind: topology, but the fault has no option_absent",
                      self.fault_problems("fx-absent"))

    def test_topology_fault_with_material_or_a_late_stage_refused(self):
        self.topology_fault(stage="after-data-load", scripts=["inject/10-plant.sh"],
                            seed_changes=[{"file": "postgresql.conf", "change": "x"}],
                            parameter_changes=[])
        problems = self.fault_problems("fx-absent")
        self.assertIn("injection.stage: after-data-load, but a topology fault is planted at "
                      "render (seed)", problems)
        for key in ("seed_changes", "scripts", "parameter_changes"):
            self.assertIn(f"injection.{key}: a topology fault has none", problems)

    def test_topology_fault_on_a_node_choosing_the_option_refused(self):
        self.topology_fault()
        self.instance("f9", "fx-absent", "db")
        self.assertRefused("fault fx-absent plants the absence of option monitoring, which node "
                           "db chooses")

    # (c) a false alarm

    K = "gm/answer-key.yaml"

    def false_alarm(self, resolution="report", entry=True, issue="I9"):
        self.scenario_yaml(lambda d: d["issues"].append(
            {"id": "I9", "complaint": "The external lab is slow.",
             "expected_resolution": resolution, "covers": []}))
        if entry:
            self.edit_yaml(self.K, lambda k: k.update(false_alarms=[{
                "issue": issue,
                "why": "each send-out was answered within its one-to-five-day turnaround",
                "evidence": [{"where": "node:db", "source": "lab_send_outs",
                              "how": "SELECT due_by, answered_at FROM lab_send_outs",
                              "shows": "every answer before its due_by"}],
                "acceptable": "the players report no fault behind it, citing the turnaround"}]))

    def test_false_alarm_accepted(self):
        self.false_alarm()
        sc = self.load()
        self.assertEqual(sc.answer_key["false_alarms"][0]["issue"], "I9")
        self.assertEqual(sc.data["difficulty"]["score"], len(sc.data["fault_instances"]))
        self.assertEqual(model.false_alarm_ids(sc.answer_key), {"I9"})

    def test_covers_nothing_without_a_false_alarms_entry_refused(self):
        self.false_alarm(entry=False)
        self.assertRefused(f"{self.S}: issues[I9].covers: [], but gm/answer-key.yaml's "
                           "false_alarms: has no entry for it")

    def test_covers_nothing_with_another_resolution_refused(self):
        self.false_alarm(resolution="fix")
        self.assertRefused(f"{self.S}: issues[I9].expected_resolution: fix, but the issue covers "
                           "nothing (covers: []), a false alarm, which expects report")

    def test_false_alarms_entry_for_an_issue_covering_a_fault_refused(self):
        self.false_alarm(issue="I1")
        self.assertRefused(f"{self.K}: false_alarms[I1].issue: issue I1 covers ['f1']: a false "
                           "alarm covers nothing",
                           f"{self.S}: issues[I9].covers: [], but gm/answer-key.yaml's "
                           "false_alarms: has no entry for it")

    def test_false_alarms_entry_for_no_issue_refused(self):
        self.false_alarm(issue="I8")
        self.assertRefused(f"{self.K}: false_alarms[I8].issue: I8 is not an issue of "
                           "scenario.yaml")

    def test_false_alarms_entry_twice_refused(self):
        self.false_alarm()
        self.edit_yaml(self.K, lambda k: k["false_alarms"].append(dict(k["false_alarms"][0])))
        self.assertRefused(f"{self.K}: false_alarms[I9]: more than one entry for issue I9")

    def test_false_alarms_entry_items_checked(self):
        self.false_alarm()
        def change(k):
            entry = k["false_alarms"][0]
            entry.pop("why")
            entry["evidence"][0]["where"] = "node:nowhere"
        self.edit_yaml(self.K, change)
        self.assertRefused(f"{self.K}: false_alarms[I9].why: missing",
                           f"{self.K}: false_alarms[I9].evidence[0].where: node:nowhere: nowhere "
                           "is not a node of the topology")

    def test_false_alarms_empty_refused(self):
        self.edit_yaml(self.K, lambda k: k.update(false_alarms=[]))
        self.assertRefused(f"{self.K}: false_alarms: empty")


# --- v0.6: the format and the loader (build plan chunk 3; master spec 6.1 to
# --- 6.10, 7.6; capture W1 items 0, 1, 4 and 5 of specs/versions/v0.6/wave-log.md)

FIXTURE_V06 = FIXTURES / "fixture-v06-refusals"


class TestV06Templates(unittest.TestCase):
    """Every template carries every v0.6 item (chunk 3, Done when), each key
    optional in wave 1 but base: (W1 item 0)."""

    def test_scenario_template(self):
        schema = model.template_schema("scenario.yaml")
        node = schema.fields["nodes"].child.item
        for key in ("description", "site", "users"):
            self.assertTrue(node.fields[key].optional, key)
        self.assertTrue(node.fields["users"].allow_empty)
        self.assertEqual(set(node.fields["users"].child.item.fields), {"who", "database", "role"})
        inst = schema.fields["fault_instances"].child.item
        admitted = inst.fields["admitted"]
        self.assertTrue(admitted.optional)
        for key in ("by", "title", "text", "from"):
            self.assertFalse(admitted.child.fields[key].optional, key)
        self.assertTrue(admitted.child.fields["until"].optional)
        text = (model.TEMPLATES_DIR / "scenario.yaml").read_text()
        for item in ("network-overview.md: player/network-overview.md", "docs, reports or status",
                     "comment line directly above it"):
            self.assertIn(item, " ".join(text.replace("#", " ").split()))

    def test_answer_key_template(self):
        inst = model.template_schema("answer-key.yaml").fields["instances"].child.item
        diff = inst.fields["overview_diff"]
        self.assertTrue(diff.optional)
        self.assertFalse(diff.child.item.fields["node"].optional)
        self.assertFalse(diff.child.item.fields["field"].optional)

    def test_fault_template(self):
        schema = model.template_schema("fault.yaml")
        fake = schema.fields["aging"].child.fields["fake"]
        self.assertTrue(fake.optional)
        self.assertFalse(fake.child.fields["support"].optional)
        self.assertFalse(fake.child.fields["reason"].optional)
        for key in ("tail_minimum", "tail_covers", "plant_in", "fill"):
            self.assertTrue(fake.child.fields[key].optional, key)
        history = schema.fields["history"]
        self.assertTrue(history.optional)
        self.assertFalse(history.child.item.fields["kind"].optional)
        change = schema.fields["injection"].child.fields["seed_changes"].child.item
        self.assertTrue(change.fields["lines"].optional)
        self.assertIn("docs-overview-", (model.TEMPLATES_DIR / "fault.yaml").read_text())

    def test_brick_template_requires_base(self):
        base = model.template_schema("brick.yaml").fields["base"]
        self.assertFalse(base.optional)
        self.assertEqual(set(base.child.fields), {"os", "version"})

    def test_domain_and_overview_templates(self):
        self.assertFalse(model.template_schema("domain.yaml").fields["overview"].optional)
        overview = model.template_schema("overview.yaml")
        self.assertEqual(set(overview.fields["roles"].child.item.fields),
                         {"role", "who", "reads", "writes"})
        self.assertEqual(set(overview.fields["jobs"].child.item.fields), {"job", "what"})

    def test_every_template_loads(self):
        for name in ("scenario.yaml", "answer-key.yaml", "fault.yaml", "brick.yaml",
                     "domain.yaml", "overview.yaml"):
            with self.subTest(template=name):
                self.assertIsInstance(model.strict_load(
                    (model.TEMPLATES_DIR / name).read_text()), dict)


class FaultDirTest(unittest.TestCase):
    """A fault folder copied from the catalogue, changed, then checked."""

    FAULT = "pg-standby-apply-delay"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="gmctl-test-")
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name) / "faults" / self.FAULT
        shutil.copytree(REPO_ROOT / "faults" / self.FAULT, self.dir)

    def edit(self, change):
        path = self.dir / "fault.yaml"
        data = yaml.safe_load(path.read_text())
        change(data)
        path.write_text(yaml.safe_dump(data, sort_keys=False))

    def problems(self):
        return "\n".join(model.check_fault_dir(self.dir, catalog_root=REPO_ROOT))

    def assertAccepted(self):
        self.assertEqual(self.problems(), "")

    def assertProblems(self, *fragments):
        text = self.problems()
        for fragment in fragments:
            self.assertIn(fragment, text)

    def fake(self, **fake):
        self.edit(lambda d: d["aging"].update(fake=fake))

    def history(self, entries, **fake):
        def change(d):
            d["history"] = entries
            if fake:
                d["aging"]["fake"] = fake
        self.edit(change)


class TestFakeAgingShape(FaultDirTest):
    """aging.fake (master spec 6.3, 6.9, 6.10; W1 item 4)."""

    L = "faults/pg-standby-apply-delay/fault.yaml: aging.fake"

    def test_unassessed_accepted_and_read_as_none(self):
        self.assertAccepted()
        self.assertIsNone(model.fault_fake_aging(yaml.safe_load(
            (self.dir / "fault.yaml").read_text())))

    def test_tail_only_accepted_and_read(self):
        self.history([{"kind": "none"}], support="tail-only", reason="genuine in the tail only",
                     tail_minimum="2h", tail_covers=["12:00"], plant_in="tail",
                     fill={"emulate": ["held-snapshot"]})
        self.assertAccepted()
        fake = model.fault_fake_aging(yaml.safe_load((self.dir / "fault.yaml").read_text()))
        self.assertEqual(fake, model.FakeAging("tail-only", "genuine in the tail only", 7200,
                                               ("12:00",), "tail", ("held-snapshot",)))

    def test_real_only_defaults(self):
        self.fake(support="real-only", reason="cannot be faked")
        self.assertAccepted()
        fake = model.fault_fake_aging(yaml.safe_load((self.dir / "fault.yaml").read_text()))
        self.assertEqual((fake.plant_in, fake.emulate, fake.tail_minimum, fake.tail_covers),
                         ("any", (), None, ()))
        with self.assertRaises(Exception):
            fake.support = "supported"               # frozen

    def test_support_and_reason_required(self):
        self.fake(tail_minimum="2h")
        self.assertProblems(f"{self.L}.support: missing", f"{self.L}.reason: missing or empty")

    def test_support_outside_the_list_refused(self):
        self.fake(support="partial", reason="x")
        self.assertProblems(f"{self.L}.support: 'partial' is not one of supported, tail-only, "
                            "real-only")

    def test_tail_keys_only_on_tail_only(self):
        self.history([{"kind": "none"}], support="supported", reason="x", tail_minimum="2h",
                     tail_covers=["12:00"])
        self.assertProblems(f"{self.L}.tail_minimum: only on a tail-only fault (support "
                            "supported; master spec 6.10)",
                            f"{self.L}.tail_covers: only on a tail-only fault")

    def test_tail_only_needs_the_tail_one_way(self):
        self.history([{"kind": "none"}], support="tail-only", reason="x")
        self.assertProblems(f"{self.L}: support tail-only, but neither tail_minimum, tail_covers "
                            "nor plant_in: tail says how it needs the tail")

    def test_malformed_values_refused(self):
        self.history([{"kind": "none"}], support="tail-only", reason="x", tail_minimum="2 hours",
                     tail_covers=[720, "25:00"], plant_in="anywhere", fill={"emulate": "x"},
                     extra=1)
        self.assertProblems(f"{self.L}.tail_minimum: ", f"{self.L}.tail_covers: 720 is not a "
                            'quoted "HH:MM"', "(unquoted, YAML reads HH:MM as a number)",
                            f"{self.L}.tail_covers: '25:00' is not", f"{self.L}.plant_in: "
                            "'anywhere' is not any or tail", f"{self.L}.fill.emulate: not a list",
                            f"{self.L}: extra: not a key of aging.fake")


class TestHistoryShape(FaultDirTest):
    """history: (master spec 6.3, 6.9, 6.10; W1 item 4)."""

    L = "faults/pg-standby-apply-delay/fault.yaml: history"

    def test_mandatory_on_supported_and_tail_only(self):
        for support in ("supported", "tail-only"):
            with self.subTest(support=support):
                self.fake(support=support, reason="x", tail_minimum="1h") \
                    if support == "tail-only" else self.fake(support=support, reason="x")
                self.assertProblems(f"{self.L}: missing or empty, but aging.fake.support is "
                                    f"{support}: the history signature is mandatory unless "
                                    "real-only")

    def test_empty_refused(self):
        self.history([], support="supported", reason="x")
        self.assertProblems(f"{self.L}: missing or empty, but aging.fake.support is supported")

    def test_optional_on_real_only(self):
        self.fake(support="real-only", reason="x")
        self.assertAccepted()

    def test_every_kind_accepted_and_read(self):
        entries = [
            {"kind": "counter_per_call", "series": 'node_cpu{node="{INSTANCE_NODE}"}',
             "key": "orders.lookup", "per_call": 0.067, "node": "producer"},
            {"kind": "gauge_sawtooth", "series": "pg_wal_size", "period": "1h",
             "amplitude": 3, "phase": "0s"},
            {"kind": "gauge_before", "series": "pg_replication_lag", "value": 0},
            {"kind": "daily_spike", "series": "pg_locks", "at": "03:00", "duration": "10m",
             "value": 40},
            {"kind": "remove", "series": 'up{job="exporter"}', "suppressed_by": ["pg-hba-trust"]},
            {"kind": "queue", "key": "orders.lookup", "service": {"median": 0.01, "sigma": 0.3}},
            {"kind": "queue", "key": "orders.close", "lock": {"median": 2, "sigma": 0.2,
                                                              "blocks": ["orders.lookup"]}},
        ]
        self.history(entries, support="supported", reason="x")
        self.assertAccepted()
        history = model.fault_history(yaml.safe_load((self.dir / "fault.yaml").read_text()))
        self.assertEqual(len(history), 7)
        self.assertEqual(history[0], model.HistoryEntry(
            "counter_per_call", {"series": 'node_cpu{node="{INSTANCE_NODE}"}',
                                 "key": "orders.lookup", "per_call": 0.067, "node": "producer"},
            ()))
        self.assertEqual(history[4].suppressed_by, ("pg-hba-trust",))
        self.assertNotIn("suppressed_by", history[4].fields)

    def test_none_is_the_only_entry(self):
        self.history([{"kind": "none"}, {"kind": "remove", "series": "up"}],
                     support="supported", reason="x")
        self.assertProblems(f"{self.L}: kind none is the list's only entry")

    def test_kinds_and_fields_refused(self):
        self.history([{"kind": "spike"}, {"series": "x"},
                      {"kind": "counter_per_call", "series": "x", "per_call": "0.1",
                       "colour": "red"},
                      {"kind": "gauge_sawtooth", "series": "x", "period": 3600,
                       "amplitude": 1},
                      {"kind": "daily_spike", "series": "x", "at": "3am", "duration": "1m",
                       "value": 1},
                      {"kind": "queue", "key": "k", "service": {"median": 1, "sigma": 1},
                       "lock": {"median": 1, "sigma": 1, "blocks": ["a"]}},
                      {"kind": "queue", "key": "k", "lock": {"median": "1", "sigma": 1}},
                      {"kind": "remove", "series": "x", "suppressed_by": "pg-hba-trust"}],
                     support="supported", reason="x")
        self.assertProblems(f"{self.L}[0].kind: 'spike' is not one of", f"{self.L}[1].kind: "
                            "missing", f"{self.L}[2].key: missing (kind counter_per_call)",
                            f"{self.L}[2].per_call: '0.1' is not a number (measured",
                            f"{self.L}[2].colour: not a field of kind counter_per_call",
                            f"{self.L}[3].period: ", f"{self.L}[4].at: '3am' is not a quoted "
                            '"HH:MM"', f"{self.L}[5]: kind queue takes exactly one of service "
                            "and lock (service, lock given)", f"{self.L}[6].lock.median: '1' is "
                            "not a number", f"{self.L}[6].lock.blocks: not a non-empty list",
                            f"{self.L}[7].suppressed_by: not a non-empty list of fault ids")

    def test_placeholders_name_a_parameter_or_the_instance_node(self):
        def change(d):
            d["parameters"] = {"slow-key": {"description": "x", "default": None,
                                            "required": True}}
            d["aging"]["fake"] = {"support": "supported", "reason": "x"}
            d["history"] = [{"kind": "counter_per_call", "series": 'cpu{node="{INSTANCE_NODE}"}',
                             "key": "{SLOW_KEY}", "per_call": 1, "node": "{TARGET}"}]
        self.edit(change)
        self.assertProblems(f"{self.L}[0].node: {{TARGET}} names no parameter of the fault (nor "
                            "{INSTANCE_NODE}")
        self.assertNotIn("{SLOW_KEY}", self.problems())
        self.assertNotIn("INSTANCE_NODE} names", self.problems())


class TestDocumentationFamily(FaultDirTest):
    """Family documentation, ids docs-overview-* (master spec 6.3)."""

    def overview_fault(self, fid="docs-overview-backups-claimed", family="documentation",
                       bricks=("bastion",)):
        new = self.dir.parent / fid
        self.dir.rename(new)
        self.dir = new
        def change(d):
            d["id"], d["family"] = fid, family
            d["applies_to"]["bricks"] = [{"id": b, "versions": ["0.5.0"]} for b in bricks]
            d["injection"]["seed_changes"] = [{"file": "network-overview.md",
                                               "change": "the machines' backups claimed"}]
        self.edit(change)

    def test_a_network_overview_fault_accepted(self):
        self.overview_fault()
        self.assertAccepted()

    def test_the_family_without_the_id_refused(self):
        self.overview_fault(fid="overview-backups")
        self.assertProblems("fault.yaml: id: 'overview-backups' is not docs-overview-<what>")

    def test_the_id_or_the_change_without_the_family_refused(self):
        self.overview_fault(family="backups")
        self.assertProblems("fault.yaml: family: 'backups', but id docs-overview-backups-claimed: "
                            "a network-overview fault is family documentation")

    def test_another_brick_or_change_refused(self):
        self.overview_fault(bricks=("bastion", "postgres"))
        self.edit(lambda d: d["injection"]["seed_changes"].append(
            {"file": "README.md", "change": "x"}))
        self.assertProblems("applies_to.bricks: bastion, postgres: a documentation fault is on "
                            "the bastion alone",
                            "injection.seed_changes: a documentation fault changes "
                            "network-overview.md, the bastion's handout, and nothing else")


class TestDeclaredLinesShape(FaultDirTest):
    """seed_changes[].lines in a definition (master spec 6.3; spec D521)."""

    L = "faults/pg-standby-apply-delay/fault.yaml: injection.seed_changes[0].lines"

    def lines(self, value, file=None):
        def change(d):
            d["injection"]["seed_changes"][0]["lines"] = value
            if file:
                d["injection"]["seed_changes"][0]["file"] = file
        self.edit(change)

    def test_the_catalogue_faults_declare_theirs(self):
        for fid, line in (("pg-archive-command-silent",
                           "archive_command = 'vault-post wal %p %f || true'"),
                          ("governance-statement-log-personal", "log_statement = 'all'"),
                          ("pg-standby-apply-delay", "recovery_min_apply_delay = '1h'"),
                          ("grafana-alert-for-too-long", "for: 2h")):
            with self.subTest(fault=fid):
                data = yaml.safe_load((REPO_ROOT / "faults" / fid / "fault.yaml").read_text())
                self.assertEqual(data["injection"]["seed_changes"][0]["lines"], [line])

    def test_malformed_refused(self):
        self.lines("recovery_min_apply_delay = '1h'")
        self.assertProblems(f"{self.L}: not a non-empty list of the literal lines")
        self.lines([3, ""])
        self.assertProblems(f"{self.L}[0]: 3 is not a non-empty line", f"{self.L}[1]: ''")

    def test_a_placeholder_naming_no_parameter_refused(self):
        self.lines(["recovery_min_apply_delay = '{DELAY}'"])
        self.assertProblems(f"{self.L}[0]: {{DELAY}} names no parameter of the fault")

    def test_never_on_a_generated_handout(self):
        for handout in ("data-register.md", "network-overview.md"):
            with self.subTest(file=handout):
                self.lines(["x"], file=handout)
                self.assertProblems(f"{self.L}: {handout} is a generated handout, whose changes "
                                    "the answer key's diffs carry: no lines:")


class TestBrickBase(unittest.TestCase):
    """base: (master spec 6.4, 6.9; W1 item 1)."""

    L = "bricks/bastion/brick.yaml"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="gmctl-test-")
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name) / "bricks" / "bastion"
        shutil.copytree(REPO_ROOT / "bricks" / "bastion", self.dir)

    def base(self, value=None, drop=False):
        path = self.dir / "brick.yaml"
        data = yaml.safe_load(path.read_text())
        data.pop("base", None)
        if not drop:
            data["base"] = value
        path.write_text(yaml.safe_dump(data, sort_keys=False))
        return "\n".join(model.check_brick_dir(self.dir))

    def test_accepted(self):
        self.assertEqual(self.base({"os": "Debian GNU/Linux", "version": "13"}), "")

    def test_missing_refused(self):
        self.assertIn(f"{self.L}: base: missing", self.base(drop=True))

    def test_an_unquoted_version_refused(self):
        self.assertIn(f"{self.L}: base.version: 13 is not a non-empty string (quote it",
                      self.base({"os": "Debian GNU/Linux", "version": 13}))

    def test_other_shapes_refused(self):
        self.assertIn(f"{self.L}: base: not a map", self.base("Debian 13"))
        text = self.base({"os": "", "version": "13", "arch": "amd64"})
        self.assertIn(f"{self.L}: base: arch: not a key of base (os and version only)", text)
        self.assertIn(f"{self.L}: base.os: '' is not a non-empty string", text)


class V06CopyTest(RefusalAsserts, ScenarioCopyTest):
    """Each test works on a fresh copy of fixture-v06-refusals: a scheduler
    node (aging 16h), a partner with a status page and no node, partners.md
    mapped; f1 declaring random_page_cost = {COST} (its default 4.0), f2 a
    state fault planted at handover-6h whose incident the partner admits
    from handover-6h to handover-2h, f3 declaring timezone_offset: {OFFSET}
    (the instance's -2) in jobs.yaml."""

    S = "scenario.yaml"

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-v06-refusals"
        shutil.copytree(FIXTURE_V06, self.scenario)

    def scenario_yaml(self, change):
        self.edit_yaml(self.S, change)

    def instance(self, data, iid):
        return next(i for i in data["fault_instances"] if i["id"] == iid)

    def admitted(self, **change):
        def edit(d):
            entry = self.instance(d, "f2")["admitted"]
            for key, value in change.items():
                if value is None:
                    entry.pop(key, None)
                else:
                    entry[key] = value
        self.scenario_yaml(edit)

    def replace_in(self, relpath, old, new):
        path = self.scenario / relpath
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new))


class TestV06Fixture(unittest.TestCase):

    def test_fixture_loads(self):
        sc = model.load_scenario(FIXTURE_V06)
        self.assertEqual(sc.id, "fixture-v06-refusals")
        self.assertEqual(sc.node("bastion")["seed_files"]["partners.md"], "player/partners.md")

    def test_admitted_incidents(self):
        sc = model.load_scenario(FIXTURE_V06)
        self.assertEqual(model.admitted_incidents(sc), (model.Admitted(
            instance="f2", by="northfield-lab", partner="Northfield Veterinary Laboratories",
            anchor="northfield-veterinary-laboratories", title="Slower result look-ups",
            text="Look-ups of past results are slower than usual. Our engineers are working "
                 "on it.", start="handover-6h", end="handover-2h", start_before=6 * 3600,
            end_before=2 * 3600),))

    def test_fake_aging_and_history(self):
        sc = model.load_scenario(FIXTURE_V06)
        self.assertEqual([model.fault_fake_aging(sc.faults[i].data).support
                          for i in ("f1", "f2", "f3")], ["tail-only", "supported", "real-only"])
        self.assertEqual(model.fault_history(sc.faults["f1"].data),
                         (model.HistoryEntry("none", {}, ()),))
        self.assertIsNone(model.fault_history(sc.faults["f3"].data))
        self.assertIsNone(model.instance_history(sc, "f3"))
        raw = model.fault_history(sc.faults["f2"].data)
        self.assertEqual(raw[0].fields["series"],
                         'pg_stat_user_tables_seq_scan{instance="{INSTANCE_NODE}",'
                         'relname="{TABLE_NAME}"}')
        resolved = model.instance_history(sc, "f2")
        self.assertEqual(resolved[0].fields["series"],
                         'pg_stat_user_tables_seq_scan{instance="db",relname="orders"}')
        self.assertEqual(resolved[1].fields["series"], 'up{job="shop-index-advisor"}')
        self.assertEqual(resolved[1].suppressed_by, ("fixture-random-page-cost",))
        self.assertEqual(resolved[0].fields["per_call"], 1)
        with self.assertRaises(KeyError):
            model.instance_history(sc, "f9")

    def test_line_found(self):
        copy = ["# random_page_cost = 4.0", "random_page_cost\t=  4.0\t# f1",
                "log_min_duration_statement = 250 -- slow", "x = 4.05"]
        self.assertTrue(model.line_found("random_page_cost = 4.0", copy))
        self.assertTrue(model.line_found("  random_page_cost   =   4.0 ", copy))
        self.assertTrue(model.line_found("log_min_duration_statement = 250", copy))
        self.assertFalse(model.line_found("x = 4.0", copy))      # 4.05 continues, no comment
        self.assertFalse(model.line_found("random_page_cost = 1.1", copy))
        self.assertTrue(model.line_found("# random_page_cost = 4.0", copy))
        self.assertEqual(model.resolve_placeholders("a {COST} {NONE} {{customer_timezone}}",
                                                    {"COST": 4, "NONE": None}),
                         "a 4 {NONE} {{customer_timezone}}")

    def test_reserved_routes(self):
        # v1.2 (master spec 9) adds console, the Fogbank console's, and panel
        self.assertEqual(model.RESERVED_WEB_ROUTES,
                         ("docs", "reports", "status", "console", "panel"))


class TestAdmittedRefusals(V06CopyTest):
    """admitted: (master spec 6.9, 6.10, 7.6; spec D522)."""

    A = "scenario.yaml: fault_instances[f2].admitted"

    def test_without_until_accepted(self):
        self.admitted(until=None)
        incident = model.admitted_incidents(self.load())[0]
        self.assertEqual((incident.end, incident.end_before), (None, None))

    def test_from_t0_read_as_none(self):
        self.scenario_yaml(lambda d: self.instance(d, "f2").update(plant_at="T0"))
        self.admitted(**{"from": "T0"})
        self.assertIsNone(model.admitted_incidents(self.load())[0].start_before)

    def test_by_not_a_third_party_refused(self):
        self.admitted(by="cold-storage")
        self.assertRefused(f"{self.A}.by: 'cold-storage' is not a third_parties: entry")

    def test_by_a_third_party_without_player_doc_refused(self):
        def change(d):
            d["third_parties"].append({"id": "authority", "name": "The Authority",
                                       "stands_for": "x", "role": "outbound", "nodes": [],
                                       "hostname": "authority"})
            self.instance(d, "f2")["admitted"]["by"] = "authority"
        self.scenario_yaml(change)
        self.assertRefused(f"{self.A}.by: third party authority has no player_doc: only a "
                           "partner with a player document has a status page")

    def test_title_and_text_non_empty(self):
        self.admitted(title=" ", text=None)
        self.assertRefused(f"{self.A}.title: missing or empty", f"{self.A}.text: missing")

    def test_from_not_a_moment_refused(self):
        self.admitted(**{"from": "handover-90m"})
        self.assertRefused(f"{self.A}.from: 'handover-90m' is not T0 or handover-<N>h")

    def test_from_before_the_planting_refused(self):
        self.admitted(**{"from": "handover-7h"})
        self.assertRefused(f"{self.A}.from: handover-7h is before the instance's planting "
                           "(handover-6h): a partner admits the incident its fault causes, never "
                           "before it is planted")
        self.admitted(**{"from": "T0"})
        self.assertRefused(f"{self.A}.from: T0 is before the instance's planting (handover-6h)")

    def test_from_before_t0_refused(self):
        self.scenario_yaml(lambda d: self.instance(d, "f2").update(plant_at="T0"))
        self.admitted(**{"from": "handover-17h"}, until=None)
        self.assertRefused(f"{self.A}.from: handover-17h is before the instance's planting (T0)")

    def test_until_not_after_from_refused(self):
        for until in ("handover-6h", "handover-8h", "T0"):
            with self.subTest(until=until):
                self.admitted(until=until)
                self.assertRefused(f"{self.A}.until: {until} is not after from (handover-6h)")

    def test_until_not_a_moment_refused(self):
        self.admitted(until="handover")
        self.assertRefused(f"{self.A}.until: 'handover' is not T0 or handover-<N>h")

    def test_unknown_key_and_missing_ones_refused(self):
        self.admitted(by=None, to="handover-1h")
        self.assertRefused(f"{self.A}.by: missing", f"{self.A}: to: not a key of admitted")


class TestPartnersPage(V06CopyTest):
    """O251 (master spec 6.10; formats.md "Partners"; spec D486; W1 item 5)."""

    P = "scenario.yaml: nodes[bastion].seed_files.partners.md"

    def test_player_doc_without_partners_md_refused(self):
        self.scenario_yaml(lambda d: self.node(d, "bastion")["seed_files"].pop("partners.md"))
        self.assertRefused(f"{self.P}: missing: third parties carry a player_doc, but the bastion "
                           'maps no partners.md (formats.md "Partners"; spec D486)')

    def test_partners_md_without_player_doc_refused(self):
        def change(d):
            d["third_parties"][0].pop("player_doc")
            d["fault_instances"][1].pop("admitted")
        self.scenario_yaml(change)
        self.assertRefused(f"{self.P}: the bastion maps partners.md, but no third party carries a "
                           'player_doc (formats.md "Partners"; spec D486)')

    def test_partners_md_without_third_parties_refused(self):
        def change(d):
            d.pop("third_parties")
            d["fault_instances"][1].pop("admitted")
        self.scenario_yaml(change)
        self.assertRefused(f"{self.P}: the bastion maps partners.md, but no third party carries a "
                           "player_doc")

    def test_another_path_refused(self):
        (self.scenario / "player" / "partners.md").rename(self.scenario / "player" / "lab.md")
        self.scenario_yaml(lambda d: self.node(d, "bastion")["seed_files"].update(
            {"partners.md": "player/lab.md"}))
        self.assertRefused(f'{self.P}: player/lab.md, not player/partners.md (formats.md '
                           '"Partners"; spec D486)')


class TestReservedRoutes(V06CopyTest):
    """Reserved route names (master spec 6.1, 6.10)."""

    def test_each_reserved_name_refused(self):
        for route in model.RESERVED_WEB_ROUTES:
            with self.subTest(route=route):
                self.scenario_yaml(lambda d: self.node(d, "bastion")["parameters"].update(
                    web_routes={route: "db:5432"}))
                self.assertRefused(f"scenario.yaml: nodes[bastion].parameters.web_routes.{route}: "
                                   f"{route} is a reserved route name: /docs/, /reports/, "
                                   "/status/, /console/, /panel/ are the web front's own paths")

    def test_console_and_panel_reserved(self):
        # v1.2 (master spec 9): the Fogbank console's and the control panel's paths
        for route in ("console", "panel"):
            with self.subTest(route=route):
                self.scenario_yaml(lambda d: self.node(d, "bastion")["parameters"].update(
                    web_routes={route: "db:5432"}))
                self.assertRefused(f"web_routes.{route}: {route} is a reserved route name")


class TestDeclaredLinesRefusals(V06CopyTest):
    """O269 (master spec 6.10; formats.md fault "Injection"; spec D510,
    D521; W1 item 5)."""

    CONF = "nodes/db/postgresql.conf"

    def test_a_missing_line_refused(self):
        self.replace_in(self.CONF, "random_page_cost = 4.0", "random_page_cost = 1.1")
        self.assertRefused('scenario.yaml: fault_instances[f1]: postgresql.conf: line '
                           '"random_page_cost = 4.0" of fault fixture-random-page-cost\'s '
                           'seed_changes is not in nodes/db/postgresql.conf: a seed-file change '
                           'is in the scenario\'s copy from T0 (formats.md, fault "Injection"; '
                           'spec D510)')

    def test_the_instance_parameter_fills_the_placeholder(self):
        self.scenario_yaml(lambda d: self.instance(d, "f3")["parameters"].update(offset=-3))
        self.assertRefused('fault_instances[f3]: jobs.yaml: line "timezone_offset: -3" of fault '
                           "fixture-job-timezone's seed_changes is not in "
                           "nodes/producer/jobs.yaml")

    def test_the_instance_parameter_over_the_default(self):
        self.scenario_yaml(lambda d: self.instance(d, "f1")["parameters"].update(cost="1.1"))
        self.assertRefused('line "random_page_cost = 1.1" of fault fixture-random-page-cost')

    def test_a_comment_above_or_a_moved_line_breaks_nothing(self):
        path = self.scenario / self.CONF
        lines = path.read_text().splitlines()
        moved = [l for l in lines if l.startswith("random_page_cost")]
        rest = [l for l in lines if not l.startswith("random_page_cost")]
        path.write_text("\n".join(rest + ["# the planner's costs", "random_page_cost\t=\t4.0  "
                                          "-- moved"]) + "\n")
        self.assertTrue(moved)
        self.load()

    def test_a_folder_entry_reads_every_file(self):
        def change(d):
            d["injection"]["seed_changes"].append(
                {"file": "builders/", "change": "the revenue builder logs its total",
                 "lines": ["log(total)"]})
        self.edit_yaml("faults/fixture-job-timezone/fault.yaml", change)
        self.scenario_yaml(lambda d: self.node(d, "producer")["write_overrides"].append(
            "/srv/scheduler/repository"))      # f3's fix reaches builders/ too
        self.assertRefused('fault_instances[f3]: builders/: line "log(total)" of fault '
                           "fixture-job-timezone's seed_changes is not in "
                           "nodes/producer/builders/")
        with (self.scenario / "nodes/producer/builders/extra.py").open("w") as f:
            f.write("    log(total)  # the planted line\n")
        self.load()

    def test_the_data_entry_reads_the_data_file(self):
        def change(d):
            d["injection"]["seed_changes"].append(
                {"file": "data", "change": "the orders' index dropped in the backup",
                 "lines": ["DROP INDEX orders_customer_id_idx;"]})
        self.edit_yaml("faults/fixture-random-page-cost/fault.yaml", change)
        self.assertRefused('fault_instances[f1]: data: line "DROP INDEX orders_customer_id_idx;" '
                           "of fault fixture-random-page-cost's seed_changes is not in "
                           "data/db.sql")
        self.append_text("data/db.sql", "DROP INDEX orders_customer_id_idx;  -- f1\n")
        self.load()

    def append_text(self, relpath, text):
        with (self.scenario / relpath).open("a") as f:
            f.write(text)


CLINIC = REPO_ROOT / "scenarios" / "aldermoor-centre"
OVERVIEW = "gm/network-overview.yaml"
HANDOUT = "player/network-overview.md"
REGENERATE = "a generation error: regenerate with the network-overview skill"


class OverviewCopyTest(RefusalAsserts, ScenarioCopyTest):
    """Each test works on a fresh copy of the clinic, whose network overview
    the network-overview skill generated (build plan chunk 7; master spec
    6.10, 8.1 to 8.4; capture W2 items 3 to 5)."""

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "aldermoor-centre"
        shutil.copytree(CLINIC, self.scenario)

    def overview(self, change):
        self.edit_yaml(OVERVIEW, change)

    def entry(self, data, name):
        return next(e for e in data["entries"] if e["node"] == name)

    def handout(self, old, new, count=1):
        path = self.scenario / HANDOUT
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, count))


class TestNetworkOverview(OverviewCopyTest):

    def test_the_clinic_loads_with_its_overview(self):
        sc = self.load()
        overview = yaml.safe_load((self.scenario / OVERVIEW).read_text())
        self.assertEqual(len(overview["entries"]), 21)
        self.assertEqual(len(overview["third_parties"]), 9)
        self.assertEqual(list(overview), list(model.OVERVIEW_TOP_KEYS))
        bastion = sc.node("bastion")
        self.assertEqual(bastion["seed_files"]["network-overview.md"], HANDOUT)

    def test_a_stale_digest_refused(self):
        with (self.scenario / "nodes/records/crontab").open("a") as f:
            f.write("# a late note\n")
        self.assertRefused(f"{OVERVIEW}: generated_from: nodes/records/crontab changed since the "
                           "overview was generated (its digest differs): stale overview: "
                           "regenerate with the network-overview skill")

    def test_a_node_in_no_entry_refused(self):
        self.overview(lambda d: d["entries"].remove(self.entry(d, "pgwatch")))
        self.assertRefused(f"{OVERVIEW}: entries: customer node pgwatch is in no entry (master "
                           f"spec 8.4): {REGENERATE}")

    def test_a_node_in_two_entries_refused(self):
        self.overview(lambda d: d["entries"].append(dict(self.entry(d, "health"))))
        self.assertRefused("customer node health is in 2 entries; each in exactly one")

    def test_the_bastion_in_an_entry_refused(self):
        self.overview(lambda d: d["entries"].append(dict(self.entry(d, "health"), node="bastion")))
        self.assertRefused(f"{OVERVIEW}: entries[bastion]: bastion is the bastion, never an entry "
                           f"(master spec 8.3): {REGENERATE}")

    def test_a_third_partys_node_in_an_entry_refused(self):
        self.overview(lambda d: d["entries"].append(dict(self.entry(d, "lab"),
                                                         node="partners-db")))
        self.assertRefused(f"{OVERVIEW}: entries[partners-db]: partners-db is a third party's "
                           f"node, never an entry (master spec 8.3): {REGENERATE}")

    def test_a_connection_under_no_fed_and_used_by_refused(self):
        def change(d):
            fed = self.entry(d, "lab")["fed_and_used_by"]
            fed[:] = [i for i in fed if i.get("role") != "lab_dispatch"]
        self.overview(change)
        self.assertRefused(f"{OVERVIEW}: interfaces -> lab/lab as lab_dispatch "
                           "(nodes/interfaces/schedule.yaml) is under no entry's fed_and_used_by "
                           f"(master spec 8.4): {REGENERATE}")

    def test_a_job_under_no_background_tasks_refused(self):
        def change(d):
            tasks = self.entry(d, "backoffice")["tasks"]
            tasks[:] = [t for t in tasks if t["task"] != "close-lab-statements"]
        self.overview(change)
        self.assertRefused(f"{OVERVIEW}: close-lab-statements (nodes/backoffice/jobs.yaml) is "
                           f"under no entry's tasks (master spec 8.4): {REGENERATE}")

    def test_a_pg_cron_job_under_no_background_tasks_refused(self):
        def change(d):
            tasks = self.entry(d, "records")["tasks"]
            tasks[:] = [t for t in tasks if t["source"] != "pg_cron"]
        self.overview(change)
        self.assertRefused(f"{OVERVIEW}: portal.sessions.purge (domains/vet-portal/data/cron.sql) "
                           "is under no entry's tasks")

    def test_archive_mode_under_no_backups_refused(self):
        def change(d):
            backups = self.entry(d, "lab")["backups"]
            backups[:] = [b for b in backups if b["kind"] != "wal-archive"]
        self.overview(change)
        self.assertRefused(f"{OVERVIEW}: lab: archive_mode = on (nodes/lab/postgresql.conf) is "
                           f"under no entry's backups (master spec 8.4): {REGENERATE}")

    def test_the_standby_and_a_base_backup_under_no_backups_refused(self):
        def change(d):
            backups = self.entry(d, "records")["backups"]
            backups[:] = [b for b in backups if b["kind"] not in ("standby", "base-backup")]
            self.entry(d, "standby")["backups"] = [{"kind": "none", "line": "none"}]
        self.overview(change)
        self.assertRefused(f"{OVERVIEW}: records: the standby standby (standby_of) is under no "
                           "entry's backups",
                           f'{OVERVIEW}: records: base backup line "pg_basebackup -h')

    def test_a_database_under_no_databases_refused(self):
        def change(d):
            dbs = self.entry(d, "machines")["databases"]
            dbs[:] = [i for i in dbs if i["database"] != "vitals"]
        self.overview(change)
        self.assertRefused(f"{OVERVIEW}: machines: database vitals (data/machines.sql) is under no "
                           "entry's databases")

    def test_a_partner_in_no_row_refused(self):
        self.overview(lambda d: d["third_parties"].pop())
        self.assertRefused(f"{OVERVIEW}: third_parties: authority, a partner with a player_doc, "
                           "is in no row (master spec 8.3)")

    def test_a_wrong_access_in_the_true_overview_refused(self):
        self.overview(lambda d: self.entry(d, "pms").update(access="write"))
        self.assertRefused(f"{OVERVIEW}: entries[pms].access: 'write' is not the write policy's "
                           "read-only (master spec 8.3: never a deviation)")

    def test_a_third_partys_node_named_in_the_handout_refused(self):
        self.handout("- **Third parties**: none", "- **Third parties**: partners-api", 1)
        self.assertRefused(f"{HANDOUT}: names partners-api, a third party's node (master spec "
                           "8.3)")

    def test_a_changed_your_access_refused(self):
        self.handout("- **Your access**: read-only", "- **Your access**: write", 1)
        self.assertRefused(f'{HANDOUT}: pms: Your access reads "write", not the true overview\'s '
                           '"read-only" (master spec 8.3: never a deviation)')

    def test_a_changed_header_refused(self):
        self.handout("The **Your access** column is the game's rule and always exact.",
                     "The **Your access** column is usually right.")
        self.assertRefused(f"{HANDOUT}: the header differs from the true overview's (master spec "
                           "8.1: never a deviation)")

    def test_a_handout_differing_elsewhere_loads(self):
        """An overview fault's change (chunk 14) touches an entry's lines,
        never the header nor Your access: the loader accepts it."""
        self.handout("  - WAL archived to Cold Storage, segment by segment\n", "", 1)
        self.load()

    def test_the_handout_missing_refused(self):
        (self.scenario / HANDOUT).unlink()
        self.assertRefused(f"{HANDOUT}: missing file (the network overview's handout")

    def test_the_mapping_missing_refused(self):
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "bastion")["seed_files"].pop(
            "network-overview.md"))
        self.assertRefused("scenario.yaml: nodes[bastion].seed_files.network-overview.md: "
                           "missing: the scenario has a network overview, but the bastion maps "
                           "no network-overview.md (master spec 6.1, 8.4)")

    def test_the_overview_required(self):
        (self.scenario / OVERVIEW).unlink()
        (self.scenario / HANDOUT).unlink()
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "bastion")["seed_files"].pop(
            "network-overview.md"))
        missing = self.assertRefused(
            "scenario.yaml: a scenario listing domains: has a network overview: "
            "gm/network-overview.yaml missing (master spec 6.1, 8.4): generate it with the "
            "network-overview skill")
        self.assertFalse([m for m in missing if HANDOUT in m])

    def test_a_customer_node_without_description_refused(self):
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "ward").pop("description"))
        self.assertRefused("scenario.yaml: nodes[ward].description: missing: every customer node "
                           "of a scenario with an overview has one (master spec 6.1)")

    def test_site_and_users_shapes(self):
        def change(d):
            self.node(d, "lab")["site"] = ""
            self.node(d, "lab")["users"] = [{"who": "the lab manager", "database": "lab",
                                             "role": "lab_app"}, {"database": "lab"},
                                            {"who": "x", "shift": "night"}]
            self.node(d, "pms")["users"] = [{"who": "the vets", "role": "vet_app"}]
        self.edit_yaml("scenario.yaml", change)
        missing = self.assertRefused(
            "scenario.yaml: nodes[lab].site: '' is not a non-empty string",
            "scenario.yaml: nodes[lab].users[1].who: missing or empty",
            "scenario.yaml: nodes[lab].users[2].shift: not a key of a user",
            "scenario.yaml: nodes[pms].users[0].role: only on a database node")
        self.assertFalse([m for m in missing if "users[0]" in m and "nodes[lab]" in m])


class TestOverviewDiff(unittest.TestCase):
    """overview_diff: (master spec 6.2): on a network-overview fault's
    instance only, a non-empty list of {node, field, true, handed_out}."""

    OVERVIEW_FAULT = {"injection": {"kind": "seed-file", "seed_changes": [
        {"file": "network-overview.md", "change": "machines' backups name a vault"}]}}

    def problems(self, entry, fault_data=None):
        fault = types.SimpleNamespace(id="docs-overview-backups-invented",
                                      data=fault_data or self.OVERVIEW_FAULT)
        out = []
        model._check_overview_diff(dict(entry, instance="s11"), fault, out)
        return "\n".join(out)

    def item(self, **change):
        item = {"node": "machines", "field": "backups", True: "none",
                "handed_out": "a base backup nightly to Cold Storage"}
        item.update(change)
        return item

    def test_a_well_formed_diff(self):
        self.assertEqual(self.problems({"overview_diff": [self.item()]}), "")
        invented = self.item(field="entry", handed_out="an invented server")
        invented[True] = "absent"
        self.assertEqual(self.problems({"overview_diff": [invented]}), "")

    def test_required_on_an_overview_fault(self):
        self.assertIn("gm/answer-key.yaml: instances[s11].overview_diff: missing (fault "
                      "docs-overview-backups-invented is a network-overview fault",
                      self.problems({}))

    def test_refused_elsewhere(self):
        self.assertIn("is no network-overview fault", self.problems(
            {"overview_diff": [self.item()]},
            {"injection": {"kind": "seed-file", "seed_changes": [{"file": "postgresql.conf"}]}}))

    def test_malformed_refused(self):
        self.assertIn("not a non-empty list", self.problems({"overview_diff": []}))
        text = self.problems({"overview_diff": [
            {"node": "machines", "field": "backups"}, self.item(field="access"),
            self.item(field="colour"), {"absent": True}, self.item(field="entry"),
            dict(self.item(), why="x"), "machines"]})
        for fragment in ("overview_diff[0].true: missing", "overview_diff[0].handed_out: missing",
                         "overview_diff[1].field: access is never a field",
                         "overview_diff[2].field: 'colour' is not one of",
                         "overview_diff[3]: {absent: ...} is no item of an overview_diff: the "
                         "page is never absent",
                         "overview_diff[4]: field entry (a whole entry missing or invented): its "
                         "true or handed_out is absent",
                         "overview_diff[5].why: not a key of an overview_diff item",
                         "overview_diff[6]: not a mapping"):
            self.assertIn(fragment, text)


class TestDomainOverview(unittest.TestCase):
    """A domain's overview fragment (master spec 6.5; W1 item 6): declared,
    covering every login role and job the domain creates."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="gmctl-test-")
        self.addCleanup(tmp.cleanup)
        self.domains = Path(tmp.name) / "domains"
        for did in ("vet-core", "vet-machinery"):     # a part is checked beside its core
            shutil.copytree(REPO_ROOT / "domains" / did, self.domains / did)
        self.fragment = self.domains / "vet-machinery" / "data" / "overview.yaml"

    def problems(self):
        return "\n".join(model.check_domain_dir(self.domains / "vet-machinery"))

    def drop(self, key, name):
        data = yaml.safe_load(self.fragment.read_text())
        data[key] = [i for i in data[key] if i[key[:-1]] != name]
        self.fragment.write_text(yaml.safe_dump(data, sort_keys=False))

    def test_every_repository_domain_covered(self):
        for folder in sorted((REPO_ROOT / "domains").iterdir()):
            self.assertEqual(model.check_domain_dir(folder), [], folder.name)

    def test_a_login_role_missing_refused(self):
        self.drop("roles", "mach_service")
        self.assertIn("domains/vet-machinery/data/overview.yaml: roles: mach_service missing, a "
                      "login role the domain creates (domains/vet-machinery/data/pacs/"
                      "schema.sql) (master spec 6.5)", self.problems())

    def test_a_job_and_a_pg_cron_job_missing_refused(self):
        self.drop("jobs", "mach-census")
        self.drop("jobs", "events-partitions")
        text = self.problems()
        self.assertIn("domains/vet-machinery/data/overview.yaml: jobs: mach-census missing, a job "
                      "the domain creates (domains/vet-machinery/producers/equipment/jobs.yaml) "
                      "(master spec 6.5)", text)
        self.assertIn("jobs: events-partitions missing, a job the domain creates "
                      "(domains/vet-machinery/data/cron.sql)", text)

    def test_the_fragment_undeclared_refused(self):
        meta = self.domains / "vet-machinery" / "domain.yaml"
        meta.write_text(meta.read_text().replace("overview: data/overview.yaml\n", ""))
        self.assertIn("domains/vet-machinery/domain.yaml: overview: missing: every domain declares "
                      "its overview fragment, data/overview.yaml (master spec 6.5)",
                      self.problems())


def _brick(brick_id, engine=None, pair=None, **data):
    return model.Definition(kind="brick", id=brick_id, version="0.9.0", dir=Path("."),
                            data=data, source="catalog", engine=engine, pair=pair)


class TestOptionRanges(unittest.TestCase):
    """An option's range in brick.yaml (v1.4.1 capture W2 §3.1)."""

    P = "scenario.yaml: nodes[db].options: "

    def problems(self, engine, pair=None, brick_id="postgres", **option):
        brick = _brick(brick_id, engine, pair, options=[dict({"name": "plpgsql"}, **option)])
        out = []
        model._check_node_options({"options": ["plpgsql"]}, brick, "nodes[db]", out)
        return out

    def test_a_version_out_of_range(self):
        self.assertEqual(self.problems("12", engines=">=13"), [
            self.P + "plpgsql runs on engines >=13 only (brick.yaml options:), but the node "
            "runs engine 12"])
        self.assertEqual(self.problems("13", engines=">=13"), [])

    def test_a_pair_counts_both_versions(self):
        self.assertEqual(self.problems("12", "19", engines=">=13"), [
            self.P + "plpgsql runs on engines >=13 only (brick.yaml options:), but the node "
            "runs the pair image 12-19"])

    def test_not_in_an_upgrade_image(self):
        self.assertEqual(self.problems("13", "19", pairs=False), [
            self.P + "plpgsql is not in an upgrade image (brick.yaml options: pairs: false), "
            "and the node runs the pair image 13-19"])
        self.assertEqual(self.problems("13", pairs=False, engines=">=13"), [])

    def test_a_range_of_its_own_replaces_the_loaders_table(self):
        self.assertEqual(self.problems("13", engines=">=13"), [])
        self.assertEqual(len(self.problems("13")), 1)

    def test_the_forms_are_checked(self):
        out = []
        model._check_option_ranges({"options": [{"name": "a", "engines": "13+", "pairs": "no"},
                                                {"name": "b", "engines": ["13"]}]},
                                   "brick.yaml", out)
        self.assertEqual(len(out), 2)
        self.assertIn("brick.yaml: options[a].engines: '13+': '13+' is not a comparison", out[0])
        self.assertIn("brick.yaml: options[a].pairs: 'no' is not true or false", out[1])


class TestFaultTo(unittest.TestCase):
    """applies_to.bricks[].to (v1.4.1 capture W2 §3.2)."""

    P = "scenario.yaml: fault_instances[s1].node: db-old: fault fx needs a change from this " \
        "node to postgres on engines >=16, and "

    def judge(self, changes, to={"id": "postgres", "engines": ">=16"}, extra=()):
        entry = {"id": "postgres", "versions": ["0.9.0"], "engines": "<15", "to": to}
        fault = model.Definition(kind="fault", id="fx", version="0.1.0", dir=Path("."),
                                 data={"applies_to": {"bricks": [entry, *extra]}},
                                 source="catalog")
        out = []
        model._check_fault_targets(
            {"fault_instances": [{"id": "s1", "node": "db-old"}]}, {"s1": fault},
            {"db-old": _brick("postgres", "13"), "db-new": _brick("postgres", "19")},
            None if changes is None else {"changes": changes}, out)
        return out

    @staticmethod
    def change(engine, source="db-old"):
        return {"id": "upgrade", "from": {"node": source, "engine": "13"},
                "to": {"node": "db-new", "engine": engine}}

    def test_a_target_in_range(self):
        self.assertEqual(self.judge([self.change("19")]), [])

    def test_a_target_outside(self):
        self.assertEqual(self.judge([self.change("19"), self.change("15")]),
                         [self.P + "change upgrade goes to db-new, postgres 15"])

    def test_no_change_from_the_node(self):
        for changes in ([], [self.change("19", source="other")]):
            self.assertEqual(self.judge(changes), [self.P + "the answer key has none from it"])

    def test_an_answer_key_that_could_not_be_read_is_not_judged(self):
        self.assertEqual(self.judge(None), [])

    def test_one_satisfied_entry_is_enough(self):
        self.assertEqual(self.judge([], extra=[{"id": "postgres", "versions": ["0.9.0"]}]), [])

    def test_the_forms_are_checked(self):
        out = []
        model._check_applies_to_versions(
            {"bricks": [{"id": "postgres", "to": {"id": "postgres"}},
                        {"id": "postgres", "to": {"id": "postgres", "engines": "16+"}}]},
            "fault.yaml", out)
        self.assertEqual(len(out), 2)
        self.assertIn("applies_to.bricks[postgres].to: not {id, engines}", out[0])
        self.assertIn(".to.engines: '16+'", out[1])

    def test_brackwater_states_its_target(self):
        sc = model.load_scenario(REPO_ROOT / "scenarios" / "brackwater-cycles-upgrade")
        fault = next(f for f in sc.faults.values() if f.id == "upgrade-removed-settings")
        self.assertEqual(fault.data["applies_to"]["bricks"][0]["to"],
                         {"id": "postgres", "engines": ">=16"})


class TestToolReads(RefusalAsserts, ScenarioCopyTest):
    """A tool's `reads` against what it monitors (v1.4.1 capture W2 §3.3)."""

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-monitoring-v05"
        shutil.copytree(FIXTURES / "fixture-monitoring-v05", self.scenario)
        self.sc = self.load()

    def judge(self, reads, engine="13", pair=None, newer=None):
        tool = self.sc.bricks["pgwatch"]
        versions = [{"engine": "4.1", "reads": reads}, {"engine": "4.2", "reads": newer}]
        tool.data = dict(tool.data, engines=[{k: v for k, v in e.items() if v is not None}
                                             for e in versions])
        tool.engine = "4.1"
        records = self.sc.bricks["records"]
        records.engine, records.pair = engine, pair
        out = []
        model._check_monitors(self.sc.data, self.sc.nodes, {"pgwatch": tool, "records": records},
                              {}, types.SimpleNamespace(nodes=set()), self.scenario, out)
        return out

    P = "nodes/pgwatch/sources.yaml: node pgwatch runs pgwatch 4.1, which reads "

    def test_a_version_it_cannot_read(self):
        self.assertEqual(self.judge({"postgresql": ">=14"}, newer={"postgresql": ">=13"}), [
            self.P + "postgresql >=14 only, and records runs postgresql 13; pgwatch 4.2 reads "
            "it"])
        self.assertEqual(self.judge({"postgresql": ">=13"}), [])
        self.assertEqual(self.judge(None), [])

    def test_an_upgrade_node_is_read_on_both(self):
        self.assertEqual(self.judge({"postgresql": ">=14"}, "13", "19"), [
            self.P + "postgresql >=14 only, and records runs postgresql 13 and 19 (an upgrade "
            "node: both must be read); no version of pgwatch here does"])

    def test_another_product(self):
        self.assertEqual(self.judge({"mysql": ">=8"}), [
            self.P + "no postgresql, and records runs postgresql 13; no version of pgwatch "
            "here does"])

    def test_sources_keep_their_names(self):
        self.assertEqual(model.monitor_sources(self.sc.node("pgwatch"), self.sc.bricks["pgwatch"],
                                               self.scenario), [("records", "records")])


class TestCheckVersions(unittest.TestCase):
    """The versions a change check is judged on (v1.4.1 capture W2 §3.4)."""

    BRICKS = {"other": _brick("postgres", "13", "19")}
    CHANGE = {"from": {"node": "a", "engine": "13"}, "to": {"node": "b", "engine": "19"}}

    def test_each_side(self):
        for on, expected in ((None, ["19"]), ("b", ["19"]), ("a", ["13"]),
                             ("other", ["13", "19"])):
            with self.subTest(on=on):
                check = {} if on is None else {"on": on}
                self.assertEqual(model.check_versions(self.CHANGE, check, self.BRICKS), expected)

    def test_an_in_place_upgrade_counts_both(self):
        change = {"from": {"node": "a", "engine": "13"}, "to": {"node": "a", "engine": "19"}}
        self.assertEqual(model.check_versions(change, {}, {}), ["13", "19"])


class TestChangeCheckRanges(RefusalAsserts, ScenarioCopyTest):

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-change"
        shutil.copytree(FIXTURES / "fixture-change", self.scenario)

    def ranged(self, spec):
        self.edit_yaml("gm/answer-key.yaml",
                       lambda d: d["changes"][0]["end_state"][0].update(engines=spec))

    def test_a_change_with_no_applicable_check_is_refused(self):
        self.ranged(">=20")
        self.assertRefused("gm/answer-key.yaml: changes[", "].end_state: no check applies to "
                           "this change (checks/", ": engines >=20, this is 19): it could not be "
                           "judged")

    def test_an_applicable_check_loads(self):
        self.ranged(">=19")
        self.load()

    def test_the_form_is_checked(self):
        self.ranged("19+")
        self.assertRefused("end_state[0].engines: '19+'")


class TestBlindMonitoring(RefusalAsserts, ScenarioCopyTest):
    """blind_monitoring (v1.4.1 capture W2 §3.5, D959)."""

    K = "gm/answer-key.yaml: blind_monitoring"

    def copy(self, source):
        self.scenario = self.tmp / source.name
        shutil.copytree(source, self.scenario)

    def test_one_entry_taken_out_of_aldermoor(self):
        self.copy(REPO_ROOT / "scenarios" / "aldermoor-centre")
        self.edit_yaml("gm/answer-key.yaml", lambda d: d["blind_monitoring"].pop(1))
        self.assertRefused(f"{self.K}: no entry for node pgwatch on lab: fault instance s10 "
                           "(pg-monitoring-option-absent) leaves its login without a role")

    def test_the_fixture_lab_entry_and_its_refusals(self):
        self.copy(FIXTURES / "fixture-lab")
        entry = {"node": "exporter", "database": "lab", "why": "lab has no role"}
        self.edit_yaml("gm/answer-key.yaml", lambda d: d.pop("blind_monitoring"))
        self.assertRefused(f"{self.K}: no entry for node exporter on lab: fault instance s10")
        for given, fragment in (
                ({"node": "lab"}, "[0].node: lab is not a monitoring node"),
                ({"database": "bastion"}, "[0].database: bastion is not a database exporter "
                                          "reads"),
                ({"why": ""}, "[0].why: "),
                ({"extra": 1}, "[0]: not exactly {node, database, why}")):
            with self.subTest(given=given):
                self.edit_yaml("gm/answer-key.yaml", lambda d: d.update(
                    blind_monitoring=[dict(entry, **given)]))
                self.assertRefused(self.K + fragment)
        self.edit_yaml("gm/answer-key.yaml",
                       lambda d: d.update(blind_monitoring=[entry, dict(entry)]))
        self.assertRefused(f"{self.K}[1]: node exporter on lab is written twice")
        self.edit_yaml("gm/answer-key.yaml", lambda d: d.update(blind_monitoring=[entry]))
        self.load()


if __name__ == "__main__":
    unittest.main()


# --- v1.1: Fogbank Cloud's servers (master spec 6.5, 6.6, 10; chunk 1) ------

FIXTURE_FOGBANK = FIXTURES / "fixture-fogbank"


class FogbankCopyTest(RefusalAsserts, ScenarioCopyTest):
    """Each test works on a fresh copy of fixture-fogbank: a bastion, db (a
    managed-db server, mem.m, shared_buffers {memory}/4 in its parameter set,
    pg_stat_statements enabled) and archive (a vm server, std.s), both on the
    scenario's own postgres 0.9.0; f1 a seed-file fault on archive."""

    S = "scenario.yaml"

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-fogbank"
        shutil.copytree(FIXTURE_FOGBANK, self.scenario)

    def scenario_yaml(self, change):
        self.edit_yaml(self.S, change)

    def provider(self, name, **change):
        """Set (or, with None, drop) keys of node `name`'s provider: block."""
        def edit(d):
            block = self.node(d, name)["provider"]
            for key, value in change.items():
                if value is None:
                    block.pop(key, None)
                else:
                    block[key] = value
        self.scenario_yaml(edit)

    def parameter_set(self, section, **values):
        def edit(d):
            params = self.node(d, "db")["provider"].setdefault("parameters", {})
            params.setdefault(section, {}).update(values)
        self.scenario_yaml(edit)


class TestFogbankFixture(unittest.TestCase):

    def test_fixture_loads(self):
        sc = model.load_scenario(FIXTURE_FOGBANK)
        self.assertEqual(sc.id, "fixture-fogbank")
        self.assertEqual(sc.bricks["db"].source, "catalog")
        self.assertEqual(sc.bricks["db"].version, "0.9.0")
        self.assertEqual([n["name"] for n in sc.nodes if model.is_server(n)], ["db", "archive"])
        self.assertEqual({n["name"]: n["provider"]["kind"] for n in sc.nodes
                          if model.is_server(n)}, {"db": "managed-db", "archive": "vm"})

    def test_resources_derived(self):
        sc = model.load_scenario(FIXTURE_FOGBANK)
        # limits: the type's own; reservations: limits x 0.5; disk: the brick's footprint
        self.assertEqual(sc.node("db")["resources"], {
            "limits": {"cpu": 0.5, "memory": "1024M"},
            "reservations": {"cpu": 0.25, "memory": "512M", "disk": "2.25G"}})
        self.assertEqual(sc.node("archive")["resources"], {
            "limits": {"cpu": 0.25, "memory": "256M"},
            "reservations": {"cpu": 0.125, "memory": "128M", "disk": "2.25G"}})
        self.assertEqual(sc.node("bastion")["resources"]["limits"],
                         {"cpu": 0.25, "memory": "128M"})       # as written: no server

    def test_reservation_ratio_is_a_parameter(self):
        sc = model.load_scenario(FIXTURE_FOGBANK, reservation_ratio=0.25)
        self.assertEqual(sc.node("db")["resources"], {
            "limits": {"cpu": 0.5, "memory": "1024M"},
            "reservations": {"cpu": 0.125, "memory": "256M", "disk": "2.25G"}})
        self.assertEqual(model.DEFAULT_RESERVATION_RATIO, 0.5)

    def test_ladder_is_fogbank(self):
        self.assertEqual(list(model.server_types()), list(fogbank.ladder()))
        self.assertEqual(model.server_types()["mem.l"].memory_mib, 2048)

    def test_modifiable_list(self):
        block = {"extensions": ["pgaudit"],
                 "parameters": {"set": {"shared_preload_libraries": "auto_explain"}}}
        for setting in ("shared_buffers", "autovacuum", "autovacuum_naptime", "lc_messages",
                        "log_line_prefix", "pgaudit.log", "auto_explain.log_min_duration"):
            self.assertTrue(model.modifiable_setting(setting, block), setting)
        for setting in ("archive_command", "allow_alter_system", "cron.database_name",
                        "pg_stat_statements.max", "cron.max_running_jobs", "fsync",
                        "session_preload_libraries"):
            self.assertFalse(model.modifiable_setting(setting, block), setting)

    def test_pg_cron_off_the_lists(self):
        # master spec 7.4, 7.5 (spec D689, D690): not allowlisted, not preloadable, its
        # settings not modifiable even were it listed or preloaded
        self.assertNotIn("pg_cron", model.EXTENSION_ALLOWLIST)
        self.assertNotIn("pg_cron", model.PRELOAD_LIBRARIES)
        self.assertNotIn("cron.", model.EXTENSION_SETTINGS)
        self.assertIn("cron.enable_superuser_jobs", model.NEVER_MODIFIABLE)
        block = {"extensions": ["pg_cron"],
                 "parameters": {"set": {"shared_preload_libraries": "pg_cron"}}}
        for setting in ("cron.enable_superuser_jobs", "cron.max_running_jobs", "cron.log_run",
                        "cron.timezone", "cron.database_name"):
            self.assertFalse(model.modifiable_setting(setting, block), setting)


class TestServerRefusals(FogbankCopyTest):
    """A node's provider: (master spec 6.6, 10.1, 10.4)."""

    def test_kind(self):
        self.provider("archive", kind="bare-metal")
        self.assertRefused("nodes[archive].provider.kind: bare-metal is not vm or managed-db")

    def test_managed_db_needs_postgres_0_6_0(self):
        # A scenario-local postgres at 0.5.9: the catalog's 0.9.0, its version
        # lowered (the fixture itself uses the catalog's brick).
        local = self.scenario / "bricks" / "postgres"
        shutil.copytree(REPO_ROOT / "bricks" / "postgres", local,
                        ignore=shutil.ignore_patterns("tests", "rootfs"))
        path = local / "brick.yaml"
        text = path.read_text()
        self.assertIn("\nversion: 0.9.0\n", text)
        path.write_text(text.replace("\nversion: 0.9.0\n", "\nversion: 0.5.9\n"))
        def pin(d):
            for name in ("db", "archive"):
                self.node(d, name)["brick"]["version"] = "0.5.9"
        self.scenario_yaml(pin)
        self.edit_yaml("faults/fixture-random-page-cost/fault.yaml", lambda d: d[
            "applies_to"]["bricks"][0]["versions"].append("0.5.9"))
        missing = self.assertRefused("nodes[db].provider.kind: managed-db on postgres 0.5.9, "
                                     "but only a postgres node at 0.6.0 or later")
        self.assertFalse(any("nodes[archive].provider.kind" in m for m in missing))

    def test_managed_db_role_database(self):
        self.scenario_yaml(lambda d: self.node(d, "db").update(role="consumer"))
        self.assertRefused("nodes[db].provider.kind: managed-db on a node of role consumer")

    def test_managed_db_never_a_standby(self):
        self.scenario_yaml(lambda d: self.node(d, "db").update(standby_of="archive"))
        self.assertRefused("nodes[db].provider.kind: managed-db on a standby (standby_of "
                           "archive)")

    def test_vm_never_on_the_bastion(self):
        def edit(d):
            bastion = self.node(d, "bastion")
            bastion.pop("resources")
            bastion["provider"] = {"kind": "vm", "type": "std.s",
                                   "storage": {"size": "10G", "class": "standard"}}
        self.scenario_yaml(edit)
        self.assertRefused("nodes[bastion].provider: the bastion is never a server")

    def test_never_on_a_third_partys_node(self):
        self.scenario_yaml(lambda d: d.update(third_parties=[{
            "id": "old-host", "name": "Old Host Ltd", "stands_for": "a hosting company",
            "role": "outbound", "nodes": ["archive"], "hostname": "old-host"}]))
        self.assertRefused("nodes[archive].provider: a third party's node is never a server")

    def test_never_on_a_no_access_node(self):
        self.scenario_yaml(lambda d: self.node(d, "db").update(write_policy="no-access"))
        self.assertRefused("nodes[db].provider: a no-access node is never a server")

    def test_managed_db_policy(self):
        self.scenario_yaml(lambda d: self.node(d, "db").pop("write_policy"))
        self.assertRefused("nodes[db].write_policy: None, but a managed-db server is fixable "
                           "or report-only")

    def test_type_of_the_ladder(self):
        self.provider("archive", type="std.3xl")
        self.assertRefused("nodes[archive].provider.type: 'std.3xl' is not a type of the ladder")

    def test_storage(self):
        self.provider("archive", storage={"size": "lots", "class": "fast"})
        self.assertRefused("nodes[archive].provider.storage.size: not a size: 'lots'",
                           "nodes[archive].provider.storage.class: fast is not standard")

    def test_provider_fields_required(self):
        self.provider("archive", type=None, storage=None)
        self.assertRefused("scenario.yaml: nodes[archive].provider.type: missing",
                           "scenario.yaml: nodes[archive].provider.storage: missing")

    def test_resources_and_provider_refused_together(self):
        self.scenario_yaml(lambda d: self.node(d, "archive").update(
            resources=self.node(d, "bastion")["resources"]))
        self.assertRefused("nodes[archive]: both provider: and resources:")

    def test_resources_required_without_provider(self):
        self.scenario_yaml(lambda d: self.node(d, "bastion").pop("resources"))
        self.assertRefused("scenario.yaml: nodes[bastion].resources: missing")

    def test_managed_db_no_crontab(self):
        def edit(d):
            db = self.node(d, "db")
            db["seed_files"]["crontab"] = "nodes/db/crontab"
            db["crontab_roles"] = []
        self.scenario_yaml(edit)
        (self.scenario / "nodes/db/crontab").write_text("")
        self.assertRefused("nodes[db].seed_files.crontab: a managed-db server has no crontab")

    def test_managed_db_no_write_overrides(self):
        self.scenario_yaml(lambda d: self.node(d, "db").update(
            write_overrides=["/etc/postgresql"]))
        self.assertRefused("nodes[db].write_overrides: a managed-db server's files are the "
                           "provider's")


class TestParameterSetRefusals(FogbankCopyTest):
    """A managed-db server's parameters and extensions (master spec 7.4, 7.5,
    10.4)."""

    P = "scenario.yaml: nodes[db].provider.parameters"

    def test_fixture_values_within_the_envelope(self):
        self.parameter_set("set", shared_buffers="{memory}/4 + 0")
        self.load()

    def test_setting_not_modifiable(self):
        self.parameter_set("set", archive_command="cp %p /tmp", fsync="off")
        self.assertRefused(f"{self.P}.set.archive_command: not modifiable",
                           f"{self.P}.set.fsync: not modifiable")

    def test_extension_settings_need_the_extension(self):
        self.parameter_set("set", **{"pgaudit.log": "ddl"})
        self.assertRefused(f"{self.P}.set.pgaudit.log: not modifiable")
        self.provider("db", extensions=["pg_stat_statements", "pgaudit"])
        self.load()

    def test_formula_grammar(self):
        self.parameter_set("set", shared_buffers="({memory})/4",
                           effective_cache_size="{disk}/2")
        self.assertRefused(f"{self.P}.set.shared_buffers: formula '({{memory}})/4'",
                           f"{self.P}.set.effective_cache_size: formula '{{disk}}/2'")

    def test_formula_computed_for_the_type_within_the_envelope(self):
        self.parameter_set("set", shared_buffers="{memory}/2")
        self.assertRefused(f"{self.P}.set.shared_buffers: 512MB at mem.m lies above the "
                           "envelope's max 256MB")

    def test_formula_follows_the_type(self):
        def retype(d, name):                        # f3 restates db's type
            next(i for i in d["fault_instances"] if i["id"] == "f3")["parameters"]["type"] = name
        self.provider("db", type="mem.s")           # {memory}/4: 128MB, within
        self.scenario_yaml(lambda d: retype(d, "mem.s"))
        self.load()
        self.provider("db", type="mem.l")           # 512MB, above
        self.scenario_yaml(lambda d: retype(d, "mem.l"))
        self.assertRefused(f"{self.P}.set.shared_buffers: 512MB at mem.l lies above")

    def test_value_within_the_envelope(self):
        self.parameter_set("set", work_mem="512kB")
        self.assertRefused(f"{self.P}.set.work_mem: 512kB lies below the envelope's min 1MB")

    def test_pending_static_only(self):
        self.parameter_set("pending", work_mem="8MB")
        self.assertRefused(f"{self.P}.pending.work_mem: a dynamic setting; pending names "
                           "static settings only")

    def test_pending_static_setting(self):
        self.parameter_set("pending", shared_preload_libraries="pg_stat_statements")
        self.load()

    def test_preload_libraries(self):
        self.parameter_set("pending", shared_preload_libraries="pg_stat_statements, timescaledb")
        self.assertRefused(f"{self.P}.pending.shared_preload_libraries: timescaledb is not one "
                           "of pg_stat_statements, pgaudit, auto_explain, plpgsql_check")

    def test_pg_cron_refused_as_an_extension_a_preload_and_its_settings(self):
        # master spec 7.5, 14 item 5 (spec D689, D690)
        self.provider("db", extensions=["pg_stat_statements", "pg_cron"])
        self.parameter_set("set", shared_preload_libraries="pg_stat_statements, pg_cron",
                           **{"cron.enable_superuser_jobs": "on", "cron.log_run": "off"})
        self.assertRefused("nodes[db].provider.extensions: pg_cron is not on the allowlist",
                           f"{self.P}.set.shared_preload_libraries: pg_cron is not one of "
                           "pg_stat_statements, pgaudit, auto_explain, plpgsql_check",
                           f"{self.P}.set.cron.enable_superuser_jobs: not modifiable",
                           f"{self.P}.set.cron.log_run: not modifiable")

    def test_track_functions_modifiable(self):
        # v1.4 capture W2 §2.5
        self.parameter_set("set", track_functions="pl")
        self.load()

    def test_plpgsql_check_settings_need_the_extension_or_its_preload(self):
        self.parameter_set("set", **{"plpgsql_check.profiler": "on"})
        self.assertRefused(f"{self.P}.set.plpgsql_check.profiler: not modifiable")
        self.provider("db", extensions=["pg_stat_statements", "plpgsql_check"])
        self.load()

    def test_plpgsql_check_on_the_extension_allowlist(self):
        self.provider("db", extensions=["pg_stat_statements", "plpgsql_check"])
        self.load()

    def test_the_plpgsql_option_loads_on_a_managed_db_node(self):
        # the wave-1 architect's note: engine 19, a managed-db server
        def edit(d):
            self.node(d, "db").setdefault("options", []).append("plpgsql")
        self.scenario_yaml(edit)
        self.assertIn("plpgsql", self.load().node("db")["options"])

    def test_extensions_on_the_allowlist(self):
        self.provider("db", extensions=["pg_stat_statements", "plpython3u"])
        self.assertRefused("nodes[db].provider.extensions: plpython3u is not on the allowlist")

    def test_parameters_and_extensions_managed_db_only(self):
        self.provider("archive", parameters={"set": {"work_mem": "4MB"}},
                      extensions=["pg_stat_statements"])
        self.assertRefused("nodes[archive].provider.parameters: on a managed-db server only",
                           "nodes[archive].provider.extensions: on a managed-db server only")


class TestProviderBlockRefusals(FogbankCopyTest):
    """The scenario-level provider: (master spec 10.1, 10.4)."""

    def test_required_with_a_server(self):
        self.scenario_yaml(lambda d: d.pop("provider"))
        self.assertRefused("scenario.yaml: provider: missing (nodes db, archive are servers")

    def test_refused_without_a_server(self):
        def edit(d):
            for name in ("db", "archive"):
                node = self.node(d, name)
                node.pop("provider")
                node["resources"] = self.node(d, "bastion")["resources"]
        self.scenario_yaml(edit)
        self.assertRefused("scenario.yaml: provider: no node is a server")

    def test_fields(self):
        def edit(d):
            d["provider"]["budget"]["monthly"] = 0
            d["provider"]["price_scale"] = -1
            d["provider"]["period_start"] = "November"
        self.scenario_yaml(edit)
        self.assertRefused("provider.budget.monthly: 0 is not a positive number",
                           "provider.price_scale: -1 is not a positive number",
                           "provider.period_start: 'November' is not a date")

    def test_required_keys(self):
        self.scenario_yaml(lambda d: d["provider"].pop("account"))
        self.assertRefused("scenario.yaml: provider.account: missing")

    def test_optional_keys(self):
        def edit(d):
            d["provider"].pop("price_scale")
            d["provider"].pop("period_start")
        self.scenario_yaml(edit)
        self.load()


class TestFogbankTemplates(unittest.TestCase):
    """The templates hold v1.1's keys with their markers (chunk 1, Done when)."""

    def test_scenario_template(self):
        schema = model.template_schema("scenario.yaml")
        block = schema.fields["provider"]
        self.assertTrue(block.optional)
        self.assertEqual({k: f.optional for k, f in block.child.fields.items()},
                         {"account": False, "budget": False, "price_scale": True,
                          "period_start": True})
        self.assertEqual(set(block.child.fields["budget"].child.fields), {"monthly", "currency"})
        node = schema.fields["nodes"].child.item
        self.assertTrue(node.fields["resources"].optional)
        server = node.fields["provider"]
        self.assertTrue(server.optional)
        self.assertEqual({k: f.optional for k, f in server.child.fields.items()},
                         {"kind": False, "type": False, "storage": False, "parameters": True,
                          "extensions": True})
        self.assertEqual({k: f.optional for k, f in
                          server.child.fields["storage"].child.fields.items()},
                         {"size": False, "class": False})
        params = server.child.fields["parameters"].child.fields
        self.assertFalse(params["set"].optional)
        self.assertTrue(params["set"].allow_empty)
        self.assertTrue(params["pending"].optional)


class TestProviderFaultRefusals(FogbankCopyTest):
    """A fault the provider plants (master spec 10.3, 10.4): f2 archive's
    type (seed), f3 db's type (seed), f4 db's pending
    shared_preload_libraries (state)."""

    def fault_yaml(self, fid, change):
        self.edit_yaml(f"faults/{fid}/fault.yaml", change)

    def instance(self, iid, **params):
        def edit(d):
            inst = next(i for i in d["fault_instances"] if i["id"] == iid)
            inst["parameters"].update(params)
        self.scenario_yaml(edit)

    def test_provider_kind_loads(self):
        sc = self.load()
        self.assertTrue(model.is_provider_fault(sc.faults["f4"].data))
        self.assertEqual(sc.faults["f4"].data["injection"]["stage"], "state")
        self.assertFalse(model.is_provider_fault(sc.faults["f1"].data))

    def test_stages(self):
        self.fault_yaml("fixture-pending-reboot",
                        lambda d: d["injection"].update(stage="after-data-load"))
        self.assertRefused("faults/fixture-pending-reboot/fault.yaml: injection.stage: "
                           "after-data-load, but a provider fault is planted at seed")

    def test_nothing_else_plants_it(self):
        self.fault_yaml("fixture-undersized-server", lambda d: d["injection"].update(
            seed_changes=[{"file": "postgresql.conf", "change": "x"}], scripts=["inject/a.sh"]))
        self.assertRefused("fixture-undersized-server/fault.yaml: injection.seed_changes: a "
                           "provider fault has none",
                           "fixture-undersized-server/fault.yaml: injection.scripts: a "
                           "provider fault has none")

    def test_type_restated(self):
        self.instance("f2", type="std.m")
        self.assertRefused("scenario.yaml: fault_instances[f2].parameters.type: std.m, but node "
                           "archive's provider.type is std.s")

    def test_size_restated(self):
        self.fault_yaml("fixture-oversized-server", lambda d: d["parameters"].update(
            size={"description": "the allocation", "default": None, "required": False}))
        self.instance("f3", size="20480M")              # 20G, written otherwise
        self.load()
        self.instance("f3", size="30G")
        self.assertRefused("fault_instances[f3].parameters.size: 30G, but node db's "
                           "provider.storage.size is 20G")

    def test_pending_setting_restated(self):
        self.instance("f4", value="pg_cron")
        self.assertRefused("fault_instances[f4].parameters.value: pg_cron, but node db's "
                           "provider.parameters.pending.shared_preload_libraries is "
                           "pg_stat_statements")
        self.instance("f4", setting="max_connections")
        self.assertRefused("fault_instances[f4].parameters.setting: max_connections is not in "
                           "node db's provider.parameters.pending")

    def test_on_a_server_only(self):
        def edit(d):
            next(i for i in d["fault_instances"] if i["id"] == "f2")["node"] = "bastion"
        self.scenario_yaml(edit)
        self.assertRefused("fault_instances[f2].node: bastion is no server")

    def test_planted_value_may_lie_outside_the_envelope(self):
        def edit(d):
            params = self.node(d, "db")["provider"]["parameters"]
            params["pending"] = {"shared_buffers": "512MB"}
        self.scenario_yaml(edit)
        self.assertRefused("nodes[db].provider.parameters.pending.shared_buffers: 512MB lies "
                           "above the envelope's max 256MB")
        self.instance("f4", setting="shared_buffers", value="512MB")
        self.load()


class TestProviderAnswerKeyRefusals(FogbankCopyTest):
    """expected_types, saving, console:<page> (master spec 10.2, 10.4)."""

    K = "gm/answer-key.yaml: instances"

    def entry(self, iid, **change):
        def edit(d):
            entry = next(e for e in d["instances"] if e["instance"] == iid)
            for key, value in change.items():
                if value is None:
                    entry.pop(key, None)
                else:
                    entry[key] = value
        self.edit_yaml("gm/answer-key.yaml", edit)

    def test_expected_types_required_on_capacity_expecting_fix(self):
        self.entry("f2", expected_types=None)
        self.assertRefused(f"{self.K}[f2].expected_types: missing")

    def test_expected_types_only_there(self):
        self.entry("f3", expected_types=["mem.s"])
        self.assertRefused(f"{self.K}[f3].expected_types: only on a capacity fault instance "
                           "expecting fix")

    def test_expected_types_of_the_ladder(self):
        self.entry("f2", expected_types=["std.m", "huge"])
        self.assertRefused(f"{self.K}[f2].expected_types: 'huge' is not a type of the ladder")
        self.entry("f2", expected_types=[])
        self.assertRefused(f"{self.K}[f2].expected_types: not a non-empty list of types")

    def test_saving_required_on_cost(self):
        self.entry("f3", saving=None)
        self.assertRefused(f"{self.K}[f3].saving: missing")

    def test_saving_only_on_cost(self):
        self.entry("f2", saving=10)
        self.assertRefused(f"{self.K}[f2].saving: only on a cost fault instance")

    def test_saving_positive(self):
        self.entry("f3", saving=0)
        self.assertRefused(f"{self.K}[f3].saving: 0 is not a positive number")

    def test_console_pages(self):
        evidence = [{"where": "console:invoices", "source": "s", "how": "h", "shows": "x"},
                    {"where": "console:servers/bastion", "source": "s", "how": "h",
                     "shows": "x"}]
        self.entry("f3", evidence=evidence)
        self.assertRefused("instances[f3].evidence[0].where: console:invoices: 'invoices' is "
                           "not a page of the console",
                           "instances[f3].evidence[1].where: console:servers/bastion: bastion "
                           "is not a server of the scenario")
        for page in ("servers", "servers/archive", "types", "events", "budget"):
            self.assertIsNone(model._console_page_problem(
                page, [{"name": "archive", "provider": {}}]), page)

    def test_no_console_without_servers(self):
        self.assertIn("no server, so no console",
                      model._console_page_problem("budget", [{"name": "db"}]))


class TestProviderTemplates(unittest.TestCase):
    """The answer key's and the fault's v1.1 keys (chunk 1, Done when)."""

    def test_answer_key_template(self):
        inst = model.template_schema("answer-key.yaml").fields["instances"].child.item
        self.assertTrue(inst.fields["expected_types"].optional)
        self.assertTrue(inst.fields["saving"].optional)
        text = " ".join((model.TEMPLATES_DIR / "answer-key.yaml").read_text()
                        .replace("#", " ").split())
        self.assertIn("console:<page>", text)

    def test_fault_template(self):
        text = " ".join((model.TEMPLATES_DIR / "fault.yaml").read_text().replace("#", " ")
                        .split())
        for item in ("seed-file | state | parameter | topology | provider",
                     "state (provider only", "capacity", "cost"):
            self.assertIn(item, text)


# --- v1.2: engines (chunk 1a; master spec 5.2 to 5.4, 9; capture W1 §1) -------

FIXTURE_ENGINES = FIXTURES / "fixture-engines"


class TestEngineHelpers(unittest.TestCase):

    def test_engine_id_reads_numbers_as_strings(self):
        self.assertEqual(model.engine_id(13), "13")
        self.assertEqual(model.engine_id("13"), "13")
        self.assertEqual(model.engine_id(9.6), "9.6")
        for bad in (True, "pg13", "", None, "13.", [13]):
            self.assertIsNone(model.engine_id(bad), bad)

    def test_engines_compare_as_version_tuples(self):
        self.assertLess(model.engine_key("9.6"), model.engine_key("13"))
        self.assertTrue(model.engine_in_range("9.6", "<13"))

    def test_ranges(self):
        cases = [(">=15", "15", True), (">=15", "13", False), ("<15", "13", True),
                 (">=13,<17", "16", True), (">=13,<17", "17", False), ("==13", "13", True),
                 (">13", "13", False), ("<=13", "13", True), (["13", 14], "14", True),
                 (["13"], "19", False), (None, "13", True)]
        for spec, engine, expected in cases:
            with self.subTest(spec=spec, engine=engine):
                self.assertIs(model.engine_in_range(engine, spec), expected)

    def test_malformed_ranges(self):
        for spec in ("15", "=>15", ">=15;<17", 15, [], ["pg13"], {"min": 13}):
            with self.subTest(spec=spec):
                self.assertIsNotNone(model.engine_range_problem(spec))
                self.assertFalse(model.engine_in_range("15", spec))
        self.assertIsNone(model.engine_range_problem(" >= 13 , < 17 "))


class TestEnginesFixture(unittest.TestCase):

    def test_loads_with_its_13_pin(self):
        sc = model.load_scenario(FIXTURE_ENGINES)
        db = sc.bricks["db"]
        self.assertEqual((db.engine, db.pair), ("13", None))
        self.assertEqual(db.engine_entry["status"], "legacy")
        self.assertEqual(model.brick_pin(db),
                         {"id": "postgres", "version": "0.6.0", "engine": "13"})
        self.assertEqual(sc.node("db")["brick"]["engine"], "13")     # data left as written
        self.assertIn("/var/lib/postgresql/13/data", [v["path"] for v in db.data["volumes"]])
        self.assertIsNone(sc.bricks["bastion"].engine_entry)
        self.assertIsNone(sc.faults["f1"].engine)

    def test_catalog_scenarios_record_the_default_engine(self):
        sc = model.load_scenario(FIXTURE_SCENARIO)
        self.assertEqual(sc.bricks["db"].engine, "19")
        self.assertEqual(sc.bricks["db"].engine_entry["status"], "current")   # engines: from 0.7.0
        self.assertEqual(model.brick_pin(sc.bricks["db"]),
                         {"id": "postgres", "version": "0.9.0", "engine": "19"})
        self.assertIn("/var/lib/postgresql/19/data",
                      [v["path"] for v in sc.bricks["db"].data["volumes"]])

    def test_every_repo_scenario_and_fixture_has_its_default_engine(self):
        # a node without an engine pin gets its brick's default; one with a
        # pin (brackwater-cycles-upgrade's 13, v1.2 chunk 15) keeps it
        dirs = [d for d in sorted((REPO_ROOT / "scenarios").iterdir()) if d.is_dir()]
        for sdir in dirs + [FIXTURE_SCENARIO, FIXTURE_MOUNTED, FIXTURE_MONITORING]:
            with self.subTest(scenario=sdir.name):
                sc = model.load_scenario(sdir)
                pins = {n["name"]: n["brick"].get("engine") for n in sc.nodes}
                for name, brick in sc.bricks.items():
                    expected = model.engine_id(pins[name]) if pins.get(name) is not None \
                        else model.default_engine(brick.data)
                    self.assertEqual(brick.engine, expected, name)
                    self.assertIsNotNone(brick.engine, name)


class EnginesCopyTest(RefusalAsserts, ScenarioCopyTest):
    """Each test works on a fresh copy of fixture-engines: db pins engine 13
    of the scenario's own postgres 0.6.0 (engines 19, 13, 11 retired); f1
    is legacy-only (engines: "<15")."""

    S = "scenario.yaml"
    BRICK = "bricks/postgres/brick.yaml"

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-engines"
        shutil.copytree(FIXTURE_ENGINES, self.scenario)

    def pin(self, **change):
        def edit(d):
            ref = self.node(d, "db")["brick"]
            for key, value in change.items():
                if value is None:
                    ref.pop(key, None)
                else:
                    ref[key] = value
        self.edit_yaml(self.S, edit)

    def engine_entry(self, engine, **change):
        def edit(d):
            entry = next(e for e in d["engines"] if e["engine"] == engine)
            for key, value in change.items():
                if value is None:
                    entry.pop(key, None)
                else:
                    entry[key] = value
        self.edit_yaml(self.BRICK, edit)

    def brick_missing(self):
        return model.check_brick_dir(self.scenario / "bricks" / "postgres")


class TestEnginePinRefusals(EnginesCopyTest):

    def test_engine_written_as_a_number(self):
        self.pin(engine=13)
        self.assertEqual(self.load().bricks["db"].engine, "13")

    def test_range_refusal_on_the_default_engine(self):
        self.pin(engine=None)                                # the default, 19
        self.assertRefused("fault_instances[f1].node: db runs postgres 0.6.0 on engine 19, "
                           "outside fault fixture-random-page-cost's engines (<15")

    def test_range_refusal_on_a_pinned_engine(self):
        self.pin(engine="19")
        self.assertRefused("outside fault fixture-random-page-cost's engines")

    def test_range_as_a_list(self):
        self.edit_yaml("faults/fixture-random-page-cost/fault.yaml",
                       lambda d: d["applies_to"]["bricks"][0].update(engines=["13", "14"]))
        self.load()
        self.pin(engine="19")
        self.assertRefused("outside fault fixture-random-page-cost's engines")

    def test_unknown_engine(self):
        self.pin(engine="14")
        self.assertRefused("nodes[db].brick.engine: 14 is not an engine of brick postgres "
                           "0.6.0 (19, 13, 11)")

    def test_not_an_engine_id(self):
        self.pin(engine="pg13")
        self.assertRefused("nodes[db].brick.engine: 'pg13' is not an engine id")

    def test_retired_engine(self):
        self.pin(engine="11")
        self.assertRefused("nodes[db].brick.engine: 11 is retired")

    def test_engine_on_a_brick_without_engines(self):
        def edit(d):
            self.node(d, "bastion")["brick"]["engine"] = "11"
        self.edit_yaml(self.S, edit)
        self.assertRefused("nodes[bastion].brick.engine: 11, but brick bastion 0.11.1 declares "
                           "no engines: its one engine is 10.0")

    def test_implicit_engine_pinned_explicitly(self):
        def edit(d):
            self.node(d, "bastion")["brick"]["engine"] = "10.0"
        self.edit_yaml(self.S, edit)
        self.assertEqual(self.load().bricks["bastion"].engine, "10.0")

    def test_pair_pin(self):
        self.pin(pair="19")
        db = self.load().bricks["db"]
        self.assertEqual((db.engine, db.pair), ("13", "19"))
        self.assertEqual(model.brick_pin(db),
                         {"id": "postgres", "version": "0.6.0", "engine": "13", "pair": "19"})

    def test_pair_pin_mounts_the_volume_at_its_pair_path(self):
        self.pin(pair="19")
        paths = {v["name"]: v["path"] for v in self.load().bricks["db"].data["volumes"]}
        self.assertEqual(paths["pgdata"], "/var/lib/postgresql")        # capture W3 §14.2
        self.assertEqual(paths["pgconf"], "/etc/postgresql")
        self.pin(pair=None)
        paths = {v["name"]: v["path"] for v in self.load().bricks["db"].data["volumes"]}
        self.assertEqual(paths["pgdata"], "/var/lib/postgresql/13/data")

    def test_pair_node_is_no_standby_and_has_none(self):
        def add_standby(d, standby_of):
            extra = dict(self.node(d, "db"), name="sb", standby_of=standby_of)
            extra["brick"] = dict(extra["brick"])
            extra.pop("data", None)
            d["nodes"].append(extra)
        self.pin(pair="19")
        self.edit_yaml(self.S, lambda d: add_standby(d, "db"))
        self.assertRefused("nodes[sb].standby_of: node sb is on a pair image (pair 19): a pair "
                           "node is no standby (spec D796)",
                           "nodes[sb].standby_of: db is on a pair image (pair 19): a pair node "
                           "has no standby (spec D796)")

    def test_pair_outside_pair_with(self):
        self.pin(engine="19", pair="13", )                     # 19's pair_with is []
        self.assertRefused("nodes[db].brick.pair: 13 is not in engine 19's pair_with (none)")

    def test_pair_unknown_or_retired(self):
        self.pin(pair="14")
        self.assertRefused("nodes[db].brick.pair: 14 is not an engine of brick postgres")
        self.pin(pair="11")
        self.assertRefused("nodes[db].brick.pair: 11 is retired")

    def test_release_compared_with_the_list_s_minor(self):
        self.pin(release="13.22", pair="19", pair_release="19.1")
        db = self.load().bricks["db"]
        self.assertEqual(model.brick_pin(db),                   # no release: not in files
                         {"id": "postgres", "version": "0.6.0", "engine": "13", "pair": "19"})
        self.pin(release="13.21", pair_release="19.0")
        self.assertRefused("nodes[db].brick.release: 13.21, but brick postgres 0.6.0 has 13.22, "
                           "proven by a release of the game",
                           "nodes[db].brick.pair_release: 19.0, but brick postgres 0.6.0 has 19.1")

    def test_pair_on_a_brick_without_engines(self):
        def edit(d):
            self.node(d, "bastion")["brick"]["pair"] = "19"
        self.edit_yaml(self.S, edit)
        self.assertRefused("nodes[bastion].brick.pair: brick bastion 0.11.1 declares no engines")


class TestBrickEngineRefusals(EnginesCopyTest):

    def test_fixture_brick_is_complete(self):
        self.assertEqual(self.brick_missing(), [])

    def assertBrickRefused(self, *fragments):
        missing = "\n".join(self.brick_missing())
        for fragment in fragments:
            self.assertIn(fragment, missing)
        self.assertRefused(*fragments)

    def test_version_beside_engines(self):
        self.edit_yaml(self.BRICK, lambda d: d["technology"].update(version="19"))
        self.assertBrickRefused("technology.version: replaced by technology.default_engine")

    def test_default_engine_missing(self):
        self.edit_yaml(self.BRICK, lambda d: d["technology"].pop("default_engine"))
        self.assertBrickRefused("technology.default_engine: missing (a brick with engines:)")

    def test_default_engine_without_engines(self):
        def edit(d):
            d.pop("engines")
            d["technology"]["version"] = "19"
        self.edit_yaml(self.BRICK, edit)
        self.pin(engine=None)
        self.edit_yaml("faults/fixture-random-page-cost/fault.yaml",
                       lambda d: d["applies_to"]["bricks"][0].pop("engines"))
        self.assertBrickRefused("technology.default_engine: only with engines:")

    def test_version_missing_without_engines(self):
        def edit(d):
            d.pop("engines")
            d["technology"].pop("default_engine")
        self.edit_yaml(self.BRICK, edit)
        self.assertIn("bricks/postgres/brick.yaml: technology.version: missing (a brick without "
                      "engines:)", "\n".join(self.brick_missing()))

    def test_current_entry_count_and_default(self):
        self.engine_entry("13", status="current", built=True)
        self.assertBrickRefused("engines: 2 entries of status current")
        self.engine_entry("13", status="legacy", built=False)
        self.edit_yaml(self.BRICK, lambda d: d["technology"].update(default_engine="13"))
        self.assertBrickRefused("technology.default_engine: 13, but the current engine is 19")

    def test_current_is_built(self):
        self.engine_entry("19", built=False)
        self.assertBrickRefused("engines[19].built: the current engine is built")

    def test_entry_fields(self):
        self.engine_entry("13", status="old", minor="12.1", upstream_eol="soon",
                          image_suffix="pg19", built="no", managed="yes",
                          knobs={"password_encryption": "md5"}, settings_removed_after="x",
                          pair_with=["13", "15"], build={"dockerfile": "Dockerfile.pg13"})
        self.assertBrickRefused(
            "engines[13].status: old is not one of current, supported, legacy, retired",
            "engines[13].minor: '12.1' is not a quoted release of engine 13",
            "engines[13].upstream_eol: 'soon' is not YYYY-MM-DD",
            "engines[13].image_suffix: pg19 is another engine's",
            "engines[13].built: not a boolean",
            "engines[13].managed: not a boolean",
            "engines[13].knobs: not a map of setting -> the fields that differ",
            "engines[13].settings_removed_after: not a list of setting names",
            "engines[13].pair_with: 13 is the engine itself",
            "engines[13].pair_with: '15' is not an engine of the brick",
            "bricks/postgres/Dockerfile.pg13: missing file (engines[13].build.dockerfile)")

    def test_pair_path_required_where_an_engine_pairs(self):
        def drop(d):
            next(v for v in d["volumes"] if v["name"] == "pgdata").pop("pair_path")
        self.edit_yaml(self.BRICK, drop)
        self.assertBrickRefused("volumes[pgdata].pair_path: missing (the path holds {engine} and "
                                "an engine has a pair_with")
        self.engine_entry("13", pair_with=[])
        self.assertEqual(self.brick_missing(), [])

    def test_pair_path_shape(self):
        def set_path(value):
            def edit(d):
                next(v for v in d["volumes"] if v["name"] == "pgdata")["pair_path"] = value
            self.edit_yaml(self.BRICK, edit)
        set_path("/var/lib/postgresql/{engine}")
        self.assertBrickRefused("volumes[pgdata].pair_path: /var/lib/postgresql/{engine} holds "
                                "{engine}")
        set_path("var/lib/postgresql")
        self.assertBrickRefused("volumes[pgdata].pair_path: 'var/lib/postgresql' is not an "
                                "absolute path")

    def test_pair_build_arguments_are_reserved(self):
        self.engine_entry("13", source={"kind": "pgdg", "packages": {
            "PAIR": "1", "PAIR_SOURCE": "pgdg", "PAIR_PG_CRON_PACKAGE": "1", "PAIRS": "1"}})
        missing = "\n".join(self.brick_missing())
        for arg in ("PAIR", "PAIR_SOURCE", "PAIR_PG_CRON_PACKAGE"):
            self.assertIn(f"engines[13].source.packages.{arg}: PAIR, PAIR_SOURCE and PAIR_* are "
                          "the pair build's own", missing)
        self.assertNotIn("packages.PAIRS:", missing)

    def test_build_overlay_present(self):
        (self.scenario / "bricks" / "postgres" / "Dockerfile.pg13").write_text("FROM scratch\n")
        self.engine_entry("13", build={"dockerfile": "Dockerfile.pg13"})
        self.assertEqual(self.brick_missing(), [])
        self.engine_entry("13", build={"dockerfile": "../../scenario.yaml"})
        self.assertBrickRefused("engines[13].build.dockerfile: '../../scenario.yaml' is not a "
                                "path in the brick folder")

    def test_required_entry_fields(self):
        self.engine_entry("13", built=None, image_suffix=None, source=None)
        self.assertBrickRefused("engines[13].built: missing", "engines[13].image_suffix: missing",
                                "engines[13].source: missing")

    def test_duplicate_engine_and_bad_id(self):
        def edit(d):
            d["engines"].append(dict(d["engines"][1], image_suffix="pg13b"))
            d["engines"].append(dict(d["engines"][1], engine="pg12", image_suffix="pg12"))
        self.edit_yaml(self.BRICK, edit)
        self.assertBrickRefused("engines[13]: duplicate engine",
                                "engines[4].engine: 'pg12' is not an engine id")

    def test_source(self):
        self.engine_entry("13", source={"kind": "PGDG main", "packages": {
            "pg_cron": "1", "ENGINE": "13", "PG_AUDIT_PACKAGE": 17}})
        self.assertBrickRefused(
            "engines[13].source.kind: 'PGDG main' is not a lowercase name (pgdg)",
            "engines[13].source.packages.pg_cron: not a build argument's name",
            "engines[13].source.packages.ENGINE: reserved for the build itself",
            "engines[13].source.packages.PG_AUDIT_PACKAGE: 17 is not a quoted package version")

    def test_brick_level_check_sees_the_token(self):
        data = yaml.safe_load((self.scenario / self.BRICK).read_text())
        self.assertIn("/var/lib/postgresql/{engine}/data", [v["path"] for v in data["volumes"]])


class TestFaultAndDomainEngineRefusals(EnginesCopyTest):

    def test_fault_range_syntax(self):
        self.edit_yaml("faults/fixture-random-page-cost/fault.yaml",
                       lambda d: d["applies_to"]["bricks"][0].update(engines="15"))
        missing = model.check_fault_dir(self.scenario / "faults" / "fixture-random-page-cost")
        self.assertIn("applies_to.bricks[postgres].engines: '15': '15' is not a comparison",
                      "\n".join(missing))
        self.assertRefused("applies_to.bricks[postgres].engines")

    def test_script_node_engine_refusal_names_the_engine(self):
        fault = model.Definition("fault", "x", "0.1.0", Path("."), {"applies_to": {"bricks": [
            {"id": "postgres", "versions": ["0.6.0"], "engines": ">=15"}]}}, "catalog")
        brick = model.Definition("brick", "postgres", "0.6.0", Path("."), {}, "catalog", "13")
        self.assertEqual(model._applies_to_problem(fault, brick), "engine")
        self.assertIn("on engine 13, outside fault x's engines (>=15",
                      model._not_applying(fault, brick))
        brick.engine = "15"
        self.assertIsNone(model._applies_to_problem(fault, brick))
        brick.version = "0.5.0"
        self.assertEqual(model._applies_to_problem(fault, brick), "version")
        self.assertIn("which fault x does not apply to", model._not_applying(fault, brick))

    def test_domain_range_syntax(self):
        root = self.tmp / "catalog"
        shutil.copytree(REPO_ROOT / "domains" / "shop", root / "domains" / "shop")
        path = root / "domains" / "shop" / "domain.yaml"
        path.write_text(path.read_text() + 'engines: "~17"\n')
        self.assertIn("domains/shop/domain.yaml: engines: '~17': '~17' is not a comparison",
                      "\n".join(model.check_domain_dir(root / "domains" / "shop")))
        path.write_text(path.read_text().replace('engines: "~17"', 'engines: ">=17"'))
        self.assertEqual(model.check_domain_dir(root / "domains" / "shop"), [])

    def test_domain_check_runs_with_the_loaded_bricks(self):
        seen = []
        real = model._check_domain_engines
        with unittest.mock.patch.object(model, "_check_domain_engines",
                                        lambda d, b, root, out: seen.append(b)
                                        or real(d, b, root, out)):
            self.load()
        self.assertEqual(seen[0]["db"].engine, "13")

    def test_domain_on_a_node_outside_its_range(self):
        domain = {"engines": ">=17"}
        sc = model.load_scenario(self.scenario)
        out = []
        with tempfile.TemporaryDirectory() as tmp:
            ddir = Path(tmp) / "domains" / "shop"
            ddir.mkdir(parents=True)
            (ddir / "domain.yaml").write_text(yaml.safe_dump(domain))
            data = {"domains": [{"id": "shop", "at": "db/shop"}]}
            model._check_domain_engines(data, sc.bricks, tmp, out)
            self.assertEqual(out, ["scenario.yaml: domains[shop].at: db/shop: db runs engine 13, "
                                   "outside domain shop's engines (>=17; master spec 5.4)"])
            out.clear()
            model._check_domain_engines({"domains": [{"id": "shop", "at": {
                "shop": "db/shop"}}]}, sc.bricks, tmp, out)
            self.assertIn("domains[shop].at.shop: db/shop", out[0])
            out.clear()
            sc.bricks["db"].engine = "19"
            model._check_domain_engines(data, sc.bricks, tmp, out)
            self.assertEqual(out, [])
            (ddir / "domain.yaml").write_text(yaml.safe_dump({"title": "no range"}))
            sc.bricks["db"].engine = "13"
            model._check_domain_engines(data, sc.bricks, tmp, out)
            self.assertEqual(out, [])


class TestManagedEngineRefusal(FogbankCopyTest):
    """A managed-db server on an engine without `managed` (master spec 5.2):
    fixture-fogbank's db is a managed-db server on postgres 0.9.0, here
    fixture-engines' own brick (0.6.0) given the scenario's pinned version."""

    def give_engines(self, managed):
        shutil.copytree(FIXTURE_ENGINES / "bricks" / "postgres",
                        self.scenario / "bricks" / "postgres")

        def edit(d):
            d["version"] = "0.9.0"
            d["image"] = "127.0.0.1:5000/dbagm/postgres:0.9.0"
            next(e for e in d["engines"] if e["engine"] == "19")["managed"] = managed
        self.edit_yaml("bricks/postgres/brick.yaml", edit)

    def test_managed_engine_accepted(self):
        self.give_engines(True)
        self.assertEqual(self.load().bricks["db"].engine_entry["managed"], True)

    def test_engine_without_managed_refused(self):
        self.give_engines(False)
        self.assertRefused("nodes[db].provider.kind: managed-db on engine 19 of postgres 0.9.0, "
                           "which has no managed mode")

    def test_brick_without_engines_keeps_v1_1(self):
        self.load()


# --- v1.3: the provider-move change and a managed server's seeds (chunk 1a;
# v1.3 master spec 6.2, 6.4, 9.1, 12; capture W1 §1.1 to §1.3) -------------------

class TestReplicationSettingRules(unittest.TestCase):
    """The provider's envelopes and the two log rules (capture W1 §1.3),
    which the loader and the provider's set-param share."""

    def problem(self, setting, value, engine="19", storage="20G"):
        return model.replication_setting_problem(setting, value, engine, storage)

    def test_modifiable_list(self):
        for setting in (model.REPLICATION_SWITCH, model.SLOT_KEEP_SIZE, model.SLOT_IDLE_TIMEOUT):
            self.assertIn(setting, model.MODIFIABLE_SETTINGS)
        self.assertIn(model.REPLICATION_SWITCH, model.STATIC_SETTINGS)
        for setting in (model.SLOT_KEEP_SIZE, model.SLOT_IDLE_TIMEOUT):
            self.assertNotIn(setting, model.STATIC_SETTINGS)
        for setting in ("wal_level", "max_wal_senders", "max_replication_slots",
                        "log_replication_commands"):
            self.assertNotIn(setting, model.MODIFIABLE_SETTINGS)

    def test_switch(self):
        for value in ("on", "off", True, False, "'on'", "OFF"):
            self.assertIsNone(self.problem(model.REPLICATION_SWITCH, value), value)
        for value in ("yes", 1, "logical"):
            self.assertEqual(self.problem(model.REPLICATION_SWITCH, value), "is not on or off")

    def test_slot_keep_size(self):
        for value in ("64MB", "1GB", "20GB", "65536kB"):
            self.assertIsNone(self.problem(model.SLOT_KEEP_SIZE, value), value)
        self.assertEqual(self.problem(model.SLOT_KEEP_SIZE, -1),
                         "is -1 (unlimited), which the provider refuses")
        self.assertEqual(self.problem(model.SLOT_KEEP_SIZE, "-1"),
                         "is -1 (unlimited), which the provider refuses")
        for value in (4096, "4096", "1G", "4 parsecs", True):
            self.assertEqual(self.problem(model.SLOT_KEEP_SIZE, value),
                             "is not a size with a unit (64MB, 4GB)", value)
        self.assertEqual(self.problem(model.SLOT_KEEP_SIZE, "32MB"),
                         "lies below the envelope's min 64MB")
        self.assertEqual(self.problem(model.SLOT_KEEP_SIZE, "21GB"),
                         "lies above the server's allocated storage 20G")

    def test_slot_idle_timeout(self):
        for value in ("1h", "60min", "1d", "7d", "3600s"):
            self.assertIsNone(self.problem(model.SLOT_IDLE_TIMEOUT, value), value)
        for value in (0, "0", 3600, "1 fortnight"):
            self.assertEqual(self.problem(model.SLOT_IDLE_TIMEOUT, value),
                             "is not a time with a unit (1h, 1d)", value)
        self.assertEqual(self.problem(model.SLOT_IDLE_TIMEOUT, "30min"),
                         "lies below the envelope's min 1h")
        self.assertEqual(self.problem(model.SLOT_IDLE_TIMEOUT, "0h"),
                         "lies below the envelope's min 1h")
        self.assertEqual(self.problem(model.SLOT_IDLE_TIMEOUT, "8d"),
                         "lies above the envelope's max 7d")
        self.assertEqual(self.problem(model.SLOT_IDLE_TIMEOUT, "1d", engine="17"),
                         "does not exist on engine 17 (from 18)")
        self.assertIsNone(self.problem(model.SLOT_IDLE_TIMEOUT, "1d", engine="18"))

    def test_other_settings(self):
        self.assertIsNone(self.problem("work_mem", "-1"))

    def test_log_prefix(self):
        for value in (model.DEFAULT_LOG_LINE_PREFIX, "%t %u", "%-10u %m", "%m user=%5u "):
            self.assertIsNone(model.log_prefix_problem(value), value)
        self.assertEqual(model.log_prefix_problem("%m [%p] db=%d "), "keeps no user (%u)")
        self.assertEqual(model.log_prefix_problem("user=%u "), "keeps no timestamp (%m or %t)")
        self.assertEqual(model.log_prefix_problem("%%m %%u [%p]"),
                         "keeps neither a timestamp (%m or %t) nor the user (%u)")
        self.assertEqual(model.log_prefix_problem(""),
                         "keeps neither a timestamp (%m or %t) nor the user (%u)")

    def test_log_min_messages(self):
        for value in ("warning", "log", "debug5", "'error'", "warning, checkpointer:debug1"):
            self.assertIsNone(model.log_min_messages_problem(value), value)
        self.assertEqual(model.log_min_messages_problem("fatal"), "fatal is above log")
        self.assertEqual(model.log_min_messages_problem("PANIC"), "PANIC is above log")
        self.assertEqual(model.log_min_messages_problem("warning, walsender:fatal"),
                         "warning, walsender:fatal is above log")
        self.assertEqual(model.log_min_messages_problem("loud"), "loud is not a log level")


class TestManagedSeedRefusals(FogbankCopyTest):
    """A managed server's seeds (v1.3 master spec 6.2, 6.4; capture W1
    §1.2): fixture-fogbank's db is a managed-db server, archive a vm."""

    P = "scenario.yaml: nodes[db].provider.parameters"
    HBA = "nodes/db/pg_hba.conf"
    CONF = "nodes/db/postgresql.conf"

    def append(self, rel, text):
        path = self.scenario / rel
        path.write_text(path.read_text() + text)

    def test_fixture_and_example_scenario_load(self):
        self.load()
        model.load_scenario(REPO_ROOT / "scenarios" / "skerrow-ferries-cloud")

    def test_network_replication_line_refused(self):
        self.append(self.HBA, "host replication all 10.0.0.0/8 scram-sha-256\n"
                              "hostssl shop,replication repl 0.0.0.0/0 scram-sha-256\n"
                              "hostnossl replication all 0.0.0.0/0 reject\n")
        problems = self.assertRefused(
            f"{self.HBA}: line 9: host replication all 10.0.0.0/8 scram-sha-256: a network line "
            "naming replication on a managed server: no physical replication reaches it but "
            "through the provider's reject (v1.3 master spec 6.2)",
            f"{self.HBA}: line 10: hostssl shop,replication repl",
            f"{self.HBA}: line 11: hostnossl replication all")
        self.assertEqual(len([p for p in problems if "naming replication" in p]), 3)

    def test_network_replication_line_on_a_vm_kept(self):
        self.append("nodes/archive/pg_hba.conf", "host replication all 10.0.0.0/8 "
                                                 "scram-sha-256\n")
        self.load()

    def test_local_line_still_required(self):
        path = self.scenario / self.HBA
        path.write_text(path.read_text().replace("local   replication postgres            peer\n",
                                                 ""))
        self.assertRefused(f"{self.HBA}: no local line allows a replication connection for "
                           "postgres (local replication postgres peer")

    def test_log_line_prefix_keeps_who_and_when(self):
        self.parameter_set("set", log_line_prefix="%m [%p] db=%d ")
        self.assertRefused(f"{self.P}.set.log_line_prefix: '%m [%p] db=%d ' keeps no user (%u) "
                           "(a managed server's log says who and when; v1.3 master spec 6.4)")
        self.parameter_set("set", log_line_prefix="%t user=%u ")
        self.load()

    def test_switch_and_slot_bounds_within_the_envelopes(self):
        self.parameter_set("set", **{"fogbank.logical_replication": "maybe",
                                     "max_slot_wal_keep_size": "-1",
                                     "idle_replication_slot_timeout": "8d"})
        self.assertRefused(
            f"{self.P}.set.fogbank.logical_replication: maybe is not on or off (the provider's "
            "envelope; v1.3 master spec 6.1)",
            f"{self.P}.set.max_slot_wal_keep_size: -1 is -1 (unlimited), which the provider "
            "refuses",
            f"{self.P}.set.idle_replication_slot_timeout: 8d lies above the envelope's max 7d")
        self.parameter_set("set", **{"fogbank.logical_replication": "on",
                                     "max_slot_wal_keep_size": "30GB",
                                     "idle_replication_slot_timeout": "1d"})
        self.assertRefused(f"{self.P}.set.max_slot_wal_keep_size: 30GB lies above the server's "
                           "allocated storage 20G")
        self.parameter_set("set", max_slot_wal_keep_size="5GB")
        self.load()

    def test_switch_static_bounds_dynamic(self):
        self.parameter_set("pending", **{"fogbank.logical_replication": True,
                                         "max_slot_wal_keep_size": "5GB"})
        problems = self.assertRefused(f"{self.P}.pending.max_slot_wal_keep_size: a dynamic "
                                      "setting; pending names static settings only")
        self.assertFalse([p for p in problems if "fogbank.logical_replication" in p])

    def test_log_min_messages_bounded_while_the_switch_is_on(self):
        self.parameter_set("set", log_min_messages="fatal")
        self.load()                                 # the switch off: v1.1's envelope
        self.parameter_set("pending", **{"fogbank.logical_replication": "on"})
        self.assertRefused(f"{self.P}.set.log_min_messages: fatal is above log: with the "
                           "replication switch on, the walsender commands' LOG lines must reach "
                           "the log (v1.3 master spec 6.4)")
        self.parameter_set("set", log_min_messages="log")
        self.load()

    def test_seed_log_min_messages_bounded_while_the_switch_is_on(self):
        self.append(self.CONF, "log_min_messages = panic\n")
        self.load()
        self.parameter_set("set", **{"fogbank.logical_replication": "on"})
        self.assertRefused(f"{self.CONF}: log_min_messages: panic is above log, and the "
                           "parameter set turns the replication switch on (v1.3 master spec 6.4)")
        self.parameter_set("set", log_min_messages="warning")   # the seed's still in force
        self.assertRefused(f"{self.CONF}: log_min_messages: panic is above log")


class MoveCopyTest(FogbankCopyTest):
    """fixture-fogbank with a third postgres node, own (no provider:), I2
    expecting change and a provider-move naming it."""

    K = "gm/answer-key.yaml: changes[bring-db-home]"

    def setUp(self):
        super().setUp()

        def edit(d):
            own = copy.deepcopy(self.node(d, "archive"))
            own["name"] = "own"
            del own["provider"]
            own["resources"] = {"limits": {"cpu": 0.25, "memory": "256M"},
                                "reservations": {"cpu": 0.1, "memory": "128M", "disk": "1G"}}
            d["nodes"].append(own)
            d["designed_for"]["placement"]["own"] = "host-1"
            d["issues"].append({"id": "I2", "complaint": "Bring the database home.",
                                "expected_resolution": "change", "covers": []})
            d["difficulty"]["score"] += 3
        self.scenario_yaml(edit)
        check = self.scenario / "gm" / "checks" / "moved.sh"
        check.parent.mkdir(exist_ok=True)
        check.write_text("#!/bin/sh\nexit 1\n")
        self.edit_yaml("gm/answer-key.yaml", lambda d: d.update(changes=[{
            "id": "bring-db-home", "issue": "I2", "kind": "provider-move",
            "from": {"node": "db", "engine": "19"}, "to": {"node": "own", "engine": "19"},
            "methods_accepted": ["logical", "dump-restore"],
            "constraints": {"keep": ["backups", "monitoring"]},
            "egress": {"volume_gib": 40, "estimate": 3.2, "waiver": "not-eligible"},
            "end_state": [{"script": "checks/moved.sh", "at_handover": 1}],
            "deliverables": ["plan", "rollback", "execution-report", "retirement"],
            "acceptable": {"diagnosis": "the database moved home"}}]))

    def change(self, **values):
        def edit(d):
            entry = d["changes"][0]
            for key, value in values.items():
                if value is None:
                    entry.pop(key, None)
                else:
                    entry[key] = value
        self.edit_yaml("gm/answer-key.yaml", edit)


class TestProviderMove(MoveCopyTest):

    def test_out_of_managed_loads_normalised(self):
        change, = self.load().answer_key["changes"]
        self.assertEqual(change["kind"], model.PROVIDER_MOVE)
        self.assertEqual(change["egress"], {"volume_gib": 40.0, "estimate": 3.2,
                                            "waiver": "not-eligible"})
        self.assertEqual(change["direction"], "out")
        self.assertEqual(change["deliverables"],
                         ["plan", "rollback", "execution-report", "retirement"])
        self.assertEqual(change["constraints"]["keep"],
                         [model.KEEP_BACKUPS, model.KEEP_MONITORING])

    def test_into_managed_from_a_vm(self):
        self.change(**{"from": {"node": "archive", "engine": "19"},
                       "to": {"node": "db", "engine": "19"}, "egress": None,
                       "methods_accepted": ["blue-green"]})
        change, = self.load().answer_key["changes"]
        self.assertEqual((change["direction"], change["egress"]), ("into", None))

    def test_into_managed_from_a_node_of_its_own(self):
        self.change(**{"from": {"node": "own", "engine": "19"},
                       "to": {"node": "db", "engine": "19"}, "egress": None,
                       "deliverables": ["plan"]})
        self.assertEqual(self.load().answer_key["changes"][0]["direction"], "into")

    def test_other_kinds_carry_none(self):
        self.change(kind="replication-setup", methods_accepted=["streaming"], egress=None,
                    deliverables=["plan"])
        change, = self.load().answer_key["changes"]
        self.assertEqual((change["egress"], change["direction"]), (None, None))

    def test_plan_only_move_without_ends(self):
        self.scenario_yaml(lambda d: d["issues"][-1].update(expected_resolution="propose"))
        self.change(**{"from": None, "to": None, "end_state": [], "egress": None,
                       "deliverables": ["plan"],
                       "acceptable": {"diagnosis": "x", "proposal": "a staged move"}})
        change, = self.load().answer_key["changes"]
        self.assertEqual((change["from"], change["to"], change["direction"]), (None, None, None))

    def test_a_check_entry_s_expect(self):
        # v1.3 capture W2 §2.10: a mapping, kept as written; anything else refused
        expect = {"roles": ["app"], "within": 30}
        self.change(end_state=[{"script": "checks/moved.sh", "at_handover": 1,
                                "expect": expect}])
        change, = self.load().answer_key["changes"]
        self.assertEqual(change["end_state"][0]["expect"], expect)
        for bad in (["app"], "app", None):
            with self.subTest(expect=bad):
                self.change(end_state=[{"script": "checks/moved.sh", "at_handover": 1,
                                        "expect": bad}])
                self.assertRefused(f"{self.K}.end_state[0].expect: not a mapping")

    def test_ends_postgres_nodes(self):
        self.change(to={"node": "bastion", "engine": "19"}, egress=None)
        self.assertRefused(f"{self.K}.to.node: bastion is not a postgres node (a provider-move's "
                           "ends are; v1.3 master spec 9.1)")

    def test_one_managed_end_and_one_self_managed(self):
        self.change(to={"node": "db", "engine": "19"}, egress=None)
        self.assertRefused(f"{self.K}: from db and to db are both managed-db servers; a "
                           "provider-move has one managed end and one self-managed end (v1.3 "
                           "master spec 9.1)")
        self.change(**{"from": {"node": "archive", "engine": "19"}})
        self.change(to={"node": "own", "engine": "19"})
        self.assertRefused(f"{self.K}: from archive and to own are both self-managed; a "
                           "provider-move has one managed end and one self-managed end")

    def test_methods(self):
        self.change(methods_accepted=["logical", "pglogical"])
        self.assertRefused(f"{self.K}.methods_accepted: 'pglogical' is not one of dump-restore, "
                           "logical, blue-green (a provider-move's methods)")

    def test_egress_only_leaving_fogbank(self):
        self.change(**{"from": {"node": "own", "engine": "19"},
                       "to": {"node": "db", "engine": "19"}, "deliverables": ["plan"]})
        self.assertRefused(f"{self.K}.egress: only on a provider-move leaving Fogbank (from a "
                           "Fogbank server to a node with no provider; v1.3 master spec 8)")
        self.change(**{"from": {"node": "db", "engine": "19"},
                       "to": {"node": "own", "engine": "19"}, "kind": "replication-setup",
                       "methods_accepted": ["streaming"]})
        self.assertRefused(f"{self.K}.egress: only on a provider-move leaving Fogbank")

    def test_egress_shape_and_figures(self):
        self.change(egress={"volume_gib": 40, "estimate": 3.2})
        self.assertRefused(f"{self.K}.egress: not {{volume_gib, estimate, waiver}}")
        self.change(egress={"volume_gib": 0, "estimate": -1, "waiver": "maybe"})
        self.assertRefused(f"{self.K}.egress.volume_gib: 0 is not a positive number of GiB",
                           f"{self.K}.egress.estimate: -1 is not an amount (a number, 0 or more)",
                           f"{self.K}.egress.waiver: 'maybe' is not eligible or not-eligible")
        self.change(egress={"volume_gib": 0.5, "estimate": 0, "waiver": "eligible"})
        self.assertEqual(self.load().answer_key["changes"][0]["egress"],
                         {"volume_gib": 0.5, "estimate": 0.0, "waiver": "eligible"})

    def test_retirement_only_from_a_fogbank_server(self):
        self.change(**{"from": {"node": "own", "engine": "19"},
                       "to": {"node": "db", "engine": "19"}, "egress": None})
        self.assertRefused(f"{self.K}.deliverables: retirement: only on a provider-move whose "
                           "from.node is a Fogbank server (v1.3 master spec 9.1)")
        self.change(**{"from": {"node": "archive", "engine": "19"}})
        self.load()                                 # a vm is a Fogbank server too
        self.change(kind="replication-setup", methods_accepted=["streaming"])
        self.assertRefused(f"{self.K}.deliverables: retirement: only on a provider-move")


# --- v1.2: changes, scheduled deliveries, mappings (chunk 1b; master spec 7.1,
# 7.3, 7.5, 8.3, 9; capture W1 §4, §5) -------------------------------------------

FIXTURE_CHANGE = FIXTURES / "fixture-change"
FIXTURE_PANEL = FIXTURES / "fixture-panel"


class TestChangeFixture(unittest.TestCase):

    def test_loads_normalised(self):
        sc = model.load_scenario(FIXTURE_CHANGE)
        change, = sc.answer_key["changes"]
        self.assertEqual(list(change), ["id", "issue", "kind", "from", "to", "methods_accepted",
                                        "constraints", "end_state", "panel_path",
                                        "deliverables", "acceptable", "egress", "direction"])
        self.assertEqual((change["egress"], change["direction"]), (None, None))   # D859
        self.assertEqual((change["from"], change["to"]),
                         ({"node": "db", "engine": "19"}, {"node": "db", "engine": "19"}))
        self.assertEqual(change["constraints"], {
            "window": {"start": "handover+10m", "end": "handover+50m"},
            "downtime": {"budget": 300, "best": 30, "producers": ["producer"],
                         "consumers": [], "degraded_p99_ms": None},
            "data_loss": "none", "keep": ["the weekly revenue report"]})
        self.assertEqual(change["panel_path"], [])
        self.assertEqual(sc.data["difficulty"]["score"], 6)

    def test_scheduled_as_loaded(self):
        sc = model.load_scenario(FIXTURE_CHANGE)
        self.assertEqual(sc.scheduled, {"handouts": [{
            "id": "mapping-v2", "at": 40, "file": "player/scheduled/mapping-v2.md",
            "name": "mapping-v2.md",
            "announce": "The analysts sent a revised mapping: ~/mapping-v2.md"}],
            "releases": []})
        self.assertEqual(sc.data["scheduled"]["handouts"][0]["at"], "handover+40m")
        self.assertEqual(model.load_scenario(FIXTURE_SCENARIO).scheduled,
                         {"handouts": [], "releases": []})

    def test_change_is_a_resolution_kind_not_a_faults(self):
        self.assertIn("change", model.RESOLUTION_KINDS)
        self.assertNotIn("change", model.FAULT_RESOLUTION_KINDS)

    def test_in_play_minutes(self):
        self.assertEqual(model.in_play_minutes("handover+0m"), 0)
        self.assertEqual(model.in_play_minutes("handover+90m"), 90)
        for bad in ("handover-2h", "handover+1h", "+40m", 40, None):
            self.assertIsNone(model.in_play_minutes(bad))


class ChangeCopyTest(RefusalAsserts, ScenarioCopyTest):
    """A fresh copy of fixture-change per test: I2 expects change, the
    answer key's orders-new-schema names it, a scheduled handout."""

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-change"
        shutil.copytree(FIXTURE_CHANGE, self.scenario)

    def change(self, **values):
        def edit(d):
            entry = d["changes"][0]
            for key, value in values.items():
                if value is None:
                    entry.pop(key, None)
                else:
                    entry[key] = value
        self.edit_yaml("gm/answer-key.yaml", edit)

    def issue(self, iid, **values):
        def edit(d):
            issue = next(i for i in d["issues"] if i["id"] == iid)
            issue.update(values)
        self.edit_yaml("scenario.yaml", edit)


class TestChangeRefusals(ChangeCopyTest):

    def test_issue_expecting_change_needs_a_change(self):
        self.edit_yaml("gm/answer-key.yaml", lambda d: d.pop("changes"))
        self.edit_yaml("scenario.yaml", lambda d: d["difficulty"].update(score=3))
        self.assertRefused("issues[I2].expected_resolution: change, but no change entry")

    def test_change_issue_covering_nothing_is_no_false_alarm(self):
        sc = self.load()
        self.assertEqual(next(i for i in sc.data["issues"] if i["id"] == "I2")["covers"], [])

    def test_change_issue_covers_traps_of_any_kind(self):
        self.issue("I2", covers=["f1"])        # f1 lists no change resolution: a trap
        self.edit_yaml("scenario.yaml", lambda d: next(
            f for f in d["fault_instances"] if f["id"] == "f1").update(visibility="known"))
        self.load()

    def test_change_names_an_issue_expecting_change_or_propose(self):
        self.change(issue="I1")
        self.assertRefused("changes[orders-new-schema].issue: issue I1 expects fix; a change's "
                           "issue expects change, or propose")
        self.change(issue="I9")
        self.assertRefused("changes[orders-new-schema].issue: I9 is not an issue")

    def test_plan_only_change(self):
        self.issue("I2", expected_resolution="propose")
        self.change(**{"from": None, "to": None, "end_state": [], "constraints": None})
        self.assertRefused("changes[orders-new-schema].acceptable.proposal: missing (a plan-only")
        self.change(acceptable={"diagnosis": "x", "proposal": "a staged plan"})
        change, = self.load().answer_key["changes"]
        self.assertEqual((change["from"], change["to"], change["end_state"]), (None, None, []))
        self.assertEqual(change["constraints"], {"window": None, "downtime": None,
                                                 "data_loss": "none", "keep": []})

    def test_from_and_to_required_unless_plan_only(self):
        self.change(**{"to": None, "end_state": []})
        self.assertRefused("changes[orders-new-schema].to: missing (only a plan-only change",
                           "changes[orders-new-schema].end_state: no change check")

    def test_nodes_and_pinned_engines(self):
        self.change(**{"from": {"node": "db", "engine": 13},
                       "to": {"node": "nowhere", "engine": "19"}})
        self.assertRefused("changes[orders-new-schema].from.engine: 13, but db is pinned to "
                           "engine 19", "changes[orders-new-schema].to.node: nowhere is not a "
                           "node")

    def test_kind_methods_deliverables_keys(self):
        self.change(kind="pg-minor-upgrade", methods_accepted=[], deliverables=["plan", "memo"],
                    colour="red")
        self.assertRefused("changes[orders-new-schema].kind: 'pg-minor-upgrade' is not one of",
                           "changes[orders-new-schema].methods_accepted: not a non-empty list",
                           "changes[orders-new-schema].deliverables: 'memo' is not one of",
                           "changes[orders-new-schema].colour: not a key of a change")

    def test_constraints(self):
        self.change(constraints={
            "window": {"start": "handover+50m", "end": "handover+10m"},
            "downtime": {"budget": "five", "best": 30, "producers": ["db"]},
            "data_loss": "some", "keep": "standby"})
        self.assertRefused(
            "constraints.window: ends at or before its start",
            "constraints.downtime.budget: 'five' is not a number of seconds",
            "constraints.downtime.producers: db is not a scheduler node",
            "constraints.data_loss: 'some'; only none",
            "constraints.keep: not a list")
        self.change(constraints={"window": {"start": "14:00", "end": "handover+10m"}})
        self.assertRefused("constraints.window.start: '14:00' is not handover+<N>m")

    def test_downtime_consumers_and_degraded_p99(self):
        # capture W3 §15.3 (spec D797): both optional
        self.change(constraints={"downtime": {
            "budget": 60, "best": 10, "producers": ["producer"], "consumers": ["db"],
            "degraded_p99_ms": 0, "tolerance": 5}})
        self.assertRefused("constraints.downtime: not {budget, best, producers}, with consumers "
                           "and degraded_p99_ms optional")
        self.change(constraints={"downtime": {
            "budget": 60, "best": 10, "producers": ["producer"], "consumers": ["db"],
            "degraded_p99_ms": 0}})
        self.assertRefused("constraints.downtime.consumers: db is not a scheduler node",
                           "constraints.downtime.degraded_p99_ms: 0 is not a positive number")
        self.change(constraints={"downtime": {
            "budget": 60, "best": 10, "producers": ["producer"], "consumers": [],
            "degraded_p99_ms": True}})
        self.assertRefused("constraints.downtime.consumers: not a non-empty list",
                           "constraints.downtime.degraded_p99_ms: True is not a positive number")
        self.change(constraints={"downtime": {
            "budget": "1m", "best": 10, "producers": ["producer"], "consumers": ["producer"],
            "degraded_p99_ms": 250.5}})
        change, = self.load().answer_key["changes"]
        self.assertEqual(change["constraints"]["downtime"], {
            "budget": 60, "best": 10, "producers": ["producer"], "consumers": ["producer"],
            "degraded_p99_ms": 250.5})

    def test_checks_exist_under_gm(self):
        self.change(end_state=[{"script": "checks/absent.sh", "at_handover": "one"},
                               {"script": "checks/rows-match.sh", "at_handover": 1,
                                "on": "ghost"}])
        self.assertRefused("end_state[0].script: gm/checks/absent.sh: missing file",
                           "end_state[0].at_handover: 'one' is not an exit code",
                           "end_state[1].on: ghost is not a node")

    def test_panel_path_names_declared_buttons(self):
        self.change(panel_path=["cutover-stop"])
        self.assertRefused("changes[orders-new-schema].panel_path: cutover-stop is not a button")

    def test_duplicate_change(self):
        self.edit_yaml("gm/answer-key.yaml", lambda d: d["changes"].append(d["changes"][0]))
        self.edit_yaml("scenario.yaml", lambda d: d["difficulty"].update(score=9))
        self.assertRefused("changes[orders-new-schema]: duplicate change id")


class TestChangeDifficulty(ChangeCopyTest):

    def test_a_change_counts_three(self):
        self.edit_yaml("scenario.yaml", lambda d: d["difficulty"].update(score=4))
        self.assertRefused("difficulty.score: 4, but the scenario has 3 fault instance(s), "
                           "each worth 1, and 1 change(s), each worth 3: 6")


class TestMappingRefusals(ChangeCopyTest):

    def test_schema_mapping_needs_v1(self):
        shutil.rmtree(self.scenario / "mapping")
        self.assertRefused("mapping/v1.yaml: missing file (change orders-new-schema is a "
                           "schema-mapping mission")

    def test_versions_without_a_gap_and_names(self):
        (self.scenario / "mapping" / "v2.yaml").rename(self.scenario / "mapping" / "v3.yaml")
        (self.scenario / "mapping" / "final.yaml").write_text("tables: {}\n")
        self.assertRefused("mapping/v2.yaml: missing file (the mapping's versions are numbered",
                           "mapping/final.yaml: not a mapping source's name")

    def test_source_is_a_map(self):
        (self.scenario / "mapping" / "v2.yaml").write_text("- a list\n")
        self.assertRefused("mapping/v2.yaml: not a map")

    # chunk 12 (capture W3 §16.1, §16.2): the GM keys and the handouts' digest

    def test_a_stale_handout_refuses_the_scenario(self):
        path = self.scenario / "mapping" / "v2.yaml"
        path.write_text(path.read_text().replace("times 100", "times one hundred"))
        missing = self.assertRefused(
            "player/scheduled/mapping-v2.md: stale: its digest line is not mapping/v2.yaml's "
            "(never edit the handout by hand; run gmctl mapping render <scenario>)")
        self.assertFalse(any("mapping-v1.md" in m for m in missing))
        mapping.render(self.scenario)
        self.load()

    def test_a_handout_edited_by_hand_or_missing(self):
        handout = self.scenario / "player" / "mapping-v1.md"
        handout.write_text(handout.read_text().replace("customer time", "local time"))
        self.load()                          # the digest is the source's, not the handout's
        lines = handout.read_text().splitlines()
        handout.write_text("\n".join(lines[:-1]) + "\n")
        self.assertRefused("player/mapping-v1.md: stale")
        handout.unlink()
        self.assertRefused("player/mapping-v1.md: missing file (the handout of "
                           "mapping/v1.yaml; run gmctl mapping render <scenario>)")

    def test_the_gm_keys(self):
        def edit(d):
            del d["databases"]["to"]
            d["extra"] = 1
            orders = d["tables"]["orders"]
            orders["key"] = "order_id"
            orders["rows"][0]["sql"] = ""
            orders["rows"][1]["new_field"] = "placed at"
            orders["rows"].append({"old_field": None, "old_type": None, "new_field": None,
                                   "new_type": None, "notes": ""})
            orders["rows"].append({"old_field": "id", "old_type": "integer",
                                   "new_field": "order_id", "new_type": "bigint"})
            d["tables"]["audit"] = {"rows": []}
            d["added_tables"] = {"currencies": {"rows": [
                {"old_field": "code", "old_type": "text", "new_field": "code",
                 "new_type": "text", "notes": ""}]}}
        self.edit_yaml("mapping/v1.yaml", edit)
        self.assertRefused(
            "mapping/v1.yaml: extra: not a mapping source's key",
            "mapping/v1.yaml: databases: missing or not {from: <legacy database>, to: <target "
            "database>}",
            "mapping/v1.yaml: tables.orders.key: not a list of new columns",
            "mapping/v1.yaml: tables.orders.rows[0].sql: not an expression",
            "mapping/v1.yaml: tables.orders.rows[1].new_field: not a column name",
            "mapping/v1.yaml: tables.orders.rows[2]: neither old_field nor new_field",
            "mapping/v1.yaml: tables.orders.rows[3].notes: missing",
            "mapping/v1.yaml: tables.orders.rows[3]: order_id: a second row of that identity",
            "mapping/v1.yaml: tables.audit.new_table: missing (<schema.table>, or null: "
            "dropped)",
            "mapping/v1.yaml: added_tables.currencies: not <schema.table>",
            "mapping/v1.yaml: added_tables.currencies.rows[0].old_field: an added table's row "
            "has no old field",
            "mapping/v1.yaml: added_tables.currencies.rows[0].sql: missing")


class TestScheduledRefusals(ChangeCopyTest):

    def scheduled(self, change):
        self.edit_yaml("scenario.yaml", lambda d: change(d["scheduled"]))

    def test_handout(self):
        def edit(s):
            s["handouts"][0].update(at="handover+90m", file="gm/notes.md", name="README.md")
            s["handouts"].append({"id": "mapping-v2", "at": "40m", "file": "player/absent.md",
                                  "name": "a/b", "announce": ""})
        self.scheduled(edit)
        # items are labelled as the template schema labels them: by name first
        self.assertRefused(
            "scheduled.handouts[README.md].at: handover+90m is not within the session (60",
            "scheduled.handouts[README.md].file: gm/notes.md is under gm/",
            "scheduled.handouts[README.md].name: README.md is already delivered",
            "scheduled.handouts[a/b]: duplicate scheduled id",
            "scheduled.handouts[a/b].at: '40m' is not handover+<N>m",
            "player/absent.md: missing file",
            "scheduled.handouts[a/b].name: 'a/b' is not a file name",
            "scheduled.handouts[a/b].announce: not a text")

    def test_missing_handout_key(self):
        self.scheduled(lambda s: s["handouts"][0].pop("announce"))
        self.assertRefused("scenario.yaml: scheduled.handouts[mapping-v2.md].announce: missing")

    def test_release_needs_its_folders(self):
        self.scheduled(lambda s: s.update(releases=[
            {"id": "orders-2-4", "at": "handover+30m", "apps": ["producer", "db"],
             "release": "v2-4"}], colour=[]))
        self.assertRefused("scheduled.releases[orders-2-4].release: releases/v2-4/producer/: "
                           "missing folder",
                           "scheduled.releases[orders-2-4].apps: db is not a scheduler node",
                           "scheduled.colour: not one of handouts, releases")
        folder = self.scenario / "releases" / "v2-4" / "producer"
        folder.mkdir(parents=True)
        (folder / "queries.yaml").write_text("queries: {}\n")
        def fix(s):
            s.pop("colour")
            s["releases"][0]["apps"] = ["producer"]
        self.scheduled(fix)
        self.assertEqual(self.load().scheduled["releases"][0]["at"], 30)


# --- v1.2: the panel's player side (chunk 7; master spec 6.8) ----------------------

class TestPanelPlayerSide(RefusalAsserts, ScenarioCopyTest):
    """The loader's lint of the panel's player fields and its staleness
    check of player/panel.md, on a fresh copy of fixture-panel."""

    def setUp(self):
        super().setUp()
        self.scenario = self.tmp / "fixture-panel"
        shutil.copytree(FIXTURE_PANEL, self.scenario)

    def button(self, bid, **change):
        def edit(d):
            next(b for b in d["panel"]["buttons"] if b["id"] == bid).update(change)
        self.edit_yaml("scenario.yaml", edit)
        from tools.gm import panelpage
        panelpage.generate(self.scenario)

    def test_loads(self):
        self.load()

    def test_a_field_naming_a_fault_instance_refuses(self):
        self.button("run-job", description="Rebuilds the index on customer_id now.")
        missing = self.assertRefused(
            "scenario.yaml: panel.buttons[run-job].description: names fault instance f2's "
            "parameter value 'customer_id': a player field gives nothing away")
        self.assertEqual(len(missing), 1)
        self.button("run-job", description="Runs the fixture-job-timezone check.")
        self.assertRefused("names fault instance f3's fault id 'fixture-job-timezone'")
        self.button("run-job", description="Runs it.",
                    ack={"done": "Random_page_cost left at the spinning-disk default on SSD "
                                 "storage, at {time}"})
        self.assertRefused("panel.buttons[run-job].ack.done: names fault instance f1's title")

    def test_a_spoiler_word_refuses(self):
        self.button("run-report", confirm="This runs the planted report. Continue?")
        self.assertRefused("scenario.yaml: panel.buttons[run-report].confirm: names the "
                           "spoiler word 'planted'")

    def test_a_stale_page_refuses(self):
        def edit(d):
            d["panel"]["teams"]["ops"] = "Operations"
        self.edit_yaml("scenario.yaml", edit)
        missing = self.assertRefused("player/panel.md: generated_from: scenario.yaml panel: "
                                     "(expanded) changed since the page was generated (its "
                                     "digest differs): stale page: regenerate with the "
                                     "control-panel skill")
        self.assertEqual(len(missing), 1)

    def test_a_page_without_a_panel_refuses(self):
        self.edit_yaml("scenario.yaml", lambda d: d.pop("panel"))
        self.edit_yaml("gm/answer-key.yaml", lambda d: d.pop("panel"))
        self.assertRefused("player/panel.md: the scenario declares no panel: remove the page")
        (self.scenario / "player" / "panel.md").unlink()
        self.assertRefused("player/panel.md: missing file (nodes[bastion].seed_files.panel.md)")
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "bastion")["seed_files"].pop(
            "panel.md"))
        self.load()


# --- v1.2: faults and domains per engine (chunk 8; master spec 5.4, 15 item 3) ---

PROVIDER_FAULTS = ("capacity-undersized-server", "cost-idle-server", "cost-oversized-server",
                   "cost-storage-over-allocated", "managed-pending-reboot")


def _postgres_ranges(fault_data):
    return [b.get("engines") for b in fault_data["applies_to"]["bricks"] if b.get("id") == "postgres"]


class TestFaultEngines(unittest.TestCase):
    """The ranges of the catalog's postgres faults and the per-engine
    runner's groups (tools/tests/fault-engines-test.sh)."""

    def faults(self):
        out = {}
        for path in sorted((REPO_ROOT / "faults").glob("*/fault.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            if _postgres_ranges(data):
                out[data["id"]] = data
        return out

    def groups(self):
        import subprocess
        listed = subprocess.run(["sh", str(REPO_ROOT / "tools/tests/fault-engines-test.sh"),
                                 "--list"], check=True, capture_output=True, text=True).stdout
        return [line.split() for line in listed.splitlines() if line.strip()]

    def test_provider_faults_are_ranged_from_17(self):
        faults = self.faults()
        provider = sorted(f for f, d in faults.items() if d["injection"]["kind"] == "provider")
        self.assertEqual(provider, sorted(PROVIDER_FAULTS))
        for fid in PROVIDER_FAULTS:
            with self.subTest(fault=fid):
                self.assertEqual(_postgres_ranges(faults[fid]), [">=17"])
                self.assertTrue(model.engine_in_range("19", ">=17"))
                self.assertFalse(model.engine_in_range("13", ">=17"))

    def test_the_runner_covers_every_other_postgres_fault_once(self):
        faults = self.faults()
        others = sorted(f for f, d in faults.items() if d["injection"]["kind"] != "provider")
        listed = [f for row in self.groups() for f in row[3:]]
        self.assertEqual(sorted(listed), others)
        self.assertEqual(len(listed), len(set(listed)))

    def test_each_group_holds_its_faults(self):
        for group, src, overlays, *listed in self.groups():
            with self.subTest(group=group):
                source = REPO_ROOT / src
                sc = yaml.safe_load((source / "scenario.yaml").read_text(encoding="utf-8"))
                held = {f["fault"]["id"] for f in sc.get("fault_instances") or []}
                if overlays != "-":
                    tool, _, ids = overlays.partition(":")
                    tool, _, base = tool.partition("@")
                    self.assertIn(tool, ("planted.py", "merge.py"))
                    for fid in ids.split(","):
                        fragment = ((REPO_ROOT / base) if base else (source / "planted")) \
                            / fid / "scenario.yaml"
                        data = yaml.safe_load(fragment.read_text(encoding="utf-8")) or {}
                        held |= {f["fault"]["id"] for f in data.get("fault_instances") or []}
                self.assertLessEqual(set(listed), held)
                self.assertTrue(any(n["brick"]["id"] == "postgres" for n in sc["nodes"]))

    def test_a_group_never_mixes_ranges(self):
        faults = self.faults()
        for group, _src, _overlays, *listed in self.groups():
            for engine in ("13", "19"):
                with self.subTest(group=group, engine=engine):
                    inside = {any(model.engine_in_range(engine, r)
                                  for r in _postgres_ranges(faults[f])) for f in listed}
                    self.assertEqual(len(inside), 1, "a group's faults all in or all out")


class TestShopEngineAware(unittest.TestCase):
    """The shop domain grants MAINTAIN only from 17 (spec D772), and the
    campaign's data file stays its schema then its load."""

    def test_maintain_only_behind_the_version_test(self):
        schema = (REPO_ROOT / "domains/shop/data/schema.sql").read_text(encoding="utf-8")
        self.assertNotIn("\nGRANT MAINTAIN", schema)
        self.assertIn("IF current_setting('server_version_num')::int >= 170000 THEN\n"
                      "        EXECUTE 'GRANT MAINTAIN ON popular_products TO shop_refresh';",
                      schema)
        self.assertIn("ALTER MATERIALIZED VIEW popular_products OWNER TO shop_mv;", schema)
        domain = yaml.safe_load((REPO_ROOT / "domains/shop/domain.yaml").read_text(encoding="utf-8"))
        self.assertNotIn("engines", domain)       # engine-aware, so every engine

    def test_campaign_data_file_is_the_domain_s(self):
        shop = REPO_ROOT / "domains/shop/data"
        self.assertEqual(
            (REPO_ROOT / "scenarios/tarnbeck-outdoor-campaign/data/db.sql").read_text(encoding="utf-8"),
            (shop / "schema.sql").read_text(encoding="utf-8") + (shop / "load.sql").read_text(encoding="utf-8"))


class TestLegacyFaults(RefusalAsserts, ScenarioCopyTest):
    """The two legacy-only faults (chunk 8b; master spec 5.4), planted on a
    copy of bookshop-new-server from tools/tests/legacy-faults/, as the
    per-engine runner plants them: they load with db
    pinned to 13 and are refused at 19."""

    LEGACY = {"pg-public-schema-create": "<15", "pg-password-md5": "<14"}

    def setUp(self):
        super().setUp()
        from tools.tests import planted
        self.scenario = self.tmp / "bookshop-new-server"
        shutil.copytree(REPO_ROOT / "scenarios/bookshop-new-server", self.scenario)
        for fid in self.LEGACY:
            planted.merge(self.scenario, REPO_ROOT / "tools/tests/legacy-faults" / fid)

    def pin(self, engine):
        self.edit_yaml("scenario.yaml",
                       lambda d: self.node(d, "db")["brick"].update(engine=engine))

    def test_ranges_and_pins(self):
        for fid, span in self.LEGACY.items():
            with self.subTest(fault=fid):
                data = yaml.safe_load((REPO_ROOT / "faults" / fid / "fault.yaml").read_text())
                self.assertEqual(data["applies_to"]["bricks"],
                                 [{"id": "postgres", "versions": ["0.7.0", "0.8.0", "0.9.0"], "engines": span}])

    def test_loads_on_13(self):
        self.pin("13")
        sc = self.load()
        self.assertEqual(sc.bricks["db"].engine, "13")

    def test_refused_on_19(self):
        self.pin("19")
        for fid, span in self.LEGACY.items():
            self.assertRefused(f"outside fault {fid}'s engines ({span}")
        self.edit_yaml("scenario.yaml", lambda d: self.node(d, "db")["brick"].pop("engine"))
        self.assertRefused("outside fault pg-public-schema-create's engines")
