"""A brick's versions, one file each (v1.4.1 capture W1 §3): the files and
their join to the brick's data, what proves a version, the recipe's shape,
the pin's exact release and its refusals, `gmctl engine list` and `show`."""

import copy
import datetime
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

from tools.gm import catalogue, engines, model
from tools.gm.base import GmError
from tools.tests import (ENGINE_FILES, FIXTURES, REPO_ROOT, engine_files_scenario, run_gmctl)

LIMIT = (" (its repository keeps a line's last releases only: when {} is no longer there, review "
         "the scenario for a release that is)")


class BrickCopyTest(unittest.TestCase):
    """Each test works on a fresh copy of fixture-engine-files' two bricks:
    postgres 0.10.0 (19 and 13 by release, 17 and 15 by addition, 16 stale,
    18 not proven; 13 to 19 and 15 to 17) and postgres-exporter 0.4.0."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="gmtest-engines."))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        shutil.copytree(ENGINE_FILES / "bricks", self.root / "bricks")
        self.brick_dir = self.root / "bricks" / "postgres"
        self.tool_dir = self.root / "bricks" / "postgres-exporter"

    def edit(self, path, change):
        data = yaml.safe_load(path.read_text())
        change(data)
        path.write_text(yaml.safe_dump(data, sort_keys=False))

    def edit_brick(self, change):
        self.edit(self.brick_dir / "brick.yaml", change)

    def edit_file(self, name, **keys):
        """Set, or drop with None, keys of `engines/<name>.yaml`."""
        def change(data):
            for key, value in keys.items():
                if value is None:
                    data.pop(key, None)
                else:
                    data[key] = value
        self.edit(self.brick_dir / "engines" / f"{name}.yaml", change)

    def missing(self, brick_dir=None):
        return model.check_brick_dir(brick_dir or self.brick_dir)

    def definition(self, brick="postgres", version="0.10.0"):
        found, problem, missing = model.find_definition("brick", brick, version, self.root,
                                                        self.root)
        self.assertIsNone(problem)
        return found, missing


class TestJoin(BrickCopyTest):

    def test_the_fixture_bricks_are_complete(self):
        self.assertEqual(self.missing(), [])
        self.assertEqual(self.missing(self.tool_dir), [])

    def test_the_joined_data_has_the_lists_shape(self):
        raw = yaml.safe_load((self.brick_dir / "brick.yaml").read_text())
        before = copy.deepcopy(raw)
        joined = engines.join_engine_files(raw, self.brick_dir)
        self.assertEqual(raw, before)
        self.assertEqual(list(engines.brick_engines(joined)), ["19", "18", "17", "16", "15", "13"])
        self.assertEqual([e["built"] for e in joined["engines"]], [True] + [False] * 5)
        self.assertEqual({e["engine"]: e["pair_with"] for e in joined["engines"] if e["pair_with"]},
                         {"15": ["17"], "13": ["19"]})
        self.assertEqual(set(joined) - set(raw), {"engines", "engine_files"})
        self.assertEqual(engines.default_engine(joined), "19")

    def test_the_current_version_comes_first(self):
        self.edit_file("19", status="supported")
        self.edit_file("17", status="current")
        self.edit_brick(lambda d: d["technology"].update(default_engine="17"))
        self.assertEqual(self.missing(), [])
        self.assertEqual(list(engines.brick_engines(engines.load_brick(self.brick_dir))),
                         ["17", "19", "18", "16", "15", "13"])

    def test_a_folder_without_a_version_is_no_folder(self):
        for path in (self.brick_dir / "engines").glob("*.yaml"):
            path.unlink()
        (self.brick_dir / "engines" / "Dockerfile.15").write_text("FROM scratch\n")
        data = yaml.safe_load((self.brick_dir / "brick.yaml").read_text())
        self.assertIs(engines.join_engine_files(data, self.brick_dir), data)

    def test_find_definition_gives_the_joined_data(self):
        found, missing = self.definition()
        self.assertEqual(missing, [])
        self.assertEqual((found.engine, found.engine_entry["minor"]), ("19", "19.0"))

    def test_a_file_that_cannot_be_read_is_a_missing_item(self):
        for text in ("engine: [", "upstream_eol: 2027-02-31\n", None):
            with self.subTest(text=text):
                path = self.brick_dir / "engines" / "15.yaml"
                path.write_bytes(b"\xff\xfe\xff" if text is None else text.encode())
                (self.brick_dir / "engines" / "15-17.yaml").unlink(missing_ok=True)
                missing = self.definition()[1]
                self.assertEqual(len(missing), 1, missing)
                self.assertTrue(missing[0].startswith(
                    "bricks/postgres/engines/15.yaml: cannot be read: "), missing[0])
                joined = engines.join_engine_files(
                    yaml.safe_load((self.brick_dir / "brick.yaml").read_text()), self.brick_dir)
                self.assertNotIn("15", engines.brick_engines(joined))
                with self.assertRaisesRegex(GmError, "engines/15.yaml: cannot be read"):
                    engines.load_brick(self.brick_dir)
                with self.assertRaisesRegex(GmError, "engines/15.yaml: cannot be read"):
                    catalogue.rows(self.root)

    def test_a_tool_needs_no_field_of_postgresql_and_no_end_of_life(self):
        found, missing = self.definition("postgres-exporter", "0.4.0")
        self.assertEqual(missing, [])
        entry = found.engine_entry
        self.assertEqual((found.engine, entry["minor"], entry["upstream_eol"]),
                         ("0.21", "0.21.1", None))
        for key in ("knobs", "settings_removed_after", "managed", "notes"):
            self.assertNotIn(key, entry)
        found.engine = "0.20"
        self.assertEqual(model.image_key(found),
                         "127.0.0.1:5000/dbagm/postgres-exporter:0.4.0-v0.20.1")


class TestForms(BrickCopyTest):

    def listed(self):
        """A copy of fixture-engines' brick, its engines in brick.yaml."""
        brick_dir = self.root / "listed" / "bricks" / "postgres"
        shutil.copytree(FIXTURES / "fixture-engines" / "bricks" / "postgres", brick_dir)
        return brick_dir

    def test_both_forms_are_refused(self):
        self.edit_brick(lambda d: d.update(engines=[]))
        for name in ("18", "17", "16", "15", "15-17"):
            (self.brick_dir / "engines" / f"{name}.yaml").unlink()
        text = ("bricks/postgres/brick.yaml: engines: this brick's versions are files "
                "(engines/13.yaml, engines/19.yaml): one form or the other (v1.4.1 master spec "
                "4.1)")
        self.assertIn(text, self.missing())
        with self.assertRaisesRegex(GmError, "one form or the other"):
            engines.load_brick(self.brick_dir)

    def test_the_loaders_own_key_is_refused(self):
        self.edit_brick(lambda d: d.update(engine_files={"pairs": []}))
        self.assertEqual(self.missing(), ["bricks/postgres/brick.yaml: engine_files: the loader's "
                                          "own key, never written"])

    def test_a_yml_is_refused_not_skipped(self):
        (self.brick_dir / "engines" / "14.yml").write_text("engine: '14'\n")
        self.assertEqual(self.missing(), ["bricks/postgres/engines/14.yml: a version's file ends "
                                          "in .yaml"])

    def test_a_list_in_brick_yaml_still_loads_and_counts_as_proven_by_release(self):
        data = engines.load_brick(FIXTURES / "fixture-engines" / "bricks" / "postgres")
        self.assertNotIn("engine_files", data)
        for entry in data["engines"]:
            self.assertEqual(engines.proof(data, entry), "release")

    def test_proven_and_reads_are_refused_in_the_list(self):
        brick_dir = self.listed()
        self.edit(brick_dir / "brick.yaml", lambda d: d["engines"][1].update(
            proven={"by": "release"}, reads={"postgresql": ">=13"}))
        self.assertEqual(self.missing(brick_dir), [
            f"bricks/postgres/brick.yaml: engines[13].{key}: only in a version's own file "
            "(engines/<engine>.yaml; v1.4.1 capture W1 §3.1)" for key in ("proven", "reads")])

    def test_what_only_postgresql_has_is_optional_in_the_list(self):
        brick_dir = self.listed()

        def bare(data):
            for entry in data["engines"]:
                for key in ("knobs", "settings_removed_after", "managed", "pair_with", "notes"):
                    entry.pop(key)
                entry["upstream_eol"] = None
        self.edit(brick_dir / "brick.yaml", bare)
        self.assertEqual(self.missing(brick_dir), [])


