# db_audit_gm v1.2 — Master specification

Status: **approved by the owner on 2026-11-24** ("it's approved"), with
its access model and companions, at `v1.2-spec` `febf0d2`. The same day
the owner accepted the three questions it left open, as recommended:

- moving providers stay out until the fictional cloud exists;
- MySQL goes to a later version;
- the build plan is written after v1.0's release.

Section 16 states them as settled. The approval also confirms the point
reviewed in context, section 6.10's wording that lets in-play actions
be part of a scenario's schedule.

Amended on 2026-11-24, before its build plan, by the settlement of its
overlaps with v1.1, Fogbank Cloud (spec D679, under the owner's
delegation): the panel reuses v1.1's request machinery as a second
request kind, with its own wrapper, unit and `panel` CLI, listed under
Sites, its log in the provider's event form (2, 3, 6.6, 6.7, 6.8, 11,
13, 15, 16); an engine declares the managed mode (5.2, 9); the reserved
paths beside v1.1's (6.6, 9); the security items after v1.1's checks
(10, 13); v1.1 named (2, 16). The front's open access since `bastion`
0.8.0 written in (6.6, 13; spec D685).

Amended on 2026-12-03, before its build plan, against v1.1 as built
(spec D766–D772, under D679's delegation): the press log in the events'
form `requests.py` writes (6.7); the panel kind's paths and origins
(6.6, 6.7); v1.1's request front shared by both kinds (6.6); the
request limits option covering the panel (6.6); the loop's lifecycle,
and its scheduled deliveries (6.6, 7.5); a domain's engine range (5.4,
9).

Amended on 2026-12-05, at wave 4's gate (spec D831): the assistant
learns a node's version from the handouts or the players, never from
the node, as v0.7's trust line has it (2, 5.6, 11, 15 item 10).

Amended on 2026-12-05, after wave 4's merge (spec D836): an engine or
tool run old or end-of-life on purpose carries its inherent risk,
accepted by the owner, within limits (10).

Amended on 2026-12-07, after the release (spec D839, the owner's
ruling on O373): a change's window counts from the planned hand-over,
else the first (7.4).

The document was consolidated on 2026-11-24 on the owner's word
("agreed to your recomendations. I'll you have the spec writer crunch
this and prepare a proper v1.2"), from the research record
`specs/research/versions-migrations/` (closed the same day) and the
owner's rulings of that day. Every point is stated as fact.

Companions:

- [access-model.md](access-model.md);
- [control-panel-player.md](control-panel-player.md), the players'
  documentation;
- [control-panel-author.md](control-panel-author.md), the GM and
  author's documentation;
- [trap-catalogues.md](trap-catalogues.md).

## 1. Concept and objective

Until now, each tool in the game existed in one version, the latest
(PostgreSQL 19 today), and every mission was an audit: find what is
wrong, report, propose, fix or improve it. v1.2 adds three things:

1. **Several versions of a tool.** A brick can run several versions of
   its tool, called its **engines**. An old version can be added when a
   scenario needs one, cheaply, and a catalogue keeps track of what
   exists, its support status and which faults apply to it. PostgreSQL
   13, out of support since November 2025, is the first old engine.
2. **The players' control panel**, a game tool of its own. A page on
   the bastion through which the players ask the customer's teams to do
   what the players may not do themselves: run a report now, rerun a
   job, pause a producer, freeze releases, switch an application to
   another database. The GM decides each scenario's buttons. Each
   button runs actions from a fixed, game-wide catalogue, and the GM
   agent takes no part in play.
3. **Change missions.** The players are asked to carry out a change on
   a live system, not only to find faults. The change is a PostgreSQL
   major upgrade, a schema-to-schema migration following a mapping, or
   setting up replication. It comes with a window, a downtime budget
   measured from the system itself rather than declared, end-state
   checks, and traps for a team that skips its checks.

The objective is DBA work closer to production practice: upgrades,
migrations and cutovers coordinated with an application team, where
reducing downtime is the goal.

## 2. Scope

### In scope

- **Engines** (section 5): the engine catalogue in a brick's
  definition, a node's pin naming its engine, one image per brick
  version and engine, faults' engine ranges, a generated catalogue
  document, and engine-aware tools.
  - `postgres` gains **PostgreSQL 13** as a legacy engine beside
    PostgreSQL 19, its current engine.
  - The **pair image** (PostgreSQL 13 serving, 19 installed beside it)
    is there for in-place upgrades.
- **The players' control panel** (section 6), for any scenario, audit
  scenarios included:
  - its page, its `panel` CLI, and its machinery on v1.1's request
    machinery;
  - the action catalogue's first actions (run a job, run a report,
    pause and resume a producer), then the cutover's;
  - the `cutover` template;
  - the players' documentation, a generic page plus a page generated
    per scenario;
  - a routine panel by default where a scenario has jobs.
- **Change missions** (section 7):
  - the `change` expected resolution and its answer-key entry;
  - change checks;
  - the downtime measure, with the scheduler's per-second error count;
  - plan-only missions;
  - scheduled handouts.
- **Three mission kinds** (section 8), each with its trap catalogue
  ([trap-catalogues.md](trap-catalogues.md)):
  - setting up replication;
  - a PostgreSQL major upgrade from 13 to 19: dump and restore, logical
    replication, blue/green through the players' pooler, and in place
    with `pg_upgrade`;
  - a schema-to-schema migration following a mapping document, with a
    revised mapping arriving during the game.
- **Security** (section 10): the dependency checks of the new
  technologies, and the exposure class in `.tech`.
- **The game assistant** (section 11), which learns the node's version
  from the handouts or the players, learns the panel from the players'
  pages, and never presses a button.
- **The specs and skills** (section 12):
  - `formats.md`;
  - the format, setup and scenario-document skills;
  - a new `control-panel` skill that generates the players' page.

### Out of scope

- **MySQL and cross-engine migration** (MySQL to PostgreSQL): designed
  (section 14), for a later version, not set. Its migration-tool
  prototype may run earlier, as research.
- **Moving providers**: out until the fictional cloud provider's
  managed database exists. v1.1, Fogbank Cloud, brings it; moving
  providers is to be discussed at v1.3 (spec D677).
- **Hotfix missions** (a minor-release change): later.
- **Install layouts and older operating systems**: hand-installed
  servers, and an old engine on an older Debian, which a
  collation-corruption trap would need. Later, after PostgreSQL 13 has
  been played.
- **Old client tools**: clients stay at the latest. An old client is
  later scenario content.
- **The reverse direction and MariaDB**: PostgreSQL to MySQL, and
  MariaDB as its own brick. Later, if ever.
- **A report run on an instance spawned for it**: it waits for the
  fictional cloud provider. Until then a report runs on a node the
  scenario names (section 6.4).
- **A GM answering in character during the game**: still beyond v1.0's
  scope, as before. The control panel is machinery, not the GM.

## 3. Actors

The actors of earlier versions stand. Their rights change only as the
[access model](access-model.md) states:

- **The players** gain the control panel: they press its buttons.
- **The game assistant** reads the panel's state and documentation. It
  never presses.
- **The GM agent** still takes no action during play other than
  stopping the game. The panel's loop is game machinery, like the
  scheduler and v1.1's provider: the access model's actor `panel`.
- **The customer's teams** (the application team, a reporting team,
  whatever a scenario names) are not actors. They are in-world names
  for the panel's machinery.

## 4. Glossary (additions)

