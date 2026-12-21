"""The local implementation's engine pin (v1.2 chunk 1a; capture W1 §1.3,
§2.3): implementation.yaml records {id, version, engine}, the default
engine filled in; render's fit check compares it with the loaded pin and
reads a record written before v1.2, without engine, as the default."""

import shutil
import tempfile
import types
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
                         {"id": "postgres", "version": "0.9.0", "engine": "19"})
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


class TestBrickDocText(unittest.TestCase):
    """The served brick page and its option markers (v1.4 capture W1 §1.4)."""

    PAGE = ("# Brick\n\n## A\n\none\n\n<!-- gm-option plpgsql -->\n## Code\n\ntwo\n"
            "<!-- /gm-option plpgsql -->\n\n## B\n\nthree\n")

    def scenario(self, page, options=()):
        tmp = Path(tempfile.mkdtemp(prefix="gmtest-docs."))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        (tmp / "docs").mkdir()
        (tmp / "docs" / "player.md").write_text(page)
        brick = types.SimpleNamespace(id="postgres", dir=tmp, data={
            "options": [{"name": "monitoring"}, {"name": "plpgsql"}]})
        node = {"name": "db", "options": list(options)}
        return (types.SimpleNamespace(nodes=[node], bricks={"db": brick}), brick)

    def text(self, page, options=()):
        scenario, brick = self.scenario(page, options)
        return localimpl.brick_doc_text(scenario, brick)

    def test_a_page_without_markers_is_the_source(self):
        self.assertIsNone(self.text("# Brick\n\ntext\n"))

    def test_the_section_dropped_whole_without_the_option(self):
        self.assertEqual(self.text(self.PAGE),
                         "# Brick\n\n## A\n\none\n\n\n## B\n\nthree\n")
        self.assertEqual(self.text(self.PAGE, ["monitoring"]),
                         "# Brick\n\n## A\n\none\n\n\n## B\n\nthree\n")

    def test_the_section_kept_without_its_markers_with_the_option(self):
        self.assertEqual(self.text(self.PAGE, ["plpgsql"]),
                         "# Brick\n\n## A\n\none\n\n## Code\n\ntwo\n\n## B\n\nthree\n")

    def test_a_marker_in_a_code_fence_is_text(self):
        page = "# Brick\n\n```\n<!-- gm-option nope -->\n```\n"
        self.assertIsNone(self.text(page))

    def test_bad_markers_refused_with_file_and_line(self):
        for page, message in (
                ("a\n<!-- gm-option plpgsql -->\nb\n", "never closed"),
                ("a\nb\n<!-- /gm-option plpgsql -->\n", r"player.md:3: closing marker"),
                ("a\n<!-- gm-option plpgsql -->\n<!-- gm-option monitoring -->\n",
                 r"player.md:3: .*no nesting"),
                ("a\n<!-- gm-option other -->\n", r"player.md:2: .*'other'.*does not declare"),
                ("a\n<!--gm-option plpgsql-->\n", r"player.md:2: malformed"),
                ("a\nx <!-- gm-option plpgsql -->\n", r"player.md:2: malformed")):
            with self.subTest(page=page), self.assertRaisesRegex(GmError, message):
                self.text(page)


if __name__ == "__main__":
    unittest.main()
