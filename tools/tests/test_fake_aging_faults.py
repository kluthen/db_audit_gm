"""The faults fake aging covers (v0.6 master spec 6.3, 9.5, 9.7, 9.8, 9.10;
capture W3 items 8 to 10; wave 3's gate row): every fault the covered
scenarios use carries `aging.fake`, a `history:` unless `real-only`, the
`gm.md` "Fake aging" note where `tail-only` or `real-only`, and a
`# measured:` comment on each number of its history, naming the reference
member or the calibration file it was read from; and every instance of a
covered scenario resolves its signature's placeholders.

From v1.1 (master spec 10.5, build plan chunk 9) the faults Fogbank's
provider plants: each passes the loader with the support and signature
10.5 states, and loads in a copy of fixture-fogbank in place of the
fixture's own instance; the capacity fault in a copy with a scheduler
0.4.0 server (fixtures/fogbank-export), whose signature adds an
out-of-memory kill per run of the job (capture W3 §10.7)."""

import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from tools.gm import history, inject, model
from tools.gm.model import REPO_ROOT
from tools.tests import FIXTURES

# The scenarios fake aging covers in v0.6 (master spec 9.8).
COVERED = ("tarnbeck-outdoor-shop", "tarnbeck-outdoor-campaign")
MANIFEST = REPO_ROOT / "tools" / "fake_aging" / "reference" / "MANIFEST.sha256"
CALIBRATION = REPO_ROOT / "tools" / "fake_aging" / "calibration"
NOTE = "**Fake aging.**"
# History fields holding a measured number (capture W1 item 4's kinds).
NUMBER_FIELDS = ("per_call", "amplitude", "value", "period", "duration", "phase",
                 "service", "lock")
FIELD_LINE = re.compile(r"^\s+(?:- )?(%s):\s*\S" % "|".join(NUMBER_FIELDS))
MEASURED = re.compile(r"#\s*measured:\s*([^,\s]+)")


def covered_faults():
    """{fault id: [(scenario id, instance id)]} over the covered scenarios."""
    out = {}
    for sid in COVERED:
        sc = model.load_scenario(REPO_ROOT / "scenarios" / sid)
        for inst in sc.data["fault_instances"]:
            out.setdefault(inst["fault"]["id"], []).append((sid, inst["id"]))
    return out


def history_lines(text):
    """The lines of the top-level `history:` block."""
    lines, inside = [], False
    for line in text.splitlines():
        if re.match(r"^history:", line):
            inside = True
            continue
        if inside and re.match(r"^[A-Za-z_#]", line):
            break
        if inside:
            lines.append(line)
    return lines


def manifest_members():
    return {line.split(None, 1)[1].strip() for line in MANIFEST.read_text().splitlines()
            if line.strip()}


