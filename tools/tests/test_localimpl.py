"""The local implementation's engine pin (v1.2 chunk 1a; capture W1 §1.3,
§2.3): implementation.yaml records {id, version, engine}, the default
engine filled in; render's fit check compares it with the loaded pin and
reads a record written before v1.2, without engine, as the default."""

import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from tools.gm import localimpl, model, render
from tools.gm.model import GmError
from tools.tests import FIXTURES, FIXTURE_SCENARIO

FIXTURE_ENGINES = FIXTURES / "fixture-engines"


def implementation(scenario):
    hosts = {n["name"]: "host-1" for n in scenario.nodes}
    return localimpl.build_implementation(scenario, "laptop", "g1", "2026-12-03T00:00:00Z",
                                          hosts)


class TestEnginePinRecord(unittest.TestCase):

    def test_default_engine_recorded(self):
        impl = implementation(model.load_scenario(FIXTURE_SCENARIO))
        self.assertEqual(impl["nodes"]["db"]["brick"],
                         {"id": "postgres", "version": "0.7.0", "engine": "19"})
        # a brick without engines: records its implicit engine, str(technology.version)
        self.assertEqual(impl["nodes"]["bastion"]["brick"]["engine"], "10.0")

    def test_pinned_engine_recorded_and_volume_resolved(self):
        impl = implementation(model.load_scenario(FIXTURE_ENGINES))
        db = impl["nodes"]["db"]
        self.assertEqual(db["brick"], {"id": "postgres", "version": "0.6.0", "engine": "13"})
        self.assertIn({"name": "g1_db_pgdata", "path": "/var/lib/postgresql/13/data"},
                      db["volumes"])

    def test_pair_recorded_only_when_set(self):
        sc = model.load_scenario(FIXTURE_ENGINES)
        self.assertNotIn("pair", implementation(sc)["nodes"]["db"]["brick"])
        sc.bricks["db"].pair = "19"
        self.assertEqual(implementation(sc)["nodes"]["db"]["brick"],
                         {"id": "postgres", "version": "0.6.0", "engine": "13", "pair": "19"})


class TestPgPaths(unittest.TestCase):
    """localimpl.pg_paths (capture W1 §2.3; on a pair node W3 §14.2)."""

    def test_engine_node(self):
        impl = implementation(model.load_scenario(FIXTURE_ENGINES))
        self.assertEqual(localimpl.pg_paths(impl, "db"),
                         ("/usr/lib/postgresql/13/bin", "/var/lib/postgresql/13/data"))

    def test_pair_node_reads_the_engine_s_cluster_under_the_volume(self):
        tmp = Path(tempfile.mkdtemp(prefix="gmtest-pg-paths."))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        shutil.copytree(FIXTURE_ENGINES, tmp / "fixture-engines")
        path = tmp / "fixture-engines" / "scenario.yaml"
        data = yaml.safe_load(path.read_text())
        next(n for n in data["nodes"] if n["name"] == "db")["brick"]["pair"] = "19"
        path.write_text(yaml.safe_dump(data, sort_keys=False))
        impl = implementation(model.load_scenario(tmp / "fixture-engines"))
        db = impl["nodes"]["db"]
        self.assertEqual(db["brick"], {"id": "postgres", "version": "0.6.0", "engine": "13",
                                       "pair": "19"})
        self.assertIn({"name": "g1_db_pgdata", "path": "/var/lib/postgresql"}, db["volumes"])
        self.assertEqual(localimpl.pg_paths(impl, "db"),
                         ("/usr/lib/postgresql/13/bin", "/var/lib/postgresql/13/data"))


class TestFitCheckEngine(unittest.TestCase):

    def test_record_matches(self):
        sc = model.load_scenario(FIXTURE_ENGINES)
        render._check_fit(sc, implementation(sc), "laptop")

    def test_record_before_v1_2_reads_the_default_engine(self):
        sc = model.load_scenario(FIXTURE_SCENARIO)
        impl = implementation(sc)
        del impl["nodes"]["db"]["brick"]["engine"]
        render._check_fit(sc, impl, "laptop")

    def test_engine_changed_since_fit_refused(self):
        sc = model.load_scenario(FIXTURE_ENGINES)
        impl = implementation(sc)
        impl["nodes"]["db"]["brick"]["engine"] = "19"
        with self.assertRaisesRegex(GmError, "node db's brick changed since gmctl fit"):
            render._check_fit(sc, impl, "laptop")

    def test_record_before_v1_2_on_a_non_default_engine_refused(self):
        sc = model.load_scenario(FIXTURE_ENGINES)
        impl = implementation(sc)
        del impl["nodes"]["db"]["brick"]["engine"]       # read as 19, the node pins 13
        with self.assertRaisesRegex(GmError, "node db's brick changed since gmctl fit"):
            render._check_fit(sc, impl, "laptop")


if __name__ == "__main__":
    unittest.main()
