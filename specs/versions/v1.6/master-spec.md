# db_audit_gm v1.6 — Master specification: other engines beside PostgreSQL

Status: **consolidated 2026-12-02, approved by the owner on
2026-12-23** with its [access model](access-model.md) and its
[trap catalogues](trap-catalogues.md), the order inside the version
(section 2), the PostgreSQL-to-MySQL migration tool (section 9.3) and
the other points of section 20 included. Merged into `dev` the same
day; what the versions released since had made false was corrected in
place (sections 17, 18).

The document was consolidated on the owner's word of 2026-12-02 ("have
the spec writer consolidate these new versions"), from the research
record `specs/research/v1.5-engines/`, v1.2's MySQL design (v1.2 master
spec 14) and the owner's rulings of 2026-12-02.
Where the research or v1.2's section 14 and this document differ, this
document wins.

Companions:

- [access-model.md](access-model.md), what v1.6 changes about who may
  do what;
- [trap-catalogues.md](trap-catalogues.md): a MySQL estate as it runs;
  MySQL to PostgreSQL (additions to v1.2's catalogue); PostgreSQL to
  MySQL; ClickHouse.

Its sibling, v1.5 (data pipelines around PostgreSQL: dbt, streaming,
TimescaleDB), is specified in [../v1.5/](../v1.5/README.md).

## 1. Concept and objective

Until now, every database in a game is PostgreSQL. Real estates are
plural: a tool that ships on MySQL, a business bought with its own
system, an agency's habit, a history that started on LAMP; an analytics
server beside the primary. A PostgreSQL DBA is expected to find their
way around those too. v1.6 brings two engines into the game:

1. **MySQL, in coexistence.** The customer's estate runs MySQL and
   PostgreSQL side by side, each for its own reason, with flows between
   them. The players audit either engine at the same depth, and the
   flows between them. That is MySQL's default shape in a scenario.
   On top of it, two kinds of mission:
   - **migrations in both directions, carried out**: MySQL to
     PostgreSQL, and PostgreSQL to MySQL, as v1.2's change missions,
     with measured downtime;
   - **recommendation missions**: the customer asks whether to move,
     and "do not migrate" can be the right answer, which a good DBA
     says and argues.
2. **ClickHouse**, the open-source analytics server most often put
   beside PostgreSQL: one server, fed from PostgreSQL, with its own
   audit surface (users, parts and merges, mutations, TTL, memory).

Both need what v1.5 did not: **a GM path for a database that is not
PostgreSQL** (its check account, sealed checks, validator, snapshot,
aging, the data register's and the overview's schema reading). That
one-time cost is shared by the two engines, which is why they are one
version.

The objective: an auditor at ease on an estate of several engines, and
able to carry out, or argue against, a move between them.

## 2. Scope

### In scope

In this order, which is also the build order: MySQL first,
because coexistence and migrations in both directions make it the
centre and the larger half of the version, and it pays for the
non-PostgreSQL tooling ClickHouse then reuses.

1. **The non-PostgreSQL GM path** (section 5), built with MySQL as its
   first engine family.
2. **MySQL in coexistence** (sections 6, 7): the `mysql` brick with two
   engines, 9.7 and 8.4; the `mysql-exporter` brick; the scheduler's
   MySQL driver; MySQL-first domains in the style of real tools;
   purposes across the engines in both directions; MySQL's replication
   (one source, one replica).
3. **MySQL to PostgreSQL** (section 9.2): the `mysql-to-pg` change kind,
   on v1.2's change missions and control panel; the migration-tool
   prototype first.
4. **PostgreSQL to MySQL** (section 9.3): the `pg-to-mysql` change kind.
5. **Recommendation missions** (section 8): the expected recommendation
   in the answer key, `go`, `no-go` or `either`.
6. **ClickHouse** (section 10): the `clickhouse` brick, one server, the
   `warehouse` role; data from PostgreSQL by a purpose job, or from
   Kafka where the scenario has v1.5's streaming.
7. **The trap catalogues** ([trap-catalogues.md](trap-catalogues.md)),
   fault definitions written as scenarios first need them.
8. **Documentation, the game assistant, the skills** (sections 14–15).

### Out of scope

- **MariaDB** as a brick of its own: out, as v1.2 ruled. A "MariaDB is
  the same thing" claim stays a recommendation seed, judged on the
  report.
- **A MySQL 8.0 engine**: Oracle ships no Debian 13 build; 8.0 is past
  its end of life. A seed that needs one waits.
- **Group Replication, InnoDB Cluster, MySQL Router**: three members and
  a router, too heavy for the footprint.
- **A Fogbank managed MySQL** (v1.1's `managed-db` kind on the `mysql`
  brick): a later version.
- **ClickHouse replication and Keeper**: later, as a scenario option
  once footprint allows.
- **pg_duckdb, DuckDB as a server, Trino, object storage, PeerDB**:
  not v1.6. A `.duckdb` file is at most a governance artefact (a trap).
- **The real applications** (WordPress, Matomo, osTicket and the like):
  not shipped. The game writes small schemas and producer streams in
  their style.
- **XtraBackup** and **MySQL Shell on the bastion**: not shipped (an
  extra pin per engine; a large client).
- **Tests over thirty minutes**, and scenarios of more than two areas
  on a dev box (section 12).

## 3. Actors

The actors of earlier versions stand. v1.6 adds no actor. The
customer's teams (the application team, the agency that built the
storefront, the vendor of the acquired system) are in-world names for
the control panel's machinery, as in v1.2. The
[access model](access-model.md) states what changes.

