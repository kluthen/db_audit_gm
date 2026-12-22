# v1.4.1 — Structural design

Status: **proposed, 2026-12-22**, the architect, on the measures of
[map.md](map.md) (`dev` at `a77d4c7d`). Nothing here is ruled. Where it
differs from the drafts, section 8 says so.

## 1. What the owner decides

Ranked by what they would cost to change later.

| # | Question | Recommendation | Section |
|---|---|---|---|
| 1 | A scenario was written on PostgreSQL 15.20 and this clone has 15.21. Which one plays? | Refuse, and name the command that installs 15.20 | 3.3 |
| 2 | Who lists the places a tool's versions come from: the program, or each brick? | Each brick, in its own file | 4.1 |
| 3 | May a brick add a small script where data cannot describe a version? | Yes, one optional script, only to read what a built image can do | 4.2 |
| 4 | How is a version range written when it is about another tool than the one carrying it? | Always with that tool's name | 5 |
| 5 | Where does an official version's exact download live? | In the brick's version list alone, no longer in its build file too | 4.3 |
| 6 | Do three monitoring tools change how their version is named ("3.16" for "3.16.0")? | Yes | 4.4 |
| 7 | May versions be added only on a machine that has Docker itself? | Yes, for this version | 6.3 |
| 8 | Do ranges on business processes and on module files get built now? | No: fix their form, build them at their first use | 5 |
| 9 | How much of the 10 000-line loader is reorganised? | Only its version code, 360 lines, moved unchanged | 7 |
| 10 | When are the project's lasting structure rules written? | Before v1.5 or v1.6 is built, not now | 10 |

## 2. The target

### Rules

1. **One answer.** A node's version comes from its `Definition`. The
   official list and the clone's records merge in one place, when the
   loader finds a brick. No other reader merges.
2. **One writer.** Only `gmctl engine` writes a record, through the
   module that owns its format.
3. **Dependencies go down.** The loader knows nothing of publishers,
   networks or tests.
4. **No brick name in the command.** What differs between bricks is in
   the brick.
5. **Official data never contains added data**: the catalogue, the
   sweep's inventory and `main` read tracked files only.

### Components

| Component | Responsibility | Owns |
|---|---|---|
| `tools/gm/base.py` | six helpers the loader and the engines share | — |
| `tools/gm/engines.py` | what an engine is: ids, ranges, entries, images; records read, merged, written | `local/engines/` |
| `tools/gm/model.py` | the loader, as today | — |
| `tools/gm/sources.py` | asks a publisher which release is newest, by kind of source | — |
| `tools/gm/engineadd.py` | the command: orders resolve, build, test, record | the logs of a run |
| `tools/brick-test/` | what every brick's test shares; ships on `main` | — |
| each brick | its recipe, Dockerfile and test | its `additions:` block |

### Order

`base` → `engines` → `model` → `fit`, `docker` → `engineadd`.
`sources` needs only `base`, and only `engineadd` calls it. No cycle is
added. No interface is needed: every call goes down.

Two committed checks hold it: one refuses an import against the order,
the other refuses a brick's id or a product's name written in
`engineadd.py` or `sources.py`. The second is the goal's measure, run at
every change instead of once.

## 3. The two sources of versions

### 3.1 The merge

In `find_definition`, for a brick of the catalogue only. A scenario that
carries its own copy of a brick gets no record.

1. The entries of `brick.yaml`.
2. Each record of this brick, at this brick version, whose engine is not
   official.
3. Each pair record whose two engines are both known: it extends the
   first one's `pair_with`, official or not.

**A record that no longer holds stops only the scenarios that pin it.**
The loader leaves it out, and the refusal of the pin names
`gmctl engine check`. Otherwise one old record would refuse every
scenario using that brick.

### 3.2 A version under test

The test runs before the record exists, so the loader cannot answer it.
The candidate entry is a file handed to the test by path. One command,
`gmctl engine show <brick> [--engine E] [--pair P] [--candidate FILE]`,
prints what a test needs (image, packages, data path). Every stack test
reads it from there, and `postgres`' own lookup goes. No loaded scenario
can ever see a candidate.

### 3.3 The exact release (decision 1)

A pin says "15", not "15.20". For an official version the brick's version
fixes the release; for an added one nothing does, and the same image name
could hold two releases. So:

- the image's name carries the release (`postgres:0.10.0-pg15.20`);
- `gmctl engine copy <scenario>` writes the copies, and the loader
  refuses a scenario that pins an added version without its copy. The
  drafts name no writer;
- when the copy and the clone's record differ:

