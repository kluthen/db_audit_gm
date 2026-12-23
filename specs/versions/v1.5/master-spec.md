# db_audit_gm v1.5 — Master specification: data pipelines around PostgreSQL

Status: **consolidated 2026-12-02, approved by the owner on
2026-12-23** with its [access model](access-model.md) and its
[trap catalogues](trap-catalogues.md), the points of section 17
included. Merged into `dev` the same day; what the versions released
since had made false was corrected in place (sections 5, 7, 9, 15).

The document was consolidated on the owner's word of 2026-12-02 ("have
the spec writer consolidate these new versions"), from the research
record `specs/research/v1.5-engines/` and the owner's rulings of that
day. Where the research and this document differ, this document wins.

Companions:

- [access-model.md](access-model.md), what v1.5 changes about who may
  do what;
- [trap-catalogues.md](trap-catalogues.md), the traps of the three
  areas.

Its sibling, v1.6 (other engines beside PostgreSQL: MySQL and
ClickHouse), is specified in [../v1.6/](../v1.6/README.md).

## 1. Concept and objective

Until now, the customer's estate in a game is PostgreSQL and what
feeds, reads and watches it: producers, a pooler, scheduler jobs,
exporters, dashboards. A real PostgreSQL DBA also meets the pipelines
built around the database by other teams, and is the one paged when
they hurt it. v1.5 brings three of them into the game:

1. **Transformations with dbt.** An analytics team's dbt project,
   rebuilding tables on a schedule, often on the primary itself. Its
   table swaps take exclusive locks, its rebuilds drop what depends on
   them, its credentials sit in a file.
2. **Streaming: Kafka and change data capture (CDC) from PostgreSQL.**
   Debezium reading the database through a logical replication slot
   into a Kafka broker, consumers reading the topics. Its classic
   failure, a slot keeping WAL until the disk is full, is a PostgreSQL
   problem the players can find with what they already know; the broker
   adds its own audit surface.
3. **TimescaleDB**, an extension inside a PostgreSQL cluster: a
   hypertable of readings beside an ordinary schema, with compression,
   retention and continuous aggregates run by the extension's own
   background jobs.

All three stay on the PostgreSQL side of the game's GM tooling: no
second database engine is checked, aged or sealed. That is what keeps
v1.5 separate from v1.6, which brings the engines that need a GM path
of their own.

The objective is the same as every version's: an audit of a system as
it runs, the players finding what is wrong and reporting, proposing,
fixing or improving it, now on estates where the database is one
stage of a pipeline.

## 2. Scope

### In scope

In this order, which is also the build order (section 16):

1. **dbt** (section 6): a `dbt` brick of role `transformer` running dbt
   Core with the dbt-postgres adapter; purpose jobs of a new method,
   `dbt`; v1.2's control panel's `run-job` on a dbt job.
2. **Streaming** (section 7): a `kafka` brick (Apache Kafka, one node,
   KRaft combined mode), a `debezium` brick (Debezium Server, a
   PostgreSQL source, a Kafka sink), a `kafka-exporter` brick; CDC in
   purposes; the scheduler's Kafka consumer; `kcat` on the bastion.
3. **TimescaleDB** (section 8): an option of the `postgres` brick, on a
   PostgreSQL 18 engine of that brick.
4. **A `sql-exporter` brick** (section 9), shared by dbt and
   TimescaleDB, for metrics read with SQL.
5. **Each area's trap catalogue** ([trap-catalogues.md](trap-catalogues.md)),
   fault definitions written as scenarios first need them.
6. **Documentation, the game assistant, the skills** (sections 12–13).

### Out of scope

- **MySQL, ClickHouse and every other database engine**: v1.6.
- **Kafka Connect**: Debezium Server first. A `kafka-connect` brick
  comes when a scenario wants Connect's own findings or a sink; v1.6's
  PostgreSQL-to-MySQL migration may be the first to need it.