## 4. Glossary (additions)

| Term | Meaning |
|---|---|
| **Coexistence** | A customer estate running more than one database engine, each for its own reason, with flows between them |
| **Engine family** | What a database brick speaks: `postgresql`, `mysql` or `clickhouse`; the GM's tools dispatch on it |
| **Cross-engine purpose** | A purpose whose source and target are on different engine families |
| **Expected recommendation** | On a plan-only change, what a good DBA advises: `go`, `no-go`, or `either` with the reasoning that must appear |
| **Wrong call** | A move a customer wants that a good DBA advises against; its expected recommendation is `no-go` |
| **`mysql-to-pg`**, **`pg-to-mysql`** | The two cross-engine change kinds |
| **Warehouse** | The role of an analytics server (ClickHouse) |

## 5. The non-PostgreSQL GM path

The GM's side assumes PostgreSQL today: the brick id `postgres` is
literal in about a dozen call sites; the check role `gm_check` and
sealed checks connect with `psql`; `check_postgres` runs on the health
node; fake aging, the data register's and the overview's generators
read schemas through `psql`; the scheduler drives PostgreSQL only.

- **Engine family.** A database brick declares
  `technology.family` (`postgresql`, `mysql`, `clickhouse`). The tools
  find a database node by its role and family, never by the brick id.
  v1.2's one-time removal of literal majors (v1.2 master spec 5.8) is
  extended to the brick id.