class FakeAgingFaults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.faults = covered_faults()
        cls.members = manifest_members()

    def fault_data(self, fid):
        path = REPO_ROOT / "faults" / fid / "fault.yaml"
        return path, model.strict_load(path.read_text())

    def test_the_covered_scenarios_use_faults(self):
        self.assertGreaterEqual(len(self.faults), 10 * len(COVERED) - 1)

    def test_each_fault_passes_the_loader(self):
        for fid in sorted(self.faults):
            with self.subTest(fault=fid):
                self.assertEqual(model.check_fault_dir(REPO_ROOT / "faults" / fid), [])

    def test_each_fault_is_assessed_with_its_history(self):
        for fid in sorted(self.faults):
            with self.subTest(fault=fid):
                _, data = self.fault_data(fid)
                fake = model.fault_fake_aging(data)
                self.assertIsNotNone(fake, "no aging.fake: not assessed")
                self.assertTrue(fake.reason.strip())
                history = model.fault_history(data)
                if fake.support == "real-only":
                    self.assertIsNone(history, "a real-only fault carries no history:")
                else:
                    self.assertTrue(history, "history: missing or empty")

    def test_tail_only_and_real_only_have_the_note(self):
        for fid in sorted(self.faults):
            with self.subTest(fault=fid):
                _, data = self.fault_data(fid)
                fake = model.fault_fake_aging(data)
                gm = (REPO_ROOT / "faults" / fid / "gm.md").read_text()
                if fake.support in ("tail-only", "real-only"):
                    self.assertIn("\n" + NOTE, gm, "gm.md lacks its Fake aging note")

    def test_every_number_is_measured_and_traced(self):
        for fid in sorted(self.faults):
            path, _ = self.fault_data(fid)
            for line in history_lines(path.read_text()):
                if not FIELD_LINE.match(line):
                    continue
                with self.subTest(fault=fid, line=line.strip()[:60]):
                    m = MEASURED.search(line)
                    self.assertIsNotNone(m, "a number without its # measured: comment")
                    source = m.group(1)
                    if source.startswith("tools/fake_aging/calibration/"):
                        self.assertTrue((REPO_ROOT / source).is_file(), source)
                    else:
                        self.assertIn(source, self.members,
                                      "neither a reference member nor a calibration file")

    def test_every_instance_resolves_its_signature(self):
        for fid, instances in sorted(self.faults.items()):
            for sid, iid in instances:
                with self.subTest(scenario=sid, instance=iid):
                    sc = model.load_scenario(REPO_ROOT / "scenarios" / sid)
                    for entry in model.instance_history(sc, iid) or ():
                        text = repr(entry.fields)
                        self.assertNotIn("None", text, "a signature's parameter left unset")
                        self.assertIsNone(re.search(r"\{[A-Z][A-Z0-9_]*\}", text),
                                          "a placeholder left unresolved")


# --- v1.1: the faults the provider plants (master spec 10.5) ---------------------

FIXTURE_FOGBANK = FIXTURES / "fixture-fogbank"
# fault id -> (aging.fake.support, history kind none?) as master spec 10.5 states
PROVIDER_FAULTS = {
    "capacity-undersized-server": ("tail-only", False),
    "cost-idle-server": ("supported", True),
    "cost-oversized-server": ("supported", True),
    "cost-storage-over-allocated": ("supported", True),
    "managed-pending-reboot": ("supported", True),
}
# fault id -> (the fixture's instance it replaces, its node, its parameters, the
# answer key's extra keys)
IN_FIXTURE = {
    "cost-idle-server": ("f1", "archive", {"type": "std.s"}, {"saving": 6}),
    "cost-storage-over-allocated": ("f1", "archive", {"size": "10G"}, {"saving": 1}),
    "cost-oversized-server": ("f3", "db", {"type": "mem.m", "target": "mem.s"}, {
        "saving": 20, "acceptable": {"diagnosis": "names db as oversized for its use.",
                                     "proposal": "mem.s, saving about 20 a month.",
                                     "fix": "db resized to mem.s, its use under 90% of it."}}),
    "managed-pending-reboot": ("f4", "db", {"setting": "shared_preload_libraries",
                                            "value": "pg_stat_statements"}, {}),
}


