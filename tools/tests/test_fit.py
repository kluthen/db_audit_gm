"""Capacity check, game id and the local implementation (tools/gm/fit.py)."""

import re
import unittest
from unittest import mock

import yaml

from tools.gm import deploy, docker, fit, localimpl, model, state, teardown
from tools.tests import (BASE_LAYER, INSUFFICIENT, OWN_LAYER_SIZE, SUFFICIENT, UNREACHABLE,
                         FakeDocker, ScenarioCopyTest, own_layer, run_gmctl)
from tools.tests.test_deploy import RenderedGame
from tools.tests.test_inject import FRAGMENTS
from tools.tests.test_inject import DeployedGame as InjectableGame
from tools.tests.test_render import (MANAGER, VPS_ENDPOINT, WORKER, FogbankCopyTest,
                                     MountedCopyTest, TwoHostScenario, two_host_engine,
                                     two_hosts)


class TestGameId(unittest.TestCase):

    def test_format(self):
        gid = localimpl.new_game_id("fixture-audit")
        self.assertRegex(gid, r"^fixture-audit-[a-z0-9]{6}$")

    def test_random(self):
        self.assertNotEqual(localimpl.new_game_id("x"), localimpl.new_game_id("x"))

    def test_long_scenario_id_is_shortened(self):
        gid = localimpl.new_game_id("a" * 80, max_length=63)
        self.assertLessEqual(len(gid), 63)
        self.assertRegex(gid, r"^a+-[a-z0-9]{6}$")
        gid = localimpl.new_game_id("ab-" + "c" * 60, max_length=10)
        self.assertRegex(gid, r"^ab-[a-z0-9]{6}$")


POSTGRES = "127.0.0.1:5000/dbagm/postgres:0.9.0"
# the catalog's postgres pin on its current engine (0.9.0; since 0.7.0, v1.2 chunk 4): its
# build's tags, arguments and folder (capture W1 §2.2)
POSTGRES_BUILD = (f"-t {POSTGRES} -t 127.0.0.1:5000/dbagm/postgres:0.9.0-pg19 "
                  "--build-arg ENGINE=19 --build-arg ENGINE_SOURCE=pgdg "
                  "--build-arg PG_AUDIT_PACKAGE=19.0-1.pgdg13+1 "
                  "--build-arg PG_CLUU_PACKAGE=5.0-1.pgdg13+1 "
                  "--build-arg PG_CRON_PACKAGE=1.6.8-1.pgdg13+3 "
                  "--build-arg PLPGSQL_CHECK_PACKAGE=2.12.1-1.pgdg13+1 bricks/postgres")
BASTION = "127.0.0.1:5000/dbagm/bastion:0.11.1"
M = 1024 ** 2
# the fixture's two images on the default fake engine: the shared base once
FIXTURE_IMAGES = BASE_LAYER[1] + 2 * OWN_LAYER_SIZE         # 278M


def footprint(size=0):
    return fit.ImageFootprint(engine="local engine", images=[], size=size, layers=0, shared=0)


class TestCapacityCheck(unittest.TestCase):

    def setUp(self):
        from tools.tests import FIXTURE_SCENARIO
        self.sc = model.load_scenario(FIXTURE_SCENARIO)

    def capacity_check(self, capacity, images=None):
        return fit.capacity_check(self.sc, capacity, images or footprint())

    def test_sufficient(self):
        report = self.capacity_check({"cpu": 2, "memory": "4G", "disk": "20G"})
        self.assertTrue(report.ok, report.problems)

    def test_insufficient_cpu(self):
        report = self.capacity_check({"cpu": 0.5, "memory": "4G", "disk": "20G"})
        self.assertFalse(report.ok)
        self.assertTrue(any("cpu" in p for p in report.problems))

    def test_node_limit_larger_than_host(self):
        # reservations fit (0.6 + headroom < 0.9) but db's limit (1 CPU) does not
        report = self.capacity_check({"cpu": 0.9, "memory": "4G", "disk": "20G"})
        self.assertFalse(report.ok)
        self.assertTrue(any("db" in p and "limit" in p for p in report.problems))

    def test_headroom_counts(self):
        # 576M reserved: fits 600M without headroom, not with 10 %
        report = self.capacity_check({"cpu": 2, "memory": "600M", "disk": "20G"})
        self.assertFalse(report.ok)
        self.assertTrue(any("memory" in p for p in report.problems))

    def test_never_recomputes(self):
        before = yaml.safe_dump(self.sc.data)
        self.capacity_check({"cpu": 0.5, "memory": "1G", "disk": "1G"})
        self.assertEqual(before, yaml.safe_dump(self.sc.data))

    def test_images_count_in_the_disk(self):
        # 2.25G reserved and 36M of growth (9M/h, four hours): 2850M holds them with 10 %
        # headroom (2625M), not with 278M of images
        cap = {"cpu": 2, "memory": "4G", "disk": "2850M"}
        self.assertTrue(self.capacity_check(cap).ok)
        report = self.capacity_check(cap, footprint(FIXTURE_IMAGES))
        self.assertFalse(report.ok)
        self.assertEqual(report.problems, ["disk: reservations 2.25G + images 278M + growth "
                                           "36M (4h) + headroom 285M = 2.83G of 2.78G: too "
                                           "much"])
        cap["disk"] = "3100M"           # 2304M + 278M + 36M + 310M = 2928M
        self.assertTrue(self.capacity_check(cap, footprint(FIXTURE_IMAGES)).ok)

    def test_report_lines(self):
        images = fit.image_footprint(self.sc, FakeDocker())
        report = fit.capacity_check(self.sc, {"cpu": 2, "memory": "4G", "disk": "20G"}, images)
        self.assertEqual(report.lines, [
            "cpu: reservations 0.6 + headroom 0.2 = 0.8 of 2: ok",
            "memory: reservations 576M + headroom 409.6M = 985.6M of 4G: ok",
            f"images on local engine: {BASTION} 178M, {POSTGRES} 178M; 3 layers, 1 shared, "
            "each counted once: 278M",
            "disk: reservations 2.25G + images 278M + growth 36M (4h) + headroom 2G = 4.56G "
            "of 20G: ok",
            "node bastion: limits cpu 0.25 ok, memory 128M ok",
            "node db: limits cpu 1 ok, memory 1G ok",
            "snapshot: copies 2.25G (reservations 2.25G, no aging) after the game's 4.56G = "
            "6.81G of 20G: fits",
        ])


