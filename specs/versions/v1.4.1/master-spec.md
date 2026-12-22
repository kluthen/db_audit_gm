# db_audit_gm v1.4.1 — Master specification: adding a version of a tool

Status: **consolidated 2026-12-22, awaiting the owner's approval.** No
build plan is written before it.

Every point is stated as fact, except four working choices the owner has
not yet seen, marked **[to approve]**, and one open question (section
16). Approving this document approves the four.

Companions: the [access model](access-model.md), a delta;
[version ranges](ranges.md), item by item; the architect's
[structural design](design.md) and [coupling map](map.md); the evidence,
in [proof.md](proof.md) and [grounding.md](grounding.md).

## 1. Concept and objective

**The objective is to streamline "adding a version" to a brick.** A
customer runs PostgreSQL 15; the game knows 13 and 19. Today, adding 15
is a round of development by hand. With v1.4.1 it is one command:

```
gmctl engine add postgres 15
```

It finds the newest 15, builds its image, tests it, and files it in the
brick, in the repository, as one commit. The change then reaches everyone
the way any change does: we commit it on `dev`, or someone working in a
copy of the game proposes it to us.

The deliverable is the procedure, for any brick, not PostgreSQL 15.

## 2. Scope

### In scope

- The command `gmctl engine` (section 5).
- One file per version in the brick, and the brick's recipe (section 4).
- Recipes for `postgres`, `postgres-exporter`, `pgwatch` and
  `prometheus`. Every other brick states why it has none.
- What PostgreSQL 13 lacks: pgwatch 4.2, pgCluu 4.0, plpgsql_check 2.7
  (section 9).
- The PL/pgSQL module from PostgreSQL 13 up.
- Upgrades between added versions, between two servers and in place
  (section 10).
- Version ranges on faults, tests, options and tools (section 8).
- The game master's side: its definitions, setup skill and command
  reference, in both dialects; the game's README.

### Out of scope

- **14 to 18 as versions the game ships.** 15 and 17 are this version's
  test cases and are not kept.
- A new tool, a new database product, or a PostgreSQL newer than the
  brick's current one: development, as today.
- **Choosing an older release** ("15.8") for its known bugs. One release
  per version line, the newest when added. Hotfix missions stay on the
  roadmap.
- Older base systems, and tools installed by hand.

### Later, with their place kept

- **Fogbank's managed mode on added versions.** The format already lets a
  managed server name its version; an added one says it has no managed
  mode. What is missing is the managed test on that version and Fogbank's
  settings lists, written for 19.
- **A command that opens the merge request.** Until then the request is
  opened by hand (section 6).
- **Handwritten substitutes** for a tool that does not fit a database's
  version, a small script in pgwatch's place for example.
- **Version ranges on business processes and module files**: added at
  their first use. Every file of today loads on 13 and 19.

## 3. Who it serves

- **The game master** needs a version for a scenario, and may add it
  while designing, never after the hand-over.
- **The initiator** may ask for a version. They are told what adding
  takes and what is less certain, and decide.
- **The developer** adds a version for a release, completes a proposed
  one, or writes a new brick.
- **The contributor** is anyone who added a version in a copy of the game
  and proposes it.
- **The players** see a version as what the customer runs. No page of
  theirs says how it came into the game.

Rights are in the [access model](access-model.md).

**Words.** An *engine* is a version line of a brick's tool, as since v1.2:
PostgreSQL `15`, postgres_exporter `0.20`. Its *release* is the exact
one, `15.20`. Messages say "Docker engine" for the other meaning.

## 4. A version in the brick

### 4.1 One file per version

`bricks/<brick>/engines/<engine>.yaml`, tracked:

```yaml
engine: "15"
minor: "15.20"
status: supported              # the publisher's support
upstream_eol: 2027-11-11       # null when the publisher states none
source: {kind: pgdg, packages: {PG_PACKAGE: "15.20-1.pgdg13+1", ...}}
image_suffix: pg15.20
proven: {by: addition, brick: "0.10.0", date: 2027-01-12, passed: 383, not_applicable: [...]}
```

- **Adding a version adds this file and changes none.** Written into
  `brick.yaml` instead, a version makes scenarios that do not use it
  stale, because each scenario's network overview records that file's
  digest (two of ten, in a probe). A file also spares the hand-written
  comments, and two people's additions never touch the same one.
- **Only the command writes it.** Developers may edit it.
- The four recipe bricks move their whole list there. `brick.yaml` keeps
  the default engine and the recipe. A brick with its list in
  `brick.yaml` still loads; one with both is refused.