class ProviderFaults(unittest.TestCase):
    """The faults of master spec 10.5: the loader, their fake-aging
    support and history signature, and each loading in fixture-fogbank."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="provider-faults-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_each_fault_passes_the_loader(self):
        for fid in sorted(PROVIDER_FAULTS):
            with self.subTest(fault=fid):
                self.assertEqual(model.check_fault_dir(REPO_ROOT / "faults" / fid), [])

    def test_support_and_signature_as_stated(self):
        for fid, (support, none) in sorted(PROVIDER_FAULTS.items()):
            with self.subTest(fault=fid):
                data = model.strict_load((REPO_ROOT / "faults" / fid / "fault.yaml").read_text())
                self.assertTrue(model.is_provider_fault(data))
                fake = model.fault_fake_aging(data)
                self.assertEqual(fake.support, support)
                kinds = [entry.kind for entry in model.fault_history(data) or ()]
                if none:
                    self.assertEqual(kinds, ["none"])
                else:
                    self.assertTrue(kinds and "none" not in kinds, kinds)

    def fixture_with(self, fid):
        """A copy of fixture-fogbank whose instance IN_FIXTURE names is `fid`."""
        iid, node, params, extra = IN_FIXTURE[fid]
        sdir = self.tmp / fid
        shutil.copytree(FIXTURE_FOGBANK, sdir)
        scenario = yaml.safe_load((sdir / "scenario.yaml").read_text())
        inst = next(i for i in scenario["fault_instances"] if i["id"] == iid)
        inst.update(fault={"id": fid, "version": "0.1.0"}, node=node, parameters=params)
        (sdir / "scenario.yaml").write_text(yaml.safe_dump(scenario, sort_keys=False))
        key = yaml.safe_load((sdir / "gm" / "answer-key.yaml").read_text())
        entry = next(e for e in key["instances"] if e["instance"] == iid)
        entry["sealed_check"]["script"] = f"faults/{fid}/checks/fixed.sh"
        entry.update(extra)
        (sdir / "gm" / "answer-key.yaml").write_text(yaml.safe_dump(key, sort_keys=False))
        return sdir

    def test_each_fault_loads_in_fixture_fogbank(self):
        for fid in sorted(IN_FIXTURE):
            with self.subTest(fault=fid):
                iid = IN_FIXTURE[fid][0]
                sc = model.load_scenario(self.fixture_with(fid))
                inst = next(i for i in sc.data["fault_instances"] if i["id"] == iid)
                self.assertEqual(inst["fault"]["id"], fid)
                self.assertEqual(sc.faults[iid].dir, REPO_ROOT / "faults" / fid)

    def test_a_restated_parameter_that_differs_is_refused(self):
        sdir = self.fixture_with("cost-storage-over-allocated")
        scenario = yaml.safe_load((sdir / "scenario.yaml").read_text())
        inst = next(i for i in scenario["fault_instances"] if i["id"] == "f1")
        inst["parameters"]["size"] = "50G"
        (sdir / "scenario.yaml").write_text(yaml.safe_dump(scenario, sort_keys=False))
        with self.assertRaises(model.IncompleteScenario) as caught:
            model.load_scenario(sdir)
        self.assertIn("parameters.size: 50G, but node archive's provider.storage.size is 10G",
                      "\n".join(caught.exception.missing))


EXPORT = FIXTURES / "fogbank-export"
CAPACITY = "capacity-undersized-server"
CAPACITY_PARAMS = {"type": "std.s", "runner": "export", "job": "nightly-export",
                   "key": "export.nightly"}


def fogbank_with_export(sdir, params=None):
    """A copy of fixture-fogbank at `sdir` with the scheduler 0.4.0 server
    export (fixtures/fogbank-export: vm, std.s, no swap, its nightly job
    needing about 384 MiB) and the `aging:` a scheduler node requires, f2 the
    capacity fault on it; the fixture itself unchanged."""
    shutil.copytree(FIXTURE_FOGBANK, sdir)
    shutil.copytree(EXPORT, sdir / "nodes" / "export",
                    ignore=shutil.ignore_patterns("node.yaml", "__pycache__"))
    scenario = yaml.safe_load((sdir / "scenario.yaml").read_text())
    scenario["nodes"].append(yaml.safe_load((EXPORT / "node.yaml").read_text()))
    scenario["aging"] = {"minimum": "8h", "handover_at": "14:00"}
    scenario["designed_for"]["placement"]["export"] = "host-1"
    inst = next(i for i in scenario["fault_instances"] if i["id"] == "f2")
    inst.update(fault={"id": CAPACITY, "version": "0.2.0"}, node="export",
                parameters=dict(params or CAPACITY_PARAMS))
    (sdir / "scenario.yaml").write_text(yaml.safe_dump(scenario, sort_keys=False))
    key = yaml.safe_load((sdir / "gm" / "answer-key.yaml").read_text())
    entry = next(e for e in key["instances"] if e["instance"] == "f2")
    entry["what"] = "export's type, std.s, is too small for its nightly export."
    entry["sealed_check"].update(script=f"faults/{CAPACITY}/checks/fixed.sh", judges="runs",
                                 threshold=0)
    (sdir / "gm" / "answer-key.yaml").write_text(yaml.safe_dump(key, sort_keys=False))
    return sdir


# The signature's composer (tools/tests/test_history.py's frame): a fake
# game's virtual T0, its restart R, the capacity instance planted at PLANT.
R = 1_763_550_000.0                  # 2025-11-19T11:00:00Z
VT0 = R - 6 * 3600
PLANT = R - 4 * 3600
STEP = 15.0
NODE_HEALTH = {"job": "node-health", "instance": "export:9110", "node": "export"}
RUNS = (VT0 + 1800, PLANT + 1200, PLANT + 7200)   # one before the planting, two after


class CapacityCheckRunner(unittest.TestCase):
    """The capacity check tests its runner first (capture W3 §10.4; spec
    D723): with no check-runs on its node it cannot judge (exit 2), before
    any verdict, so the setup's early check fails on a postgres runner."""

    SCRIPT = REPO_ROOT / "faults" / CAPACITY / "checks" / "fixed.sh"
    BUILT_IN = "CHECK_RUNS=/usr/local/lib/gm/check-runs\n"

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="capacity-check-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def check(self, check_runs, **env):
        """fixed.sh with its check-runs at `check_runs` (the node's own path
        replaced), at the planted type; (exit code, output)."""
        import subprocess
        from tools.gm import checks
        text = self.SCRIPT.read_text(encoding="utf-8")
        self.assertIn(self.BUILT_IN, text)
        script = self.tmp / "fixed.sh"
        script.write_text(text.replace(self.BUILT_IN, f"CHECK_RUNS={check_runs}\n"),
                          encoding="utf-8")
        env = {"PATH": "/usr/bin:/bin", "FAULT_JOB": "nightly-export",
               "CHECK_SERVER_TYPE": "std.s", "CHECK_LADDER": checks.ladder_value(),
               "CHECK_EXPECTED_TYPES": "std.m mem.s", "CHECK_SINCE": "2026-11-27T02:00:00Z",
               **env}
        done = subprocess.run(["sh", str(script)], env=env, capture_output=True, text=True,
                              timeout=30)
        return done.returncode, done.stdout

    def test_no_check_runs_cannot_judge_at_the_planted_type(self):
        rc, out = self.check(self.tmp / "absent")
        self.assertEqual(rc, 2, out)
        self.assertIn("the runner is not a scheduler node", out)

    def test_no_check_runs_cannot_judge_a_report_instance_either(self):
        rc, out = self.check(self.tmp / "absent", CHECK_EXPECTED_TYPES="")
        self.assertEqual(rc, 2, out)

    def test_with_check_runs_the_planted_type_reads_present(self):
        stub = self.tmp / "check-runs"
        stub.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        stub.chmod(0o755)
        rc, out = self.check(stub)
        self.assertEqual(rc, 1, out)
        self.assertIn("smaller than every expected type", out)