class TestImageFootprint(unittest.TestCase):
    """The images read from the engine (master spec 8, spec D102)."""

    def setUp(self):
        from tools.tests import FIXTURE_SCENARIO
        self.sc = model.load_scenario(FIXTURE_SCENARIO)

    def test_a_shared_layer_counts_once(self):
        fp = fit.image_footprint(self.sc, FakeDocker())
        self.assertEqual([im.name for im in fp.images], [BASTION, POSTGRES])
        self.assertEqual([im.size for im in fp.images], [178 * M, 178 * M])
        self.assertEqual((fp.size, fp.layers, fp.shared), (FIXTURE_IMAGES, 3, 1))

    def test_layers_are_told_apart_by_chain_id(self):
        # the same diff on another base is another layer; a common stack is shared
        s6 = ("sha256:" + "5" * 64, 1 * M)
        other_base = ("sha256:" + "e" * 64, 50 * M)
        engine = FakeDocker(images={
            POSTGRES: [BASE_LAYER, s6, own_layer(POSTGRES)],
            BASTION: [other_base, s6, own_layer(BASTION)]})
        fp = fit.image_footprint(self.sc, engine)
        self.assertEqual((fp.layers, fp.shared), (6, 0))
        self.assertEqual(fp.size, 78 * M + 50 * M + 2 * M + 2 * OWN_LAYER_SIZE)
        engine.images[BASTION] = [BASE_LAYER, s6, own_layer(BASTION)]
        fp = fit.image_footprint(self.sc, engine)
        self.assertEqual((fp.layers, fp.shared), (4, 2))
        self.assertEqual(fp.size, 78 * M + 1 * M + 2 * OWN_LAYER_SIZE)

    def test_an_image_whose_layers_cannot_be_sized_counts_whole(self):
        # a layer of size 0: history's non-empty rows no longer match the layers
        engine = FakeDocker(images={
            POSTGRES: [BASE_LAYER, ("sha256:" + "0" * 64, 0), own_layer(POSTGRES)],
            BASTION: [BASE_LAYER, own_layer(BASTION)]})
        fp = fit.image_footprint(self.sc, engine)
        self.assertEqual(fp.images[1].layers, [])
        self.assertEqual(fp.size, 2 * (78 * M + OWN_LAYER_SIZE))
        self.assertEqual((fp.layers, fp.shared), (3, 0))

    def test_reads_through_the_endpoint(self):
        engine = FakeDocker(endpoint="ssh://gm@host")
        fp = fit.image_footprint(self.sc, engine)
        self.assertEqual(fp.engine, "ssh://gm@host")
        self.assertIn(["image", "inspect", "--format", "{{json .}}", POSTGRES], engine.calls)
        self.assertEqual(len(engine.called("history")), 2)
        self.assertEqual(engine.command(["version"]), ["docker", "-H", "ssh://gm@host",
                                                        "version"])

    def test_a_missing_image_is_refused_with_its_build_command(self):
        with self.assertRaises(model.GmError) as caught:
            fit.image_footprint(self.sc, FakeDocker(missing=[POSTGRES]))
        self.assertEqual(str(caught.exception),
                         f"image(s) not on local engine: {POSTGRES} (build it: docker build "
                         f"{POSTGRES_BUILD}); then gmctl fit again; nothing written")

    def test_missing_images_on_an_endpoint_name_the_endpoint(self):
        with self.assertRaises(model.GmError) as caught:
            fit.image_footprint(self.sc, FakeDocker(images=False, endpoint="ssh://gm@host"))
        self.assertEqual(str(caught.exception),
                         "image(s) not on ssh://gm@host: "
                         f"{BASTION} (build it: docker -H ssh://gm@host build -t {BASTION} "
                         f"bricks/bastion); {POSTGRES} (build it: docker -H ssh://gm@host build "
                         f"{POSTGRES_BUILD}); then gmctl fit again; nothing written")

    def test_an_unreachable_engine_is_reported(self):
        engine = FakeDocker(reachable=False)
        with self.assertRaises(model.GmError) as caught:
            fit.image_footprint(self.sc, engine)
        self.assertEqual(str(caught.exception),
                         f"the engine local engine is not reachable: {UNREACHABLE}. fit reads "
                         "the images' sizes from the playground's engine: start it or correct "
                         "the endpoint (--endpoint), then gmctl fit again; nothing written")
        self.assertEqual(engine.calls, [["version", "--format", "{{.Server.Version}}"]])

    def test_chain_ids(self):
        self.assertEqual(docker.chain_ids([]), [])
        a, b = "sha256:" + "a" * 64, "sha256:" + "b" * 64
        import hashlib
        self.assertEqual(docker.chain_ids([a, b]),
                         [a, "sha256:" + hashlib.sha256(f"{a} {b}".encode()).hexdigest()])


class TestEngineImages(unittest.TestCase):
    """One image per pin (v1.2 master spec 5.3; capture W1 §2.1, §2.2):
    its key, its tags and its build command; fixture-engines' db pins 13
    of its own postgres brick (0.6.0 with engines 19, 13, 11)."""

    REPO = "127.0.0.1:5000/dbagm/postgres"

    def setUp(self):
        from tools.tests import FIXTURES, FIXTURE_SCENARIO
        self.engines = model.load_scenario(FIXTURES / "fixture-engines")
        self.audit = model.load_scenario(FIXTURE_SCENARIO)
        self.folder = "tools/tests/fixtures/fixture-engines/bricks/postgres"   # from the catalog root

    def pin(self, engine, pair=None):
        import dataclasses
        return dataclasses.replace(self.engines.bricks["db"], engine=engine, pair=pair)

    def command(self, brick, image=None):
        return fit.build_command(FakeDocker(), image or model.image_key(brick), brick)

    def test_a_brick_without_engines_builds_as_before(self):
        bastion = self.audit.bricks["bastion"]
        self.assertEqual(model.image_key(bastion), BASTION)
        self.assertEqual(model.image_build_args(bastion), [])
        self.assertEqual(self.command(bastion), f"docker build -t {BASTION} bricks/bastion")
        self.assertEqual(fit.scenario_images(self.audit),
                         [(BASTION, bastion), (POSTGRES, self.audit.bricks["db"])])

    def test_the_catalog_postgres_builds_its_default_engine(self):
        db = self.audit.bricks["db"]
        self.assertEqual(db.engine, "19")
        self.assertEqual(model.image_key(db), POSTGRES)
        self.assertEqual(self.command(db), f"docker build {POSTGRES_BUILD}")

    def test_a_13_pin_asks_for_its_suffixed_image_and_its_arguments(self):
        db = self.engines.bricks["db"]
        self.assertEqual(db.engine, "13")
        self.assertEqual(model.image_key(db), f"{self.REPO}:0.6.0-pg13")
        self.assertIn((f"{self.REPO}:0.6.0-pg13", db), fit.scenario_images(self.engines))
        self.assertEqual(self.command(db),
                         f"docker build -t {self.REPO}:0.6.0-pg13 --build-arg ENGINE=13 "
                         "--build-arg ENGINE_SOURCE=pgdg-archive "
                         f"--build-arg PG_CRON_PACKAGE=1.6.4-1.pgdg13+1 {self.folder}")

    def test_the_current_engine_keeps_the_bare_tag_and_carries_its_suffixed_one(self):
        db = self.pin("19")
        self.assertEqual(model.image_key(db), f"{self.REPO}:0.6.0")
        self.assertEqual(self.command(db),
                         f"docker build -t {self.REPO}:0.6.0 -t {self.REPO}:0.6.0-pg19 "
                         f"--build-arg ENGINE=19 --build-arg ENGINE_SOURCE=pgdg {self.folder}")

    def test_a_pair_adds_its_second_engine(self):
        self.assertEqual(model.image_key(self.pin("13", pair="19")),
                         f"{self.REPO}:0.6.0-pg13-19")

    def test_a_pair_builds_with_its_second_engine_s_arguments(self):
        # capture W3 §14.1: the engine's arguments, then PAIR, PAIR_SOURCE and
        # the pair's packages as PAIR_<NAME>, in key order; the key alone
        db = self.pin("13", pair="19")
        db.data = {**db.data, "engines": [
            dict(e, source={"kind": "pgdg", "packages": {"PG_CRON_PACKAGE": "1.6.8-1.pgdg13+3",
                                                         "PG_AUDIT_PACKAGE": "19.0-1.pgdg13+1"}})
            if e["engine"] == "19" else e for e in db.data["engines"]]}
        self.assertEqual(model.image_tags(db), [f"{self.REPO}:0.6.0-pg13-19"])
        self.assertEqual(self.command(db),
                         f"docker build -t {self.REPO}:0.6.0-pg13-19 --build-arg ENGINE=13 "
                         "--build-arg ENGINE_SOURCE=pgdg-archive "
                         "--build-arg PG_CRON_PACKAGE=1.6.4-1.pgdg13+1 --build-arg PAIR=19 "
                         "--build-arg PAIR_SOURCE=pgdg "
                         "--build-arg PAIR_PG_AUDIT_PACKAGE=19.0-1.pgdg13+1 "
                         f"--build-arg PAIR_PG_CRON_PACKAGE=1.6.8-1.pgdg13+3 {self.folder}")

    def test_a_brick_with_files_builds_as_from_its_list(self):
        # v1.4.1 capture W1 §3.4: the files joined, the arguments of a list;
        # an upgrade image's tag names both releases (§3.3)
        from tools.tests import ENGINE_FILES
        db, _, missing = model.find_definition("brick", "postgres", "0.10.0", ENGINE_FILES,
                                               ENGINE_FILES)
        self.assertEqual(missing, [])
        folder = "tools/tests/fixtures/fixture-engine-files/bricks/postgres"
        self.assertEqual(self.command(db),
                         f"docker build -t {self.REPO}:0.10.0 -t {self.REPO}:0.10.0-pg19 "
                         "--build-arg ENGINE=19 --build-arg ENGINE_SOURCE=pgdg "
                         "--build-arg PG_CLUU_PACKAGE=5.0-1.pgdg13+1 "
                         f"--build-arg PG_PACKAGE=19.0-2.pgdg13+1 {folder}")
        db.engine, db.pair = "15", "17"
        self.assertEqual(self.command(db),
                         f"docker build -t {self.REPO}:0.10.0-pg15.20-17.12 "
                         "--build-arg ENGINE=15 --build-arg ENGINE_SOURCE=pgdg "
                         "--build-arg PG_CLUU_PACKAGE=4.0-2.pgdg130+1 "
                         "--build-arg PG_PACKAGE=15.20-1.pgdg13+1 --build-arg PAIR=17 "
                         "--build-arg PAIR_SOURCE=pgdg "
                         "--build-arg PAIR_PG_CLUU_PACKAGE=5.0-1.pgdg13+1 "
                         f"--build-arg PAIR_PG_PACKAGE=17.12-1.pgdg13+1 {folder}")

    def test_the_catalog_13_pair_builds(self):
        # the catalog's postgres: 13 pairs with 19 (chunk 10)
        import dataclasses
        db = dataclasses.replace(self.audit.bricks["db"], engine="13", pair="19")
        args = dict(model.image_build_args(db))
        self.assertEqual(model.image_key(db), POSTGRES.rsplit(":", 1)[0] + ":0.9.0-pg13-19")
        self.assertEqual((args["ENGINE"], args["PAIR"], args["PAIR_SOURCE"],
                          args["PG_PACKAGE"]), ("13", "19", "pgdg", "13.23-2.pgdg13+2"))
        self.assertEqual(sorted(k for k in args if k.startswith("PAIR_")),
                         ["PAIR_PG_AUDIT_PACKAGE", "PAIR_PG_CLUU_PACKAGE",
                          "PAIR_PG_CRON_PACKAGE", "PAIR_PLPGSQL_CHECK_PACKAGE", "PAIR_SOURCE"])

    def test_an_engine_overlay_is_the_build_file(self):
        db = self.pin("13")
        db.data = {**db.data, "engines": [dict(e, build={"dockerfile": "Dockerfile.13"})
                                          if e["engine"] == "13" else e
                                          for e in db.data["engines"]]}
        self.assertIn(f"-t {self.REPO}:0.6.0-pg13 -f {self.folder}/Dockerfile.13 "
                      "--build-arg ENGINE=13", self.command(db))

    def test_the_image_tag_is_checked_against_the_version(self):
        import shutil
        import tempfile
        from pathlib import Path
        tmp = Path(tempfile.mkdtemp(prefix="gmtest-image-tag."))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        shutil.copytree(model.REPO_ROOT / "bricks" / "pgbouncer", tmp / "bricks" / "pgbouncer")
        path = tmp / "bricks" / "pgbouncer" / "brick.yaml"
        self.assertEqual(model.check_brick_dir(path.parent, label_base=tmp), [])
        path.write_text(path.read_text().replace("dbagm/pgbouncer:0.1.3",
                                                 "dbagm/pgbouncer:0.1.2"))
        self.assertEqual(model.check_brick_dir(path.parent, label_base=tmp),
                         ["bricks/pgbouncer/brick.yaml: image: 127.0.0.1:5000/dbagm/pgbouncer:"
                          "0.1.2's tag is not the brick's version 0.1.3 (capture W1 §2.1)"])