class TestVersionFile(BrickCopyTest):

    def assertProblems(self, *problems, name="15"):
        self.assertEqual(self.missing(),
                         [f"bricks/postgres/engines/{name}.yaml: {p}" for p in problems])

    def test_each_required_key(self):
        for key in ("minor", "status", "upstream_eol", "source", "image_suffix"):
            with self.subTest(key=key):
                shutil.copyfile(ENGINE_FILES / "bricks" / "postgres" / "engines" / "18.yaml",
                                self.brick_dir / "engines" / "18.yaml")
                self.edit_file("18", **{key: None})
                self.assertProblems(f"{key}: missing", name="18")

    def test_an_unknown_key_and_pair_with(self):
        self.edit_file("15", colour="blue", pair_with=["17"])
        self.assertProblems("colour: not a key of a version's file",
                            "pair_with: an upgrade image has its own file "
                            "(engines/<from>-<to>.yaml)")

    def test_an_unquoted_engine(self):
        self.edit_file("18", engine=18)
        self.assertProblems('engine: 18 is not a quoted dotted number ("18")', name="18")

    def test_the_name_is_the_engine(self):
        (self.brick_dir / "engines" / "18.yaml").rename(self.brick_dir / "engines" / "14.yaml")
        self.assertProblems("engine: 18 is not the file's name, 14", name="14")
        self.assertNotIn("18", engines.brick_engines(self.definition()[0].data))

    def test_a_name_that_is_neither(self):
        (self.brick_dir / "engines" / "18.yaml").rename(self.brick_dir / "engines" / "pg18.yaml")
        self.assertProblems("named neither <engine>.yaml, a version, nor <from>-<to>.yaml, an "
                            "upgrade image", name="pg18")

    def test_the_fields(self):
        self.edit_file("15", minor=15.2, status="old", upstream_eol="soon", image_suffix="pg13",
                       built="no", managed="no", knobs={"a": 1}, settings_removed_after="x",
                       notes="", reads={"postgresql": "13"}, build={"dockerfile": "Dockerfile.15"},
                       source={"kind": "apt", "packages": {"PAIR": "1", "PG_PACKAGE": 15}})
        at = "bricks/postgres/engines/15.yaml: "
        missing = self.missing()
        for text in (at + "status: old is not one of current, supported, legacy, retired",
                     at + "minor: 15.2 is not a quoted release of engine 15 (\"15.<n>\")",
                     at + "upstream_eol: 'soon' is not YYYY-MM-DD",
                     at + "image_suffix: pg13 is another engine's",
                     at + "built: not a boolean",
                     at + "managed: not a boolean",
                     at + "settings_removed_after: not a list of setting names",
                     at + "notes: not an anchor of docs/gm.md (\"#engine-15\")",
                     at + "source.kind: apt is not one of pgdg (additions.sources)",
                     at + "source.packages.PG_PACKAGE: 15 is not a quoted package version",
                     "bricks/postgres/Dockerfile.15: missing file (bricks/postgres/engines/"
                     "15.yaml: build.dockerfile)"):
            self.assertIn(text, missing)
        text = "\n".join(missing)
        for fragment in ("knobs: not a map of setting", "reads.postgresql: '13': '13' is not a "
                         "comparison", "source.packages.PAIR: PAIR, PAIR_SOURCE and PAIR_*"):
            self.assertIn(at + fragment, text)

    def test_a_source_kind_is_any_lowercase_name_without_a_recipe(self):
        self.edit_brick(lambda d: d.pop("additions"))
        self.edit_file("15", source={"kind": "my-mirror", "packages": {}})
        self.assertEqual(self.missing(), [])
        self.edit_file("15", source={"kind": "My mirror", "packages": {}})
        self.assertProblems("source.kind: 'My mirror' is not a lowercase name (pgdg)")

    def test_an_id_of_another_line(self):
        self.edit_brick(lambda d: d["additions"].update(line=2))
        self.assertIn("bricks/postgres/engines/15.yaml: engine: 15 is not made of 2 number(s) "
                      "(additions.line)", self.missing())

    def test_one_current_version_the_default(self):
        self.edit_file("17", status="current")
        self.assertEqual(self.missing(), [
            "bricks/postgres/brick.yaml: engines: 2 entries of status current; exactly one, the "
            "default engine (master spec 5.2)"])

    def test_proven(self):
        good = {"by": "addition", "brick": "0.10.0", "date": datetime.date(2027, 1, 12),
                "passed": 3, "not_applicable": []}
        cases = [({"by": "me"}, "proven.by: me is not one of addition, release"),
                 ({"brick": 0.1}, "proven.brick: 0.1 is not a quoted brick version (\"0.10.0\")"),
                 ({"date": "today"}, "proven.date: 'today' is not YYYY-MM-DD"),
                 ({"passed": 0}, "proven.passed: 0 is not a count of 1 or more"),
                 ({"passed": None}, "proven.passed: missing"),
                 ({"not_applicable": None}, "proven.not_applicable: missing"),
                 ({"not_applicable": "all"},
                  "proven.not_applicable: not a list of texts; may be []"),
                 ({"note": "x"}, "proven.note: not a key of proven")]
        for change, problem in cases:
            with self.subTest(change=change):
                proven = {k: v for k, v in {**good, **change}.items() if v is not None}
                self.edit_file("15", proven=proven)
                self.assertProblems(problem)
        self.edit_file("15", proven="yes")
        self.assertProblems("proven: not {by, brick, date, passed, not_applicable} (absent until "
                            "tested)")

    def test_an_unproven_version_is_no_fault_of_the_brick(self):
        self.edit_file("15", proven=None)
        self.edit_file("15-17", proven=None)
        self.assertEqual(self.missing(), [])


