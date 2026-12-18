"""Regression checks for Skerrow's managed source seed."""

import re
import unittest

import yaml

from tools.tests import REPO_ROOT


class TestSkerrowRepatriationSeed(unittest.TestCase):
    def test_move_extension_is_created_in_source_database_as_superuser(self):
        scenario_dir = REPO_ROOT / "scenarios" / "skerrow-ferries-repatriation"
        scenario = yaml.safe_load((scenario_dir / "scenario.yaml").read_text())
        key = yaml.safe_load((scenario_dir / "gm" / "answer-key.yaml").read_text())
        change = next(change for change in key["changes"] if change["id"] == "bring-bookings-home")
        check = next(check for check in change["end_state"]
                     if check["script"] == "checks/move-extensions.sh")
        source = next(node for node in scenario["nodes"] if node["name"] == change["from"]["node"])
        seed = (scenario_dir / source["data"]["file"]).read_text()

        for extension in check["expect"]["extensions"]:
            self.assertIn(extension["name"], source["provider"]["extensions"])
            pattern = (rf"(?im)^\\connect\s+{re.escape(extension['database'])}\s*$"
                       rf"\s*^CREATE EXTENSION(?: IF NOT EXISTS)?\s+"
                       rf"{re.escape(extension['name'])}\s*;")
            self.assertRegex(seed, pattern)


if __name__ == "__main__":
    unittest.main()
