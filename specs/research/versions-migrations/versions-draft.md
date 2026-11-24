# Several versions of a tool: draft

Status: draft v2 (research, 2026-11-24). The owner accepted every
VM-Q's recommended answer on 2026-11-24, VM-Q15 replaced by a control
panel ([open-questions.md](open-questions.md)). These are rulings on
the research branch, not yet in the main registers. What the VM-Q
answers settle here is settled. The rest stays `(proposed)` unless it
restates a decision of record (D57–D62, D59, D100, D236, D262, D396,
D399, D400, D47). Evidence is in [log.md](log.md): L1 is the game's
code as it stands, L2 the upstream facts.

The owner (2026-11-24): "currently each tool only allow one version to
exist. For example we may only have postgreSQL 19 right now. I want you
to work on how to gracefully allow multiple versions. (No need to
define all versions right away: i simply expect that adding older
version to be possible, when necessary, and that we keep track of those
with new bricks ? or sub bricks?)"

## 1. Recommendation: sub-bricks, called engines

**One brick per tool; the tool's versions are the brick's _engines_**
(proposed). The `postgres` brick stays one brick, one folder, one
Dockerfile, one validator, one set of docs and wrappers. Its
`brick.yaml` gains an `engines:` catalogue, one entry per version of
PostgreSQL it can run. A node picks one:

```yaml
- name: records
  brick: {id: postgres, version: 0.7.0, engine: "13"}   # engine omitted: the brick's default
```

The image is built per brick version and engine
(`dbagm/postgres:0.7.0-pg13`). Faults say which engines they work on.
A generated catalogue lists every tool, its engines, their support
status and end of life, the images built and the faults that apply.

**A new brick only for a new tool** (proposed): MySQL is a brick family
of its own (`mysql`), not an engine of `postgres`. The same rule covers
MariaDB, TimescaleDB if it ever needs more than an extension, and any
other engine D47 lists.

So, to the owner's question: **sub-bricks** for versions of one tool,
**new bricks** for a new tool (VM-Q1).

### 1.1 The alternatives, briefly

| | (a) One brick per major (`postgres-13`, `postgres-19`) | (b) One brick, an engine axis (**recommended**) | (c) A family: a shared base brick and thin per-major bricks | (d) Old brick versions as old engines |
|---|---|---|---|---|
| Format changes | none: ids, pins and `applies_to` work as they are | `engine:` in the node's pin, `engines:` in `brick.yaml` and in a fault's `applies_to` | a new notion (a base brick, inheritance), in the loader, render and every check | none |
| Duplication | the Dockerfile, s6 tree, wrappers, validator, docs and tests copied per major, and kept in step by hand | none: per-engine differences are data (packages, removed settings, envelopes) and a few conditionals | small, but the inheritance rules themselves are new machinery | none, but frozen |
| A fix to the wrappers or the validator | made N times, N bumps | made once, one bump, every engine rebuilt and retested | once in the base, every child bumped | impossible without rewinding the brick's history |
| Faults | `applies_to` lists each brick id; a new major means editing every fault | `applies_to` adds an engine range once (`">=15"`); a new engine is covered by ranges that include it | as (a) or (b), depending on which id faults name | `applies_to` already lists brick versions; an old engine is stuck with old docs, wrappers and validators |
| Tracking | one id per major, nothing says they are one tool | the brick's `engines:` is the tool's version catalogue | the base names its children | none |
| Where it breaks | the copies drift; the tools hard-code `postgres` as a brick id in places (log.md L1) | an engine too different to share a recipe (escape hatch below) | — | a 13 node would run 0.1.0's validator and docs |

- (a) is the cheapest to start and the dearest to keep: the first fix to
  the wrappers after PG 13 lands shows it.
- (c) solves (a)'s duplication with machinery the game does not need:
  (b) already shares everything, and the shared part is the brick.
- (d) is rejected outright: a brick's version history is linear and
  carries its docs and validators (D57); an old engine needs today's.

**The escape hatch** (proposed): an engine entry may name its own build
overlay (`build: {dockerfile: engines/13/Dockerfile.part, args: ...}`)
when one major needs a different recipe. If more than one or two
engines need one, the engine has outgrown the brick, and it becomes a
brick of its own, as (a).