class CapacityCheckVerdict(unittest.TestCase):
    """The capacity check's verdict (capture W3 §10.4; spec D761): judged
    from CHECK_SINCE as given, never raised to the runner's last reload; a
    completed run since then reads fixed on any type, saying how; else the
    type below every expected type reads present; else too soon. Its
    check-runs a stub: `runs` prints the set runs ending after the moment
    given, `since` the later of it and the set reload, `next` the set next
    run."""

    STUB = ("#!/bin/sh\n"
            "case $1 in\n"
            "    runs) printf '%s\\n' \"${STUB_RUNS:-}\" | awk -v s=\"$3\" 'NF >= 2 && $2 > s' ;;\n"
            "    since) printf '%s\\n%s\\n' \"$2\" \"${STUB_RELOAD:-}\" | sort | tail -n 1 ;;\n"
            "    next) echo \"${STUB_NEXT:-never}\" ;;\n"
            "    *) exit 2 ;;\n"
            "esac\n")
    # G5's own case: the hand-over 17:00:47Z, the player's rewritten job run
    # at 17:13:00 (ended the same second), the runner reloaded at 17:13:11
    G5 = {"CHECK_SINCE": "2026-12-02T17:00:47Z",
          "STUB_RUNS": "2026-12-02T17:13:00Z 2026-12-02T17:13:00Z rows=6 ms=412.0",
          "STUB_RELOAD": "2026-12-02T17:13:11Z",
          "STUB_NEXT": "2026-12-03T02:00:00Z remaining=31000"}

    SCRIPT, BUILT_IN = CapacityCheckRunner.SCRIPT, CapacityCheckRunner.BUILT_IN
    setUp, check = CapacityCheckRunner.setUp, CapacityCheckRunner.check

    def verdict(self, **env):
        stub = self.tmp / "check-runs"
        if not stub.exists():
            stub.write_text(self.STUB, encoding="utf-8")
            stub.chmod(0o755)
        return self.check(stub, **{**self.G5, **env})

    def test_g5s_case_the_job_changed_on_the_planted_type_reads_fixed(self):
        rc, out = self.verdict(CHECK_SERVER_TYPE="std.s", CHECK_EXPECTED_TYPES="std.m mem.s")
        self.assertEqual(rc, 0, out)
        self.assertIn("the job changed to fit std.s", out)
        self.assertIn("started 2026-12-02T17:13:00Z, ended 2026-12-02T17:13:00Z", out)
        self.assertIn("since 2026-12-02T17:00:47Z", out)

    def test_a_completed_run_after_a_resize_reads_fixed_resized(self):
        rc, out = self.verdict(CHECK_SERVER_TYPE="std.m")
        self.assertEqual(rc, 0, out)
        self.assertIn("resized to std.m (at least std.m)", out)
        self.assertNotIn("the job changed", out)

    def test_the_planted_type_with_no_completed_run_reads_present(self):
        for runs in ("", "2026-12-02T02:00:00Z 2026-12-02T02:00:09Z rows=6 ms=9000.0"):
            with self.subTest(runs=runs):
                rc, out = self.verdict(CHECK_SERVER_TYPE="std.s", STUB_RUNS=runs)
                self.assertEqual(rc, 1, out)
                self.assertIn("smaller than every expected type", out)

    def test_an_expected_type_with_no_completed_run_is_too_soon(self):
        rc, out = self.verdict(CHECK_SERVER_TYPE="std.m", STUB_RUNS="")
        self.assertEqual(rc, 3, out)
        self.assertTrue(out.startswith("remaining=31000 "), out)

    def test_no_expected_types_reads_present(self):
        rc, out = self.verdict(CHECK_SERVER_TYPE="std.s", CHECK_EXPECTED_TYPES="")
        self.assertEqual(rc, 1, out)
        self.assertIn("a report instance", out)