| Term | Meaning |
|---|---|
| **Engine** | One version of a brick's tool that the brick can run (PostgreSQL 13, PostgreSQL 19). A node pins its brick's id, version and engine |
| **Current engine** | The customer's standard, a brick's default engine; one per brick |
| **Legacy engine** | An engine past its upstream end of support, shipped on purpose as game content |
| **Pair image** | An image of a brick with two engines installed, the old serving and the new ready, for an in-place upgrade |
| **Engine catalogue** | The generated document listing every brick, its engines, their status, upstream end of life, whether built, and the faults that apply |
| **Change** | A requested change the players carry out on a live system: the fifth expected resolution, beside *report*, *propose*, *fix* and *improve* |
| **Change mission** | Informal: a scenario whose central issue is a change |
| **Change check** | A sealed check of a change's end state |
| **Downtime budget** | The longest write unavailability the customer accepts for a change; downtime is measured, never declared |
| **Control panel** | The bastion's page through which players ask the customer's teams for actions |
| **Button** | One request to one team, declared by the scenario |
| **Action** | What the game does when a button is pressed, from the fixed action catalogue |
| **Template** | A named, ready-made group of buttons and states; `cutover` is the first |
| **Press log** | The GM-side record of every press, refusal, action and state change |
| **Scheduled handout** | A file delivered on the bastion at a set scenario time during play, announced on the home page |
| **Application team** | The customer's team owning the applications, the panel's usual team in a change mission |

## 5. Engines

### 5.1 The model

Each tool is **one brick**, and its versions are that brick's
**engines**. A new tool gets a new brick: MySQL, when it comes, is a
brick of its own.

**Why this model.** Three alternatives were weighed and turned down:

- **One brick per major** (`postgres-13` beside `postgres`): the
  Dockerfile, wrappers, validator, docs and tests would be copied and
  drift, and about a dozen call sites in the tools hard-code the brick
  id `postgres`.
- **A base brick with child bricks**: inheritance machinery the game
  does not need.
- **Old brick versions standing for old engines**: an old engine would
  be stuck with old documentation and validators.

The tools already hold one definition per brick id, the current one,
so engines inside that definition fit without changing how a brick is
found.

### 5.2 The brick definition

`brick.yaml` gains:

- **`technology.default_engine`**, replacing `technology.version`.
  It stays the brick's headline version.
- **`engines:`**, one entry per engine, each with:
  - `engine`: the major;
  - `minor`: the release the image pins;
  - `status`: `current`, `supported`, `legacy` or `retired`;
  - `upstream_eol`: the date;
  - `source`: the package source (`pgdg`, or `pgdg-archive` to pin an
    exact older minor) and the package versions;
  - `image_suffix`;
  - `built`: true, built and tested at every release; false, built on
    demand;
  - `knobs`: differences from the brick's knobs (13: `password_encryption`
    defaults to `md5`);
  - `settings_removed_after`: the engine's settings a newer engine
    lacks;
  - `pair_with`: the engines a pair image may combine it with;
  - `managed`: whether the engine supports v1.1's managed mode (a
    Fogbank `managed-db` server). The mode needs `GRANT SET ON
    PARAMETER` (15), `CREATEROLE`'s limits (16) and `pg_maintain` (17):
    19 declares it, 13 does not;
  - `notes`: an anchor in the brick's GM documentation;
  - `build` (optional): a build overlay for an engine whose recipe
    differs. If more than one or two engines of a brick need one, the
    engine becomes a brick of its own.

The statuses:

- **`current`**: one per brick, the default.
- **`supported`**: older, still supported upstream.
- **`legacy`**: past upstream end of support, shipped on purpose.
- **`retired`**: refused in new scenarios.

**One brick version covers all of its engines.** Any change to the
brick bumps its version once, and adding an engine is a change.

**The managed mode is per engine.** The loader refuses a `managed-db`
server on an engine without `managed`, so a PostgreSQL 13 node cannot
be managed. A managed server's major upgrade is a provider action, left
for later with moving providers (section 16).

### 5.3 Pins and images

- **A node pins `{id, version, engine}`.** Without `engine:`, the node
  gets the brick's default engine, so every scenario written before
  v1.2 stays valid. The local implementation records the engine.
- **The image is tagged `<brick version>-<suffix>`**
  (`postgres:<version>-pg13`). The current engine also keeps the bare
  tag. The tag is derived from `{id, version, engine}` and checked,
  where today only its registry prefix is checked.
- **Building.**
  - The build passes the engine entry's packages as build arguments to
    the brick's Dockerfile, which already takes the major as an
    argument.
  - Layers are ordered so that two engines' images share everything but
    the engine's own packages.
  - The current engine is built and tested at every release. A legacy
    engine is built and tested when a scenario first pins it, with its
    dependency check at that first build. This keeps test time and
    `.tech` small.
  - `gmctl` builds a missing image as it does today, now with the
    engine's arguments.
- **Pair images**:
  - tagged `<brick version>-pg13-19`;
  - built only for the pairs an engine's `pair_with` lists, and only
    when a scenario uses one;
  - both clusters live on one volume, mounted at `/var/lib/postgresql`
    with `13/data` and `19/data` under it, so `pg_upgrade --link` and
    `--swap` work. Today the volume is mounted at the 19 cluster's own
    directory.
- **Clients stay at the latest.** The bastion's and every other
  brick's `psql`, `pg_dump`, libpq, `check_postgres`, exporter and
  pgwatch talk to older servers. `pg_dump` reads servers back to 9.2.
  Only server images carry engines.

### 5.4 Faults and engines

- A fault's `applies_to` entry for a brick keeps its exact brick
  versions and gains an optional **`engines:`**, either a range
  (`">=15"`) or a list. Without it, the fault applies to every engine
  of those versions, so no existing fault needs editing.
- The loader refuses a fault instance whose target node's engine is
  outside the fault's range.
- **The tests prove each range.** Each fault's planted test runs on
  every engine its range claims, among those built. Two of today's
  faults read PostgreSQL 17's features and get `">=17"` unless fixed:
  the heavy job on a database node reads `pg_stat_checkpointer`, and
  the crontab superuser fault uses the `MAINTAIN` privilege.
- **Legacy-only faults** exist because old engines have their own
  faults: `public` writable by everyone (before 15), MD5 password
  hashes as the default (13), settings later removed. They carry
  `engines: "<15"` and the like.
- **A domain has an engine range too** (spec D772). `domain.yaml` gains
  an optional `engines:`, as a fault's, and the loader refuses a domain
  on a node whose engine is outside it. Without it the domain loads on
  every engine. A domain whose schema uses a newer feature (`shop`
  grants `MAINTAIN`, from 17) either declares its range or has that
  part made engine-aware.

### 5.5 PostgreSQL 13

**Why 13.** It is the owner's own example of an old major. It costs
about as much as 14, since both need the same fallbacks, and it
carries the most legacy traps (MD5 by default, `PUBLIC`'s `CREATE` on
`public`, the most settings removed since). PGDG still publishes 13's
last release, 13.23, for Debian 13.

What the brick needs for it:

- **No literal major in the brick's scripts.** The entrypoint, the
  reload and restart wrappers, the snapshot, the standby clone, the
  check role's `psql`, the s6 run script, the profile, the Dockerfile's
  assertions and `PATH`, and the volume path all name `19` today. They
  read the major from the image's environment instead. `gmctl`'s clean
  restart names `19` in two places and reads it from the node's engine.