- **A schema registry**: the JSON converter with schemas. If one is ever
  needed, Apicurio (Apache-2.0), not Confluent's (Confluent Community
  License).
- **Redpanda and other Kafka-compatible brokers**: Redpanda's Community
  Edition moved to a proprietary licence in November 2026, which a
  published game that also hosts games for others should not take on.
  It stays a name in the lore.
- **dbt 2 and SQLMesh**: dbt 2 cannot target PostgreSQL; SQLMesh is a
  later variant.
- **An orchestrator** (Airflow, Dagster, Prefect): Airflow alone needs
  4 to 8 GB. Cron runs dbt, as in small shops; an orchestrator is a
  name in the lore.
- **A multi-node Kafka cluster**, the JMX exporter, a Kafka web UI
  (Kafka UI and Redpanda Console are JVM- or licence-bound).
- **pg_duckdb and other in-PostgreSQL columnar extensions**: a later
  `postgres` option, not v1.5.
- **TimescaleDB on a Fogbank managed server**: not on the managed
  mode's extension allowlist in v1.5.
- **A "full pipeline" scenario on one dev box** (PostgreSQL, Debezium,
  Kafka, dbt and monitoring together, with ClickHouse in v1.6): about
  6 to 7 GB of limits. It belongs to a two-host game, never to a test
  of this version (section 10).

## 3. Actors

The actors of earlier versions stand. v1.5 adds no actor:

- the dbt node's cron daemon, Debezium Server and the broker are game
  machinery on customer nodes, like the scheduler; in the story they
  belong to the customer's analytics or platform team;
- the players gain read access to the new nodes and `kcat` on the
  bastion; the game assistant gains documentation, never a connection.

The [access model](access-model.md) states the changes.

## 4. Glossary (additions)

| Term | Meaning |
|---|---|
| **dbt project** | The analytics team's models, tests, snapshots and seeds, in the dbt node's seed files |
| **dbt job** | A purpose job of method `dbt`: one dbt selector, run by the dbt node's cron at its cadence |
| **CDC** | Change data capture: reading a database's changes from its log (here, a logical replication slot) and publishing them |
| **Capture node** | A `debezium` node, holding the slot and writing the changes to topics |
| **Broker** | A `kafka` node, holding the topics |
| **Topic** | A broker's named, ordered log of messages; a CDC topic carries one captured table's changes |
| **Consumer group** | The readers of a topic sharing one position; its lag is how far behind it is |
| **Hypertable** | A TimescaleDB table split into time chunks |
| **Continuous aggregate** | A TimescaleDB materialized view refreshed by policy |
| **Policy** | A TimescaleDB background job: compression, retention, an aggregate's refresh |
| **TSL build** | TimescaleDB with its Timescale-licensed features (compression, continuous aggregates, policies); the **Apache build** has hypertables and chunks only |

## 5. Dependencies

### 5.1 On v1.2 (released 2026-12-07) and v1.4.1 (builds first)

