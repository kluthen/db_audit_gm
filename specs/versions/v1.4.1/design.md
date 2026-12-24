# v1.4.1 — Structural design

Status: **revised, 2026-12-22; re-read 2026-12-23** against `dev` at
`59ed2913` (v1.4 released): every ruling and cut stands, two counts
corrected (3.2, 5.2). **Read again the same day against chunk 1's
probes** ([grounding.md](grounding.md#what-chunk-1s-probes-found)): no
cut and no condition falls; facts corrected in 6.1, 6.2, 13 and 14.
The architect, on the measures of
[map.md](map.md). The owner ruled that adding a
version upgrades the brick, in the repository, and agreed to the other
recommendations of the first design. This revision replaces the local
record. Section 1 says what is agreed and what is still asked.

## 1. What the owner decides

### Still to rule

| # | Question | Recommendation | Section |
|---|---|---|---|
| A | Must adding a version raise the brick's own version number? | No, when it only adds files | 3.2 |
| B | How is a scenario tied to the exact release it was written on? | It names it (15.20); another release in the brick refuses it | 3.3 |
| C | What does a contributor hand over, and where? | One clean commit, proposed into `dev`, completed there by us | 5 |
| D | When does an added version count as fully supported? | When a release of the game has tested it with every fault | 4 |
| E | PostgreSQL 19 is built from "the newest 19". Pin it like 13? | Yes | 3.3 |

B is the form the agreed refusal takes now.

### Agreed, checked against the new model

| First design's ruling | Now |
|---|---|
| 1. Refuse when the releases differ | kept, simpler: see B |
| 2. Each brick lists where its versions come from | unchanged |
| 3. One optional script to read a built image | unchanged; its answers go into the version's file |
| 4. A range about another tool names that tool | unchanged |
| 5. A download's details live in the version list alone | unchanged; the list is now a folder |
| 6. "3.16" for "3.16.0" | unchanged |
| 7. Only on a machine that has Docker | **meaning changed**: Docker is needed where the command runs. The result is in the repository, for everyone |
| 8. Process and module-file ranges later | unchanged |
| 9. Only the loader's version code moves | kept, for a smaller reason (section 8) |
| 10. Lasting structure rules before v1.5 or v1.6 | unchanged |

## 2. The target

### Rules

1. **One source.** A brick's versions are in its folder, tracked. Nothing
   local adds to them.
2. **One file per version.** Adding one adds a file and changes none.
3. **One writer.** `gmctl engine` writes that file; people edit it only
   in development.
4. **Not usable before its test passed.** The loader refuses it.
5. **No brick name in the command.** What differs is in the brick.

### Components

| Component | Responsibility | Owns |
|---|---|---|
| `tools/gm/base.py` | six helpers the loader and the engines share | — |
| `tools/gm/engines.py` | what an engine is: ids, ranges, entries, images; its file read and written | `bricks/*/engines/` |
| `tools/gm/model.py` | the loader, as today | — |
| `tools/gm/sources.py` | asks a publisher which release is newest, by kind of source | — |
| `tools/gm/engineadd.py` | the command: orders resolve, write, build, test, commit; undoes them; reports | — |
| `tools/gm/runner.py` | runs a command, logs it, handles an interruption, keeps a second run out | `local/engine-logs/` |
| `tools/gm/gitrepo.py` | the repository the version is committed in | — |
| `tools/gm/images.py` | whether Docker is free; the images a run builds and takes back | — |
| `tools/brick-test/` | what every brick's test shares; ships on `main` | — |
| each brick | its recipe, Dockerfile and test | its `additions:` block |

Order: `base` → `engines` → `model` → `fit`, `docker` → `images` →
`engineadd`; `sources`, `runner` and `gitrepo` need only `base`, and only
`engineadd` calls them and `images`. Every call
goes down, so no interface is needed. Two committed checks hold this: one
on the imports, one refusing a brick's id or a product's name in the
command's five modules: `engineadd.py`, `runner.py`, `gitrepo.py`,
`images.py`, `sources.py`.

## 3. A version in the brick

### 3.1 The file

`bricks/postgres/engines/15.yaml`:

```yaml
engine: "15"
minor: "15.20"
status: supported              # upstream's support, as today
upstream_eol: 2027-11-11
source: {kind: pgdg, packages: {PG_PACKAGE: "15.20-1.pgdg13+1", ...}}
image_suffix: pg15.20
proven: {by: addition, brick: "0.10.0", date: 2027-01-12, passed: 383, not_applicable: [...]}
```

**Why a file, not a line in `brick.yaml`:** every generated network
overview records `brick.yaml`'s digest. In a probe, writing 17 there
refused two of the ten scenarios, neither of which uses 17. With the
file, none. It also keeps the hand-written comments, and two people's
additions never touch the same file.

- **The four recipe bricks move their whole list there**, 13 and 19
  included, so a brick has one place. `brick.yaml` keeps the default
  engine and the recipe. In a probe the build commands of 13, 19 and the
  upgrade image came out identical.
- A brick with a list in `brick.yaml` still loads (fixtures); one with
  both is refused.
- `engines.py` joins the folder to the brick's data. Its readers: the
  loader, the catalogue, the brick check, `go-sbom` and the tests.
- **An in-place upgrade** has a file too, `engines/15-17.yaml`: the two
  engines, the release of each, and its own `proven`. It replaces
  `pair_with`, and holds only at those releases.
- **A version whose build differs** may bring its own Dockerfile
  (`build.dockerfile`, which v1.2 has). That is a developer's work. The
  command never writes a Dockerfile: for the four bricks the existing one
  takes the version as an argument.

### 3.2 The brick's version (ruling A)

Today any change to a brick's folder raises its version, tests excepted,
and faults and scenarios name exact versions. For `postgres` that is 30
faults, 10 scenarios and 34 fixtures, per addition.

**Proposed: a change that only adds files under `engines/`, or the
Dockerfile one of them names, does not raise it.** No existing image,
page or default changes, so nothing that names `0.10.0` means anything
else. The new image has its own name (`0.10.0-pg15.20`). Faults and
scenarios are untouched: which faults fit 15 is their engine range's
business.

Everything else still raises it: the shared Dockerfile, the scripts, the
pages, the default engine, and **changing the pins of a version a
release has proven**. This amends v1.2's 5.2 and the format skill.

| Option | Cost |
|---|---|
| **a. No raise for pure additions** | "`postgres` 0.10.0" no longer says which versions a clone has; the refusal and `engine list` do |
| b. Raise it, as today | about 75 files edited per addition, in conflict between any two contributors |
| c. Faults and scenarios name ranges of brick versions | loses the exact pin, which protects faults from a changed brick |

### 3.3 The exact release (rulings B and E)

**Is 15.20 against 15.21 still a question? For a version a release has
proven, no:** its pins change only with the brick's version, which
scenarios already name. For an added one, yes: a clone may add 15.20
while `dev` takes 15.21, both under the same brick version.

So the pin names it: `brick: {id: postgres, version: 0.10.0, engine:
"15", release: "15.20"}`.

- **Required** while the version is proven by its addition only;
  optional after.
- Different from the brick's: **refused**, with the way out. If the
  version is not yet proven by a release: `gmctl engine add postgres 15
  --release 15.20`, which replaces the file after its test. If it is: the
  scenario is reviewed for the new release and re-pinned.
- Missing altogether, on another machine: the same command.

This keeps the owner's intent and drops the copy in the scenario. **Its
limit:** PostgreSQL's index holds three releases of a line, so 15.20
stops being installable that way after some months. The commit carries
the pins, not the packages. The refusal then says so.

**19 is the exception today.** Its file says 19.0, but the build takes
the newest 19 published. The refusal would not see the difference.
Pinning it (one line) closes that. It means a minor update of 19 becomes
a change we make, no longer one that arrives by itself.

## 4. What the list says (ruling D)

Two facts, kept apart: `status` is the publisher's support, `proven` is
ours.

| `proven` | Meaning | The loader |
|---|---|---|
| absent | being added, or the test failed | refuses the pin |
| `by: addition`, this brick version | passed its brick's test once | accepts, `release` required |
| `by: addition`, an older brick version | passed before the brick changed | refuses, names `gmctl engine test` |
| `by: release` | tested by a release of the game | accepts, as 13 and 19 today |

`gmctl engine list` and `bricks/CATALOGUE.md` show it as a column:
"addition" or "release".

**A version becomes `by: release`** when a release's gate has, for it:
the brick's test, every catalogue fault in range seen planted and fixed,
its vulnerability check and inventory, and its lines in the brick's
pages. Someone in development then edits the one field. No image changes,
so the brick's version does not either. The game need not support every
addition so: one may stay "addition" for good.

A brick change does not oblige us to re-test every addition. `engine
test` runs again for the one somebody needs.

## 5. From a clone to the repository (ruling C)

### 5.1 The command

`gmctl engine add` works the same everywhere:

1. Refuse early, as drafted; also when the brick's folder has uncommitted
   changes, or git has no author name.
2. Resolve. Write the file, without `proven`.
3. Build, read the image, test.
4. Fill in `proven`, and **commit that one file**, no other change in the
   checkout with it.
5. On a failure: the file and the image are removed.

**Where it commits:** on the current branch, except on `main`, where it
first creates or switches to the local branch `engines`. One commit per
version. It never pushes. A game runs from that branch: `tools/play`
refuses only `dev`.

The verbs: `list`, `add` (with `--release`, `--upgrade-to`), `test`, and
`show`, which the brick tests read. `copy`, `check` and `remove` go: git
does their work.

### 5.2 The request goes to `dev`

**Never to `main`**: `publish-main` rebuilds `main` from `dev`, so what
is merged there disappears at the next publish. Nor straight from the
clone's branch: `main` and `dev` parted long ago, and the request would
show 2 091 changed files. The commit is carried onto `dev`:

```sh
git fetch origin dev
git switch -c add-postgres-15 origin/dev
git cherry-pick <commit>
```

In a probe the result was one file. It applies because the path is the
same in both trees and is new.

**This version builds only the clean commit**, and writes these lines in
the game's README. Pushing and opening the request are steps taken on the
user's word, by hand. A command for it can come later (O396) without a
format change.

### 5.3 Who completes it

A clone has no inventories, no `.tech`, no unit tests. **We complete it
on the request's branch, before merging.** Two existing tests make sure:

| Missing | Completed by | What fails until then |
|---|---|---|
| `CATALOGUE.md` | `gmctl catalogue` | its test |
| The inventory, for a downloaded program | `tools/go-sbom generate` | its test |
| `.tech` | security-advisor, with its check | nothing: a step of the procedure |
| A second look at the pins | a developer re-runs `engine test` | nothing: a step |

The commit leaves the catalogue alone, so two requests never conflict.
In a clone, `engine list` replaces it.

**When we add a version ourselves**, it is the same command on a branch
of `dev`, completed in the same change. It reaches `main` at the next
publish.

### 5.4 The clone's next update

`main` moves forward; the clone's `engines` branch is brought up with
`git switch main && git pull && git switch engines && git rebase -X ours
main`. In a probe with 15 now official and 17 still local: **the
official 15 won and the clone's commit for it was dropped; 17 stayed.**
Without the option, git stops on a conflict. A scenario on 15.20 is then
refused if the official one is 15.21 (3.3).

The README asks for a fresh clone per use. An addition nobody proposed is
then left behind in the old clone, and adding it again is the way.

## 6. The recipe

### 6.1 Its form

```yaml
additions:
  engines: ">=13,<=19"
  line: 1                      # an engine is "15"; 2 for "3.13"
  sources:                     # the names an engine's source.kind may take
    pgdg: {type: apt, url: ..., suite: trixie-pgdg, component: main}
  packages: {...}              # as drafted, by build argument
  release: PG_PACKAGE          # the package whose version is the release
  image_suffix: "pg{release}"
  eol: postgresql              # optional
  inspect: additions/inspect   # optional
  test: {script: tests/run-stack-test.sh, needs: [postgres]}
```

- `line` refuses "prometheus 3". `release` says which package names the
  version.
- **`sources` belong to the brick**; the loader's fixed list goes. MySQL
  adds its repository without touching the program, its component by line
  (`mysql-8.4-lts`), so these fields take `{engine}`.
- `needs`: the images the test uses beside its own, built first. A fresh
  clone has none.
- **`inspect`** receives two image names, the built one and the brick's
  current version's, and prints at most `knobs`, `settings_removed_after`
  and `managed`. It is where `postgres --describe-config` goes, and "the
  settings the current version refuses" cannot be read from one image.
  The command builds the current version's image first when it is missing.
  Only `postgres` has one now.
- An entry's fields that mean nothing for Prometheus become optional.
- A test over `bricks/` requires the block or its reason; the loader does
  not, or every fixture's brick would need one.

### 6.2 Pins and the vulnerability sweep

The Dockerfile keeps no default version or checksum: a build without
arguments fails, and the command `gmctl fit` prints is the way.

`tools/go-sbom` reads the brick's `engines/` instead of the Dockerfile,
for the bricks that have one: **one inventory per binary and tracked
version.** The current version keeps its path (`sbom/pgwatch.cdx.json`),
another adds its engine (`sbom/pgwatch-4.2.cdx.json`); `.tech` lists
both. This covers additions too, once they reach `dev`; a clone runs no
sweep. Grafana stays read from its Dockerfile.

The change lands **with the first brick converted**: the tool's check
fails as soon as one checksum becomes an argument.

pgwatch 4.2 runs with its web interface off (`--web-disable=all`). The
brick starts it so and its test asserts the flag and the closed port.
Those checks carry no range: they must pass on 4.2.

**A tool's versions may differ in how they are started or read. That is
the brick's programs' business**, as `postgres`' already are by major: one
program with both forms, never a key of the recipe. Two cases are known:

- postgres_exporter takes its data source as flags from 0.21, as
  variables before. The recipe's range starts at the oldest line tried.
- pgwatch 4.2 empties its metrics page at each reading, whoever reads;
  6.2 does not. On 4.2 only Prometheus may read it regularly, so the
  brick's health check and validator stop reading it.

### 6.3 The upgrade image

Its build fails as soon as 13 gains pgCluu, and plpgsql_check would enter
it unnoticed (map, "Records that are wrong"). Both move to a build step
of their own, skipped for a pair. The option then says it:

```yaml
options:
  - name: plpgsql
    engines: ">=13"
    pairs: false
```

This replaces `OPTION_ENGINES`. v1.5's TimescaleDB range has the same
form.

### 6.4 Ranges

`engines:` stays as v1.2 has it where the range is about the item's own
brick. About another tool, it names it:

| Item | Form | Built |
|---|---|---|
| Option | `engines`, `pairs` | now |
| Fault that depends on a move's target | `to: {id: postgres, engines: ">=16"}` in its entry | now |
| Tool reading a database | `reads: {postgresql: ">=13"}` | now |
| Change check | `engines` | now |
| Business process, by part | `{target: {postgresql: ">=15"}}` | at its first use |
| Module file | `{file, engines}` | at its first use |

- `to` applies to every change whose source is the fault's node; with
  none, the fault is refused.
- `reads` is judged where the loader finds a tool's targets
  (`monitor_targets`). On an upgrade node both versions must fit.

**The hand-over check writes nothing about versions.** The drafts had it
note each fault seen or failed; in a tracked file that would put a game's
results in the repository. The check's own output and the game's local
files hold them. A fault that fails because of the version shows a
missing range: an issue, or a change in development.

## 7. The test

`tools/brick-test/` holds `check-base.sh` and one library: `pass`,
`fail`, `applies`, the counts, and the reading of `engine show`. Not
under `bricks/`: tests take every folder there for a brick. All ten
bricks' tests call the new place; a change confined to `tests/` raises no
brick's version. `game-mode/paths` does not change. A check builds the
published tree and refuses a brick's test, or a tool, that calls a file
missing from it.

- **In**: `GMTEST_ENGINE`, `GMTEST_PAIR`, `GMTEST_READS_ENGINE` (the
  database a tool is tried on).
- **Out**: lines starting `PASS`, `FAIL`, `N/A`; exit 0 only with no
  failure and at least one pass.

The version's file is there when the test runs, so `engine show` reads it
like any other; the first design's separate candidate file goes.

For a tool, the command picks the database's version from `reads`: the
current one if it fits, else the newest that does.

**Docker is needed on the machine that runs the command**: the tests
mount local files, 16 times in the four bricks. There is no `--endpoint`.
A remote game's image is built from the brick, with the command `fit`
prints.

## 8. What falls away, what stays

| Falls away | Stays |
|---|---|
| `local/engines/`, its precedence and its validity check | `engines.py`: the file's one reader and writer |
| The copy in the scenario, `engine copy` | `sources.py`, unchanged |
| The results file, the candidate file | `engineadd.py`, plus a commit |
| `engine check`, `engine remove`, `add --official` | the test kit |

**Is the move out of `model.py` still worth it?** Yes, by less. There is
no merge to house any more. What remains: a file format needs one owner
that reads and writes it, and the catalogue, `go-sbom` and the brick
tests need it without the loader. It costs one mechanical step, already
shown to pass the unit suite. It is 30 names, 357 lines, moved unchanged;
splitting the rest is no part of this goal.

## 9. Growth, walked through

**MySQL (v1.6)** writes `additions:` with its repository. The resolver
found 8.4 and 9.7 from such a block, with their packages and ends of
life, no code changed. Everything else MySQL needs (v1.6, section 5) is
its own work. **A tool tied to it** (`mysql-exporter`) adds `reads:
{mysql: ">=8.4"}`, one branch in `monitor_targets` with its line in
`MONITOR_SEEDS`, and one entry in `WAYS` (`monitoring.py`), what the
hand-over check reads as its data, as each monitoring tool has today. A
test keeps the two tables on the same bricks.

**v1.5's PostgreSQL 18** is an addition whose shared Dockerfile also
gains TimescaleDB's packages, so that one raises the brick's version. If
18 was added before, its file is replaced in the same change.

**Not without code:** a publisher that is neither an APT repository nor
GitHub releases (Grafana's site); a tool delivered as a set of libraries
(`api`).

## 10. The GM's permission

- The GM may run `gmctl engine add` and `test`. The command writes one
  file under `bricks/<brick>/engines/` and commits it on a branch.
- **The GM itself edits nothing under `bricks/`**, writes no Dockerfile,
  and never commits, pushes or opens a request by other means. On a
  failure it offers another version.
- Pushing is the initiator's act, or done on their word.
- Both definitions of the GM say so, in the same commit. This is stance:
  neither tool's settings block an edit under `bricks/` today.
- The file holds versions, pins and test counts, no fault. The players'
  assistant's allow-list already leaves it out.

## 11. The project's documents

There is no `architecture.md` or `growth.md`; section 2 states the rules
this version needs. `architecture.md` is due at the milestone's close,
`growth.md` before v1.5 or v1.6 is built.

## 12. The order of the cuts

After v1.4's release.

| Cut | Content | It worked when |
|---|---|---|
| 1. Guards | the published-tree check, the import order, no brick name in the command | each fails on a planted fault |
| 2. The move | `base.py`, `engines.py` | the unit suite passes; no caller edited |
| 3. One tool, end to end | `postgres-exporter`: its `engines/` folder, recipe, the kit, `proven`, the pin's `release`, `show`, `add`; `go-sbom` reads the folder | **in a clone of a published tree**, `add postgres-exporter 0.20` ends with one commit of one file; a scenario pinning it loads; the commit applies to `dev` |
| **Stop** | the owner sees one addition, from command to a commit on `dev` | |
| 4. `postgres` | folder, recipe, `inspect`, 13's tools, the upgrade image's build step, the test's ranges, 19 pinned if ruled | 15 and 17 are added with nothing typed; 13, 19 and 13-to-19 still build and pass |
| 5. Ranges | the option's, `to`, `reads`, the change check's | each refuses a planted case; no `OPTION_ENGINES` left |
| 6. `pgwatch` | recipe; 4.2 added by the command, completed as 5.3 says | 4.2's test passes on 13, web interface off; the sweep's check fails without its inventory |
| 7. Upgrades | `--upgrade-to` and the pair's file | 15 to 17 upgraded by the players' wrappers |
| 8. `prometheus` | recipe, last | **no file under `tools/` changes.** If one must, stop: the design failed |
| 9. The GM's side | definitions in both dialects, setup skill, `list`, `test`, the README's lines on proposing and updating | the thirty-minute scenario on 15 and 17, from a clone's branch |

If cut 3's condition fails, work stops and comes to the owner. Each
converted brick raises its version once; `postgres` moves the most pins,
so all its changes go in cut 4. At v1.4.1's release gate, pgwatch 4.2
becomes `by: release`. 15 and 17 are test cases and are not kept (D920).

## 13. Checked by probe

In throwaway copies of `a77d4c7d` and a throwaway clone. No image was
built and no container started, to stay out of wave 3's way.

| Idea | Result |
|---|---|
| The engine code moves out | 30 names moved by script, no caller edited; the unit suite passes (2 444 tests, 26 skipped), with the first design's merge in place |
| 17 written into `brick.yaml` | 2 of 10 scenarios refused |
| 17 in `engines/17.yaml` | 0 of 10 refused; its image name and build command right |
| 13, 19 and the pair moved to files | the same three build commands |
| A clone's commit onto `dev` | one file |
| The clone's update after 15 became official | official wins, 17 kept |
| A resolver with no brick name | `postgres` 13 to 19, three GitHub tools, MySQL 8.4 and 9.7, `mysqld_exporter`: right |
| What a published tree lacks | `check-base.sh` alone |
| `go-sbom` on a checksum argument | its check fails |

**Probed since, by chunk 1, with images built:** the unit suite with the
folder in place, a test from a published tree, the upgrade image without
pgCluu and Prometheus 3.13 hold; `inspect` holds with two images;
postgres_exporter 0.20 and pgwatch 4.2 need their brick's programs
changed (6.2).

## 14. What is not known

- Whether any line of a tool but those chunk 1 tried (postgres_exporter
  0.20, pgwatch 4.2, Prometheus 3.13) runs under its brick's programs. The
  brick's test says so at the addition, and a failure leaves nothing.
- Whether contributors can push at all: from outside, GitHub needs a fork
  of the repository, which is the user's to make.
- Official pins age: PostgreSQL's index keeps up to three builds of a
  package, and 19's pinned pg_cron is already the second. All are there
  today.
- The ends of life come from endoflife.date, a third party. Null when it
  does not answer.
- A fake-aged game writes the queries of postgres_exporter 0.21.1
  whatever version is pinned; the command's report should say so.