- **Fallbacks for what 13 lacks** in the brick's own setup. The build
  chooses how; the constraints:
  - **The GM's connection reserve.** It uses `reserved_connections`
    and the `pg_use_reserved_connections` role, both from 16, and
    grants `WITH INHERIT TRUE`, also 16. On 13 the GM's sealed checks
    must still always find a connection, and the players must not be
    able to take it.
  - **`pg_read_all_data`** (14). On 13 the same effective read rights
    are given by grants.
- **The validator and sealed checks** run on 13. Any read of a catalog
  view 13 lacks is made engine-aware.
- **Fake aging is engine-aware** for every built legacy engine. The
  fill's exporter queries, the history's counter names and the clean
  restart's statistics reset read PostgreSQL 17's views today; each
  gains its 13 form. Quick games are fake-aged, and an upgrade mission
  is a natural quick game.
- **pgCluu** collects from 17 only. It is absent from the 13 engine's
  image, and the engine's notes say so.
- **The footprint.**
  - `postgresql-13` installs about 46 MB, plus 7 MB of client, and
    hard-depends on LLVM's library (about 127 MB), which the 19 engine
    does not install. A 13 engine layer is therefore about 180 MB
    larger than 19's, uncompressed, once per host that runs it.
  - A pair image carries both.
  - A migration's data costs one more database node's reservation (the
    target), counted by `gmctl fit` as any node is, or nothing with
    `--link`.

### 5.6 What players and agents see

- **The network overview's Applications line** reads the node's
  engine ("PostgreSQL 13", the pin's major); its System line stays the
  node's OS (spec D824). Its skill reads the pin as well as the brick.
- **The bastion's pages and the documentation site** name only the
  engines in play in the game. The catalogue is the GM's.
- **The game assistant** learns a node's version from the overview,
  the handouts or the players, never from the node itself (section 11).

### 5.7 The engine catalogue

`bricks/CATALOGUE.md` is generated by `gmctl catalogue`, never edited
by hand, and a test fails when it is stale. It holds one row per brick
and engine: tool, brick and version, engine and minor, status, upstream
end of life, whether built, and the faults that apply (by range, with
the legacy-only ones counted). It is the GM's view when designing, the
security-advisor's list of what `.tech` tracks, and the answer to "what
versions do we have".

### 5.8 The engine axis's one-time work

From the grounding (section 13):

| Where | Today | With engines |
|---|---|---|
| Pins (`model.py`, `localimpl.py`, `render.py`) | `{id, version}` | `engine` added, defaulted, recorded |
| Fault matching (`_applies_to_brick`) | exact brick versions | an engine range added |
| Image build (`fit.py`'s build command; `deploy.py`'s missing-image message) | `docker build -t <image> bricks/<id>`, no arguments, the tag a convention | the engine's build arguments; the tag derived and checked |
| The clean restart and the brick's scripts | the 19 paths | the major from the environment |
| Fake aging (fill, history, clean restart, the fake-aging scripts) | 17's views | per-engine queries |
| Brick tests, every stack test mounting the 19 path | one engine | run per built engine |
| The overview skill, the handouts, the brick player docs, the assistant | "PostgreSQL 19" in prose | the node's engine |
| The client bricks (bastion, pgbouncer, health-check, scheduler, api) | libpq 19, no 10–18 package | unchanged |

## 6. The players' control panel

### 6.1 What it is for

Some things on the customer's systems are not the players' to do: the
applications, their releases, their jobs and their reports belong to
the customer's teams.

The panel lets players ask those teams to act during the game, and see
what follows. Until now they could only write such a request in their
report. The GM agent takes no part: the panel is game machinery.

It is usable in any scenario. Typical buttons:

- a report run on demand ("Run a monthly report now", for a month
  chosen from a list), on the periodic reports v0.5 brought;
- a rerun of a failed job;
- a producer paused and resumed;
- a release frozen or deployed;
- a cutover's steps (the `cutover` template).

### 6.2 Who decides the buttons

**The GM decides a scenario's buttons when designing it**, as it
decides the faults: how many there are, their labels, the states and
order between them, and what each triggers. The specs give a catalogue
of actions and templates; the GM picks.

**What stays fixed game-wide** keeps the panel safe and documentable:

- the action catalogue;
- the panel's look and behaviour;
- the press log and state file formats;
- the generic documentation;
- the rule that the GM agent only stops the game.

### 6.3 Declaring a panel

Two places, keeping what players see apart from what is GM-only:

- **`scenario.yaml`, a top-level `panel:`**: the customer's teams and
  their buttons as the customer's organisation offers them. This is
  the system as designed, like the topology. It never names a fault.
  - `teams`: an id mapped to an in-world name.
  - Optionally `states`: the initial state and every state's display
    name.
  - `use`: the templates expanded, with their parameters and any
    overrides.
  - `buttons`: the scenario's own buttons.
- **`gm/answer-key.yaml`, a `panel:`** keyed by button id: each
  button's `valid_when` checks, what a good use looks like
  (`expected`), and how a press is judged.

**A fault never lives in a button.** It lives in what the action finds
when it runs: a broken release, a job script's bug, planted data a
report run reveals. The fault's injection plants it, as any fault is
planted.

**A button's fields:**

| Field | Required | Meaning | Players see it |
|---|---|---|---|
| `id` | yes | unique in the scenario; the press log's key | no |
| `team` | yes | one of `teams` | yes |
| `label` | yes | short, imperative, one meaning | yes |
| `description` | yes | one or two sentences in the team's words: what the team will do | yes |
| `choice` | no | **at most one closed list** (a month, a job, a release), its values fixed by the scenario or computed ("the last twelve months"); never free text | yes |
| `valid_in` | no | `any` (default), or the states it may be pressed in | as greyed or not |
| `moves_to` | no | the state after its actions complete; absent means stateless | the state shown |
| `repeatable` | no | false (default): once per game; true: again after completion | yes |
| `confirm` | no | a confirmation text, asked once before the press | yes |
| `actions` | yes | catalogue actions, in order, with their arguments | no |
| `delay` | no | game time added before completion ("the rollout takes two minutes") | as the running state |
| `ack` | no | the `running`, `done` and `failed` texts, with `{time}` and the choice as placeholders; generic defaults | yes |

**Why a closed list.** "Run March's report now" needs a month. A free
text field would make the panel a conversation, which the owner ruled
out. One button per month would crowd the page.

The loader checks that:

- every team is declared;
- every action is in the catalogue, and its arguments name existing
  nodes, jobs, reports and release folders;
- every state is declared and reachable;
- every `valid_when` script exists;
- the player fields pass the spoiler lint (section 6.8);
- the answer key's `panel:` names only declared buttons.

### 6.4 The action catalogue

An action is code in the panel's GM-side loop, run on scheduler nodes
through the platform's exec verb. A new action is a build (code, tests,
a catalogue entry with its documentation), never something a scenario
brings, so no arbitrary command sits behind a button.