class TestPairFile(BrickCopyTest):

    def assertProblems(self, *problems, name="15-17"):
        self.assertEqual(self.missing(),
                         [f"bricks/postgres/engines/{name}.yaml: {p}" for p in problems])

    def test_its_keys(self):
        self.edit_file("15-17", status="supported", to=None)
        self.assertProblems("status: not a key of an upgrade image's file", "to: missing")
        self.edit_file("15-17", status=None, to={"engine": "17", "release": 17.12})
        self.assertProblems('to: not {engine: "15", release: "15.20"}, both quoted')

    def test_from_is_lower_than_to(self):
        self.edit_file("15-17", **{"from": {"engine": "17", "release": "17.12"},
                                   "to": {"engine": "15", "release": "15.20"}})
        (self.brick_dir / "engines" / "15-17.yaml").rename(
            self.brick_dir / "engines" / "17-15.yaml")
        self.assertProblems("from: 17 is not lower than 15", name="17-15")

    def test_both_have_a_file_and_the_name_matches(self):
        self.edit_file("15-17", to={"engine": "14", "release": "14.3"})
        self.assertProblems("to: 14 has no file (engines/14.yaml)",
                            "from and to: 15-14 is not the file's name, 15-17",
                            "from: 15 is not lower than 14")

    def test_a_pair_whose_releases_moved_is_no_fault_of_the_brick(self):
        self.edit_file("15", minor="15.21")
        self.assertEqual(self.missing(), [])

    def test_its_volume_needs_a_pair_path(self):
        self.edit_brick(lambda d: d["volumes"][0].pop("pair_path"))
        self.assertEqual(self.missing(), [
            "bricks/postgres/brick.yaml: volumes[pgdata].pair_path: missing (the path holds "
            "{engine} and an engine has a pair_with: where a pair node mounts the volume; capture "
            "W3 §14.2)"])
        for name in ("13-19", "15-17"):
            (self.brick_dir / "engines" / f"{name}.yaml").unlink()
        self.assertEqual(self.missing(), [])

    def test_the_images_tag_names_both_releases(self):
        found = self.definition()[0]
        for engine, pair, tag in (("15", "17", "0.10.0-pg15.20-17.12"),
                                  ("13", "19", "0.10.0-pg13-19")):
            engines.choose_version(found, engine, pair)
            self.assertEqual(engines.image_tag(engines.image_key(found)), tag)
        found.data["engines"][0]["image_suffix"] = "latest"
        self.assertEqual(engines.image_tag(engines.image_key(found)), "0.10.0-pg13-19")
        found.data["engines"][0]["image_suffix"] = "v19.1"
        self.assertEqual(engines.image_tag(engines.image_key(found)), "0.10.0-pg13-19.1")


class TestProof(BrickCopyTest):

    def test_the_four_states(self):
        data = engines.load_brick(self.brick_dir)
        states = {eid: engines.proof(data, e) for eid, e in engines.brick_engines(data).items()}
        self.assertEqual(states, {"19": "release", "18": "absent", "17": "addition",
                                  "16": "stale", "15": "addition", "13": "release"})
        self.assertEqual(engines.proof(data, engines.pair_record(data, "15", "17")), "addition")
        self.assertIsNone(engines.pair_record(data, "15", "19"))

    def test_by_release_holds_whatever_the_brick(self):
        self.edit_brick(lambda d: d.update(version="0.11.0"))
        data = engines.load_brick(self.brick_dir)
        entries = engines.brick_engines(data)
        self.assertEqual([engines.proof(data, entries[e]) for e in ("19", "17")],
                         ["release", "stale"])


