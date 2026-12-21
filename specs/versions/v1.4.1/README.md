# v1.4.1 — Adding a version of a tool

Status: **draft v1, opened 2026-12-21** on branch `v1.4.1-spec`, from
`dev` `84524841`. Not consolidated: the owner has not ruled on the
questions below. Nothing is built. Everything here is `(proposed)`
unless it is under "Settled".

**Register IDs used on this branch**: D915, O386–O393, from `doc-ids`.
The merge into `dev` must run `doc-ids compare`.

## Goal

A game master asked for "a game with PostgreSQL 15 and 17" can add those
versions to the game by a repeatable procedure, from a game clone,
without a development round. The same procedure serves any brick whose
tool has versions, today's and future ones (spec D915).

## Settled (the owner, 2026-12-21, D915)

- The deliverable is the procedure, reachable from the GM's side, not a
  one-off addition of 15 and 17.
- It is brick-neutral. `bastion`, `api` and `scheduler` may be left out.
- More tool versions, databases (MySQL) and bricks are expected later.
- It lands right after v1.4. The number 1.4.1 is a guess (O393).

## The design in brief (proposed)

1. One command, `gmctl engine add <brick> <version>`: resolve, build,
   test, record. [procedure.md](procedure.md)
2. Each brick declares in `brick.yaml` how a version is added, or why it
   takes none. [formats.md](formats.md)
3. An added version is a local record outside the tracked files. It
   changes no brick, no brick version and no existing image.
4. "Works" and "each fault works" are proven at different moments: the
   brick's own test at the addition, the scenario's faults by the
   hand-over check every game already runs. [proof.md](proof.md)
5. Making a version official stays development, starting from the same
   command's output.

## Scope

In (proposed; first cut in O389):

- the command, the declaration, the record and the loader's reading of
  it;
- `postgres` first, then `postgres-exporter`;
- every other brick declaring its recipe or its reason;
- the tools' declared range of database versions;
- the GM's definition (both dialects), setup skill and command
  reference.

Out:

- shipping 15 and 17 as official engines: they are this version's test
  cases;
- adding a new tool or database: development, as today;
- in-place upgrade images (`pair`) between added versions (O392);
- a chosen older minor ("15.8"): one release per version line, the
  newest. Hotfix missions stay on the roadmap;
- a PostgreSQL newer than the brick's current one: it needs development
  (the client library's major is asserted at build);
- older base systems, tools installed by hand (D649).

## Definition of done (draft)

From a game clone built as `publish-main` builds it:

1. `gmctl engine add postgres 15` and `17` each end with a passed test
   and a record; `git status` is clean afterwards.
2. One short scenario with a 15 node and a 17 node is set up, handed
   over, judged and torn down, under thirty minutes. Its faults read
   present before the hand-over and fixed after their fix.
3. `gmctl engine add postgres-exporter <older line>` passes, watching a
   15 node.
4. A version outside the brick's range, an exempt brick, a failed build
   and a failed test are each refused with a reason, leaving no record.
5. After the brick's version changes, the old record is refused with
   the command that renews it.
6. In development, `postgres`' stack test passes on 14, 15, 16, 17 and
   18, besides 13 and 19.
7. A development test refuses a brick that declares neither a recipe
   nor a reason.
8. No player-facing page shows how a version came into the game.

## Order against the neighbours

- **v1.4** first: its wave 2 is changing `tools/gm/model.py` and the
  `postgres` tests. Re-read this draft against v1.4 as built.
- **v1.5** (unmerged) adds an official PostgreSQL 18 with TimescaleDB's
  packages, and an option limited to some engines. It would be the
  procedure's first official user. A local 18 gives way to it
  ([formats.md](formats.md), "Precedence").
- **v1.6** (unmerged) brings MySQL with two engines: its brick writes a
  declaration, with its own package repository.

## Open questions

In [open-questions.md](../../open-questions.md), ranked: O386 (the proof
before a hand-over), O387 (security of added versions), O388 (where the
record lives), O389 (first cut), O390 (tools and databases), O391 (what
an added PostgreSQL lacks), O392 (upgrades), O393 (the number).

## Before the master spec

1. The owner's rulings on O386–O393.
2. A prototype: 15 and 17 built and run through the stack test. **No
   image of 14 to 18 has been built yet.**
3. The architect's structural design: the loader gains a second source
   of engines, and a component that resolves and tests versions.

## Documents

| Document | What |
|---|---|
| [procedure.md](procedure.md) | The command, its stages, the GM's workflow, refusals |
| [formats.md](formats.md) | The brick's declaration, the record, identity, precedence, the catalogue |
| [proof.md](proof.md) | What is proven, when; faults, domains, aging; tools against databases; security |
| [grounding.md](grounding.md) | What was read and checked, brick by brick, and what was not |
