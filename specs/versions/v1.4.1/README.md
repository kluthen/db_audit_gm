# v1.4.1 — Adding a version of a tool

Status: **draft v3, 2026-12-22**, on branch `v1.4.1-spec` (from `dev`
`84524841`; re-read against `dev` `a77d4c7d`, v1.4's wave 2 merged). Not
consolidated, nothing built. Everything is `(proposed)` unless it is
under "The goal" or "The owner's answers".

**Register IDs used on this branch**: D915, D918–D928, O386–O396, from
`doc-ids`. The merge into `dev` must run `doc-ids compare`.

## The goal (the owner, D924)

> "really the major objective for this version is to streamline 'adding a
> version' to a brick."

Every item in scope is measured against it. Two people add versions:

- **the game master**, from a game clone, for a game that needs
  PostgreSQL 15 and 17: one command, no pin or checksum typed, no file
  edited;
- **the developer**, making a version official or writing a new brick:
  one block of data in `brick.yaml`, no code for a brick whose tool comes
  from a source already supported.

The procedure is the deliverable, not 15 and 17, and it is brick-neutral
(D915).

## The owner's answers (2026-12-21 and 22)

The readings are ours, confirmed by the owner on 2026-12-22 (D927).

| Question | The owner's words | Reading |
|---|---|---|
| O387, D918 | "security within the game isn't much of an issue: the game by itself isn't exposed to internet and is temporary." | Any version of any brick may be added, tools reached through the web front included |
| O388, D919 | "maybe we should push request to gather new versions later." | The record stays local, with a copy in the scenario; sending it upstream is a later feature (O396), which the record's format must not block |
| O386, D925 | "otherwise agreed" | The brick's own test at the addition, then the scenario's faults by the hand-over check |
| O389, D920 | "we won't add new version in this setup except ... tooling adapted to pg13 if that's not already done." | No new official version, except the tool versions 13 lacks ([proof.md](proof.md#tools-on-postgresql-13)). Which bricks get a recipe: O394 |
| O394, D926 | "otherwise agreed" | Recipes for `postgres`, `postgres-exporter`, `pgwatch` and `prometheus` |
| new, D928 | "it's possible that some tests/fault could only work from / up to a certain version. Unless specify we will expect those to work for all, but add appropriate field in the scheme to handle that." | [ranges.md](ranges.md) |
| O390, D921 | "if the tool isn't adaptable to the db version then it can't be proposed." Handwritten substitutes: "we ll discuss handwritten solution in a later version" | A tool that cannot work with the database's version is refused, never offered. The substitutes are O395, out of this version |
| O391, D922 | "pl/sql yes, cloud ... in a later version. but expect cloud version to be selectable as well." | Added versions get the PL/pgSQL module, 13 too; Fogbank's managed mode on them comes later, and the formats already leave room for it |
| O392, D923 | "of course they are allowed." | Upgrade missions between added versions, between two servers and in place (its extra cost is modest: [proof.md](proof.md#upgrades-between-added-versions-d923)) |
| O393, D924 | "1.4.1" and the goal above | none needed |

## The design in brief

1. One command, `gmctl engine add <brick> <version>`: resolve, build,
   test, record. [procedure.md](procedure.md)
2. Each brick declares in `brick.yaml` how a version is added, or why it
   takes none. [formats.md](formats.md)
3. An added version is a local record outside the tracked files. It
   changes no brick, no brick version and no existing image.
4. The brick is proven by its own test at the addition; the scenario's
   faults by the hand-over check every game already runs (D925).
   [proof.md](proof.md)
5. Faults and tests work on every version unless they carry a range;
   outside it a fault is refused and a test reported as not applicable.
   [ranges.md](ranges.md)
6. Making a version official starts from the same command. The tool
   versions PostgreSQL 13 lacks are its first use.

## Scope

In:

- the command, the declaration, the record and the loader's reading of
  it;
- recipes for `postgres`, `postgres-exporter`, `pgwatch` and
  `prometheus` (D926); every other brick declares its reason;
- PostgreSQL 13's missing tools: pgwatch 4.2, pgCluu 4.0,
  plpgsql_check 2.7;
- the PL/pgSQL module on 13 to 18;
- upgrades between added versions, between servers and in place;
- the tools' declared range of database versions, and its refusal;
- version ranges on faults, tests and material, and the tests that
  assume 13 or 19 made general;
- the GM's definition (both dialects), setup skill and command
  reference.

Out:

- 14 to 18 as official engines: they are this version's test cases;
- a new tool or database: development, as today;
- a chosen older minor ("15.8"): one release per version line, the
  newest. Hotfix missions stay on the roadmap;
- a PostgreSQL newer than the brick's current one: it needs development
  (the client library's major is asserted at build);
- older base systems, tools installed by hand (D649).

Later, each with its place kept:

- Fogbank's managed mode on added versions
  ([formats.md](formats.md#a-managed-server-on-an-added-version));
- sending a record upstream (O396);
- handwritten substitutes for a tool that does not fit (O395).

## Definition of done (draft)

From a game clone built as `publish-main` builds it:

1. `gmctl engine add postgres 15` and `17` each end with a passed test
   and a record. Nothing else is typed or edited; `git status` is clean.
2. One short scenario with a 15 node and a 17 node is set up, handed
   over, judged and torn down, under thirty minutes. Its faults read
   present before the hand-over and fixed after their fix.
3. The in-place upgrade from an added 15 to an added 17 runs through the
   players' wrappers.
4. A version outside the brick's range, an exempt brick, a failed build,
   a failed test, and a tool that cannot read the database's version are
   each refused with a reason, leaving no record.
5. After the brick's version changes, the old record is refused with
   the command that renews it.

In development:

6. **The measure of the goal**: `prometheus`' recipe is written last, as
   data only. If it needs a change to the command's code, the design has
   failed on neutrality.
7. pgwatch 4.2 becomes official through the procedure. On a 13 server
   the pgwatch dashboard, the pgCluu report and plpgsql_check all work.
8. `postgres`' stack test passes on 14 to 18 besides 13 and 19, and the
   module's two faults are seen planted and fixed on 13 and 17.
9. A test refuses a brick that declares neither a recipe nor a reason.
10. No player-facing page shows how a version came into the game.
11. A fault, a purpose or material outside its range is refused, and a
    test or change check outside its range prints "not applicable" with
    its range. No test names a version it does not depend on.

## Order against the neighbours

- **v1.4** first. Waves 1 and 2 are on `dev`; wave 3 is in progress.
  What wave 2 changed for this draft: [grounding.md](grounding.md).
- **v1.5** (unmerged) adds an official PostgreSQL 18 with TimescaleDB's
  packages, and an option limited to some engines. A local 18 gives way
  to it ([formats.md](formats.md#precedence)).
- **v1.6** (unmerged) brings MySQL with two engines: its brick writes a
  declaration, with its own package repository.

## Open questions

None is the owner's now. O395 and O396, in
[open-questions.md](../../open-questions.md), are deferred to later
versions.

## Before the master spec

1. The architect's structural design: the loader gains a second source
   of engines, and a component that resolves and tests versions.
2. The security-advisor's check of pgwatch 4.2, pgCluu 4.0 and
   plpgsql_check 2.7.15.
3. The owner's word to consolidate.

## Documents

| Document | What |
|---|---|
| [procedure.md](procedure.md) | The command, its stages, the GM's workflow, refusals |
| [formats.md](formats.md) | The brick's declaration, the record, identity, precedence, the catalogue |
| [proof.md](proof.md) | What is proven, when; tools against databases, 13's missing tools; upgrades; security |
| [ranges.md](ranges.md) | Version ranges: the field, where it goes, what happens outside it, which items need one |
| [grounding.md](grounding.md) | What was read, built and run, brick by brick, and what was not |