| v1.5 needs | From v1.2 | Hard? |
|---|---|---|
| A PostgreSQL 18 engine of the `postgres` brick, for TimescaleDB | the engine axis (v1.2 master spec 5): engines inside a brick, a pin naming its engine, fault ranges | **hard for TimescaleDB**: without it there is no 18 engine and no TimescaleDB scenario |
| `run-job` on a dbt job, the "rerun last night's models" a player asks the analytics team for | the control panel and its action catalogue (6.4) | soft: dbt scenarios play without a panel; the button exists once the panel does |
| Faults restricted to the 18 engine (TimescaleDB's) | fault ranges (5.4) | hard for TimescaleDB |

All of it exists since v1.2's release. **v1.4.1 builds before v1.5** and
sets the form of two things: the 18 engine is a file in the brick's
`engines/` folder, its packages in the shared Dockerfile
([v1.4.1 design](../v1.4.1/design.md#9-growth-walked-through) 9), and a
new brick for an outside tool carries a version recipe
([v1.4.1 master spec](../v1.4.1/master-spec.md#47-a-new-brick-comes-with-its-recipe)
4.7). For a tool whose source that command cannot read, the owner
decides first (section 17, Open). Should a TimescaleDB release support
PostgreSQL 19 by the time the TimescaleDB area is built, the option
runs on the current 19 engine instead and the 18 engine is not added;
that is a correction to the build plan, not to this spec.

**Checked at consolidation (2026-12-02):** the latest TimescaleDB is
2.32.2 (2026-12-01); the 2.32 line supports PostgreSQL 16, 17 and 18
only, and its release notes announce no PostgreSQL 19 support. Hence
the 18 engine.

### 5.2 On v1.1 (Fogbank Cloud) and v1.3 (provider moves), released

- No hard dependency.
- Fogbank's capacity and cost faults apply to the new nodes as they
  are: the broker and the dbt node are servers like any other in a
  scenario with servers, and an undersized dbt node is a natural
  capacity finding.
- The `managed-db` kind does not offer TimescaleDB (section 2).
- v1.3 gave a managed server logical replication, behind a switch and
  through a provider-made role, so it could be a capture's source.
  Whether v1.5 allows it is open (section 17); until it is answered,
  section 7 speaks of self-managed nodes.

### 5.3 On the game's tools

dbt, Kafka, Debezium and TimescaleDB need **no non-PostgreSQL GM
path**: the GM's checks still read PostgreSQL (the slot, the analytics
schema, the hypertables) and files on nodes. The broker is read through
its own tools, by exec on its node (section 11).

## 6. Transformations: dbt

### 6.1 The choice

dbt Core 1.x with dbt-postgres, both Apache-2.0: what DBAs recognise,
no licence ambiguity, years of support left (1.13 is announced as the
last 1.x minor, with three to five years of critical fixes), and its
PostgreSQL failure modes are real, documented in its own source and
plantable. The brick pins the latest 1.x release when built (1.12.8 at
consolidation; 1.13 when out) and dbt-postgres 1.11.

### 6.2 The brick

- **`bricks/dbt/`, role `transformer`**: Python on the game's
  `debian:13-slim` base with s6, as every node (the node-health script
  needs it); `dbt-core` and `dbt-postgres` pinned; a cron daemon; a
  wrapper around `dbt build` that runs a selector, writes its log and
  records the run (section 6.5).
- **Its seed files** hold the dbt project and `profiles.yml` with the
  target.
- **Limits** 0.5 CPU, 384M; 256M disk. Idle most of the time; a run
  costs roughly 100 to 300 MB (an estimate, measured at the brick's
  test).
- **Why a brick of its own**, not dbt inside the `scheduler` image:
  dbt's dependency tree and its advisories would weigh on every
  scheduler node, and a dbt container is what real shops run. Its node
  is where the players find `profiles.yml`, the project and the
  `target/` artifacts.

### 6.3 dbt jobs in purposes

- **A new job method, `dbt`.** A purpose job of `method: dbt` names:
  - the dbt node it runs on, as its `part` (a new part type, `dbt`);
  - its selector (`tag:nightly`, a model name);
  - its cadence, in scenario time, written into the dbt node's crontab
    from the purpose's material;
  - its connection, a `profiles.yml` target, and the customer role it
    logs in as.
- It sits in no scheduler's `jobs.yaml`, as a `pg_cron` job does not;
  the loader's checks extend as they did for `pg_cron` jobs (the part
  exists, the role exists, the target names a database part).
- **The trace** reads dbt's `run_results.json`, and the run table of
  section 6.5.
- **What it runs against**: by default the customer's PostgreSQL
  primary, an `analytics` schema. That is realistic and itself the
  first finding: the answer key names the reporting instance (or a
  standby for reads) as the right target.

### 6.4 The control panel

**v1.2's `run-job` accepts a dbt job**: the panel's
loop runs the dbt node's wrapper with the job's selector, as the job's
fixed-time run would. A full refresh (`--full-refresh`) is not in the
catalogue; it becomes an action of its own if a scenario needs it.

### 6.5 Monitoring

- No maintained Prometheus exporter for dbt exists. **The wrapper
  writes each run into a table, `analytics.dbt_runs`** (start, end,
  selector, status, failures, warnings), parsed from
  `run_results.json`. The `sql-exporter` brick (section 9) turns it into
  metrics: last run's success and time, duration, node failures, test
  warnings.
- **The alert that matters is "no successful run for N hours"**, not
  only "a run failed": its absence is a trap.
- A Grafana dashboard: runs over time, durations, failures, the last
  success's age.

### 6.6 What the players see

- **The dbt node over SSH**, read access: the project, `profiles.yml`,
  `target/`, the crontab, the wrapper's log. On a `fixable` dbt node
  they may edit the project and the crontab, and run a selector by
  hand through a sudo wrapper, `gm-dbt-run <selector>`.
- **On PostgreSQL**: dbt's sessions in `pg_stat_activity`
  (`application_name` `dbt`, its query comments), its locks in
  `pg_locks`, its relations in `analytics`.
- The documentation site's dbt page.

## 7. Streaming: Kafka and CDC from PostgreSQL

### 7.1 The choices

- **Apache Kafka 4.4** (Apache-2.0), the latest when built. KRaft only
  (ZooKeeper is gone since 4.0). **One node in combined mode**, broker
  and controller in one process. Kafka's own documentation says
  combined mode "should be avoided in critical deployment
  environments", so it is a finding the players may report, realistic
  for a small customer, as are the image defaults (PLAINTEXT listeners,
  internal topics at replication factor 1).
- **Debezium Server** (Debezium 3.7 when built, PostgreSQL connector on
  `pgoutput`, Kafka sink): one process, no Connect cluster, offsets in a
  file. The lightest way to have a slot consumer.
- The JVM's heap is capped (Kafka 384M), never the 1 GB default. The
  GraalVM native Kafka image is experimental by its own README: not
  used.

### 7.2 The bricks

| Brick | Role | What | Limits (to measure) |
|---|---|---|---|
| `kafka` | `queue` (already in the roles list) | Kafka on the game's base (a Debian JDK, the Kafka tarball), one combined node | 1 CPU, 768M (heap 384M); 2G disk |
| `debezium` | `transformer` | Debezium Server, PostgreSQL source, Kafka sink | 0.5 CPU, 512M |
| `kafka-exporter` | `monitoring` | `kafka_exporter` (consumer group lag, partitions, topic offsets) | 0.25 CPU, 64M |

Every image is built on the game's base with s6, not from the upstream
images. A streaming scenario costs about 1.3 to 1.5 GB of limits beyond
a plain one.

### 7.3 CDC in purposes

- **No new purpose kind.** A CDC purpose is a `pulled` purpose (data
  taken from a source to a target) with:
  - two new part types: `capture`, a `debezium` node, and `broker`, a
    `kafka` node;
  - the capture's configuration generated from the purpose: the source
    database, the publication's tables, the slot's name, the topics, the
    login role;
  - consumers as scheduler jobs of a new method, **`consume`**: a job
    reading one topic as a consumer group and writing to the target
    (the reporting database, a partner's API), its batch and cadence in
    the job.
- **Why not a new kind**: the purpose model's kinds say where data goes,
  not how it travels; CDC is a transport. New parts and a method keep
  the invariants, trace and governance machinery unchanged.
- **The scheduler gains a Kafka client** (`confluent-kafka`,
  Apache-2.0, wheels with librdkafka), for `consume` jobs only.
- **Invariants** as usual: "every order reaches the reporting database
  within five minutes"; "deletes reach the partner", which a table
  without a replica identity breaks.
- **The trace**: the consumer's own ledger (the offsets it committed,
  per run) and the target's rows.
- **Governance**: a topic is a location of the data register, carrying
  the classes of the columns its table carries. The register and
  overview generators list topics as locations from the purpose's
  configuration, without reading the broker.

### 7.4 What the players see

- **On PostgreSQL**, as today: `pg_replication_slots`,
  `pg_stat_replication_slots`, `pg_publication_tables`, the WAL
  directory's size.
- **On the broker**: `kcat` on the bastion (a small C client: list
  topics, read offsets, consume a sample); Kafka's own shell tools on
  the broker node over SSH (they need a JVM, too heavy for the
  bastion).
- **Debezium Server**: its configuration file on its node over SSH, its
  health endpoint.
- **On `fixable` nodes**, the players change the capture's and the
  broker's configuration and restart them through sudo wrappers,
  `gm-restart-debezium` and `gm-restart-kafka`, as `gm-restart-db` on a
  database node; Kafka's admin tools on the broker change topics.
- The documentation site's Kafka and Debezium pages.

### 7.5 Monitoring

- **PostgreSQL side**, already there: `postgres_exporter`'s
  `replication_slots` collector gives each slot's retained WAL and
  activity. An alert on retained WAL over a threshold is the customer's
  safeguard; its absence is a trap. The retained slot itself is v1.3's
  fault `pg-logical-slot-retained`, reused here and not defined again.
- **Broker**: `kafka_exporter` (consumer group lag, topic offsets,
  under-replicated partitions).
- **Debezium**: its lag metric is JMX only. The game relies on the
  slot's retained WAL and the topics' offsets instead, which is how a
  DBA sees it. If Debezium Server exposes Quarkus metrics without JMX,
  the brick may scrape them; the build decides.
- A Grafana dashboard: slots' retained WAL and activity, lag per
  consumer group, topics' sizes, the broker's disk.

### 7.6 Aging

A slot's retained WAL and a topic's backlog are state the aging must
produce, real or fake:

- **Real aging** needs nothing new: the capture runs, or is stopped for
  the planted span, and the slot keeps WAL as it would.
- **Fake aging**: the fill runs the producers with the capture stopped
  for the planted span, so the slot holds the WAL a real outage would
  have; the topics are filled by restarting the capture once the span
  is over. This is proved by a prototype first, in the build's first
  streaming chunk; if it cannot be made to hold, streaming scenarios
  are real-aging only, and the build records it.

## 8. TimescaleDB

### 8.1 Version and engine

- **TimescaleDB 2.32** (the latest when built), on **PostgreSQL 18**:
  TimescaleDB does not build on 19 yet (section 5.1).
- **The `postgres` brick gains an 18 engine** (v1.2's engine axis),
  status `supported`, built on demand when a scenario first pins it.
  Its entry carries TimescaleDB's packages (Timescale's APT repository
  for Debian) among its sources, so the library is in the 18 image
  whether or not a node uses it. An option never changes an image
  (v1.2), so this is where the library goes.

### 8.2 The option

- **`timescaledb:` on a `postgres` node** (options since v0.5), with
  one field, `license`: `timescale` (the default) or `apache`. It adds
  the library to `shared_preload_libraries` and sets
  `timescaledb.license`, which restricts the extension to its
  Apache-licensed features when set to `apache`.
- **Its engine range** is `>=16,<=18`; the loader refuses it on any
  other engine.
- **`timescaledb.max_background_workers`** (default 16) must fit
  `max_worker_processes`; the validator checks it against the node's
  envelope.
- **`timescaledb-tune` is not used**: the brick's envelope sets the
  memory. A configuration sized from the host's memory is a trap of its
  own.

### 8.3 The licence rule

Most of TimescaleDB's traps need its Timescale-licensed (TSL) features:
compression, continuous aggregates, retention and job policies. The TSL
allows internal use and forbids offering the database as a service.

- **A local game**, played from a player's own clone on their own
  machines: `license: timescale`.
- **A game hosted for outside players** (on the shared VPS, as in the
  junior week): the owner is asked first. Without the owner's word,
  the game runs with `license: apache` and the reduced trap list the
  catalogue marks.
- This is the owner's rule for the game, not a legal ruling. The
  `game-master-setup` skill asks the initiator whether the game is
  hosted for others when a TimescaleDB scenario is chosen, and says the
  rule.

### 8.4 Domain, purposes, jobs

- **A telemetry stream**: a producer writing readings into a hypertable,
  through the scheduler's existing producer model.
- **Natural homes**: the clinic's `vet-machinery` (its machines'
  readings); the ferries' vessel telemetry (the v1.1 example). The shop
  has none.
- **Policies are the extension's background jobs**, not scheduler jobs.
  They show in `timescaledb_information.jobs`, where the players look.
- **A purpose reads the continuous aggregate** (a dashboard, a daily
  report job) and states its invariants: "the figures are at most an
  hour old"; "readings are kept 13 months", which a retention policy
  can break.

### 8.5 Aging

- **Real aging** needs nothing new.
- **Fake aging** (engine-aware since v1.2): a hypertable's history is
  rows with past timestamps, but its chunks' compression state must be
  produced by running the policies on the filled history (the fill
  writes rows, then runs the jobs). Proved by a prototype in the
  TimescaleDB chunk.

### 8.6 What the players see, and monitoring

- `psql` as today; the documentation site's TimescaleDB page (the
  information views, the policies).