### 1.2 Engines beside options

`postgres` already has an axis chosen per node: **options**
(`options: [monitoring]`, D236, D262), which change the node's setup,
never its image (log.md L1). Engines are a second axis, and they do
change the image, which is why they sit in the pin (`brick:`) rather
than among the options. A node's image is fixed by
`{brick id, brick version, engine}`.

## 2. `brick.yaml`'s engine catalogue (proposed)

```yaml
technology:
  name: postgresql
  default_engine: "19"            # replaces today's `version: "19"`; a node without `engine:` gets it
engines:
  - engine: "19"
    minor: "19.0"                 # the release the image pins (hotfixes, migrations §11)
    status: current               # current | supported | legacy | retired
    upstream_eol: 2031-11-19      # the upstream's end of support (log.md L2)
    source: {kind: pgdg, packages: {server: "19.0-1.pgdg13+1", cron: "...", pgaudit: "..."}}
    image_suffix: pg19
    built: true                   # an image exists in this release (section 5)
  - engine: "13"
    minor: "13.23"                # the last 13 release
    status: legacy                # past upstream EOL, shipped on purpose (section 8)
    upstream_eol: 2025-11-13
    source: {kind: pgdg, packages: {server: "13.23-2.pgdg13+2", cron: "...", pgaudit: "..."}}
                                  # trixie-pgdg still carries 10 to 14 (log.md L2);
                                  # kind: pgdg-archive pins an exact older minor
    image_suffix: pg13
    built: false                  # built on demand, when a scenario first pins it
    knobs:                        # envelope or default differences from the brick's knobs
      - {setting: password_encryption, default: md5}
    settings_removed_after: []    # the engine's own settings a newer target lacks (migrations §7.2)
    pair_with: ["19"]             # the pair images this engine may be built with (section 5)
    notes: docs/gm.md#engine-13
```

- **Status** (proposed):
  - `current`: the customer's standard, the default; one per brick.
  - `supported`: older, still supported upstream.
  - `legacy`: past upstream EOL, kept as game content (an old system to
    find and to upgrade). Its CVEs are known and tolerated by its
    exposure class (section 8).
  - `retired`: kept for history, refused in new scenarios.
- **One brick version covers all its engines** (proposed): any change to
  the brick bumps it once (D57), every engine the release builds is
  rebuilt and tested, and a new engine entry is itself a change, so it
  bumps the brick. A scenario pinning `postgres 0.7.0, engine 13` reads
  0.7.0's docs and validator.
- **Clients stay at the latest** (proposed): the bastion's and the other
  bricks' `psql`, `pg_dump`, libpq, `check_postgres`, the exporter and
  pgwatch speak to older servers (log.md L1, L2), so only the server
  carries an engine axis. D399 and D400 already lean this way. An old
  client is a scenario's choice later (the "older tools" of D396), not
  a side effect of an old server.
- **The upstream calendar today** (log.md L2): 19.0 released
  2026-11-19, the current engine; 15 to 18 supported; **14 left
  support on 2026-11-12**, twelve days ago, and 13 on 2025-11-13. PGDG
  still builds 10 to 14 for Debian 13, so a legacy engine needs no
  foreign base image.
- **`technology.version`** becomes `default_engine`, kept readable as
  the brick's headline version for the network overview and the brick
  pages, which then read the node's engine instead (section 6).

## 3. Minor versions and hotfixes

An engine pins one minor (`minor:`). Minors move with the brick, as
packages move today: a rebuild takes the newest PGDG minor and the
dependency check clears it. A hotfix mission (migrations-draft §11)
needs an older minor kept on purpose. Proposed: not in the first cut;
when it comes, an engine entry may hold `minors:` with a `hotfix_from`
minor, built only for the pair.

## 4. Faults and engines (proposed)

`applies_to` keeps its brick versions (D59) and gains an optional engine
constraint per brick:

```yaml
applies_to:
  bricks:
    - id: postgres
      versions: ["0.7.0"]
      engines: ">=15"             # a range, or a list ["13", "19"]; absent: every engine of those versions
  preconditions: []
```

- Absent means "every engine", which keeps all of today's faults valid
  as written, so adding an engine edits no fault until a fault is found
  not to work on it.
