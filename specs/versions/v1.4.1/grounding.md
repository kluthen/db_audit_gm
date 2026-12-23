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
- No catalogue fault was run on 14 to 18, nor the module's two on 13.
- Whether older exporters accept the brick's flags (pgwatch 4.2.0
  accepts its brick's).
- Which PostgreSQL versions each tool's publisher supports, pgwatch
  excepted.
- pgCluu 4.0 on 14 and 16 (tried on 13 and 15).
- Any image under the reworked design: those above were built with the
  version written in `brick.yaml`.
- Grafana's release index.