| Action | Does |
|---|---|
| `run-job <node>/<job> [args]` | runs a scheduler job now, outside its schedule, as its fixed-time operation would |
| `run-report <node>/<report> period=<p> [on=<node>]` | runs a periodic report for a past period, on the node the scenario names |
| `pause-producer` / `resume-producer <node> [stream]` | stops and restarts a producer's streams; a pause shows as the producer's idle minutes, not errors |
| `pause-jobs` / `resume-jobs <node>/<job>...` | holds and releases scheduled jobs |
| `freeze-releases` / `unfreeze-releases <apps>` | holds the applications' scheduled releases and schema changes during play |
| `deploy-release <apps> <release>` | switches applications to a named release: the query repository, jobs and scripts of a release folder in the scenario |
| `repoint-apps <apps> <node>` | points the applications' database connection at a node |
| `maintenance-on` / `maintenance-off <apps> [refuse\|hold]` | the applications' calls stop: they fail at once (`refuse`) or wait, up to a timeout (`hold`); `maintenance-on` and `-off` mark an outage's start and end |

- **The report runs where the scenario says.** The wish to run "March's
  report now" on an instance spawned for the occasion, so the live
  setup is barely disturbed, stays the target once the fictional cloud
  provider can spawn one. Until then a report runs on a node the
  scenario names (the live reporting server, or one provisioned for
  it), and disturbing the live setup is part of what the players weigh.
- **Every action writes its start, end and result** to the press log.
- **The scheduler gains live operations**: a job run on request, a
  producer's streams paused and resumed, a maintenance mode with its
  `refuse` and `hold` forms, a switch of release folder, a switch of a
  connection's target. None needs a restart of the node. This is the
  panel's main build cost.

### 6.5 The `cutover` template

A template is a named group of buttons, states and defaults. A scenario
expands it under `use:` and may override any part: the GM keeps the last
word. `cutover` is the recommended default for a change mission's
cutover.

Its buttons follow the steps of a production cutover where the DBA asks
the application team to act:

- **A freeze**: Freeze changes.
- **The application stopped or drained**: Stop the application.
- **The hand-back on the migrated database**: Start the application.
- **A rollback**: Roll back.
- **The freeze lifted**: Close the change.

The DBA's own steps have no button: pre-checks, the copy and sync, the
final move, the validation. Pressing Stop is the go. Close from the
frozen state is the no-go.

Parameters: `apps` (the scheduler nodes the application team owns),
`source` and `target` (node and label), `maintenance` (`refuse` or
`hold`), `releases` (`legacy` and `new` release folders, optional) and
`held_jobs`.

| Button (`cutover-…`) | Label | Valid in | Actions | Moves to |
|---|---|---|---|---|
| `freeze` | Freeze changes | not started | `freeze-releases`, `pause-jobs` on the held jobs | frozen |
| `stop` | Stop the application | frozen | `maintenance-on`; 1 minute | stopped |
| `start` | Start the application on `<target>` | stopped | `deploy-release new` when there is one, `repoint-apps <target>` when it is another node, `maintenance-off`; 2 minutes | running on target |
| `rollback` | Roll back to `<source>` | stopped, running on target | `deploy-release legacy`, `repoint-apps <source>`, `maintenance-off`; 1 minute | frozen |
| `close` | Close the change | frozen, running on target | `resume-jobs`, `unfreeze-releases` | closed |

Its defaults, each changeable per scenario:

- **Roll back stays available after Start, until Close.** A real team
  can roll back for a while after the hand-back. Writes made on the
  target are then the players' problem.
