# v1.4.1 — Grounding

Status: draft v1. Read on 2026-12-21 at `dev` `84524841`, with v1.4's
wave 2 in progress on `v1.4-w2`.

## The tools

- **`engines:` is already generic** in the loader (`_check_brick_engines`,
  `_check_engine_pin`, `tools/gm/model.py`). Any brick may declare the
  list. A brick without one has a single implicit engine, and a pin
  naming another is refused. Specific to PostgreSQL: the two source kinds
  (`pgdg`, `pgdg-archive`), the required `managed`, a dated end of life.
- **Definitions** are found in the scenario's folder, then the catalog,
  each with exactly one version (`find_definition`). Records add a third
  source, for engines only.
- **Images**: tag, build arguments and build command all come from the
  engine entry (`image_key`, `image_build_args`, `fit.build_command`). A
  record in the same shape needs nothing new there.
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
But the connection-reserve checks match the literal `13:`, while 14 and
15 behave as 13 does (no `reserved_connections` before 16). On 14 and 15
those checks would fail with nothing wrong in the brick. It also refuses
an engine absent from `brick.yaml`.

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
| `pgwatch` | GitHub archive, same | 4.2 to 6.2 seen | no page of its own | recipe |
| `prometheus` | GitHub archive, same | 3.13 and 3.17 seen | yes | recipe, newer only |
| `grafana` | grafana.com archive, version, build number and checksum | not checked | yes | recipe, newer only; its own source kind |
| `pgbouncer` | PGDG package | 1.19 to 1.25, archive only | no | recipe once the archive is supported |
| `health-check` | PGDG package `check-postgres` | 2.25, archive only | yes | a reason: nothing useful to add |
| `api` | hash-locked Python set | — | — | a reason: a whole set of libraries, not one version |
| `bastion` | Debian's OpenSSH | — | is the front | a reason: exposed, kept current |
| `scheduler` | the game's own program | — | — | a reason: its versions are the brick's |

**Checksums can be build arguments**: tried on this machine (Docker
29.10.2), `ADD --checksum=sha256:${ARG}` is expanded and enforced. Today
the version is an argument but the checksum is a literal, so any other
version fails to build. The GitHub releases checked publish a SHA-256.

## Not verified

- No image of 14 to 18 was built, and no test run on one.
- Whether older exporters or pgwatch releases accept the brick's flags
  and configuration.
- Which PostgreSQL versions each tool's publisher supports.
- Disk size and build time of an added engine.
- Grafana's release index.