class TestFit(ScenarioCopyTest):

    def ldir(self, name="laptop"):
        return self.scenario / "local" / name

    def test_fit_accepts_on_sufficient_playground(self):
        result = fit.fit(self.scenario, "laptop", **SUFFICIENT)
        self.assertTrue(result.ok)
        ldir = self.ldir()
        pg = yaml.safe_load((ldir / "playground.yaml").read_text())
        self.assertEqual(pg, {"name": "laptop", "platform": "swarm", "docker_endpoint": None,
                              "capacity": {"cpu": 2, "memory": "4G", "disk": "20G"}})
        impl = yaml.safe_load((ldir / "implementation.yaml").read_text())
        gid = impl["game_id"]
        self.assertRegex(gid, r"^fixture-audit-[a-z0-9]{6}$")
        self.assertEqual(impl["scenario"]["id"], "fixture-audit")
        self.assertEqual(impl["stack"], gid)
        self.assertEqual(impl["network"], gid + "_backend")   # the scenario's network
        db = impl["nodes"]["db"]
        self.assertEqual(db["brick"], {"id": "postgres", "version": "0.9.0", "engine": "19"})
        self.assertEqual(db["image"], "127.0.0.1:5000/dbagm/postgres:0.9.0")
        self.assertEqual(db["resources"]["limits"], {"cpu": 1, "memory": "1G"})
        self.assertEqual(db["service"], gid + "_db")
        self.assertEqual(db["published_ports"], [])
        bastion = impl["nodes"]["bastion"]
        self.assertEqual(bastion["published_ports"],
                         [{"target": 22, "published": 2222, "mode": "host"},
                          {"target": 8080, "published": 8080, "mode": "host"}])
        state = yaml.safe_load((ldir / "state.yaml").read_text())
        self.assertEqual(state["game_id"], gid)
        self.assertEqual(state["stage"], "fitted")
        self.assertIsNone(state["failure"])
        self.assertNotIn("teardown", state)
        self.assertEqual([h["stage"] for h in state["history"]], ["fitted"])

    def test_derived_names(self):
        fit.fit(self.scenario, "laptop", **SUFFICIENT)
        impl = yaml.safe_load((self.ldir() / "implementation.yaml").read_text())
        gid = impl["game_id"]
        db = impl["nodes"]["db"]
        self.assertEqual([v["name"] for v in db["volumes"]],
                         [f"{gid}_db_{v}" for v in ("pgdata", "pgconf", "home", "gmstate", "pglog",
                                                     "run", "cronspool")])
        self.assertEqual(
            [c["name"] for c in db["configs"]],
            [gid + "_db_postgresql.conf", gid + "_db_pg_hba.conf", gid + "_db_envelopes"])
        self.assertEqual(db["configs"][0]["file"], "nodes/db/postgresql.conf")
        self.assertEqual(db["configs"][2]["file"], "local/laptop/envelopes/db.conf")
        self.assertEqual([s["name"] for s in db["secrets"]],
                         [gid + "_player_ssh_pubkey", gid + "_dba_password",
                          gid + "_gm_check_password", gid + "_replication_password",
                          gid + "_tls_certificate", gid + "_tls_key"])     # monitoring_password: the option is off
        bastion = impl["nodes"]["bastion"]
        self.assertEqual([v["name"] for v in bastion["volumes"]],
                         [f"{gid}_bastion_{v}" for v in ("home", "hostkeys", "run")])
        self.assertIn(gid + "_bastion_README.md", [c["name"] for c in bastion["configs"]])
        secrets = {s["name"]: s["file"] for s in impl["secrets"]}
        self.assertEqual(secrets, {
            gid + "_player_ssh_key": "local/laptop/secrets/player_ssh_key",
            gid + "_dba_password": "local/laptop/secrets/dba_password",
            gid + "_player_ssh_pubkey": "local/laptop/secrets/player_ssh_key.pub",
            gid + "_gm_check_password": "local/laptop/secrets/gm_check_password",
            gid + "_replication_password": "local/laptop/secrets/replication_password",
            gid + "_tls_certificate": "local/laptop/secrets/tls.crt",
            gid + "_tls_key": "local/laptop/secrets/tls.key",
            gid + "_tools_password": "local/laptop/secrets/tools_password",
        })
        self.assertEqual(impl["labels"], {"com.docker.stack.namespace": gid,
                                          "dbagm.game": gid})
        for name in [c["name"] for n in impl["nodes"].values() for c in n["configs"]] \
                + list(secrets):
            self.assertLessEqual(len(name), 64)
            self.assertRegex(name, r"^[a-zA-Z0-9]+(?:[a-zA-Z0-9-_.]*[a-zA-Z0-9])?$")

    def test_fit_counts_the_images(self):
        result = fit.fit(self.scenario, "laptop", **SUFFICIENT)
        text = result.text()
        self.assertIn(f"  images on local engine: {BASTION} 178M, {POSTGRES} 178M; 3 layers, "
                      "1 shared, each counted once: 278M\n", text)
        self.assertIn("  disk: reservations 2.25G + images 278M + growth 36M (4h) + headroom "
                      "2G = 4.56G of 20G: ok\n", text)

    def test_fit_refuses_when_the_images_overflow_the_disk(self):
        result = fit.fit(self.scenario, "laptop", cpu="2", memory="4G", disk="2850M")
        self.assertFalse(result.ok)
        self.assertEqual(result.report.problems,
                         ["disk: reservations 2.25G + images 278M + growth 36M (4h) + headroom "
                          "285M = 2.83G of 2.78G: too much"])
        self.assertIn("Result: does not fit; nothing deployed.", result.text())
        self.assertFalse((self.ldir() / "implementation.yaml").exists())

    def test_fit_reads_the_declared_endpoints_engine(self):
        fit.fit(self.scenario, "laptop", endpoint="ssh://gm@host", **SUFFICIENT)
        result = fit.fit(self.scenario, "laptop")
        self.assertTrue(result.report.lines[2].startswith("images on ssh://gm@host: "))
        engine = FakeDocker(endpoint="ssh://other@host")
        result = fit.fit(self.scenario, "laptop", docker=engine)
        self.assertTrue(result.report.lines[2].startswith("images on ssh://other@host: "))
        self.assertTrue(engine.called("image", "inspect"))

    def test_engine_refusals_write_nothing(self):
        for engine in (FakeDocker(missing=[POSTGRES]), FakeDocker(reachable=False)):
            with self.subTest(reachable=engine.reachable):
                with self.assertRaises(model.GmError):
                    fit.fit(self.scenario, "laptop", docker=engine, **SUFFICIENT)
                self.assertFalse(self.ldir().exists())

    def test_engine_refusals_leave_a_fitted_game_as_it_is(self):
        fit.fit(self.scenario, "laptop", **SUFFICIENT)
        files = {n: (self.ldir() / n).read_bytes()
                 for n in ("playground.yaml", "implementation.yaml", "state.yaml")}
        for engine in (FakeDocker(missing=[BASTION]), FakeDocker(reachable=False)):
            with self.subTest(reachable=engine.reachable):
                with self.assertRaises(model.GmError):
                    fit.fit(self.scenario, "laptop", docker=engine, disk="30G")
                self.assertEqual({n: (self.ldir() / n).read_bytes() for n in files}, files)

    def test_fit_refuses_on_insufficient_playground(self):
        result = fit.fit(self.scenario, "small", **INSUFFICIENT)
        self.assertFalse(result.ok)
        self.assertTrue((self.ldir("small") / "playground.yaml").exists())
        self.assertFalse((self.ldir("small") / "implementation.yaml").exists())

    def test_reuses_declared_playground(self):
        fit.fit(self.scenario, "laptop", endpoint="ssh://gm@host", **SUFFICIENT)
        result = fit.fit(self.scenario, "laptop")
        self.assertTrue(result.ok)
        pg = yaml.safe_load((self.ldir() / "playground.yaml").read_text())
        self.assertEqual(pg["docker_endpoint"], "ssh://gm@host")

    def test_needs_capacity_for_a_new_playground(self):
        with self.assertRaises(model.GmError):
            fit.fit(self.scenario, "laptop")

    def test_refuses_bad_playground_name(self):
        with self.assertRaises(model.GmError):
            fit.fit(self.scenario, "../escape", **SUFFICIENT)

    def test_refuses_incomplete_scenario(self):
        self.edit_yaml("scenario.yaml", lambda d: d.pop("flows"))
        with self.assertRaises(model.IncompleteScenario):
            fit.fit(self.scenario, "laptop", **SUFFICIENT)
        self.assertFalse(self.ldir().exists())

    def test_refit_keeps_game_id_before_deploy(self):
        first = fit.fit(self.scenario, "laptop", **SUFFICIENT).game_id
        second = fit.fit(self.scenario, "laptop").game_id
        self.assertEqual(first, second)

    def test_refuses_refit_of_a_deployed_game(self):
        gid = fit.fit(self.scenario, "laptop", **SUFFICIENT).game_id
        localimpl.set_stage(self.ldir(), "rendered")
        localimpl.set_stage(self.ldir(), "deployed")
        with self.assertRaisesRegex(model.GmError,
                                    f"^game {gid} on this playground is at stage deployed: "
                                    "run gmctl teardown, then gmctl fit again; nothing "
                                    "written$"):
            fit.fit(self.scenario, "laptop")

    def test_refit_after_a_torn_down_failure_before_deploy_keeps_the_game_id(self):
        first = fit.fit(self.scenario, "laptop", **SUFFICIENT).game_id
        fit.fit(self.scenario, "laptop", **INSUFFICIENT)
        teardown.teardown(self.scenario, "laptop", reason="too small", docker=FakeDocker())
        st = localimpl.read_state(self.ldir())
        self.assertEqual((st["stage"], st["teardown"]["stage"]), ("failed", "fitted"))
        result = fit.fit(self.scenario, "laptop", **SUFFICIENT)
        self.assertEqual(result.game_id, first)
        st = localimpl.read_state(self.ldir())
        self.assertEqual(st["stage"], "fitted")
        self.assertNotIn("teardown", st)        # the game went on: the record is cleared

    PROVIDER_FILES = {"provider-events.yaml": '- {"seq": 1, "kind": "reboot"}\n',
                      "provider-usage.yaml": '- {"server": "db", "hour": 1}\n',
                      "provider-status.json": '{"at": "2026-12-02T17:00:00Z"}\n'}

    def write_provider_files(self):
        for name, text in self.PROVIDER_FILES.items():
            (self.ldir() / name).write_text(text, encoding="utf-8")

    def test_a_new_game_sets_the_previous_games_provider_files_aside(self):
        # v1.1 master spec 6.9, interfaces §5.2, spec D760
        first = fit.fit(self.scenario, "laptop", **SUFFICIENT).game_id
        self.write_provider_files()
        localimpl.set_stage(self.ldir(), localimpl.TORN_DOWN)
        second = fit.fit(self.scenario, "laptop").game_id
        self.assertNotEqual(first, second)
        for name in self.PROVIDER_FILES:
            self.assertFalse((self.ldir() / name).exists(), name)
        events = list(self.ldir().glob("provider-events-*.yaml"))
        usage = list(self.ldir().glob("provider-usage-*.yaml"))
        self.assertEqual((len(events), len(usage)), (1, 1))
        stamp = events[0].name[len("provider-events-"):-len(".yaml")]
        self.assertRegex(stamp, r"^\d{8}T\d{6}Z$")
        self.assertEqual(usage[0].name, f"provider-usage-{stamp}.yaml")
        self.assertEqual(events[0].read_text(), self.PROVIDER_FILES["provider-events.yaml"])
        self.assertEqual(usage[0].read_text(), self.PROVIDER_FILES["provider-usage.yaml"])

    def test_a_refit_keeping_the_game_id_leaves_the_provider_files(self):
        first = fit.fit(self.scenario, "laptop", **SUFFICIENT).game_id
        self.write_provider_files()
        self.assertEqual(fit.fit(self.scenario, "laptop").game_id, first)
        for name, text in self.PROVIDER_FILES.items():
            self.assertEqual((self.ldir() / name).read_text(), text, name)
        self.assertEqual(sorted(p.name for p in self.ldir().glob("provider-*")),
                         sorted(self.PROVIDER_FILES))

    def test_failed_capacity_marks_an_existing_game_failed(self):
        fit.fit(self.scenario, "laptop", **SUFFICIENT)
        result = fit.fit(self.scenario, "laptop", **INSUFFICIENT)
        self.assertFalse(result.ok)
        state = localimpl.read_state(self.ldir())
        self.assertEqual(state["stage"], "failed")
        self.assertEqual(state["failure"]["stage"], "fitted")