- **The brick's tests prove it**: each fault's planted test runs on
  each engine it claims (section 9). A fault that fails on 13 gets
  `engines: ">=14"`, or a fix, and the catalogue shows it.
- **Engine-only faults**: some faults exist only on old engines, and are
  the reason to have them: `public` writable by everyone (before 15),
  MD5 hashes as the default (13), settings later removed. They carry
  `engines: "<15"` and the like.
- **The loader refuses** a fault instance whose target node's engine is
  outside the fault's range, as it refuses a brick version today.

## 5. Images (proposed)

- **The tag** is `127.0.0.1:5000/dbagm/postgres:<brick version>-<suffix>`
  (`0.7.0-pg13`). The current engine also keeps the bare tag
  (`0.7.0`), so nothing about today's games changes.
- **The Dockerfile already takes `ARG PG_MAJOR=19`** (log.md L1); the
  engine's packages become build arguments from the engine entry. The
  layers are ordered so the Debian base, s6 and the game's tooling come
  first and the PostgreSQL packages last: two engines' images then share
  every layer but the engine's own (section 10).
- **Built on demand** (proposed): `built: false` engines have no image
  until a scenario pins them; `gmctl` builds it at setup the way it
  builds a missing image today (log.md L1), and the dependency check
  runs on the first build of each engine in a release. A release builds
  and tests every engine marked `built: true`; the others are built and
  tested when first needed. VM-Q3.
- **Pair images** (for `pg_upgrade`, migrations-draft §7.1):
  `postgres:0.7.0-pg13-19`, the old engine serving and the new one's
  server package installed beside it. Built only for the pairs an
  engine's `pair_with` lists, and only when a scenario uses one.

## 6. What the players and the agents see

- **The network overview's System line** reads the node's engine
  ("PostgreSQL 13.23 on Debian 13"), not the brick's headline version.
  Its generator reads `brick.yaml` today (log.md L1), and then reads the
  scenario's pin as well.
- **The brick pages and the documentation site** list the engines in
  play in this game, not the whole catalogue: the catalogue is the
  GM's, and an engine's presence is a hint.