class TestRecipe(BrickCopyTest):

    def additions(self, block=None, **keys):
        """The problems of the brick with `block`, or its own recipe with
        `keys` set, or dropped with None; the block's prefix cut."""
        recipe = yaml.safe_load((ENGINE_FILES / "bricks" / "postgres" / "brick.yaml")
                                .read_text())["additions"]
        block = {k: v for k, v in {**recipe, **keys}.items() if v is not None} \
            if block is None else block
        self.edit_brick(lambda d: d.update(additions=block))
        at = "bricks/postgres/brick.yaml: additions"
        return [m.removeprefix(at) for m in self.missing() if m.startswith(at)]

    def test_the_two_reasons(self):
        for form in ("none", "not_yet"):
            self.assertEqual(self.additions({form: "one binary for every version"}), [])
            data = engines.load_brick(self.brick_dir)
            self.assertIsNone(engines.recipe(data))
            self.assertEqual(engines.no_recipe(data), (form, "one binary for every version"))
            self.assertEqual(self.additions({form: " "}), [f".{form}: an empty reason: say why no "
                                                           "version may be added"])

    def test_exactly_one_form(self):
        for block in ({"none": "a", "not_yet": "b"}, {"none": "a", "line": 1}, {}, "no", []):
            with self.subTest(block=block):
                self.assertEqual(self.additions(block),
                                 [": a recipe, none or not_yet: exactly one"])

    def test_the_block_is_optional(self):
        self.edit_brick(lambda d: d.pop("additions"))
        self.assertEqual(self.missing(), [])
        data = engines.load_brick(self.brick_dir)
        self.assertEqual((engines.recipe(data), engines.no_recipe(data)), (None, None))

    def test_a_recipe_needs_files(self):
        shutil.rmtree(self.brick_dir / "engines")
        self.edit_brick(lambda d: d.update(technology={"name": "postgresql", "version": "19"}))
        self.assertEqual(self.missing(), [
            "bricks/postgres/brick.yaml: additions: a recipe needs the brick's versions as files "
            "(engines/<engine>.yaml)"])

    def test_its_keys(self):
        self.assertEqual(self.additions(), [])
        for key in ("engines", "line", "sources", "image_suffix", "test"):
            with self.subTest(key=key):
                self.assertEqual(self.additions(**{key: None}), [f".{key}: missing"])
        self.assertEqual(self.additions(colour="blue"), [".colour: not a key of a recipe"])
        self.assertEqual(self.additions(eol=None, inspect=None), [])
        self.assertEqual(self.additions(note="What a user should know.", reads={
            "postgresql": [{"engines": ">=5.0", "range": ">=14"}, {"range": ">=11"}],
            "other": ">=1", "listed": ["1", "2"]}), [])

    def test_what_an_added_version_reads(self):
        steps = {"reads": {"postgresql": [{"engines": ">=5.0", "range": ">=14"},
                                          {"engines": ">=4.0", "range": ">=11"}],
                           "other": ["1", "2"]}}
        for engine, reads in (("5.1", {"postgresql": ">=14", "other": ["1", "2"]}),
                              ("4.2", {"postgresql": ">=11", "other": ["1", "2"]}),
                              ("3.9", {"other": ["1", "2"]})):
            self.assertEqual(engines.recipe_reads(steps, engine), reads)
        self.assertEqual(engines.recipe_reads({}, "5.1"), {})

    def test_an_argument_never_takes_a_name_a_test_reads(self):
        """Whatever `show` prints, and the kit's and the shell's own (capture
        W1 §3.5): a test evaluates show's lines."""
        found = self.definition()[0]
        engines.choose_version(found, "13", "19")
        shown = {line.split("=", 1)[0] for line in engines.show_text(found).splitlines()}
        shown -= set(found.engine_entry["source"]["packages"])
        self.assertIn("KNOB_PASSWORD_ENCRYPTION_DEFAULT", shown)
        for name in sorted(shown | {"PATH", "READS_POSTGRESQL", "KIT_ENGINE", "GMTEST_IMAGE"}):
            with self.subTest(name=name):
                self.assertTrue([p for p in self.additions(packages={name: {"name": "x"}})
                                 if p.startswith(f".packages.{name}: ")])
        self.edit_brick(lambda d: d.pop("additions"))
        self.edit_file("15", source={"kind": "pgdg", "packages": {"IMAGE": "x"}})
        self.assertEqual(len(self.missing()), 1)
        self.assertIn("engines/15.yaml: source.packages.IMAGE: a name the brick's test reads",
                      self.missing()[0])

    def test_its_values(self):
        github = {"gh": {"type": "github", "repo": "owner/name"}}
        cases = [
            ({"engines": "13"}, ".engines: '13': '13' is not a comparison"),
            ({"line": "1"}, ".line: '1' is not a count of numbers"),
            ({"release": "OTHER"}, ".release: 'OTHER' is not an argument of packages"),
            ({"image_suffix": "pg15"}, ".image_suffix: 'pg15' is not an image suffix holding"),
            ({"eol": 3}, ".eol: not a product's name"),
            ({"inspect": "docs/gm.md"}, ".inspect: 'docs/gm.md' is not an executable file"),
            ({"inspect": "../../x"}, ".inspect: '../../x' is not an executable file"),
            ({"test": {"script": "tests/none.sh", "needs": []}},
             ".test.script: 'tests/none.sh' is not a file of the brick"),
            ({"test": {"script": "tests/run-stack-test.sh"}}, ".test: not {script, needs}"),
            ({"sources": {}}, ".sources: not a map of name"),
            ({"sources": {"pgdg": {"type": "ftp"}}}, ".sources.pgdg.type: ftp is not one of apt, "
             "github"),
            ({"sources": {"pgdg": {"type": "apt", "url": "u", "suite": "{release}"}}},
             ".sources.pgdg.component: missing"),
            ({"sources": {"pgdg": {"type": "apt", "url": "u", "suite": "{release}"}}},
             ".sources.pgdg.suite: {release}: no token but {engine} may stand here"),
            ({"packages": {"ENGINE": {"name": "x"}}}, ".packages.ENGINE: reserved for the build"),
            ({"packages": {"PG_PACKAGE": {"take": "version"}}}, ".packages.PG_PACKAGE.name: "
             "missing"),
            ({"packages": {"PG_PACKAGE": [{"name": "x", "engines": "17"}]}},
             ".packages.PG_PACKAGE[0].engines: '17': '17' is not a comparison"),
            ({"packages": {"PG_PACKAGE": {"name": "x", "version": 4.0}}},
             ".packages.PG_PACKAGE.version: 4.0 is not a quoted text"),
            ({"sources": github, "packages": {"PG_PACKAGE": {"take": "sha256"}}},
             ".packages.PG_PACKAGE.asset: missing (take: sha256)"),
            ({"sources": github, "packages": {"PG_PACKAGE": {"take": "all"}}},
             ".packages.PG_PACKAGE.take: all is not one of version, sha256"),
            ({"reads": {}}, ".reads: not a map of product -> its versions"),
            ({"reads": {"postgresql": "13"}}, ".reads.postgresql: '13': '13' is not a comparison"),
            ({"reads": {"postgresql": []}}, ".reads.postgresql: an empty list"),
            ({"reads": {"postgresql": [{"engines": ">=5.0"}]}},
             ".reads.postgresql[0].range: missing"),
            ({"reads": {"postgresql": [{"range": ">=13", "engines": "5"}]}},
             ".reads.postgresql[0].engines: '5': '5' is not a comparison"),
            ({"reads": {"postgresql": [{"range": ">=13", "version": "5"}]}},
             ".reads.postgresql[0].version: not one of range, engines"),
            ({"note": ""}, ".note: not one sentence, on one line"),
            ({"note": "one\ntwo"}, ".note: not one sentence, on one line"),
            ({"sources": {"gh": {"type": "github", "repo": "name"}},
              "packages": {"PG_PACKAGE": {"take": "version"}}},
             ".sources.gh.repo: name is not <owner>/<name>"),
        ]
        for keys, problem in cases:
            with self.subTest(keys=keys):
                found = self.additions(**keys)
                self.assertTrue([f for f in found if f.startswith(problem)], found)