- The current engine keeps its plain image name, so existing scenarios
  keep theirs.
- The file holds no fault, no game and no machine.

**The command never writes a Dockerfile.** For the four bricks, the
existing one takes the version as an argument, and the new image is built
from it. A version whose build truly differs brings its own Dockerfile
beside it, named in its file: a developer's work.

### 4.2 The brick's own version number **[to approve]**

A change that only adds files under `engines/`, or a Dockerfile one of
them names, **does not raise the brick's version**. The brick gains a
version of its tool; its number stays.

Faults and scenarios name a brick's exact version. Raising it for
`postgres` means editing 30 faults, 10 scenarios and 35 fixtures, for a
change that alters none of them, and any two contributors would conflict.

Everything else still raises it: the shared Dockerfile, the scripts, the
pages, the default engine, and changing the pins of a version a release
has proven. The cost: "`postgres` 0.10.0" no longer says which versions a
copy of the game has. `gmctl engine list` does.

### 4.3 The recipe

`brick.yaml` gains `additions:`, as data:

```yaml
additions:
  engines: ">=13,<19"          # what the recipe is written for
  line: 1                      # an engine is "15"; 2 for "3.13"
  sources:
    pgdg: {type: apt, url: ..., suite: trixie-pgdg, component: main}
  packages:                    # by build argument
    PG_PACKAGE: {name: "postgresql-{engine}"}
    PLPGSQL_CHECK_PACKAGE: {name: "postgresql-{engine}-plpgsql-check"}
    PG_CLUU_PACKAGE:
      - {name: pgcluu, engines: ">=17"}
      - {name: pgcluu, engines: "<17", version: "4.0"}
  release: PG_PACKAGE          # the package whose version is the release
  image_suffix: "pg{release}"
  eol: postgresql              # optional
  inspect: additions/inspect   # optional
  test: {script: tests/run-stack-test.sh, needs: [postgres]}
```

or `additions: {none: "<reason>"}`.

- Two kinds of source: an APT repository, and GitHub releases. They
  belong to the brick, so MySQL's repository will need no code.
- `inspect` is a script of the brick that reads the built image and
  prints what differs from the current engine: settings missing or
  removed, defaults that differ. Only `postgres` has one.
- `needs` names the images the test uses, built first.
- A test in development refuses a brick with neither a recipe nor a
  reason. `grafana` and `pgbouncer` say "not yet": each needs a source of
  its own. `bastion`, `api`, `scheduler` and `health-check` have no
  version worth choosing.
- **An exact release and its checksum live in the version's file alone.**
  The converted Dockerfiles keep no default: a build without arguments
  fails, and `gmctl fit` prints the command.

### 4.4 Supported by whom **[to approve]**

`status` is the publisher's support. `proven` is ours:

| `proven` | Meaning | A scenario naming it |
|---|---|---|
| absent | being added, or its test failed | refused |
| by addition, on this brick version | its brick's test passed once | accepted, with the exact release |
| by addition, on an older brick version | the brick changed since | refused, naming `gmctl engine test` |
| by release | tested by a release of the game | accepted |

**A version is fully supported when a release of the game has tested
it**: the brick's test, every catalogue fault in its range seen planted
and fixed, the vulnerability check and inventory, and its lines in the
brick's pages. A developer then changes that one field; no image changes.
An added version may stay "by addition" for good, and a change of the
brick does not oblige us to test every addition again.

13 and 19 start "by release", on the strength of the releases that
shipped them.

### 4.5 The exact release **[to approve]**

A scenario on an added version names its release:
`brick: {id: postgres, version: 0.10.0, engine: "15", release: "15.20"}`.

- Required while the version is proven by addition only, optional after.
  Someone may add 15.20 in their copy while we take 15.21.
- **If the brick has another release, the scenario is refused**, with the
  way out. Not yet proven by a release: `gmctl engine add postgres 15
  --release 15.20`, which replaces the file once its test passes. Proven:
  the scenario is reviewed for the new release and renamed.
- If the brick lacks the version, the refusal gives the same command.
- **Limit**: PostgreSQL's repository keeps about three releases of a
  line. After some months 15.20 can no longer be installed this way, and
  the refusal says so.

## 5. The command