- **The game assistant** says "PostgreSQL 19" in both of its
  definitions (log.md L1). Proposed: it reads the version from the
  node (`SELECT version()`, the overview's System line) and writes SQL
  for that version; both dialects change together (CLAUDE.md, "Two
  dialects"). With MySQL in play it also needs MySQL; whether one
  assistant covers both engines is VM-Q14.
- **The GM's skills** (`scenario-format`, `game-master-setup`, the
  `scenario-document` template) learn the `engine:` pin, the fault
  range and the catalogue.

## 7. A new tool: the `mysql` brick family

- A brick of its own: `bricks/mysql/`, its `engines:` from the start
  (one engine first, the current LTS; log.md L2), its own image recipe,
  validator, wrappers (`gm-reload-db`'s equivalents), docs, snapshot
  method (no `pg_basebackup`: a brief stop and copy, or the engine's own
  clone), monitoring exposure (an exporter of its own) and faults.
- **Which MySQL**: Oracle's MySQL or MariaDB (log.md L2).
  - Debian 13's `default-mysql-server` is MariaDB 11.8.
  - Oracle's own APT repository serves Debian 13 with two LTS lines,
    8.4 (8.4.13) and 9.7 (9.7.4), and the "innovation" line, now
    calendar-numbered (26.10). 8.0 left support on 2026-04-30 and has
    no Debian 13 build.
  - Proposed: Oracle's MySQL **8.4 LTS** as the first engine, from
    Oracle's repository on the game's own `debian:13-slim` base (so the
    brick keeps the shared base, s6 and tooling, unlike the official
    image's Oracle Linux base). 8.4 is the line most real migrations
    start from; 9.7 becomes the `current` engine when a scenario wants
    it. MariaDB later, as a brick of its own if wanted (VM-Q11).
- **What the rest of the game needs** for a MySQL node: the scheduler's
  MySQL driver (D137, D118), the GM check role's equivalent and the
  sealed checks' `check-mysql`, the bastion's `mysql` client, the
  monitoring (an exporter), the data register and overview generators
  reading MySQL schemas, a domain written for MySQL (migrations-draft
  §9.1). It is the largest item in this research.

## 8. Security: shipping a deliberately old version

**Owner direction (2026-11-24)**: "We should probably relax .tech a
bit, as normally none of these services will be exposed to internet, so
security should be a minimal concern." A deliberately old version must
not mean a pile of accepted-risk paperwork. The mechanism is the
security-advisor's, who owns `.tech`; this section states the need and
the boundary it must respect (VM-Q5).

- **An EOL engine carries known, unfixed CVEs by design** (log.md L2:
  PostgreSQL 13 left support in November 2025; later fixes reach only
  supported branches). The sweep will keep matching new CVEs to it.
  Today every matched CVE becomes a `SECURITY_TODO.md` item and, once
  accepted, an `[[ignore]]` entry with a reason, an approver and an
  `until` (`.tech` holds 124 of them for one engine; log.md L1). Kept
  as is for a legacy engine, that is the paperwork the owner wants
  gone.
- **How the game is exposed, as the specs and code stand** (checked,
  log.md L1):
  - **No node but the bastion publishes a port.** The bastion publishes
    its SSH port and its web front's port, in host mode, never through
    the routing mesh (planes-and-access.md, D35, D68, D77). Every
    database, scheduler, pooler and monitoring node is reachable only
    on the game's overlay network.
  - **The web front proxies other nodes' UIs** (Grafana, Prometheus,
    pgwatch's, the docs site, the status pages) behind the per-game
    tools password (D79), in plain HTTP. Those nodes are therefore
    reachable from outside through the bastion, one hop removed.
  - **A host may face the internet.** The VPS is a swarm worker shared
    with other public applications (platform.md, D159); a game whose
    bastion is placed there publishes its ports on that host. The
    hosts reach each other over Tailscale (platform.md).
- **Proposed: an exposure class, not a per-CVE acceptance.**
  - **Internal game content**: an engine or tool that runs only on
    nodes with no published port, reached by no web route, on the
    game's overlay. For it, `cve-watch` reports matches in its sweep
    report (so they are visible), but they raise no TODO item and need
    no `[[ignore]]`. One owner ruling covers the class; the advisor
    re-checks the class's conditions when a brick or a scenario's
    exposure changes, not per CVE.
  - **Exposed**: the bastion, anything a `web_routes` entry proxies,
    the host engines, and everything on a host facing the internet
    outside the game's overlay. These keep today's full treatment,
    whatever version they run.
  - **The one exception inside the internal class**: a CVE that lets an
    unauthenticated client on the overlay execute code and escape the
    container would threaten the host, not the fiction. The advisor's
    sweep flags that kind (container escape, host-level impact) even
    for internal content.
- **What `.tech` needs from this model**:
  - one `[[platform]]` entry per **built** engine, not one per tool
    (today one PostgreSQL entry at 19.0; `cve-watch` matches by
    version), each tagged with its exposure class;
  - the class is a property of the brick's node kinds, so a `postgres`
    engine is internal, while an engine of a brick with a web UI routed
    through the bastion is exposed;
  - an engine is retired from `.tech` when it is retired from the
    catalogue, or when no image of it is built;
  - the rest of a legacy engine's image (the Debian base, OpenSSL,
    OpenSSH, sudo) stays current: only the engine is old, and those
    keep their entries as they are today.
- **The caveat this leaves**: the internal class rests on the game's
  topology as built (bastion-only publication). A later feature that
  publishes another node (the fake cloud's networking, a player-reachable
  endpoint) moves that node to the exposed class; the advisor's check
  of a scenario's exposure is the guard.

## 9. Tests and the release gate (proposed)

- Each brick's tests run per built engine (the image tests,
  `check-base.sh`, the validator, the healthcheck, the snapshot).
- Each fault's planted test runs on every engine its range claims,
  among those built.
- The release gate builds and tests `built: true` engines only. An
  on-demand engine is tested at its first build, by the same tests,
  before the game deploys (VM-Q3).
- Test time grows with the engines kept built: the reason to keep the
  built set small (current, and the one or two legacy engines a
  scenario in the catalogue uses).

## 10. Footprint and disk (proposed figures, from log.md L2)

- **An engine's own layer** (server, client, cron, pgaudit, pgCluu) is
  the only part two engines' images do not share. From PGDG's trixie
  index (log.md L2): `postgresql-19` installs 38 MB (its JIT is a
  separate, recommended package the brick does not install);
  `postgresql-13` installs 46 MB plus 7 MB of client, **and hard-depends
  on `libllvm19`, 127 MB**. So a 13 engine layer is about 180 MB
  larger than the 19 one, uncompressed. Each built engine costs that
  once per host that runs it (images are copied between hosts, D149).
  The whole `postgres` image measured about 260 MB at v0.2, the last
  measure recorded.
- **A pair image** (13 serving, 19 installed) carries both layers:
  about 230 MB over a slim base, one image per pair.
- **A migration's data** costs the target's copy (dump/restore,
  logical), nothing (`--link`) or a second copy (`--copy`) on the
  node: the game's data is small (the `postgres` brick reserves 2.25G
  of disk per node), so a mission costs one more database node's
  reservation, which `gmctl fit` counts as any node's.
