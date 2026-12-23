"""The brick tests' kit, tools/brick-test/lib.sh (capture v1.4.1 W1 §1): its
inputs and refusals, the images it works out from each brick.yaml, its three
counts, output lines and exit codes; and what the ten stack tests take from
it. `docker` is a stand-in: no engine is reached."""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

from tools.gm import model
from tools.tests import REPO_ROOT

LIB = REPO_ROOT / "tools" / "brick-test" / "lib.sh"
BRICKS = sorted(p.parent.name for p in REPO_ROOT.glob("bricks/*/brick.yaml"))
# `image inspect` succeeds unless the image is named in $MISSING; `run`
# answers the os-release check-base.sh reads.
FAKE_DOCKER = """#!/bin/sh
case "$1" in
    image) case " ${MISSING:-} " in *" $3 "*) exit 1 ;; esac ;;
    run) printf 'NAME="%s"\\nVERSION_ID="%s"\\n' "$OS_NAME" "$OS_VERSION" ;;
    *) exit 1 ;;
esac
"""


def brick(brick_id):
    return yaml.safe_load((REPO_ROOT / "bricks" / brick_id / "brick.yaml").read_text())


class KitTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="brick-kit-test-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        docker = self.tmp / "docker"
        docker.write_text(FAKE_DOCKER)
        docker.chmod(0o755)

    def kit(self, body, brick_id="postgres", start=True, **env):
        """Run `body` in a shell that sourced the kit and started on a brick."""
        base = brick(brick_id)["base"]
        environment = {k: v for k, v in os.environ.items() if not k.startswith("GMTEST_")}
        environment.update(PATH=f"{self.tmp}{os.pathsep}{environment['PATH']}",
                           OS_NAME=base["os"], OS_VERSION=base["version"],
                           PYTHONDONTWRITEBYTECODE="1", **env)
        lines = ["set -eu", f'. "{LIB}"']
        if start:
            lines.append(f'kit_start "{REPO_ROOT}/bricks/{brick_id}"')
        return subprocess.run(["sh", "-c", "\n".join(lines + [body])], env=environment,
                              capture_output=True, text=True, cwd=self.tmp)

    def assert_run(self, proc, code=0):
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        return proc.stdout.splitlines()


