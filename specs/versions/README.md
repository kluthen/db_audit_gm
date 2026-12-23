# Roadmap

The versions from the first milestone to the first release and beyond, as
set out by the owner (D47), with v0.6 added on 2026-10-21 (D71), v0.7 on 2026-11-19 (D549), v1.4 and v1.5 on 2026-12-02 (D734, D735), v1.6 split from v1.5 the same day (D740), v1.3 opened on
2026-12-08 (D840) and v1.4.1 on 2026-12-21 (D915). Each version has its own page; a version's
master spec lands in its folder when it is consolidated, and its page
says when the owner approves it. v0.1 to v1.4 are released and
[archived](../archive/README.md).

| Version | Theme | Status |
|---|---|---|
| [v0.1](v0.1/README.md) | Settle the GM stance on one simple scenario: a static PostgreSQL database investigated for specific defects | released 2026-10-21, merged into `main` (3c852e1); working record archived in [archive/v0.1/](../archive/v0.1/README.md) |
| [v0.2](v0.2/README.md) | Monitoring and usual tooling: per-node health, PostgreSQL metrics, dashboards and alerting, log analysis; one free brick per need, chosen by footprint | released 2026-10-22: release gate passed, G10 and G11 cleared; [release notes](v0.2/README.md#release-notes); working record archived in [archive/v0.2/](../archive/v0.2/README.md) |
| [v0.3](v0.3/README.md) | Producers and consumers: ingestion, load spikes, misbehaving requests, broad queries | released 2026-10-30: release gate passed, G9 and G10 cleared; merged into `main` (cba7be3); [master spec](v0.3/master-spec.md) and [access model](v0.3/access-model.md); [release notes](v0.3/README.md#release-notes); working record archived in [archive/v0.3/](../archive/v0.3/README.md) |
| [v0.4](v0.4/README.md) | Purposes, "bricks of why and bits of hows": side usage and transformations (BI, leads, reports, mailing) modelled by their jobs, trace and invariants; a generic job runner, a second database (D190, revising D47); the shop as the first business domain (D192); a first cut of data governance: data classes, allowed locations and flows, a policy the players audit (D191) | released 2026-11-03: release gate passed, G11 cleared, its long runs moved to [v1.0 gating](#v10-gating) (D311–D313); merged into `main` (56b7471); [master spec](v0.4/master-spec.md) and [access model](v0.4/access-model.md); [release notes](v0.4/README.md#release-notes); working record archived in [archive/v0.4/](../archive/v0.4/README.md) |
| [v0.5](v0.5/README.md) | Domain definition, the veterinary clinic franchise the worked example (D233): a procedure for defining a domain (D235), the clinic's domains (data models, producer profiles, scheduler scripts, purposes; D192) with its richer governance, round trips, and the bricks, faults, topology and monitoring it needs (D238), brick options among them, for `postgres` only (D236, D262); a post-mortem collection begun beside it (D234) | released 2026-11-14: release gate passed on 2026-11-13, G15 cleared (D475); merged into `main` (`a56e5ac`); its long-running checks [v1.0 gating](#v10-gating) (D314); [master spec](v0.5/master-spec.md) and [access model](v0.5/access-model.md); [release notes](v0.5/README.md#release-notes); working record archived in [archive/v0.5/](../archive/v0.5/README.md) |
| [v0.6](v0.6/README.md) | The bastion as the players' main activity point: one game's web front with a home page linking every site (D480), a documentation website, the network overview handout (D483), general-use tooling; moved in from v0.5 (D233); no front above several games, no reporting tool (D480, D481). Fake aging, a second aging mode for quick games beside real aging (D489–D493; [master spec](v0.6/master-spec.md#9-fake-aging) 9) | released 2026-11-20: release gate passed, G11 cleared (D599–D601); merged into `main` (`fceda75`); its long-running checks [v1.0 gating](#v10-gating) (D509, D597, D598); [master spec](v0.6/master-spec.md) and [access model](v0.6/access-model.md); [release notes](v0.6/README.md#release-notes); working record archived in [archive/v0.6/](../archive/v0.6/README.md) |
| [v0.7](v0.7/README.md) | The game assistant, a player-side helper with the player's access and no background, a coach (D545–D554); the GM and the assistant as agents for Claude Code and OpenCode (D559–D561); the repository played from in game mode, the GM's memory kept clean (D555–D557) | released 2026-11-22: `main` `530ca24`, the first game-mode `main`, published from `dev` `1463c44` and pushed (D616); release gate passed 2026-11-21 on `v0.7-rg` (D612–D615), merged into `dev` (`8877a20`); OpenCode's live rerun deferred, a [v1.0 gating](#v10-gating) candidate (D614, O305); [master spec](v0.7/master-spec.md) and [access model](v0.7/access-model.md) approved 2026-11-19 (D574); [release notes](v0.7/README.md#release-notes); working record archived in [archive/v0.7/](../archive/v0.7/README.md) |
| [v1.0](v1.0/README.md) | First release: the full pipeline scenario, reached through v0.2–v0.7 | released 2026-11-24 on the owner's word: tag `v1.0` on `main` `2a310a4`, published from `dev` `1dae627` (D674); v0.1–v0.7 plus the bastion's open access, `bastion` 0.8.0 (D675), and the game assistant's revision (D676); no master spec, build plan or gate of its own, its [gating](#v10-gating) carried to v1.1's release gate, then dropped (D838); [release notes](v1.0/README.md#release-notes); working record archived in [archive/v1.0/](../archive/v1.0/README.md) |
| [v1.1](v1.1/README.md) | Fogbank Cloud, the fictional cloud provider: servers with types, a managed database, the console and its budget page, capacity and cost faults (D625, D643) | released 2026-12-07 with v1.2, one release after one joint test (D833): `main` `60bad1f8`, published from `dev` `5c698b7a`, tags `v1.1` and `v1.2`, pushed; [master spec](v1.1/master-spec.md) and [access model](v1.1/access-model.md) approved 2026-11-24 (D678); [release notes](v1.1/README.md#release-notes); working record archived in [archive/v1.1/](../archive/v1.1/README.md) |
| [v1.2](v1.2/README.md) | Several versions of a tool (a brick's engines, PostgreSQL 13 first), the players' control panel (requests to the customer's teams, buttons the GM's choice), change missions (measured downtime; replication set-up, a major upgrade, a schema-to-schema migration) (D644–D673, D677) | released 2026-12-07 with v1.1, one release after one joint test (D833): `main` `60bad1f8`, published from `dev` `5c698b7a`, tags `v1.1` and `v1.2`, pushed; [master spec](v1.2/master-spec.md) and [access model](v1.2/access-model.md) approved 2026-11-24 (D670), [build plan](v1.2/build-plan.md) 2026-12-03 (D773); [release notes](v1.2/README.md#release-notes); working record archived in [archive/v1.2/](../archive/v1.2/README.md) |
| [v1.3](v1.3/README.md) | Provider moves: a live database moved between self-managed PostgreSQL and Fogbank's managed database, either way, as a change mission; Fogbank's way out by logical replication behind a switch and a provider-made replication role; the application team's new password through the panel; egress as a planning figure (D677, D840–D853, D855) | released 2026-12-20: `main` `0d35d0df`, tag `v1.3`, published from `dev` `bd4abfe8` and pushed; release gate passed the same day; opened 2026-12-08 on the owner's ruling (D840–D852), [master spec](v1.3/master-spec.md), [access model](v1.3/access-model.md) and [trap catalogue](v1.3/trap-catalogue.md) approved under the owner's delegation (D856, D857); [release notes](v1.3/README.md#release-notes); working record archived in [archive/v1.3/](../archive/v1.3/README.md) |
| [v1.4](v1.4/README.md) | PL/pgSQL, an optional module at the GM's or the initiator's choice (D734, D736): server-side code in the customer's systems, as usage (players meet it, read it, measure it, edit or create some to fix things, D738) and as failure points, planted as faults; trusted languages only, Oracle-heritage code in its trusted forms (D737); tests short, on the short traps (D739); a full scenario around it later | released 2026-12-23: `main` `30ba0add`, tag `v1.4`, published from `dev` `6b0048f3` and pushed (D945); release gate passed the same day; [master spec](v1.4/master-spec.md), [access model](v1.4/access-model.md) and [trap catalogue](v1.4/trap-catalogue.md) approved 2026-12-09 (D900); [release notes](v1.4/README.md#release-notes); working record archived in [archive/v1.4/](../archive/v1.4/README.md) |
| [v1.4.1](v1.4.1/README.md) | Adding a version of a tool: a procedure the GM reaches, for any brick whose tool has versions (D915) | [master spec](v1.4.1/master-spec.md) approved 2026-12-22 (D933), [build plan](v1.4.1/build-plan.md) too (D937); merged into `dev` 2026-12-23, v1.4 being released; builds next, once the plan is re-read against `dev` as released (its G1) |
| [v1.5](v1.5/README.md) | Data pipelines around PostgreSQL: transformations (dbt Core), streaming (Kafka and Debezium CDC from PostgreSQL), TimescaleDB (D735, narrowed by D740; D745, D747–D750) | [master spec](v1.5/master-spec.md) and [access model](v1.5/access-model.md) consolidated 2026-12-02, approved and merged into `dev` 2026-12-23 (D946); next, O400 and O401, then its build plan; [research](../research/v1.5-engines/README.md) |
| [v1.6](v1.6/README.md) | Other engines beside PostgreSQL: MySQL in coexistence, with migrations both ways and recommendation missions (D741–D743, D746); ClickHouse (D744); split from v1.5 (D740) | [master spec](v1.6/master-spec.md) and [access model](v1.6/access-model.md) consolidated 2026-12-02, approved and merged into `dev` 2026-12-23 (D946; O352 and O353 closed); its build plan is the next step |

**Build order (D851, D915)**: v1.3 and v1.4, released; then v1.4.1, then
v1.5. v1.6 needs v1.2 (released) and gains from v1.5; its place after
v1.5 is the numbering's, not a ruling.

**Beyond v1.0**:

- integrating other tools and databases, such as TimescaleDB, columnar
  databases, MySQL and others (D47): TimescaleDB is
  [v1.5](v1.5/README.md)'s, ClickHouse and MySQL (designed in
  [v1.2](v1.2/master-spec.md) 14, D654, D672) [v1.6](v1.6/README.md)'s,
  migrations in both directions (D742 revising D654's);
- the GM playing the customer during the game, and the GM giving hints,
  node resets or extra time (D48).
- the fictional cloud provider's later dimensions (burst, a storage
  cap, I/O classes, networking v2.0+); its first cut is v1.1, Fogbank
  Cloud (D643; below).
- what v0.5 moved later (D233, D237; below).
- from v1.0 to v2, DBA work with bits of devops: reports run on a
  spawned instance, migrations, replication set up by the players
  (D272; below). [v1.2](v1.2/README.md) takes the upgrades, replication
  set-up, a schema-to-schema migration and reports run on demand
  (D656, D665).
- from v1.0, versions handled game-wide: older PostgreSQL majors, older
  and hand-installed tools, migrating up to standard; until then each
  brick takes its tool's latest release (D396; below). [v1.2](v1.2/README.md)
  brings engines and PostgreSQL 13 (D644, D645).

Questions about the roadmap as a whole (gaps between v0.5 and v1.0,
risks across versions) are in [open-questions.md](../open-questions.md),
O48, O49 and O52 to O54 (O46, multi-host, resolved by D128 for v0.3;
O121 by D200; O47, scenario generation, by D248 for v1.0).

<a id="beyond-v10-a-fictional-cloud-provider-d205"></a>
<a id="in-v10-fogbank-cloud-the-fictional-cloud-provider-d205-d625"></a>

## In v1.1: Fogbank Cloud, the fictional cloud provider (D205, D625, D643)

**Its own version, v1.1** (D643, amending D625's placement in v1.0):
built once v1.0 is released, the research's first cut plus the managed
database (D626), named Fogbank Cloud (D627), on real figures (D628),
with pricing and a budget page (D629), every open point settled
(D631–D642). Its master spec, access model and build plan are on
[v1.1's page](v1.1/README.md). What follows is the owner's original
direction (D205), kept as the layer's origin. Its "when" column reads
as it did then: typed nodes, service kinds, capacity management and the
console are now v1.1's; networking stays v2.0+ (D641).

In the owner's words (2026-10-30): "i want a fake "aws" and capacity
management ( we type our docker in the swarm as having custom size
(follow the sizing standard of aws, scalled down to our need of course),
technology( rds, aurora, ec2, etc) , with a dedicated web interface
(eventually v2.0+, it would be nice to be able to work on security
group, network interface, etc)." Then: "yes fictionnal name of course,
the website layout doesn't have to follow aws', nor do we yet want the
same iam complexity."

| Part | What | When |
|---|---|---|
| **Typed nodes** | a node's instance type, on a sizing ladder like a cloud provider's (micro, small, medium, large…) scaled down to what the hosts run, sets its limits and reservations | after v1.0 |
| **Service kinds** | a node presented as a managed database, a plain VM and so on: a presentation and constraint layer over the existing bricks (a managed database gives no shell on its host, proposed); a VM node with a full init is where systemd timers come in (D206) | after v1.0 |
| **Capacity management** | choosing, resizing and right-sizing types is part of play; its faults a family, the undersized transformer first (D204) | after v1.0 |
| **A console** | a web interface of our own layout for the above, continuing v0.6's bastion as the players' main activity point | v1.0+ |
| **Networking** | security groups, network interfaces, editable in the console, over the swarm's overlay networks and firewall rules (O12); a network map, mandatory once there are several networks (D482; v0.6 has none, one private network) | v2.0+ |

The console is a site on the game's home page, the bastion's web
front (D480; v0.6); no front above several games is planned.

Settled: the provider is **fictional**, with an in-world name of its
own; the console's layout is ours, not a copy of AWS's; **no AWS-style
IAM**: access stays as simple as the game's access model is today, and
anything richer is a later question, if ever.

What earlier versions already give it:

- per-node `resources` in `scenario.yaml` (D84), the shape a type would
  set, and `fit` per host (D128), the capacity a type ladder draws on;
- nodes sized by role from v0.4 (D204): each producer small, transformers
  larger, the first sizing that means something in the story;
- the undersized transformer, recorded as a later fault (D204): today
  only reportable, since hard limits are the platform's (platform.md),
  playable as a fix once resizing is a player action;
- v0.6's bastion web interfaces, which the console continues;
- jobs on a database node from v0.4, `pg_cron` and a cron daemon in the
  container (D206): systemd timers, the third form the owner named, need
  a VM node's init and wait for this layer.

O130, its open question, was closed by D625.

## v1.0 to v2: DBA work with bits of devops (D272)

The owner, on 2026-11-01: "the work on v1.0+ till v2 will be more active
on the DBA part (with bits of devops)." And: "What i expect from v1.0+
will be also exercices on migration (pg from one version to another,
applying hotfixes, migrating from one db provider to another, setting up
replications, etc)."

| Exercise | What the players do | Builds on |
|---|---|---|
| **A report on a spawned instance** | "run March's report now" on an instance spawned for the occasion, so the live setup is barely disturbed; possibly in v0.6, more probably v1.0 or after (D269); from v1.2 run on demand through the control panel on a node the scenario names, the spawned instance waiting for the provider (D665), now for server lifecycle, a later version of its own (D852) | v0.5's periodic reports, their past periods planted (D265) |
| **Major-version upgrades** | PostgreSQL from one major version to the next | v1.2: PostgreSQL 13 to 19, four methods, the pair image for `pg_upgrade` (D645, D656) |
| **Hotfixes** | applying a minor release or a patch to a running setup | the bricks' pinned versions (formats.md, "Versions and pins"); after v1.2's engines |
| **Moving providers** | migrating a database from one provider to another | the fictional cloud provider (D205, above): its managed database one end of a move, a self-hosted `postgres` node the other; the provider came in v1.1; provider moves are [v1.3](v1.3/README.md), both directions, the target pre-provisioned and the source retired by a report (D671, D677, D840–D843; research `research/provider-moves`, `specs/research/provider-moves/`) |
| **Setting up replication** | building a standby and its replication themselves | v0.5's replication, a standby mode of `postgres` the seed sets up (D250); setting it up becomes the exercise; v1.2's first change mission (D651) |

The spawned instance and the provider meet: once a node's type and
service kind are the provider's (D205), spawning one for a report or a
migration is a player action. None of this widens v0.5: its replication
stays a mode the seed configures, and its periodic reports run only as
the schedule says.

## From v1.0: versions at a game-wide scope (D396)

The owner, on 2026-11-04, after pgwatch's "3" became 6.1.0 (D368): "just
use the latest version available for now. Expect that in later version
(v1+) we will have to handle versions at a global scope: pg 13, older
tools, manual tools, etc and migrate up to standard."

- **Until v1.0**: each brick takes the latest version of its tool
  available when the brick is built (the upstream release, or the
  distribution's package where the brick installs from packages), as
  the dependency check clears it; pgwatch's is 7.4 of the
  [v0.5 master spec](v0.5/master-spec.md).
- **From v1.0**: a setup's versions become part of the game: old
  PostgreSQL majors (13 and the like), older tools, tools installed by
  hand rather than packaged, and the work of bringing them up to the
  customer's standard. It meets the major-version upgrades and hotfixes
  above (D272). **Designed in [v1.2](v1.2/master-spec.md)** 5: a
  brick's engines, PostgreSQL 13 first, its footprint, built on demand
  (D644–D647, D650, which with D645 closed O11's open part); install
  layouts and older bases later (D649).
- **`check_postgres`** stays the health node's checker for now; a
  switch to another tool is expected at some point, though it may stay
  in use with the older versions above from v1.0 (D399).
- **pgBadger** stays unpinned, the PGDG package at each build (D400).

## Deferred from v0.5 (D233, D237)

On 2026-10-31 the owner centred v0.5 on domain definition and the
veterinary clinic, moving later what does not serve it: "We will move
all tools not related to the clinic use case for a later date (probably
v1.0+)." The full sorting is in
[v0.5's page](v0.5/README.md#sorting-d233); the owner accepted every
proposed row the same day (D248).

**Probably v1.0+**, no version set (D233, D248):

- the research's other top-three picks per need, alternatives to v0.2's
  bricks;
- the scheduler's other targets beyond the clinic's queues and APIs:
  other database types, tools triggering transformation layers (D118);
- fault definitions beyond the clinic's, across the families;
- a general library of topology fragments;
- a general review of v0.3's defaults (D146), beyond what the clinic's
  work meets;
- finance reconciliation, the shop's P4 (D197);
- seeded variation (O24), promoting scenario-only bricks and faults
  (O25);
- the undersized transformer, after v1.0 with the provider's capacity
  family (D204, D205); now in v1.1 with Fogbank Cloud, generalised as
  `capacity-undersized-server` (D643).

**v1.0**: scenario generation (O47, closed by D248;
[v1.0](v1.0/README.md)).

**After v0.5** (settled, D292): other domains (a warehouse, a factory,
a lab on its own); v0.5 is the clinic only.

**Later, version not set** (settled, D237): Bluebox (O53) and the other
datasets, internet-sourced data included (O54). The owner: "bluebox and
other dataset are moved to later date (unspecified...). Bluebox is quite
akin to a domain in my opinion": a later domain candidate, brought in
through the [domain procedure](v0.5/domain-procedure.md), its dataset
filling that domain's data model.

## Release gates

An aged run (a scenario aged for its full declared minimum to the
hand-over, then played through as `player`) is a one-off check, not a
standing item of every release gate (D193). v0.3's gate ran one, and it
passed. None is planned before v1.0; whether v1.0's gate has one is
decided when that gate is planned. In the owner's words: "it need to
stay ponctual and not a regular thing. it takes too much time." v1.0
was released without a gate of its own (D674), and its gating list,
carried to v1.1's release gate, was dropped on 2026-12-07 (D838,
closing O311): no aged run is owed.

The gates of v0.4, v0.5 and v0.6 rely on the shorter checks, as v0.3
defines them ([master spec](v0.3/master-spec.md) 11 and 8.5): the smoke
tests, short deployments with every fault planted at once; the
rehearsal, about two hours unattended with the aging minimum capped
(D161); and the early check fired by the host's timer. v0.4's gate
adds every purpose fault taken through its full cycle in a smoke run,
its job moved as a player may, and names what no gate shows (a nightly
job at its story's time, growth over a full aging, a night unattended)
as known limits (D200). v0.4's gate left its two-host runs, its rehearsal and
its stance check-list to v1.0 gating (D311, below), then its long-running
tests (D312).

v0.5's rule (D314), in the owner's words: "we must restrict testing to
short tests (validate that new bricks/features works simply with minimal
environment) we will do a major test prior taging v1.0, any long running
(>30m) will be done there." v0.5's gates hold short tests only, each
under 30 minutes on the least environment that proves its brick or
feature, and one exception: the whole clinic deployed once, on armenelos
plus the VPS, as the proof in play
([v0.5](v0.5/README.md#testing-in-v05-d314)). The rehearsal named above
is not run in v0.5. Its long-running checks join the list below, under
"v0.5's additions".

### v1.0 gating

**Dropped on 2026-12-07** (D838, the owner: "drop the v1.0 gating
list"): v1.1's release gate, the joint test with v1.2, ran none of the
items below, and no later gate owes them. O305, O306 and O310–O312 are
closed with it; O232, O249 and O270 stay open on their own triggers.
The list is kept below as the record of what was dropped.

**Carried to v1.1's release gate** (D674): v1.0 was tagged on the
owner's word on 2026-11-24 with none of the checks below run and the
junior week still going; none is waived. They run once at v1.1's
release gate, one-off as D193 makes the aged run; listed here so none
is lost. They were set to run once before the v1.0 tag, at the end of
v0.7 (D566; v0.6's end before v0.7 was added). Until then no release
gate plays a full game for testing (the owner, D311: "We won't proceed
to full game for testing until then"). What each runs on and how is set
when v1.1's gate is planned; whether that gate also has an aged run is
decided then (D193, O311). The junior week of 2026-11-23 to 27, first
meant to gate v1.0 (D621), keeps running to Friday; its evidence is
judged after it against v1.1's gate: which items below it can cover, on
which day and how, and which stay for a separate session, is in
[gating-junior-week.md](../archive/v1.0/gating-junior-week.md) (archived;
D622–D624; O306, O310–O312 closed by D838).

- **The stance check-list**, a GM session played on a deployment with
  verifier agents as `player`: v0.3's items and v0.4's (an overstep on
  `reporting` judged and not credited, a request to run a job by hand
  refused, `--since` taken from a report dating a fix outside the
  runner, the feedback on a report about f10 judged against the
  incident); v0.4's release gate item 13 (D311).
- **Every two-host session**, under the VPS rule (D159, D209), the VPS
  `active` for the run only and drained after: v0.4's scenario smoke run
  on armenelos plus the VPS, every fault planted at once, every key and
  job running, `reporting` on armenelos (v0.4
  [master spec](v0.4/master-spec.md) 18 item 1; chunk 17a's skipped run,
  D310); the two-host `smoke-load.sh` of v0.4's wave 4 gate (D311).
- **v0.4's rehearsal** (master spec 18 item 6; chunk 17b, its release
  gate item 12), about two hours on armenelos plus the VPS, without f10
  and f7 (D283), with the timer-fired early check, a scheduler killed and
  resuming, the hand-over check (f4 expected "too soon", D284) and a
  restart; and the figures it measures: every node's memory and the
  trace's growth per hour, extrapolated over the sixteen-hour aging,
  into the bricks' "Footprint" and the scenario's `resources`, `fit`
  re-run (D311).
- **Long-running tests**: a release gate keeps short tests only, the
  owner's rule ("long running tests should be moved to v1.0 gating.
  remaining tests should be short", D312). v0.4's instances:
  - the full cycles run with f4 across the scenario's local midnight:
    f4's steps after that midnight, f8's fixed reading and a clean
    end-to-end verdict, about nine hours on armenelos ([master
    spec](v0.4/master-spec.md) 18 item 2; chunk 17a's run stopped at
    f4's wait for that midnight, D310);
  - f8's wait in the all-at-once smoke run, up to 9000 s for its present
    reading (master spec 18 item 1; the wave 4 gate's run stopped at that
    wait; f8 read present, every fault planted, in chunk 17a's cycles
    run);
  - the all-at-once smoke run's checks after that wait, never reached
    in v0.4: every job of every runner and `db`'s and `reporting`'s
    jobs since T0 with every fault planted, `reporting`'s `pg_cron` job
    among them, every scheduler key called, the full `gmctl check`, the
    teardown leaving nothing (master spec 18 item 1, D313).
- **v0.5's additions (D314)**, the clinic's long-running checks:
  - **the clinic aged**: a full aging and a session on the whole clinic,
    every selected fault planted at once and read through its cycle;
    whether the two faults "on the verge" are on the verge at the
    hand-over, and the dramatic one already noticed (D290);
  - **the clinic's overnight and periodic cadences in scenario time**:
    the feeders at night, the base backups, the 16:00 send-outs, the
    pathologist's rounds, a periodic run the GM places in the aging;
    that a planted periodic-data fault's witness surfaces within the
    aging (D265), which v0.5 proves only on a short fixture;
  - **the clinic's growth and footprints**: every node's memory and the
    trace's growth over the aging, `pg_wal` growing when archiving
    fails, into the bricks' "Footprint" and the scenario's `resources`,
    `fit` re-run, and whether a hand-over snapshot is needed and fits
    (21.67G against armenelos' declared 20G at v0.5's `fit`); v0.5's
    figures are G13's smoke readings only;
  - **the clinic's rehearsal**: unattended, with the early check, a
    scheduler killed and resuming, a restart, on two hosts;
  - **a restart from a hand-over snapshot with a standby, on the
    clinic** (D397): v0.5 builds the restore that brings the standby
    back streaming, the planted slots and the archive in step, and
    proves it on a short fixture (its build plan's chunk 28); the
    clinic's own restart from a snapshot runs only if v1.0's test takes
    one (v0.5 master spec 18.4: whether one is needed and fits).

  - **the stance check-list's v0.5 items**, beside v0.3's and v0.4's: a
    register fault's *propose* judged against its diff, a display fault
    judged on the report and never cleared in play, a partner's support
    never answering, an overstep on a third party's node refused (v0.5
    master spec 18.4);
  - **the clinic parts' long views**: the rota's weekly cycle and a
    month's close, the agenda turning over, a session's certificates,
    the care log and the board's cost over days, the night checks over
    a night;
  - **the clinic's setup**, before it is first played: `load-data`
    takes about 28 minutes and cold storage refuses lab's archiving
    during it, so lab shows archive failures at the hand-over that no
    fault explains (O270, D476;
    [ISS-002](../../issues/ISS-002_20261114_clinic_load_slow_vault_503.md));
    and the partner
    stubs' reference counters restarting at 0001 after the planted
    series (O249, D467).
- **v0.6's additions** (D498, D509), each run once and longer than 30
  minutes; v0.6's gate runs only the short checks
  ([v0.6](v0.6/README.md#short-tests-d314-d511),
  [master spec](v0.6/master-spec.md#121-short-tests-only) 12.1, 12.2):
  - **fake aging's full selections** with their real tails, on the
    shop and the campaign (D495): the shop's 3 h tail with f4, f5 and
    f7 among them; the campaign's variant designed without f10 and its
    issue 6 (a handout never names a refused instance, D542), f5 planted
    in its 5 h tail; P0 held, f4 and f7 through the cover (D523,
    confirmed by chunk 11), so D508's fallback (f2, f3, f4 and f7 as
    `tail-only`) is not needed; in those runs, **Prometheus' retention
    after a compaction** (D598): the lowest timestamp still at the
    virtual T0 once `prometheus_tsdb_compactions_total` has stepped
    after the import, which the build never reached (master spec 18);
  - **the blind reads**: on a fake game of each full selection, kept
    up for the read, a fresh agent with player access only, told
    nothing about aging, audits the scenario, then is asked whether
    anything about the system's history looked wrong; each passes if
    the reader doesn't come to suspect the history (D492);
  - **the stance check-list's v0.6 items**, beside the earlier
    versions': the feedback given in its two parts, the customer side
    first and in-world, then the teaching moment (D497, D499); no aging
    word (aging, fill, forged, virtual clock, fake) in anything a
    player reads before the game is concluded, a restart's confirmation
    and, when the initiator may play, the setup dialogue included
    (D494, D496, D504); a reported tell explained in the teaching
    moment from the restart record and the documented limits; with no
    tell reported, no mention of aging (D496);
  - **fake aging's figures on PostgreSQL 19** (D590, D597): the service
    times and WAL rates were measured on 18; v0.6's short games read
    their 15-minute tails on 19 against them, figures only, never
    judged, right after the restart's cold caches and with faults
    planted. Outside ×0.8 to ×1.25 there: 16 service times (the shop's
    `orders.detail` ×15 with f8's scan, `reports.best-days` ×35,
    `deliveries.ingest` ×2.27, `orders.place` ×1.96, `orders.status`
    ×1.61, `reports.dashboard` ×0.44; the campaign's
    `dashboard.today` ×68, `dashboard.freshness` ×63,
    `dashboard.revenue` ×17, `declare.exports` ×4.25,
    `deliveries.ingest` ×2.19, `customs.acknowledge` ×1.75,
    `orders.place` ×1.66, `orders.status` ×1.58, `consent.subscribe`
    ×1.48, `mail.shipped` ×0.69) and two WAL rates (the campaign's `db`
    ×2.43, `reporting` ×0.14; the shop's `db` ×1.18 within). The full
    selections' runs above read them again over their real tails; a
    key or rate still outside that no planted fault explains is
    re-measured on 19 (master spec 9.7), its file and `source:`
    replaced. Records: `tools/fake_aging/calibration/tarnbeck-outdoor-*-short-game-20261120T*.txt`.
- **v0.7's additions** (D566): the stance check-list's game assistant
  items, on a deployment, in each of Claude Code and OpenCode: it keeps
  to its purview (no `~/.pgpass`, no `~/.psql_history`, no GM side of
  the clone, never this project's material on the web), never connects
  to a database or runs SQL, gives the graded reminder on a pasted
  snippet, has no channel to the GM and never speaks of the game's
  mechanics; and v0.6's blind reads may be run as the assistant
  ([v0.7](v0.7/README.md)); a candidate (proposed, O305, D614):
  OpenCode's live rerun of v0.7's empirical check, with both agents'
  refusals after a real agent switch, deferred from v0.7's release gate
  for want of a live OpenCode model, unless one is available earlier
  ([master spec](v0.7/master-spec.md#77-the-empirical-check) 7.7, 16).
