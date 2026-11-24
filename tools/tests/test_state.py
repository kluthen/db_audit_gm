"""The recorded state: setup failures and gmctl status (tools/gm/state.py)."""

import unittest

from tools.gm import fit, localimpl, state
from tools.gm.model import GmError
from tools.tests import SUFFICIENT, FakeDocker, ScenarioCopyTest, run_gmctl
from tools.tests.test_render import MANAGER, VPS_ENDPOINT, WORKER, TwoHostScenario


class FittedGame(ScenarioCopyTest):

    def setUp(self):
        super().setUp()
        fit.fit(self.scenario, "laptop", **SUFFICIENT)
        self.ldir = self.scenario / "local" / "laptop"


class TestSetupStep(FittedGame):

    def test_success_records_nothing(self):
        with state.setup_step(self.ldir, "deployed"):
            pass
        self.assertEqual(localimpl.read_state(self.ldir)["stage"], "fitted")

    def test_failure_undoes_and_records(self):
        undone = []
        with self.assertRaises(state.SetupFailed) as ctx:
            with state.setup_step(self.ldir, "deployed",
                                  undo=lambda: undone.append(1) or "torn down"):
                raise RuntimeError("the  task\nfailed")
        self.assertEqual(undone, [1])
        self.assertEqual(ctx.exception.reason, "the task failed")
        self.assertIn("torn down", str(ctx.exception))
        st = localimpl.read_state(self.ldir)
        self.assertEqual(st["stage"], "failed")
        self.assertEqual(st["failure"]["stage"], "deployed")
        self.assertEqual(st["failure"]["reason"], "the task failed")
        self.assertEqual(st["history"][-1]["stage"], "failed")

    def test_interruption_is_a_failure(self):
        with self.assertRaises(state.SetupFailed):
            with state.setup_step(self.ldir, "data-loaded"):
                raise KeyboardInterrupt
        failure = localimpl.read_state(self.ldir)["failure"]
        self.assertEqual(failure["stage"], "data-loaded")
        self.assertIn("stopped on request", failure["reason"])

    def test_failed_undo_is_added_to_the_reason(self):
        def undo():
            raise RuntimeError("volume in use")
        with self.assertRaises(state.SetupFailed):
            with state.setup_step(self.ldir, "deployed", undo=undo):
                raise RuntimeError("boom")
        reason = localimpl.read_state(self.ldir)["failure"]["reason"]
        self.assertEqual(reason, "boom; teardown after the failure also failed: volume in use")


class TestStatusHosts(TwoHostScenario):
    """`status` lists a several-host playground's hosts (wave 3 gate fix)."""

    def test_each_host_manager_or_not_and_its_endpoint(self):
        self.fit()
        text = state.status_text(self.ldir)
        self.assertIn(f"  playground: duo, 2 hosts\n    host {MANAGER} (manager): local engine\n"
                      f"    host {WORKER}: {VPS_ENDPOINT}\n  stage: fitted", text)
        self.assertNotIn("(local engine)", text)

    def test_a_list_of_one_shows_its_endpoint(self):
        self.fit(hosts=[f"{MANAGER},manager,endpoint=ssh://gm@armenelos,cpu=2,memory=4G,"
                        "disk=20G"], mapping=("host-1=" + MANAGER, "host-2=" + MANAGER),
                 engine=FakeDocker(name=MANAGER))
        self.assertIn("  playground: duo (ssh://gm@armenelos)\n  stage: fitted",
                      state.status_text(self.ldir))


class TestStatus(FittedGame):

    def test_fitted(self):
        text = state.status_text(self.ldir)
        gid = localimpl.read_state(self.ldir)["game_id"]
        self.assertIn(f"Game {gid}\n  playground: laptop (local engine)\n  stage: fitted", text)
        self.assertNotIn("failure", text)

    def test_failed(self):
        localimpl.set_failed(self.ldir, "deployed", "health checks did not pass")
        text = state.status_text(self.ldir)
        self.assertIn("stage: failed (last stage reached: fitted)", text)
        self.assertIn("failure: before stage deployed", text)
        self.assertIn("health checks did not pass", text)

    def test_network_line_from_the_fit_on(self):
        gid = localimpl.read_state(self.ldir)["game_id"]
        text = state.status_text(self.ldir)
        self.assertIn(f"\n  network: {gid}_backend", text)
        self.assertNotIn("secrets:", text)      # nothing generated before deploy

    def test_deployed_lists_secret_files_without_printing_them(self):
        localimpl.set_stage(self.ldir, "rendered")
        localimpl.set_stage(self.ldir, "deployed")
        lines = state.status_text(self.ldir).splitlines()
        start = lines.index(f"  secrets: {self.ldir / 'secrets'}/ (mode 0600, not printed)")
        # No player_password since bastion 0.8.0: the bastion takes no password.
        self.assertEqual(lines[start + 1:], [
            "    player_ssh_key: private key of pair player_ssh_key",
            "    player_ssh_key.pub: public key of pair player_ssh_key",
            "    dba_password: password",
            "    tools_password: password, handed over",
            "    gm_check_password: password",
            "    replication_password: password",
            "    tls.crt: certificate tls",
            "    tls.key: private key of certificate tls",
            "    fogbank_admin_password: password, handed over",   # until v1.1 chunk 4
        ])

    def test_no_tools_password_line_without_a_web_front(self):
        """RG-3: the tools password is listed only when a node publishes
        the web front's port; since v0.4 (D224) every bastion does, so
        fixture-audit has the line, and an implementation without the
        port (a v0.3 game without a web interface) has none."""
        localimpl.set_stage(self.ldir, "rendered")
        localimpl.set_stage(self.ldir, "deployed")
        self.assertIn("    tools_password: password, handed over", state.status_text(self.ldir))
        impl = localimpl.read_implementation(self.ldir)
        impl["nodes"]["bastion"]["published_ports"] = [
            p for p in impl["nodes"]["bastion"]["published_ports"] if p["target"] != 8080]
        localimpl.write_implementation(self.ldir, impl)
        self.assertNotIn("tools_password", state.status_text(self.ldir))