- **Per family**, each tool gains a driver behind one interface:
  - **the GM's check account**: a reserved login per database node
    (`gm_check` on MySQL, with `max_user_connections` and the reserve
    MySQL offers through its admin port; a `gm_check` user on
    ClickHouse with a settings profile), created at the seed, never
    visible to players beyond what the earlier model allows;
  - **sealed checks**: a check names its family; the runner connects
    with that family's client;
  - **the validator and wrappers**: the soft settings checked against
    the envelope per family (`my.cnf` fragments; ClickHouse's
    `config.d` and `users.d`);
  - **snapshot**: MySQL by a brief stop and copy of the data directory
    (or `CLONE`, chosen at the brick's build); ClickHouse by
    `BACKUP ... TO Disk` at a stop point, or stop and copy, chosen at
    the brick's build;
  - **aging** (section 11);
  - **the data register and the network overview**: schema reading per
    family (`information_schema` on MySQL, `system.columns` on
    ClickHouse);
  - **the scheduler's drivers**: PyMySQL (pure Python) and
    `clickhouse-connect` (Apache-2.0, over HTTP), beside psycopg.
- **The health node** checks MySQL and ClickHouse with the node-health
  script's per-node probe and their exporters' `up`, not with
  `check_postgres`.
- **This is the version's largest one-time cost.** It is built with
  MySQL, the first engine family that needs it, and reused by
  ClickHouse.

## 6. MySQL: the brick

The design of v1.2 master spec 14 stands, carried on here.

### 6.1 Engines

| Engine | Status | Built | Why |
|---|---|---|---|
| **9.7** (LTS, GA 2026-04) | `current` | yes | the latest LTS; the owner's rule of the latest version |
| **8.4** (LTS) | `supported` | yes | the line most real estates and migrations start from; `mysql_native_password` exists there, off by default |

- `technology.default_engine: "9.7"`. An upgrade cannot skip an LTS
  (8.4 to 9.7 to 28.4), which is scenario content.
- **No 8.0 engine** (section 2). Calendar-numbered innovation releases
  are not shipped.
- Installed from Oracle's APT repository on the game's
  `debian:13-slim` base with s6, pinned per engine. Licence GPLv2, the
  client libraries under Oracle's FOSS exception: no constraint for the
  game.

### 6.2 The node

- **Role `database`, family `mysql`.**
- **Limits** 1 CPU, 1G; reservations 0.5 CPU, 512M; 2G disk. A small
  instance (`innodb_buffer_pool_size=64M`, `max_connections=30`,
  `innodb_log_buffer_size=8M`, `temptable_max_ram=32M`) is estimated at
  300 to 400 MB resident, measured at the brick's test.
  `performance_schema` stays on (the exporter and the players need
  it), trimmed rather than switched off.
- **The players' access**, as on `postgres`: an SSH account on a
  `fixable` node, a `dba` login with full privileges, `my.cnf`
  fragments group-writable, and sudo wrappers `gm-restart-mysql` and
  `gm-reload-mysql`.
- **The customer's backups**: `mysqldump --single-transaction` and
  MySQL Shell's `util.dumpInstance` from the node's cron, binlogs kept
  for point-in-time recovery. Both are fault vectors.

### 6.3 Replication

**Async GTID replication, one source and one replica**: what small
shops run, and the ground for the best faults (a stopped SQL thread, an
errant GTID, `read_only` off on the replica, semi-sync fallen back to
async). A replica is a mode of the `mysql` brick the seed configures,
as the `postgres` standby mode.

### 6.4 Monitoring

- **`mysqld_exporter`** (0.21 when built), the `mysql-exporter` brick
  (role `monitoring`, 0.245 CPU, 122M, as `postgres-exporter`), its own
  login with `PROCESS, REPLICATION CLIENT, SELECT`.
- Collectors: the defaults, plus `info_schema.innodb_trx`,
  `auto_increment.columns`, `binlog_size`, `info_schema.processlist`
  and `perf_schema.eventsstatements`.
- **The dashboards are written against 0.21**, which changed some
  metric types: a dashboard written for 0.20 is a trap.
- A Grafana dashboard: up, connections against `max_connections`,
  buffer pool hit rate, replication lag and threads, history list
  length, binlog size, oldest transaction.

### 6.5 What the players see

- **Oracle's `mysql` client** of the current line on the bastion
  (MariaDB's client cannot log in with `caching_sha2_password` in every
  build; confirmed in the prototype).
- The network overview's System line ("MySQL 9.7.4 on Debian 13", v1.2
  5.6).
- The documentation site's MySQL page, for the engines in play.

## 7. MySQL in coexistence

### 7.1 Why a customer has MySQL

A scenario states one of these reasons, all common in the field:

- **a tool that ships on MySQL** (it supports only MySQL, or MySQL
  first);
- **an acquired business**, whose system came with the purchase;
- **a team's or a vendor's habit**: the agency that built the website,
  the contractor who installed the helpdesk;
- **history**: the first system was LAMP, the newer ones PostgreSQL.

### 7.2 The MySQL-first domains

Small schemas and producer streams **in the style of** each tool,
written for MySQL first (`tinyint(1)` flags, `ENUM`, `DATETIME` in
local time, `utf8mb3` tables left from an old install,
`ON UPDATE CURRENT_TIMESTAMP`, case-insensitive collations), named
generically in the story:

| Domain | Tool on MySQL (in the style of) | Why MySQL | What crosses to PostgreSQL |
|---|---|---|---|
| shop | the **storefront CMS** (WordPress/WooCommerce-like) | the web agency built it; the CMS supports only MySQL | orders to the shop's PostgreSQL; stock and prices back to MySQL |
| shop | the **web analytics** (Matomo-like) | the tool runs on MySQL only | campaign figures to the reporting database; personal data in visit logs |
| shop, clinic | the **helpdesk** (osTicket- or GLPI-like) | a contractor installed it | customer ids looked up in PostgreSQL; a copy of contact data in MySQL |
| clinic | the **staff time tracking** (Kimai-like), beside `vet-working-time` | the HR provider's tool | hours to the payroll purpose's tables |
| clinic | **an acquired practice's booking system**, the version's legacy domain | came with the purchase of a group of practices | bookings synchronised with `vet-scheduling`, both ways |
| ferries (v1.1 example) | the **ticketing back office** | the original LAMP system | sales figures to the PostgreSQL reporting |

