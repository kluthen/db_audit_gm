# MySQL: draft

Status: research draft v2, 2026-12-02 (v2: the owner's rulings D740 to
D743: MySQL is v1.6's, coexistence its default shape, migrations in
both directions, recommendations a game goal; then D746, engines 9.7
and 8.4, no 8.0, and D750, no managed MySQL in v1.6). Everything here is
`(proposed)` unless it cites a ruling. Sources: [log.md](log.md) L2
(upstream) and L1 (the game). Questions:
[open-questions.md](open-questions.md).

## 1. Starting point: what is already designed

The `mysql` brick was designed in v1.2's master spec section 14 and
placed later (D654, D655, D672). That design stands and this draft
builds on it, it does not redo it:

- a brick of its own (v1.2 master spec 5.1: one brick per tool, its
  versions its engines), installed from Oracle's APT repository on the
  game's `debian:13-slim` base, with its own validator, wrappers,
  snapshot method, exporter and faults (D654);
- MySQL to PostgreSQL only; MariaDB and the reverse later, if ever
  (D654). **Revised by D742**: migrations in both directions are game
  subjects, carried out, not only planned; MariaDB stays out;
- a small legacy domain written for MySQL first (D655);
- the scheduler's MySQL driver; the migration tool chosen after a
  throwaway prototype (pgloader, pg_chameleon, dump and CSV);
- a MySQL-to-PostgreSQL trap catalogue (v1.2 trap-catalogues.md 4),
  which this version inherits as-is.