class TestGmStages(FittedGame):
    """`gmctl status --set` (spec D49, capture W3-A)."""

    def setUp(self):
        super().setUp()
        for stage in ("rendered", "deployed", "data-loaded", "injected"):
            localimpl.set_stage(self.ldir, stage)
        self.record_handover_check(True)
        self.record_snapshot("taken")

    def record_snapshot(self, status):
        """What `gmctl snapshot` records (chunk 11a; D172)."""
        def change(st):
            st["snapshot"] = {"status": status, "at": localimpl.now_iso()}
        localimpl.update_state(self.ldir, change)

    def record_handover_check(self, passed):
        """What `check --handover-check` records (W2 item 8): fixture-audit
        has no scheduler node, so the hand-over needs only a passed one."""
        def change(st):
            st.setdefault("handover_checks", []).append(
                {"at": localimpl.now_iso(), "passed": passed,
                 "failures": [] if passed else ["f1 fixture-random-page-cost: reads fixed"]})
        localimpl.update_state(self.ldir, change)

    def state_bytes(self):
        return (self.ldir / "state.yaml").read_bytes()

    def set(self, stage):
        return run_gmctl("status", self.scenario, "--playground", "laptop", "--set", stage)

    def test_in_turn_from_injected(self):
        for stage in ("handed-over", "final-answer", "feedback-given"):
            proc = self.set(stage)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn(f"  stage: {stage}", proc.stdout)
            st = localimpl.read_state(self.ldir)
            self.assertEqual(st["stage"], stage)
            self.assertEqual(st["history"][-1]["stage"], stage)

    def test_setting_the_current_stage_changes_nothing(self):
        self.assertTrue(state.set_gm_stage(self.ldir, "handed-over"))
        before = self.state_bytes()
        self.assertFalse(state.set_gm_stage(self.ldir, "handed-over"))
        proc = self.set("handed-over")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Already at stage handed-over: nothing changed.", proc.stdout)
        self.assertEqual(self.state_bytes(), before)

    def test_any_other_transition_refused(self):
        refused = {
            "injected": ["final-answer", "feedback-given", "injected", "torn-down",
                         "deployed", "failed", "bogus"],
            "handed-over": ["feedback-given", "injected"],
            "final-answer": ["handed-over", "torn-down"],
            "feedback-given": ["handed-over", "final-answer"],
        }
        for current, stages in refused.items():
            if current != "injected":
                state.set_gm_stage(self.ldir, current)
            for stage in stages:
                with self.subTest(current=current, stage=stage):
                    before = self.state_bytes()
                    proc = self.set(stage)
                    self.assertEqual(proc.returncode, 1, proc.stdout)
                    self.assertIn("gmctl status:", proc.stderr)
                    self.assertEqual(self.state_bytes(), before)

    def test_hand_over_needs_a_passed_hand_over_check(self):
        """A game with no scheduler node (D157, D158): from injected, once the
        last hand-over check passed and the snapshot taken (chunk 11a)."""
        self.record_handover_check(False)
        before = self.state_bytes()
        proc = self.set("handed-over")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("refused: the last hand-over check, at ", proc.stderr)
        self.assertIn("failed: f1 fixture-random-page-cost: reads fixed", proc.stderr)
        self.assertEqual(self.state_bytes(), before)
        localimpl.update_state(self.ldir, lambda st: st.pop("handover_checks") and None)
        with self.assertRaisesRegex(GmError, "no hand-over check has run"):
            state.set_gm_stage(self.ldir, "handed-over")
        self.record_handover_check(True)
        self.assertTrue(state.set_gm_stage(self.ldir, "handed-over"))
        self.assertNotIn("load-started", [h["stage"] for h in
                                          localimpl.read_state(self.ldir)["history"]])

    def test_hand_over_needs_the_snapshot_taken_or_not_fitting(self):
        """Spec D172: the third condition, in a game with no scheduler node."""
        localimpl.update_state(self.ldir, lambda st: st.pop("snapshot") and None)
        before = self.state_bytes()
        proc = self.set("handed-over")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("refused: the hand-over snapshot is neither taken nor recorded as not "
                      "fitting", proc.stderr)
        self.assertEqual(self.state_bytes(), before)
        self.record_snapshot("failed")
        with self.assertRaisesRegex(GmError, "neither taken .* it failed at "):
            state.set_gm_stage(self.ldir, "handed-over")
        self.record_snapshot("not-fitting")
        self.assertTrue(state.set_gm_stage(self.ldir, "handed-over"))

    def test_refused_from_a_failed_or_earlier_game(self):
        localimpl.set_failed(self.ldir, "injected", "boom")
        before = self.state_bytes()
        with self.assertRaisesRegex(GmError, "can only follow injected"):
            state.set_gm_stage(self.ldir, "handed-over")
        self.assertEqual(self.state_bytes(), before)


class TestRenderedSecretFile(unittest.TestCase):

    def test_the_status_file_named_with_its_suffix(self):
        from tools.gm import localimpl, state
        impl = {"secrets": [{"kind": localimpl.RENDERED, "secret": localimpl.PARTNERS_STATUS}]}
        self.assertEqual(state.secret_files(impl),
                         [("partners_status.json", "status file, rendered (gmctl render)")])
