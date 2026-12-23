# v1.4.1 — The coupling map

Status: **2026-12-22, re-read 2026-12-23** against `dev` at `59ed2913`
(v1.4 released), the architect. First measured at `a77d4c7d`, with an
analysis of the syntax trees of `tools/gm/`, throwaway copies, and the
publishers' indexes. The design that follows is [design.md](design.md).

**What the re-read rests on.** `tools/gm/`, `tools/go-sbom`,
`tools/play`, `game-mode/`, all of `bricks/postgres-exporter/`, and
`postgres`' `brick.yaml`, Dockerfile, programs and test are the same git
objects at both commits: what is said of them stands unmeasured again.
Measured again: the pins, the overview probe, the published tree, the
distance from `main` to `dev`, PostgreSQL's index. The four recipe bricks
are now `postgres` 0.9.0, `postgres-exporter` 0.3.0, `pgwatch` 0.1.3 and
`prometheus` 0.2.4; their tools' versions did not move.

## What it found

1. **The loader needs little for a new version.** Every tool gets a
   node's engine through one function, `find_definition`. A version read
   there was enough in a probe: pins, images, build command and in-place
   pairs followed.
2. **The engine code is a small island**: 30 names, 357 of `model.py`'s
   10 312 lines, using six small helpers of the rest. It can move out
   unchanged.
3. **Resolving versions is brick-neutral.** One program with no brick
   name in it resolved the four bricks, and MySQL and its exporter too,
   from data alone.
4. **Testing versions is not, yet.** Three of the four stack tests name
   their own image and PostgreSQL's literally.
5. **Two of the drafts' changes break something today**: PostgreSQL 13's
   pgCluu breaks the 13-to-19 upgrade image, and moving a checksum out of
   a Dockerfile breaks the vulnerability sweep's inventory.
6. **Writing a version into `brick.yaml` breaks scenarios that do not
   use it.** A file of its own beside it breaks none.

## Who reads an engine

| Reader | How | Follows a version that `find_definition` joins? |
|---|---|---|
| Loader: pin, faults, domains, options, managed mode | `Definition`, from `find_definition` | yes |
| `fit`, `deploy`: image, build command | `Definition` | yes |
| Local implementation, `render` | the pin in `implementation.yaml`, else the brick's default | yes |
| Fake aging, `inject`, `cleanrestart` | the recorded pin's major | yes |
| `catalogue.py` | the raw `brick.yaml` | **no** |
| `check_brick_dir` | the raw `brick.yaml` | **no** |
| `overview_inputs` | the raw `brick.yaml`'s digest | no; the overview reads the pin, so nothing is missing |
| `postgres`' stack test | its own copy of the lookup, on the raw file | **no** |
| The other nine stack tests | a literal image name | **no** |
| `tools/go-sbom` | the Dockerfile's text | **no** |

`knobs`, `settings_removed_after`, `upstream_eol` and `minor` of an
engine entry are checked for shape and read by no program but the
catalogue and `postgres`' stack test. They inform the GM.

**State.** Nothing writes engine state today: `brick.yaml` is tracked and
edited by hand. This version brings the first command that writes it.

## Dependencies

- `model.py` imports only `fogbank` at the top. Four late imports go up
  (`panelspec` three times, `panelpage` and `mapping`), each marked as a
  known cycle. They are outside this version.
- The engine block uses `GmError`, `_dict`, `_rel`, `_inside`,
  `_path_problem` and `_item_label`. The rest of `model.py` calls nine of
  its names, from ten functions; six other modules call it from outside.
- `fit.build_command` already builds any pin. A command that adds
  versions sits above `fit` and needs nothing changed in it.
- **Where it is in `model.py`**: the engine block from line 548, its
  images from 656; `find_definition` 1408; the checks
  `_check_engine_pin` 1656, `_check_brick_engines` 1710,
  `_check_pair_paths` 1820, `_check_engine_source` 1844; `OPTION_ENGINES`
  5129; `monitor_targets` 5700; `_check_domain_engines` 6161;
  `overview_inputs` 8156. `build_command` is `fit.py` 141.
- **Brick names in the loader's rules**: `OPTION_ENGINES` (`postgres`,
  `plpgsql`) and `ENGINE_SOURCE_KINDS` (`pgdg`, `pgdg-archive`). Both are
  facts about one brick, and each new option or repository would edit
  them.
- `monitor_targets` already says which database a `postgres-exporter`,
  `pgwatch` or `health-check` node reads. A tool's range check has its
  place there.

## What a version change costs around it

Nodes and faults pin a brick's exact version, so a brick that changes
moves its pins. Files that name the brick's current version:

