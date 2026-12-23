# v1.4.1 — Interfaces (capture W1)

Status: v4 (2026-12-23), after wave 1's structural review: W1 §3.4 to
§3.8 state chunk 4 as built, and §3.4 and §3.5 what chunk 5 adds (spec
D955, D956). v3 (2026-12-23), after chunk 1's probes: W1 §3.4 says how a file
that cannot be read is met, §3.5 what `inspect` is given (spec D953,
D954). v2 (2026-12-23): §1.2, §1.4 and §1.5, the base check alone is not
a success (spec D952), a correction to chunk 2's kit. v1
(2026-12-23): capture W1 recorded at wave 1's start, before any code
(spec D949, D950, D951). Chunks 2, 3 and 4 build to it.

The [master spec](master-spec.md) and its companions win on behaviour.
This document fixes what they leave to the build: the names, keys, types,
commands and texts that chunk owners share without seeing each other's
code. Nothing here is a chunk's to change: a change is a plan revision,
made by spec-writer. Code cites it as "v1.4.1 capture W1 §3.2".

Read against the wave branch at `0e037d6f`: `tools/gm/model.py` (the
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

| Module | Imported only by | From |
|---|---|---|
| `sources` | `engineadd` | chunk 5 |
| `engineadd` | `__init__` | chunk 5 |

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

### Who builds what

| Section | Built by | Read by |
|---|---|---|
| W1 §1 | chunk 2 | 5 (the output, the exit codes), 6, 9, 10, 11, 12, 13 (their tests) |
| W1 §2 | chunk 3 | 4, 5, 6 (`go-sbom` reads `engines.py`, never the loader), 8 |
| W1 §3 | chunk 4 | 5 (what it writes and prints), 6, 9, 10, 13 (their files and recipes), 7 (`reads`), 11 (the forms), 12 (the pair's file), 15 (the pages) |