| Verb | What it does |
|---|---|
| `list [<brick>]` | the versions of each brick, their support, by whom proven, and what may be added |
| `add <brick> <engine> [--release <r>]` | the steps below |
| `add postgres <engine> --upgrade-to <engine>` | the in-place upgrade image of two versions present: same steps |
| `test <brick> <engine>` | runs the test again on this brick version, and records it |
| `show <brick> <engine>` | the version's data, for the brick tests |

### 5.1 Steps of `add`

1. **Refuse early**: the brick has a reason instead of a recipe; the
   version is outside the recipe's range, or already usable; a game is
   deployed on this Docker engine; the brick's folder has other
   uncommitted changes; git has no author name; the local branch is
   behind `main` (section 6.1).
2. **Resolve** the newest release, its packages and checksums; print
   them; write the file without `proven`.
3. **Build** the image from the brick's Dockerfile, then read it.
4. **Test** it with the brick's own test.
5. **Commit** that one file, now `proven`, and nothing else.
6. **Report**: the release, its end of life, what it lacks, which faults
   are in range, and for each tool the version that reads it, or that
   none does.

On a failure, the file and the image are removed, the log kept, and the
step named. A file left by an interrupted run is unusable, having no
`proven`, and the next `add` of that version replaces it.

**It never pushes and never opens a request.**

**Time**: 8 to 12 minutes for PostgreSQL, almost all of it the test.
Docker is needed on the machine that runs the command. A version's file
serves every machine: for a remote game, `gmctl fit` prints the build
command.

### 5.2 No brick name in the command

What differs between bricks is in the brick. A committed check refuses a
brick's or a product's name in the command's code. This is what "for any
brick" rests on, and `prometheus` tests it (section 14).

## 6. From a copy of the game to everyone **[to approve]**

### 6.1 Where it commits

On the current branch; on `main`, on a local branch `engines`, which it
creates or switches to. One commit per version. Games run from that
branch.

If `engines` does not contain the current `main`, the command refuses
and prints the update:

```sh
git switch main && git pull && git switch engines && git rebase -X ours main
```

A version that became ours meanwhile wins, and the local commit for it
disappears; the others stay.

### 6.2 The request goes to `dev`

`main` is rebuilt from `dev` at every publish, so what is merged into
`main` is lost at the next one. And the two histories parted long ago: a
request made straight from the copy's branch would show 2 051 changed
files. So the one commit is carried onto `dev`:

```sh
git fetch origin dev
git switch -c add-postgres-15 origin/dev
git cherry-pick <commit>
```

The game's README gives these lines. Pushing and opening the request are
done on the person's word. From outside the project, this needs a fork of
the repository.

### 6.3 We complete it

A copy of the game has no inventory, no list of technologies and no unit
tests. On the request's branch, before the merge:

| Added by us | What fails until then |
|---|---|
| the brick catalogue | its test |
| the inventory, for a downloaded program | its test |
| the list of technologies, with the security check | nothing: a step |
| a second run of the test | nothing: a step |

**When we add a version ourselves**, it is the same command on a branch
of `dev`, completed in the same change, published to `main` later.

## 7. What is proven, and when

| Level | Shows | When |
|---|---|---|
| The brick | the tool serves; its wrappers, validator, snapshot and checks work | when added |
| The scenario | its data loads, its load runs, each planted fault reads present, each monitoring tool gets data | at setup, by the hand-over check |
| The catalogue | every fault, planted and fixed | in development, for a release |

- **A fault without a range is expected to work on every version**, and
  may be picked. The hand-over check judges every planted fault in every
  game, and a failure forbids the hand-over. Running the whole catalogue
  at each addition would cost some 42 minutes more and prove faults
  nobody picked.
- **One check is new there**: a monitoring tool with no data from a
  database it watches fails the hand-over. On 13, pgwatch 6.2 reports the
  database up while collecting nothing, and today no check would see it.
- **What stays unproven** on an added version: that a check reads "fixed"
  after a right fix. If a check and the players' evidence disagree at the
  evaluation, the game master looks at the live system before judging.
- **Before a real-aged game** first uses an added version, the scenario
  is run once through planting and check, then torn down. Otherwise a
  failure would waste hours of aging.
- **Nothing about a game is written into the version's file.** A fault
  that fails because of the version shows a missing range: an issue for
  development.

## 8. Version ranges

One optional field, `engines:`, in v1.2's form: `">=16"`, `"<15"`,
`">=13,<17"`, or a list. **Absent means every version.**

- **What is put into a game is refused outside its range**, with the
  range and the version: a fault, a domain, an option.