The acquired practice's booking system is the "small legacy domain
written for MySQL first" v1.2 designed; the others are smaller (a
handful of tables each). They are written through the domain procedure
(v0.5), as GM content; the build writes the first two a fixture needs,
the rest as scenarios need them.

### 7.3 Purposes across the engines

- **Both directions**: MySQL to PostgreSQL (orders, hours, campaign
  figures into the reporting or payroll database) and PostgreSQL to
  MySQL (stock and prices to the storefront, customer ids to the
  helpdesk).
- **Method `script`**, the scheduler holding a connection to each
  engine. A purpose's `source` and `target` may be database parts of
  different families; the loader checks each part against its family.
- **Governance** reads both engines' schemas and classes (section 5):
  a copy of customers' contact data in the helpdesk is a location the
  register must list, and its absence a finding.
- **What the players navigate**: both engines at the same depth (the
  MySQL catalogue, the PostgreSQL one), and the flows between them: who
  copies what, with which account, how often, and what the data
  register says about the copy.

## 8. Recommendation missions

**Why.** Some moves a customer wants are wrong calls: leaving
PostgreSQL because of a vacuum outage whose cause is monitoring;
moving WordPress, which supports only MySQL; a rushed move driven by
news. A good DBA says so and argues it. Recommendations, "do not
migrate" included, are a game goal.

- **They are plan-only changes** (v1.2 7.1): an issue expecting
  `propose` on a change entry, judged on the report alone. Any change
  kind may be one, a PostgreSQL major upgrade included.
- **The change entry gains `expected_recommendation`**: `go`, `no-go`
  or `either`. With it, `acceptable` names the reasoning that must
  appear (for `either`, the conditions under which each answer holds:
  "`no-go` if the vendor contract runs two more years").
- **Judging**:
  - the report's recommendation matches `go` or `no-go`, with the
    reasoning `acceptable` names: credited;
  - the opposite recommendation is not credited, whatever its plan;
  - `either`: credited when the report's choice is argued on the
    conditions `acceptable` names;
  - a plan without a recommendation is not credited: the customer asked
    a question.
- **Several seeds need no MySQL node** (an audit of PostgreSQL whose
  brief raises a move): they are playable as soon as v1.2's change
  missions and this field exist, before the `mysql` brick.
- The feedback's teaching moment says what the move would have cost,
  as v1.2's feedback does for methods not taken.

## 9. Migrations in both directions

### 9.1 What v1.2 gives them

v1.2's change missions (v1.2 master spec 7): the `change` resolution,
change checks, the downtime measured from the producers' logs, the
window, the control panel's `cutover` template (freeze, held jobs,
maintenance, a release switch, a repoint), scheduled handouts. v1.6
adds two `kind` values and what cross-engine changes need:

- **The application's release for the target engine**: a release
  folder in the scenario (its queries, jobs and scripts written for the
  target), switched by the panel's `deploy-release`, the connection by
  `repoint-apps`.
- **Change checks across engines**: the target runs the target engine;
  each table's row count matches; per table, a hash of each row's key
  and values, normalised by rules the change entry states (time zones,
  booleans, collations, enumerations), matches the source as it stood
  when it stopped taking writes; sequences or `AUTO_INCREMENT` counters
  are ahead of their column's maximum; the old node takes no more
  writes; the downtime is within budget. The normalisation's details
  are the build's, under that constraint.
- **The trap catalogues**: v1.2's MySQL-to-PostgreSQL catalogue as it
  stands, with additions, and a PostgreSQL-to-MySQL catalogue
  ([trap-catalogues.md](trap-catalogues.md) 2, 3).

### 9.2 MySQL to PostgreSQL (`mysql-to-pg`)