class PinTest(BrickCopyTest):

    def pin(self, brick="postgres", version="0.10.0", **ref):
        """`(definition, the pin's refusals)`, `nodes[db].brick` cut from each."""
        found, missing = self.definition(brick, version)
        self.assertEqual(missing, [])
        out = []
        engines._check_engine_pin({"id": brick, "version": version, **ref}, found, "nodes[db]",
                                  out)
        at = "scenario.yaml: nodes[db].brick"
        for text in out:
            self.assertTrue(text.startswith(at), text)
        return found, [text.removeprefix(at) for text in out]

    def assertPinned(self, *refusals, **ref):
        found, out = self.pin(**ref)
        self.assertEqual(out, list(refusals))
        return found


class TestProvenPins(PinTest):
    """Master spec 4.4's table, one test a row."""

    def test_absent_is_refused(self):
        self.assertPinned(".engine: 18 is not proven on brick postgres 0.10.0: it is being added, "
                          "or its test failed; gmctl engine add postgres 18",
                          engine="18", release="18.6")

    def test_by_addition_on_this_brick_is_accepted_with_its_release(self):
        self.assertEqual(self.assertPinned(engine="17", release="17.12").engine, "17")

    def test_by_addition_on_an_older_brick_is_refused(self):
        self.assertPinned(".engine: 16 was proven on brick postgres 0.9.0, and the brick is now "
                          "0.10.0; gmctl engine test postgres 16", engine="16", release="16.16")

    def test_by_release_is_accepted(self):
        self.assertEqual(self.assertPinned().engine, "19")
        self.assertEqual(self.assertPinned(engine="13").engine, "13")
        self.assertEqual(self.assertPinned(engine="13", release="13.23").engine, "13")


class TestReleasePins(PinTest):
    """Master spec 4.5 and capture W1 §3.6's refusals, each on its text."""

    def test_the_release_is_required_by_addition(self):
        self.assertPinned(".release: missing: engine 17 is proven by addition only, so the "
                          "scenario names its exact release (\"17.12\" here)", engine="17")

    def test_another_release_not_proven_by_a_release(self):
        self.assertPinned(".release: 15.19, but brick postgres 0.10.0 has 15.20; gmctl engine add "
                          "postgres 15 --release 15.19 replaces it once its test passes"
                          + LIMIT.format("15.19"), engine="15", release="15.19")

    def test_another_release_comes_before_an_older_proof(self):
        found = self.pin(engine="16", release="16.15")[1]
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0].startswith(".release: 16.15, but brick postgres 0.10.0 has"))

    def test_another_release_proven_by_a_release(self):
        text = (".release: 19.1, but brick postgres 0.10.0 has 19.0, proven by a release of the "
                "game: review the scenario for 19.0, then name it")
        self.assertPinned(text, engine="19", release="19.1")
        self.assertPinned(text, release="19.1")                  # the default engine's

    def test_a_missing_version_in_the_recipes_range(self):
        text = (".engine: 14 is not an engine of brick postgres 0.10.0 (19, 18, 17, 16, 15, 13); "
                "add it: gmctl engine add postgres 14")
        self.assertPinned(text, engine="14")
        self.assertPinned(f"{text} --release 14.22{LIMIT.format('14.22')}", engine="14",
                          release="14.22")

    def test_a_missing_version_outside_the_range(self):
        self.assertPinned(".engine: 12 is not an engine of brick postgres 0.10.0 (19, 18, 17, 16, "
                          "15, 13), and its recipe adds >=13,<=19 only", engine="12",
                          release="12.1")

    def test_a_missing_version_with_a_stated_reason(self):
        head = (".engine: 14 is not an engine of brick postgres 0.10.0 (19, 18, 17, 16, 15, 13), "
                "and no version may be added")
        self.edit_brick(lambda d: d.update(additions={"none": "a reason"}))
        self.assertPinned(f"{head}: a reason", engine="14")
        self.edit_brick(lambda d: d.update(additions={"not_yet": "a reason"}))
        self.assertPinned(f"{head} yet: a reason", engine="14")

    def test_a_stated_reason_on_a_brick_without_versions(self):
        shutil.copytree(REPO_ROOT / "bricks" / "pgbouncer", self.root / "bricks" / "pgbouncer")
        data = yaml.safe_load((self.root / "bricks" / "pgbouncer" / "brick.yaml").read_text())
        self.edit(self.root / "bricks" / "pgbouncer" / "brick.yaml",
                  lambda d: d.update(additions={"none": "a reason"}))
        version, engine = data["version"], data["technology"]["version"]
        self.assertPinned(f".engine: 0.9 is not an engine of brick pgbouncer {version} ({engine}), "
                          "and no version may be added: a reason", brick="pgbouncer",
                          version=version, engine="0.9")

    def test_a_missing_version_of_a_brick_that_says_nothing(self):
        self.edit_brick(lambda d: d.pop("additions"))
        self.assertPinned(".engine: 14 is not an engine of brick postgres 0.10.0 (19, 18, 17, 16, "
                          "15, 13)", engine="14", release="14.22")

    def test_a_release_on_a_brick_without_versions(self):
        shutil.copytree(REPO_ROOT / "bricks" / "pgbouncer", self.root / "bricks" / "pgbouncer")
        version = yaml.safe_load((self.root / "bricks" / "pgbouncer" / "brick.yaml")
                                 .read_text())["version"]
        self.assertPinned(f".release: 0.1.3, but brick pgbouncer {version} declares no engines: "
                          "its version is its release", brick="pgbouncer", version=version,
                          release="0.1.3")

    def test_retired(self):
        self.edit_file("13", status="retired")
        self.assertPinned(".engine: 13 is retired in brick postgres 0.10.0: refused in a new "
                          "scenario (master spec 5.2)", engine="13", release="13.1")

    def test_an_unquoted_release(self):
        self.assertPinned(".release: 15.2 is not a quoted release (\"15.20\")", engine="15",
                          release=15.20)

    def test_the_limit_is_an_apt_repositorys(self):
        self.assertPinned(".release: 0.20.0, but brick postgres-exporter 0.4.0 has 0.20.1; gmctl "
                          "engine add postgres-exporter 0.20 --release 0.20.0 replaces it once its "
                          "test passes", brick="postgres-exporter", version="0.4.0",
                          engine="0.20", release="0.20.0")