- **What only observes is reported "not applicable"**: a part of a
  brick's test, a change check. It is printed and counted apart, never
  passed, never dropped. A change with no applicable check is refused.
- **A range about another tool names it**: a monitoring tool's `reads:
  {postgresql: ">=13"}`, and a fault planted on an upgrade's source that
  depends on its target, `to: {id: postgres, engines: ">=16"}`.
- **A tool that cannot read a database's version is refused.** On an
  in-place upgrade node, it must read both.
- A sealed check has no range of its own: it is its fault's.

Which faults and tests get a range, and which tests are made general, is
in [ranges.md](ranges.md). In short: nine catalogue faults have a range,
of which the two PL/pgSQL ones widen from 19 to 13 and up; 21 need none;
two parts of `postgres`' test are bound to a version; six bricks' tests
stop assuming 13 or 19.

## 9. PostgreSQL 13's tools

Tried against live 13 and 19 servers. The exporter, PgBouncer and the
health checks already work on 13. Three things are missing:

| Tool | On 13 today | What v1.4.1 adds |
|---|---|---|
| pgwatch 6.2.0 | connects, reports "up", collects nothing: since 5.0 it reads 14 and up | **pgwatch 4.2**, added by the command, proven by this release |
| pgCluu 5.0 | absent: collects from 17 only | **4.0** in the 13 image |
| plpgsql_check | absent | **2.7.15**, the last for 13, in the 13 image |

Exact pins, checked for known vulnerabilities on 2026-12-22, none
dropped:

- pgwatch `v4.2.0`, `pgwatch_Linux_x86_64.tar.gz`, SHA-256
  `eb2e71185707ee99183f7387bddbca3afda317b340afdecdcbff3a4795832490`;
- `pgcluu` `4.0-2.pgdg130+1`, its CGI and Apache files deleted, as for
  5.0;
- `postgresql-13-plpgsql-check` `2.7.15-1.pgdg130+1`.

**pgwatch 4.2 has known vulnerabilities in the libraries it bundles, and
no fixed release reads 13.** It is used under these conditions:

- its web interface is off, and its test asserts the flag and the closed
  port;
- no web route leads to it, and it publishes no port;
- reviewed on 2027-06-01;
- the security-advisor writes its entry in the list of technologies when
  it is adopted.

This rests on the owner's general word that security inside the game is
not much of an issue, the game being temporary and not exposed to the
internet. The owner was told so and may object; it is not an acceptance
of this case by name.

The brick's pages that say 13 has no pgCluu and no PL/pgSQL module change
with it.

## 10. Upgrades

- **Between two servers**: nothing special. Each is an ordinary version.
- **In place**: one image holding both, with its own file,
  `engines/15-17.yaml`, naming both releases, and its own test. It holds
  only at those releases.
- As today, an upgrade node has no standby and no PL/pgSQL option.
- **pgCluu and plpgsql_check stay out of the upgrade image.** Today's
  Dockerfile would fail the 13-to-19 build as soon as 13 has pgCluu; both
  move to a build step skipped for upgrades.
- What players meet depends on the pair: the new cluster's checksums
  block the upgrade from 13 to 19, and not from 15 to 17.

## 11. Security

Any version of any brick may be added, tools reached through the web
front included, with no vulnerability check in a copy of the game. We
make that check when a version reaches `dev`, and the daily sweep covers
it from then on: one inventory per program and version.

**Where the reason fails**: a game whose bastion runs on a machine with a
public address. Its ports have no password. The standing rule already
keeps them on the playground's network; the game master reminds the
initiator when a game there uses an added version.

A download is checked against the checksum published beside it. That
proves an intact file, not an honest publisher; our second run and the
security check are the review.

## 12. The game master's side

A step of the setup skill, between the topology and the writing of the
scenario: read `gmctl engine list`; use a version already there; else say
what adding takes and what is less certain, and go on only with the
initiator's agreement; else offer the nearest version. Then design with
the faults in range and the tools that fit.

An initiator who may play is told the version, never which faults fit it.

Both definitions of the game master say that it may run this command and
nothing else that writes under `bricks/` or commits, and that pushing is
the initiator's act or done on their word.

## 13. Structure

The owner agreed to the architect's recommendations; the reasons are in
[design.md](design.md).

- **The loader's version code moves out of `model.py`**, unchanged: a
  file format needs one reader and writer, and the catalogue, the
  inventory tool and the brick tests need it without the loader. Nothing
  else of `model.py` moves.
- Asking a publisher, and running the steps, are two components of their
  own. Every call goes one way, held by a committed check.
- **What the brick tests share ships with the game.** All ten call one
  file that a published copy lacks today.
- **At risk**: the inventory tool reads versions from Dockerfiles, so it
  changes with the first brick converted; the 13-to-19 upgrade image
  (section 10); each converted brick raises its version once, moving the
  pins of the faults and scenarios that name it.
- The project's lasting structure rules are written before v1.5 or v1.6
  is built.
- To correct on the way: `brick.yaml` gives PostgreSQL 19's end of life
  as 2031-11-13; PostgreSQL says 2031-11-19.

**Neighbours.** v1.4 is released first. v1.5 adds PostgreSQL 18 with its
own packages: an ordinary change of the brick, using this format. v1.6's
MySQL writes its recipe; its repository was resolved in a probe with no
code changed.

## 14. Definition of done

In a copy of the game built as a publish builds it:

1. `gmctl engine add postgres 15`, then `17`, each end with one commit of
   one file. Nothing else is typed or edited.
2. A short scenario with a 15 node and a 17 node is set up, handed over,
   judged and torn down in under thirty minutes. Its faults read present
   before the hand-over and fixed after their fix.
3. An in-place upgrade from the added 15 to the added 17 goes through the
   players' own commands.
4. The commit for 15, carried onto `dev`, is a change of one file. The
   update of section 6.1 keeps 17 when 15 has become ours.
5. Each is refused with its reason, leaving no file: a version outside
   the recipe's range, a brick without a recipe, a failed build, a failed
   test. A scenario is refused when its release differs from the brick's,
   when its version's test is missing or older than the brick, and when a
   tool cannot read its database.

In development:

6. **The measure of the objective**: `prometheus`' recipe, written last,
   changes no file under `tools/`. If one must change, the work stops:
   the design has failed.
7. pgwatch 4.2 is added by the command and completed as section 6.3
   says. On a 13 server, its dashboard, the pgCluu report and
   plpgsql_check all work. Its web interface is shown closed.
8. `postgres`' test passes on 13, 14, 15, 16, 17, 18 and 19, and on the
   upgrades 13 to 19 and 15 to 17. Fake aging has run on 14 to 18.
9. The two PL/pgSQL faults are seen planted and fixed on 13 and 17, and
   the three faults about moves are seen planted on 13.
10. A fault or option outside its range is refused; a test part or change
    check prints "not applicable" with its range. No test names a version
    it does not depend on.
11. A monitoring tool that collects nothing fails the hand-over check.
12. A brick with neither a recipe nor a reason fails a test.
13. No page of the players shows how a version came into the game.

## 15. To prove first

**No image has been built under this design.** The trials that built 15,
17 and 15-to-17 used the old layout. The build plan opens with these, and
stops for the owner when one fails:

1. **A first version, end to end**, on `postgres-exporter`, the smallest
   brick: from a published copy, one command, one commit of one file, a
   scenario that loads on it, the commit applied to `dev`. The owner sees
   it before `postgres` is touched.
2. The unit tests with the `engines/` folder in place.
3. Any brick's test run from a published copy.
4. A tool's test on another version of itself: whether older exporters
   and Prometheus 3.13 accept the brick's options is not known.
5. The 13-to-19 upgrade image once 13 has pgCluu.
6. The script that reads a built image.

Known limits, accepted: ends of life come from a third party and are left
empty when it does not answer; official pins age as the publisher drops
old builds, though all are there today; a fake-aged game imitates the
queries of the current exporter whatever version is used, and the report
says so.

## 16. For the owner

**To approve, with this document** (working choices that follow from what
the owner agreed):

1. Adding a version does not raise the brick's own version number (4.2).
2. A scenario names the exact release of an added version (4.5).
3. One commit, proposed into `dev`, completed by us (6).
4. Fully supported only once a release of the game has tested it (4.4).

**Open: should PostgreSQL 19 be pinned to an exact release, as 13 is?**
Today its image takes the newest 19 on the day it is built.

- **Pinned (recommended)**: two machines build the same 19, and the
  refusal of section 4.5 covers it. A minor update, security fixes
  included, becomes a change we make.
- **Not pinned**: updates keep arriving by themselves at each build. Two
  machines may run different 19s, and nothing says so.

Either fits. If pinned, 19's file names its release like any other. If
not, its file says it follows the line, a scenario may not name a release
for it, and the comparison of section 4.5 skips it.