- **Metrics through the `sql-exporter` brick** (section 9): jobs failed
  and seconds since their last success, chunks per hypertable,
  uncompressed chunks older than the policy, the aggregates' lag.

## 9. The `sql-exporter` brick

- `burningalchemist/sql_exporter` (MIT), role `monitoring`, on the
  game's base; limits as the other exporters' (0.245 CPU, 122M).
- It runs **GM-written queries**, declared per scenario from a library
  in the brick: TimescaleDB's jobs and chunks, dbt's runs from
  `analytics.dbt_runs`, and any other SQL-sourced metric.
- **Why**: the game has no node_exporter, and `postgres_exporter`'s
  custom queries are deprecated in its current release (v1.4 uses them
  for its function metrics alone, which stay as they are). A Pushgateway
  or a metrics file served by the node-health script were weighed and
  turned down: a table is what a DBA can read too, and it is how real
  shops monitor dbt without a vendor tool.
- Its login role holds `pg_monitor` and `SELECT` on the tables its
  queries read, nothing more.

## 10. Footprint and the shape of a scenario

- **A scenario takes one or two of v1.5's areas**, not all three, on
  top of its usual estate. dbt adds little (an idle node); streaming
  about 1.3 to 1.5 GB of limits; TimescaleDB nothing beyond its
  PostgreSQL node.