| Option | Effect | Cost |
|---|---|---|
| **a. Refuse** and name `engine add --from <scenario>` | what was designed is what is played | switching between two scenarios re-runs a test (8 to 12 min for PostgreSQL) |
| b. Play the clone's, with a warning | nothing to do | a scenario's text or a fault can be wrong for the release played |
| c. Each scenario uses its own copy, the clone keeps only the proof | both play side by side | two places define a version; every reader needs the scenario |

**Recommended: a.** It keeps one answer in the clone. Two scenarios on
two releases of one line should be rare.

### 3.4 What the hand-over check learns

The drafts write each fault's result into the record. The record would
then have two writers, and hold a game's results in a file meant to be
sent upstream. **They go in a file of their own**,
`local/engines/seen/<brick>-<engine>.yaml`, written by the check through
`engines.py`. The record is written once.

## 4. The recipe

### 4.1 Its form (decision 2)

```yaml
additions:
  engines: ">=13,<19"
  line: 1                      # an engine is "15"; 2 for "3.13"
  sources:                     # the names an engine's source.kind may take
    pgdg: {type: apt, url: ..., suite: trixie-pgdg, component: main}
  packages: {...}              # as drafted, by build argument
  release: PG_PACKAGE          # the package whose version is the release
  image_suffix: "pg{release}"
  eol: postgresql              # optional
  inspect: additions/inspect   # optional, 4.2
  test: {script: tests/run-stack-test.sh, needs: [postgres]}
```

New against the drafts, each found by the probe:

- **`line`**: without it, "prometheus 3" would be accepted.
- **`release`**: which of several packages names the version.
- **`sources` belong to the brick.** The loader's fixed list (`pgdg`,
  `pgdg-archive`) goes: it checks an entry against its own brick. MySQL
  then adds its repository without touching the program. Its component
  differs by line (`mysql-8.4-lts`), so these fields take `{engine}`.
- **`needs`**: the images the test uses beside its own. The command
  builds them first; a fresh clone has none.

The alternative, the list in the program, makes every new repository a
change to the tools. Code stays needed for a new *type* of source only.

An entry's `knobs`, `settings_removed_after`, `pair_with`, `managed`,
`upstream_eol` and `notes` become optional: they mean nothing for
Prometheus. `additions:` is required by a test over `bricks/`, not by the
loader, or every fixture's brick would need one.

### 4.2 Reading a built image (decision 3)

The drafts' stage 4 compares settings with `postgres --describe-config`.
That is PostgreSQL's own, so it cannot be in the command. An optional
`inspect` script in the brick receives the image's name and prints three
entry fields at most: `knobs`, `settings_removed_after`, `managed`. The
command checks their form and merges them.

Without it, the command would need a branch per product, or the GM would
lose the list of what a version lacks. Three of the four bricks have no
script.

### 4.3 Where a pin lives (decision 5)

Today a download's version and checksum are in the Dockerfile. Once a
brick has two official versions they must be in its `engines:` list. **The
Dockerfile keeps no default**: a build without arguments fails. Two
copies would drift, and the sweep would read one while the build used the
other. The cost: a plain `docker build` stops working for these three
bricks; the command `gmctl fit` prints is the way, as for PostgreSQL 13.

**The vulnerability sweep follows.** `tools/go-sbom` writes one inventory
per binary and per brick, from the Dockerfile. It reads the official
`engines:` instead, for a brick that has them:

- one inventory per binary and official version. The current version
  keeps its path (`sbom/pgwatch.cdx.json`), another adds its engine
  (`sbom/pgwatch-4.2.cdx.json`); `.tech` lists both;
- its check fails when an official version has none;
- it never reads `local/engines/`. A game clone runs no sweep;
- Grafana has no recipe and stays read from its Dockerfile.

The change lands **with the first brick converted**, not with pgwatch
4.2: the check fails as soon as one checksum becomes an argument.

pgwatch 4.2 runs with its web interface off (`--web-disable=all`). The
brick starts it so and its test asserts the flag and the closed port.
Those checks carry no range: they must pass on 4.2.

### 4.4 Names of versions (decision 6)

`prometheus`, `postgres-exporter` and `pgwatch` have one unnamed version,
their exact release. With a list, the engine is `3.16` and `3.16.0` its
minor. Their generated player pages then read "Prometheus 3.16". No
tracked scenario pins the old form; only games already fitted record it,
and a new brick version stops those already.

### 4.5 In-place upgrades

The pair has its own record, naming the brick, its version, the two
engines and the exact release of each. It holds only while both engines
are still at those releases.

**The upgrade image must drop pgCluu and plpgsql_check itself.** Its
build fails as soon as 13 gains pgCluu (map, "Records that are wrong").
Both move to a build step of their own, skipped for a pair. The option
then needs to say it, since its range alone would accept a pair:

```yaml
options:
  - name: plpgsql
    engines: ">=13"
    pairs: false
```

This replaces `OPTION_ENGINES`. v1.5's TimescaleDB range has the same
form.