class NewGameChecks:
    """`fit` on a playground whose game failed after deployment (spec D51)."""

    FILES = ("playground.yaml", "implementation.yaml", "state.yaml")

    def files(self):
        return {name: (self.ldir / name).read_bytes() for name in self.FILES}

    def teardown_game(self, **kwargs):
        return teardown.teardown(self.scenario, "laptop", docker=self.fake, sleep=self.sleep,
                                 clock=lambda: self.clock[0], **kwargs)

    def assert_new_game(self):
        proc = run_gmctl("fit", self.scenario, "--playground", "laptop")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        impl = localimpl.read_implementation(self.ldir)
        self.assertNotEqual(impl["game_id"], self.gid)
        self.assertRegex(impl["game_id"], r"^fixture-audit-[a-z0-9]{6}$")
        self.assertIn(f"Result: fits. Game id {impl['game_id']}.", proc.stdout)
        st = localimpl.read_state(self.ldir)
        self.assertEqual(st["game_id"], impl["game_id"])
        self.assertEqual(st["stage"], "fitted")
        self.assertEqual([h["stage"] for h in st["history"]], ["fitted"])
        self.assertIsNone(st["failure"])
        self.assertNotIn("teardown", st)

    def assert_refused(self, message):
        before = self.files()
        proc = run_gmctl("fit", self.scenario, "--playground", "laptop")
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertEqual(proc.stderr.strip(), f"gmctl fit: {message}")
        self.assertEqual(self.files(), before)


class TestFitAfterAFailedSetup(NewGameChecks, InjectableGame):

    def fail_load_data(self):
        self.replies["CREATE DATABASE shop"] = (3, "", "ERROR:  boom\n")
        with self.assertRaises(state.SetupFailed):
            self.load_data()

    def fail_inject(self):
        self.load_data()
        self.replies[FRAGMENTS["10-drop-index"]] = (4, "", "psql: error: boom\n")
        with self.assertRaises(state.SetupFailed):
            self.inject()

    def test_new_game_after_a_failed_load_data_torn_down(self):
        self.fail_load_data()
        self.teardown_game(reason="setup failed in load-data")
        self.assertEqual(localimpl.read_state(self.ldir)["teardown"]["stage"], "deployed")
        self.assert_new_game()

    def test_new_game_after_a_failed_inject_torn_down(self):
        self.fail_inject()
        self.teardown_game()
        self.assertEqual(localimpl.read_state(self.ldir)["teardown"]["stage"], "data-loaded")
        self.assert_new_game()

    def test_refuses_a_failed_inject_without_teardown_record(self):
        self.fail_inject()
        self.assert_refused(f"game {self.gid} on this playground failed before stage injected "
                            "and its teardown is not recorded: run gmctl teardown, then gmctl "
                            "fit again; nothing written")

    def test_refuses_a_game_at_a_deployed_stage(self):
        for stage in ("deployed", "data-loaded"):
            with self.subTest(stage=stage):
                if stage == "data-loaded":
                    self.load_data()
                self.assert_refused(f"game {self.gid} on this playground is at stage {stage}: "
                                    "run gmctl teardown, then gmctl fit again; nothing "
                                    "written")