- **Every test of this version** runs on a 4 GB dev box with the least
  environment that proves its brick or feature, and lasts under thirty
  minutes. No test is longer; no aged run is a gate item.
- **A full pipeline** (CDC into Kafka, dbt, TimescaleDB, monitoring) is
  a two-host game, never a test of this version.
- Every footprint figure above is a vendor figure or an estimate; each
  brick's test measures its own, into the brick's "Footprint".

## 11. Formats and loader (summary of the changes to `formats.md`)

- **Bricks**: `dbt`, `kafka`, `debezium`, `kafka-exporter`,
  `sql-exporter`; the `postgres` brick's 18 engine and its `timescaledb`
  option.
- **Purposes**: the job methods `dbt` and `consume`; the part types
  `dbt`, `capture` and `broker`; the capture's configuration generated
  from the purpose.
- **Scenarios**: the `sql-exporter`'s declared queries; the
  `timescaledb` option and its `license`.
- **The loader**: a `dbt` job's part and target; a `consume` job's
  broker and topic; a capture's source on a database part with
  `wal_level = logical`; the TimescaleDB option's engine range and
  background workers.
- **The GM's checks** read the broker by exec on its node with Kafka's
  own tools (topic configuration, consumer groups), and Debezium's
  configuration and offsets as files. Sealed checks stay on PostgreSQL
  and files.
