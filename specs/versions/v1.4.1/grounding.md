# v1.4.1 — Grounding

Status: draft v3. Read on 2026-12-21 at `dev` `84524841`, re-read on
2026-12-22 at `a77d4c7d` (v1.4's wave 2 merged) and on 2026-12-23 at
`59ed2913` (v1.4 released).

## What v1.4's wave 3 and release changed

Read, not run.

- **`tools/gm/`, `game-mode/` and `tools/go-sbom` are untouched**, so what
  is said below of the loader, the publisher and the inventory stands.
- **Seven bricks took a patch version** (D943). The four that get a
  recipe are `postgres` 0.9.0, `postgres-exporter` 0.3.0, `pgwatch` 0.1.3
  and `prometheus` 0.2.4; the versions of their tools did not move.
- **That change shows what raising a brick touches**: beside the lists
  this version's plan had, the `generated_from` digests of the data
  registers, which record `scenario.yaml`.
- **`pg-definer-path-unpinned` cannot be planted or judged on 13.** Its
  planting grants `WITH INHERIT FALSE, SET TRUE` (PostgreSQL 16; there
  before wave 3) and, since D939, `SET ON PARAMETER` (15). Its check asks
  `pg_has_role(…, 'SET')` (16). Below 16 `check-psql` connects as
  `postgres` with `role=gm_check` in `PGOPTIONS`; the check's own
  `options=` replaces that, so its session would stay `postgres`, which
  needs neither grant. On 17 nothing stands in the way.
- **`pg-etl-swallowed-exceptions` holds nothing bound to a version** in
  its planting or its check.
- **`fixture-plpgsql` is new**, on 19, with both faults: one more
  scenario to pin again when `postgres` is raised.
- **The two skills now teach the PL/pgSQL module, "engine 19 only"**, as
  do the scenario template, `formats.md` and `bricks-and-faults.md`.
- **A fake-aged setup took 30 min 30 s and 30 min 37 s** in v1.4's two
  plays, with tail floors of 15 and 20 minutes (O402).

## What v1.4's wave 2 changed

- **The loader's engine code is untouched**: the engine list, the pin,
  the image's build arguments and the managed check read as before. Its
  changes are the SQL statement splitter and Fogbank's allowlists, which
  gained `track_functions` and `plpgsql_check`.
- **The module now has material**: the shop's triggers and definer
  functions, the sales reporting's function and job. The shop's part was
  loaded on 13, 15, 17 and 19 with no error, two triggers and four
  functions each time. The sales reporting's part loaded on 13 and 19
  with no error; its job was not run.
- **Two new faults** (`pg-definer-path-unpinned`,
  `pg-etl-swallowed-exceptions`) say `">=19"`, because the option runs
  only there. 30 faults apply to `postgres` now, not 28.
- `OPTION_ENGINES` still names 19 alone, and the new code reads it
  through the loader, so its move to `brick.yaml` stays one change.

## The tools

- **`engines:` is already generic** in the loader (`_check_brick_engines`,
  `_check_engine_pin`, `tools/gm/model.py`). Any brick may declare the
  list. A brick without one has a single implicit engine, and a pin
  naming another is refused. Specific to PostgreSQL: the two source kinds
  (`pgdg`, `pgdg-archive`), the required `managed`, a dated end of life.
- **Definitions** are found in the scenario's folder, then the catalog,
  each with exactly one version (`find_definition`). A version's file in
  the brick joins there ([map.md](map.md)).
- **Images**: tag, build arguments and build command all come from the
  engine entry (`image_key`, `image_build_args`, `fit.build_command`). A
  file in the same shape needs nothing new there.
- **Fake aging** picks forms by major with thresholds at 14, 15, 16 and
  17 (`fill.EXPORTER_SINCE`, `cleanrestart.SHARED_TARGETS`).

## What a game clone has

`game-mode/paths`, read in full, removes: `specs/`, `issues/`, `.tech`,
`SECURITY_TODO.md`, `AGENTS.md`, `game-mode/`, the `publish-main` skill,
local settings, `tools/tests/`, `tools/go-sbom`, `tools/fake_aging/` and
`bricks/*/sbom/`.

- **The bricks' stack tests are published** (`bricks/*/tests/`).
- **All ten call `tools/tests/check-base.sh`**, which is not: each would
  fail one check in a game clone. It must move or be published.
- The per-engine fault runner and its fixtures are not published.

## The `postgres` stack test on other majors

It takes any engine by `GMTEST_ENGINE`, and mostly branches by feature.
It also refuses an engine absent from `brick.yaml`.

**Built and run on 2026-12-22**, in a throwaway copy of `dev`
`84524841` whose `brick.yaml` was given entries for 15.20 and 17.12. The
loader accepted them, and the Dockerfile was not touched:

| Image | Build (base layers cached) | Size | Stack test |
|---|---|---|---|
| 15 | 23 s | 463 MB | 383 passed, 2 failed, 699 s |
| 17 | 26 s | 470 MB | 383 passed, 1 failed, 596 s |
| 15 and 17, in place | 6 s | 513 MB | 384 passed, 3 failed, 711 s, on the second run |

Every failure is the test's, not the brick's:

- on 15, two connection-reserve checks match the literal `13:`, while 14
  and 15 behave as 13 does (no `reserved_connections` before 16);
- on the pair, the test calls `initdb --no-data-checksums`, an option
  that exists only from 18, and uses 15 as its example of a major the
  node does not hold. The first run stopped being useful there (364
  passed, 23 failed). With those two lines changed in the copy, the
  upgrade ran to its end: `pg_upgrade --link`, the switch, the data
  there, a new container on 17. What still failed is 15's two reserve
  checks, and one that expects the checksums to block the upgrade, which
  is true only when the target is 18 or later;
- on 17, the test expects the image to refuse the managed mode when the
  entry says `managed: false`. The image accepts it from 17 up, which is
  what a later cloud version needs (D922).

The test must therefore read what an engine can do from the engine, not
from two known majors; [ranges.md](ranges.md) says which parts are fixed
and which get a range. Monitoring probes ran beside the 15 run, so its
time is on the high side.

It needs a swarm manager on the local Docker engine. How it runs against
a remote one is for the prototype.

## Packages

Read from PGDG's `trixie-pgdg` index and its archive, amd64:

| Major | Newest | End of life | pg_cron 1.6.8 | pgaudit | plpgsql_check |
|---|---|---|---|---|---|
| 14 | 14.25 | 2026-11-12, past | yes | 1.6.4 | 2.12.1 |
| 15 | 15.20 | 2027-11-11 | yes | 1.7.2 | 2.12.1 |
| 16 | 16.16 | 2028-11-09 | yes | 16.2 | 2.12.1 |
| 17 | 17.12 | 2029-11-08 | yes | 17.2 | 2.12.1 |
| 18 | 18.7 | 2030-11-14 | yes | 18.1 | 2.12.1 |

- Every package the `postgres` recipe needs exists for 14 to 18.
- **Pins go stale**: the main index keeps about three builds a major. The
  archive keeps them all, but the Dockerfile refuses `pgdg-archive`,
  though the loader accepts it. This also threatens today's official
  pins.
- 10, 11, 12 and 9.6 are in the archive alone, and the brick's scripts
  have never run below 13.
- End-of-life dates come from `postgresql.org/versions.json`. It gives
  2031-11-19 for 19, where `brick.yaml` says 2031-11-13.

## Brick by brick

| Brick | How its tool arrives | Other versions available | Reached from the web front | Proposal |
|---|---|---|---|---|
| `postgres` | PGDG packages, already build arguments | 14–18 | no | recipe, first |
| `postgres-exporter` | GitHub archive, checksum in the Dockerfile | 0.19 to 0.21 seen | no | recipe, second |
| `pgwatch` | GitHub archive, same | 4.2 to 6.2 seen; 4.x reads 11 and up, 5.0 and later 14 and up | no page of its own | recipe, third; 4.2 added for 13 |
| `prometheus` | GitHub archive, same | 3.13 and 3.17 seen | yes | recipe, last, as data only: the test of the goal |
| `grafana` | grafana.com archive, version, build number and checksum | not checked | yes | "not yet": needs its own source kind |
| `pgbouncer` | PGDG package | 1.19 to 1.25, archive only | no | "not yet": needs the archive as a source |
| `health-check` | PGDG package `check-postgres` | 2.25, archive only | yes | a reason: nothing useful to add |
| `api` | hash-locked Python set | — | — | a reason: a whole set of libraries, not one version |
| `bastion` | Debian's OpenSSH | — | is the front | a reason: exposed, kept current |
| `scheduler` | the game's own program | — | — | a reason: its versions are the brick's |

**Checksums can be build arguments**: tried on this machine (Docker
29.10.2), `ADD --checksum=sha256:${ARG}` is expanded and enforced. Today
the version is an argument but the checksum is a literal, so any other
version fails to build. The GitHub releases checked publish a SHA-256.

## Not verified

- No image of 14, 16 or 18 was built.
- No catalogue fault was run on 14 to 18, nor `pg-etl-swallowed-exceptions`
  on 13.
- Whether exporters older than 0.20, and Prometheus lines other than 3.13
  and 3.16, run with the bricks' flags.
- Which PostgreSQL versions each tool's publisher supports, pgwatch
  excepted.
- pgCluu 4.0 on 14 and 16 (tried on 13 and 15).
- An image built from a version's file by the loader: chunk 1's were built
  with the build arguments typed, or written in a Dockerfile.
- Grafana's release index.

## What chunk 1's probes found

Run on 2026-12-23 at `0e037d6f` (`v1.4.1-w1`), in throwaway clones outside
the repository; no code changed. Numbers are those of the master spec's
section 15.

| Point | Result | Changes |
|---|---|---|
| 2. Unit suite with `engines/` | holds, with conditions | chunks 4, 9 |
| 3. A brick's test from a published tree | holds | none |
| 4. A tool on another version | **fails** for the exporter 0.20 and pgwatch 4.2; holds for Prometheus 3.13 | chunks 6, 8, 10 |
| 5. 13 to 19 once 13 has pgCluu | holds | chunk 9 (one assertion) |
| 6. The script that reads an image | holds | chunk 9 (its input) |
| Definer fault on 13 | holds with a second form | chunks 14, 9 |

### 2. The unit suite

`brick.yaml`'s engine list moved to `engines/13.yaml` and `19.yaml`, the
loader joining them, then `python3 -m unittest discover -s tools/tests -t .`
(untouched copy: 2 448 tests, 25 skipped, OK).

- **`brick.yaml` is read in three places**, and each must join the files:
  the brick check (`check_brick_dir`), `find_definition`, which reads the
  file a second time itself, and `catalogue._read`. Joined in the brick
  check alone: 23 failures, 86 errors.
- Joined in all three, the default engine first, the 13 modules that had
  failed were run again (1 421 tests): 6 errors, all one cause. The
  network overviews of `aldermoor-centre` and
  `skerrow-ferries-repatriation` are stale because `brick.yaml`'s digest
  changed. Chunk 9 recomputes them, as the plan says.
- With `engines/17.yaml` added as well: the same 6, and 2 failures,
  `bricks/CATALOGUE.md` stale (design 5.3 expects it).

### 3. A test from a published tree

The tree built by `publish.py`'s `build_tree` from the commit above,
`tools/tests/check-base.sh` copied into it, then
`sh bricks/postgres-exporter/tests/run-stack-test.sh`: 123 passed, none
failed.

### 4. Other versions of the tools

Each brick's Dockerfile given the other version and its published SHA-256,
`docker build`, then the brick's stack test (database: the 19 image).

- **Prometheus 3.13.7:** 132 passed, none failed. Only the version the
  test expects from `buildinfo` was changed.
- **postgres_exporter 0.20.1: the image does not build.** The binary has no
  `--datasource.uri` and no `--datasource.pass-file` (`--help`); both came
  with 0.21, so every older line lacks them. 0.21.0 is the line we have:
  **there is no other version to try chunk 6 on as the brick stands.**
  Tried as a way out: `exporter-conf` passing `DATA_SOURCE_URI` and
  `DATA_SOURCE_PASS_FILE` as variables, the Dockerfile's two assertions
  removed. 121 passed, 2 failed, both the test's own checks of the flag
  form (the arguments, the environment). The password stays in its file.
- **pgwatch 4.2.0: starts with the brick's flags and `sources.yaml`** (web
  interface off, nothing on 8080) and reads 13 and 19, but the brick's
  test fails 11 of 75. Two differences from 6.2:
  - its Prometheus sink gives each measurement **once**: a second scrape
    three seconds after the first has no series but the exporter's own
    (13 and 19, `curl` on 9188 four times). Whoever scrapes takes the
    data from the others, Prometheus included;
  - a series carries `real_dbname` and `sys_id` beside `dbname`, and a
    timestamp. `gm-restart-pgwatch` matches
    `pgwatch_instance_up{dbname="..."} <value>` exactly, so it would report
    that pgwatch did not report its sources.

  The series the Grafana dashboard names were present on 13.