class InputsTest(KitTest):
    SHOW = 'echo "$KIT_BRICK $KIT_VERSION $KIT_ENGINE [$KIT_PAIR] $GMTEST_IMAGE"; env'

    def test_the_default_engine_keeps_the_bricks_image(self):
        data = brick("postgres")
        lines = self.assert_run(self.kit(self.SHOW))
        engine = model.default_engine(data)
        self.assertEqual(lines[0], f"postgres {data['version']} {engine} [] {data['image']}")
        self.assertIn(f"GMTEST_IMAGE={data['image']}", lines)

    def test_another_engine_and_a_pair_have_their_own_images(self):
        data = brick("postgres")
        lines = self.assert_run(self.kit(self.SHOW, GMTEST_ENGINE="13"))
        self.assertTrue(lines[0].endswith(f"13 [] {data['image']}-pg13"), lines[0])
        lines = self.assert_run(self.kit(self.SHOW, GMTEST_ENGINE="13", GMTEST_PAIR="19"))
        self.assertTrue(lines[0].endswith(f"13 [19] {data['image']}-pg13-19"), lines[0])

    def test_an_engine_or_a_pair_the_brick_lacks_is_refused(self):
        engines = ", ".join(model.brick_engines(brick("postgres")))
        for env, said in (
                ({"GMTEST_ENGINE": "12"},
                 f"GMTEST_ENGINE 12: not an engine of the postgres brick ({engines})"),
                ({"GMTEST_ENGINE": "13", "GMTEST_PAIR": "17"},
                 "GMTEST_PAIR 17: not in engine 13's pairs (19)")):
            proc = self.kit("echo started", **env)
            self.assert_run(proc, 2)
            self.assertEqual((proc.stdout, proc.stderr), ("", said + "\n"))

    def test_every_brick_resolves_to_its_own_image(self):
        for brick_id in BRICKS:
            with self.subTest(brick_id):
                lines = self.assert_run(self.kit('echo "$GMTEST_IMAGE"', brick_id))
                self.assertEqual(lines, [brick(brick_id)["image"]])

    def test_another_bricks_image_and_the_database_read(self):
        postgres = brick("postgres")["image"]
        body = 'kit_image prometheus; kit_reads postgres; env; echo "reads $KIT_READS_ENGINE"'
        lines = self.assert_run(self.kit(body, "grafana"))
        self.assertIn(f"GMTEST_PROMETHEUS_IMAGE={brick('prometheus')['image']}", lines)
        self.assertIn(f"GMTEST_POSTGRES_IMAGE={postgres}", lines)
        self.assertEqual(lines[-1], "reads " + model.default_engine(brick("postgres")))
        lines = self.assert_run(self.kit(body, "pgwatch", GMTEST_READS_ENGINE="13"))
        self.assertIn(f"GMTEST_POSTGRES_IMAGE={postgres}-pg13", lines)
        proc = self.kit("kit_reads postgres", "pgwatch", GMTEST_READS_ENGINE="12")
        self.assert_run(proc, 2)
        self.assertIn("GMTEST_READS_ENGINE 12: not an engine of the postgres brick", proc.stderr)

    def test_a_missing_image_is_named_with_its_build_command(self):
        data = brick("postgres")
        proc = self.kit("kit_image postgres; kit_ready; echo ready", "api",
                        MISSING=data["image"])
        self.assert_run(proc, 2)
        self.assertIn(f"image {data['image']} is not built; build it: docker build "
                      f"-t {data['image']} ", proc.stderr)
        self.assertIn("--build-arg ENGINE=", proc.stderr)
        self.assertTrue(proc.stderr.rstrip().endswith(" bricks/postgres"), proc.stderr)

    def test_kit_ready_checks_the_base_of_the_brick_under_test(self):
        lines = self.assert_run(self.kit("kit_ready; kit_end"), 1)
        self.assertRegex(lines[0], r"^PASS  base: .* matches ")
        self.assertEqual(lines[1:], ["stack test: 1 passed, 0 failed, 0 not applicable",
                                     "stack test: no check of its own passed"])
        lines = self.assert_run(self.kit("OS_VERSION=0; export OS_VERSION; kit_ready; kit_end"), 1)
        self.assertRegex(lines[0], r"^FAIL  base: brick.yaml says ")


class CountsTest(KitTest):
    def test_three_counts_and_their_lines(self):
        lines = self.assert_run(self.kit(
            'pass one; check two true; check three false; info aside\n'
            'if applies "<17" "the managed mode refused" 17; then pass no; fi\n'
            'applies ">=13,<=99" "here"\n'
            'kit_end'), 1)
        self.assertEqual(lines, [
            "PASS  one", "PASS  two", "FAIL  three", "....  aside",
            "N/A   the managed mode refused (engines <17; this is 17)",
            "stack test: 2 passed, 1 failed, 1 not applicable"])

    def test_applies_asks_the_engine_under_test_and_the_pair(self):
        body = ('if applies "<18" both && applies ">=18" both "$KIT_PAIR"; then pass both; fi\n'
                'kit_end')
        lines = self.assert_run(self.kit(body, GMTEST_ENGINE="13", GMTEST_PAIR="19"))
        self.assertEqual(lines[0], "PASS  both")
        lines = self.assert_run(self.kit(body, GMTEST_ENGINE="13"), 1)
        self.assertEqual(lines[0], "N/A   both (engines >=18; this is none)")

    def test_a_range_that_is_not_one_ends_the_script(self):
        proc = self.kit('if applies "about 17" x; then :; fi; echo after')
        self.assert_run(proc, 2)
        self.assertEqual(proc.stdout, "")
        self.assertIn("about 17", proc.stderr)

    def test_no_pass_is_not_a_success(self):
        lines = self.assert_run(self.kit('applies "<1" everything || true; kit_end'), 1)
        self.assertEqual(lines[1:], ["stack test: 0 passed, 0 failed, 1 not applicable",
                                     "stack test: no check of its own passed"])

    def test_the_base_check_and_ranged_out_parts_are_not_a_success(self):
        lines = self.assert_run(self.kit(
            'kit_ready; applies "<1" everything || true; kit_end'), 1)
        self.assertEqual(lines[2:], ["stack test: 1 passed, 0 failed, 1 not applicable",
                                     "stack test: no check of its own passed"])

    def test_one_own_pass_with_the_rest_ranged_out_is_a_success(self):
        lines = self.assert_run(self.kit(
            'kit_ready; pass health; applies "<1" everything || true; kit_end'))
        self.assertEqual(lines[1:], [
            "PASS  health", "N/A   everything (engines <1; this is "
            + model.default_engine(brick("postgres")) + ")",
            "stack test: 2 passed, 0 failed, 1 not applicable"])

    def test_a_database_version_given_to_a_test_that_reads_none(self):
        lines = self.assert_run(self.kit("pass one; kit_end", "api", GMTEST_READS_ENGINE="13"), 1)
        self.assertEqual(lines[1:], [
            "FAIL  GMTEST_READS_ENGINE=13 was given, and this test reads no database",
            "stack test: 1 passed, 1 failed, 0 not applicable"])


