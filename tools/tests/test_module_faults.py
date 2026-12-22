"""The module's two faults (v1.4 build plan chunk 6): their definitions
load, the campaign's copy made by tools/tests/module-faults/merge.py loads
with them, and an instance on a node without the plpgsql option, or on an
engine other than 19, is refused (master spec 5.2, 6.4, 11.2)."""

import importlib.util
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from tools.gm import model

from . import REPO_ROOT

CAMPAIGN = REPO_ROOT / "scenarios" / "tarnbeck-outdoor-campaign"
MERGE = REPO_ROOT / "tools" / "tests" / "module-faults" / "merge.py"
FAULTS = ("pg-definer-path-unpinned", "pg-etl-swallowed-exceptions")


def merge_module():
    spec = importlib.util.spec_from_file_location("module_faults_merge", MERGE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestModuleFaults(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="gmctl-module-faults-")
        self.addCleanup(self._tmp.cleanup)
        self.copy = Path(self._tmp.name) / "tarnbeck-outdoor-campaign"
        shutil.copytree(CAMPAIGN, self.copy)
        merge = merge_module()
        merge.module_copy(self.copy)
        merge.plant(self.copy, FAULTS)

    def edit(self, change):
        path = self.copy / "scenario.yaml"
        data = yaml.safe_load(path.read_text())
        change(data)
        path.write_text(yaml.safe_dump(data, sort_keys=False))

    def node(self, data, name):
        return next(n for n in data["nodes"] if n["name"] == name)

    def test_the_definitions_are_valid(self):
        for fid in FAULTS:
            self.assertEqual(model.check_fault_dir(REPO_ROOT / "faults" / fid), [], fid)

    def test_the_definer_check_is_unseen(self):
        """The check runs before the hand-over: its sessions record none of
        their statements, by the parameters its planting lets gm_check set."""
        fault = REPO_ROOT / "faults" / "pg-definer-path-unpinned"
        check = (fault / "checks" / "fixed.sh").read_text()
        planting = (fault / "inject" / "10-unpin.sh").read_text()
        unseen = re.search(r'^UNSEEN="(.*?)"$', check, re.S | re.M).group(1)
        turned_off = re.findall(r"-c ([a-z_.]+)=", unseen)
        granted = re.search(r"GRANT SET ON PARAMETER (.*?) TO gm_check;", planting, re.S).group(1)
        self.assertEqual(sorted(turned_off), sorted(re.split(r",\s*", granted)))
        self.assertIn("pg_stat_statements.track=none", unseen)
        self.assertEqual(re.findall(r'"\$CHECK_PSQL" (-d "[^"]*")', check),
                         ["-d \"dbname=$DB options='$UNSEEN'\""])

    def test_the_overlaid_campaign_loads_with_both_faults(self):
        sc = model.load_scenario(self.copy)
        self.assertEqual(sorted((i["id"], i["fault"]["id"], i["node"])
                                for i in sc.data["fault_instances"]),
                         [("m1", "pg-etl-swallowed-exceptions", "reporting"),
                          ("m2", "pg-definer-path-unpinned", "db")])
        self.assertEqual(sc.data["difficulty"]["score"], 2)

    def test_an_instance_on_a_node_without_the_option_is_refused(self):
        def drop(data):
            for name in ("db", "reporting"):
                node = self.node(data, name)
                node["options"] = [o for o in node["options"] if o != "plpgsql"] or None
                if node["options"] is None:
                    del node["options"]
        self.edit(drop)
        with self.assertRaises(model.IncompleteScenario) as caught:
            model.load_scenario(self.copy)
        text = "\n".join(caught.exception.missing)
        for fid, node in (("pg-definer-path-unpinned", "db"),
                          ("pg-etl-swallowed-exceptions", "reporting")):
            self.assertIn(f"fault {fid} requires option plpgsql, which node {node} does not choose",
                          text)

    def test_an_instance_on_engine_13_is_refused(self):
        self.edit(lambda data: self.node(data, "db")["brick"].update(engine="13"))
        with self.assertRaises(model.IncompleteScenario) as caught:
            model.load_scenario(self.copy)
        self.assertIn("outside fault pg-definer-path-unpinned's engines", "\n".join(caught.exception.missing))


if __name__ == "__main__":
    unittest.main()