- **The migration tool is chosen by a throwaway prototype**, as v1.2
  ruled, run first in the build: pgloader (against 8.4 and 9.7, with
  and without the native password plug-in; Debian 13's build is
  believed unable to log in to the default authentication), pg_chameleon,
  and the dump-and-CSV path, which always works. The prototype's choice
  is recorded before the mission's build; the change entry's
  `methods_accepted` lists what it proved.
- A low-downtime method by CDC (Debezium reading the MySQL binlog into
  Kafka, a JDBC sink into PostgreSQL) is tested by the same prototype;
  it becomes an accepted method only if it holds in the footprint
  (section 9.3).

### 9.3 PostgreSQL to MySQL (`pg-to-mysql`): the tool

pgloader and pg_chameleon go one way only. So:

- **The method that always works: a scripted dump and load.** `psql
  \copy` to CSV, `LOAD DATA` into MySQL, the schema converted by hand
  or by a GM-written script. Every `pg-to-mysql` mission accepts it.
- **The low-downtime method: Debezium's PostgreSQL source with its
  JDBC sink to MySQL**, through v1.5's Kafka. The JDBC sink is a Kafka
  Connect connector, so this method brings the `kafka-connect` brick
  v1.5 left out (Kafka Connect, distributed mode with Debezium's
  plug-ins, 1 CPU, 1G). The prototype checks whether Debezium Server
  can carry the sink instead, which would save that brick.
- **Both are tested in the migration-tool prototype** before the
  mission's build.
- MySQL Workbench's migration wizard is GUI-only: not shipped; a name
  in the lore.
- **Footprint**: the CDC method's environment (PostgreSQL, Kafka,
  Connect, MySQL) is about 3.8G of limits. Its proof is a brick test on
  exactly that set, without monitoring, under thirty minutes; the
  version's `pg-to-mysql` fixture plays the dump-and-load method.

### 9.4 The scenario seeds

From the research's motives report (the cases in both directions, the
technical differences, twelve seeds) and five coexistence seeds; read
them in `specs/research/v1.5-engines/mysql.md` 8. In short:

- **coexistence audits**, no mission: the agency's storefront synced
  both ways; the helpdesk's copy of customers; the analytics tool's
  visitor logs kept forever;
- **migrations** to carry out: the bill or a forced upgrade, the vendor
  dropping MySQL, PostGIS; the team that knows MySQL, the free tier
  that vanished; the acquired practices folded into `vet-scheduling`;
- **recommendations**, wrong calls among them: vacuum ate our weekend,
  move WordPress to Postgres, Oracle is killing MySQL, we left and now
  we're going back, MariaDB is the same thing, one engine please (mixed
  answers per tool), we need to shard (`either`).

Everything about the fictional customers is invented; a seed borrows
only the shape of a real case.

## 10. ClickHouse

### 10.1 The choice

**ClickHouse** (Apache-2.0): the largest audit surface of the columnar
candidates, a built-in Prometheus endpoint, and what DBAs meet beside
PostgreSQL. In-PostgreSQL columnar extensions are either dormant,
archived, AGPL or fragile; DuckDB is an analyst's tool, not a server a
DBA runs; Trino on object storage is too heavy.

### 10.2 The brick

- **`bricks/clickhouse/`**, from ClickHouse's APT repository on the
  game's base with s6 (not the official image). **Role `warehouse`**
  (new), family `clickhouse`.
- **One engine, the latest LTS line** (26.8 at consolidation,
  `current`); ClickHouse's monthly releases move too fast for a pinned
  game.
- **One server, no replication** in v1.6.
- **Footprint, the largest in the game**: the low-memory profile
  (a 500 MB mark cache, one query thread, `max_block_size` 8192, the
  `metric_log`, `trace_log`, `text_log` and `asynchronous_metric_log`
  system tables off). Limits 1 CPU, 2G; reservations 0.5 CPU, 1G; 2G
  disk; measured at the brick's test, with
  `max_server_memory_usage_to_ram_ratio` read against the cgroup limit
  (assumed, not verified).
- **The players' access**: an SSH account on a `fixable` node, a `dba`
  user with `access_management`, `config.d` and `users.d` fragments
  group-writable, restart and reload wrappers (`gm-restart-clickhouse`,
  `gm-reload-clickhouse`); the validator checks the memory settings
  against the envelope.

### 10.3 How data reaches it