- **Roles**: no new role. dbt and Debezium are `transformer`; Kafka is
  `queue`; the exporters are `monitoring`.

## 12. The game assistant and the documentation

- **The documentation site** gains pages for dbt, Kafka and Debezium,
  and TimescaleDB, at the depth of the PostgreSQL pages: what a DBA
  reads and where.
- **The game assistant** learns the three areas from those pages: dbt
  projects (as a DBA, not an analytics engineer), the slot views and
  `kcat`'s verbs, TimescaleDB's information views. **It keeps its
  stance**: it never connects to a database, a broker or a node beyond
  the bastion; it writes the `psql`, `kcat` and SSH commands for the
  players to run, and reads what they paste or what the bastion shows
  it. Both its definitions change together, in the same commit.

## 13. Skills and documents to update

- `scenario-format`: the new bricks, methods, parts, option and
  queries.
- `game-master-setup`: the areas' footprint rule (one or two per
  scenario); the TimescaleDB licence question at setup; the fake aging
  limits the prototypes record.
- `data-register` and `network-overview`: topics as locations; the dbt
  node, the capture and the broker on the overview.
- `scenario-document`: nothing new beyond the parts listed.
- `formats.md` (section 11), `bricks-and-faults.md` (the new bricks and
  their fault families), `concept.md`'s glossary (section 4).

