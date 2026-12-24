# v1.4.1 — Interfaces (captures W1, W2 and W3 §3)

Status: v8 (2026-12-24). W3 §3, for chunk 10, recorded ahead of wave 3
(spec D966); W3 §1 and §2 are recorded at its start. W1, for chunks 2, 3 and 4, states them as built
(spec D949 to D952, D954 to D956). W2, for chunks 5 to 8, recorded at wave
2's start, before any code (spec D957 to D960); §3's opening made exact
after chunk 7 (D961), §1 after chunk 5 (D962 to D964); §1.1 and W1 §2.3
gain the command's three inner modules (chunk 17, D965).

The [master spec](master-spec.md) and its companions win on behaviour.
This document fixes what they leave to the build: the names, keys, types,
commands and texts that chunk owners share without seeing each other's
code. Nothing here is a chunk's to change: a change is a plan revision,
made by spec-writer. Code cites it as "v1.4.1 capture W1 §3.2".

W1 was read against its wave branch at `0e037d6f`: `tools/gm/model.py` (the
engine block, `check_against_schema`, `check_brick_dir`,
`find_definition`, `_check_node`, `_check_engine_pin`,
`_check_brick_engines`, `overview_inputs`), `catalogue.py`, `fit.py`
(`build_command`), `render.py` (`_check_fit`), `localimpl.py`, `fill.py`
and `inject.py` (the recorded pin), `tools/go-sbom`, the ten bricks'
`run-stack-test.sh` and `stack.test.yml`, `check-base.sh`,
`fixture-engines`, and the tests of all these. Run: how `docker stack
config` (29.10.2) reads the forms of §1.3. Nothing else was run.

## Capture W1 (wave 1)

### W1 §1 — The test kit (chunk 2)

`tools/brick-test/lib.sh`, POSIX `sh`, safe under `set -eu`, sourced by
the ten `bricks/*/tests/run-stack-test.sh`; `tools/brick-test/check-base.sh`,
today's script, moved, its text changed only where it names its own path.

#### 1.1 Inputs

| Variable | Meaning | Absent or empty |
|---|---|---|
| `GMTEST_ENGINE` | the version of the brick under test | its default engine |
| `GMTEST_PAIR` | the second version, for an in-place upgrade image | no pair |
| `GMTEST_READS_ENGINE` | the version of the database a tool is tried on | that brick's default engine |

`GMTEST_STACK` and the bastion's two port variables stay each script's
own.

- Refused before anything is created, exit 2, on stderr: a version the
  brick lacks, `GMTEST_ENGINE 12: not an engine of the postgres brick
  (19, 13)`; a pair it lacks, `GMTEST_PAIR 17: not in engine 13's pairs
  (19)`.
- **An unproven version is accepted**: the test is what proves it. The
  kit never applies the pin's refusals (§3.6).
- From chunk 2 `GMTEST_READS_ENGINE` picks the image. The checks of each
  test become right on any database version later (chunks 6, 10, 11).

#### 1.2 Functions

