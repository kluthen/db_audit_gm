"""fixture-plpgsql (v1.4 build plan chunk 8; master spec 17 item 7; capture
W3 section 3.3): complete by the format check, its panel page current, its
module copied as capture W3 section 3.2 says (which no loader checks, spec
D913), and both module faults planted."""

import unittest

from tools.gm import model, panelpage
from tools.tests import FIXTURES, REPO_ROOT

FIXTURE = FIXTURES / "fixture-plpgsql"
MODULE = REPO_ROOT / "purposes/shop-sales-reporting/material"


class FixturePlpgsqlTest(unittest.TestCase):

    def setUp(self):
        self.scenario = model.load_scenario(FIXTURE)

    def test_one_node_chooses_the_module_and_both_faults_are_planted(self):
        self.assertEqual([n["name"] for n in self.scenario.nodes
                          if "plpgsql" in (n.get("options") or [])], ["db"])
        self.assertEqual(sorted(i["fault"]["id"] for i in self.scenario.data["fault_instances"]),
                         ["pg-definer-path-unpinned", "pg-etl-swallowed-exceptions"])
        self.assertFalse((FIXTURE / "gm/data-register.yaml").exists())

    def test_the_data_file_holds_the_copies_in_order(self):
        data = (FIXTURE / "data/db.sql").read_text(encoding="utf-8")
        sources = [REPO_ROOT / "domains/shop/data" / f
                   for f in ("schema.sql", "load.sql", "plpgsql.sql")]
        sources += [MODULE / "target" / f for f in ("data.sql", "plpgsql.sql")]
        at = [data.find(s.read_text(encoding="utf-8")) for s in sources]
        self.assertNotIn(-1, at)
        self.assertEqual(at, sorted(at))

    def test_the_runner_carries_the_module_job_and_its_times_the_key(self):
        jobs = (FIXTURE / "nodes/bi/jobs.yaml").read_text(encoding="utf-8")
        self.assertIn("name: load-product-sales", jobs)
        self.assertIn("products.load",
                      (FIXTURE / "nodes/bi/queries.yaml").read_text(encoding="utf-8"))
        self.assertIn("products.load:",
                      (FIXTURE / "nodes/bi/service-times.yaml").read_text(encoding="utf-8"))

    def test_the_panel_page_is_current(self):
        self.assertEqual(panelpage.main(["--check", str(FIXTURE)]), 0)


if __name__ == "__main__":
    unittest.main()
