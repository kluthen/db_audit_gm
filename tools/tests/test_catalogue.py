"""The engine catalogue, bricks/CATALOGUE.md (tools/gm/catalogue.py; v1.2
master spec 5.7): generated, never edited by hand, stale when a brick or
a fault changes."""

import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from tools.gm import catalogue
from tools.tests import ENGINE_FILES, FIXTURES, REPO_ROOT, run_gmctl


class TestCatalogueIsCurrent(unittest.TestCase):

    def test_bricks_catalogue_is_not_stale(self):
        result = catalogue.catalogue(REPO_ROOT, check=True)
        self.assertFalse(result.stale, "bricks/CATALOGUE.md is stale: run tools/gmctl catalogue")

    def test_gmctl_check_says_it(self):
        proc = run_gmctl("catalogue", "--check")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("CATALOGUE.md: up to date", proc.stdout)


class TestCatalogueStaleness(unittest.TestCase):
    """On a copy of the catalog's brick.yaml and fault.yaml files."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="gmtest-catalogue."))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        for kind, folder in (("brick", "bricks"), ("fault", "faults")):
            for path in sorted((REPO_ROOT / folder).glob(f"*/{kind}.yaml")):
                target = self.root / folder / path.parent.name / path.name
                target.parent.mkdir(parents=True)
                shutil.copyfile(path, target)
        catalogue.catalogue(self.root)

    def brick(self, name):
        return self.root / "bricks" / name / "brick.yaml"

    def test_written_then_up_to_date(self):
        self.assertEqual((self.root / catalogue.CATALOGUE_FILE).read_text(),
                         catalogue.text(self.root))
        self.assertFalse(catalogue.catalogue(self.root, check=True).stale)

    def test_a_changed_brick_yaml_makes_it_stale(self):
        path = self.brick("pgbouncer")
        path.write_text(path.read_text().replace('version: "1.26"', 'version: "1.27"'))
        result = catalogue.catalogue(self.root, check=True)
        self.assertTrue(result.stale)
        self.assertFalse(result.written)
        self.assertIn("stale (run gmctl catalogue)", result.text())
        self.assertTrue(catalogue.catalogue(self.root).written)
        self.assertFalse(catalogue.catalogue(self.root, check=True).stale)

    def test_one_row_per_engine_and_the_legacy_only_faults_counted(self):
        shutil.copyfile(FIXTURES / "fixture-engines" / "bricks" / "postgres" / "brick.yaml",
                        self.brick("postgres"))
        fault = self.root / "faults" / "pg-role-superuser" / "fault.yaml"
        data = yaml.safe_load(fault.read_text())
        data["applies_to"]["bricks"][0]["engines"] = "<15"          # a legacy-only fault
        fault.write_text(yaml.safe_dump(data))
        table, by_brick = catalogue.rows(self.root)
        rows = {r.engine: r for r in table if r.brick == "postgres 0.6.0"}
        self.assertEqual(list(rows), ["19", "13", "11"])
        self.assertEqual(rows["19"].cells()[:7], ["postgresql", "postgres 0.6.0", "19", "19.1",
                                                  "current", "2031-11-13", "yes"])
        self.assertEqual(rows["13"].cells()[3:7], ["13.22", "legacy", "2025-11-13", "no"])
        # The provider faults are ranged ">=17" (v1.2 chunk 8, spec D798): 19 only.
        from_17 = sum(1 for path in (self.root / "faults").glob("*/fault.yaml")
                      for b in yaml.safe_load(path.read_text())["applies_to"]["bricks"]
                      if b.get("id") == "postgres" and "0.6.0" in b.get("versions", [])
                      and b.get("engines") == ">=17")
        self.assertEqual(from_17, 5)
        self.assertEqual(rows["13"].faults, rows["19"].faults + 1 - from_17)
        self.assertEqual((rows["19"].legacy_only, rows["13"].legacy_only), (0, 1))
        self.assertIn(("pg-role-superuser", "<15"), by_brick["postgres 0.6.0"])
        self.assertIn("| postgresql | postgres 0.6.0 | 13 | 13.22 | legacy | 2025-11-13 | no | — | "
                      f"{rows['13'].faults} (1 legacy-only) |", catalogue.text(self.root))

    def test_a_brick_with_files_has_a_row_per_version_and_what_proves_it(self):
        shutil.rmtree(self.root / "bricks" / "postgres")
        shutil.copytree(ENGINE_FILES / "bricks" / "postgres", self.root / "bricks" / "postgres")
        self.assertTrue(catalogue.catalogue(self.root).written)
        rows = [r for r in catalogue.rows(self.root)[0] if r.brick == "postgres 0.10.0"]
        self.assertEqual([(r.engine, r.built, r.proven) for r in rows],
                         [("19", "yes", "release"), ("18", "no", "no"), ("17", "no", "addition"),
                          ("16", "no", "addition (0.9.0)"), ("15", "no", "addition"),
                          ("13", "no", "release")])
        text = catalogue.text(self.root)
        self.assertIn("| Built | Proven | Faults |", text)
        self.assertIn("bricks/*/engines/*.yaml", text)
        path = self.root / "bricks" / "postgres" / "engines" / "18.yaml"
        path.unlink()                                       # a version's file alone makes it stale
        self.assertTrue(catalogue.catalogue(self.root, check=True).stale)


if __name__ == "__main__":
    unittest.main()