| Function | Does |
|---|---|
| `kit_start <brick-dir>` | resolves the brick under test; sets the counts to 0; sets `KIT_BRICK`, `KIT_VERSION` (the brick's), `KIT_ENGINE`, `KIT_PAIR` (empty without one); exports `GMTEST_IMAGE` |
| `kit_image <brick-id>` | another brick's image, at its default engine; exports `GMTEST_<ID>_IMAGE` |
| `kit_reads <brick-id>` | the same for the database the brick reads, at `GMTEST_READS_ENGINE`; sets `KIT_READS_ENGINE` too |
| `kit_ready` | every image resolved so far is on this Docker engine, else exit 2; then `check-base.sh` on `GMTEST_IMAGE`, a pass or a fail, its pass counted and kept apart for `kit_end` (§1.5) |
| `pass <text>`, `fail <text>` | one line, one more in its count |
| `check <text> <command...>` | `pass` if the command succeeds, else `fail`; its output dropped, as today |
| `info <text>` | `....  <text>`, counted nowhere |
| `applies <range> <text> [<engine>]` | returns 0 when `<engine>` (default `KIT_ENGINE`) is in the range; else prints the `N/A` line, counts it, returns 1 |
| `kit_end` | prints the last line (§1.4); returns 0 or 1 (§1.5) |

- `<ID>` is the brick's id in upper case, `-` as `_`:
  `GMTEST_POSTGRES_IMAGE`, `GMTEST_PROMETHEUS_IMAGE`.
- `pass`, `fail`, `check` and `info` are what the ten scripts define
  today; those definitions and `failures` go.
- The counts are `KIT_PASSED`, `KIT_FAILED`, `KIT_NA`, shell variables: a
  call inside `( )` or a pipe is lost, so none is made there.
- `applies` reads the range with `engine_in_range`. A range that is not
  one ends the script with exit 2. A part bound to both versions of a
  pair asks twice:

```sh
if applies "<18" "the checksums block the upgrade" &&
   applies ">=18" "the checksums block the upgrade" "$KIT_PAIR"; then
```

- **`applies` guards only a part that [ranges.md](ranges.md#what-needs-a-range-now)
  lists as bound to a version**: two, both in `postgres`' test. Anything
  else is made general, never ranged.
- `kit_reads` is called by `postgres-exporter`, `pgwatch`,
  `health-check`, `pgbouncer` and `bastion`. `api` and `prometheus` call
  `kit_image postgres`; `grafana`, `kit_image prometheus`. `kit_end`
  fails a run given `GMTEST_READS_ENGINE` whose script never called
  `kit_reads`: `GMTEST_READS_ENGINE=13 was given, and this test reads no
  database`.

The order in every script: source, `kit_start`, `kit_image` or
`kit_reads`, the script's own names (`IMAGE=$GMTEST_IMAGE`), the traps,
`kit_ready`, the checks, `kit_end`.

#### 1.3 How an image is found

- The kit asks the loader, in Python from the repository's root: the
  version in the brick's `brick.yaml`, `model.find_definition` on it with
  the repository as the catalog, the engine and pair set on the
  `Definition`, then `model.image_key`. **Never the raw `brick.yaml`'s
  engine list**: `find_definition` is where chunk 4 joins the versions'
  files, so the kit follows them with no edit.
- It ignores `find_definition`'s list of missing items (the unit suite's
  business) and fails, exit 2, only when no `Definition` comes back.
- `stack.test.yml` takes each image of ours as
  `"${GMTEST_IMAGE:?not set}"` or `"${GMTEST_<ID>_IMAGE:?not set}"`. The
  message holds **no hyphen**: Docker reads `${X:?a-b}` as a default `b`,
  silently, whatever X holds (seen on 29.10.2). `postgres`' seven
  `${GMTEST_IMAGE:-…}` lose their default.
- A missing image is named with its build command
  (`fit.build_command`, local Docker engine): `image <image> is not
  built; build it: <command>`. So the scripts' headers lose their
  `docker build` lines, which hold other bricks' versions.
- So do messages such as `db node (postgres 0.5.0) healthy`: they name
  the brick without its version, or print the image.
- `scheduler`'s second image is built by its own test and is no brick's:
  the script exports `GMTEST_UNIT_IMAGE=dbagm-test/scheduler-unit:$KIT_VERSION`.
  `debian:13-slim` in `bastion`'s stays written.
- `postgres`' script takes its image and refusals from the kit, and keeps
  reading its entry's other fields itself until chunk 9, which reads them
  from `gmctl engine show` (§3.8).

#### 1.4 Output

```
PASS  the exporter answers on 9187
FAIL  gm-validate on seed: exit 1: ...
N/A   the image refuses the managed mode (engines <17; this is 17)
stack test: 383 passed, 0 failed, 1 not applicable
```

- All on stdout; six columns, then the text. The bracket is always
  `(engines <range>; this is <engine>)`.
- The `stack test:` line is always the three counts, once, printed by
  `kit_end`. It replaces "all checks passed" and "<n> check(s) failed",
  which no program reads. The base check's pass is in the first count.
  With no other pass, a second line follows: `stack test: no check of its
  own passed`.
- Whatever a script prints after a failure (service logs) comes after
  that line. `gmctl engine add` (W2 §1) reads the one line starting
  `stack test: ` and holding `passed`, and the `N/A` lines.

#### 1.5 Exit codes

| Code | When |
|---|---|
| 0 | no failure, and at least one pass beside the base check's |
| 1 | a failure, or no pass but the base check's |
| 2 | the test could not run: a bad input, an image missing, a stack already there, material it could not make |
| 130 | interrupted, as today |

Ranged parts that are all "not applicable" don't fail a run whose other
checks passed. On PostgreSQL 17 alone, both of `postgres`' ranged parts
are out, and the run is good. The `N/A` lines and their count say what
was left out, and the version's file keeps them.

### W1 §2 — `base.py` and `engines.py` (chunk 3)

#### 2.1 The names

**`tools/gm/base.py`**, six: `GmError`, `_dict`, `_rel`, `_inside`,
`_path_problem`, `_item_label`. `IncompleteScenario`, `REPO_ROOT` and the
rest stay in `model.py`.

**`tools/gm/engines.py`**, 30, in their order in `model.py`:

- constants: `ENGINE_STATUSES`, `ENGINE_SOURCE_KINDS`, `ENGINE_ID_RE`,
  `ENGINE_COMPARISON_RE`, `ENGINE_BUILD_ARG_RE`,
  `ENGINE_RESERVED_BUILD_ARGS`, `PAIR_BUILD_ARG`, `IMAGE_SUFFIX_RE`,
  `ENGINE_TOKEN`, `_ENGINE_OPS`;
- versions: `engine_id`, `engine_key`, `has_engines`, `brick_engines`,
  `default_engine`, `brick_pin`, `engine_range_problem`,
  `engine_in_range`;
- images: `image_repository`, `image_tag`, `_image_suffix`,
  `_current_pin`, `image_key`, `image_tags`, `image_build_args`,
  `image_dockerfile`;
- checks: `_check_engine_pin`, `_check_brick_engines`,
  `_check_pair_paths`, `_check_engine_source`.

`Definition` stays in `model.py`: `engines.py` receives one and never
builds or imports it. Each name keeps its text, comments included. The
chunk compares each with the branch it was cut from; no committed test
pins the text, which chunk 4 changes.

#### 2.2 What the loader re-exports

`model.py` imports **all 36 names**, the private ones included, by name
(no `*`), so `model.<name>` is the same object. `panelspec.py` and
`panelpage.py` use `model._dict` and `model._item_label`; the tests and
three scripts use the engine names. No caller is edited. New code outside
`model.py` imports from `base` or `engines`.

#### 2.3 The order of imports

`tools/tests/test_structure.py` reads the syntax trees of `tools/gm/`,
imports inside functions included, in every form (`from . import x`,
`from .x import y`, `from tools.gm import x`, `import tools.gm.x`). It
holds two tables, which later chunks extend:

| Module | May import, of `tools/gm` | From |
|---|---|---|
| `base` | nothing | chunk 3 |
| `engines` | `base` | chunk 3 |
| `model` | `base`, `engines`, `fogbank`; and, inside a function only, `panelspec`, `panelpage`, `mapping` | chunk 3 |
| `sources` | `base` | chunk 5 |
| `runner` | `base` | chunk 17 |
| `gitrepo` | `base` | chunk 17 |
| `images` | `base`, `docker`, `fit`, `localimpl`, `model` | chunk 17 |
| `engineadd` | `base`, `catalogue`, `engines`, `gitrepo`, `images`, `model`, `runner`, `sources` | chunk 17 |
| `monitoring` | `base`, `model`, `execnode` | chunk 8 |

| Module | Imported only by | From |
|---|---|---|
| `sources` | `engineadd` | chunk 5 |
| `engineadd` | `__init__` | chunk 5 |
| `runner`, `gitrepo`, `images` | `engineadd` | chunk 17 |
| `monitoring` | `aging` | chunk 8 |

- A module in neither table is not judged: `fogbank`'s late import of
  `model.parse_size` is one of today's knots, outside this version.
- The check is a function taking the folder, so that a test plants an
  upward import in a copy. Its message: `tools/gm/engines.py:<line>:
  imports model; engines may import base only (v1.4.1 capture W1 §2.3)`.

### W1 §3 — One file per version, the recipe, the pin (chunk 4)

#### 3.1 A version's file

`bricks/<brick>/engines/<engine>.yaml`. Its name is its `engine`.

| Key | | Value |
|---|---|---|
| `engine` | required | the version's id, a **quoted** dotted number, `"15"`, `"0.20"`: unquoted, `3.10` would read as 3.1 |
| `minor` | required | its exact release, quoted, `"<engine>.<n>"`: `"15.20"`, `"0.20.1"` |
| `status` | required | `current` (exactly one, the brick's default), `supported`, `legacy`, `retired`: the publisher's support |
| `upstream_eol` | required | a date, or `null` when the publisher states none |
| `source` | required | `{kind, packages}`: `kind` one of the recipe's `sources`; `packages`, build argument to quoted value, `""` for one this version lacks |
| `image_suffix` | required | unique in the brick |
| `proven` | absent until tested | §3.2 |
| `reads` | optional | the database versions a tool reads: product, as `technology.name` of its brick, to a range: `{postgresql: ">=13"}` |
| `built` | optional | absent: `true` for the current version, `false` for another |
| `knobs`, `settings_removed_after`, `managed` | optional | as today; absent, `{}`, `[]` and `false`. What `inspect` prints |
| `notes` | optional | an anchor of `docs/gm.md`, as today |
| `build` | optional | `{dockerfile: <path in the brick>}`, as today |

- **Any other key is refused**, `pair_with` included (§3.3).
- `reads` is checked for its form only: product names, valid ranges, not
  empty. Chunk 7 enforces it (W2 §3).
- The table lives in `engines.py`, not in a template: the file has one
  reader and one writer. `brick.yaml`'s template says where the versions
  are and shows one as a comment.
- **An unproven file is not a fault of the brick.** A scenario on another
  version loads while one is being added. A file that cannot be read, or
  breaks the table, is a missing item of the brick, as in `brick.yaml`:
  `bricks/postgres/engines/15.yaml: <key>: <problem>`.
- Only `*.yaml` is read. A `*.yml` in the folder is refused, not skipped;
  a Dockerfile there is ignored unless a file names it. A folder with no
  `*.yaml` is no folder.

**In `brick.yaml`'s own list**, still read for a brick without files:
`upstream_eol` may be null, and `knobs`, `settings_removed_after`,
`managed`, `pair_with` and `notes` become optional (the template says
so). `proven` and `reads` are refused there. Such an entry counts as
proven by release.

#### 3.2 `proven`

`{by, brick, date, passed, not_applicable}`:

| Key | Value |
|---|---|
| `by` | `addition` or `release` |
| `brick` | the brick's version it was proven on, quoted |
| `date` | YYYY-MM-DD |
| `passed` | the test's count, 1 or more; optional by `release` |
| `not_applicable` | the `N/A` lines' texts, without the prefix, may be `[]`; optional by `release` |

`proof(brick_data, record)` gives one of four states, for a version or a
pair:

| State | When | A pin |
|---|---|---|
| `absent` | no `proven` | refused |
| `addition` | by addition, `brick` equal to the brick's version | accepted, with its release |
| `stale` | by addition, any other `brick` | refused |
| `release` | by release, **whatever `brick` says**; or an entry of `brick.yaml`'s own list | accepted |

That a version by release records the brick version being published is
`publish.py`'s check (chunk 5), not the loader's.

#### 3.3 A pair's file

`bricks/<brick>/engines/<from>-<to>.yaml`, all three keys and no other:

```yaml
from: {engine: "15", release: "15.20"}
to: {engine: "17", release: "17.12"}
proven: {by: addition, brick: "0.10.0", date: 2027-01-12, passed: 384, not_applicable: []}
```

- `proven` is absent until tested, as a version's.
- `from` is lower than `to`; both have a file; the name matches. A breach
  is a missing item of the brick.
- **It holds only when both releases are the ones the two versions' files
  give.** A pair that no longer holds is no fault of the brick: the pin
  is refused (§3.6).
- The image's tag ends with the target's `image_suffix` from its first
  digit: `0.10.0-pg15.20-17.12`, so that a replaced 17 never shares its
  tag. 13 to 19 stays `<version>-pg13-19`, and a target whose suffix has
  no digit keeps its id. This is `image_key`'s one change.

#### 3.4 Joining the files to the brick

`engines.py` gains:

| Function | Gives |
|---|---|
| `join_engine_files(data, brick_dir)` | a copy of `brick.yaml`'s data with the versions in `engines:`; the data itself without a folder |
| `load_brick(brick_dir)` | the same from the folder, `GmError` when a file cannot be read; for the catalogue, `list` and `go-sbom` |
| `proof(brick_data, record)` | §3.2 |
| `pair_record(brick_data, engine, pair)` | the pair's file as read, or None |
| `recipe(brick_data)`, `no_recipe(brick_data)` | the recipe, or None; `(form, reason)`, or None |
| `write_version_file(brick_dir, entry)`, `write_pair_file(brick_dir, record)` | the path written |
| `list_text(bricks)`, `show_text(definition)` | §3.8 |

- **The joined data has today's shape**, so no reader changes: `engines:`
  is a list of entries, the current first, then the newest first; each
  entry's `built` is filled in, and its `pair_with` from the pairs'
  files. One key is added, `engine_files: {pairs: [...]}`, which marks a
  brick with files; `brick.yaml` may not hold it.
- `find_definition`, `check_brick_dir` and `catalogue.py` join, all
  three through `join_engine_files` (the catalogue by `load_brick`):
  `find_definition` reads `brick.yaml` a second time itself, so joining
  in the check alone is not enough (chunk 1, point 2).
- `check_brick_dir` checks `brick.yaml` against its template **before**
  the join; the versions' keys are `engines.py`'s to check (§3.1).
- `join_engine_files` never raises on a file that cannot be read: it
  leaves the version out. In `find_definition` that file is a missing
  item, as `check_brick_dir` reported it, and no `Definition` comes back:
  the scenario is refused.
- The other readers of the raw file come later: `go-sbom` in chunk 6, by
  `load_brick`, without the loader; `postgres`' stack test in chunk 9, by
  `gmctl engine show`.
- `overview_inputs` does not join: its digest stays `brick.yaml`'s alone, so a
  new version makes no overview stale.
- **Both forms are refused**: `bricks/postgres/brick.yaml: engines: this
  brick's versions are files (engines/13.yaml, engines/19.yaml): one form
  or the other (v1.4.1 master spec 4.1)`.
- **Writing**: §3.1's key order; `safe_dump`, block style, so ids and
  releases come out quoted; a first line `# Written by gmctl engine.`;
  through a temporary file beside it that does not end in `.yaml`, then a
  rename. Comments are not kept: what a developer wants kept goes to the
  page `notes` names. The writers leave out what the join fills in,
  `pair_with` and a `built` at its default, so a joined entry can be
  written back.
- **A write that succeeds does not mean the brick loads.** The writers
  check one file: not the recipe (`line`, `sources`), nor the other
  versions (a suffix taken). Whoever writes re-reads the brick with
  `find_definition`; any missing item is a failure, and the previous state
  is put back (chunk 5; chunk 12 for a pair).
- **`engines.py` is the folder's only writer**, undoing included. Chunk 5
  adds `remove_engine_file(brick_dir, name)` and
  `restore_engine_file(brick_dir, name, content)`: `name` is `15` or
  `15-17`, `content` the bytes read before the write, so that a file
  edited by hand comes back as it was.

#### 3.5 `additions:` in `brick.yaml`

Exactly one of three forms. The loader accepts a brick without the block;
the guard (chunk 11) does not.

```yaml
additions: {none: "<reason>"}        # or
additions: {not_yet: "<reason>"}     # or a recipe
```

A recipe:

| Key | | Value |
|---|---|---|
| `engines` | required | the range the recipe is written for |
| `line` | required | how many numbers a version's id has: 1 for `"15"`, 2 for `"3.13"` |
| `sources` | required | the names `source.kind` may take, each `{type: apt, url, suite, component}` or `{type: github, repo: <owner>/<name>}`; the first is the one the command asks |
| `packages` | required | build argument to one entry, or a list of entries |
| `release` | required | the argument whose resolved version is the release |
| `image_suffix` | required | holds `{release}`: two releases never share a tag |
| `eol` | optional | the product's name at the end-of-life publisher |
| `inspect` | optional | an executable file of the brick, run as `<file> <built image> <current version's image>`; the two names may be the same (W2 §1) |
| `test` | required | `{script: <file of the brick>, needs: [<brick id>...]}`; `needs` may be `[]` |
| `reads`, `note` | optional | from chunk 5: W2 §1.3 |

A `packages` entry, by the type of the first source:

| Type | Keys |
|---|---|
| `apt` | `name`, required; `version`, optional, the upstream version to take (`"4.0"`) instead of the newest |
| `github` | `take`, required: `version` (the release without its `v`) or `sha256`; `asset`, the file's name, required with `sha256` |

- Either may add `engines`, a range. In a list the first entry in range
  counts; with none, the argument is `""`.
- `{engine}` may stand in `url`, `suite`, `component`, `name` and
  `asset`; `{release}` in `asset` and `image_suffix`. No other token.
- Argument names follow today's rules (`ENGINE`, `ENGINE_SOURCE`, `PAIR`
  and `PAIR_*` reserved). **From chunk 5 the names `show` prints are
  refused too** (`RELEASE`, `STATUS`, `UPSTREAM_EOL`, `PROVEN`, `IMAGE`,
  `SOURCE`, `MANAGED`, `SETTINGS_REMOVED_AFTER`), with `PATH` and the
  prefixes `KNOB_`, `READS_`, `KIT_` and `GMTEST_`: a test evaluates
  `show`'s lines, where such an argument would replace the real value. The
  rule holds in a recipe and in a version's `packages`. `image_build_args` passes `ENGINE` and
  `ENGINE_SOURCE` for every brick with versions, tools included: a
  converted Dockerfile declares both (W2 §2).
- **A recipe needs its versions as files**: `additions: a recipe needs
  the brick's versions as files (engines/<engine>.yaml)`. Then every
  `source.kind` is one of `sources`, and every id has `line` numbers.
  `ENGINE_SOURCE_KINDS` goes; without a recipe, `kind` is any lowercase
  name.
- Both forms, or a reason with recipe keys: `additions: a recipe, none or
  not_yet: exactly one`. An empty reason is refused.
- W2 §1 says how each type is asked. It may add a key; it renames none.
- In `brick.yaml`'s template the block is a comment until chunk 11, whose
  guard makes it required.

#### 3.6 The pin, and its refusals

`brick: {id, version, engine, release, pair, pair_release}`; the last
four optional in the template. `release` and `pair_release` are quoted
releases, compared with `minor`. **On an upgrade node each version is
named**: `release` is `engine`'s, `pair_release` is `pair`'s.

- `release` is required when the engine's state is `addition`,
  `pair_release` when the pair engine's is; otherwise optional, and
  compared whenever written.
- The checks run on the engine the node gets, the default included when
  the pin names none.
- One refusal a version, the first of this order. Each starts
  `scenario.yaml: nodes[<name>].brick`:

| Case | Text after that |
|---|---|
| not in the brick, in the recipe's range | `.engine: 15 is not an engine of brick postgres 0.10.0 (19, 13); add it: gmctl engine add postgres 15` (with ` --release 15.20` when the pin names it, then the limit) |
| not in the brick, out of range | `… (19, 13), and its recipe adds >=13,<=19 only` |
| not in the brick, a stated reason | `… (13.3.1), and no version may be added: <reason>`; for `not_yet`, `no version may be added yet: <reason>` |
| not in the brick, no `additions:` | today's texts |
| retired | today's text |
| `absent` | `.engine: 15 is not proven on brick postgres 0.10.0: it is being added, or its test failed; gmctl engine add postgres 15` |
| another release, not by release | `.release: 15.20, but brick postgres 0.10.0 has 15.21; gmctl engine add postgres 15 --release 15.20 replaces it once its test passes`, then the limit |
| another release, by release | `.release: 19.0, but brick postgres 0.11.0 has 19.1, proven by a release of the game: review the scenario for 19.1, then name it` |
| `stale` | `.engine: 15 was proven on brick postgres 0.10.0, and the brick is now 0.11.0; gmctl engine test postgres 15` |
| `addition`, no release named | `.release: missing: engine 15 is proven by addition only, so the scenario names its exact release ("15.20" here)` |
| `release` on a brick without versions | `.release: 0.1.3, but brick pgbouncer 0.1.3 declares no engines: its version is its release` |
| a release that is not a quoted one (first of all) | `.release: 15.2 is not a quoted release ("15.20")`; the same for `.pair_release` |
| `pair_release` without `pair` | `.pair_release: 17.12, but the pin names no pair` |

- **The limit**, added when the recipe's first source is of type `apt`:
  ` (its repository keeps a line's last releases only: when 15.20 is no
  longer there, review the scenario for a release that is)`.
- The pair engine gets the same checks, under `.pair` and
  `.pair_release`. Then the pair:

| Case | Text, `.pair:` |
|---|---|
| no file | `no upgrade image from 15 to 17 in brick postgres 0.10.0; gmctl engine add postgres 15 --upgrade-to 17` |
| a release moved | `the upgrade image from 15 to 17 was proven at 15.20 and 17.12, and the brick has 15.21 and 17.12; <same command>` |
| `absent` | `the upgrade image from 15 to 17 is not proven; <same command>` |
| `stale` | `the upgrade image from 15 to 17 was proven on brick postgres 0.10.0, and the brick is now 0.11.0; <same command>` |

A brick with its list in `brick.yaml` keeps today's `pair_with` text.

#### 3.7 What a game records

- **`brick_pin` records `release`**, the brick's `minor`, for a brick
  with versions as files, whether or not the scenario names it; and
  `pair_release` beside `pair`. For any other brick the pin is as today.
  `implementation.yaml` thus says exactly what the game runs.
- **A record without them is read as today's record without `engine`
  is**: `render._check_fit` fills in `engine`, `release` and
  `pair_release` from `brick_pin` where the record lacks them, then
  compares. **`pair` is never filled in**: a record without it was fitted
  on one version, and a scenario that now pins a pair is refused. So a
  game fitted before the change restarts. A record with another release is refused by the message there
  now, `node <n>'s brick changed since gmctl fit: fit again`.
- `fill.py`, `inject.py` and `localimpl.py` read `engine` and `pair` from
  the record and are not touched.

#### 3.8 `gmctl engine list` and `show`, and the catalogue

Both read the repository's bricks and no publisher. The query and the
text of `list --newer` are `engineadd.py`'s (chunk 5), not
`engines.py`'s.

**`gmctl engine list [<brick>]`**:

```
postgres 0.10.0 (postgresql)
  19        19.0            current    until 2031-11-19  release
  17        17.12           supported  until 2029-11-08  not proven: gmctl engine add postgres 17
  15        15.20           supported  until 2027-11-11  addition
  13        13.23           legacy     until 2025-11-13  release
  13 to 19  13.23 to 19.0                                release
  may be added: >=13,<=19
grafana 0.5.0 (grafana)
  13.3.1    -               current    -                 -
  no version may be added yet: <reason>
```

- The last column: `release`; `addition`; `addition on 0.9.0: gmctl
  engine test postgres 15` when stale; `not proven: <command>`; for a
  pair that no longer holds, `its releases moved: <command>`; `-` for a
  brick without files.
- The last line, one of: `may be added: <range>`; `no version may be
  added: <reason>` (`none`); `no version may be added yet: <reason>`
  (`not_yet`); `no version may be added: brick.yaml says nothing of it`
  (no block). An unknown brick: `GmError`, exit 1.

**`gmctl engine show <brick> <engine> [--pair <engine>]`**: one
`NAME=value` a line, values quoted for `sh`, for `eval`:

| Name | Value |
|---|---|
| `ENGINE`, `RELEASE`, `STATUS`, `UPSTREAM_EOL` | as in the file; `UPSTREAM_EOL` empty for null |
| `PROVEN` | the state of §3.2 |
| `IMAGE` | `image_key` |
| `SOURCE` | `source.kind` |
| `MANAGED` | `yes` or `no` |
| `SETTINGS_REMOVED_AFTER` | the names, a space between |
| `KNOB_<SETTING>_<FIELD>` | one a field: `KNOB_PASSWORD_ENCRYPTION_DEFAULT=md5` |
| `READS_<PRODUCT>` | `READS_POSTGRESQL='>=13'` |
| each build argument, under its own name | every argument any version of the brick has, empty where this one lacks it |
| `PAIR`, `PAIR_RELEASE`, `PAIR_PROVEN` | empty without `--pair` |

An unproven or stale version is shown (the test runs on it). A version or
pair the brick lacks: `GmError`, exit 1, naming those it has. A brick
without versions shows its one, `RELEASE` the tool's version
(`technology.version`, not the brick's), `SOURCE` empty,
`PROVEN=release`.

**The catalogue**: one column more, `Proven`, after `Built`: `release`,
`addition`, `addition (0.9.0)` when stale, `no`, or `—` for a brick
without files. Its header names `bricks/*/engines/*.yaml` too. Pairs have
no row.

## Capture W2 (wave 2)

Read against `052c5d01`: W1's code as built (`engines.py`, `lib.sh`,
`__init__.py`), `model.py` (`find_definition`, `_check_node_options`,
`_check_monitors`, `_check_changes`, `_check_endpoint`), `changes.py`,
`checks.py`, `aging.run_check`, `execnode.py`, `docker.py`, `fit.py`,
`catalogue.py`, `publish.py`, `tools/go-sbom`, the exporter's brick, the
programs of `pgwatch` and `health-check`. Run, in a throwaway network: the
three tools against a PostgreSQL 19 with the login refused, then accepted;
the publishers asked by hand (§1.2). Figures from them are marked *seen*.

### W2 §1 — The command (chunk 5)

#### 1.1 Who does what

| Where | Holds |
|---|---|
| `sources.py` | the two kinds of publisher and the end of life; imports `base` only, so it receives plain values, never a recipe or a range |
| `engineadd.py` | `add`, `test`, `newer_text`; picks what applies to a version in the recipe, orders the steps, undoes them, reports. `Outside`, what a test replaces, stays here |
| `runner.py` | runs a command, logs it, handles an interruption, keeps a second run out |
| `gitrepo.py` | the repository the version is committed in |
| `images.py` | whether the Docker engine is free; the images a run builds and takes back |
| `engines.py` | every write in `engines/`: W1 §3.4's writers, and the two that undo |
| `model.find_brick(brick_id, catalog_root=REPO_ROOT)` | `(Definition, missing items)`: reads the version in the brick's `brick.yaml`, then `find_definition`. `GmError` when no `Definition` comes back, `bricks/<id>/brick.yaml unreadable: <reason>` as `lib.sh` says it now |

- `runner`, `gitrepo` and `images` are cut out of `engineadd.py` by chunk
  17 (spec D965), moved and not changed. `gitrepo` and `images` are handed
  the shell and do not import `runner`; nothing is re-exported.
- `find_brick` serves the command, `gmctl engine show` and `lib.sh`. The
  last two ignore the missing items, as now; the command does not (§1.4).
  `show` still names the bricks there are when the id is unknown.
- What the unit tests replace is given as arguments, defaults the real
  ones: the function that fetches a URL, the one that runs a command, the
  repository's root, the day's date.
- **The check on names**: no brick's id and no `technology.name` of
  `bricks/` appears in `engineadd.py`, `runner.py`, `gitrepo.py`,
  `images.py` or `sources.py` as a whole word, comments and texts included. URLs are taken out first
  (`https://api.github.com` holds a brick's id).

#### 1.2 The resolver's two kinds

Before asking, `engineadd` picks for each argument of `packages` the entry
in range (W1 §3.5) and replaces `{engine}`. It hands over the recipe's
**first** source, those entries, the engine, `release`'s argument, and the
release asked for, or None.

| | `apt` | `github` |
|---|---|---|
| Asks | `<url>/dists/<suite>/<component>/binary-amd64/Packages.gz` | `https://api.github.com/repos/<repo>/releases?per_page=100`, page after page until one is not full, ten at most |
| The release | the package's upstream version: no epoch, no Debian revision | the tag without its `v`; drafts and pre-releases are left out |
| Kept | a dotted number starting with `<engine>.`; anything else (`19~beta1`) is ignored | the same |
| Newest | of the releases kept, the highest number; then the highest package version of that release, in Debian's order, written in `sources.py`: a clone may have no `dpkg` | the highest number, not the latest published |
| Other arguments | the highest package version; with `version`, the highest whose upstream version **equals** it | `take: version`, the release; `take: sha256`, `asset`'s checksum in that release |

- **A checksum** is read in the release's checksum file: an asset named
  `<asset>.sha256`, or whose name holds `sha256sums` or `checksums` in any
  case. The digest GitHub gives beside the asset is compared when there is
  one, and serves alone when there is no such file. Two that differ, or
  none at all: a failure.
- An argument with no entry in range is `""`. An entry whose package or
  asset is missing is a failure that names both.
- **A release asked for and not there** is a failure listing those of the
  line that are, with W1 §3.6's limit for `apt`.
- `source.kind` is the source's name in the recipe. `image_suffix` is the
  recipe's, with `{release}` replaced.
- **End of life**: `https://endoflife.date/api/<eol>/<engine>.json`, key
  `eol`, when it is a date. No `eol` in the recipe, no answer, any other
  value: null, with a printed line, never a failure.
- `status` is `legacy` when that date is past, `supported` otherwise.
  Never `current`: `add` does not change the default version.
- Each request: 30 s, tried twice, no login. A refusal for too many
  requests (GitHub allows 60 an hour) is said as such.

*Seen* on 2026-12-23: exporter 0.20.1 and 0.21.1, pgwatch 4.2.0 and
Prometheus 3.13.7 each have a checksum file and a digest. pgwatch's digest
is the master spec's. PostgreSQL's index holds 15.18 to 15.20, and `pgcluu`
4.0 beside 5.0.

#### 1.3 Two keys more in the recipe

Both optional; W1 §3.5's table gains them, `engines.py` checks them, and
the converted bricks write them.

| Key | Value |
|---|---|
| `reads` | product to a range of its versions, or to a list of `{engines, range}`: the first entry whose `engines` holds the tool's version counts, an entry without `engines` always does. `{postgresql: [{engines: ">=5.0", range: ">=14"}, {range: ">=11"}]}` |
| `note` | one sentence the report repeats: what a user of any added version should know |

- **`reads` is where an added version's `reads` comes from**: nothing the
  command asks can tell it. It writes the result in the file, and leaves
  the key out when no entry fits.
- `note` lets the report say what only the brick knows, §1.1's check
  standing.

#### 1.4 `add`: what is refused first

`gmctl engine add <brick> <engine> [--release <r>]`. In this order, one
refusal, exit 1. The texts name the brick with its version, as W1 §3.6's.

| # | Refused when |
|---|---|
| 1 | the brick is unknown, or has a missing item of any kind: all are printed |
| 2 | it has no recipe: its reason, in W1 §3.6's words |
| 3 | the engine is no dotted number, has not `line` numbers, or is out of `engines`; `--release` is not `<engine>.<n>` |
| 4 | not in a git work tree; a merge, rebase or cherry-pick under way; no branch checked out |
| 5 | no author or no committer: `git -c user.useConfigOnly=true var GIT_AUTHOR_IDENT` fails, or `GIT_COMMITTER_IDENT` |
| 6 | the brick's folder has changes, but for a leftover (below): the files are listed |
| 7 | `engines` lacks commits of `main` (§1.5), with the master spec's line |
| 8 | the version is already usable (below) |
| 9 | the recipe's `test.needs` holds a database the tool reads, and none of its versions fits `reads` (§1.6) |
| 10 | no Docker engine answers, or it is no swarm manager: `docker swarm init` |
| 11 | a game is on it, by the label `dbagm.game`, the game named: on a config or a secret, where `gmctl deploy` puts it, or on a container (gmctl's helpers); a service is looked at too, though none carries it today. Volumes are not. Or another `gmctl engine` runs in this checkout |

**Already usable**, by W1 §3.2's state:

| State | Without `--release` | With it |
|---|---|---|
| `absent`, or no file | goes on | goes on |
| `addition` | refused, naming its release | goes on, unless that is its release |
| `stale` | refused, naming `gmctl engine test` | goes on |
| `release` | refused | goes on only when the brick's version is **higher** than `proven.brick`, compared number by number |

- **A leftover** is this version's own file, not committed as it stands
  and without `proven`: an interrupted run's. It is replaced; its state
  (8), what a replacement keeps and what is put back on a failure are the
  committed content's, or nothing's. The same
  file uncommitted **with** `proven` is a change like another (6).
- Nothing is written, built or switched before the last refusal, the
  switch to `engines` excepted (§1.5).

#### 1.5 The branch

| On | The command |
|---|---|
| `main`, no branch `engines` | creates it there and switches to it |
| `main`, `engines` holds all of `main` | switches to it |
| `engines` | stays, once it holds all of the local `main`; without a local `main`, stays |
| any other branch | stays, no condition |

- The switch comes after refusal 7, so that 8 judges the brick as
  `engines` has it. **A refusal or a failure after it goes back to `main`**
  and deletes `engines` if this run created it. After a success the
  checkout stays on `engines`: games run from there.
- `git switch` keeps the user's other changes; if git refuses, so does the
  command, with git's words.
- It never fetches: "behind" is judged on the local `main`.

#### 1.6 The steps

| Step | Does | Fails when |
|---|---|---|
| `resolve` | §1.2; prints the release and each argument | a publisher does not answer, or lacks something |
| `write` | the file without `proven`; the brick read again | a missing item |
| `build` | the missing images of `needs`; the current version's when there is an `inspect` and it is missing; then the new one, always | a build fails |
| `inspect` | only with the recipe's `inspect`: `<file> <built image> <current version's image>` from the root; the file written again, the brick read again | exit not 0, an output that is not a YAML map of `knobs`, `settings_removed_after` and `managed` at most, or a missing item |
| `test` | `sh bricks/<brick>/<script>` from the root, `GMTEST_ENGINE` set | below |
| `prove` | `proven` written; the brick read again | a missing item; or, since the start, the branch or another file of the brick changed |
| `commit` | that one file (§1.7) | git refuses |

- **Reading again** is `find_brick` after each of the three writes: any
  missing item is a failure, even one of another file (spec D955).
- **Every build** is `fit.build_command` on the local Docker engine.
- **The database a tool is tried on**: when the version has `reads`, the
  brick of `needs` whose `technology.name` is there gives its current
  version if it fits, else its newest that does, proven on this brick
  version and not retired. That image is the one built, and
  `GMTEST_READS_ENGINE` names it. Without `reads` the variable is not set.
- **The test passes** when it exits 0, prints exactly one line
  `stack test: <n> passed, <n> failed, <n> not applicable`, the first
  count 1 or more, the second 0, and as many `N/A` lines as the third.
  Exit 2 is reported as "could not run". After 60 minutes it is
  interrupted (SIGINT to its process group, two minutes to clean up) and
  has failed.
- `proven` is `{by: addition, brick, date, passed, not_applicable}`: the
  day in UTC, the first count, the `N/A` texts without their prefix. **A
  replacement of a version by release keeps `by: release`**, with the
  brick's new version.
- **A replacement** changes `minor`, `source`, `image_suffix`,
  `upstream_eol`, `proven`, and `knobs` and `settings_removed_after` when
  there is an `inspect`. It keeps every other key, `managed`, `reads` and
  `status` included. For a new file, `managed` is what `inspect` prints.
  **`upstream_eol` changes only for a date** (from chunk 12; null until
  then): with none given, the recorded one stays, and the printed line
  says so.
- **A run killed outright** (SIGKILL, a power cut) leaves at worst a file
  without `proven`, which no scenario may name and the next `add`
  replaces, an image, and the checkout on `engines`. Nothing cleans it.
- **On a failure, or an interruption by Ctrl-C or SIGTERM**: the file is
  put back byte for byte (`restore_engine_file`) or removed
  (`remove_engine_file`); the image this run built is removed, or its name
  given back to the image that had it; the branch goes back (§1.5). Images
  of `needs` and of the current version stay. The last lines name the
  step, the reason and the log. Exit 1.
- **The log** is `local/engine-logs/<brick>-<engine>.log`, which git
  ignores: every command and its output, replaced at each run. The
  terminal shows each step with its seconds, the test's `FAIL` lines and
  its last line. The lock of refusal 11 is a file there.

#### 1.7 The commit

`git add --intent-to-add -- <file>` for a new file, then `git commit
--only --no-verify -m <message> -- <file>`: the commit holds the last one
plus that file, whatever else is modified or staged, and what was staged
stays so. Hooks are skipped, since one could stop it or touch other files
after a long test; every git command of a run has `core.hooksPath` at
`/dev/null`, `--no-verify` leaving some to run. If it fails, the index
entry goes with the file.

**`bricks/CATALOGUE.md` is neither written nor committed**, on any branch,
and the command does not mention it. On `dev` its test fails until the
version is completed (master spec 6.3).

| Case | First line |
|---|---|
| added | `<brick>: add <engine> (<release>)` |
| replaced | `<brick>: <engine>, <old release> to <release>` |
| tested again | `<brick>: test <engine> (<release>) on <brick version>` |

Then a blank line and `Proven by <addition|release> on <brick> <version>:
<n> passed, <n> not applicable.`

#### 1.8 The report

After the commit, in this order; a line with nothing to say is left out,
but for the tools':

```
Added: <brick> <version>, engine <engine>, release <release>, until <date>.
Commit <short id> on branch <branch>: bricks/<brick>/engines/<engine>.yaml. Not pushed.
A scenario names it: brick: {id: <brick>, version: <version>, engine: "<engine>", release: "<release>"}
Tested: <n> passed, <n> not applicable; <seconds> s in all (resolve <s>, build <s>, test <s>).
  N/A   <text>
It lacks: <arguments with no package>; settings <settings_removed_after>; no managed mode.
Read by: <tool brick> <engine>, ...
No version of <tool brick> here reads it (<its ranges>).
Reads: <product> <range>; here: <engines of that product's brick>.
Faults in range: <ids>. Out of range: <id> (<range>), ...
Note: <the recipe's note>
```

- For a null end of life the first line ends `end of life unknown`. "No
  managed mode" is said only when another version of the brick has one.
- `Read by` and `No version of` come from the `reads` of every brick's
  versions for this brick's `technology.name`, retired and unproven ones
  left out; `Reads` is for a tool.
- Faults are the catalogue's, by `catalogue.py`'s own reading of
  `applies_to`.

#### 1.9 `test`

`gmctl engine test <brick> <engine>`, for a version the brick has. The
refusals of §1.4 but 2, 3 and 8, and the branch rules. Then `build`,
`test`, `prove`, `commit`: no resolve, no inspect; the pins stay.

- A brick without a recipe runs `tests/run-stack-test.sh`, with no
  `needs`: an image it lacks is the script's "could not run".
- A leftover (§1.4) over a version by release is refused while the brick
  is not raised, with `git restore --staged --worktree -- <file>`: testing
  it would record pins nobody released.

| State before | Recorded when it passes |
|---|---|
| `absent`, `stale` | a new `proven`, by addition; committed |
| `release`, the brick higher than `proven.brick` | `by: release` kept, the brick's version, the day and the counts; committed. This is how a raised brick's own versions follow it |
| `addition` on this brick version; `release` on this one | nothing, and no commit: the file already says it. The output says so |

- **So in a copy of the game, a version by release never changes**: there
  the two versions are equal.
- When it fails, the file stays as it was and the message says in what
  state: the test passed once on this brick, which is what `addition`
  means (master spec 4.4). A `stale` version is still refused.
- `by: release` is never given by the command to a version that lacked it.

#### 1.10 `list --newer`

`gmctl engine list [<brick>] --newer`, `engineadd.newer_text`:

```
<brick> <version> (<product>)
  19        19.0            newer: 19.1
  13        13.23           newest
  4.2       4.2.0           not read: <reason>
```

Every version but the retired ones, of every brick with a recipe; a brick
without one shows W1 §3.8's reason line. It compares releases, not
rebuilds of the same one. Exit 0, a newer release or not; 1 when a
publisher could not be read, the rest printed all the same.

#### 1.11 `publish.py`

A check `engines`, on the built tree: a version's or a pair's file `by:
release` whose `proven.brick` is not its brick's version. `engines:
bricks/<brick>/engines/<file>: proven by a release on brick <old>, and the
brick is now <new>; gmctl engine test <brick> <engine>`; for a pair,
`gmctl engine add <brick> <engine> --upgrade-to <engine>` (chunk 12). It refuses
nothing else: an addition may be published as one.

### W2 §2 — `postgres-exporter` and `go-sbom` (chunk 6)

#### 2.1 The brick

`brick.yaml`, 0.4.0: `default_engine: "0.21"` in place of
`technology.version`, and

```yaml
additions:
  engines: ">=0.20"
  line: 2
  sources:
    github: {type: github, repo: prometheus-community/postgres_exporter}
  packages:
    PG_EXPORTER_VERSION: {take: version}
    PG_EXPORTER_SHA256: {take: sha256, asset: "postgres_exporter-{release}.linux-amd64.tar.gz"}
  release: PG_EXPORTER_VERSION
  image_suffix: "v{release}"
  reads: {postgresql: ">=13"}
  note: "A fake-aged game imitates the queries of postgres_exporter 0.21.1, whatever version runs."
  test: {script: tests/run-stack-test.sh, needs: [postgres]}
```

`engines/0.21.yaml`, written by hand: `minor: "0.21.1"`, `status:
current`, `upstream_eol: null` (endoflife.date does not know the tool:
*seen*, 404), `kind: github`, today's version and checksum, `image_suffix:
v0.21.1`, `proven: {by: release, brick: "0.4.0", date: <the day>}`, the
same `reads`. The bare image name stays its own (W1 §3.3).

#### 2.2 The Dockerfile and the two forms

- `ARG ENGINE`, `ARG ENGINE_SOURCE`, `ARG PG_EXPORTER_VERSION`, `ARG
  PG_EXPORTER_SHA256`, none with a default, and `ADD
  --checksum=sha256:${PG_EXPORTER_SHA256}`. The build asserts that the
  version starts with `${ENGINE}.` and that the source is `github`.
- It writes `/usr/local/lib/gm/exporter-datasource`, root 0644, one word:
  `flags` when `--help` lists both `--datasource.uri` and
  `--datasource.pass-file`, else `variables`. The file joins
  `protected_files`.
- `exporter-conf run` reads it. `flags`: today's command line and
  environment, to the byte. `variables`: `DATA_SOURCE_URI` and
  `DATA_SOURCE_PASS_FILE` beside `DATA_SOURCE_USER`, and no
  `--datasource.*`. Any other content: not started, exit 3, the reason in
  the log. The password stays in its file in both.
- The stack test's checks of the environment and of the arguments read
  the word from the image and expect that form. No `applies`.

#### 2.3 `go-sbom`

- A brick of `BRICKS` with an `engines/` folder is read through
  `engines.load_brick`, one entry a version, **whatever its `proven` or
  `status`**: the file is what the brick can build. The tool puts the
  repository on `sys.path` itself: its test runs it with `-I`.
- For each version: the Dockerfile the entry names, else the brick's; its
  `ADD --checksum=sha256:<hex or ${ARG}>` line whose address holds the
  table's `url`; the variables of both replaced from the version's
  `packages`, `ENGINE`, then the Dockerfile's own defaults. One left
  unreplaced is an error naming it. So the archive is written once, in the
  Dockerfile.
- **Names**: the current version keeps `sbom/<binary>.cdx.json`; another
  has `sbom/<binary>-<engine>.cdx.json`: `postgres_exporter-0.20.cdx.json`.
- An inventory gains the property `dbagm:engine` for a brick with the
  folder. `check` compares the same three as now, says "the brick pins"
  for "the Dockerfile pins", and reports an inventory no version explains.
- Pairs have none of their own. A brick without the folder (`grafana`, and
  `pgwatch` and `prometheus` until converted) is read as today.
- `generate <brick>` writes every version's. `.tech` lists each path.

### W2 §3 — Ranges in the loader (chunk 7)

Every range is read by `engine_in_range` and checked for form by
`engine_range_problem`. **On a pair node, which versions count depends on
the item** (spec D961):

| Range | Judged on |
|---|---|
| a fault's `applies_to.bricks[].engines`, a domain's `engines` | the version handed over, the node's `engine`, alone |
| an option's `engines`, a tool's `reads` | both, `engine` and `pair` |
| a change check's `engines` | the versions §3.4 gives: both on an in-place upgrade |
| a fault's `to` | the change's `to.engine` (§3.2) |

#### 3.1 The option

`options[]` in `brick.yaml` gains `engines`, a range, and `pairs`, a
boolean, both optional: absent, every version, and `true`.

| Case | Text after `scenario.yaml: nodes[<name>].options: ` |
|---|---|
| a version out of range | `plpgsql runs on engines >=13 only (brick.yaml options:), but the node runs engine 12`; on a pair, `… but the node runs the pair image 12-19` |
| `pairs: false` on a pair | `plpgsql is not in an upgrade image (brick.yaml options: pairs: false), and the node runs the pair image 13-19` |

An option **with `engines` in `brick.yaml` ignores `OPTION_ENGINES`**;
without it the table and its texts stay, until chunk 9 empties it.

#### 3.2 The fault's `to`

`applies_to.bricks[].to: {id: <brick>, engines: <range>}`, both required
and no other key.

- Judged once the answer key's changes are read, for each instance whose
  fault has it on the entry that fits its node. The changes are those
  whose `from.node` is that node and that have a `to`; the target is that
  node's brick with **`to.engine`**, so an in-place upgrade is judged on
  the version it goes to. Every one must fit. Of several entries that fit
  the node, one that is satisfied is enough.
- Not judged when the answer key could not be read.

| Case | Text after `scenario.yaml: fault_instances[<id>].node: ` |
|---|---|
| a target outside | `<node>: fault <fault> needs a change from this node to postgres on engines >=16, and change <change> goes to <node>, postgres 15` |
| no change | `<node>: fault <fault> needs a change from this node to postgres on engines >=16, and the answer key has none from it` |

Brackwater's `upgrade-removed-settings` takes `to: {id: postgres, engines:
">=16"}`; its first precondition keeps only what the field does not say.

#### 3.3 The tool's `reads`

- `model.monitor_sources(node, brick, sdir)` gives `[(label, host)]`, one
  a source of the tool's seed: `pgwatch`'s `name`, `health-check`'s
  `name`, the host again for the exporter. `monitor_targets` becomes its
  hosts and changes nothing for its callers.
- In `_check_monitors`, for each host that is a node: the product is the
  target brick's `technology.name`, the versions its engine and its pair.
  The tool's engine entry without `reads` is not judged; with `reads` that
  lacks the product, or whose range lacks a version, it is refused:

`<seed file>: node <tool node> runs <brick> <engine>, which reads postgresql >=14 only, and <host> runs postgresql 13; <brick> 4.2 reads it`

- On a pair, `runs postgresql 13 and 19 (an upgrade node: both must be
  read)`. The end names the brick's versions that read them all, or
  `no version of <brick> here does`. A tool that does not read the product
  at all: `which reads no postgresql`.
- `reads` on a brick `monitor_targets` does not know is checked for its
  form only, as W1 §3.1.

#### 3.4 The change check's `engines`

`changes[].end_state[].engines`, optional.

- **`model.check_versions(change, check, bricks)`** gives the versions a
  check is judged on, for the loader and `changes.py` alike: on `to.node`,
  `to.engine`; on `from.node`, `from.engine`; on both when they are one
  node, an in-place upgrade; on another node, its engine and its pair. The
  node is the check's `on`, else `to.node`. The check applies when all are
  in range.
- The loader refuses a change that is not plan-only and has checks but
  none that applies: `gm/answer-key.yaml: changes[<id>].end_state: no
  check applies to this change (<script>: engines >=20, this is 19): it
  could not be judged`.
- `gmctl check` runs nothing for one that does not apply, and prints in
  its place, in order:

`<change id> <script>: not applicable — engines >=15; this is 13 and 19`

- `not applicable` counts as neither present, failed nor error. **A result
  with no other line exits 2**, never 0.

#### 3.5 A tool blind on purpose

`gm/answer-key.yaml`, a top-level key, optional:

```yaml
blind_monitoring:
  - node: exporter-lab      # a monitoring node
    database: lab           # a node it reads, by its seed file's host
    why: lab was built without the option monitoring, so the exporter cannot log in (s10)
```

- Exactly these three keys. `database` is a host `monitor_sources` gives
  for that node; an entry covers every source of the node on that host.
  Refused otherwise, and for a pair written twice.
- **One missing is refused at load, not at the hand-over**: when a fault
  with `option_absent: monitoring` sits on a host the tool reads, or on
  that standby's primary, the blindness is certain.
  `gm/answer-key.yaml: blind_monitoring: no entry for node exporter-lab on
  lab: fault instance s10 (pg-monitoring-option-absent) leaves its login
  without a role`.
- **Two files need entries today**: `aldermoor-centre`, three on `lab`
  (`exporter-lab`, `pgwatch`, `health`), and `fixture-lab`, one. The other
  scenarios have no fault that blinds a tool: a missing scrape target or a
  library not preloaded leaves the tool its data (§4.1).
- The scenario document gains, after "Tooling expectations", a table
  "Monitoring blind on purpose", present when the key is: node, database,
  why.

### W2 §4 — A monitoring tool with no data (chunk 8)

#### 4.1 What counts as data

Asked by `exec_node` as root on the tool's own node, one script a node.

| Tool | Read | Data about a source |
|---|---|---|
| `postgres-exporter` | `http://127.0.0.1:9187/metrics`; every reading asks the database | a sample whose name starts with `pg_`, but for `pg_up`, `pg_exporter_*` and `pg_scrape_collector_*` |
| `pgwatch` | `http://127.0.0.1:9188/metrics`, readings adding up | a sample `pgwatch_*` **with the label `dbname="<source's name>"`**, whatever others, but for `pgwatch_instance_up`; its timestamp, if any, at most ten minutes old |
| `health-check` | `/var/lib/health/results/checks.json` | an item of that `instance`, other than `connection` and `hot_standby_delay`, whose `state` is not `UNKNOWN`; the file's `at` at most ten minutes old |

- *Seen*, login refused then accepted: the exporter gives `pg_up` and
  three `pg_exporter_*` and nothing else, then 510 samples; pgwatch gives
  `pgwatch_instance_up 0` and its own `pgwatch_exporter_*`, which have no
  `dbname`, then its series; every action of `check_postgres` but
  `connection` ends UNKNOWN, then OK, `last_autovacuum` staying UNKNOWN on
  a fresh cluster.
- So `CRITICAL` is data: a threshold passed was read. `connection` says
  only that the database is up; `hot_standby_delay` reads the primary too.
- The label is matched after `{` or `,`: 4.2 also writes `real_dbname`.
- **The ten minutes** are twice the slowest collection, by the node's own
  clock. pgwatch 6.2 keeps the last series of a database it has lost, and
  the page of a health node whose cron stopped stays as it was: old
  readings must not pass for data.
- A source whose host is no node of the game is judged like any other.

#### 4.2 Waiting

One loop inside the node, on one `exec_node` whose limit is the loop's
plus 60 s. It ends as soon as every source is settled.

| Tool | Reads every | Gives up at | A source declared blind is settled |
|---|---|---|---|
| `postgres-exporter` | 5 s | 30 s | by one page that answers and holds no data |
| `pgwatch` | 0.5 s | 75 s | only at 75 s: one reading never decides |
| `health-check` | 5 s | 300 s | by one run at most ten minutes old that covers it, without data |

A source not declared blind is settled by data, or at the end. A declared
one that shows data is settled at once. The nodes are asked one after the
other, in topology order.

#### 4.3 Where it runs

- `tools/gm/monitoring.py` holds the three ways in one table, keyed by
  brick id, and `check(scenario, impl, ldir, docker)`, which returns the
  records of §4.4, their lines and their failures. It imports `base`,
  `model` and `execnode`; only `aging` imports it. W1 §2.3's two tables
  take a line each. Every id of `model.MONITOR_SEEDS` must be in its
  table: a test says so.
- `aging.run_check` calls it **for `--handover-check` only**, right after
  the sealed checks and before the schedulers, with or without scheduler
  nodes, also when a sealed check failed. The early check and a plain
  `gmctl check` do not.
- A failure makes the check exit 1, never 3 ("only too soon"): the code
  there needs no change for it.

#### 4.4 The line and the record

One line a source, among the check's lines:

```
exporter: postgres-exporter has data from db (pg_database_size_bytes)
pgwatch: pgwatch has NO data from db: only pgwatch_instance_up 1, in 75 s
exporter-lab: postgres-exporter has no data from lab, as the answer key says: <why>
health: health-check could not be asked about db: <reason>
```

The source's name is added in brackets when it is not the host:
`from db (source shop)`.

| Case | In `failures` |
|---|---|
| no data, not declared | `<node>: <brick> collects nothing from <host>: <what was seen>` |
| data, declared blind | `<node>: <brick> has data from <host>, and gm/answer-key.yaml says it is blind on purpose` |
| the script could not run, declared or not | `<node>: <brick> could not be asked about <host>: <reason>` |

A tool that does not answer (its port closed, no results file) has no
data: a declared one passes, another fails with that reason.

In `state.yaml`, in the entry this check appends to `handover_checks`,
absent when no node watches a database:

```yaml
monitoring:
  - {node: exporter, brick: postgres-exporter, database: db, source: db,
     data: true, seen: pg_database_size_bytes, blind: false, passed: true}
```

`data` is null when the tool could not be asked; `seen` is one name seen,
or the reason. No metric's value is kept. `status` needs no change: a
failure shows there as the others do.

## Capture W3 (wave 3)

§1 (chunk 9) and §2 (chunk 11) are recorded at the wave's start.

### W3 §3 — The database a test runs on (chunk 10)

Two additions to `tools/brick-test/lib.sh` (W1 §1), so that a test runs on
any version of the PostgreSQL it reads. Chunk 10 writes them and uses them
for `pgwatch`; chunk 11 for `health-check`, `pgbouncer`, `bastion`,
`postgres` and `postgres-exporter`.

| What | Does |
|---|---|
| `kit_reads <brick-id>` | as W1 §1.2, and **exports** `KIT_READS_ENGINE` |
| `kit_pg_seed <image> <engine> <fixture> <copy>` | writes in `<copy>` the `postgresql.conf` `<fixture>` as `<engine>` can read it |

- **The data directory** of a database service in `stack.test.yml` is
  `"/var/lib/postgresql/${KIT_READS_ENGINE:?not set}/data"`, every one of
  them (`health-check` has two). No version is written there.
- **`kit_pg_seed` does what `postgres`' `engine_seed` does**: a setting
  that `postgres --describe-config`, run from `<image>`, does not list is
  commented out, with the reason on its line; where that version's own
  default for `password_encryption` is not `scram-sha-256`, that value is
  added at the end, since the fixtures' `pg_hba.conf` ask for it. The
  default is read in the same listing, not in `brick.yaml`. Every other
  line is unchanged, so on 19 the copy equals the fixture.
- It says with `info` how many settings it commented out. An image that
  gives no listing ends the script, exit 2.
- It is called on a line of its own, after `kit_ready`: in `$( )` its
  exit would not end the script. `<copy>` is in the script's temporary
  folder.
- `pg` is in its name because it knows PostgreSQL alone; another engine
  brings its own function.
- The seed stays `bricks/postgres/tests/fixtures/`'s: no tool's test keeps
  a `postgresql.conf` of its own.

### Who builds what

| Section | Built by | Read by |
|---|---|---|
| W1 §1 | chunk 2 | 5 (the output, the exit codes), 6, 9, 10, 11, 12, 13 (their tests) |
| W1 §2 | chunk 3 | 4, 5, 6 (`go-sbom` reads `engines.py`, never the loader), 8 |
| W1 §3 | chunk 4 | 5 (what it writes and prints), 6, 9, 10, 13 (their files and recipes), 7 (`reads`), 11 (the forms), 12 (the pair's file), 15 (the pages) |
| W2 §1 | chunk 5 | 6 (the recipe, the trial), 9, 10, 13 (their recipes), 12 (`--upgrade-to`: the same steps), 15 (the output) |
| W2 §2 | chunk 6 | 10, 13 (the same conversion, their inventories) |
| W2 §3 | chunk 7 | 8 (`blind_monitoring`, `monitor_sources`), 9 (the option's keys), 10 (`reads`), 15 (the pages) |
| W2 §4 | chunk 8 | 10 (4.2 on 13), 15 (the setup skill) |
| W3 §3 | chunk 10 | 11 (the other five tests) |