class TestPairPins(PinTest):

    ADD = "gmctl engine add postgres 15 --upgrade-to 17"
    PIN = {"engine": "15", "release": "15.20", "pair": "17", "pair_release": "17.12"}

    def test_a_proven_upgrade(self):
        found = self.assertPinned(**self.PIN)
        self.assertEqual((found.engine, found.pair), ("15", "17"))
        self.assertEqual(engines.brick_pin(found), {
            "id": "postgres", "version": "0.10.0", "engine": "15", "release": "15.20",
            "pair": "17", "pair_release": "17.12"})
        self.assertEqual(self.assertPinned(engine="13", pair="19").pair, "19")

    def test_the_second_version_gets_the_same_checks(self):
        cases = [
            ({"pair_release": "17.11"}, ".pair_release: 17.11, but brick postgres 0.10.0 has "
             "17.12; gmctl engine add postgres 17 --release 17.11 replaces it once its test passes"
             + LIMIT.format("17.11")),
            ({"pair": "18", "pair_release": "18.6"}, ".pair: 18 is not proven on brick postgres "
             "0.10.0: it is being added, or its test failed; gmctl engine add postgres 18"),
            ({"pair": "16", "pair_release": "16.16"}, ".pair: 16 was proven on brick postgres "
             "0.9.0, and the brick is now 0.10.0; gmctl engine test postgres 16"),
            ({"pair": "20", "pair_release": "20.1"}, ".pair: 20 is not an engine of brick postgres "
             "0.10.0 (19, 18, 17, 16, 15, 13), and its recipe adds >=13,<=19 only")]
        for change, text in cases:
            with self.subTest(change=change):
                self.assertIsNone(self.assertPinned(text, **{**self.PIN, **change}).pair)

    def test_each_version_names_its_release(self):
        self.assertPinned(
            ".release: missing: engine 15 is proven by addition only, so the scenario names its "
            "exact release (\"15.20\" here)",
            ".pair_release: missing: engine 17 is proven by addition only, so the scenario names "
            "its exact release (\"17.12\" here)", engine="15", pair="17")

    def test_a_pair_release_without_a_pair(self):
        self.assertPinned(".pair_release: 17.12, but the pin names no pair", engine="13",
                          pair_release="17.12")

    def test_no_image(self):
        self.assertPinned(".pair: no upgrade image from 15 to 19 in brick postgres 0.10.0; gmctl "
                          "engine add postgres 15 --upgrade-to 19", engine="15", release="15.20",
                          pair="19")

    def test_a_release_moved(self):
        self.edit_file("15", minor="15.21")
        self.assertPinned(".pair: the upgrade image from 15 to 17 was proven at 15.20 and 17.12, "
                          f"and the brick has 15.21 and 17.12; {self.ADD}",
                          **{**self.PIN, "release": "15.21"})

    def test_not_proven(self):
        self.edit_file("15-17", proven=None)
        self.assertPinned(f".pair: the upgrade image from 15 to 17 is not proven; {self.ADD}",
                          **self.PIN)

    def test_proven_on_an_older_brick(self):
        self.edit(self.brick_dir / "engines" / "15-17.yaml",
                  lambda d: d["proven"].update(brick="0.9.0"))
        self.assertPinned(".pair: the upgrade image from 15 to 17 was proven on brick postgres "
                          f"0.9.0, and the brick is now 0.10.0; {self.ADD}", **self.PIN)