| Brick | Scenarios | Fixtures | Faults in the catalogue |
|---|---|---|---|
| `postgres` | 10 | 34 | 30 |
| `prometheus` | 5 | 5 | 3 |
| `postgres-exporter` | 5 | 6 | 0 |
| `pgwatch` | 1 | 1 | 0 |

41 more fault files, in scenarios and fixtures, name `postgres` 0.9.0.
`fixture-engines` (with two faults) and `fixture-v04-refusals` use an
older `postgres` in their own folder and never move: counting them gives
36 and 43. `fixture-plpgsql` came with v1.4's wave 3.

A changed `scenario.yaml` also makes a data register stale, by digest:
one scenario (`aldermoor-centre`) and three fixtures have one, and
`fixture-archive` a planted second.

The format skill's rule: any change to a brick's folder bumps it, a
change confined to `tests/` excepted.

## The published tree

Built from `59ed2913` by deleting the entries of `game-mode/paths`: the
one missing file any brick's test calls is `tools/tests/check-base.sh`,
from all ten. The tools themselves miss nothing, and the catalogue's
check passes.

The four recipe bricks' tests mount files of this machine into
containers (16 such lines). **They cannot run against a remote Docker
engine.**

Every test of the four starts `postgres`' image, `prometheus`' included,
as its SSH client. A fresh clone has none of these images.

## Orders to keep

| Order | Pinned by a test? |
|---|---|
| Build arguments: `ENGINE`, `ENGINE_SOURCE`, packages by name, then the pair's | yes, `test_fit.py`, `test_deploy.py` |
| The current engine keeps the bare image tag | yes, `test_fit.py` |
| A version can be pinned only once its test passed | no: new |

No hot path: the loader runs once per command.

## Records that are wrong

- **PostgreSQL 13 gaining pgCluu breaks its upgrade image.** The
  Dockerfile installs the first engine's pgCluu, then fails the pair's
  build if pgCluu is present. It passes today only because 13's is empty.
  The same holds for any added source version. plpgsql_check would enter
  the pair image unnoticed, against v1.4's rule (D902). Read, not built.
- **`tools/go-sbom` reads the version and checksum from the Dockerfile.**
  With pgwatch's checksum as a build argument its check fails ("found
  0"). That is true of every brick converted, not only of a second
  pgwatch.
- The draft formats page, since replaced by the master spec, called an argument `PG_PLPGSQL_CHECK_PACKAGE`;
  it is `PLPGSQL_CHECK_PACKAGE`. Corrected there.
- `brick.yaml` gives 19's end of life as 2031-11-13; PostgreSQL says
  2031-11-19.
- **`pg-definer-path-unpinned` cannot run below 16.** Its planting grants
  `WITH INHERIT FALSE, SET TRUE` (from 16, there before wave 3) and `SET
  ON PARAMETER` (from 15, added by it); its check asks `pg_has_role(…,
  'SET')` (from 16). The first measure missed it. Below 16 `check-psql`
  connects as `postgres`, which needs neither grant. Read, not run.
- `README.md`'s list of bricks still says `pgwatch` 0.1.2 and
  `health-check` 0.1.1; they are 0.1.3 and 0.1.2.

## Questions for the design

1. Where in the brick is a version filed, and who may write it?
2. What keeps a version from being used before its test passed?
3. Which exact release does a scenario get, when the list has moved on?
4. What of a recipe is data, and where may a brick need a script?
5. Which ranges need a product name, once a second database product
   exists?
6. Where does the pin of an official download live?
7. How much of `model.py` moves?

## Filing a version in the repository

- **`brick.yaml` is an input of every scenario's network overview**, by
  digest. With 17 written into it, 2 of the 10 scenarios
  (`aldermoor-centre`, `skerrow-ferries-repatriation`) are refused as
  stale. With the same entry in `engines/17.yaml`, none is.
- `brick.yaml` is commented by hand; a program that rewrites YAML loses
  the comments.
- **`main` has no work of its own.** `publish-main` makes each commit of
  `main` from the tree of a `dev` commit. What is merged into `main`
  directly is gone at the next publish.
- **`main` and `dev` parted at v0.6.** A request from a branch of `main`
  into `dev` would show 2 091 files, 220 990 lines deleted (from v1.4's
  `main`, `30ba0add`). The same commit carried onto `dev` shows its one
  file.
- `tools/play` refuses the branch `dev` and accepts any other.
- PostgreSQL's index holds the last three releases of a line (15.18 to
  15.20 today); GitHub keeps every release. On 2026-12-23 it serves 19 as
  `19.0-1` and `19.0-2`. 19's pinned pgaudit and pg_cron, and 13's
  pinned pg_cron, are each the second of the three builds it keeps.

## What the analysis cannot see

Shell scripts were searched as text, not analysed. Calls through
`getattr` or a name in a string are not counted.
