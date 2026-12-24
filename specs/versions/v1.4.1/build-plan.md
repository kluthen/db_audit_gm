# v1.4.1 — Build plan

Status: v12 (2026-12-24): wave 2 gated; G5 is fake-aged, about 40 minutes
in all, by the owner's ruling (D970).
Captures: [interfaces.md](interfaces.md). v1 was **approved by the owner on 2026-12-22 (D937)**; v3
is its re-read against `dev` at `59ed2913`, v1.4 released (D948). G1 and
G2 are cleared.

Written from [master-spec.md](master-spec.md) and
[access-model.md](access-model.md) as approved, [design.md](design.md)
(its cuts and their conditions), [ranges.md](ranges.md) and
[map.md](map.md). It follows the build plan model; this document states
only its deltas. The wave log, `wave-log.md` beside it, is the driver's.

## Read first

- **Every path below was read on `dev` at `59ed2913`.** What v1.4's wave 3
  and release gate changed for this version is in
  [grounding.md](grounding.md#what-v14s-wave-3-and-release-changed);
  `tools/gm/` is as the design measured it.
- **No image was ever built under this design.** The trials that built 15,
  17 and 15-to-17 wrote versions into `brick.yaml`. Chunk 1 opens with
  what nobody has tried; its results are in
  [grounding.md](grounding.md#what-chunk-1s-probes-found).
- **Wave 2 ends on a stop** (G4). The owner sees one version added to
  `postgres-exporter`, from the command to a commit on `dev`, before
  `postgres` is touched. If chunk 6's condition fails, work stops there.
- **Only pure additions leave a brick's version alone.** Converting a
  brick raises it once: `postgres-exporter` 0.3.0 to 0.4.0, `postgres`
  0.9.0 to 0.10.0, `pgwatch` 0.1.3 to 0.2.0, `prometheus` 0.2.4 to 0.3.0.
  Later changes before the release fold into that version. A change
  confined to a brick's `tests/`, and the `additions:` reason of a brick
  without a recipe, raise nothing.
- **A changed `brick.yaml` makes network overviews stale, and a changed
  `scenario.yaml` data registers too**: a chunk that changes one
  recomputes the `generated_from` digests, as earlier versions did.
- **Pins sit in many files.** The search for a brick's version covers the
  whole repository, not only the lists below. A fault lists the brick
  versions it applies to: the new one is added, the old ones stay.
  `docs/gm.md` lines that record a past run keep the version they name;
  `fixture-engines` and `fixture-v04-refusals` keep the `postgres` of
  their own folder.
- **15, 17 and exporter 0.20 are test cases.** No chunk leaves their
  files on `dev`.

## Gates

| Gate | What | Cleared by | Blocks | Status |
|---|---|---|---|---|
| G1 | v1.4 released; `v1.4.1-spec` merged into `dev`; this plan re-read against `dev` as released, its paths, brick versions and the wave 3 changes corrected; the architect's corrections folded in | the owner for the release; the driver for the merge, on the owner's word; spec-writer for the re-read; the architect for its measures | every chunk | cleared 2026-12-23: v1.4 released (D945), the branch merged, the plan re-read (D948) and the architect's corrections folded in; every cut of the design stands |
| G2 | This plan approved, with the master spec's six precisions (section 16, D936) | the owner | every chunk | cleared 2026-12-22 (D937) |
| G3 | Dependency checks. Preflight done 2026-12-22 for pgwatch 4.2.0, pgCluu 4.0-2.pgdg130+1 and plpgsql_check 2.7.15-1.pgdg130+1 (D931). Left, when chunk 9 starts: PostgreSQL 19's exact pin, the newest 19 (`19.0-1` and `19.0-2` were served on 2026-12-23; chunk 1's unpinned build took `19.0-2.pgdg13+1`), and whether PostgreSQL's index still serves the pinned pgaudit and pg_cron of 19 and pg_cron of 13, each the second of the three builds it keeps, so gone after two more; then, before each wave's merge, the post-change check of its rebuilt images and `.tech`. The findings accepted for v1.4 (D944) are reviewed at a brick's first rebuild here, by 2027-02-01 at the latest | security-advisor, called by the driver; the owner if a finding needs accepting | chunk 9's pin; each wave's merge | open |
| G4 | **The stop.** The owner is shown chunk 6's addition: the command's output, the one-file commit, the same commit on a branch of `dev`, a scenario loading on it. The owner is also told two things that need no ruling: 0.20 adds only because the brick was first taught the older way to start the exporter; and in chunk 10, on pgwatch 4.2, a player reading the metrics page by hand leaves a short gap in the graphs | the owner | waves 3 and 4 | cleared 2026-12-24: the owner was shown chunk 6's trial and the two notes ("read and acknowledged") |
| G5 | The scenario on 15 and 17, fake-aged, from a clone's `engines` branch: set up, handed over and judged by the GM agent, which adds both versions itself; the driver applies the known fixes as `player`. About 40 minutes in all, the thirty-minute limit counting from the hand-over, for this run (D970) | wave 4's gate (driver, GM agent) | the release gate | open |
| G6 | `publish-main`, its push and the tag `v1.4.1` | the owner's word | the publication | open |

## Waves

| Wave | Chunks | Waits for | Status |
|---|---|---|---|
| 1 | 1, 2, 3, 4 | G1, G2 | merged into `dev` 2026-12-23 (6a33b0d9) |
| 2 | 5, 17, 6, 7, 8 | wave 1; its gate is followed by G4 | merged into `dev` 2026-12-24 |
| 3 | 9, 10, 11 | wave 2, G4 | planned |
| 4 | 12, 13, 14, 15, 16 | wave 3; its gate holds G5 | planned |

```
G1, G2 ──> wave 1: 1 (probes)
                   2 (the test kit, the published-tree guard)
                   3 (the version code moves out) ──> 4 (one file per version, the pin's release)
wave 1 ──> wave 2: 5 (the command) ──> 17 (its modules) ──> 6 (postgres-exporter, end to end)
                   7 (ranges) ──> 8 (a tool with no data fails the hand-over)
wave 2 ──> G4, the owner's stop
G4 ─────> wave 3: 9 (postgres, 13's tools, 19 pinned)
                  10 (pgwatch, 4.2)
                  9, 10 ──> 11 (the other bricks: reasons, the guard, tests on any database version)
wave 3 ──> wave 4: 12 (in-place upgrades) ──> 14 (PostgreSQL 14 to 18, the faults' runs)
                                          ──> 16 (the whole path, from a clone)
                   13 (prometheus: the measure)
                   15 (the GM's side, the docs)
wave 4 gate (G5) ──> release gate
```

- **In-wave edges**, each a chain of two fixed by the wave's captures:
  1 → 4 (the unit suite with the folder in place), 3 → 4 (`engines.py`'s
  functions), 5 → 17 → 6 (the recipe's keys, the resolver's kinds, the
  test's inputs and outputs; three long, since 17 was inserted with 5
  already merged, and it changes none of what 6 uses), 7 → 8 (the answer-key field), 9 → 11 and 10 → 11
  (the forms of `additions:`; the guard needs both bricks converted; the
  kit's seed, which 10 writes and 9 does not wait for),
  12 → 14 (both may edit `postgres`' test) and 12 → 16 (the pair's file
  and the command's option).
- **Risk first**: chunk 1 measures what the design has not tried; chunk 6
  proves the path on the smallest brick, before the stop.
- Chunks 7 and 8 do not depend on the design's bet and stand if the work
  stops at G4.

## Workflow deltas

- **κ = 2**, driven from the top-level session, as v1.4's.
- **No intent record and no data register for development** (the
  scenarios' registers are game content): no wave preflight by
  documentalist, no data preflight or sync. The driver writes the
  captures into `interfaces.md` beside this plan at each wave's start.
- **The architect's structural review** at every wave gate that changed
  `tools/` or a brick's program.
- **Docker is serialised**: every Docker step under `flock
  /tmp/dbagm-docker.lock`, the long ones under `systemd-inhibit
  --what=sleep:idle:handle-lid-switch`; objects named `v141test-*`; never
  `docker * prune`; a live game is never touched; the VPS is not used.
- **Tests under thirty minutes each**, no real aging anywhere. G5 alone
  counts them from the hand-over (D970).
- **A fake-aged play uses `--test-tail-floor 20m`**: under 17 minutes, the
  early check falls after the hand-over (ISS-024). `smoke-fake-aging.sh`
  keeps its 15m. The driver, not the GM agent, holds the Docker lock
  during a play, or the agent's setup turn does not end (ISS-026).
- **Branches and worktrees**: `v1.4.1-w<n>`, `v1.4.1-c<id>-<slug>`,
  `v1.4.1-rg`, under `/home/bastien/work/db_audit_gm-wt/`, cut from `dev`.
  Never the main checkout, never another worktree, above all
  `research-fake-aging`. Waves merge into `dev` on the owner's word.
- **Shared lists**: `bricks/CATALOGUE.md`, `tools/tests/__init__.py`, `.tech`,
  `scenarios/*/scenario.yaml`, `scenarios/*/README.md`,
  `scenarios/*/gm/network-overview.yaml`,
  `scenarios/*/gm/data-register.yaml`,
  `tools/tests/fixtures/*/scenario.yaml`,
  `tools/tests/fixtures/*/gm/network-overview.yaml`,
  `tools/tests/fixtures/*/gm/data-register.yaml`,
  `tools/tests/fixtures/*/planted/*/gm/data-register.yaml`,
  `faults/*/fault.yaml`, `scenarios/*/faults/*/fault.yaml`,
  `tools/tests/fixtures/*/faults/*/fault.yaml`,
  `tools/tests/fixtures/*/README.md`, `tools/tests/fixtures/*/run-*.sh`,
  `tools/tests/fixtures/calibrate-f10/stack.yml`,
  `partners/shared/nodes.yaml`, `README.md`,
  `tools/tests/bricks-without-recipe.yaml`, `tools/tests/*.sh`; for one
  chunk's lines beside another's work, `tools/tests/test_structure.py`
  (a new module's place) and `tools/tests/test_model.py` (chunks 6 and
  13: the pins they raise, no test); and `tools/gm/model.py`, for chunk
  5's one new function beside `find_definition`: it only adds, and no
  order matters, so chunk 7 may change its own parts meanwhile. Chunk 7
  also writes what its `blind_monitoring` entries bring to
  `aldermoor-centre` and `fixture-lab`: whichever of 6 and 7 merges second
  recomputes the digests. In all the others a chunk changes only its own brick's version, image tag or, in a
  script, the comment that gives a bare `docker build`, which becomes
  `gmctl fit`. **A chunk that raises a brick may change that brick's pin
  in any of these**, whatever its own Shared line names.
- **Size flags** of `chunk-cost plan` (more than eight files, or a large
  reading): chunks 2, 4 to 13 and 15. Most of their files take a
  line or two, or are `model.py`, read in part. No projected peak passes
  the split threshold; 9 and 16 split because their Docker runs are long.
- **Chunk checks**, beyond the model's:
  - `python3 -m unittest discover -s tools/tests -t .` with
    `PYTHONPYCACHEPREFIX` in a scratch directory; `py_compile` on Python
    outside the suites;
  - `sh -n`, and `shellcheck` when installed, on shell files touched;
    every YAML file touched parses;
  - a brick touched: its images and its `tests/run-stack-test.sh`; the
    `postgres` one never across 03:30 UTC;
  - an agent definition touched: both dialects in the same commit, each
    loaded in its tool; `python3 game-mode/publish.py --check-only`;
  - `specs/` touched: `doc-ids lint spec`, `doc-get lint plan`.
- **Wave gate**: the full unit suites; `sh -n` and `py_compile` over every
  file; the wave's brick builds and stack tests; `smoke-monitoring.sh`
  and `smoke-monitoring-v05.sh` from wave 2; from wave 3 `fault-engines-test.sh` on 13 and 19,
  `module-faults-test.sh`, `provider-faults-test.sh`, the
  managed, provider, request and panel stack tests and
  `smoke-fake-aging.sh`; the regression smoke on `bookshop-new-server`;
  G3's post-change check; at wave 4, G5.

## Measurements and hand checks

| Measurement or check | Who runs it | Records |
|---|---|---|
| The six untried points of the master spec, section 15 | chunk 1, in throwaway copies; point 1 is chunk 6 | works or not, and what it changes in this plan |
| The definer fault planted, read present and read fixed on 13 | chunk 1, in a throwaway copy | the form of its planting and check below 16, for chunk 14 |
| The time of one addition: resolve, build, test | chunks 6, 9, 10 | seconds per step |
| One commit, one file; the same commit on `dev`; the clone's update | chunk 6 for the exporter, chunk 16 for `postgres` | the commit's file list; which version won |
| Files changed by `prometheus`' conversion | chunk 13 | the list; any program under `tools/` stops the work |
| Each upgrade's outage | chunks 9 and 12 | seconds |
| `gmctl engine list --newer` | the release gate, step 2 | what is due |

## Chunks

### Chunk 1 — Probes: what the design has not tried

Status: merged (w1, 74f6252c)
Record: c43154fc; results in `grounding.md`, "What chunk 1's probes
found". Exporter 0.20.1 does not build (no `--datasource.*` flags before
0.21: chunk 6); pgwatch 4.2.0 fails 11 of 75 checks (sink serves each
measurement once, extra labels: chunks 10, 8); conditions for chunks 4,
9, 14. Sent to the architect and spec-writer before chunk 4.
Wave: 1
Owner: builder
Depends on: G1, G2
Architecture capture: none
Architecture doc: none
Docker: heavy

- Goal: know, before the first commit that rests on it, whether each
  untried idea holds.
- Scope: in throwaway copies outside the repository: the unit suite with a
  version's file joined to a brick; `postgres-exporter`'s stack test run
  from a published tree with `check-base.sh` put beside it; the exporter's
  0.20 line, Prometheus 3.13 and pgwatch 4.2 started with their brick's
  flags and configuration; the 13-to-19 image once 13 has pgCluu 4.0 and
  plpgsql_check, both in a step skipped for a pair; a script that reads
  `postgres --describe-config` from a built image and reproduces 13's
  hand-written `settings_removed_after`; `pg-definer-path-unpinned` on
  that 13 image, planted without the two grants 13 does not have and
  checked by a session that `check-psql` opens as `postgres` (chunk 14
  says why), with what `check-psql`'s own statements leave there in
  `pg_stat_statements`: below 14 it first lists the databases and grants
  `gm_check` its read rights, as `postgres`, with only the statement log
  turned off. Out: any change to the
  repository's code. A probe that fails is reported with what it changes
  here; one that breaks the design goes to the architect and the owner.
- Changes: `specs/versions/v1.4.1/grounding.md` (a section with the
  results).
- Interfaces: the first design's probes — `specs/versions/v1.4.1/design.md`
- Spec sections: [master spec](master-spec.md#15-to-prove-first)
- Atoms: none
- Done when: each of points 2 to 6, and the definer fault on 13, has a
  result, with the command that gave it and, on a failure, the chunk it
  changes; it is written whether `check-psql`'s statements show on 13 and
  whether they point a player at a fault (if so, chunk 9 hides them).
- Verification: chunk checks.

### Chunk 2 — The test kit, and what a published copy must hold

Status: merged (w1, 29a14e96)
Record: 24509fbf. No deviation from the spec or design. Beyond its lists:
`.claude/skills/scenario-format/templates/brick.yaml` (the new path in a
comment), `bricks/postgres-exporter/tests/fixtures/exporter.conf` (two
comments naming a postgres version). The base check counts as a pass
(W1 §1.2): sent to spec-writer for chunks 9 and 11.
Wave: 1
Owner: builder
Depends on: G1, G2
Architecture capture: W1 §1: the kit's functions (`pass`, `fail`,
`applies`), its three counts and output lines, its inputs
(`GMTEST_ENGINE`, `GMTEST_PAIR`, `GMTEST_READS_ENGINE`) and exit codes;
how it finds each brick's image.
Architecture doc: none
Docker: heavy

- Goal: every brick's test runs from a published copy of the game, and
  says "not applicable" the same way.
- Scope: `check-base.sh` moves to `tools/brick-test/`, with a library
  beside it; all ten stack tests call the new place. The kit works out
  every image a test uses from its `brick.yaml`, and `stack.test.yml`
  takes it from the environment, so raising a brick edits no other
  brick's test: the `docker build` lines of the scripts' headers and the
  messages naming a brick's version go too, a missing image being named
  with its build command. A test builds the published tree and refuses a brick's
  test or a tool that calls a file missing from it. Out: ranges on any
  part of a test (chunks 9, 11); the comments naming the old path in the
  ten `brick.yaml`, which change when each brick is next edited.
- Creates: `tools/brick-test/check-base.sh`, `tools/brick-test/lib.sh`,
  `tools/tests/test_published_tree.py`, `tools/tests/test_brick_kit.py`
- Changes: `tools/tests/check-base.sh` (gone),
  `bricks/api/tests/run-stack-test.sh`,
  `bricks/bastion/tests/run-stack-test.sh`,
  `bricks/grafana/tests/run-stack-test.sh`,
  `bricks/health-check/tests/run-stack-test.sh`,
  `bricks/pgbouncer/tests/run-stack-test.sh`,
  `bricks/pgwatch/tests/run-stack-test.sh`,
  `bricks/postgres/tests/run-stack-test.sh`,
  `bricks/postgres-exporter/tests/run-stack-test.sh`,
  `bricks/prometheus/tests/run-stack-test.sh`,
  `bricks/scheduler/tests/run-stack-test.sh`,
  `bricks/api/tests/stack.test.yml`,
  `bricks/bastion/tests/stack.test.yml`,
  `bricks/grafana/tests/stack.test.yml`,
  `bricks/health-check/tests/stack.test.yml`,
  `bricks/pgbouncer/tests/stack.test.yml`,
  `bricks/pgwatch/tests/stack.test.yml`,
  `bricks/postgres/tests/stack.test.yml`,
  `bricks/postgres-exporter/tests/stack.test.yml`,
  `bricks/prometheus/tests/stack.test.yml`,
  `bricks/scheduler/tests/stack.test.yml`,
  `.claude/skills/scenario-format/SKILL.md` (the script's new place)
- Shared: `tools/tests/__init__.py`
- Interfaces: `game-mode/paths`; the tree builder —
  `game-mode/publish.py`; `find_definition` — `tools/gm/model.py`;
  `build_command` — `tools/gm/fit.py`
- Spec sections: [master spec](master-spec.md#13-structure);
  [ranges](ranges.md#in-the-output)
- Atoms: none
- Done when: no script calls `tools/tests/check-base.sh`; no brick's test
  holds another brick's version, and no `stack.test.yml` a version of any
  brick of ours; the published-tree
  test fails on a planted missing call; a script whose
  every part is "not applicable" does not exit 0, its base check having
  passed or not; the ten bricks'
  versions are unchanged.
- Verification: chunk checks, but only `postgres-exporter`'s and `api`'s
  stack tests are run here; the ten run at the wave gate.

### Chunk 3 — The version code moves out of the loader

Status: merged (w1, c81379c4)
Record: a05e06a2. No deviation. 36 names moved textually unchanged (6
in `base.py`, 30 in `engines.py`), all re-exported by `model.py`;
`IMPORTED_ONLY_BY` empty until chunk 5. Patching `model.<moved name>`
no longer reaches calls made inside `engines`.
Wave: 1
Owner: builder
Depends on: G1, G2
Architecture capture: W1 §2: the names in `base.py` and `engines.py`, what
the loader re-exports, and the allowed order of imports.
Architecture doc: none
Docker: none

- Goal: what a version is has one home, usable without the loader.
- Scope: the six shared helpers to `base.py`, the 30 names of the engine
  code to `engines.py`, unchanged; no caller edited. A test on the order
  of imports. Out: anything else of `model.py`; any behaviour.
- Creates: `tools/gm/base.py`, `tools/gm/engines.py`,
  `tools/tests/test_structure.py`
- Changes: `tools/gm/model.py`
- Shared: `tools/tests/__init__.py`
- Interfaces: the names and their callers —
  `specs/versions/v1.4.1/map.md` (Dependencies)
- Spec sections: [master spec](master-spec.md#13-structure)
- Atoms: none
- Done when: `engines.py` does not import `model`; the moved code is
  textually the same; no other module changed; the import test fails on a
  planted upward import.
- Verification: chunk checks.

### Chunk 4 — One file per version, and the pin's exact release

Status: merged (w1, ee22f3f4)
Record: b85ba14e. Choices where W1 §3 is silent, sent to the architect
(wave gate) and spec-writer: a missing `pair` in a record is not filled;
`show` on a brick without versions prints the tool's version; two
refusals beyond §3.6 (an unquoted release, `pair_release` without
`pair`); an unreadable version file is a missing Definition; writers
refuse what the loader refuses and drop `pair_with` and a default
`built`; `additions:` a commented block in the template. Tests changed
beyond its list: `test_aging.py`, `test_structure.py`, `test_model.py`.
`engines.py` 1186 lines.
Wave: 1
Owner: senior (which pins are accepted or refused decides whether a game
runs on an untested version, and no existing check covers it)
Depends on: chunk 1 (point 2); chunk 3 (capture W1)
Architecture capture: W1 §3: every key of a version's file, `reads`
included, and of `additions:` with its three forms; `proven`'s states; a
pair's file; the pin's `release`, whether `brick_pin` records it, and how
a game's record without it is read; the refusals' texts; what `show` and
`list` print.
Architecture doc: none
Docker: none

- Goal: the loader reads a brick's versions from its `engines/` folder and
  refuses one that is not proven, or not the release a scenario names.
- Scope: `engines.py` reads and writes the files and joins them to the
  brick's data, by one function, in the three places that read
  `brick.yaml`: `check_brick_dir`, `find_definition` and the catalogue; a
  brick with both forms refused, one with a list in `brick.yaml` still
  read; what only PostgreSQL has (`knobs`, `settings_removed_after`,
  `managed`) and an end of life made optional; the fixed list of source
  kinds (`ENGINE_SOURCE_KINDS`) replaced by the brick's own `sources`;
  the recipe's shape checked when present, the block optional for the
  loader; `proven` and `release` as the spec's two tables; pair files
  read beside `pair_with`, the volume-path check included; the release
  recorded in a game's pin, `pair_release` for an upgrade node's second
  version, and an upgrade image's tag naming both releases; `gmctl engine
  list` and `show`; the catalogue's column; the brick template's
  comment naming `check-base.sh`'s new place. Out: `--newer` and `add`
  (chunk 5); the guard on bricks without a recipe (chunk 11); any real
  brick converted.
- Creates: `tools/tests/test_engines.py`,
  `tools/tests/fixtures/fixture-engine-files/` (a brick with a folder, a
  recipe, a pair's file, and one file per state of `proven`)
- Changes: `tools/gm/engines.py`, `tools/gm/model.py`,
  `tools/gm/catalogue.py`, `tools/gm/__init__.py`,
  `tools/gm/render.py`,
  `.claude/skills/scenario-format/templates/brick.yaml`,
  `.claude/skills/scenario-format/templates/scenario.yaml`,
  `tools/tests/test_model.py`, `tools/tests/test_catalogue.py`,
  `tools/tests/test_fit.py`, `tools/tests/test_render.py`
- Shared: `bricks/CATALOGUE.md`, `tools/tests/__init__.py`
- Interfaces: `overview_inputs` — `tools/gm/model.py`; `build_command`,
  which needs no change — `tools/gm/fit.py`
- Spec sections: [master spec](master-spec.md#41-one-file-per-version),
  [4.3](master-spec.md#43-the-recipe),
  [4.4](master-spec.md#44-supported-by-whom),
  [4.5](master-spec.md#45-the-exact-release); item 5
- Atoms: none
- Done when: each row of 4.4's table and each refusal of 4.5 has a test on
  its text; a tool's version file with no PostgreSQL field and no end of
  life loads; a game recorded before this change restarts; adding a file to a brick's folder changes no scenario's
  digest check; every existing scenario and fixture loads as before.
- Verification: chunk checks.

### Chunk 5 — The command: `gmctl engine add`, `test`, `list --newer`

Status: merged (w2, 73e1a3c0)
Record: 885cb9bd. Refusal 11 also looks at configs and secrets, where
`gmctl deploy` puts `dbagm.game` (W2 §1.4 row 11 to correct); git runs
with `core.hooksPath=/dev/null`; `engine test` on a brick without a
recipe runs its stack test with no `needs`; extra files
`tools/gm/catalogue.py`, the `brick.yaml` template, the `publish-main`
skill. Sent to spec-writer and the architect.
Wave: 2
Owner: senior (it commits in someone's repository: no other change may
enter the commit, and a failure must leave nothing)
Depends on: chunks 2, 3, 4
Architecture capture: [W2 §1](interfaces.md#w2-1--the-command-chunk-5):
the resolver's two kinds and what a brick
declares for each; the steps' order and what each leaves on a failure; the
branch rules; the report's content; what `test` records and commits,
for a version proven by a release too; when the brick is read again and
what is put back.
Architecture doc: none
Docker: light

- Goal: one command takes a brick with a recipe from a version's number to
  a tested, committed file.
- Scope: `sources.py` (an APT repository, GitHub releases; the end of
  life, empty when unknown); `engineadd.py` (refuse early, resolve,
  build, inspect, test, commit, report); the brick's inspection script
  given the built image and the current version's, that one built first
  when missing, and kept; with `--release`, for a version a
  release has proven only when the brick's version is newer than the one
  its file records; a replacement changes only the release, packages,
  suffix, end of life, inspection and `proven`, and keeps the rest;
  `test`; `list --newer`, its query and its text here since `engines.py`
  never calls the publishers; **the brick read again by `find_definition`
  after each write**, a missing item being a failure like any other, and a
  brick that already has one refused before anything is written; the two
  functions that remove and restore a version's file, in `engines.py`, the
  folder's only writer, and its writers' docstring corrected (they check
  one file, not the brick); the build arguments' refused names (capture
  W1 §3.5); the recipe's two optional keys, `reads` and `note` (W2 §1.3);
  one function in `model.py` that finds a brick by its id alone,
  used by the command, `gmctl engine show` and `lib.sh`, which each write
  it today, the kit's texts unchanged; the branch `engines` from `main`, refused when behind;
  an interrupted run's file replaced; `publish.py`'s refusal when a
  version "by release" does not record the brick's version. A test refuses a brick's or a
  product's name in both files. Out: `--upgrade-to` (chunk 12); pushing.
- Creates: `tools/gm/sources.py`, `tools/gm/engineadd.py`,
  `tools/tests/test_sources.py`, `tools/tests/test_engineadd.py`,
  `tools/tests/fixtures/publisher-indexes/`
- Changes: `tools/gm/__init__.py`, `tools/gm/engines.py`,
  `tools/tests/test_engines.py`, `tools/brick-test/lib.sh`,
  `game-mode/publish.py`, `tools/tests/test_publish_main.py`
- Shared: `tools/tests/__init__.py`, `tools/tests/test_structure.py`,
  `tools/gm/model.py`
- Interfaces: `build_command` — `tools/gm/fit.py`; the version's file —
  chunk 4; the test's inputs and outputs — chunk 2
- Spec sections: [master spec](master-spec.md#5-the-command),
  [4.6](master-spec.md#46-postgresql-19-is-pinned-and-updated-on-purpose),
  [6.1](master-spec.md#61-where-it-commits);
  [access model](access-model.md#4-when-it-is-refused); items 5, 12
- Atoms: none
- Done when: in temporary repositories, with the build and the test
  replaced: every refusal of 5.1 leaves the tree and the branch as they
  were; a failure at each step leaves no file and no commit; a file the
  writer accepts and the loader refuses (a wrong count of numbers, an
  unknown source, another version's suffix) is a failure, and a replaced
  file comes back byte for byte; `engineadd.py` writes nothing in
  `engines/` itself; an argument named `IMAGE` is refused; the commit
  holds one file while other files are modified and staged; on `main` it
  lands on `engines`, and a failure goes back to `main` and leaves no
  branch it created; a leftover without `proven` is replaced; an added
  tool's file has the `reads` of its recipe; `test` commits a raised
  brick's version by release and commits nothing when the file already
  names this brick version; a planted brick with a recipe is accepted with no other file
  changed; replacing the current version keeps `status: current`,
  `managed` and its notes, and is refused when the brick was not raised; `sources.py` reads recorded indexes of PostgreSQL, MySQL and
  the exporter.
- Verification: chunk checks; one resolve of each kind against the real
  publishers, by hand.

### Chunk 6 — `postgres-exporter`, end to end

Status: merged (w2, e037f6d8)
Record: 0fe7fb2f. None from the spec; outside its lists, in the brick's
`tests/` only: `stack.test.yml`'s data directory follows the version
tested, a `tests/fixtures/postgresql.conf` (the `postgres` seed fails
on 13), the two wait events looked for in the server program (no
`pg_wait_events` before 17).
Wave: 2
Owner: builder
Depends on: chunks 1, 2, 4; chunk 5 (capture W2); chunk 17
Architecture capture:
[W2 §2](interfaces.md#w2-2--postgres-exporter-and-go-sbom-chunk-6): the
exporter's recipe; what `go-sbom` reads
from a version's file and the names of its inventories.
Architecture doc: none
Docker: heavy

- Goal: the whole path holds on the smallest brick, from a published copy
  to a commit on `dev`.
- Scope: the brick's `engines/` and recipe (its range from `>=0.20`, the
  oldest line tried; its `reads` and `note`); its Dockerfile's
  version and checksum as arguments with no default; **the data source
  passed as the version takes it**: 0.20 has neither `--datasource.uri`
  nor `--datasource.pass-file`. The Dockerfile reads the program's
  `--help` and records the form, as it does for the collectors: flags when
  both are listed, else the variables `DATA_SOURCE_URI` and
  `DATA_SOURCE_PASS_FILE`; `exporter-conf` follows it, and 0.21 keeps
  today's exact command line and environment. Its test on any
  version of itself and any database version, its two checks of the flags
  asking for the form the image recorded, with no range; `go-sbom` reading the folder,
  by `load_brick` and without the loader,
  for every brick that has one. Then the trial, in a clone of a published
  tree: `gmctl engine add postgres-exporter 0.20`, a scenario pinned to
  it, the commit carried onto a branch of `dev`, the failures of item 5.
  On that branch the trial then completes the version as we would (master
  spec 6.3), **in a second commit**: `gmctl catalogue` and `go-sbom
  generate`. The command never touches the catalogue (W2 §1.7).
  **If the trial cannot be made to pass, stop**: G4 is a stop, not a
  formality. Out: keeping 0.20.
- Creates: `bricks/postgres-exporter/engines/0.21.yaml`,
  `tools/tests/engine-add-test.sh` (the trial, by brick and version)
- Changes: `bricks/postgres-exporter/brick.yaml`,
  `bricks/postgres-exporter/Dockerfile`,
  `bricks/postgres-exporter/rootfs/usr/local/lib/gm/exporter-conf`,
  `bricks/postgres-exporter/rootfs/etc/s6-overlay/s6-rc.d/postgres-exporter/run`
  (its comment),
  `bricks/postgres-exporter/docs/gm.md`,
  `bricks/postgres-exporter/tests/run-stack-test.sh`,
  `bricks/postgres-exporter/sbom/postgres_exporter.cdx.json`,
  `tools/go-sbom`, `tools/tests/test_go_sbom.py`
- Shared: `tools/tests/test_model.py`, `bricks/CATALOGUE.md`, `.tech`, `README.md`,
  `scenarios/*/scenario.yaml`,
  `scenarios/*/README.md`, `scenarios/*/gm/network-overview.yaml`,
  `scenarios/*/gm/data-register.yaml`,
  `tools/tests/fixtures/*/scenario.yaml`,
  `tools/tests/fixtures/*/README.md`, `tools/tests/fixtures/*/run-*.sh`,
  `tools/tests/fixtures/*/gm/network-overview.yaml`,
  `tools/tests/fixtures/*/gm/data-register.yaml`, `tools/tests/*.sh`
- Interfaces: the command — chunk 5; the kit — chunk 2
- Spec sections: [master spec](master-spec.md#15-to-prove-first),
  [4.3](master-spec.md#43-the-recipe),
  [6.2](master-spec.md#62-the-request-goes-to-dev),
  [6.3](master-spec.md#63-we-complete-it); items 4, 5
- Atoms: none
- Done when: from the clone, one command gives one commit of one file; a
  scenario naming 0.20's release loads, and is refused when the release
  differs; the commit applies to `dev` as one file; there, `gmctl
  catalogue --check` and `go-sbom check` fail on that commit and pass
  after the second one, which holds the catalogue and the inventory alone;
  the clone's catalogue is untouched; the exporter 0.21
  runs with the arguments and environment it has today; the Dockerfile fails
  without arguments and holds no version or checksum; `go-sbom check`
  fails when 0.20's file has no inventory.
- Verification: chunk checks; `engine-add-test.sh`, its output kept for G4.

### Chunk 7 — Version ranges in the loader

Status: merged (w2, cc72f71b)
Record: 31e3cbbd. Fault and domain ranges judge only the version
handed over; both versions of a pair node count for the
option, `reads` and the change check (confirmed, D961). The two
scenario documents' new table was filled by hand, regenerated at the
wave gate.
Wave: 2
Owner: builder
Depends on: chunk 4
Architecture capture:
[W2 §3](interfaces.md#w2-3--ranges-in-the-loader-chunk-7): the option's
`engines` and `pairs`, the
fault's `to`, how the tool's `reads` is enforced, the change check's
`engines`; the
refusals and the "not applicable" line; the answer key's field for a tool
that is blind on purpose (chunk 8).
Architecture doc: none
Docker: none

- Goal: what goes into a game is refused outside its range, and what only
  observes says it does not apply.
- Scope: the four forms, read by `engines.py`'s one function; a change
  with no applicable check refused; both versions of an upgrade node
  counted for an option, a tool's `reads` and a change check, not for a
  fault or a domain (W2 §3's table); the answer key's field `blind_monitoring`, its shape and its
  refusals, one missing where a fault leaves the option `monitoring` out
  included, so its entries in `aldermoor-centre` (three) and `fixture-lab`
  (one), with the scenario documents and digests that follow, and its
  table in the scenario document's template; `monitor_sources`, each
  source's name beside its host. An option's range is read
  from `brick.yaml` when it has one, else from today's table, which chunk
  9 removes. The brick template's comments also take the recipe's `reads`
  and `note` (W2 §1.3). Out: business processes and module files (first use).
- Changes: `tools/gm/model.py`, `tools/gm/changes.py`,
  `tools/gm/checks.py`, `tools/tests/test_model.py`,
  `tools/tests/test_changes.py`, `tools/tests/test_checks.py`,
  `tools/tests/test_monitoring_v05.py`,
  `scenarios/brackwater-cycles-upgrade/faults/upgrade-removed-settings/fault.yaml`,
  `scenarios/aldermoor-centre/gm/answer-key.yaml`,
  `tools/tests/fixtures/fixture-lab/gm/answer-key.yaml`,
  `.claude/skills/scenario-document/template.md`,
  `.claude/skills/scenario-format/templates/brick.yaml`,
  `.claude/skills/scenario-format/templates/fault.yaml`,
  `.claude/skills/scenario-format/templates/answer-key.yaml`
- Shared: `scenarios/*/README.md`, `scenarios/*/gm/network-overview.yaml`,
  `scenarios/*/gm/data-register.yaml`,
  `tools/tests/fixtures/*/README.md`
- Interfaces: `engine_in_range` — chunk 3; `monitor_targets` —
  `tools/gm/model.py`
- Spec sections: [master spec](master-spec.md#8-version-ranges);
  [ranges](ranges.md#where-the-field-goes); items 5, 10
- Atoms: none
- Done when: one planted case per form is refused or reported with its
  range and the version met; "not applicable" never makes a check run
  green alone; Brackwater's fault states its target as `to`; every
  scenario and fixture loads, and `aldermoor-centre` is refused with one
  `blind_monitoring` entry taken out.
- Verification: chunk checks.

### Chunk 8 — A monitoring tool with no data fails the hand-over

Status: merged (w2, a14334ed)
Record: 137cbdff. None. pgwatch 6.2 on a 13 node seen to fail the check
on 2026-12-23 (only `pgwatch_instance_up 1`, in 75 s).
Wave: 2
Owner: builder
Depends on: chunk 7 (capture W2)
Architecture capture:
[W2 §4](interfaces.md#w2-4--a-monitoring-tool-with-no-data-chunk-8): for
each of the three tools, what counts as
data from a database (not that the tool or the database is up); where the
check runs in the hand-over; its line and its record in `state.yaml`.
Architecture doc: none
Docker: heavy

- Goal: a game is not handed over with a monitoring tool that silently
  collects nothing.
- Scope: at `gmctl check --handover-check`, for each database a
  `postgres-exporter`, `pgwatch` or `health-check` node reads, the check
  asks the tool, on its own node, for data about it; none fails the
  hand-over unless the answer key says the tool is blind on purpose, and
  then data fails it. It runs after the sealed checks, waits one
  collection interval at most (five minutes for `health-check`, 75 s for
  `pgwatch`, 30 s for the exporter), and prints which tool and database.
  **For `pgwatch`, data is any `pgwatch_*` series with that source's
  `dbname` but `pgwatch_instance_up`, whatever other labels it carries.**
  Readings more than ten minutes old are no data (`pgwatch`,
  `health-check`). `pgwatch`'s page is read by one loop inside
  the node, every 0.5 s, the series seen adding up; the loop stops once
  every source has shown data and gives up at 75 s. One reading never
  decides: 4.2 empties its page each time anyone reads it. The samples
  Prometheus misses in that minute are accepted. The three tools' ways of asking sit in
  one table; the module imports neither `aging` nor `checks`. The early
  check does not run it. Out:
  the players' validators, unchanged; `prometheus` and `grafana`, whose
  silence is a planted fault's business.
- Creates: `tools/gm/monitoring.py`, `tools/tests/test_monitoring_data.py`
- Changes: `tools/gm/aging.py`, `tools/tests/test_aging.py`,
  `tools/tests/smoke-monitoring.sh`, `tools/tests/smoke-monitoring-v05.sh`
- Shared: `tools/tests/__init__.py`, `tools/tests/test_structure.py`
- Interfaces: `monitor_sources` and the answer key's field — chunk 7
- Spec sections: [master spec](master-spec.md#7-what-is-proven-and-when);
  item 11
- Atoms: none
- Done when: each of the three tools passes on a healthy database and
  fails when its login is refused; a page that gives each series once, as
  4.2's, passes in a unit test; pgwatch 6.2 watching a 13 node was
  seen to fail it once, recorded (chunk 10 makes that pin refused); a
  scenario declaring the tool blind passes with no data and
  fails with some; a page of old readings fails; of the ten scenarios only
  `aldermoor-centre` declares any (chunk 7), or the chunk lists which
  others must and why.
- Verification: chunk checks; `smoke-monitoring.sh`,
  `smoke-monitoring-v05.sh`.

### Chunk 9 — `postgres`: its versions as files, 13's tools, 19 pinned

Status: planned
Wave: 3
Owner: builder
Depends on: G4; G3 (19's pin); chunks 1, 5, 6, 7
Architecture capture: W3 §1: the recipe; the inspection script's output;
the build step skipped for a pair; the option's range; the ranges of the
stack test's two bound parts.
Architecture doc: none
Docker: heavy

- Goal: 15 and 17 are added with nothing typed, 13 has its missing tools,
  and 19 names its exact release.
- Scope: `engines/13.yaml`, `19.yaml` and `13-19.yaml`, all "by release";
  the recipe for 13 to 19, so that 19 can be updated by it;
  `additions/inspect`; pgCluu 4.0 (its CGI and
  Apache files deleted) and plpgsql_check 2.7.15 on 13, both kept out of
  a pair, whose build step asserts that both are absent; `additions/inspect`
  reading two images, and printing no removed setting when they are the
  same; 19's server and packages at exact pins; the option's range,
  `OPTION_ENGINES` gone; 19's end of life corrected to 2031-11-19; the
  pages that say 13 has neither tool; `check-psql`'s own statements below
  14 kept out of `pg_stat_statements`, both the session that grants and
  the call that lists the databases opening with
  `pg_stat_statements.track=none` (chunk 1 saw them on 13; the remedy is
  untried; the rest of ISS-027 stays open); `model.py`'s `_range_text`
  gone, its callers using `engines.range_text`; the stack test reading its
  version from `gmctl engine show`, no longer from `brick.yaml`, **in the
  commit that moves the versions to files**; then made general, with a
  range on its two bound parts. Then the trial of chunk 6 for 15 and 17,
  neither kept. Out: `--upgrade-to` (chunk 12); 14, 16 and 18 (chunk 14);
  the test's `engine_seed` and `tools/brick-test/lib.sh` (chunks 10, 11).
- Creates: `bricks/postgres/engines/13.yaml`,
  `bricks/postgres/engines/19.yaml`, `bricks/postgres/engines/13-19.yaml`,
  `bricks/postgres/additions/inspect`
- Changes: `bricks/postgres/brick.yaml`, `bricks/postgres/Dockerfile`,
  `bricks/postgres/docs/gm.md`, `bricks/postgres/docs/player.md`,
  `bricks/postgres/rootfs/usr/local/lib/gm/check-psql`,
  `bricks/postgres/tests/run-stack-test.sh`, `tools/gm/model.py`,
  `tools/tests/test_model.py`, `tools/tests/test_fit.py`,
  `tools/tests/test_deploy.py`, `tools/tests/test_brick_docs.py`; its pins,
  where a suite does not follow the catalogue: `tools/tests/test_changes.py`,
  `tools/tests/test_checks.py`, `tools/tests/test_cleanrestart.py`,
  `tools/tests/test_coherence.py`, `tools/tests/test_localimpl.py`,
  `tools/tests/test_managed.py`, `tools/tests/test_mapping.py`
- Shared: `bricks/CATALOGUE.md`, `.tech`, `README.md`,
  `partners/shared/nodes.yaml`, `faults/*/fault.yaml`,
  `scenarios/*/faults/*/fault.yaml`,
  `tools/tests/fixtures/*/faults/*/fault.yaml`,
  `scenarios/*/scenario.yaml`, `scenarios/*/README.md`,
  `scenarios/*/gm/network-overview.yaml`,
  `scenarios/*/gm/data-register.yaml`,
  `tools/tests/fixtures/*/scenario.yaml`,
  `tools/tests/fixtures/*/README.md`, `tools/tests/fixtures/*/run-*.sh`,
  `tools/tests/fixtures/*/gm/network-overview.yaml`,
  `tools/tests/fixtures/*/gm/data-register.yaml`,
  `tools/tests/fixtures/*/planted/*/gm/data-register.yaml`,
  `tools/tests/*.sh` (`fault-engines-test.sh`'s header names a 0.8.0
  image and a `build.sh` that does not exist)
- Interfaces: `tools/tests/engine-add-test.sh` — chunk 6; the forms of ranges — chunk 7
- Spec sections: [master spec](master-spec.md#9-postgresql-13s-tools),
  [4.6](master-spec.md#46-postgresql-19-is-pinned-and-updated-on-purpose),
  [10](master-spec.md#10-upgrades);
  [ranges](ranges.md#what-needs-a-range-now); items 1, 7, 8, 10
- Atoms: none
- Done when: the three existing images build from the files, 13-to-19
  without pgCluu or plpgsql_check; the stack test passes on 13, 19 and
  13-to-19, and on 15 and 17 as added by the command; no literal major
  decides a check that is not bound to it, and `applies` guards the two
  parts of ranges.md alone; pgCluu's report and
  plpgsql_check work on 13; on 13, a call of `check-psql` leaves none of
  its own statements in `pg_stat_statements`, a check of the stack test;
  no `OPTION_ENGINES` left, and no copy of `engines.range_text` in
  `model.py`; the build without
  arguments fails; 19 resolves through the recipe; `13.yaml` has no
  `pair_with`, its pair being `13-19.yaml`.
- Verification: chunk checks; `engine-add-test.sh` for 15 and 17.
- Split rule: 9a the files, the recipe, the inspection, the Dockerfile,
  the stack test's reading of `engine show`, the pins and the docs; 9b
  the stack test made general and the trial.

### Chunk 10 — `pgwatch`, and 4.2 for PostgreSQL 13

Status: planned
Wave: 3
Owner: builder
Depends on: G4; chunks 5, 6, 7, 8
Architecture capture:
[W3 §3](interfaces.md#w3-3--the-database-a-test-runs-on-chunk-10): the
version of the database read, given to `stack.test.yml`; the seed made fit
for it.
Architecture doc: none
Docker: heavy

- Goal: a 13 server has a pgwatch that reads it, added by the command and
  completed as a proposed version would be.
- Scope: the brick converted as chunk 6's; `reads` on both versions, from
  the recipe (6.2 from 14, 4.2 from 11); **its programs made fit for 4.2, which empties its
  metrics page each time anyone reads it**, so that Prometheus is its only
  regular reader. On both versions the health check and the validator test
  that the port accepts a connection, and never read the page (the health
  check reads it every 10 s today). `gm-restart-pgwatch` accepts a series
  with more labels and a timestamp (4.2 adds `real_dbname` and `sys_id`),
  and adds up its readings. The player's page says that on 4.2 a reading
  by hand takes those values from Prometheus until the next collection.
  **The kit first** (W3 §3), then its test on any database version, its
  data directory and seed following it, with the web
  interface's flag and closed port asserted on every version; 4.2 added by
  `gmctl engine add` on the chunk's own branch, once the converted brick
  is committed, at the checksum of the master spec, then its
  inventory and the catalogue in a second commit, and the inventory's path
  added by hand to `.tech`'s `lockfiles`; the GM's page.
  `engine-add-test.sh` is not run: it needs a scenario with the brick and
  no generated handout, and `aldermoor-centre` has both. Out: `.tech`'s
  entry on 4.2, which the security-advisor writes at the wave gate with the
  review date; the other bricks' tests (chunk 11).
- Creates: `bricks/pgwatch/engines/6.2.yaml`,
  `bricks/pgwatch/engines/4.2.yaml`, `bricks/pgwatch/sbom/pgwatch-4.2.cdx.json`
- Changes: `bricks/pgwatch/brick.yaml`, `bricks/pgwatch/Dockerfile`,
  `bricks/pgwatch/rootfs/usr/local/lib/gm/healthcheck`,
  `bricks/pgwatch/validator/validate.sh`,
  `bricks/pgwatch/rootfs/usr/local/sbin/gm-restart-pgwatch`,
  `bricks/pgwatch/rootfs/etc/motd`, `bricks/pgwatch/docs/player.md`,
  `bricks/pgwatch/docs/gm.md`, `bricks/pgwatch/tests/run-stack-test.sh`,
  `bricks/pgwatch/tests/stack.test.yml`,
  `bricks/pgwatch/sbom/pgwatch.cdx.json`,
  `tools/brick-test/lib.sh`, `tools/tests/test_brick_kit.py`
- Shared: `bricks/CATALOGUE.md`, `.tech`, `README.md`, `scenarios/*/scenario.yaml`,
  `scenarios/*/README.md`, `scenarios/*/gm/network-overview.yaml`,
  `scenarios/*/gm/data-register.yaml`,
  `tools/tests/fixtures/*/scenario.yaml`,
  `tools/tests/fixtures/*/README.md`,
  `tools/tests/fixtures/*/gm/network-overview.yaml`,
  `tools/tests/fixtures/*/gm/data-register.yaml`, `tools/tests/*.sh`
- Interfaces: `go-sbom` on a folder — chunk 6; `engine_seed`, what the
  kit's seed generalises — `bricks/postgres/tests/run-stack-test.sh`; the
  dashboard's series — `bricks/grafana/companion/pgwatch.json`
- Spec sections: [master spec](master-spec.md#9-postgresql-13s-tools),
  [6.3](master-spec.md#63-we-complete-it); item 7
- Atoms: none
- Done when: 4.2's test passes on 13 and 6.2's on 19, neither naming a
  version of PostgreSQL in its data directory or keeping a seed of its
  own; the command's commit holds `engines/4.2.yaml` alone, `gmctl
  catalogue --check` and `go-sbom check` failing on it and passing after
  the second; `.tech` lists the new inventory; a scenario on 4.2's release
  loads; 4.2 watching a 13
  node passes the hand-over check; every series the
  Grafana dashboard reads is present **in Prometheus** over ten minutes, on
  13 with 4.2 and the health check running (pgwatch's own page does not
  show it); a scenario with 6.2
  watching 13 is refused; nothing answers on the web interface's port on
  either version.
- Verification: chunk checks.

### Chunk 11 — The other bricks: their reasons, the guard, any database version

Status: planned
Wave: 3
Owner: builder
Depends on: G4; chunks 2, 4; chunks 9, 10 (capture W3)
Architecture capture: W3 §2: the forms `none` and `not_yet`; the guard's
list, its fields and its three refusals.
Architecture doc: none
Docker: heavy

- Goal: no brick, today's or a new one, goes without a recipe unless the
  owner has said so.
- Scope: `none` for `scheduler`, `api` and `bastion`, `not_yet` for
  `grafana`, `pgbouncer` and `health-check`, with their reasons; the
  guard and its list, with one temporary entry, `prometheus`, whose
  `brick.yaml` says `not_yet: "converted in chunk 13"` and which rests on
  this plan's approval; the brick
  template, the folder layout and the checklist carrying the requirement;
  `health-check`'s, `pgbouncer`'s and `bastion`'s tests on any database
  version, their data directories and seeds by chunk 10's kit (W3 §3);
  **the two other answers to the same need gone**: `postgres`' test drops
  its `engine_seed` for the kit's, and `postgres-exporter`'s its own
  `postgresql.conf` and its export of `KIT_READS_ENGINE`. Out: a recipe
  for any of the six; `api`'s and `prometheus`' tests, which run on the
  default database version alone.
- Creates: `tools/tests/test_brick_recipes.py`,
  `tools/tests/bricks-without-recipe.yaml`
- Changes: `bricks/api/brick.yaml`, `bricks/bastion/brick.yaml`,
  `bricks/grafana/brick.yaml`, `bricks/health-check/brick.yaml`,
  `bricks/pgbouncer/brick.yaml`, `bricks/prometheus/brick.yaml`,
  `bricks/scheduler/brick.yaml`,
  `bricks/bastion/tests/run-stack-test.sh`,
  `bricks/bastion/tests/stack.test.yml`,
  `bricks/health-check/tests/run-stack-test.sh`,
  `bricks/health-check/tests/stack.test.yml`,
  `bricks/pgbouncer/tests/run-stack-test.sh`,
  `bricks/pgbouncer/tests/stack.test.yml`,
  `bricks/postgres/tests/run-stack-test.sh`,
  `bricks/postgres-exporter/tests/run-stack-test.sh`,
  `bricks/postgres-exporter/tests/fixtures/postgresql.conf` (gone),
  `.claude/skills/scenario-format/SKILL.md`,
  `.claude/skills/scenario-format/templates/brick.yaml`,
  `.claude/skills/scenario-format/templates/layouts.md`
- Shared: `tools/tests/__init__.py`,
  `scenarios/*/gm/network-overview.yaml`,
  `tools/tests/fixtures/*/gm/network-overview.yaml`
- Interfaces: the shape check of `additions:` — chunk 4; `kit_reads`,
  `kit_pg_seed` — chunk 10
- Spec sections:
  [master spec](master-spec.md#47-a-new-brick-comes-with-its-recipe);
  [ranges](ranges.md#what-needs-a-range-now); items 10, 12
- Atoms: none
- Done when: the guard refuses a planted brick stating nothing, one
  stating a reason without being on the list, an entry without its
  decision, and an entry whose brick has a recipe; every fixture's brick
  still loads without the block; `gmctl engine list` prints the reasons; the three tests pass on 13 and on 19, none calling `applies`;
  `postgres`' and `postgres-exporter`'s tests pass on both too, and no
  brick's test filters a seed itself; no
  brick's version moved.
- Verification: chunk checks.

### Chunk 12 — In-place upgrades between added versions

Status: planned
Wave: 4
Owner: builder
Depends on: chunks 5, 9
Architecture capture: W4 §1: `--upgrade-to` and what it refuses; the pair
file it writes and when that file stops holding; how the run fits the
command's shared steps: a third kind beside `add` and `test`, with no test
for a pair in the shared part, which gives itself **everything that means
"a version" there today**: the file's name, the log's, the writer and the
version chosen after it, the undo (`undo_file` removes or restores by the
engine: 15's file, not the pair's), the proof the commit quotes
(`commit` reads the engine's), the test's environment (`GMTEST_PAIR` is
None) and the report's scenario line; the report's module, its rows in
[W1 §2.3](interfaces.md#23-the-order-of-imports) and
[W2 §1.1](interfaces.md#11-who-does-what).
Architecture doc: none
Docker: heavy

- Goal: `gmctl engine add postgres 15 --upgrade-to 17` gives an image the
  players can upgrade in place.
- Scope: first, a pure move: `engineadd.py`'s report (`_lacks`, `_tools`,
  `_databases`, `_faults`) to `enginereport.py`, as chunk 17's, before the
  third kind is written. Then the option; the pair's file, holding only at both releases;
  `pair_with`, already refused in a version's file (chunk 4), gone from
  the list form too, with its fixture and template. **The joined data
  keeps its `pair_with`**, filled from the pairs' files: the kit, `list`,
  `show` and the volumes' check read it. The brick is read again after
  the pair's file is written, as chunk 5 does for a version's; **a pair
  by release renewed on a raised brick**, staying by release, as
  `publish.py` tells one to (W2 §1.11); a replacement's end of life kept
  when the publisher gives no date (W2 §1.6); the
  test's upgrade part on any pair, its checksum part bound to its range.
  Out: a standby or the PL/pgSQL option on an upgrade node.
- Creates: `tools/gm/enginereport.py`
- Changes: `tools/gm/engineadd.py`, `tools/gm/engines.py`,
  `tools/gm/model.py`, `tools/gm/__init__.py`,
  `tools/tests/test_engineadd.py`, `tools/tests/test_engines.py`,
  `tools/tests/test_model.py`, `tools/tests/test_publish_main.py`,
  `bricks/postgres/tests/run-stack-test.sh`,
  `tools/tests/fixtures/fixture-engines/bricks/postgres/brick.yaml`,
  `.claude/skills/scenario-format/templates/brick.yaml`
- Shared: `tools/tests/test_structure.py`
- Interfaces: `bricks/postgres/rootfs/usr/local/sbin/gm-pg-upgrade`,
  `bricks/postgres/rootfs/usr/local/sbin/gm-pg-switch`;
  `bricks/postgres/engines/13-19.yaml` — chunk 9
- Spec sections: [master spec](master-spec.md#10-upgrades),
  [4.6](master-spec.md#46-postgresql-19-is-pinned-and-updated-on-purpose);
  items 3, 8
- Atoms: none
- Done when: 13-to-19 and 15-to-17 pass the test, the second as added by
  the command; **a pair run that fails, new or renewing, leaves `15.yaml`
  and `17.yaml` byte for byte**, and the pair's file as it was or absent;
  the pair's commit message quotes the pair's proof, and the scenario line
  names the pair; replacing 15's release makes the pair refused, with the
  command that renews it; in temporary repositories, a pair by release on
  a raised brick is renewed as one, and is refused when the brick was not
  raised; replacing a release while the end-of-life publisher is silent
  keeps the date, and a new file gets null; `publish.py`'s check is tested
  on a pair's file made by `engines.write_pair_file`; `engineadd.py` is
  under 800 lines and holds no function of the report's four;
  `enginereport.py` has its rows in both tables of `test_structure.py`, and
  the guards on names and on writes read it.
- Verification: chunk checks.

### Chunk 13 — `prometheus`: the measure of the objective

Status: planned
Wave: 4
Owner: builder
Depends on: chunks 6, 9, 10, 11
Architecture capture: none
Architecture doc: none
Docker: heavy

- Goal: show that a brick joins `engine add` by data alone.
- Scope: the brick converted as chunk 6's; its entry leaves the guard's
  list; an older line added in a clone and not kept. **If a program under
  `tools/` has to change, stop and report**: do not change it. Out: any
  improvement noticed in the command, reported instead.
- Creates: `bricks/prometheus/engines/3.16.yaml`
- Changes: `bricks/prometheus/brick.yaml`, `bricks/prometheus/Dockerfile`,
  `bricks/prometheus/docs/gm.md`,
  `bricks/prometheus/tests/run-stack-test.sh`,
  `bricks/prometheus/sbom/prometheus.cdx.json`,
  `bricks/prometheus/sbom/promtool.cdx.json`,
  `tools/tests/test_render.py` (its pins)
- Shared: `tools/tests/test_model.py`, `bricks/CATALOGUE.md`, `.tech`, `README.md`,
  `faults/*/fault.yaml`,
  `scenarios/*/scenario.yaml`, `scenarios/*/README.md`,
  `scenarios/*/gm/network-overview.yaml`,
  `scenarios/*/gm/data-register.yaml`,
  `tools/tests/fixtures/*/scenario.yaml`,
  `tools/tests/fixtures/*/README.md`, `tools/tests/fixtures/*/run-*.sh`,
  `tools/tests/fixtures/*/gm/network-overview.yaml`,
  `tools/tests/fixtures/*/gm/data-register.yaml`,
  `tools/tests/bricks-without-recipe.yaml`, `tools/tests/*.sh`
- Interfaces: `tools/tests/engine-add-test.sh` — chunk 6
- Spec sections: [master spec](master-spec.md#14-definition-of-done);
  item 6
- Atoms: none
- Done when: the commit changes no program under `tools/` (pins in tests
  and test scripts are data); an older line is added from a clone by the
  command.
- Verification: chunk checks; `engine-add-test.sh`.

### Chunk 14 — PostgreSQL 14 to 18, and the faults' runs

Status: planned
Wave: 4
Owner: builder
Depends on: chunk 1 (the definer fault on 13); chunk 9; chunk 12 (capture W4)
Architecture capture: W4 §3: `pg-definer-path-unpinned` below 16, its
planting and its check's session, from chunk 1's probe.
Architecture doc: none
Docker: heavy

- Goal: know that the brick, fake aging and the faults hold on the majors
  between 13 and 19.
- Scope: in a throwaway branch, 14, 16 and 18 added and tested, with 15
  and 17; fake aging on the five; the module's two faults ranged `>=13`,
  seen planted and fixed on 13 and 17; the three faults about moves seen
  planted on 13; the fault runner taking a group of mixed ranges.
  **`pg-definer-path-unpinned` cannot run on 13 as v1.4 shipped it**: it
  grants with `WITH INHERIT FALSE, SET TRUE` (from 16) and `SET ON
  PARAMETER` (from 15), and its check asks `pg_has_role(…, 'SET')` (from
  16). It gains a second form below 16, where `check-psql` already
  connects as `postgres` and needs neither grant (chunk 1 saw this form
  read planted, fixed and broken rightly on 13); from 16 nothing
  changes but the planting's first step, and in both forms the check
  leaves no statement behind (D939). On every version the planting's
  session has `pg_stat_statements.track` off before its first statement,
  by its connection's options: its `SET` lines show today, and a `SET` of
  that parameter may itself be recorded (not tried).
  `module-faults-test.sh`'s filter also looks for what it does not match
  today: `check-psql`'s `SELECT datname` and `DO $gm$`, and the
  planting's `SET` lines; the unit suite's
  test that the check is unseen covers both forms, and its refusal of 13
  follows the new range. A fault
  that fails for the version's sake gets a range or a fix. A failure in
  fake aging's own code (`tools/gm/fill.py`, `tools/gm/cleanrestart.py`)
  is reported, and a chunk inserted for it. Out: the
  whole catalogue on 14 to 18: a fault without a range is expected to
  work.
- Changes: `faults/pg-definer-path-unpinned/fault.yaml`,
  `faults/pg-definer-path-unpinned/inject/10-unpin.sh`,
  `faults/pg-definer-path-unpinned/checks/fixed.sh`,
  `faults/pg-definer-path-unpinned/gm.md`,
  `faults/pg-etl-swallowed-exceptions/fault.yaml`,
  `faults/pg-etl-swallowed-exceptions/gm.md`,
  `bricks/postgres/docs/gm.md` (the two faults' ranges),
  `tools/tests/fault-engines-test.sh`, `tools/tests/module-faults-test.sh`,
  `tools/tests/module-faults/merge.py`,
  `tools/tests/test_module_faults.py`, `tools/tests/smoke-fake-aging.sh`,
  `specs/versions/v1.4.1/ranges.md` (the runs)
- Shared: `bricks/CATALOGUE.md` (it prints the faults' ranges)
- Interfaces: `EXPORTER_SINCE` — `tools/gm/fill.py`; `SHARED_TARGETS` —
  `tools/gm/cleanrestart.py`;
  `bricks/postgres/rootfs/usr/local/lib/gm/check-psql`
- Spec sections: [ranges](ranges.md#what-needs-a-range-now);
  [master spec](master-spec.md#14-definition-of-done); items 8, 9, 10
- Atoms: none
- Done when: a table of runs, by major, in `ranges.md`; the runner reports
  a fault outside its range as not applicable and runs the group's
  others; `module-faults-test.sh` takes a version and passes on 13, 17
  and 19, its "no statement left" readings included; nothing of 14 to 18
  is left in the brick.
- Verification: chunk checks; each run under thirty minutes, one major at
  a time.

### Chunk 15 — The game master's side, and the documents

Status: planned
Wave: 4
Owner: builder
Depends on: chunks 5, 8, 9, 10
Architecture capture: W4 §2: the setup step's wording and the two
sentences of the definitions.
Architecture doc: none
Docker: none

- Goal: a game master adds a version when a game needs one, and nothing
  more; a contributor knows how to propose it.
- Scope: both definitions (what it may run, what it never edits, commits
  or pushes); the setup skill's step, the reminder for a public host, the
  dry run before a real-aged game, the check on silent tools; **versions
  read in `gmctl engine list`, not in `bricks/CATALOGUE.md`**, whose rows
  lack an added one in a copy of the game: only its "Faults by brick and
  range" stays right there, and `gmctl catalogue` is not run there, since
  an uncommitted file stops the update of 6.1; the format
  skill on versions as files, pair files in `pair_with`'s place,
  `release`, `pair_release` and the version rule; the PL/pgSQL module "from 13" wherever
  the two skills, the scenario template, `formats.md` and
  `bricks-and-faults.md` say "engine 19 only" (its faults by their own
  range; still no pair); the README
  on proposing and updating; the living specs, with what we complete on
  `dev` and its second commit (6.3), **and that a new inventory's path is
  added by hand to `.tech`'s `lockfiles`**, without which the daily sweep
  never reads it and no test says so. Out: the players' pages and
  the game assistant.
- Changes: `.claude/agents/game-master.md`,
  `.opencode/agents/game-master.md`,
  `.claude/skills/game-master-setup/SKILL.md`,
  `.claude/skills/game-master-setup/gmctl.md`,
  `.claude/skills/scenario-format/SKILL.md`,
  `.claude/skills/scenario-format/templates/scenario.yaml`,
  `game-mode/README.md`, `tools/tests/test_game_master.py`,
  `specs/formats.md`, `specs/bricks-and-faults.md`,
  `specs/planes-and-access.md`, `specs/gm-stance.md`
- Interfaces: the command's output — chunk 5; `--upgrade-to` — capture
  W4 §1
- Spec sections: [master spec](master-spec.md#12-the-game-masters-side),
  [6.2](master-spec.md#62-the-request-goes-to-dev),
  [6.3](master-spec.md#63-we-complete-it);
  [access model](access-model.md#3-who-may-do-what); item 13
- Atoms: none
- Done when: both dialects say the same and load; `specs/formats.md` no
  longer says an added version raises the brick; the living specs name the
  inventory's line in `.tech` among what we complete; no page sends the GM to
  the catalogue for the versions there are; no page limits the
  PL/pgSQL module to 19; no page tells the GM to
  run a bare `docker build` on a converted brick; the published pages hold
  no development word and no spoiler; no player page names an addition.
- Verification: chunk checks; `python3 game-mode/publish.py --check-only`.

### Chunk 16 — The whole path, from a clone

Status: planned
Wave: 4
Owner: builder
Depends on: chunks 9, 10; chunk 12 (capture W4)
Architecture capture: none
Architecture doc: none
Docker: heavy

- Goal: the definition of done's first five items, run from a copy built
  as a publish builds it.
- Scope: a script that builds the published tree, clones it, adds 15, 17
  and 15-to-17, puts a small scenario on them (a 15 node, a 17 node, two
  faults, one monitoring tool), sets it up, checks it for the hand-over,
  applies the fixes, checks again and tears it down; an upgrade in place
  through the players' wrappers; 15's commit carried onto `dev`; the
  clone's update when 15 has become ours. The scenario stays test
  material: it names versions `dev` does not have. Out: the GM agent's
  own run (G5), which uses the same material.
- Creates: `tools/tests/added-versions-test.sh`,
  `tools/tests/added-versions/` (the scenario's parts)
- Changes: `tools/tests/engine-add-test.sh`
- Interfaces: the trial — chunk 6; `publish.py`'s tree —
  `game-mode/publish.py`
- Spec sections: [master spec](master-spec.md#14-definition-of-done);
  items 1, 2, 3, 4, 5
- Atoms: none
- Done when: the script passes, each of its games under thirty minutes;
  both faults read present, then fixed; 17 survives the update and the
  official 15 wins.
- Verification: chunk checks; `added-versions-test.sh`.
- Split rule: 16a the clone, the additions, the request and the update;
  16b the games.

### Chunk 17 — The command's modules: the runner, git, the images

Status: merged (w2, 06878d16)
Record: 2a4a2937. A pure move, checked on the syntax tree; none.
Wave: 2
Owner: builder
Depends on: chunk 5
Architecture capture:
[W1 §2.3](interfaces.md#23-the-order-of-imports), its rows of chunk 17;
[W2 §1.1](interfaces.md#11-who-does-what).
Architecture doc: none
Docker: none

- Goal: `engineadd.py` keeps the steps and the report; the runner, git and
  the images have their own modules, before chunk 6 proves the command.
- Scope: a pure move, plus the renames it needs: a name used across
  modules loses its underscore. No text, order of steps or behaviour
  changes. To `runner.py`: `Done`, `run_command`, `_interrupt`, `_Log`,
  `_Shell`, `_Interrupted`, `_Signals`, `_take_lock`, `CLEAN_UP_SECONDS`,
  `GIT_PLACE`. To `gitrepo.py`: `_Git`, `UNDER_WAY`. To `images.py`:
  `_Images`. The rest stays, `_Job` and its two subclasses whole, and
  `Outside` with `_utc_today` and `_say`, whose defaults would make
  `runner` import `sources`. **No re-export from `engineadd`**: the test
  that patches `CLEAN_UP_SECONDS` patches `runner`'s, or the patch does
  nothing. Out: any improvement noticed, reported instead.
- Creates: `tools/gm/runner.py`, `tools/gm/gitrepo.py`,
  `tools/gm/images.py`
- Changes: `tools/gm/engineadd.py`, `tools/gm/__init__.py` (the module
  list of its docstring), `tools/tests/test_engineadd.py`
- Shared: `tools/tests/test_structure.py` (chunk 8 has it open: each adds
  its own rows)
- Interfaces: the command as built — chunk 5
- Spec sections: [master spec](master-spec.md#13-structure),
  [5.2](master-spec.md#52-no-brick-name-in-the-command);
  [design](design.md#components)
- Atoms: none
- Done when: the four rows of W1 §2.3 hold in `test_structure.py`, and a
  planted breach of each is reported; `engineadd.py` imports none of
  `docker`, `fit`, `localimpl`, `subprocess`, `signal`, `threading`,
  `fcntl`, and is under 800 lines; `test_engineadd.py` changes only in
  names, patch targets and its two guards, with no expected text or
  assertion changed and no test removed; the guard on names reads the
  command's five modules; the guard on writes covers `engineadd.py`,
  `runner.py`, `gitrepo.py` and `images.py`, the two `open` calls it
  expects (the log, the lock) now in `runner.py` and none elsewhere.
- Verification: chunk checks.

## Release gate

On `v1.4.1-rg`, cut from `dev` once wave 4 has merged and G5 has passed.
Docker under the lock; every step under thirty minutes; no real aging.

1. **Rebuild every brick** with `--no-cache --pull`, on each version it
   ships and the 13-to-19 pair. The security-advisor's check on the images
   and `.tech`: pgwatch 4.2's entry with its conditions and its review on
   2027-06-01; 19 at its exact release. A brick whose image content
   differs from its released tag's takes its next patch version, its pins
   with it, before step 2 (D445, as D943 did for v1.4); a brick this
   version already raised keeps its new number.
2. **The checks on the merged code**: the definition of done's 13 items;
   the full unit suites; every brick's stack test on the versions it
   ships; the fault, module-fault, managed, provider, request, panel,
   fake-aging and
   monitoring runs; `gmctl engine list --newer`, what is due reported to
   the owner.
3. **pgwatch 4.2 becomes "by release"** once steps 1 and 2 are green. 13,
   19 and the converted bricks' current versions were already. Every
   version "by release" then records the brick version being released, and
   a check in `publish.py` refuses the publication otherwise (chunk 5
   writes it).
4. **The architect writes `specs/architecture.md`** and says what
   `growth.md` must hold before v1.5 or v1.6 is built.
5. **Release notes**, then `publish-main`, its push and the tag, on the
   owner's word (G6).

**Passes** when steps 1 to 3 are green and no defect of the command
stands.
