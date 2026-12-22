# v1.4.1 — The coupling map

Status: **2026-12-22**, the architect. Measured on `dev` at `a77d4c7d`
(v1.4's wave 2 merged), with an analysis of the syntax trees of
`tools/gm/`, throwaway copies of that commit, and the publishers'
indexes. Wave 3 (`v1.4-w3` at `d3aa1e84`) changes no file of `tools/gm/`
or `bricks/`. The design that follows is [design.md](design.md).

## What it found

1. **The loader is ready for a second source.** Every tool gets a node's
   engine through one function, `find_definition`. Merging the added
   versions there was enough in a probe: pins, images, build command and
   in-place pairs followed, the catalogue did not move.
2. **The engine code is a small island**: 30 names, 357 of `model.py`'s
   10 312 lines, using six small helpers of the rest. It can move out
   unchanged.
3. **Resolving versions is brick-neutral.** One program with no brick
   name in it resolved the four bricks, and MySQL and its exporter too,
   from data alone.
4. **Testing versions is not, yet.** Three of the four stack tests name
   their own image and PostgreSQL's literally, and none can see a version
   that has no record yet.
5. **Two of the drafts' changes break something today**: PostgreSQL 13's
   pgCluu breaks the 13-to-19 upgrade image, and moving a checksum out of
   a Dockerfile breaks the vulnerability sweep's inventory.

No finding changes the version's direction, so the design follows
without a stop.

## Who reads an engine

| Reader | How | Sees an added version by itself? |
|---|---|---|
| Loader: pin, faults, domains, options, managed mode | `Definition`, from `find_definition` | yes |
| `fit`, `deploy`: image, build command | `Definition` | yes |
| Local implementation, `render` | the pin in `implementation.yaml`, else the brick's default | yes |
| Fake aging, `inject`, `cleanrestart` | the recorded pin's major | yes |
| `catalogue.py` | the raw `brick.yaml` | no, and it must not |
| `check_brick_dir` | the raw `brick.yaml` | no, and it must not |
| `overview_inputs` | the raw `brick.yaml`'s digest | no; the overview reads the pin, so nothing is missing |
| `postgres`' stack test | its own copy of the lookup, on the raw file | **no** |
| The other nine stack tests | a literal image name | **no** |
| `tools/go-sbom` | the Dockerfile's text | no, and it must not |

`knobs`, `settings_removed_after`, `upstream_eol` and `minor` of an
engine entry are checked for shape and read by no program but the
catalogue and `postgres`' stack test. They inform the GM.

**State.** Nothing writes engine state today: `brick.yaml` is tracked and
edited by hand. The record is the first engine data a command writes.

## Dependencies

- `model.py` imports only `fogbank` at the top. Four late imports go up
  (`panelspec` three times, `panelpage` and `mapping`), each marked as a
  known cycle. They are outside this version.
- The engine block uses `GmError`, `_dict`, `_rel`, `_inside`,
  `_path_problem` and `_item_label`. The rest of `model.py` calls nine of
  its names, from ten functions; six other modules call it from outside.
- `fit.build_command` already builds any pin. A command that adds
  versions sits above `fit` and needs nothing changed in it.
- **Brick names in the loader's rules**: `OPTION_ENGINES` (`postgres`,
  `plpgsql`) and `ENGINE_SOURCE_KINDS` (`pgdg`, `pgdg-archive`). Both are
  facts about one brick, and each new option or repository would edit
  them.
- `monitor_targets` already says which database a `postgres-exporter`,
  `pgwatch` or `health-check` node reads. A tool's range check has its
  place there.

## What a version change costs around it

Nodes and faults pin a brick's exact version, so a brick that changes
moves its pins:

| Brick | Scenarios | Fixtures | Faults in the catalogue |
|---|---|---|---|
| `postgres` | 10 | 35 | 30 |
| `prometheus` | 5 | 5 | 3 |
| `postgres-exporter` | 5 | 6 | 0 |
| `pgwatch` | 1 | 1 | 0 |

43 more fault files, in scenarios and fixtures, name `postgres`.

## The published tree

Built from `a77d4c7d` by deleting the entries of `game-mode/paths`: the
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
| Official before added | no: new |
| A record is written after the test passed | no: new |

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
- [formats.md](formats.md) calls an argument `PG_PLPGSQL_CHECK_PACKAGE`;
  it is `PLPGSQL_CHECK_PACKAGE`.
- `brick.yaml` gives 19's end of life as 2031-11-13; PostgreSQL says
  2031-11-19.
- The task feared wave 3 in `model.py`. It is not there.

## Questions for the design

1. Where do the two sources merge, and who may write a record?
2. How does a test see a version that is not recorded yet?
3. Which exact release does a scenario get, when the clone's record has
   moved on?
4. What of a recipe is data, and where may a brick need a script?
5. Which ranges need a product name, once a second database product
   exists?
6. Where does the pin of an official download live?
7. How much of `model.py` moves?

## What the analysis cannot see

Shell scripts were searched as text, not analysed. Calls through
`getattr` or a name in a string are not counted.
