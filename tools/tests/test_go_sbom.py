"""The Go-module SBOMs the daily cve-watch sweep reads for the release
binaries (bricks/<brick>/sbom/*.cdx.json, written by tools/go-sbom) record
the version and archive checksum their brick pins now: the Dockerfile's, or
for a brick with a file a version, each file's. Offline; on failure, run
`tools/go-sbom generate <brick>` and commit the SBOMs."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

from tools.tests import REPO_ROOT

BRICK = "bricks/postgres-exporter"
CURRENT = f"{BRICK}/sbom/postgres_exporter.cdx.json"
OLDER = f"{BRICK}/sbom/postgres_exporter-0.20.cdx.json"
URL = ("https://github.com/prometheus-community/postgres_exporter/releases/download/v{v}/"
       "postgres_exporter-{v}.linux-amd64.tar.gz")


def go_sbom(root, *args):
    return subprocess.run([sys.executable, "-I", str(root / "tools" / "go-sbom"), *args],
                          capture_output=True, text=True, cwd=root)


class TestGoSbom(unittest.TestCase):

    def test_sboms_follow_the_pins(self):
        proc = go_sbom(REPO_ROOT, "check")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


class TestGoSbomVersions(unittest.TestCase):
    """A brick with a file a version has an inventory a version."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="gmtest-gosbom.")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        ignore = shutil.ignore_patterns("__pycache__")
        shutil.copytree(REPO_ROOT / "tools" / "gm", self.root / "tools" / "gm", ignore=ignore)
        shutil.copy(REPO_ROOT / "tools" / "go-sbom", self.root / "tools" / "go-sbom")
        shutil.copytree(REPO_ROOT / BRICK, self.root / BRICK, ignore=ignore)

    def add_version(self, sha="ab" * 32):
        entry = yaml.safe_load((self.root / BRICK / "engines" / "0.21.yaml").read_text())
        entry.update(engine="0.20", minor="0.20.1", status="supported", image_suffix="v0.20.1")
        entry["source"]["packages"] = {"PG_EXPORTER_VERSION": "0.20.1",
                                       "PG_EXPORTER_SHA256": sha}
        del entry["proven"]
        (self.root / BRICK / "engines" / "0.20.yaml").write_text(yaml.safe_dump(entry))

    def inventory(self, path, engine, version, sha):
        properties = {"dbagm:engine": engine, "dbagm:release-arg": f"PG_EXPORTER_VERSION={version}",
                      "dbagm:archive": URL.format(v=version), "dbagm:archive-sha256": sha}
        (self.root / path).write_text(json.dumps({"metadata": {"component": {"properties": [
            {"name": k, "value": v} for k, v in properties.items()]}}}))

    def check(self):
        proc = go_sbom(self.root, "check", "postgres-exporter")
        return proc.returncode, proc.stdout + proc.stderr

    def test_a_version_without_an_inventory_fails(self):
        self.add_version()
        code, said = self.check()
        self.assertEqual(code, 1, said)
        self.assertIn(f"{OLDER}: missing", said)
        self.assertNotIn(f"{CURRENT}:", said)

    def test_each_version_is_compared_with_its_own_pin(self):
        self.add_version()
        self.inventory(OLDER, "0.20", "0.20.1", "ab" * 32)
        self.assertEqual(self.check(), (0, ""))
        self.inventory(OLDER, "0.20", "0.20.1", "cd" * 32)
        code, said = self.check()
        self.assertEqual(code, 1, said)
        self.assertIn(f"{OLDER}: dbagm:archive-sha256", said)
        self.assertIn("the brick pins", said)

    def test_an_inventory_no_version_explains_is_reported(self):
        self.inventory(OLDER, "0.20", "0.20.1", "ab" * 32)
        code, said = self.check()
        self.assertEqual(code, 1, said)
        self.assertIn(f"{OLDER}: no version's binary", said)

    def test_a_variable_left_unreplaced_is_named(self):
        dockerfile = self.root / BRICK / "Dockerfile"
        dockerfile.write_text(dockerfile.read_text().replace(
            "postgres_exporter-${PG_EXPORTER_VERSION}.linux-amd64.tar.gz /tmp/",
            "postgres_exporter-${NO_SUCH}.linux-amd64.tar.gz /tmp/"))
        code, said = self.check()
        self.assertNotEqual(code, 0, said)
        self.assertIn("NO_SUCH", said)


if __name__ == "__main__":
    unittest.main()