class TestFitAfterAFailedDeploy(NewGameChecks, RenderedGame):

    def setUp(self):
        super().setUp()
        self.fake = FakeDocker(health="unhealthy")
        with self.assertRaises(state.SetupFailed):
            self.deploy(self.fake, timeout=10)

    def test_refused_until_torn_down_and_names_the_retry(self):
        self.assert_refused(f"game {self.gid} on this playground failed before stage deployed "
                            "and its teardown is not recorded: run gmctl teardown, then gmctl "
                            "fit again, or run gmctl deploy to retry the deploy; nothing "
                            "written")

    def test_new_game_once_torn_down_and_deploy_still_retries(self):
        self.teardown_game()
        self.assertTrue(deploy.deployable(localimpl.read_state(self.ldir)))
        self.assert_new_game()


class TestTwoHosts(TwoHostScenario):

    def test_the_declaration_and_the_mapping(self):
        result = self.fit()
        self.assertTrue(result.ok, result.report.problems)
        pg = yaml.safe_load((self.ldir / "playground.yaml").read_text())
        self.assertEqual(pg, {
            "name": "duo", "platform": "swarm",
            "hosts": [{"name": MANAGER, "docker_endpoint": None, "manager": True,
                       "capacity": {"cpu": 2, "memory": "4G", "disk": "20G"}},
                      {"name": WORKER, "docker_endpoint": VPS_ENDPOINT, "manager": False,
                       "capacity": {"cpu": 2, "memory": "4G", "disk": "20G"}}],
            "mapping": {"host-1": MANAGER, "host-2": WORKER}})
        impl = localimpl.read_implementation(self.ldir)
        self.assertEqual({n: node["host"] for n, node in impl["nodes"].items()},
                         {"bastion": MANAGER, "db": WORKER})
        self.assertEqual(impl["snapshot_fit"], {"fits": True, "why": None})
        text = result.text()
        self.assertIn(f"  mapping: host-1 -> {MANAGER}, host-2 -> {WORKER}\n", text)
        self.assertIn(f"  host {MANAGER} (manager, local engine): nodes bastion\n", text)
        self.assertIn(f"  host {WORKER} ({VPS_ENDPOINT}): nodes db\n", text)

    def test_a_refit_reuses_the_declaration_and_map_alone_replaces_the_mapping(self):
        self.fit()
        result = fit.fit(self.scenario, "duo", docker=two_host_engine())
        self.assertTrue(result.ok)
        result = fit.fit(self.scenario, "duo", docker=two_host_engine(),
                         mapping=["host-1=" + MANAGER, "host-2=" + MANAGER])
        impl = localimpl.read_implementation(self.ldir)
        self.assertEqual({node["host"] for node in impl["nodes"].values()}, {MANAGER})
        self.assertEqual(len(localimpl.read_playground(self.ldir)["hosts"]), 2)

    def test_each_host_counts_only_its_nodes_and_their_images(self):
        result = self.fit()
        lines = result.report.lines
        self.assertIn(f"  images on {MANAGER}: {BASTION} 178M; 2 layers, 0 shared, each counted "
                      "once: 178M", lines)
        self.assertIn(f"  images on {WORKER}: {POSTGRES} 178M; 2 layers, 0 shared, each counted "
                      "once: 178M", lines)
        # the bastion's 0.1 CPU on the manager, the database's 0.5 on the VPS
        self.assertIn("  cpu: reservations 0.1 + headroom 0.2 = 0.3 of 2: ok", lines)
        self.assertIn("  cpu: reservations 0.5 + headroom 0.2 = 0.7 of 2: ok", lines)

    def test_a_host_short_of_memory_is_refused(self):
        # db's limit is 1G and it reserves 512M: the VPS at 1000M holds neither
        result = self.fit(hosts=two_hosts(worker_memory="1000M"))
        self.assertFalse(result.ok)
        self.assertTrue(result.report.problems)
        self.assertTrue(all(p.startswith(f"host {WORKER}: ") for p in result.report.problems),
                        result.report.problems)
        self.assertIn(f"host {WORKER}: node db: memory limit 1G is more than the host's "
                      "1000M", result.report.problems)
        self.assertFalse((self.ldir / "implementation.yaml").exists())

    def test_a_host_short_of_disk_is_refused(self):
        # db: 2G reserved, 178M of images, 32M of growth (8M/h, four hours)
        result = self.fit(hosts=two_hosts(worker_disk="2.4G"))
        self.assertFalse(result.ok)
        self.assertEqual(result.report.problems,
                         [f"host {WORKER}: disk: reservations 2G + images 178M + growth 32M "
                          "(4h) + headroom 245.76M = 2.45G of 2.4G: too much"])

    def test_the_snapshot_that_does_not_fit_is_said_and_recorded(self):
        # the game holds on 3G (2G + 178M + 32M + 307.2M) but not its 2G of copies too
        result = self.fit(hosts=two_hosts(worker_disk="3G"))
        self.assertTrue(result.ok, result.report.problems)
        impl = localimpl.read_implementation(self.ldir)
        self.assertEqual(impl["snapshot_fit"], {
            "fits": False,
            "why": f"host {WORKER}: snapshot: copies 2G (reservations 2G, no aging) after the "
                   "game's 2.51G = 4.51G of 3G: does not fit"})
        self.assertIn("The hand-over snapshot does not fit (host " + WORKER, result.text())
        self.assertIn("this game will have no snapshot", result.text())

    def test_refusals_write_nothing(self):
        self.refused("2 hosts flagged manager", hosts=[
            f"{MANAGER},manager,cpu=2,memory=4G,disk=20G",
            f"{WORKER},manager,cpu=2,memory=4G,disk=20G"])
        self.refused("0 hosts flagged manager", hosts=[
            f"{MANAGER},cpu=2,memory=4G,disk=20G", f"{WORKER},cpu=2,memory=4G,disk=20G"])
        self.refused("designed host host-2 is not mapped", mapping=["host-1=" + MANAGER])
        self.refused("host-3 is not a designed host of scenario fixture-audit",
                     mapping=["host-1=" + MANAGER, "host-2=" + WORKER, "host-3=" + WORKER])
        self.refused("elsewhere is not a declared host",
                     mapping=["host-1=" + MANAGER, "host-2=elsewhere"])
        self.refused(f"host {WORKER} declared twice", hosts=two_hosts() + [two_hosts()[1]])
        self.refused("give its disk=", hosts=[f"{MANAGER},manager,cpu=2,memory=4G"])
        self.refused("expected manager, shared or one of",
                     hosts=[f"{MANAGER},manager,ram=4G"])

    def test_published_ports_off_the_manager_are_refused(self):
        # the bastion publishes 2222: on the VPS it would listen on its public address
        self.refused(rf"node bastion publishes ports and would be placed on {WORKER}, not the "
                     rf"manager {MANAGER}: .*map host-1 onto {MANAGER} \(--map "
                     rf"host-1={MANAGER}\)",
                     mapping=["host-1=" + WORKER, "host-2=" + MANAGER])

    def test_the_shared_mark_is_parsed_and_written_only_when_given(self):
        host = fit.parse_host(f"{WORKER},shared,endpoint={VPS_ENDPOINT},cpu=2,memory=4G,"
                              "disk=10G")
        self.assertEqual(host, {"name": WORKER, "docker_endpoint": VPS_ENDPOINT,
                                "manager": False, "shared": True,
                                "capacity": {"cpu": 2, "memory": "4G", "disk": "10G"}})
        self.assertTrue(fit.parse_host(f"{MANAGER},manager,shared,cpu=2,memory=4G,"
                                       "disk=20G")["shared"])
        self.assertNotIn("shared", fit.parse_host(two_hosts()[1]))
        # no fault needing an unshared host: a shared host takes any node
        result = self.fit(hosts=two_hosts(worker_shared=True))
        self.assertTrue(result.ok, result.report.problems)
        pg = yaml.safe_load((self.ldir / "playground.yaml").read_text())
        self.assertEqual([h.get("shared") for h in pg["hosts"]], [None, True])
        self.assertNotIn("shared", pg["hosts"][0])
        text = result.text()
        self.assertIn(f"  host {WORKER} (shared): {VPS_ENDPOINT}, capacity cpu 2", text)
        self.assertIn(f"  host {WORKER} (shared, {VPS_ENDPOINT}): nodes db\n", text)
        self.assertIn(f"  host {MANAGER} (manager): local engine", text)

    def needs_unshared_host(self, value=True):
        self.edit_yaml("faults/fixture-dropped-index/fault.yaml",
                       lambda d: d.update(needs_unshared_host=value))

    def test_a_node_needing_an_unshared_host_is_refused_on_a_shared_host(self):
        self.needs_unshared_host()
        self.refused(rf"playground duo: node db carries fault instance f2 "
                     rf"\(fixture-dropped-index\), which needs an unshared host, and would be "
                     rf"placed on {WORKER}, a shared host: a node that may exhaust its memory "
                     rf"never runs on a host shared with other applications \(master spec "
                     rf"13.3\); map host-2 onto a host that is not shared \({MANAGER}\) "
                     rf"\(--map host-2={MANAGER}\); nothing written",
                     hosts=two_hosts(worker_shared=True))
        # the mapping changed as the refusal says: it fits, db on the manager
        result = self.fit(hosts=two_hosts(worker_shared=True),
                          mapping=("host-1=" + MANAGER, "host-2=" + MANAGER))
        self.assertTrue(result.ok, result.report.problems)
        impl = localimpl.read_implementation(self.ldir)
        self.assertEqual(impl["nodes"]["db"]["host"], MANAGER)
        # on an unshared worker it fits where designed
        result = self.fit()
        self.assertTrue(result.ok, result.report.problems)

    def test_a_playground_whose_only_hosts_are_shared_is_refused(self):
        hosts = [f"{MANAGER},manager,shared,cpu=2,memory=4G,disk=20G",
                 two_hosts(worker_shared=True)[1]]
        self.needs_unshared_host()
        self.refused(rf"playground duo: its only hosts \({MANAGER}, {WORKER}\) are shared, "
                     r"and node db carries fault instance f2 \(fixture-dropped-index\), which "
                     r"needs an unshared host: .*declare a host that is not shared",
                     hosts=hosts)
        self.needs_unshared_host(False)                    # false reads as absent
        self.assertTrue(self.fit(hosts=hosts).ok)

    def test_a_hand_edited_shared_mark_is_refused(self):
        self.fit()
        def edit(pg):
            pg["hosts"][1]["shared"] = "yes"
        path = self.ldir / "playground.yaml"
        data = yaml.safe_load(path.read_text())
        edit(data)
        path.write_text(yaml.safe_dump(data, sort_keys=False))
        with self.assertRaisesRegex(model.GmError, f"host {WORKER}: shared is not true or "
                                                   "false"):
            fit.fit(self.scenario, "duo", docker=two_host_engine())

    def test_hosts_checked_against_the_swarm(self):
        self.refused(rf"host {WORKER} is not a node of the swarm \({MANAGER}\)",
                     engine=FakeDocker(name=MANAGER))
        workers = FakeDocker(name=MANAGER, nodes={MANAGER: ("Ready", "Active", ""),
                                                  WORKER: ("Ready", "Active", "")})
        self.refused(f"host {MANAGER} is flagged manager but is a worker", engine=workers)
        self.refused("cannot list the swarm's nodes", engine=two_host_engine(swarm=("active",
                                                                                     False)))

    def test_the_one_host_options_are_refused_with_several(self):
        self.refused("are the one-host form's: give each host's in its --host", cpu="2")
        self.fit()
        with self.assertRaisesRegex(model.GmError, "declares 2 hosts: --endpoint, --cpu"):
            fit.fit(self.scenario, "duo", docker=two_host_engine(), memory="8G")

    def test_several_designed_hosts_may_share_a_host_and_a_host_may_get_none(self):
        result = self.fit(mapping=("host-1=" + MANAGER, "host-2=" + MANAGER))
        self.assertTrue(result.ok, result.report.problems)
        self.assertIn(f"host {WORKER} ({VPS_ENDPOINT}): nodes none", result.report.lines)
        impl = localimpl.read_implementation(self.ldir)
        self.assertEqual({node["host"] for node in impl["nodes"].values()}, {MANAGER})