class TestScenarios(BrickCopyTest):
    """Whole scenarios on a brick with files."""

    def load(self, **pin):
        folder = Path(tempfile.mkdtemp(dir=self.root))
        return model.load_scenario(engine_files_scenario(folder, **pin))

    def test_a_scenario_loads_on_an_added_version(self):
        scenario = self.load(engine="15", release="15.20")
        self.assertEqual(scenario.bricks["db"].engine, "15")
        self.assertIn("/var/lib/postgresql/15/data",
                      [v["path"] for v in scenario.bricks["db"].data["volumes"]])

    def test_a_scenario_on_an_unproven_version_is_refused_for_that_alone(self):
        with self.assertRaises(model.IncompleteScenario) as caught:
            self.load(engine="18", release="18.6")
        self.assertEqual(caught.exception.missing, [
            "scenario.yaml: nodes[db].brick.engine: 18 is not proven on brick postgres 0.10.0: it "
            "is being added, or its test failed; gmctl engine add postgres 18"])

    def test_an_unreadable_version_refuses_the_scenario_and_raises_nothing_else(self):
        scenario = engine_files_scenario(self.root)
        (scenario / "bricks" / "postgres" / "engines" / "18.yaml").write_text("engine: [")
        with self.assertRaises(model.IncompleteScenario) as caught:
            model.load_scenario(scenario)
        self.assertEqual(len(caught.exception.missing), 1)
        self.assertIn("bricks/postgres/engines/18.yaml: cannot be read",
                      caught.exception.missing[0])

    def test_adding_a_version_makes_no_overview_stale(self):
        """On a catalog whose postgres has files: the clinic, whose overview
        reads that brick, loads before and after a version is added."""
        root = self.root / "catalog"
        root.mkdir()
        for name in ("faults", "domains", "purposes"):
            (root / name).symlink_to(REPO_ROOT / name)
        (root / "bricks").mkdir()
        for path in (REPO_ROOT / "bricks").iterdir():
            if path.name != "postgres":
                (root / "bricks" / path.name).symlink_to(path)
        brick = root / "bricks" / "postgres"
        shutil.copytree(REPO_ROOT / "bricks" / "postgres", brick)
        data = yaml.safe_load((brick / "brick.yaml").read_text())
        for entry in data.pop("engines", []):               # a list until the brick is converted
            proven = {"by": "release", "brick": data["version"], "date": datetime.date.today()}
            engines.write_version_file(brick, {**entry, "proven": proven})
        (brick / "brick.yaml").write_text(yaml.safe_dump(data, sort_keys=False))
        scenario = self.root / "aldermoor-centre"
        shutil.copytree(REPO_ROOT / "scenarios" / "aldermoor-centre", scenario)
        label = "catalog/bricks/postgres/brick.yaml"
        self.edit(scenario / "gm" / "network-overview.yaml", lambda d: d["generated_from"].update(
            {label: model.file_digest(brick / "brick.yaml")}))
        model.load_scenario(scenario, root)
        spec = yaml.safe_load((scenario / "scenario.yaml").read_text())
        before = model.overview_inputs(spec, scenario, root)
        self.assertIn(label, before)

        added = {**engines.load_brick(brick)["engines"][0], "engine": "99", "minor": "99.1",
                 "status": "supported", "image_suffix": "pg99.1", "built": False}
        added.pop("proven")
        engines.write_version_file(brick, added)
        self.assertIn("99", engines.brick_engines(engines.load_brick(brick)))
        self.assertEqual(model.overview_inputs(spec, scenario, root), before)
        model.load_scenario(scenario, root)


class TestWriting(BrickCopyTest):

    def test_a_version_goes_out_and_comes_back(self):
        joined = engines.load_brick(self.brick_dir)
        entry = engines.brick_engines(joined)["15"]
        path = self.brick_dir / "engines" / "15.yaml"
        before = yaml.safe_load(path.read_text())
        self.assertEqual(engines.write_version_file(self.brick_dir, dict(reversed(entry.items()))),
                         path)
        text = path.read_text()
        self.assertEqual(yaml.safe_load(text), before)
        self.assertTrue(text.startswith("# Written by gmctl engine.\nengine: '15'\nminor: '15.20'\n"
                                        "status: supported\n"), text)
        self.assertEqual(engines.load_brick(self.brick_dir), joined)
        self.assertEqual(self.missing(), [])

    def test_a_first_version_and_a_pair(self):
        shutil.rmtree(self.brick_dir / "engines")
        source = engines.load_brick(ENGINE_FILES / "bricks" / "postgres")
        for entry in source["engines"]:
            engines.write_version_file(self.brick_dir, entry)
        for record in source["engine_files"]["pairs"]:
            engines.write_pair_file(self.brick_dir, record)
        self.assertEqual(engines.load_brick(self.brick_dir), source)
        self.assertEqual(sorted(p.name for p in (self.brick_dir / "engines").iterdir()),
                         ["13-19.yaml", "13.yaml", "15-17.yaml", "15.yaml", "16.yaml", "17.yaml",
                          "18.yaml", "19.yaml"])

    def test_what_the_loader_refuses_is_not_written(self):
        path = self.brick_dir / "engines" / "15.yaml"
        before = path.read_text()
        entry = {**yaml.safe_load(before), "minor": "16.1"}
        with self.assertRaisesRegex(GmError, "engines/15.yaml: minor: '16.1' is not a quoted"):
            engines.write_version_file(self.brick_dir, entry)
        self.assertEqual(path.read_text(), before)
        with self.assertRaisesRegex(GmError, "engines/15-20.yaml: to: 20 has no file"):
            engines.write_pair_file(self.brick_dir, {
                "from": {"engine": "15", "release": "15.20"},
                "to": {"engine": "20", "release": "20.1"}})
        self.assertFalse((self.brick_dir / "engines" / "15-20.yaml").exists())


    def test_a_file_is_put_back_byte_for_byte_or_removed(self):
        path = self.brick_dir / "engines" / "15.yaml"
        before = b"# by hand \xe2\x80\x94\r\n" + path.read_bytes()
        path.write_bytes(before)
        entry = engines.brick_engines(engines.load_brick(self.brick_dir))["15"]
        engines.write_version_file(self.brick_dir, entry)
        self.assertNotEqual(path.read_bytes(), before)
        self.assertEqual(engines.restore_engine_file(self.brick_dir, "15", before), path)
        self.assertEqual(path.read_bytes(), before)
        for name in ("15-17", "15", "15"):              # none there: nothing to do
            engines.remove_engine_file(self.brick_dir, name)
        self.assertEqual(sorted(p.name for p in path.parent.iterdir()),
                         ["13-19.yaml", "13.yaml", "16.yaml", "17.yaml", "18.yaml", "19.yaml"])