1. **A purpose job** (method `script`) in every scenario with
   ClickHouse: the scheduler reads PostgreSQL and inserts into
   ClickHouse in batches, on a watermark, through `clickhouse-connect`.
   Its traps are v0.4's (a watermark missing updates) and ClickHouse's
   (small inserts make too many parts).
2. **From Kafka**, when the scenario also has v1.5's streaming:
   ClickHouse's `Kafka` table engine and a materialised view consuming
   a CDC topic. No extra node.

PeerDB (AGPL, several containers) is not used.

### 10.4 With dbt

When a scenario has v1.5's dbt and ClickHouse, the dbt brick carries
`dbt-clickhouse` (maintained by ClickHouse Inc.) and a target on
ClickHouse.

### 10.5 What the players see, and monitoring

- **`clickhouse-client` on the bastion** if its measured size is
  acceptable; otherwise the HTTP interface with `curl`. The build
  measures and records which.
- The documentation site's ClickHouse page: the `system` tables a DBA
  reads (`parts`, `merges`, `mutations`, `disks`, `users`, `grants`,
  `quotas`, `query_log`).
- **Monitoring**: the built-in endpoint (`<prometheus>`, port 9363)
  scraped by Prometheus directly, no exporter brick. A Grafana
  dashboard: memory against the limit, active parts per partition,
  merges, mutations not done, delayed or rejected inserts, query
  errors, free disk. The endpoint left off is a trap.

## 11. Aging on the new engines

Both aging modes stay, as for PostgreSQL:

- **Real aging** needs the producers' MySQL and ClickHouse drivers and
  nothing else.
- **Fake aging** fills a MySQL or ClickHouse node's history as rows
  with past timestamps through the producers' fill, per family. It does
  not forge engine-internal state the fill does not produce. The tells
  that remain (binlog file dates, ClickHouse parts' creation times,
  `performance_schema` counters since the start) are fixed where the
  build can, and otherwise documented as limits of fake aging, which the
  GM explains after the game if a player reports one.

## 12. Footprint and the shape of a scenario

- **A scenario takes one or two areas** across v1.5 and v1.6, on top
  of its PostgreSQL estate. MySQL adds about 1.1G of limits (with its
  exporter), a replica another 1G; ClickHouse about 2G.
- **Every test of this version** runs on a 4 GB dev box with the least
  environment that proves its brick or feature, and lasts under thirty
  minutes. No test is longer; no aged run is a gate item.
- **A ClickHouse fixture** runs without Grafana if it does not fit
  otherwise; the measured figure decides.
- A MySQL replica beside ClickHouse and a full pipeline are two-host
  games, never a test of this version.

## 13. Formats and loader (summary of the changes to `formats.md`)

- **Bricks**: `mysql` (engines 9.7 and 8.4, the replica mode),
  `mysql-exporter`, `clickhouse`; `kafka-connect` if the
  PostgreSQL-to-MySQL tool needs it (section 9.3); `technology.family`
  on every database brick.
- **Roles**: `warehouse` added.
- **Purposes**: database parts of any family; cross-engine jobs.
- **The answer key**: the change kinds `mysql-to-pg` and `pg-to-mysql`;
  the change entry's normalisation rules (section 9.1);
  `expected_recommendation` (section 8).
- **The loader**: families per part; the MySQL and ClickHouse soft
  settings against the envelope; a replica's source; faults' engine
  ranges on `mysql` (v1.2's mechanism).
- **Sealed and change checks** name their family.

## 14. The game assistant and the documentation

- **The documentation site** gains MySQL and ClickHouse pages at the
  depth of the PostgreSQL pages, for the engines in play.
- **The game assistant** coaches on MySQL and ClickHouse as "a DBA
  colleague who knows PostgreSQL best". **It keeps its stance**: it
  never connects to a database, so it writes `mysql` and
  `clickhouse-client` commands and queries for the players to run,
  never executing one; it reads what they paste. It reads a
  node's engine from the overview's System line. Both its definitions
  change together, in the same commit.

## 15. Skills and documents to update

- `scenario-format`: families, the new bricks, cross-engine purposes,
  the change kinds, `expected_recommendation`.
- `game-master-setup`: choosing an estate's engines and the reason for
  each; the footprint rule; the prototypes' recorded methods.
- `game-master-evaluation` and `game-master-feedback`: recommendation
  judging; cross-engine change checks.
- `data-register`, `network-overview`, `scenario-document`: schema
  reading per family; MySQL and ClickHouse nodes.
- The domain procedure: MySQL-first domains.
- `formats.md` (section 13), `bricks-and-faults.md`, `concept.md`'s
  glossary (section 4), `platform.md` (the new limits).

## 16. Security

- **Dependency checks before the build plan**, by the security-advisor:
  MySQL 9.7 and 8.4 from Oracle's repository (Oracle's quarterly
  patches); `mysqld_exporter`; Oracle's `mysql` client on the bastion;
  PyMySQL; ClickHouse 26.8 LTS and its client; `clickhouse-connect`;
  `dbt-clickhouse`; pgloader and pg_chameleon if the prototype keeps
  one; Kafka Connect and Debezium's JDBC sink if the PostgreSQL-to-MySQL
  tool needs them.