class TestOverlayRange(TwoHostScenario):
    """`fit --overlay-range`: the playground's range for its games' overlays
    (capture W3-b, item 1; D183)."""

    def declared(self):
        return localimpl.read_playground(self.ldir).get(localimpl.OVERLAY_RANGE)

    def test_absent_the_default_is_used_and_nothing_written(self):
        result = self.fit()
        self.assertIsNone(self.declared())
        self.assertIn("  overlay range: 10.20.0.0/16 (the default range; a game on several hosts "
                      "takes its overlay's /24 from it at deploy)\n", result.text())

    def test_the_option_writes_it_and_a_refit_without_it_keeps_it(self):
        result = self.fit(overlay_range="172.30.0.0/16")
        self.assertEqual(self.declared(), "172.30.0.0/16")
        self.assertIn("  overlay range: 172.30.0.0/16 (playground duo's overlay_range;",
                      result.text())
        fit.fit(self.scenario, "duo", docker=two_host_engine())
        self.assertEqual(self.declared(), "172.30.0.0/16")
        self.fit()                                          # --host and --map given again
        self.assertEqual(self.declared(), "172.30.0.0/16")
        fit.fit(self.scenario, "duo", docker=two_host_engine(), overlay_range="192.168.77.0/24")
        self.assertEqual(self.declared(), "192.168.77.0/24")

    def test_ranges_fit_refuses_writing_nothing(self):
        for given, pattern in (
                ("nonsense", "not an IPv4 CIDR range such as 10.20.0.0/16"),
                ("fd00:20::/48", "not IPv4"),
                ("10.0.0.0/7", r"wider than /8"),
                ("10.20.0.0/25", r"narrower than /24"),
                ("10.20.1.0/16", r"host bits set; the range is 10\.20\.0\.0/16"),
                ("11.0.0.0/16", r"outside the private ranges \(10\.0\.0\.0/8, 172\.16\.0\.0/12, "
                                r"192\.168\.0\.0/16\)"),
                ("172.32.0.0/16", "outside the private ranges"),
                ("192.169.0.0/16", "outside the private ranges")):
            with self.subTest(given=given):
                self.refused(rf"--overlay-range '{re.escape(given)}': {pattern}",
                             overlay_range=given)

    def test_the_widest_and_narrowest_are_accepted(self):
        self.fit(overlay_range="10.0.0.0/8")
        self.assertEqual(self.declared(), "10.0.0.0/8")
        fit.fit(self.scenario, "duo", docker=two_host_engine(), overlay_range="10.20.9.0/24")
        self.assertEqual(self.declared(), "10.20.9.0/24")

    def test_a_hand_edited_range_is_refused_on_a_refit(self):
        self.fit()
        pg = localimpl.read_playground(self.ldir)
        localimpl.write_playground(self.ldir, dict(pg, overlay_range="8.8.0.0/16"))
        with self.assertRaisesRegex(model.GmError, "playground.yaml's overlay_range "
                                                   "'8.8.0.0/16': outside the private ranges"):
            fit.fit(self.scenario, "duo", docker=two_host_engine())

    def test_the_cli_option(self):
        r = run_gmctl("fit", self.scenario, "--playground", "solo",
                      "--host", "gm-host,manager,cpu=2,memory=4G,disk=20G", "--map",
                      "host-1=gm-host", "--map", "host-2=gm-host", "--overlay-range",
                      "10.99.0.0/16")
        self.assertEqual(r.returncode, 0, r.stderr)
        pg = localimpl.read_playground(self.scenario / "local" / "solo")
        self.assertEqual(pg[localimpl.OVERLAY_RANGE], "10.99.0.0/16")
        r = run_gmctl("fit", self.scenario, "--playground", "solo", "--overlay-range",
                      "10.99.0.0/28")
        self.assertEqual(r.returncode, 1)
        self.assertIn("gmctl fit: --overlay-range '10.99.0.0/28': narrower than /24", r.stderr)