## 5. Ranges (decisions 4 and 8)

`engines:` stays as v1.2 has it wherever the range is about the item's
own brick. **Where it is about another tool, it names it**, because v1.6
brings MySQL, whose numbers mean something else, moves from MySQL to
PostgreSQL, and processes with a part on each:

| Item | Drafts | Proposed |
|---|---|---|
| Fault that depends on a move's target | `to_engines: ">=16"` | `to: {id: postgres, engines: ">=16"}`, the form of the entry holding it |
| Tool reading a database | `reads: {postgresql: ">=13"}` | the same: it names the product already |
| Business process, by part | `{target: ">=15"}` | `{target: {postgresql: ">=15"}}` |
| Module file | `{file, engines}` | the same |

- `to` applies to every change whose source is the fault's node. With no
  such change, the fault is refused.
- `reads` is judged where the loader already finds a tool's targets
  (`monitor_targets`). On an in-place upgrade both versions must fit.

**Build now**: the option's range, `to`, `reads`, the change check's
range, `applies` in a test. The first three have a user today, and D928
asks for the field on tests and faults. **Fix the form, build later**: the
process's and the module file's. No item needs either, and both can be
added without changing a file already written.

## 6. The test, and `main`

### 6.1 The shared kit

`tools/brick-test/` holds `check-base.sh` and one library: `pass`,
`fail`, `applies`, the counts, and the reading of `engine show`. Not
under `bricks/`: three tests take every folder there for a brick.
`game-mode/paths` does not change, since it strips `tools/tests/` alone.

**A change to a brick's folder bumps the brick**, so only the four recipe
bricks move to the kit now. `tools/tests/check-base.sh` stays as one line
calling the new file, and the other six bricks are untouched.

A check builds the published tree and refuses a recipe brick's test, or a
tool, that calls a file missing from it.

### 6.2 The contract

- **In**: `GMTEST_ENGINE`, `GMTEST_PAIR`, `GMTEST_CANDIDATE`, and
  `GMTEST_READS_ENGINE`, the version of the database a tool is tried on.
- **Out**: lines starting `PASS`, `FAIL`, `N/A`; exit 0 only with no
  failure and at least one pass. The ten tests print the first two today.

For a tool, the command picks the database's version from `reads`: the
current one if it fits, else the newest that does. The brick is the one
whose `technology.name` is the product. This is what carries over to
MySQL and its exporter.

### 6.3 Which Docker engine (decision 7)

The tests mount local files, so they cannot run on a remote engine.
**`engine add` works on the local one, and `--endpoint` goes.** A remote
playground then builds the image from the record, with the command `fit`
prints today. A clone whose machine has no Docker cannot add a version.
The alternative is to rewrite 16 mounts in four tests; it can come later
without changing a format.

## 7. `model.py` (decision 9)

**Move the 30 engine names to `engines.py`, unchanged, first and alone**;
six helpers go to `base.py`; `model.py` imports them back, so no caller
changes. It goes from 10 312 to about 9 950 lines.

| Option | For | Against |
|---|---|---|
| **a. The engine code only** | this version's change has one home; `engineadd` and the test kit need it without the loader | the file stays very large |
| b. Nothing | no move to review | records, merging and writing join the largest file |
| c. Split the loader by subject | what the file needs | no part of the goal; collides with v1.5 and v1.6 |

Wave 3 touches no line of it, so the move waits only for v1.4's release.

## 8. Where the drafts do not hold

| Draft | Finding | Change |
|---|---|---|
| "Data, not a script per brick" | reading an image's settings is the product's own | one optional script (4.2) |
| "`prometheus` as data only" | its Dockerfile holds a literal checksum, its test a literal version and two images | the measure becomes: **nothing under `tools/` changes** |
| The test reads added engines through the loader | there is no record yet | the candidate (3.2) |
| The record travels in the scenario | nobody writes the copy; releases may differ | `engine copy`, decision 1 |
| Suffix `pg{engine}` | two releases share an image name | `pg{release}` |
| Fault results in the record | two writers | a file apart (3.4) |
| `add --endpoint` | the tests mount local files | removed (6.3) |
| `to_engines`, a part's bare range | ambiguous with a second product | named (5) |
| pgCluu and plpgsql_check for 13 | breaks the 13-to-19 image | skipped for a pair (4.5) |
| `check-base.sh` "must move or be published" | moving it in all ten tests bumps ten bricks | the forwarding line (6.1) |

Holding as drafted: the record outside the tracked files, official
first, no version bump for an addition, the catalogue blind to records,
the pair's own record, the three levels of proof.

## 9. Growth, walked through