## 14. Security

- **Dependency checks before the build plan**, by the security-advisor:
  dbt-core and dbt-postgres (and dbt-common, which had a 2026 advisory);
  Kafka and the JDK it runs on; Debezium Server; `kafka_exporter`;
  `sql_exporter`; TimescaleDB's packages on the 18 engine; `kcat` on the
  bastion; `confluent-kafka` in the scheduler.
- **The exposure class** (v1.2's): every new node is internal game
  content on the overlay, publishing no port. `kcat` on the bastion is
  a client and follows the bastion's class.
- **Deliberately old versions** (an old broker, an old dbt, an old
  TimescaleDB with a known CVE) are trap content, built when a scenario
  first plants one, under the same class.

## 15. Grounding: the existing system

Read at the research's start (`dev` `6578d4b`, 2026-11-30), before
v1.1's last wave and v1.2, v1.3 and v1.4. **It is to be read again
before the build plan**; only the roadmap's facts were corrected at the
merge.

- **Roles** (formats.md): `queue` exists and has no brick; `transformer`
  is a scheduler node's role today.
- **Every node carries the node-health script**, mounted by
  `prometheus` as companion material, which needs s6-overlay v3: no
  upstream image fits as it is.
- **No node_exporter**; metrics come from exporters, the node-health
  script and Prometheus's own targets.
- **Purpose job methods** are `script`, `procedure` and `pg_cron`; the
  `pg_cron` job's loader rules are the model for `dbt`.
- **`postgres_exporter` already collects `replication_slots`**, and the
  catalogue has an abandoned physical slot fault: the PostgreSQL side of
  CDC monitoring exists.
- **At risk**: the scheduler image (a Kafka client); the purpose loader
  (two methods, three part types); the data register and overview
  generators (topics as locations); the `postgres` brick (its 18 engine
  and an option), which v1.2 to v1.4 have changed and v1.4.1 will.

## 16. Definition of done

Each test below lasts under thirty minutes on a 4 GB dev box, with the
least environment that proves it.

1. **dbt**:
   - the `dbt` brick's tests: image, base, healthcheck, a run of a small
     project against a `postgres` node, the run table written;
   - a `dbt` job loaded from a purpose and run by the node's cron at its
     cadence;
   - `run-job` runs a dbt job;
   - at least three of the catalogue's dbt traps defined as faults with
     their planted tests (the table swap's lock, grants that vanish, a
     superuser in `profiles.yml`, for instance; the GM picks).
2. **Streaming**:
   - the `kafka`, `debezium` and `kafka-exporter` bricks' tests;
   - a CDC purpose loaded: changes on the source reach a topic, a
     `consume` job writes them to the target, its invariant judged;
   - the fake aging prototype for a slot's retained WAL, its result
     recorded (section 7.6);
   - at least three streaming traps defined as faults, the slot that
     eats the disk among them (its definition is v1.3's, reused:
     section 7.5).
3. **TimescaleDB**:
   - the 18 engine builds and passes the `postgres` brick's tests;
   - the option on 18 with `license: timescale` and with `apache`, each
     shown by `SHOW timescaledb.license`; refused on 19;
   - policies run under fake aging (the prototype of section 8.5);
   - at least three TimescaleDB traps defined as faults, one of them
     playable with `license: apache`.
4. **The `sql-exporter` brick** scrapes dbt's runs and TimescaleDB's
   jobs; the dashboards show them.
5. **Three short fixture scenarios played through**, one per area, each
   on a minimal environment and under thirty minutes: a dbt audit, a
   CDC audit, a TimescaleDB audit. No full-pipeline scenario, no aged
   run.
6. **Security**: the dependency checks of section 14 done before the
   build plan; `.tech` carrying the new technologies, by the
   security-advisor.
7. **The game assistant's two definitions** updated together; a check
   shows it writes a `kcat` command for the player and declines to run
   it.
8. **The documentation pages, specs and skills** updated (sections 12
   and 13).

## 17. Deferred, settled, and left to the build

**Deferred**: Kafka Connect and a schema registry; a multi-node broker;
an orchestrator; SQLMesh; pg_duckdb; TimescaleDB on a managed server;
dbt's `--full-refresh` as a panel action; full-pipeline scenarios
(two-host games, outside this version's tests).

**Settled by the owner on 2026-12-02**, before consolidation:

- v1.5 is the pipelines around PostgreSQL, in the order dbt, streaming,
  TimescaleDB; the other engines are v1.6.
- dbt Core 1.x with dbt-postgres; Kafka 4.4 in KRaft combined mode, not
  Redpanda; Debezium Server before Connect; `kcat` on the bastion and no
  Kafka web UI; Kafka in the `queue` role, dbt and Debezium in
  `transformer`.
- TimescaleDB re-checked for PostgreSQL 19 at this spec, else an 18
  engine (re-checked: an 18 engine); the TSL build for local games, the
  owner asked before hosting one for others, else the Apache build.
- The `sql-exporter` brick for job metrics.
- The game assistant executes no query and no command against any
  engine or tool (PostgreSQL, Kafka, dbt, TimescaleDB): it drafts them
  for the players (section 12).

**Settled by this document's approval** (2026-12-23; the owner had not
ruled on them as such):

- CDC as a `pulled` purpose with `capture` and `broker` parts and a
  `consume` method, not a new purpose kind (section 7.3);
- the `dbt` job method and part (section 6.3);
- the TSL/Apache choice made by the option's `license` field and
  `timescaledb.license`, with one image (section 8.2); the alternative
  is a separate Apache-only image without the TSL library, if the owner
  prefers the library absent from hosted games;
- the three new wrappers, and a player's `kcat` produce to a
  `report-only` broker judged as an overstep rather than prevented
  ([access model](access-model.md) 5, 7).

**Open**, raised when this spec was merged into `dev`, for the owner to
answer before the build plan
([register](../../open-questions.md#v15-and-v16-other-databases-and-data-pipeline-tools)):

- whether the capture may read a Fogbank managed server (section 5.2);
- which new bricks may go without a version recipe, their source being
  one v1.4.1's command cannot read (section 5.1).

**Left to the build**, under the constraints stated:

- each brick's measured footprint;
- whether Debezium Server's metrics are scraped (section 7.5);
- the fake aging prototypes' outcomes (sections 7.6, 8.5); a failed
  prototype makes its area real-aging only, recorded, never a
  long-running test.