class TestOneHost(ScenarioCopyTest):

    def test_todays_form_places_every_node_on_the_engine(self):
        fit.fit(self.scenario, "laptop", docker=FakeDocker(name="laptop-host"), **SUFFICIENT)
        ldir = self.scenario / "local" / "laptop"
        impl = localimpl.read_implementation(ldir)
        self.assertEqual({node["host"] for node in impl["nodes"].values()}, {"laptop-host"})
        self.assertNotIn("hosts", localimpl.read_playground(ldir))      # never rewritten
        self.assertEqual(impl["snapshot_fit"], {"fits": True, "why": None})

    def test_a_list_of_one_must_name_the_engine(self):
        hosts = ["laptop-host,manager,cpu=2,memory=4G,disk=20G"]
        with self.assertRaisesRegex(model.GmError, "host laptop-host is declared, but the "
                                                   "engine local engine is gm-host"):
            fit.fit(self.scenario, "laptop", hosts=hosts)
        result = fit.fit(self.scenario, "laptop", hosts=hosts,
                         docker=FakeDocker(name="laptop-host"))
        self.assertTrue(result.ok)
        # one host: the mapping is implied, and --cpu updates it
        result = fit.fit(self.scenario, "laptop", disk="30G",
                         docker=FakeDocker(name="laptop-host"))
        pg = localimpl.read_playground(self.scenario / "local" / "laptop")
        self.assertEqual(pg["hosts"][0]["capacity"]["disk"], "30G")

    def test_a_shared_only_host_is_refused_for_a_node_needing_an_unshared_one(self):
        hosts = ["laptop-host,manager,shared,cpu=2,memory=4G,disk=20G"]
        self.edit_yaml("faults/fixture-dropped-index/fault.yaml",
                       lambda d: d.update(needs_unshared_host=True))
        with self.assertRaisesRegex(model.GmError, r"playground laptop: its only host "
                                                   r"\(laptop-host\) is shared, and node db "
                                                   r"carries fault instance f2"):
            fit.fit(self.scenario, "laptop", hosts=hosts, docker=FakeDocker(name="laptop-host"))
        self.assertFalse((self.scenario / "local" / "laptop").exists())
        result = fit.fit(self.scenario, "laptop", hosts=[hosts[0].replace(",shared", "")],
                         docker=FakeDocker(name="laptop-host"))
        self.assertTrue(result.ok, result.report.problems)

    def test_growth_counts_over_the_aging_and_the_game(self):
        sc = model.load_scenario(self.scenario)
        with mock.patch("tools.gm.fit.aging_seconds", return_value=8 * 3600):
            report = fit.capacity_check(sc, {"cpu": 2, "memory": "4G", "disk": "20G"},
                                        footprint())
        # 9M an hour over 8h of aging and 4h of game; the copies hold the aging's 72M
        self.assertIn("disk: reservations 2.25G + images 0B + growth 108M (12h) + headroom 2G "
                      "= 4.36G of 20G: ok", report.lines)
        self.assertEqual(report.lines[-1],
                         "snapshot: copies 2.32G (reservations 2.25G + growth 72M over 8h of "
                         "aging) after the game's 4.36G = 6.68G of 20G: fits")


class TestGmctlFit(ScenarioCopyTest):

    def test_cli_accepts(self):
        r = run_gmctl("fit", self.scenario, "--playground", "laptop",
                      "--cpu", "2", "--memory", "4G", "--disk", "20G")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("fits", r.stdout)
        self.assertRegex(r.stdout, r"fixture-audit-[a-z0-9]{6}")

    def test_cli_declares_hosts(self):
        r = run_gmctl("fit", self.scenario, "--playground", "solo",
                      "--host", "gm-host,manager,cpu=2,memory=4G,disk=20G", "--map",
                      "host-1=gm-host")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("  host gm-host (manager): local engine, capacity cpu 2, memory 4G, "
                      "disk 20G\n", r.stdout)
        r = run_gmctl("fit", self.scenario, "--playground", "solo",
                      "--host", "gm-host,manager,shared,cpu=2,memory=4G,disk=20G")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("  host gm-host (manager, shared): local engine", r.stdout)
        r = run_gmctl("fit", self.scenario, "--playground", "solo", "--host",
                      "gm-host,manager,cpu=2,memory=4G,disk=20G", "--cpu", "4")
        self.assertEqual(r.returncode, 1)
        self.assertIn("are the one-host form's", r.stderr)

    def test_cli_refuses_insufficient(self):
        r = run_gmctl("fit", self.scenario, "--playground", "small",
                      "--cpu", "0.5", "--memory", "4G", "--disk", "20G")
        self.assertEqual(r.returncode, 1)
        self.assertIn("does not fit", r.stdout + r.stderr)

    def test_cli_refuses_a_missing_image(self):
        self.fake_engine(missing=[POSTGRES])
        r = run_gmctl("fit", self.scenario, "--playground", "laptop",
                      "--cpu", "2", "--memory", "4G", "--disk", "20G")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(r.stderr.strip(),
                         f"gmctl fit: image(s) not on local engine: {POSTGRES} (build it: docker "
                         f"build {POSTGRES_BUILD}); then gmctl fit again; nothing "
                         "written")
        self.assertFalse((self.scenario / "local").exists())

    def test_cli_reports_an_unreachable_engine(self):
        self.fake_engine(unreachable=True)
        r = run_gmctl("fit", self.scenario, "--playground", "laptop", "--endpoint",
                      "ssh://gm@host", "--cpu", "2", "--memory", "4G", "--disk", "20G")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(r.stderr.strip(),
                         f"gmctl fit: the engine ssh://gm@host is not reachable: {UNREACHABLE}. "
                         "fit reads the images' sizes from the playground's engine: start it or "
                         "correct the endpoint (--endpoint), then gmctl fit again; nothing "
                         "written")

    def test_cli_lists_missing_items(self):
        self.edit_yaml("scenario.yaml", lambda d: (d.pop("flows"), d.pop("title")))
        r = run_gmctl("fit", self.scenario, "--playground", "laptop",
                      "--cpu", "2", "--memory", "4G", "--disk", "20G")
        self.assertEqual(r.returncode, 1)
        out = r.stdout + r.stderr
        self.assertIn("incomplete", out)
        self.assertIn("flows", out)
        self.assertIn("title", out)


class TestFitMounted(MountedCopyTest):
    """fit on fixture-mounted: the mounted configs' names bound the game id,
    and the parameter faults are applied (capture W1, items 4 and 8)."""

    def test_game_id_leaves_room_for_mounted_names(self):
        sc = model.load_scenario(self.scenario)
        # longest derived part: _bastion_doc-fixture-monitor (28 characters),
        # the brick page of fixture-monitor (v0.6 capture W2 item 1)
        self.assertEqual(localimpl.max_game_id_length(sc), 64 - 28)
        result = fit.fit(self.scenario, "laptop", **SUFFICIENT)
        self.assertLessEqual(len(result.game_id), 64 - 28)

    def test_a_parameter_fault_planting_nothing_is_refused(self):
        self.edit_yaml("faults/fixture-node-left-out/fault.yaml",
                       lambda d: d["injection"]["parameter_changes"].append(
                           dict(d["injection"]["parameter_changes"][0])))
        r = run_gmctl("fit", self.scenario, "--playground", "laptop",
                      "--cpu", "2", "--memory", "4G", "--disk", "20G")
        self.assertEqual(r.returncode, 1)
        self.assertIn("fault instance f2 (fixture-node-left-out): remove-entry node_health: "
                      "node_health has no entry app", r.stderr)
        self.assertFalse((self.scenario / "local" / "laptop" / "implementation.yaml").exists())


if __name__ == "__main__":
    unittest.main()


# --- v1.1 chunk 4: Fogbank Cloud's servers (master spec 6.5, 6.11; capture
# --- W2 §2) --------------------------------------------------------------------