- O11's open part ("how upgrade scenarios, both binaries and disk
  space, fit the budget") is answered by these three figures; proposed
  to close it with the owner's reading of this draft.

## 11. Worked example: adding PostgreSQL 13

What a coding chunk would do, in order, once the axis exists:

1. **The engine entry**: in `bricks/postgres/brick.yaml`, add `engine:
   "13"`, `status: legacy`, `upstream_eol: 2025-11`, the PGDG archive's
   package versions, `knobs` differences (`password_encryption`
   default `md5`), `built: false`. Bump the brick (D57).
2. **The dependency check** (security-advisor): the 13 packages, the
   archive source, the standing legacy ruling's conditions; `.tech`
   gains the PostgreSQL 13 platform entry and its accepted CVEs.
3. **The Dockerfile**: nothing but the build arguments, if the recipe
   holds; any 13-only difference (a package name, a cron or pgaudit
   build for 13) as data, or the escape hatch.
4. **The brick's own scripts**: wherever they name the major (the
   paths under `/usr/lib/postgresql/19`, the cluster's directories;
   log.md L1), they read it from the image's environment instead. This
   is a one-time change, made with the axis, not with 13.
5. **The brick's setup on 13**: the entrypoint and the restart wrapper
   use features 13 lacks (log.md L1): `reserved_connections` and
   `pg_use_reserved_connections` (16) for the GM's connection reserve
   (D144), `pg_read_all_data` (14), `WITH INHERIT TRUE` grants (16).
   Each needs an engine-gated fallback (the reserve through
   `superuser_reserved_connections` and a superuser check role, say).
   This is what makes 13 dearer than 16 or 17 as a first legacy engine
   (VM-Q2).
6. **The validator and checks**: run on 13; fix what reads a catalog
   view 13 lacks (`pg_stat_checkpointer` is 17's, `MAINTAIN` 17's).
7. **Fake aging on 13**: the fill's exporter SQL and history's counter
   prefixes read 17's views (log.md L1). Either they gain per-engine
   queries, or a legacy engine is real-aging only at first (VM-Q4).