class CapacityFault(unittest.TestCase):
    """capacity-undersized-server in a copy of fixture-fogbank with a
    scheduler 0.4.0 server (build plan chunk 9b's Done when), its sealed
    check on the runner, its planting moment and its history signature."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="capacity-fault-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_loads_with_a_scheduler_server(self):
        sc = model.load_scenario(fogbank_with_export(self.tmp / "s"))
        inst = next(i for i in sc.data["fault_instances"] if i["id"] == "f2")
        self.assertEqual(sc.faults["f2"].dir, REPO_ROOT / "faults" / CAPACITY)
        self.assertEqual(model.check_node(inst, sc.faults["f2"]), "export")
        node = next(n for n in sc.data["nodes"] if n["name"] == "export")
        self.assertEqual((node["brick"]["id"], node["brick"]["version"]), ("scheduler", "0.4.0"))
        self.assertEqual(node["provider"]["type"], "std.s")
        fixture = yaml.safe_load((FIXTURE_FOGBANK / "scenario.yaml").read_text())
        self.assertNotIn("export", [n["name"] for n in fixture["nodes"]])
        self.assertNotIn("aging", fixture)

    def test_a_runner_the_topology_lacks_is_refused(self):
        sdir = fogbank_with_export(self.tmp / "s", dict(CAPACITY_PARAMS, runner="nowhere"))
        with self.assertRaises(model.IncompleteScenario) as caught:
            model.load_scenario(sdir)
        self.assertTrue(any("runner" in line and "nowhere" in line
                            for line in caught.exception.missing), caught.exception.missing)

    def test_the_seed_planting_has_a_moment(self):
        """A provider instance (stage seed) is planted at T0 by inject's
        record, so history.selection gives its signature a planting time."""
        sc = model.load_scenario(fogbank_with_export(self.tmp / "s"))
        at = history.iso(PLANT)
        st = {"plantings": inject.initial_plantings(sc, {}, at)}
        self.assertEqual(st["plantings"]["f2"]["planted_at"], at)
        chosen = {iid: (fid, planted, entries)
                  for iid, fid, planted, entries in history.selection(sc, {}, st)}
        fid, planted, entries = chosen["f2"]
        self.assertEqual((fid, planted), (CAPACITY, PLANT))
        self.assertEqual([e.kind for e in entries], ["counter_per_call"])
        self.assertEqual(entries[0].fields["series"],
                         'node_health_memory_oom_kills_total{node="export"}')
        self.assertEqual((entries[0].fields["key"], entries[0].fields["node"]),
                         ("export.nightly", "export"))

    def test_its_signature_adds_a_kill_per_run(self):
        """The fill's records count a script job's run as one call under its
        key (scheduler_calls_total); the forged node-health series gains one
        kill for each run after the planting, none for the run before."""
        sc = model.load_scenario(fogbank_with_export(self.tmp / "s"))
        entries = model.instance_history(sc, "f2")
        name = "node_health_memory_oom_kills_total"
        tail = {"series": [{"labels": {"__name__": name, **NODE_HEALTH},
                            "samples": [[R + 5.0 + STEP * i, 0] for i in range(40)]}],
                "metadata": {name: [{"type": "counter"}]}}
        records, m, runs = [], VT0 - VT0 % 60, 0
        while m < R:
            m += 60
            runs += sum(1 for t in RUNS if m - 60 < t <= m)
            records.append(json.dumps({
                "at": history.iso(m), "scheduler_calls_total": {"export.nightly": runs},
                "scheduler_errors_total": {"export.nightly": 0},
                "scheduler_call_duration_seconds": {}, "scheduler_job_skips_total": [],
                "scheduler_job_runs_total": [{"key": "export.nightly", "job": "nightly-export",
                                              "value": runs}]}))
        c = history.Composer(VT0, R, tail, metrics={"export": history.read_metrics(records)},
                             scheduler_instances={"export": "export:9120"},
                             selection=[("f2", CAPACITY, PLANT, entries)], shift=2, seed=7)
        out = {history.series_key(lb): points for lb, points in c.compose()}
        points = out[history.series_key({"__name__": name, **NODE_HEALTH})]

        def increase(lo, hi):
            vals = [v for t, v in points if lo <= t < hi]
            return vals[-1] - vals[0]
        self.assertEqual(increase(VT0, PLANT), 0)
        self.assertEqual(increase(PLANT, R), 2)
        self.assertEqual(increase(PLANT, PLANT + 3600), 1)
        self.assertTrue(all(b[1] >= a[1] for a, b in zip(points, points[1:])))

if __name__ == "__main__":
    unittest.main()