class TestFitFogbank(FogbankCopyTest):

    def impl(self):
        return localimpl.read_implementation(self.ldir)

    def test_fits_with_derived_resources_and_the_provider_block(self):
        result = self.fit()
        self.assertTrue(result.ok, result.text())
        impl = self.impl()
        self.assertEqual(impl["nodes"]["db"]["resources"],
                         {"limits": {"cpu": 0.5, "memory": "1024M"},
                          "reservations": {"cpu": 0.25, "memory": "512M", "disk": "2.25G"}})
        self.assertEqual(impl["nodes"]["archive"]["resources"]["reservations"]["cpu"], 0.125)
        # the request limits are a top-level key (capture W2 §8.5)
        self.assertEqual(list(impl["provider"]), ["reservation_ratio", "servers"])
        self.assertEqual(impl["provider"]["reservation_ratio"], 0.5)
        self.assertIs(impl["request_limits"], False)
        self.assertIn("Request limits: off (--request-limits)", result.text())
        self.assertEqual(list(impl["provider"]["servers"]), ["db", "archive"])
        self.assertIn("Servers: limits their types', reservations 0.5 of them", result.text())

    def test_the_bastions_initial_state_config(self):
        self.fit()
        impl = self.impl()
        gid = impl["game_id"]
        configs = [c for c in impl["nodes"]["bastion"]["configs"]
                   if c["kind"] == "fogbank_state"]
        self.assertEqual(configs, [{"kind": "fogbank_state",
                                    "name": f"{gid}_bastion_fogbank_state",
                                    "file": "local/laptop/fogbank-state.json",
                                    "path": "/opt/gm/fogbank/initial-state.json",
                                    "uid": 0, "gid": 0, "mode": "0444"}])
        for node in ("db", "archive"):
            self.assertNotIn("fogbank_state", [c["kind"] for c in impl["nodes"][node]["configs"]])

    def test_the_reservation_ratio(self):
        result = self.fit(reservation_ratio="0.25")
        self.assertTrue(result.ok, result.text())
        impl = self.impl()
        self.assertEqual(impl["provider"]["reservation_ratio"], 0.25)
        self.assertEqual(impl["nodes"]["db"]["resources"]["reservations"]["memory"], "256M")
        self.assertEqual(impl["nodes"]["db"]["resources"]["limits"]["memory"], "1024M")
        # the commands after fit load the scenario at the recorded ratio (W2 §2)
        scenario = localimpl.load_game_scenario(self.scenario, self.ldir)
        self.assertEqual(scenario.node("db")["resources"]["reservations"]["cpu"], 0.125)
        self.fit(reservation_ratio=1)
        self.assertEqual(self.impl()["provider"]["reservation_ratio"], 1)

    def test_a_restart_keeps_the_ratio(self):
        from tools.gm import restart
        self.fit(reservation_ratio="0.25")
        old = self.impl()
        scenario = localimpl.load_game_scenario(self.scenario, self.ldir)
        new = restart.new_implementation(scenario, "laptop", old, "fixture-fogbank-zzzzzz", None)
        self.assertEqual(new["provider"], old["provider"])
        self.assertEqual(new["nodes"]["db"]["resources"], old["nodes"]["db"]["resources"])

    def test_a_ratio_out_of_range_is_refused_writing_nothing(self):
        for ratio in ("0", "-0.5", "1.5", "half", True):
            with self.assertRaisesRegex(model.GmError,
                                        "--reservation-ratio .*above 0 and at most 1"):
                self.fit(reservation_ratio=ratio)
        self.assertFalse(self.ldir.exists())

    def test_the_expected_fixes_are_checked(self):
        text = self.fit().text()
        self.assertIn("expected fix f2: archive at std.m on gm-host: cpu: reservations 0.6 + "
                      "headroom 0.2 = 0.8 of 2, limit 0.5: ok; memory:", text)
        self.assertIn("expected fix f2: archive at mem.s on gm-host:", text)

    def test_an_expected_type_that_does_not_fit_is_refused_naming_the_instance(self):
        self.edit_yaml("gm/answer-key.yaml", lambda d: next(
            e for e in d["instances"] if e["instance"] == "f2").update(
                expected_types=["std.m", "std.2xl"]))
        result = self.fit()
        self.assertFalse(result.ok)
        self.assertEqual(len(result.report.problems), 1)
        problem = result.report.problems[0]
        self.assertRegex(problem, r"^fault instance f2: expected type std\.2xl of server "
                                  r"archive does not fit on gm-host .*cpu: .*limit 4\b")
        self.assertIn("the fix would be unplayable", problem)
        self.assertIn("does not fit; nothing deployed", result.text())
        self.assertFalse((self.ldir / "implementation.yaml").exists())

    def test_the_rest_of_the_game_counts_beside_the_expected_type(self):
        # mem.xl at ratio 1: 2 CPUs reserved, which alone fit 2.5 CPUs with the
        # headroom (2.25); beside db (0.5) and the bastion (0.1) they do not
        self.edit_yaml("gm/answer-key.yaml", lambda d: next(
            e for e in d["instances"] if e["instance"] == "f2").update(
                expected_types=["mem.xl"]))
        result = self.fit(cpu="2.5", memory="8G", disk="20G", reservation_ratio=1)
        self.assertFalse(result.ok)
        self.assertEqual(len(result.report.problems), 1, result.report.problems)
        self.assertIn("fault instance f2: expected type mem.xl", result.report.problems[0])
        self.assertIn("cpu: reservations 2.6 + headroom 0.25 = 2.85 of 2.5",
                      result.report.problems[0])

    def test_the_cli_option(self):
        r = run_gmctl("fit", self.scenario, "--playground", "laptop", "--cpu", "2", "--memory",
                      "4G", "--disk", "20G", "--reservation-ratio", "0.25")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("reservations 0.25 of them", r.stdout)
        self.assertEqual(self.impl()["provider"]["reservation_ratio"], 0.25)
        r = run_gmctl("fit", self.scenario, "--playground", "laptop",
                      "--reservation-ratio", "2")
        self.assertEqual(r.returncode, 1)
        self.assertIn("--reservation-ratio 2: give a number above 0 and at most 1", r.stderr)

    def test_the_request_limits_both_ways(self):
        result = self.fit(request_limits="on")
        self.assertTrue(result.ok, result.text())
        self.assertIs(self.impl()["request_limits"], True)
        self.assertIn("Request limits: on (--request-limits)", result.text())
        self.assertTrue(localimpl.request_limits(self.impl()))
        self.fit(request_limits="off")
        self.assertIs(self.impl()["request_limits"], False)
        self.fit(request_limits="on")
        self.fit()                          # a new fit without the flag: off
        self.assertIs(self.impl()["request_limits"], False)

    def test_a_provider_block_without_the_key_reads_off(self):
        self.assertFalse(localimpl.request_limits({"provider": {"reservation_ratio": 0.5}}))
        # a game fitted by v1.1: the provider block's; the top-level key wins
        self.assertTrue(localimpl.request_limits({"provider": {"request_limits": True}}))
        self.assertFalse(localimpl.request_limits({"request_limits": False,
                                                   "provider": {"request_limits": True}}))
        self.assertFalse(localimpl.request_limits({}))
        self.assertFalse(localimpl.request_limits(None))

    def test_a_restart_keeps_the_request_limits(self):
        from tools.gm import restart
        self.fit(request_limits="on")
        old = self.impl()
        scenario = localimpl.load_game_scenario(self.scenario, self.ldir)
        new = restart.new_implementation(scenario, "laptop", old, "fixture-fogbank-zzzzzz", None)
        self.assertIs(new["request_limits"], True)

    def test_a_bad_request_limits_value_is_refused_writing_nothing(self):
        with self.assertRaisesRegex(model.GmError, "--request-limits yes: give on or off"):
            self.fit(request_limits="yes")
        self.assertFalse(self.ldir.exists())

    def test_the_request_limits_cli_option(self):
        r = run_gmctl("fit", self.scenario, "--playground", "laptop", "--cpu", "2", "--memory",
                      "4G", "--disk", "20G", "--request-limits", "on")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Request limits: on", r.stdout)
        self.assertIs(self.impl()["request_limits"], True)
        r = run_gmctl("fit", self.scenario, "--playground", "laptop", "--request-limits", "maybe")
        self.assertEqual(r.returncode, 2)


class TestFitWithoutServers(ScenarioCopyTest):

    def test_no_provider_block_and_no_state_config(self):
        result = fit.fit(self.scenario, "laptop", **SUFFICIENT)
        impl = localimpl.read_implementation(self.scenario / "local" / "laptop")
        self.assertNotIn("provider", impl)
        self.assertNotIn("Servers:", result.text())
        self.assertNotIn("expected fix", result.text())
        self.assertNotIn("fogbank_state", [c["kind"] for n in impl["nodes"].values()
                                           for c in n["configs"]])
        self.assertNotIn("Request limits", result.text())

    def test_the_request_limits_off_fit_as_before(self):
        fit.fit(self.scenario, "laptop", request_limits="off", **SUFFICIENT)
        impl = localimpl.read_implementation(self.scenario / "local" / "laptop")
        self.assertNotIn("provider", impl)
        self.assertNotIn("request_limits", impl)

    def test_the_request_limits_on_are_refused_writing_nothing(self):
        with self.assertRaisesRegex(model.GmError, "^--request-limits: this scenario has no "
                                                   "Fogbank servers and no control panel; "
                                                   "nothing written$"):
            fit.fit(self.scenario, "laptop", request_limits="on", **SUFFICIENT)
        self.assertFalse((self.scenario / "local").exists())
        r = run_gmctl("fit", self.scenario, "--playground", "laptop", "--cpu", "2", "--memory",
                      "4G", "--disk", "20G", "--request-limits", "on")
        self.assertEqual(r.returncode, 1)
        self.assertIn("--request-limits: this scenario has no Fogbank servers", r.stderr)