8. **The faults**: run every `postgres` fault's planted test on 13;
   narrow the ranges of those that fail (at least
   `purpose-heavy-job-on-database-node` and `security-crontab-superuser`
   read 17's features; log.md L1); write the 13-only faults a scenario
   needs (section 4).
9. **The docs**: `docs/gm.md` gains "Engine 13" (what differs, what to
   expect in a game, the upgrade targets); `docs/player.md` nothing
   engine-specific beyond what the overview says.
10. **The catalogue** regenerates (section 12).

Adding 13 is then a brick bump with data, gated fallbacks and tests, no
tool change. Making the axis exist is the one-time work (section 15).

## 15. The one-time work: what assumes one version per brick

From log.md L1 (read in source at `1dae627`). The tools never read
`technology.version`; the major is fixed elsewhere.

| Where | What assumes a single version | Change with the axis |
|---|---|---|
| `tools/gm/model.py` `find_definition` (:1174) | the catalogue holds one `brick.yaml` per id; older brick versions live only in git | none: engines live inside the current brick version, which is why the axis fits and (d) does not |
| `model.py` pins (:1318), `localimpl.py` (:1386), `render.py` (:897) | a pin is `{id, version}` | add `engine`, default the brick's `default_engine`; record it in the implementation |
| `model.py` `_applies_to_brick` (:1895), exact versions only (:63, :1157) | a fault fits brick versions | add the engine range (section 4) |
| `fit.py` `build_command` (:105), `deploy.py` (:751) | an image is `docker build -t <image> bricks/<id>`, no build arguments; the tag is a convention, checked only for its registry (model.py:654) | build with the engine's arguments and tag; derive the tag from `{id, version, engine}` and check it |
| `cleanrestart.py` (:62, :201), the brick's rootfs scripts, `brick.yaml`'s volume path (:233), the Dockerfile's asserts (:87, :210) | `/var/lib/postgresql/19/data`, `/usr/lib/postgresql/19/bin`, `19.*` | read the major from the image's environment (`PG_MAJOR`, already an `ARG`) |
| `fill.py` (:169), `history.py` (:89), `cleanrestart.py` (:176), `tools/fake_aging/` | fake aging's SQL reads 17's views | per-engine queries, or real aging only for older engines (VM-Q4) |
| `model.py` `POSTGRES_BRICK` (:73) and its uses, `deploy.py` `CERTIFICATE_BRICK`, `localimpl.is_postgres_node` | the brick id `postgres` | unchanged under (b); under (a) every one of them would learn several ids |
| the brick tests (`run-stack-test.sh` asserts `server_version 19.*`), every `stack.test.yml` mounting the 19 path | one engine | run per built engine (section 9) |
| the network-overview skill, the scenarios' handouts, the brick player docs, the game assistant's two definitions | "PostgreSQL 19" in prose | read the node's engine (section 6) |
| the client bricks (bastion, pgbouncer, health-check, scheduler, api) assert libpq 19 and no 10–18 package | the clients' version | none: clients stay at the latest (section 2) |
| pgCluu 5.0 in the `postgres` image collects from 17 only | a tool inside the engine image | per-engine package, or absent on older engines, said in the engine's docs |

Under (a), one brick per major, the `POSTGRES_BRICK` row alone touches
about a dozen call sites across five modules, which is the concrete
reason (b) is cheaper to build as well as to keep.

## 12. Keeping track: the catalogue (proposed)

A generated document, `bricks/CATALOGUE.md` (or `gmctl catalogue`'s
output kept in the repository), never edited by hand, checked stale by
a test the way the data register is (formats.md, the digests):

| Tool | Brick | Engine | Status | Upstream EOL | Image built | Faults (range) |
|---|---|---|---|---|---|---|
| PostgreSQL | `postgres` 0.7.0 | 19 (19.0) | current | 2031-11-19 | yes | 18 |
| PostgreSQL | `postgres` 0.7.0 | 13 (13.23) | legacy | 2025-11-13 | on demand | 16 + 3 legacy-only |
| MySQL | `mysql` 0.1.0 | 8.4 (8.4.13) | supported (LTS) | to check | yes | … |

(Illustrative figures: 18 of today's 40 faults name `postgres`; log.md L1.)

It is the GM's view when it designs a scenario, the advisor's list of
what `.tech` must track (built engines), and the owner's answer to
"what versions do we have".

## 13. Hand-installed and older tools (D396)

D396 also names "older tools, tools installed by hand rather than
packaged". Two separate things:

- **An older client or tool** (an old `pg_dump`, an old pgBouncer) is
  an engine of that tool's brick, by the same model.
- **A hand-installed server** (built from source into `/usr/local`, run
  by a hand-written service, no packaging) is an install **layout**,
  not a version. Proposed: a second engine-entry field later,
  `layout: packaged | by-hand`, which changes paths and service
  scripts; not in the first cut (VM-Q6).

## 14. Roadmap fit

- **D396 places this from v1.0**: until v1.0 every brick takes its
  tool's latest. v1.0's gating runs now (the junior week, D622–D624).
  Proposed: the engine axis and the first legacy engine in the first
  release after v1.0, with the `change` resolution
  (migrations-draft §12, steps 1 to 3); MySQL later in the v1.x line;
  provider moves after the fake cloud (D205).
- **Nothing here needs to enter v1.0** (proposed). One cheap thing could:
  replacing hard-coded majors in the brick's scripts by the image's
  environment (section 11, step 4) whenever a v1.0 chunk touches them
  anyway. VM-Q7.