What v1.2 left open, and v1.6 has to settle (MySQL is v1.6's, D740):
which engine first now that the lines have moved (§2), the brick's
audit surface on its own, apart from a migration (§4, §6), its
monitoring (§3.5), replication (§3.3), and the shape it takes in
scenarios (§1.1).

### 1.1 The framing: coexistence (D743)

The owner, 2026-12-02: "Mostly: i expect simply plurality in
environment (coexistence) for diverse reason( some tools uses mysql,
other postgresql, etc). ability to navigate one or another is to be
expected."

So **the default shape of MySQL in a scenario is coexistence**: the
customer's estate runs both engines, each for its own reason, and the
players audit whichever they meet. Migration missions (both
directions, D742) and recommendation missions (D741) come on top of
that shape, not instead of it.

**Why a customer has MySQL beside PostgreSQL**, the reasons a scenario
states (all common in the field):

- **A tool that ships on MySQL**: the application only supports MySQL
  (or MySQL first), so the customer runs it there whatever their
  standard is;
- **an acquired business**, whose system came with the purchase;
- **a team's or a vendor's habit**: the agency that built the website,
  the contractor who installed the helpdesk;
- **history**: the first system was LAMP, the newer ones PostgreSQL.

**Which tools sit on MySQL in the game's domains** (proposed). The game
does not ship the real applications (PHP stacks, heavy, their own
CVEs): it writes small schemas and producer streams **in the style of**
each tool, as D655 asks ("written for MySQL first"), and the scenario
names the tool generically ("the storefront CMS", "the helpdesk").

| Domain | Tool on MySQL (in the style of) | Why MySQL (the story) | What crosses to PostgreSQL |
|---|---|---|---|
| shop | the **storefront CMS** (WordPress/WooCommerce-like): products, pages, web customers, carts | the web agency built it; the CMS supports only MySQL/MariaDB | orders pushed to the shop's PostgreSQL database; stock pushed back (PG to MySQL) |
| shop | the **web analytics** (Matomo-like): visits, campaigns | the tool runs on MySQL only | campaign figures into the reporting database; personal data in visit logs (a governance finding) |
| shop, clinic | the **helpdesk** (osTicket- or GLPI-like): tickets, customers' messages | a contractor installed it | customer ids looked up in PostgreSQL; a copy of customers' contact data in MySQL |
| clinic | the **staff time tracking** (Kimai-like), beside `vet-working-time` | the HR provider's tool | hours exported to the payroll purpose's PostgreSQL tables |
| clinic | an **acquired practice's booking system** (the D655 legacy domain) | came with the purchase of a group of practices | bookings synchronised with `vet-scheduling` (both directions) |
| ferries (v1.1 example) | the **ticketing back office** | the original LAMP system; the newer telemetry is on PostgreSQL | sales figures to the PostgreSQL reporting |

**Navigating either**: a coexistence scenario expects the players to
audit both engines with the same depth (§4 and §6 here, the PostgreSQL
catalogue there), and the **flows between them**: who copies what,
with which account, how often, and what the data register says about
the copy. Cross-engine purposes run in the scheduler, which gains a
MySQL driver (§3.2), in both directions.

## 2. Versions (checked 2026-12-02)

| Line | Latest | Status |
|---|---|---|
| 8.0 | 8.0.46, final | end of life April 2026 (Sustaining Support from 2026-04-21) |
| **8.4 LTS** | 8.4.13 | premier support; what D654 named |
| **9.7 LTS** | 9.7.4 (2026-10-20) | GA 2026-04-21, the last sequentially numbered release |
| Innovation | 26.10 | calendar versions (YY.M) since 26.7; each supported until the next; next LTS 28.4 |

- An upgrade cannot skip an LTS: 8.4 to 9.7 to 28.4.
- Docker's `lts` tag now means 9.7, not 8.4; a brick pins exact
  versions anyway (it builds from Oracle's APT repository).
- **Tension**: D654 names 8.4 as the first engine; the owner's standing
  rule is the latest version of every tool. With v1.2's engines both
  hold: **9.7 the `current` engine, 8.4 `supported`** (the line most
  real estates and most migrations start from, and the one where
  `mysql_native_password` still exists, switched off). 8.0 as a
  `legacy` engine is a realistic finding ("your server is past end of
  life") but needs a Debian 13 build Oracle does not ship (v1.2 log
  L2); proposed: no 8.0 engine. O339.
- Licence: GPLv2 (Community Server), client libraries under Oracle's
  FOSS exception. No constraint for the game.

## 3. How it fits the game

### 3.1 The brick

- `bricks/mysql/`, roles `database`; `engines:` from the start
  (`9.7` current, `8.4` supported), `technology.default_engine: "9.7"`.
- **Footprint** (to measure): the 8.4 and 9.7 images are about 220 and
  250 MiB compressed as Oracle's images; ours, on the shared base,
  should be close. A small instance with `innodb_buffer_pool_size=64M`,
  `max_connections=30`, `innodb_log_buffer_size=8M`,
  `temptable_max_ram=32M` should run in 300 to 400 MB resident
  (researcher's estimate, not measured). Proposed limits like
  `postgres`'s: 1 CPU, 1G; reservations 0.5 CPU, 512M, 2G disk.
  `performance_schema` stays **on**: the exporter and the players need
  it, and it is the biggest memory item, so it is trimmed rather than
  switched off.
- **The players' access**, as on `postgres` (D34): an SSH account on a
  fixable node, a `dba` login with full privileges, `my.cnf` fragments
  group-writable, `sudo gm-restart-db` and `gm-reload-db` equivalents
  (`gm-restart-mysql`, proposed). The validator checks the soft
  settings against the envelope (platform.md "Soft settings").
- **Snapshot**: a brief stop and copy of the data directory, or
  `CLONE` (v1.2 versions-draft §7). XtraBackup is not shipped (its
  version must match the server's line: one more pin per engine).
- **Backups the customer runs**: `mysqldump --single-transaction` and
  MySQL Shell's `util.dumpInstance` from the node's cron, binlogs kept
  for point-in-time recovery. Both are fault vectors (§6).

### 3.2 Domain, purposes, jobs

- **The tools of §1.1**, each a small schema written for MySQL first
  (D655), with MySQL's habits: `tinyint(1)` flags, `ENUM`, `DATETIME`
  in local time, `utf8mb3` tables left from an old install,
  `ON UPDATE CURRENT_TIMESTAMP`, case-insensitive collations. The
  acquired practice's booking system is the D655 legacy domain; the
  others are smaller (a handful of tables each). Their producer streams
  run through the scheduler's MySQL driver (PyMySQL or
  mysql-connector-python, proposed: PyMySQL, pure Python, no build).
- **Purposes across the engines**, both directions: MySQL to
  PostgreSQL (orders, hours, campaign figures into the reporting or
  payroll database) and PostgreSQL to MySQL (stock and prices pushed
  to the storefront, customer ids to the helpdesk); method `script`,
  the scheduler holding a connection to each. Later, the CDC path of
  [streaming.md](streaming.md) (Debezium reads MySQL binlogs too).
- **Change missions in both directions** (D742; v1.2 7.1): `kind:
  mysql-to-pg` and `kind: pg-to-mysql`, two new `change` kinds. The
  migration-tool prototype (v1.2 14) now tests both directions; the
  PostgreSQL-to-MySQL tool is O353.
- **Recommendation missions** (D741): `propose` on a change, judged on
  the report, the expected recommendation `go`, `no-go` or `either`
  in the answer key.

### 3.3 Replication

- **Async GTID replication, one source and one replica**: what small
  shops run, and the ground for the best faults (a stopped SQL thread,
  an errant GTID, `read_only` off on the replica, semi-sync fallen back
  to async). Proposed in v1.6.
- **Group Replication / InnoDB Cluster**: three members, MySQL Router,
  MySQL Shell. Too heavy for the footprint (three nodes plus a router).
  Proposed: out of v1.6.

### 3.4 What the players see from the bastion

- The `mysql` client (Oracle's `mysql-client` of the same line, or
  MariaDB's client from Debian; proposed: Oracle's, since MariaDB's
  client cannot log in with `caching_sha2_password` in every build;
  to verify in the prototype), `mysqlsh` optional (large; proposed not
  shipped).
- The network overview's System line reads "MySQL 9.7.4 on Debian 13"
  (v1.2 5.6).
- The documentation site gains a MySQL page for the engines in play.
- The game assistant: its coaching stance covers MySQL as "a DBA
  colleague who knows PostgreSQL best". **Rejected** (D759): `mysql -e`
  read verbs for it; it executes no query on any engine and drafts them
  for the players.

### 3.5 Monitoring

- **`mysqld_exporter` v0.21.0** (2026-10-22), a brick of its own beside
  `postgres-exporter` (proposed `mysql-exporter`, 0.245 CPU, 122M as
  its sibling), its own login with `PROCESS, REPLICATION CLIENT,
  SELECT`.
- Collectors on by default plus `info_schema.innodb_trx`,
  `auto_increment.columns`, `binlog_size`, `info_schema.processlist`
  and `perf_schema.eventsstatements` (proposed list).
- v0.21.0 changed some metric types (untyped to counter or gauge):
  the dashboards are written against 0.21, and the change is itself a
  monitoring-fault idea (§6).
- A Grafana dashboard per brick (as v0.2's PostgreSQL one): up,
  connections against `max_connections`, buffer pool hit, replication
  lag and threads, history list length, binlog size, oldest
  transaction.
- The health check's per-node script gains a MySQL probe.

## 4. What a DBA audits on it

Version and end of life; `sql_mode` (strict or not);
`character_set_server` and collations (`utf8mb3` against `utf8mb4`);
`innodb_flush_log_at_trx_commit` and `sync_binlog` (both 1 for
durability); buffer pool sizing; `binlog_expire_logs_seconds`;
`max_connections`; `skip_name_resolve`; `local_infile`,
`secure_file_priv`, `bind_address`, `require_secure_transport`;
accounts (host `%`, empty passwords, anonymous users, application users
with `ALL`, `SUPER`, `FILE`, `PROCESS`, the authentication plug-in per
account, `DEFINER`s that no longer exist); replication (`SHOW REPLICA
STATUS`, GTID consistency, `super_read_only` on replicas, semi-sync
status); backups (consistency, binlog position captured, a restore
ever tested); 8.0-era InnoDB values carried into an 8.4 or 9.7
configuration.

## 5. Dependencies

- **v1.2 (hard)**: engines inside a brick (5.1 to 5.4), the engine
  catalogue, faults with engine ranges. Without them the brick is
  one-engine only and the 8.4/9.7 pair cannot exist.
- **v1.2 (for missions)**: the `change` resolution and the control
  panel (`repoint-apps`, `maintenance-on`, `deploy-release` for the
  application's release on the target engine, in either direction).
- **v1.1 (optional)**: a Fogbank managed MySQL (the `managed-db` kind's
  managed mode on the `mysql` brick: parameter group, master user, no
  SSH) is the natural second step; proposed for a later version, not
  v1.6 (O342).
- **The game's tools**: the hard-coded `postgres` brick id and the
  PostgreSQL-only parts of the GM side (`gm_check` role, sealed checks,
  `check-postgres`, fake aging, the data register and overview
  generators reading schemas through `psql`) need a MySQL path each.
  This is the largest one-time cost of v1.6 (v1.2 versions-draft §7),
  shared with ClickHouse alone (a second non-PostgreSQL brick;
  [columnar.md](columnar.md)), which is why both are v1.6's (D740).

## 6. Trap catalogue

The MySQL-to-PostgreSQL traps are v1.2 trap-catalogues.md 4, unchanged.
These are the traps of a MySQL estate audited as it runs.

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **Binlogs filling the disk** | `binlog_expire_logs_seconds` raised to months, or binlogs kept for a replica long gone | the data volume grows steadily; `mysql_binlog_size_bytes` climbs; the disk alert | `PURGE BINARY LOGS` up to what the live replicas and the backups need; a sane expiry; report |
| **Broken replica** | the replica's SQL thread stopped on a duplicate key (a row written on the replica) | `Replica_SQL_Running: No`, `Last_SQL_Error`; lag grows on the dashboard; reports read stale data | find the conflicting row, fix it or skip the transaction with the customer's agreement, then re-clone if in doubt; report the cause |
| **Errant GTID** | a write on the replica (`read_only` off), its GTID absent from the source | `GTID_SUBTRACT(replica, source)` not empty; a failover would replay or lose it | `super_read_only` on the replica; inject an empty transaction on the source or re-clone; report |
| **Semi-sync fell back to async** | `rpl_semi_sync_source_timeout` low and the replica slow | `Rpl_semi_sync_source_status = OFF` while the customer believes every commit is on two servers | fix the replica's lag or the timeout; tell the customer what their guarantee really is |
| **Durability off** | `innodb_flush_log_at_trx_commit=2`, `sync_binlog=0` "for speed" | the configuration; nothing visible until a crash | 1 and 1, or report the accepted risk |
| **`utf8mb3` left behind** | old tables in `utf8` (3-byte) on a `utf8mb4` server | emoji and some names rejected or cut; mixed-collation join errors | convert the tables, agreed and measured; report |
| **Permissive `sql_mode`** | `STRICT_TRANS_TABLES` removed | silent truncation, zero dates in new rows | strict mode, with the application team (they own the inserts); report |
| **Native password on an application account** | the account on `mysql_native_password` (8.4 engine with the plug-in switched on) | works today; breaks on 9.7, where the plug-in is gone | move the account to `caching_sha2_password`; report as an upgrade blocker |
| **Auto-increment near its end** | an `INT` key near 2^31 | `mysql_info_schema_auto_increment_column_ratio` near 1 | widen to `BIGINT`, planned (a locking `ALTER`); report the date it runs out |
| **Long idle transaction** | a job that opens a transaction and sleeps | history list length grows, purge stalls, undo grows; `innodb_trx` oldest age | kill it, fix the job (the owning team's); report |
| **Metadata lock pile-up** | a nightly `ALTER` behind an open transaction, everything queued behind the `ALTER` | `Waiting for table metadata lock` in the process list; the application stalls | kill the blocker or the `ALTER`; schedule DDL; report |
| **Accounts from anywhere** | `'app'@'%'` with `ALL`, an anonymous account, a `dba` with an empty password | `mysql.user` | restrict hosts and grants; drop anonymous accounts |
| **Backup without consistency** | `mysqldump` without `--single-transaction`, or without the binlog position | the dump's header; no point-in-time recovery possible | fix the command; test a restore; report |
| **Name resolution** | `skip_name_resolve` off and a slow resolver, or the host cache blocking a host | slow connections, `Host is blocked`; (8.4 removed `FLUSH HOSTS`) | `skip_name_resolve` on with IP-based accounts; `TRUNCATE performance_schema.host_cache` |
| **Exporter metric types changed** | dashboards or alert rules written for exporter 0.20 against a 0.21 exporter | a panel empty, an alert that never fires | rewrite the query; report the monitoring gap |

## 7. Why organisations move between MySQL and PostgreSQL

Source: [sources/mysql-pg-motives.md](sources/mysql-pg-motives.md),
copied verbatim (checked 2026-12-02; every claim there carries its URL,
and what is marked **UNCONFIRMED** there stays unconfirmed here). Most
write-ups are the company's own account; the older cases (Uber 2016,
PostgreSQL 9.2) describe engines that have changed since.

**MySQL to PostgreSQL**, the motives found:

- **The vendor dropped MySQL**: GitLab (removed in 12.1, 2019),
  SonarQube (7.9 LTS, 2019), OpenProject, Mattermost (v11, late 2025).
  Every self-hoster has to move; the vendor ships a migration tool
  (Mattermost's is pgloader-based, and cannot log in to an 8.4 server's
  default `caching_sha2_password` accounts).
- **A forced upgrade anyway**: CodePen (5.6 to PostgreSQL 13, 2022) found
  going to MySQL 8 as much work as going to PostgreSQL; managed-service
  Extended Support pricing pushes the same decision (no first-hand
  Aurora MySQL to Aurora PostgreSQL case was found).
- **Features**: CTEs (MySQL 5.x had none), `jsonb`, partitioning,
  PostGIS (the usual explanation for OpenStreetMap's 2009 move,
  **UNCONFIRMED**).
- **Oracle's stewardship** of MySQL (licensing, governance, the
  2025–26 news).
- **Framework or ORM defaults**.

**PostgreSQL to MySQL**, the motives found:

- **Write amplification, replication bandwidth, upgrades and
  connections at scale**: Uber 2016, rebutted at the time; logical
  replication (PostgreSQL 10) has since answered part of it.
- **Team skills and platform standardisation**: Yelp 2024 (a
  reservations service; dual writes, a year of work).
- **Sharding**: Etsy (to sharded MySQL, later Vitess; year and motive
  **UNCONFIRMED**), the Vitess pattern; weakened since PostgreSQL
  sharding options appeared (Figma's proxy, PlanetScale's Neki in
  preview).
- **Vacuum and XID wraparound outages** (Sentry 2015, Mandrill 2019)
  are often cited as a reason to leave, but no source shows either
  company leaving because of them.

**For the game**: these motives are what a customer's brief says, and
several are a bad reason to move (§8's "wrong call" seeds), which is a
DBA's job to say.

### 7.1 More traps, from the technical differences

The source's §3 table adds to v1.2's MySQL-to-PostgreSQL catalogue
(trap-catalogues.md 4, which already has zero dates, sequences,
`ON UPDATE CURRENT_TIMESTAMP`, collations, implicit coercion,
`tinyint(1)`, `ENUM`/`SET`, `utf8mb3`, `DATETIME`, identifier case,
loose `GROUP BY`, the authentication plug-in, triggers and events).
New rows, for the later version's catalogue:

| Trap | Planted as | Shows up after the move | Accepted resolution |
|---|---|---|---|
| **Silent truncation by the migration tool** | AWS DMS-style limited LOB mode (32 KB default) on a JSON or text column with longer values; in the game, the copy tool's equivalent setting | the long values cut; the truncation only in the tool's log | full LOB mode or a size check before the cutover; compare lengths; report |
| **Upsert semantics** | `INSERT ... ON DUPLICATE KEY UPDATE` on a table with two unique keys, translated to `ON CONFLICT (id)` | conflicts on the other key now error; a retry loop double-counts | `ON CONFLICT` on the right target, or a `MERGE`; the application team's change; report |
| **`tinyint(1)` that is not a flag** | a `status tinyint(1)` holding 0 to 4 | pgloader's default cast to boolean loses the values | a `smallint` cast rule; report |
| **No pooler at the cutover** | an application with thousands of connections, thread-per-connection on MySQL | `too many clients` on PostgreSQL at the first peak | PgBouncer (the game's `pgbouncer` brick) before the cutover; report |
| **Explicit ids beside the identity** | a backfill inserting explicit ids while the application inserts through the sequence | duplicate keys after the backfill (Yelp's bug) | `setval` after the backfill; report |
| **Strict mode was off** | `sql_mode = ''` on the source | zero dates, cut strings and `'abc'` stored as 0 surface as rejected rows | clean at the source or map, agreed; report what the data really held |

### 7.2 PostgreSQL to MySQL: a trap catalogue (D742)

The reverse direction is a game subject (D742). From the source's §3
table and its seeds S5, S7, S8, S12; the rows marked *inferred* follow
from the two engines' documentation, not from a reported case.

| Trap | Planted as | Shows up after the move | Accepted resolution |
|---|---|---|---|
| **Triggers and functions without a twin** | business rules in PL/pgSQL triggers (a no-double-booking check, Yelp's case) | the rule silently gone; double bookings | port to MySQL triggers or to the application, agreed; report what was dropped |
| **DDL is not transactional** | the migration script assumes a failed step rolls back | a half-applied schema after an error | idempotent steps, a checked order, a tested rollback; report |
| **Arrays and `jsonb`** | array columns, a `jsonb` column with a GIN index | no array type; JSON indexed only through generated columns | a join table or JSON plus generated-column indexes; report the queries that change |
| **`ON CONFLICT` and `RETURNING`** | the application's upserts on a named target, inserts reading back ids | `ON DUPLICATE KEY UPDATE` fires on any unique key; no `RETURNING` (MySQL 9.7: to verify) | the application team rewrites them; *report* |
| **Case-insensitive collation on load** | `Bob@x` and `bob@x` both in a unique column (PostgreSQL's deterministic collation allowed it) | the load fails on the unique key, or a row is dropped | decide the canonical row with the customer, or a binary collation on that column; report |
| **`timestamptz` against `DATETIME`** | times stored with zones | times shifted or zone lost (*inferred*) | `TIMESTAMP` (UTC, its 2038 limit) or `DATETIME` in UTC by convention; report |
| **Random UUID keys** | `uuid` primary keys generated at random | InnoDB's clustered index fragments; inserts slow down as the table grows | `BINARY(16)` with time-ordered UUIDs, or an integer key; report |
| **Sequences to `AUTO_INCREMENT`** | sequences shared by several tables, or set by hand | ids collide or restart (*inferred*) | `AUTO_INCREMENT` per table seeded above the maximum; report the shared case |
| **Partial indexes and expression indexes** | `WHERE deleted_at IS NULL` unique indexes | no partial index: the uniqueness rule is lost or blocks the load | a generated column plus a unique index; report |
| **Schemas against databases** | several PostgreSQL schemas in one database, cross-schema queries | MySQL schemas are databases: grants and names change | one MySQL database per schema, grants per database; report |
| **Identifiers over 64 characters** | long table or constraint names | the load refuses them (*inferred*) | shorten, with a mapping; report |
| **Readers left on PostgreSQL** | the BI tool reads the old database directly (Yelp's last blocker) | its figures freeze at the cutover | repoint it, or keep a feed; report |
| **No pooler needed, but connections still matter** | the PgBouncer settings carried over as `max_connections` | too few or too many threads | size `max_connections` and the thread cache; report |

## 8. Scenario seeds

From the source's §4 (twelve seeds, S1 to S12; read them there, with
their traps). Everything about the fictional customers is invented;
"sourced" names the real case a story borrows from.

| Seed | Direction | Borrowed from | Fits the game as | Note |
|---|---|---|---|---|
| S1 "The bill made us do it" | MySQL to PG | CodePen, Extended Support pricing | a `change` mission (v1.2 7.1), or a `propose` one weighing MySQL 8.4 against PostgreSQL | DMS's LOB truncation becomes the copy tool's |
| S2 "The vendor dropped MySQL" | MySQL to PG | Mattermost, SonarQube, GitLab | a `change` mission; the authentication plug-in trap breaks the vendor's pgloader | the right order: migrate on the current application version, then upgrade |
| S3 "We need PostGIS" | MySQL to PG | OSM for flavour (motive **UNCONFIRMED**) | a `change` mission; `utf8mb3`, case-insensitive logins, `tinyint(1)` statuses | PostGIS is not in the `postgres` brick today |
| S4 "Our upserts double-count" | after a MySQL to PG move | generic, Yelp's sequence bug | an **audit** of a migrated system, no change needed: the v1.0 audit form as is | the cheapest seed: needs no MySQL node at all |
| S5 "Nobody here knows Postgres" | PG to MySQL | Yelp | a `change` mission (`pg-to-mysql`, D742), or `propose` | triggers, arrays, BI reading PG |
| S6 "Vacuum ate our weekend" | PG to MySQL | Sentry, Mandrill | **wrong call**: fix the vacuum and monitoring; MySQL's purge lag has the same root cause | an audit of PostgreSQL with a `propose` answer against the move; no MySQL node needed |
| S7 "We need to shard" | PG to MySQL | Uber, Slack/Vitess | `propose`, expected `either` if justified (D741); no Vitess in the game | write amplification, UUIDv4 keys |
| S8 "The free tier vanished" | PG to MySQL | **mostly invented, UNCONFIRMED** as a real pattern | a `change` mission (`pg-to-mysql`) or `propose` | ties to Fogbank Cloud's pricing (v1.1) |
| S9 "Move WordPress to Postgres" | MySQL to PG | WordPress's requirements | **wrong call**: WordPress supports only MySQL/MariaDB; upgrade to 8.4 and fix `utf8mb3` | needs a MySQL node, not a migration |
| S10 "Oracle is killing MySQL" | MySQL to PG | the 2025–26 news | **wrong call** on that timeline: 8.0 is past end of life, so 8.4 now, an evaluation later; the rushed move loses 200 procedures | an 8.0 node needs a `legacy` engine (O339) |
| S11 "MariaDB is the same thing" | MySQL to MariaDB | MariaDB's compatibility docs | `propose`: "drop-in" is the claim to catch (GTIDs, JSON, `caching_sha2_password`) | MariaDB is out of the game (D654) |
| S12 "We left, now we're going back" | PG back to MySQL | loosely Uber | **wrong call**: the fault is connection handling (no pooler) and idle-in-transaction sessions | an audit of PostgreSQL; no MySQL node needed |

**Coexistence seeds** (D743; invented, built on §1.1's table; the
default shape, with or without a mission on top):

| Seed | Shape | What the players navigate | Mission on top (optional) |
|---|---|---|---|
| C1 "The agency's storefront" | shop: PostgreSQL orders, the storefront CMS on MySQL 8.4, a nightly sync both ways | both engines' audits; the sync's account (`'shop'@'%'` with `ALL`), its watermark, `utf8mb3` product names cut on the way | none: an audit of both |
| C2 "The practices we bought" | clinic: the acquired group's booking system on MySQL, bookings synchronised with `vet-scheduling` | duplicate bookings from a case-insensitive match; `DATETIME` against `timestamptz` shifting appointments an hour | `mysql-to-pg`: fold it into `vet-scheduling`, or `propose` with `no-go` acceptable if the vendor contract runs two more years |
| C3 "The helpdesk knows everyone" | shop or clinic: the helpdesk on MySQL holds a copy of customers' contact data | the copy against the data register (an undeclared flow); the helpdesk's backups unencrypted | none |
| C4 "The analytics tool" | shop: web analytics on MySQL, visitor logs kept forever | retention against the register; the binlogs filling the disk | none |
| C5 "One engine, please" | any: the new CTO wants one engine | which tool can move (the storefront cannot: MySQL only, as S9), which can (the time tracking) | `propose` per tool, the expected answers mixed (`go` for one, `no-go` for another) |

What this shows:

- **Coexistence is the base** (D743): C1, C3 and C4 are audits with
  no mission; a migration (S1–S3, S5, S8, C2) or a recommendation (S6,
  S7, S9–S12, C5) is a mission on top of a two-engine estate.
- **Some seeds need no MySQL node** (S4, S6, S12): PostgreSQL audits
  whose brief raises a migration. They can be played once v1.2's
  `change` resolution exists, before the `mysql` brick.
- **"Do not migrate" is an accepted answer** (D741): the answer key's
  change entry carries the expected recommendation (`go`, `no-go`,
  `either`) and the reasoning that must appear.
- **Both directions are carried out** (D742): `pg-to-mysql` changes
  need a MySQL target node and the reverse tool (O353), and the §7.2
  catalogue.