- **The application team acknowledges completion only** ("Running on
  records-new since 14:09"), never a verdict such as "smoke test
  passed". Whether the application works is read in its logs and
  dashboards, which is the players' check.
- **Stop, Start and Roll back ask for confirmation.**
- **Every button is present.** A mission may drop one: a blue/green
  cutover through the players' own pooler may need only Freeze and
  Close.

### 6.6 Fixed behaviour and look

- **Where**: the bastion's home lists **Control panel** under
  **Sites**, as v1.1 lists its Fogbank console, only in a game with a
  panel.
  - The page is at `/panel/`, on the open front like every other site:
    the front has had no login since `bastion` 0.8.0 (spec D675).
  - `panel` joins `docs`, `reports`, `status` and v1.1's `console`
    among the paths a web route may not take.
  - One card per team holds its buttons, each with its label and
    description. Above them sits the state, when there is one, and
    since when. Below them, the history.
  - Times are in the customer's time zone.
- **Greyed buttons**: a button outside its valid states, a
  non-repeatable button already pressed, and every button of a team
  while an action of that team runs.
- **Running actions** show their `running` text, start time and a
  spinner. Other teams stay available. An action is never interrupted.
- **Presses**:
  - The first press wins.
  - A duplicate or stale press (two players, an old page) is refused,
    logged and answered "not available", with the reason.
  - A confirmation is asked once.
- **Early presses are accepted.** The panel checks order (states),
  never readiness. `valid_when` results are recorded GM-side, judged at
  the end, never shown and never blocking.
- **What comes back** is the acknowledgement texts and the times, and
  nothing else.
- **How a press travels: v1.1's request machinery, a second kind.**
  v1.1 builds its request machinery generically ([v1.1 master
  spec](../v1.1/master-spec.md#85-the-request-spool) 8.5): a request
  carries a kind, each kind has its own spool directory and its own
  root wrapper, and the claim protocol, the GM-side claim-and-state
  library and the renderer pattern serve every kind. The panel is the
  second kind, `panel`:
  1. A press comes from the page's form, through v1.1's form handler,
     or from the `panel` CLI. Either way it goes through the kind's
     root wrapper, `gm-panel-press <button> [<choice>]`, which checks
     the syntax and writes the press into the panel's own root-owned
     spool, `/var/spool/panel/requests/`.
  2. The panel's GM-side loop claims it through the exec verb, with
     v1.1's claim protocol and claim-and-state library. The loop is
     one per game, a systemd user unit of its own
     (`dbagm-<game>_panel`), installed and started as the provider's
     unit is (at deployment, running once the game is deployed, the
     same restart, clean-restart and teardown steps); presses are
     refused "not available" before the hand-over, as the provider
     refuses requests then (spec D771). It runs in any game with a
     panel, a scheduled handout or a scheduled release, with or
     without Fogbank servers, and never inside the provider's loop.
  3. The loop runs the actions and writes the state file back, which a
     root s6 service on the bastion renders into the page, as v1.1's
     console is rendered.

  This adds no door into the infrastructure plane, and v1.2 builds no
  web handler of its own.
- **The panel kind on v1.1's layout** (spec D768): its spool is
  `/var/spool/panel`, a link to `/run/spool/panel` on the bastion's
  `run` volume; its state file `/run/panel/state.json`; its events file
  `panel-events.yaml`; a press carries v1.1's origins, `cli` from the
  CLI and `console` from the web front's form, and never `gm`: the GM
  never presses.
- **One request front for both kinds** (spec D769). v1.1's form handler,
  its `fcgiwrap` service, the entrypoint's spools, the sudoers file and
  the request limits' file were built for Fogbank alone; `bastion`
  0.10.0 makes each serve every kind present in the game: the handler
  at `/panel/request` as at `/console/request`, `fcgiwrap` running when
  either kind is present, one sudoers line per wrapper and caller, and
  each kind's limits file in its own `/run/<kind>/`.
- **The request limits** (v1.1 master spec 8.7) cover the panel kind
  (spec D770): when the game sets them, `gm-panel-press` has the
  pending limit, the front's rate limit and origin check cover
  `/panel/request`, and `gmctl fit --request-limits on` is accepted in
  a game with a panel and no Fogbank servers. Off by default, as for
  Fogbank.
- **The `panel` CLI**, on the bastion, as v1.1's `fogbank` CLI is:
  - `panel state`: the state and since when, each button's
    availability, the running actions;
  - `panel history`: the presses and completions;
  - `panel press <button> [<choice>]`: a press through the wrapper,
    waiting for its acknowledgement as v1.1's write verbs wait for
    their outcome.

  `state` and `history` read the state file, and the game assistant
  may run them. `press` is the players' only.

### 6.7 The press log and the state file

**The press log** is GM-side, `panel-events.yaml` in the game's local
implementation, written through v1.1's `requests.py` exactly as
`provider-events.yaml` is (spec D767): one event per line, each with
`seq` and `at` (game time, the customer's zone, which is the scenario
time); a request's `written_at` keeps the real instant. The events:

- the library's own: `request` (a press claimed: `verb` `press`,
  `origin`, `args` `button` and `choice`) and `outcome` (`done` when
  the press is accepted, with the `running` text as its message, or
  `refused` with the reason: a greyed button, a stale or duplicate
  press, a malformed one);
- the panel's, appended through the library after an accepted press:
  `press` (`button`, `team`, `from` the state, `choice`, and
  `valid_when`, each check's exit code and reason), `action`
  (`button`, `action`, `status` `started`, `done` or `failed`, and
  `outage` `start` or `end` where the action marks one) and `state`
  (the new state).

An action started and left without an end by a loop stop is marked
`failed`, "interrupted", at the loop's next start, and never re-run, as
v1.1 never applies a request twice (spec D702).

**The state file** is on the bastion, `/run/panel/state.json`,
player-readable. It holds:

- the state and since when;
- each button's availability;
- the running actions with their `running` text;
- the history of presses and completions.

It never holds `valid_when`, `expected`, action names or their
arguments. The page renders from it, and the game assistant reads it.

**What the log feeds:**

- **The downtime measure** (section 7.4): the planned outage runs from
  `maintenance-on`'s completion to `maintenance-off`'s.
- **The evaluation**: the answer key's `panel:` entries against the
  log. The GM's feedback quotes press times.
- **The scenario document**: a "Control panel" section showing the
  declaration and the answer key's entries.

The loop writes the state file through v1.1's claim-and-state library,
with the fields above.

### 6.8 The players' documentation

- **A generic page**, written once, part of the bastion's player
  material.
  - It covers what the panel is, how buttons behave, what the panel
    does not do, and good practice.
  - It is served at `/docs/panel` in every game with a panel, listed
    under Tools, and linked from the panel.
  - Its text is in
    [control-panel-player.md](control-panel-player.md).
- **A page per scenario**, `player/panel.md`, served at
  `/docs/panel-game`.
  - It is generated by the GM's `control-panel` skill from
    `scenario.yaml`'s `panel:` alone, after template expansion, as the
    data register and network overview skills generate theirs: never
    edited by hand, regenerated rather than reconciled, opening with
    the digests of its inputs, and refused by the loader when stale.
  - It holds the teams, then per button its label, team, description,
    choice, confirmation, repeatability and the states it is available
    in. It draws the states as a diagram when there are any, and adds
    each template's own player text.
- **Spoiler-safe by construction:**
  - The generator's only input is the scenario's `panel:` and the
    templates' player texts. It never reads the answer key,
    `valid_when`, `expected`, the actions or their arguments.
  - The loader lints every player field (labels, descriptions, choice
    labels, confirmations, acknowledgements) against the game's
    spoiler words, and against every fault instance's fault id, title
    and parameter values. A match refuses the scenario.
  - **The designed-system rule**: every button must make sense in the
    scenario with no fault planted, as the network overview describes
    the system as designed. The skill states it, and the GM applies it.

The GM and author's guidance is in
[control-panel-author.md](control-panel-author.md): the schema, the
catalogue, the template, and designing buttons for a fault without
giving it away.

### 6.9 A routine panel by default

**Why.** If only scenarios with a panel-related fault had a panel, its
presence alone would be a hint. So every scenario with scheduler jobs
gets a **routine panel by default**:

- one "Run a job now" button, with a choice over the scenario's jobs;
- one "Run a report now" button where the scenario has periodic
  reports, with a choice of period.

The GM may remove the routine panel or add to it. Scenarios with no
jobs have none unless the GM declares one. Scenarios written before
v1.2 gain it the next time they are revised, not before.

### 6.10 The stance (reviewed in context)

Checked against the GM's stance during the game:

- **"Stop only" is kept.** The GM agent never presses, never runs an
  action, never answers through the panel. The loop does all of it,
  from the scenario's declarations.
- **The report stays the only interaction with the GM.** A press goes
  to a customer's team, and only fixed acknowledgements come back.
- **The GM in character stays out**, as before.
- **"No events outside the schedule" changes**, for every scenario with
  a panel. The rule now reads:

  > In a scenario with a control panel, the actions its buttons run when
  > players press them, and the scenario's scheduled releases and
  > handouts, are part of the schedule. They are declared at design
  > time, drawn from the game's action catalogue, and run by the game's
  > machinery. Nobody else, GM or player, triggers, pauses or speeds up
  > the load, and the GM agent's only action during play stays stopping
  > the game.

  `gm-stance.md` takes this wording.

## 7. Change missions

### 7.1 The `change` resolution

**Why a fifth resolution.** An issue may now expect a **change**. A
migration asks the players to carry out a change on a system that may
be healthy, which none of *report*, *propose*, *fix* or *improve* says.

An issue with a change covers zero or more fault instances (the traps
it meets) and names a change entry of the answer key. A plan-only
mission puts `propose` on the change instead: "we want to upgrade next
quarter; tell us how and what will break". It is judged on the report
alone and needs no target node.

The answer key's `changes:` entry holds:

- `id` and `issue`.
- `kind`: `pg-major-upgrade`, `schema-mapping` or `replication-setup`
  in v1.2.
- `from` and `to`: each a node and an engine.
- `methods_accepted`.
- `constraints`:
  - `window`, in scenario time;
  - `downtime`: `budget`, the scenario's `best` achievable figure, and
    the `producers` it is measured on;
  - `data_loss: none`;
  - `keep`: what must still work after, such as a standby or tonight's
    reports.
- `end_state`: the change checks.
- `panel_path`: the expected presses, when the mission uses the panel.
- `deliverables`: `plan`, `rollback`, `execution-report` and
  `open-questions`.
- `acceptable`.

The answer key's `panel:` holds the buttons' GM side (section 6.3).

### 7.2 Change checks

**Change checks** are sealed checks of the end state, with the sealed
checks' delivery and exit codes and a one-line reason for the
feedback. Typical ones:

- the target runs the target engine;
- every table's row count and a checksum of its key columns match the
  source as it stood when it stopped taking writes;
- every sequence is ahead of its column's maximum;
- extensions are at the target's version;
- the standby streams from the new primary;
- the applications reach the target;
- the old node takes no more writes;
- the downtime is within budget.

### 7.3 Methods, difficulty, documents

- **Methods are not graded against each other.** The GM accepts any
  method in `methods_accepted` that meets the constraints, and the
  feedback says what the others would have cost. A method left out is
  one the story rules out, such as no disk for a copy or a budget of
  zero failed writes.
- **The difficulty score**: a change counts three and each trap one, so
  a "normal" mission of ten is one change, a handful of traps and two
  or three hidden audit faults.
- **The scenario document** gains a "Changes" section and a "Control
  panel" section.
- **Restarts** return to the hand-over snapshot: the old engine and the
  empty target. That is also the players' last-resort rollback, at the
  cost the restart path already states.

### 7.4 Downtime: the objective, measured

**Why it is measured.** Downtime is the objective to reduce: the owner
wants every migration and upgrade to come with the goal of reducing
downtime to a minimum. The measure is read from the system, not from
the players' own figure.

| Measure | Read from |
|---|---|
| **Write unavailability** | the migrated database's producers' scheduler logs: the minutes with errors, and from v1.2 the seconds |
| **Degraded time** | the same logs' latencies (p95, p99) against the scenario's tolerance: a pooler's pause makes calls wait, not fail |
| **Failed queries and jobs** | the sum of errors; jobs' error runs |
| **Read unavailability** | the consumers' logs |
| **Lost writes** | the end state: every row the source accepted before it stopped taking writes is in the target, and no write succeeded on the old node after the cutover |
| **The window** | the outage's first and last error against the window, which counts from the planned hand-over fixed at render, else the first hand-over (spec D839); scheduled handouts and releases keep the first hand-over |

- **The scheduler's minute line gains a per-second error count**, so a
  ten-second cutover is told from a fifty-second one. The minute line
  today counts errors per minute only.
- **The planned outage** (the panel's `maintenance-on` to
  `maintenance-off`) is set against the measured outage. Errors outside
  the planned outage are unplanned: a desync, a cutover done outside
  the panel, a release failing after the start.
- **The players read the same logs** and may report their own figure;
  the GM compares it with its own.
- **Judging**:
  - over budget, the change misses a constraint;
  - within budget, it is credited, the closer to the scenario's best
    figure the better, said in the feedback;
  - any lost write, the change failed.
- **The data is small** (the `postgres` brick reserves 2.25 GB of disk
  per node), so dump and restore is fast here too. A budget that makes
  methods differ is tight (a minute, or no failed write), and the story
  says why.

### 7.5 What the GM prepares

- **The source**: the node at the old engine or the legacy schema,
  loaded and aged as any database node.
- **The target**: a node of the topology at the target engine, empty,
  sized for the data and the aging's growth ("the new server has been
  racked"). The players never spawn a node. For an in-place upgrade,
  the source runs the pair image instead.
- **The cutover point**:
  - a `pgbouncer` node the players administer, whose `pgbouncer.ini`
    they repoint themselves (`PAUSE`, edit, `RELOAD`, `RESUME`);
  - or the applications' own connections, which the application team
    switches through the panel.
- **The traps**: fault instances from the catalogues, picked by the GM.
  A trap is *known* when the issue warns of it, *hidden* otherwise.
- **What depends on the database**: the standby, the reports, the
  monitoring, the backups, the data register's locations, the network
  overview. A mission is realistic when forgetting one of them shows.
- **Scheduled handouts and releases**: files delivered on the bastion
  at a scenario time during play and announced on the home page, and
  application releases at a scenario time, which a freeze holds. Both
  are declared in `scenario.yaml`, and the panel's loop delivers both
  (spec D771), in a game with or without buttons.

## 8. The mission kinds of v1.2

### 8.1 Setting up replication

The target is an empty standby node. The end state is a streaming
standby with its slot, its `primary_conninfo` and its monitoring. It
needs no engine axis and no panel. It is the first change mission.
The players build the standby with the wrapper `gm-pg-basebackup`, on
the node the scenario marks for it (access model 6, `marked-node`;
spec D820).

- **The monitoring** is a change check when the scenario has a
  monitoring node watching the primary; without one it is judged in the
  report: how the players will watch the standby's lag and the slot
  (spec D829).
- **A standby's `max_connections`, `max_worker_processes`,
  `max_wal_senders`, `max_prepared_transactions` and
  `max_locks_per_transaction`** must be at least its primary's, or it
  does not start (PostgreSQL's rule). A mission may seed the empty node
  below its primary as a teaching point, the first build then failing
  to start; it is no fault and no finding (spec D829).

### 8.2 PostgreSQL major upgrade (13 to 19)

| | In place: `pg_upgrade` | Dump and restore | Logical replication | Blue/green through the pooler |
|---|---|---|---|---|
| Topology | the source on the pair image | source and empty target | source and empty target | logical's, with the players' `pgbouncer` in front |
| The players run | stop the old server; `initdb` matching the old cluster (checksums, encoding, locale); `pg_upgrade --check` with the mode, then `--link`, `--copy`, `--clone` or `--swap`; switch the node to the new cluster; update extensions; rebuild the standby | globals and a parallel dump from the newer client, restore, `ANALYZE` | `wal_level = logical` (a restart), the schema copied, publication, subscription, the sync, writes stopped, sequences set, the repoint, the subscription dropped | logical's sync, then the pooler's pause, repoint and resume |
| Write outage | the upgrade: seconds to a minute here | the whole dump and restore | seconds | close to none |
| Rollback | none after the new server starts with `--link` or `--swap` | the source untouched | the source untouched | repoint back |

- **The pair image's wrappers**:
  - `gm-pg-switch <major>` chooses which cluster the node's service
    starts, and the healthcheck follows it;
  - `gm-pg-upgrade` runs `initdb` and `pg_upgrade` as `postgres` with
    the players' arguments, within the fixed pair of data directories.

  The players get no general `sudo -u postgres`.
- **The snapshot** copies the active cluster. The inactive one is empty
  at hand-over.
- **`pg_upgrade` accepts sources from 9.2.** `pg_createsubscriber`
  needs one major on both sides, so it is not a route from 13.
- The traps (removed settings and authentication methods, the checksum
  mismatch, extensions, reg\* columns, 19's own blockers, statistics,
  the standby, slots, sequences, replica identity, large objects, DDL
  during the sync, `public`'s rights, MD5, `standard_conforming_strings`,
  changed defaults, the monitoring, the register and overview) are in
  [trap-catalogues.md](trap-catalogues.md) 1, each with the version that
  brought it.

### 8.3 Schema-to-schema migration with a mapping

A generic DBA mission. An application's data moves from its legacy
schema into a new one, following rules the customer's analysts wrote.
Both sides run PostgreSQL 19.

- **The players receive** handouts on the bastion:
  - the legacy schema (`legacy-schema.sql`) and the target schema
    (`target-schema.sql`);
  - **the mapping**, one Markdown file, `~/mapping-v1.md`, also served
    under `/docs/`. It has one section per legacy table, headed with
    the legacy table and its new table. Each section holds a table
    with the columns old field, old type, new field, new type and
    notes.

  The handout needs no spreadsheet and no new tool.
- **The mapping's authority is a GM-side YAML source**, one per
  version, in the scenario folder: `mapping/v1.yaml` and
  `mapping/v2.yaml`.
  - Each lists, per legacy table, its new table and the rows: old
    field, old type, new field, new type, notes.
  - `gmctl` renders each into its Markdown handout. The rendering is
    pure formatting, never edited by hand. The loader refuses a
    handout whose digest no longer matches its source.
  - The reference migration reads the same YAML, and the answer key's
    summary of what the revision changed is computed from the two.
  - A planted mapping trap (a row contradicting the target schema) is
    written in the source as the customer's analysts wrote it, so the
    handout and the reference agree on what the players were given.
  - The YAML is GM-side because the reference migration and the
    revision's summary need rows, not prose. The players read only the
    Markdown.
- **The topology**: the legacy node, loaded and aged; the target node,
  the new schema installed and empty (the application team installed
  it); the application on the legacy schema; and, when the mission has
  a cutover through the panel, its new release ready as a release
  folder (spec D827).
- **The work**:
  - The mapping's rows cover renamed columns, type changes (a date
    stored as text in a local format, a validity rule whose format
    changed), data in a JSON "extra info" column moving into real
    columns, new columns with no legacy equivalent needing a default,
    new `NOT NULL` columns, and tables added or dropped.
  - The steps expected:
    1. a test run into the empty target first;
    2. indexes and constraints dropped or deferred around the bulk
       load, with foreign keys added `NOT VALID` and validated after;
    3. large tables batched by id ranges;
    4. an execution report: per table, rows read, written and rejected,
       with the reason and timings;
    5. the open questions for the customer, for every mapping row that
       could not be applied without guessing.
  - The tools are `psql`, `postgres_fdw` or `COPY` through a staging
    schema. No new tool.
- **The revised mapping** is a second file, `~/mapping-v2.md`, which
  arrives as a scheduled handout during the game and is announced on
  the home page. `mapping-v1.md` stays beside it.
  - The players diff the two files (`diff mapping-v1.md
    mapping-v2.md`): one section per table and one row per field keep
    the diff readable.
  - From the diff they find the tables and rows added, removed or
    changed, update their scripts, and redo the tables already loaded
    that the revision touches.
- **Judging**:
  - **A reference migration** in the answer key: the GM's scripts apply
    mapping v2 to the legacy data in a scratch database at setup. That
    gives, per table, the expected row counts and a checksum per
    column, which the change checks compare the target with.
  - **Rejected rows** the reference rejects are expected in the
    players' rejects or open questions. A row silently dropped or
    silently altered is a finding against them.
  - **The target's constraints must still be there.** A target whose
    `NOT NULL` or foreign key was dropped to force the load through
    fails a change check.
  - A cutover through the panel is optional. A mission may stop at
    "migrated and verified".
- The traps are in [trap-catalogues.md](trap-catalogues.md) 2.

### 8.4 Coordination through the panel

With the `cutover` template, the panel makes coordination playable.
Its failure modes need no planting:

- no freeze, so a scheduled release lands mid-sync;
- Stop too early, or before the target is ready;
- Start before the data is checked;
- a cutover done outside the panel where the application needed
  switching;
- Start never pressed;
- Close never pressed, so the held jobs never run;
- pressing outside the window;
- Roll back not used when it was needed.

Each is judged from the press log and the producers' logs. Its planted
traps are in [trap-catalogues.md](trap-catalogues.md) 3.

## 9. Formats and loader (summary of the changes to `formats.md`)

- **The brick definition**: `technology.default_engine`, and `engines:`
  as in section 5.2.
- **Versions and pins**: a node's brick pin gains `engine`. One brick
  version covers all its engines, and a new engine bumps the brick.
- **Fault definitions**: `applies_to.bricks[].engines`.
- **Domain definitions**: an optional `engines:` (section 5.4).
- **An engine entry's `managed`** (section 5.2), which the loader reads
  for a `managed-db` server.
- **The scenario**:
  - a top-level `panel:`;
  - scheduled handouts and releases;
  - a schema mission's `mapping/v<n>.yaml` sources and their generated
    Markdown handouts;
  - issues may expect `change`.
- **The answer key**: `changes:`, and `panel:` (section 7.1, 6.3).
- **The loader**:
  - pins and engines;
  - a `managed-db` server refused on an engine without `managed`;
  - fault ranges;
  - the panel's checks (section 6.3);
  - the generated panel page's staleness and lint;
  - change entries naming existing issues, nodes and checks;
  - the difficulty score with changes.
- **The bastion**: `/panel/` and its reserved name; the Control panel
  entry under Sites; the two documentation pages; the `panel` CLI and
  the `gm-panel-press` wrapper.

## 10. Security

- **Dependency checks before the build plan.** The new technologies go
  through the security-advisor's dependency check: PostgreSQL 13's
  packages from PGDG (and the archive, for an exact minor), the pair
  image's packages, and on the bastion only what the panel adds beyond
  v1.1's form handler, which v1.1 checks (likely nothing).
- **The exposure class in `.tech`**, a prerequisite of the build, made
  by the security-advisor, who owns `.tech`. It applies from v1.1's
  dependency checks on (spec D681), so v1.2 finds it in place and adds
  its engines' entries.
  - **The owner's direction**: "We should probably relax .tech a bit, as
    normally none of these services will be exposed to internet, so
    security should be a minimal concern." A deliberately old version
    must not mean a pile of accepted-risk paperwork.
  - **Internal game content**: engines and tools on nodes that publish
    no port and are reached by no web route, on the game's overlay
    network. The sweep reports their matches but raises no to-do item
    and needs no per-CVE acceptance. One owner ruling covers the
    class.
  - **Exposed**: the bastion (its SSH and web ports, published in host
    mode), everything its web front serves or proxies (Grafana,
    Prometheus, pgwatch, the documentation, v1.1's `/console/`, the
    panel), the hosts' engines, and
    anything on an internet-facing host outside the overlay. These keep
    today's full treatment. A game whose bastion runs on the shared VPS
    publishes its ports there.
  - **Flagged even when internal**: a vulnerability that reaches the
    host, such as a container escape.
  - **`.tech` tracks one platform entry per built engine**, each with
    its class. An engine leaves `.tech` when it is retired or no longer
    built. The rest of a legacy engine's image stays current: only the
    engine is old.
- **Known exposure of PostgreSQL 13**: past its end of support it
  receives no fixes. Later advisories stop listing 13, so it is very
  likely affected by 2026's code-execution and pgcrypto issues. It is
  internal game content, reachable only by trusted players on the
  overlay.
- **Old and end-of-life versions on purpose** (spec D836): an engine or
  tool the game runs at an old or end-of-life version on purpose
  carries the security risk inherent in that version, accepted by the
  owner, because it is a real case DBAs meet. PostgreSQL 13 is the
  first; the same holds for any older version of any tool later. Its
  limits:
  - **On purpose only**: a version the game chose, such as an engine
    in a brick's `engines:` with its end of life in the engine
    catalogue. A package left behind by an image not rebuilt is not
    covered: rebuilding fixes it.
  - **The old component only**: the rest of its image stays current
    and is rebuilt like every other image.
  - **Internal only**: on a node that publishes no port and that no
    web route reaches. Nothing exposed (the bastion, what its front
    serves or proxies, the hosts) runs an old version under this
    ruling; the bastion's client tools stay current.
  - **Out when exposed**: if such a component is ever reached by a web
    route, gets a published port or becomes a `managed` server, the
    acceptance lapses for it and the owner decides again.
  - **A vulnerability reaching the host** is still flagged, whatever
    the version.
  - **Recorded in `.tech`** by the security-advisor, one acceptance
    per component, with its reason and its review.

## 11. The game assistant

- **It learns the node's version** from what reaches it: the network
  overview's Applications line (5.6), the handouts, or the players, whom
  it asks for `SELECT version()` or the node's login message. It never
  connects to the node itself: v0.7's trust line holds (no `psql`, no
  `ssh` to a node, v0.7 master spec 6.3). It writes SQL for that
  version, no longer for "PostgreSQL 19" alone.
- **It learns the panel from the players' pages**, the generic one and
  the game's own, read as the player. It reads the panel's state, with
  `panel state` and `panel history` or the state file, to coach on
  timing. It never reads the answer key.
- **Its definitions change in v1.1 too** (the `fogbank` CLI's read
  verbs). v1.2's changes are made on v1.1's text.
- **It never presses a button.** A request to a customer's team is the
  players' decision. Its definitions gain the line "the control panel's
  buttons are the players' to press, never yours".
- **Both definitions change together** (Claude Code's and OpenCode's),
  in the same commit, as the project's rule for the two dialects
  requires.

## 12. Skills and documents to update

- `scenario-format`: engines, pins, ranges, `panel:`, changes,
  scheduled handouts.
- `game-master-setup`: choosing engines, building on demand, the
  routine panel, the panel loop started at hand-over, the change
  mission's preparation.
- `scenario-document`: the Changes and Control panel sections.
- `network-overview`: the System line from the node's engine.
- `game-master-evaluation`: change checks, the downtime measure, the
  press log.
- `game-master-feedback`: the feedback on a change, with press times.
- **New `control-panel` skill**: generates the game's panel page, with
  its digests and lint.
- `gm-stance.md`: section 6.10's wording.
- `formats.md`, `concept.md`'s glossary, and `bricks-and-faults.md`'s
  "Versions" family: the changes of section 9.

## 13. Grounding: the existing system

Read at the version's start (`dev` `1dae627`).

- **The tools never read `technology.version`.** The major is fixed by
  the brick id, the folder and literal paths.
- **The catalogue holds one `brick.yaml` per id.** A pin naming another
  version is refused, and older versions live only in git.
- **Faults match exact brick versions**, by a regular expression, in
  one function.
- **Options** change a node's setup at start, never its image. Engines,
  which change the image, therefore sit in the pin.
- **Images are built by `docker build -t <image> bricks/<id>`**, with
  no arguments. Other hosts receive images by save and load.
- **The scheduler logs per-minute summaries** (`calls`, `errors`,
  latencies per key) and each job run's status. Its connections are in
  a hidden file, and it has no live operation on request.
- **`pgbouncer.ini` is player-writable** on a fixable pooler node.
- **Only the bastion publishes ports.** Its web front proxies the other
  user interfaces, with no login of its own since `bastion` 0.8.0
  (spec D675); Grafana keeps its login.
- **v1.1 builds the request machinery the panel reuses** (section 6.6):
  the form handler, the spool and its claim, the claim-and-state
  library and the renderer pattern.
- **At risk**:
  - the `postgres` brick's scripts and every stack test mounting its 19
    path;
  - fake aging's catalog queries;
  - the scheduler, which gains live operations;
  - the bastion's web front, which gains a second request kind on
    v1.1's handler, the first having been Fogbank's forms.

## 14. MySQL and cross-engine migration (designed, for a later version)

This section keeps the design so it is not lost. It is not in v1.2's
scope: the owner placed it in a later version, not set. Its
migration-tool prototype may run earlier, as research.

- **A `mysql` brick** of its own, its first engine Oracle's MySQL 8.4
  LTS, installed from Oracle's APT repository on the game's
  `debian:13-slim` base.
  - It has its own validator, wrappers, snapshot method, monitoring
    exporter and faults.
  - The direction is MySQL to PostgreSQL only. PostgreSQL to MySQL and
    MariaDB come later, if ever.
- **The scheduler's MySQL driver**, and the PostgreSQL release of the
  same application for the cutover through the panel.
- **A small legacy domain written for MySQL first**, not a translation
  of the clinic's domains, whose schema uses what MySQL shops use.
- **The migration tool is chosen after a throwaway prototype.**
  pgloader is tested against 8.4, with and without the old native
  password plug-in. Debian 13's build is believed unable to log in to
  8.4's default authentication, which is not yet tested. pg_chameleon
  is tested too. The dump-and-CSV path always works.
- The traps are in [trap-catalogues.md](trap-catalogues.md) 4.

## 15. Definition of done

1. **Engines**:
   - `postgres` declares engines 19 (current, built) and 13 (legacy, on
     demand);
   - a node pinning 13 deploys from a scenario;
   - the pair image builds;
   - the tools and the brick hold no literal major;
   - the engine catalogue is generated and its staleness test passes.
2. **The `postgres` brick's tests** pass on 19 and on 13 (when built):
   image, base, validator, healthcheck, snapshot, the GM's connection
   reserve. On the pair image, a `pg_upgrade --link` from 13 to 19
   completes through the wrappers and the node serves 19.
3. **Every `postgres` fault's planted test** passes on each engine its
   range claims. Ranges are narrowed where needed. At least two
   legacy-only faults exist.
4. **Fake aging** fills and checks a game whose database runs 13.
5. **The control panel**:
   - the page, the `panel` kind on v1.1's request machinery (its
     wrapper, spool and unit), the `panel` CLI, the loop, the press log
     and the state file, with the behaviours of section 6.6 tested:
     greyed buttons, a duplicate press refused, a running action, an
     early press logged with its `valid_when`;
   - every catalogue action tested on a scheduler node;
   - the `cutover` template expands;
   - a routine panel is generated.
6. **The players' documentation**:
   - the generic page served;
   - the `control-panel` skill generates the game's page;
   - its lint refuses a player field naming a fault instance or a
     spoiler word;
   - the staleness check refuses a stale page.
7. **Change missions**:
   - the loader accepts `change` issues and change entries;
   - change checks run at the final answer;
   - the downtime measure reads the producers' logs, with the
     per-second count, and sets the planned outage against them;
   - the difficulty score counts changes.
8. **Three short fixture scenarios played through**, each under thirty
   minutes on a minimal environment: replication set-up; an upgrade from
   13 to 19 (one method, with the panel's cutover); a schema-to-schema
   migration with the revised mapping delivered during play. No aged
   run is a gate item.
9. **Security**:
   - the dependency checks of section 10 done before the build plan;
   - `.tech` carrying the PostgreSQL 13 entry and the exposure class,
     done by the security-advisor.
10. **The game assistant's two definitions** updated together. A check
    shows that, asked a 13 node's version, it takes it from the handouts
    or asks the players for it, never connecting to the node, and
    writes for that version; and that it declines to press a button.
11. **The specs, skills and `gm-stance.md`** updated (section 12).

## 16. Deferred, and settled

**Deferred**, by the rulings above:

- hotfix missions;
- install layouts and older bases;
- old client tools;
- PostgreSQL to MySQL;
- MariaDB;
- a report run on a spawned instance;
- a managed server's major upgrade, with moving providers (section
  5.2);
- the GM in character.

**Settled with the approval** (the owner accepted each as recommended):

- **Moving providers are out of v1.2** until the fictional cloud
  provider's managed database exists. A move between two self-hosted
  nodes is already a v1.2 upgrade or schema mission. The cloud is v1.1,
  Fogbank Cloud; moving providers is to be discussed at v1.3 (spec
  D677).
- **MySQL and cross-engine migration go to a later version, not set.**
  v1.2 is large without them. The migration-tool prototype may run
  earlier, as research.
- **v1.2's build plan is written after this approval and after v1.0's
  release.** v1.1 is Fogbank Cloud, built first; v1.2 builds after it
  and reuses its request machinery (section 6.6, spec D679).

**Left to the build**, under the constraints stated:

- how the GM's connection reserve and the read rights are provided on
  13 (section 5.5);
- how the scheduler's live operations are implemented (section 6.4);
- nothing more of the panel's handler: it is v1.1's (section 6.6).