What this changes: chunk 6 needs `exporter-conf` in its files, or another
trial; chunk 10 needs the brick's programs, not only its test and data
(`gm-restart-pgwatch`, and the player's page on reading the sink by hand);
chunk 8's check must not read pgwatch 4.2's sink once and conclude.

### 5. The upgrade image

The Dockerfile given a step of its own for pgCluu and plpgsql_check,
skipped when `PAIR` is set, then three `docker build`s with `brick.yaml`'s
arguments, 13's with `PG_CLUU_PACKAGE=4.0-2.pgdg130+1` and
`PLPGSQL_CHECK_PACKAGE=2.7.15-1.pgdg130+1`.

- 13 has pgCluu 4.0 (no CGI, no Apache file) and plpgsql_check 2.7.15; 19
  has both as before; 13-19 has neither.
- On a running 13 node `pgcluu_collectd` collected and `pgcluu` wrote its
  report.
- Moved there, the "absent" assertions no longer run for a pair; the pair
  step asserts pgCluu's absence, not plpgsql_check's. Chunk 9 adds it.
- The unpinned 19 build took `postgresql-19` `19.0-2.pgdg13+1` (chunk 9
  pins it).

### 6. Reading an image

A script taking the names of `postgres --describe-config` on the 13 image
that the 19 image's list lacks (292 settings listed, 365), and keeping
those `postgres -C <name>` refuses on the 19 image: **exactly 13's eleven
`settings_removed_after`**. `password_encryption`'s boot value there is
`md5`, its knob. **It needs two images**, the one read and the default
engine's; design 6.1 hands `inspect` the built image's name alone.

### The definer fault on 13

A 13 node from the image of point 5, the shop's function and roles, the
planting and the check fed to `sh -s` as root.

- The shipped planting stops at `WITH INHERIT FALSE`; the shipped check
  says `unrecognized privilege type: "SET"` (exit 2).
- The planting without its two `GRANT`s to `gm_check`, and the check
  skipping the `pg_has_role` question below 16: planted, exit 1; path
  pinned, exit 0; path emptied, exit 1. The session is `postgres`
  (`session_user` and `current_user`).
- **`check-psql`'s own statements show** in `pg_stat_statements`, which
  `dba` reads: as `postgres`, the `SELECT datname FROM pg_database` of the
  database `postgres` and the `DO $gm$` of each database, counted once per
  call. The check's own statements do not show.
- **They point at no fault**: the text is the same for every sealed check,
  and names no object. They do show that something grants `gm_check` its
  rights. **Chunk 14 needs them hidden** all the same: its
  `module-faults-test.sh` is to look for them and pass on 13. So chunk 9
  should add `pg_stat_statements.track=none` to the grant session and to
  the listing call, as the check's own `UNSEEN` does (not tried on those
  two).
- The planting's `SET` lines before its `pg_stat_statements.track` show
  too (`log_statement`, `pgaudit.log` and two more); not looked for on 19.