**MySQL (v1.6).** Its brick writes `additions:` with its repository, one
component per line. The resolver found 8.4 and 9.7 from such a block,
with their packages and ends of life, no code changed. Its test sources
the kit; its `inspect` reads MySQL's variables. Files opened elsewhere:
none for adding versions. Everything else MySQL needs (v1.6, section 5)
is its own work.

**A tool tied to a database's version** (`mysql-exporter`). `reads:
{mysql: ">=8.4"}` and a GitHub source. The loader must learn where that
tool's settings name its database: one branch in `monitor_targets`, as
for each monitoring tool today. The version side needs nothing.

**What does not fit without code:** a publisher that is neither an APT
repository nor GitHub releases (Grafana's site); a version that needs
another Dockerfile, which stays development; a tool delivered as a set of
libraries (`api`).

## 10. The project's documents

There is no `architecture.md` or `growth.md`, and this design does not
depend on them: section 2 states the rules it needs. `architecture.md` is
due at the milestone's close. `growth.md` is not worth bending this
version for, but **v1.5 and v1.6 add products, families and drivers, and
should not start without it** (decision 10).

## 11. The order of the cuts

After v1.4's release. Riskiest first, behind the guards.

| Cut | Content | It worked when |
|---|---|---|
| 1. Guards | the published-tree check, the import order, no brick name in the command | each fails on a planted fault |
| 2. The move | `base.py`, `engines.py` | the unit suite passes; no caller edited |
| 3. One tool, end to end | `postgres-exporter`: recipe, conversion, the kit, records, `show`, `add`, `copy`; `go-sbom` reads the list | **in a published tree**, `engine add postgres-exporter 0.20` ends with a record, and a scenario pinning it loads |
| **Stop** | the owner sees one addition, start to end | |
| 4. `postgres` | recipe, `inspect`, 13's tools, the pair's build step, the test's ranges | 15 and 17 are added with nothing typed; the 13, 19 and 13-to-19 images still build and pass |
| 5. Ranges | the option's, `to`, `reads`, the change check's | each refuses a planted case; no `OPTION_ENGINES` left |
| 6. `pgwatch` | recipe; 4.2 official, its inventory | 4.2's test passes on 13, web interface off; the sweep's check fails without its inventory |
| 7. Pairs | the pair form and its record | 15 to 17 upgraded by the players' wrappers |
| 8. `prometheus` | recipe, last | **no file under `tools/` changes.** If one must, stop: the design failed |
| 9. The GM's side | definitions in both dialects, setup skill, `engine check`, `remove`, `list`, results of the hand-over check | the thirty-minute scenario on 15 and 17 |

The exporter goes before `postgres`: its test is shorter, and it brings
in every new part, the database it needs included. If cut 3's condition
fails, work stops and comes to the owner.

Conversions bump each brick once. `postgres` moves the most pins (10
scenarios, 35 fixtures, 30 catalogue faults), so all its changes go in
cut 4.

## 12. Checked by probe

In throwaway copies of `a77d4c7d`, outside the repository. No image was
built and no container started: wave 3 was using this machine.

| Idea | Result |
|---|---|
| The engine code moves out | 30 names moved by script, no caller edited; with the merge added and three records present, the unit suite passes (2 444 tests, 26 skipped) |
| A record for another brick version | left in the merge's report, it refused a scenario that does not pin it: hence 3.1's rule |
| The merge in `find_definition` | with hand-written records, Brackwater loads with a 17 target; image and build command right; 13 offers the pair with 17; the catalogue unmoved |
| A resolver with no brick name | 13 to 19 of `postgres`, three GitHub tools, MySQL 8.4 and 9.7, `mysqld_exporter` 0.17: right. "12" and "prometheus 3" refused |
| What a published tree lacks | `check-base.sh` alone |
| `go-sbom` on a checksum argument | its check fails |

The resolver's pins for pgwatch 6.2.0 equal today's Dockerfile's.

**Not probed; the plan opens cut 3 and cut 4 with them:** a tool's stack
test on another version; any test from a published tree; the pair's build
with pgCluu skipped; `inspect`.

## 13. What is not known

- Whether older exporters and Prometheus 3.13 accept the bricks' flags.
- Whether a recipe holds over time: publishers rename files. A failed
  resolution writes nothing, so the harm is a refusal.
- **Official pins age too.** PostgreSQL's main index keeps up to three
  builds of a package, and 19's pinned pg_cron is already the second. The
  pins are all there today; one day a clone's first build will not find
  one. The recipe's archive source would answer it; the Dockerfile
  refuses that source now.
- The ends of life come from endoflife.date, a third party, the one place
  with all these products. It agrees with PostgreSQL's site on 19. Null
  when it does not answer.
- A fake-aged game writes the queries of postgres_exporter 0.21.1
  whatever version is pinned. A player could notice on an older one; the
  command's report should say so.