class TestFindBrick(BrickCopyTest):

    def test_by_its_id_alone(self):
        found, missing = model.find_brick("postgres", self.root)
        self.assertEqual((found.version, found.engine, missing), ("0.10.0", "19", []))
        self.edit_file("15", colour="blue")
        self.assertEqual(model.find_brick("postgres", self.root)[1],
                         ["bricks/postgres/engines/15.yaml: colour: not a key of a version's file"])

    def test_no_definition_is_an_error(self):
        for text, reason in ((None, "No such file"), ("[]", "list indices"), ("id: x", "'version'"),
                             ("a: [", "while parsing")):
            path = self.brick_dir / "brick.yaml"
            path.unlink(missing_ok=True)
            if text is not None:
                path.write_text(text)
            with self.subTest(text=text), self.assertRaises(GmError) as caught:
                model.find_brick("postgres", self.root)
            self.assertTrue(str(caught.exception).startswith(
                "bricks/postgres/brick.yaml unreadable: "), caught.exception)
            self.assertIn(reason, str(caught.exception))


class TestListAndShow(BrickCopyTest):

    def test_list(self):
        self.edit_file("15", minor="15.21")
        self.assertEqual(engines.list_text(engines.load_bricks(self.root)), """\
postgres 0.10.0 (postgresql)
  19        19.0            current    until 2031-11-13  release
  18        18.6            supported  until 2030-11-14  not proven: gmctl engine add postgres 18
  17        17.12           supported  until 2029-11-08  addition
  16        16.16           supported  until 2028-11-09  addition on 0.9.0: gmctl engine test postgres 16
  15        15.21           supported  until 2027-11-11  addition
  13        13.23           legacy     until 2025-11-13  release
  15 to 17  15.20 to 17.12                               its releases moved: gmctl engine add postgres 15 --upgrade-to 17
  13 to 19  13.23 to 19.0                                release
  may be added: >=13,<=19
postgres-exporter 0.4.0 (postgres_exporter)
  0.21      0.21.1          current    -                 release
  0.20      0.20.1          supported  -                 addition
  may be added: >=0.19""")

    def test_the_last_line_says_why_not(self):
        for block, line in (({"none": "a reason"}, "no version may be added: a reason"),
                            ({"not_yet": "a reason"}, "no version may be added yet: a reason"),
                            (None, "no version may be added: brick.yaml says nothing of it")):
            self.edit_brick(lambda d: d.pop("additions", None) if block is None
                            else d.update(additions=block))
            text = engines.list_text(engines.load_bricks(self.root, "postgres"))
            self.assertEqual(text.splitlines()[-1], f"  {line}")

    def shown(self, engine, pair=None, brick="postgres", version="0.10.0"):
        found = self.definition(brick, version)[0]
        engines.choose_version(found, engine, pair)
        return engines.show_text(found)

    def test_show(self):
        self.assertEqual(self.shown("13", "19"), """\
ENGINE=13
RELEASE=13.23
STATUS=legacy
UPSTREAM_EOL=2025-11-13
PROVEN=release
IMAGE=127.0.0.1:5000/dbagm/postgres:0.10.0-pg13-19
SOURCE=pgdg
MANAGED=no
SETTINGS_REMOVED_AFTER='db_user_namespace vacuum_cleanup_index_scale_factor'
KNOB_PASSWORD_ENCRYPTION_DEFAULT=md5
PG_CLUU_PACKAGE=4.0-2.pgdg130+1
PG_PACKAGE=13.23-2.pgdg13+2
PAIR=19
PAIR_RELEASE=19.0
PAIR_PROVEN=release""")

    def test_show_an_unproven_version_and_a_tools(self):
        self.edit_file("18", source={"kind": "pgdg", "packages": {"PG_PACKAGE": "18.6-1"}})
        lines = self.shown("18").splitlines()
        self.assertIn("PROVEN=absent", lines)
        self.assertIn("PG_CLUU_PACKAGE=''", lines)              # another version's argument
        lines = self.shown("0.20", brick="postgres-exporter", version="0.4.0").splitlines()
        self.assertIn("UPSTREAM_EOL=''", lines)
        self.assertIn("READS_POSTGRESQL='>=13,<19'", lines)

    def test_show_goes_through_a_shells_eval(self):
        self.edit_file("13", knobs={"a.b": {"default": "it's; echo no", "on": True}})
        script = f"{self.shown('13')}\nprintf '%s|%s' \"$KNOB_A_B_DEFAULT\" \"$KNOB_A_B_ON\"\n"
        done = subprocess.run(["sh", "-euc", script], capture_output=True, text=True, check=True)
        self.assertEqual(done.stdout, "it's; echo no|on")

    def test_a_version_or_a_pair_the_brick_lacks(self):
        with self.assertRaisesRegex(GmError, r"^14 is not an engine of brick postgres 0\.10\.0 "
                                             r"\(19, 18, 17, 16, 15, 13\)$"):
            self.shown("14")
        with self.assertRaisesRegex(GmError, r"^19 is not paired with engine 15 in brick postgres "
                                             r"0\.10\.0 \(17\)$"):
            self.shown("15", "19")

    def test_the_command(self):
        done = run_gmctl("engine", "list")
        self.assertEqual(done.returncode, 0, done.stderr)
        for path in (REPO_ROOT / "bricks").glob("*/brick.yaml"):
            self.assertRegex(done.stdout, rf"(?m)^{path.parent.name} ")
        done = run_gmctl("engine", "show", "postgres", "13", "--pair", "19")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("ENGINE=13\n", done.stdout)
        self.assertIn("PAIR=19\n", done.stdout)
        for args, text in ((("list", "nope"), "no brick nope (api, "),
                           (("show", "postgres", "7"), "7 is not an engine of brick postgres")):
            done = run_gmctl("engine", *args)
            self.assertEqual((done.returncode, done.stdout), (1, ""))
            self.assertIn(f"gmctl engine: {text}", done.stderr)

    def test_a_brick_without_versions_shows_its_one(self):
        found, _, _ = model.find_definition("brick", "pgbouncer", yaml.safe_load(
            (REPO_ROOT / "bricks" / "pgbouncer" / "brick.yaml").read_text())["version"],
            REPO_ROOT, REPO_ROOT)
        lines = engines.show_text(found).splitlines()
        self.assertEqual(lines[:2], [f"ENGINE={found.engine}", f"RELEASE={found.engine}"])
        self.assertIn("PROVEN=release", lines)
        self.assertIn("SOURCE=''", lines)


if __name__ == "__main__":
    unittest.main()