class StackTestsTest(unittest.TestCase):
    """What the ten scripts and their stacks take from the kit."""

    def test_no_brick_test_holds_another_bricks_version(self):
        named = re.compile(r"(?<![\w-])(%s)(?:'s| brick)?,?[ :]v?\d+\.\d+\.\d+"
                           % "|".join(sorted(BRICKS, key=len, reverse=True)))
        found = []
        for brick_id in BRICKS:
            for path in sorted((REPO_ROOT / "bricks" / brick_id / "tests").rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts:
                    for number, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
                        found += [f"{path.relative_to(REPO_ROOT)}:{number}: {m.group(0)}"
                                  for m in named.finditer(line) if m.group(1) != brick_id]
        self.assertEqual(found, [])

    def test_no_stack_file_or_script_writes_an_image_or_a_version_of_ours(self):
        ours = re.compile(r"dbagm[\w/-]*/[\w-]+:\d|dbagm-test/scheduler-unit:\d")
        version = re.compile(r"(?<![\w.])0\.\d+\.\d+(?![\w.])")
        for brick_id in BRICKS:
            tests = REPO_ROOT / "bricks" / brick_id / "tests"
            with self.subTest(brick_id):
                self.assertNotRegex((tests / "stack.test.yml").read_text(), version)
                self.assertNotRegex((tests / "run-stack-test.sh").read_text(), ours.pattern
                                    .replace(r"|dbagm-test/scheduler-unit:\d", ""))

    def test_every_stack_image_is_set_by_its_script(self):
        for brick_id in BRICKS:
            tests = REPO_ROOT / "bricks" / brick_id / "tests"
            script = (tests / "run-stack-test.sh").read_text()
            stack = yaml.safe_load((tests / "stack.test.yml").read_text())
            given = {"GMTEST_IMAGE"} | {
                f"GMTEST_{other.upper().replace('-', '_')}_IMAGE"
                for other in re.findall(r"^kit_(?:image|reads) ([\w-]+)$", script, re.MULTILINE)}
            given |= set(re.findall(r"^export (GMTEST_UNIT_IMAGE)=", script, re.MULTILINE))
            for name, service in stack["services"].items():
                image = service["image"]
                if image.startswith("debian:"):
                    continue
                with self.subTest(brick=brick_id, service=name):
                    # no hyphen: Docker reads `${X:?a-b}` as a default `b`
                    match = re.fullmatch(r"\$\{(GMTEST_\w+):\?[^-}]+\}", image)
                    self.assertIsNotNone(match, image)
                    self.assertIn(match.group(1), given)

    def test_every_script_takes_its_counts_from_the_kit(self):
        for brick_id in BRICKS:
            script = (REPO_ROOT / "bricks" / brick_id / "tests" / "run-stack-test.sh").read_text()
            with self.subTest(brick_id):
                for needed in (r"^\. .*/tools/brick-test/lib\.sh\"$", r"^kit_start ",
                               r"^kit_ready$", r"^if kit_end; then"):
                    self.assertRegex(script, re.compile(needed, re.MULTILINE))
                self.assertNotRegex(script, re.compile(r"^(pass|fail|check|info)\(\)|failures",
                                                       re.MULTILINE))
                # an early failure prints the counts before its logs (W1 §1.4)
                lines = script.splitlines()
                for number, line in enumerate(lines):
                    if re.search(r"[;{] *exit 1\b", line) or re.fullmatch(r"\s+exit 1", line):
                        before = "\n".join(lines[max(0, number - 5):number + 1])
                        self.assertIn("kit_end", before, f"line {number + 1}: {line}")


if __name__ == "__main__":
    unittest.main()