- **The exposure class** (v1.2's): the new database nodes are internal
  game content on the overlay. `.tech` gets one platform entry per
  built engine (MySQL 9.7, MySQL 8.4, ClickHouse 26.8).
- **ClickHouse's `default` user** open beyond localhost is a trap, never
  the shipped default: the brick's seed closes it unless a fault opens
  it.

## 17. Dependencies

### 17.1 On v1.2 (released 2026-12-07) and v1.4.1 (builds first)

| v1.6 needs | From v1.2 | Hard? |
|---|---|---|
| MySQL's two engines; ClickHouse's engine entry; faults' engine ranges | the engine axis (5) | **hard**: without it `mysql` is one engine only |
| `mysql-to-pg`, `pg-to-mysql`, recommendation missions | the `change` resolution, change checks, the downtime measure, plan-only missions (7) | **hard** for missions; coexistence audits do not need it |
| Cutovers coordinated with the application team | the control panel, the `cutover` template, `deploy-release`, `repoint-apps`, `maintenance-on`/`-off` (6) | **hard** for carried-out migrations |
| v1.2's MySQL-to-PostgreSQL trap catalogue | v1.2 trap-catalogues.md 4 | inherited as it stands |
| The removal of literal majors | v1.2 5.8 | extended to the brick id (section 5) |

v1.2 is released, so all of it exists. v1.4.1, built before v1.6, asks
every new brick for an outside tool to carry a version recipe
([v1.4.1 master spec](../v1.4.1/master-spec.md#47-a-new-brick-comes-with-its-recipe)
4.7), MySQL named among them; for a source its command cannot read, the
owner decides first (open, in v1.5's master spec 17 and the
[register](../../open-questions.md#v15-and-v16-other-databases-and-data-pipeline-tools)).

### 17.2 On v1.5

- **Soft.** ClickHouse's Kafka path (section 10.3) needs v1.5's
  streaming; `dbt-clickhouse` needs v1.5's dbt; the low-downtime
  PostgreSQL-to-MySQL method needs v1.5's Kafka and Debezium. Without
  v1.5, v1.6 plays its coexistence, its dump-based migrations and its
  ClickHouse fed by a purpose job.

### 17.3 On v1.1 (Fogbank Cloud, released)

- No hard dependency. Fogbank's capacity and cost faults apply to
  MySQL and ClickHouse nodes as they are (ClickHouse is the largest
  node in the game). A managed MySQL is a later version. The
  "free tier vanished" seed borrows Fogbank's pricing in its story.

## 18. Grounding: the existing system

Read at the research's start (`dev` `6578d4b`, 2026-11-30) and in
v1.2's spec, before v1.2, v1.3 and v1.4 were built. **It is to be read
again before the build plan**, the call sites of section 5 above all.

- **The PostgreSQL-only GM side**: the brick id `postgres` literal in
  the tools, `gm_check` and sealed checks through `psql`,
  `check_postgres` on the health node, fake aging's catalog queries, the
  register and overview generators reading schemas through `psql`, the
  scheduler's PostgreSQL driver. Each needs a family path (section 5).
- **Every node carries the node-health script**, which needs s6: no
  upstream image fits as it is.
- **Roles** (formats.md): `database` exists; `warehouse` is new.
- **At risk**: every tool that finds a database node (the brick id
  goes); the sealed checks' runner; fake aging; the data register and
  overview generators; the scheduler (two drivers); the health node.

## 19. Definition of done

Each test below lasts under thirty minutes on a 4 GB dev box, with the
least environment that proves it.

1. **The non-PostgreSQL GM path**: no tool names the brick id
   `postgres`; a sealed check, a snapshot and its restore, the register
   and the overview each work on a MySQL node and on a ClickHouse node.
2. **MySQL**:
   - the `mysql` brick's tests on 9.7 and on 8.4: image, base,
     validator, healthcheck, snapshot, the GM's check account;
   - a replica set up from the seed, `SHOW REPLICA STATUS` healthy;
   - the `mysql-exporter` scraped, its dashboard filled;
   - each `mysql` fault's planted test on every engine its range claims;
     at least five of the estate catalogue's traps defined.
3. **Coexistence**: a cross-engine purpose in each direction runs, its
   invariant judged; the data register lists the MySQL copy.
4. **The migration-tool prototype** run for both directions, its
   choices recorded.
5. **Migrations**: the loader accepts `mysql-to-pg` and `pg-to-mysql`;
   cross-engine change checks run at the final answer; the downtime
   measure reads the producers' logs as in v1.2.
6. **Recommendations**: the loader accepts `expected_recommendation`;
   the evaluation judges a `no-go` report.
7. **ClickHouse**: the brick's tests; a purpose job loading from
   PostgreSQL; the built-in endpoint scraped; at least three ClickHouse
   traps defined, the open `default` user among them.
8. **Fake aging** fills a MySQL node and a ClickHouse node; the
   remaining tells documented.
9. **Five short fixture scenarios played through**, each on a minimal
   environment and under thirty minutes: a coexistence audit (shop and
   storefront); a `mysql-to-pg` change through the panel's cutover; a
   `pg-to-mysql` change by dump and load; a recommendation with
   `no-go` expected and no MySQL node; a ClickHouse audit. No aged run.
10. **Security**: section 16's dependency checks before the build plan;
    `.tech` carrying the new engines, by the security-advisor.
11. **The game assistant's two definitions** updated together; a check
    shows it writes a `mysql` query for the player and declines to run
    it.
12. **The documentation pages, specs and skills** updated (sections 14
    and 15).

## 20. Deferred, settled, and left to the build

**Deferred**: MariaDB; a MySQL 8.0 engine; Group Replication and
InnoDB Cluster; a Fogbank managed MySQL; ClickHouse replication and
Keeper; pg_duckdb; the real applications; XtraBackup; MySQL Shell on
the bastion.

**Settled by the owner on 2026-12-02**, before consolidation:

- v1.6 is the other engines, MySQL and ClickHouse, sharing the
  non-PostgreSQL GM tooling, after v1.2 is built.
- Coexistence is MySQL's default shape; the players navigate either
  engine.
- Migrations in both directions are game subjects, carried out, not
  only planned.
- Recommendations, "do not migrate" included, are a game goal.
- MySQL 9.7 `current` and 8.4 `supported`, no 8.0; ClickHouse 26.8 LTS,
  one server, no replication at first, the `warehouse` role; Oracle's
  `mysql` client, `clickhouse-client` or `curl`; no managed MySQL in
  v1.6.
- The game assistant executes no query and no command against any
  engine, MySQL and ClickHouse included: it drafts them for the players
  (section 14).

**Proposed, then settled by this document's approval** (2026-12-23):

- **The order inside v1.6**: MySQL first (coexistence, then
  `mysql-to-pg`, then `pg-to-mysql`), ClickHouse second (section 2).
- **The PostgreSQL-to-MySQL tool**: a scripted dump and load always,
  Debezium's PostgreSQL source with its JDBC sink to MySQL for low
  downtime, both tested in the prototype; the `kafka-connect` brick it
  brings (section 9.3).

**Also settled by this approval** (the owner had not ruled on them as
such):

- the expected recommendation's shape and judging (section 8);
- the engine family and the tools dispatching on it (section 5);
- the cross-engine change checks' normalised row hash (section 9.1);
- fake aging on the new engines limited to what the fill produces,
  the rest documented (section 11).

**Left to the build**, under the constraints stated: each brick's
measured footprint; the snapshot method per engine; the MySQL-to-
PostgreSQL tool (by the prototype, as v1.2 ruled); whether Debezium
Server can carry the JDBC sink; `clickhouse-client` or `curl`; the
normalisation's details.
