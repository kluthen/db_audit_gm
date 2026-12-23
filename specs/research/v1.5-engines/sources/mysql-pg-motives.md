# MySQL <-> PostgreSQL migrations: real motives, how they went, what broke

Date checked: 2026-12-02. Scope: MySQL 5.6–9.x (8.4 LTS current), MariaDB, PostgreSQL 9.x–18, managed variants (Aurora, RDS, PlanetScale/Vitess, Neon, Supabase).
Convention: every claim carries its source URL. "UNCONFIRMED" = plausible or common practice, but no source verified in this research.
Most write-ups are the company's own account (one side's view). Old cases (Uber 2016, PG 9.2) describe engine versions that have since changed. Each case says how much of it still holds.

---

## 1. Cases: PostgreSQL -> MySQL

### 1.1 Uber, 2016 (PG 9.2 -> MySQL/InnoDB under its "Schemaless" sharding layer)
- **Stated motives** (Evan Klitzke, 26 Jul 2016, https://www.uber.com/blog/postgres-to-mysql-migration/):
  - *Write amplification*: PG's tuples are immutable and indexes point at physical tuple locations. Updating one field writes a new tuple, so every index gets a new entry, all of it WAL-logged. Their example table had 12 indexes, all touched by a one-field change.
  - *Replication bandwidth*: physical WAL is verbose. Cross-country replication (West Coast primary, East Coast replicas) was expensive, and WAL archiving fell behind at peak.
  - *Data corruption*: a PG 9.2 bug (certain minor releases only) made replicas follow timeline switches wrongly. Inactive tuples stayed visible and queries returned duplicate rows. The fix was resyncing replicas from snapshots, a few at a time.
  - *Replica MVCC*: on a hot standby, long replica queries conflict with WAL replay and get cancelled. ORMs hid transaction boundaries (e.g. a transaction left open while sending an email).
  - *Upgrades*: physical replication can't cross major versions. pg_upgrade meant hours without primary traffic, plus a rebuild of every replica. They did 9.1->9.2 once, couldn't repeat it, and stayed on 9.2 when 9.5 was current. pglogical existed but wasn't in core.
  - *Connections*: process per connection scaled poorly past a few hundred active connections, so they ran pgbouncer. Application bugs leaving sessions "idle in transaction" caused extended downtime. InnoDB's thread-per-connection handled ~10,000 connections.
  - *Cache*: PG relies on the OS page cache. On a 768 GB replica only ~25 GB was PG's own memory. InnoDB has its own buffer pool.
- **MySQL advantages claimed** (same source): secondary indexes point at the primary key (clustered index), so only the indexes whose columns changed are updated. Updates are in place, with old versions in the undo/rollback segment. Logical binlog replication is compact and works across versions, which allows rolling upgrades. The author admits secondary lookups cost two index searches.
- **Rebuttals**:
  - Markus Winand (29 Jul 2016, https://use-the-index-luke.com/blog/2016-07-29/on-ubers-choice-of-databases) calls the clustered-index cost "a pretty big disadvantage" for secondary-index-heavy workloads. He notes HOT updates avoid index writes in many cases, and concludes Uber wanted a key/value store with a SQL front end, not general database advice.
  - Robert Haas (EDB, Nov 2016, https://www.enterprisedb.com/blog/ubers-move-away-postgresql): what Uber really wanted was logical replication, which core PG lacked at the time. HOT vs non-HOT updates explain part of the write amplification.
  - pgsql-hackers thread "Why we lost Uber as a user" (Jul 2016, e.g. https://www.postgresql.org/message-id/57992863.8050806%40agliodbs.com), summarised by LWN (https://lwn.net/Articles/696085): community consensus was that several points were real areas to improve.
- **Did it age?** Logical replication entered core PG in 10 (2017), giving a cross-version upgrade path. The write-amplification, process-per-connection and vacuum design remain. The corruption bug was specific to 9.2 minors. The two strongest points today are write amplification on many-index update-heavy tables and connection scaling. Haas and Winand say the rest is workload fit.
- **Counter-move flavour**: Uber started on PHP + MySQL (LAMP) around 2009. In the ~2011 rewrite, its Python "API" service used PostgreSQL. The 2016 post took it back to MySQL (via Schemaless). Sources: https://highscalability.com/brief-history-of-scaling-uber/ and https://www.uber.com/blog/tech-stack-part-one-foundation/. Secondary sources only for the 2009 LAMP detail. It was not a deliberate "MySQL -> PG" migration: PG came with a rewrite.

### 1.2 Yelp, 2024 (Reservations service, Django, PG -> Yelp-standard MySQL)
Source: Alex Toumazis, 7 Oct 2024, https://engineeringblog.yelp.com/2024/10/migrating-from-postgres-to-mysql.html
- **Motive**: *team skills / platform standardisation*, not performance. PG was used nowhere else at Yelp, so only a few long-tenured engineers could handle its outages, and infra teams supported standard tooling only. The service could not go offline or lose a reservation.
- **PG features that had to be rewritten**:
  - Array columns: packed into fixed-length strings.
  - Triggers used for change propagation: replaced by post-commit AMQP publishing in `save()`. Bulk ORM operations were removed because they bypass `save()`.
  - A trigger preventing double-booking: replaced by a 15-minute-slot table locked with `SELECT ... FOR UPDATE`, which needed a backfill of millions of rows.
- **Method**:
  - Model/queryset mixins dual-wrote to both databases, nested so most failures rolled both back.
  - A router plus a per-request flag pinned all reads of a request to one database.
  - Phases: (1) read PG, write both, cross-check; (2) read MySQL; (3) write MySQL first; (4) turn off PG writes months later.
  - ProxySQL in the path. Timeline: proof of concept mid-2022, about a year of build, months of rollout.
- **What broke / surprised**:
  - Mixing explicitly set primary keys with sequence-generated ones broke later PG inserts: the sequence fell behind the explicit IDs.
  - ProxySQL memory blew up: Django's random savepoint names made every query digest unique. Fixed with a setting.
  - Bulk -> per-object writes caused logic gaps and performance concerns.
  - They should have rerun a clean full backfill after fixing bugs.
  - The analytics pipeline read PG directly and was the last blocker to decommissioning.
  - Performance got better on the standard stack thanks to existing tuning and monitoring.

### 1.3 Etsy, ~2010 (monolithic PG -> horizontally sharded MySQL, later Vitess)
- Started on one Postgres database and moved to sharded MySQL with a lookup table and master-master pairs. Sources: Etsy/Percona Live 2015 talk "Just shard it" (https://speakerdeck.com/zmagg/just-shard-it); MySQL customer page listing Etsy's "Migrating from PostgreSQL to MySQL Without Downtime" talk (https://www.mysql.com/customers/view/?id=1205).
- Reports in April 2026 say Etsy finished a ~5-year move of ~1,000 shards / ~425 TB to Vitess (https://infoq.com/news/2026/04/etsy-vitess-sharding-migration).
- **UNCONFIRMED**: the exact year and stated motive of the PG exit (talk content not retrieved). The usual account is "scale-out through sharding", but it is not verified here.

### 1.4 Pattern: "MySQL for sharding/scale-out" (Vitess, PlanetScale), generic
- Slack (MySQL from day one) moved to Vitess starting 2017, ruling out NoSQL/NewSQL to keep the relational model. Changing storage layout, row format and moving to Vitess in one migration meant "three times the complexity". Sources: https://slack.engineering/scaling-datastores-at-slack-with-vitess/ ; https://www.percona.com/blog/percona-live-2018-migrating-to-vitess-at-slack-scale/
- That is MySQL -> Vitess, not PG -> MySQL. It explains why a PG shop hitting the single-primary write ceiling *looked at* MySQL: for years Vitess was the mature open-source sharding layer.
- That argument has weakened:
  - PlanetScale launched managed Postgres (GA 2025) and Neki, a Vitess-team sharding layer for Postgres (preview). Sources: https://planetscale.com/blog/planetscale-for-postgres-is-generally-available ; https://planetscale.com/blog/introducing-neki ; InfoQ Oct 2025 https://infoq.com/news/2025/10/planetscale-metal-postgres
  - Figma sharded RDS Postgres itself with DBProxy (evaluated CockroachDB, TiDB, Spanner and Vitess). Nine months to the first partitioned table; first sharded tables live Sept 2023. Sources: https://www.figma.com/blog/how-figmas-databases-team-lived-to-tell-the-scale/ ; https://simonwillison.net/2024/Mar/14/how-figmas-databases-team-lived-to-tell-the-scale
  - OpenAI kept ChatGPT on one unsharded PG primary plus many replicas, moving reads off the primary (Jan 2026). Source: https://openai.com/index/scaling-postgresql/ ; https://www.infoq.com/news/2026/02/openai-runs-chatgpt-postgres

### 1.5 Pattern: "vacuum / XID wraparound pain" (motive cited for leaving PG, generic)
These outages are often cited as PG operational risk. No source here shows either company leaving PG because of them.
- Sentry, 20 Jul 2015: down most of a US working day from transaction ID wraparound protection. Source: https://blog.sentry.io/transaction-id-wraparound-in-postgres
- Mailchimp Mandrill, Feb 2019. Source: https://mailchimp.com/what-we-learned-from-the-recent-mandrill-outage/ (summary: https://byu-se.github.io/idb/incidents/5.html)
  - Nov 2018: XIDs seen at about half the limit at peak; a backlog ticket was filed for monitoring.
  - 3 Feb 2019: a write spike on 1 of 5 PG instances. Autovacuum fell behind and the database entered wraparound-protection shutdown.
  - Resolved 5 Feb. Customers refunded.
- Mechanism in the official docs: https://www.postgresql.org/docs/current/routine-vacuuming.html (32-bit XIDs; the database refuses new XIDs near wraparound; anti-wraparound vacuum).
- MySQL's analogue is purge lag / a growing history list length when long transactions block undo purge (https://dev.mysql.com/doc/refman/8.4/en/innodb-purge-configuration.html). It degrades performance and disk use instead of stopping writes. Note: the comparison is my inference, not a sourced claim.

---

## 2. Cases: MySQL -> PostgreSQL

### 2.1 GitLab drops MySQL, 2017–2019 (deprecated 2017, removed 12.1, 2019)
Sources: blog https://about.gitlab.com/blog/2019/06/27/removing-mysql-support/ ; issue https://gitlab.com/gitlab-org/gitlab-foss/-/issues/51173 ; removal issue https://gitlab.com/gitlab-org/gitlab-foss/issues/52442 ; coverage https://www.devclass.com/ci-cd/2019/07/03/gitlab-finally-cuts-loose-from-pain-in-the-a-mysql/1620409
- **Motives (issue 51173)**:
  - Limited modern SQL support: no CTEs in MySQL 5.x, so nested groups needed `if mysql?` branches, and Cycle Analytics used temp tables that "will not scale".
  - CI wanted `jsonb`.
  - MySQL can't index arbitrary-length binary columns; the workaround indexes the first 20 bytes.
  - Column-length and charset hacks were needed, or MySQL refuses to store data.
  - PG partitioning was blocked by keeping triggers MySQL-compatible.
  - MySQL was already unsupported for Geo/DR/Helm.
- **Usage**: under 1% of instances, ~0.25% of paid customers. These figures come from planning-issue summaries; I did not see them first-hand. Treat them as reported.
- **Migration path**: move to the bundled PostgreSQL before or when upgrading to 12.1+, or stay on an older version.

### 2.2 Mattermost deprecates MySQL (v11, late 2025)
Sources: https://mattermost.com/blog/mattermost-postgresql-support-policy/ ; https://docs.mattermost.com/deployment-guide/postgres-migration.html ; https://docs.mattermost.com/deployment-guide/postgres-migration-assist-tool.html
- **Motive**: "streamline development and focus on more efficient and optimized features". The vendor dropped the second engine, so every self-hoster has to migrate.
- **Method**: the vendor's `migration-assist` tool (MySQL readiness check, PG schema creation, generated pgloader config). pgloader also comes as the `mattermost/pgloader` image. Direct MariaDB -> PG migration is not supported.
- **What broke**: MySQL 8.4 disables `mysql_native_password` by default and 9.0 removes it (https://dev.mysql.com/doc/refman/8.4/en/native-pluggable-authentication.html). The pgloader image can't do `caching_sha2_password`, so migrations from MySQL 8.4 failed to connect. One user put ProxySQL in front. Source: https://forum.mattermost.com/t/solved-cant-migrate-10-0-0-from-mysql-8-4-to-postgres-due-to-mysql-auth-changes/19694

### 2.3 SonarQube drops MySQL (7.9 LTS, 2019)
Source: https://community.sonarsource.com/t/end-of-life-of-mysql-support/8667
- Already unsupported for Data Center Edition from 6.7. Reason given: "product excellence / consistent experience".
- Supported databases left: PostgreSQL, Oracle, SQL Server. Free PG was the obvious target.
- Vendor MySQL->PG migrator for 6.7–7.8. Path: migrate on the current version, then upgrade.
- OpenProject did the same: https://www.openproject.org/de/deprecating-mysql-support

### 2.4 OpenStreetMap, April 2009 (MySQL -> PostgreSQL during API 0.6)
Sources: https://wiki.openstreetmap.org/wiki/API_v0.6/2009_Migration_testing ; https://www.openstreetmap.org/wiki/Database ; https://lists.openstreetmap.org/pipermail/dev/2009-March/014536.html
- The switch was bundled with an API version change, partly over problems with MySQL. Parallel MySQL and PG CI builds ran first.
- Cutover 19 Apr 2009; the Rails config commit followed. Tooling (Osmosis) gained PG tasks.
- Lesson: bundle the engine switch with an already-planned breaking change.
- **UNCONFIRMED**: the specific MySQL problems. PostGIS / geospatial is the usual explanation but was not verified here.

### 2.5 CodePen, early 2022 (MySQL 5.6 -> PostgreSQL 13 on AWS)
Source: https://blog.codepen.io/2022/01/20/351-moving-to-postgresql-from-mysql/ (podcast; Chris Coyier and CTO Alex Vazquez)
- **Motives**:
  - *Forced upgrade*: MySQL 5.6 was old, and going to MySQL 8 looked like as much work as going to PG.
  - PG's momentum and community.
  - "Tech minimalism" for a 9-person team: PG could replace Elasticsearch for search and also cover analytics and job queues.
  - A data-heavy project coming up made it "now or never".
- **Method**:
  - pgloader in Docker for local rehearsal; a production-like staging environment (Pulumi); 10–15 full rehearsals to time it.
  - AWS DMS full load (~12 h) plus CDC; the largest table lagged 30–45 s.
  - An app-level read-only flag at the single save choke point; new web servers already reading PG; traffic switch via Cloudflare. Writes were blocked about 1 minute.
  - **No reverse replication: roll forward only.**
- **What broke**:
  - Misread the migration tool's docs on text-column size limits, which caused a data problem fixed afterwards. That matches DMS's *limited LOB mode* default: values above the max LOB size (default 32 KB) are truncated, and the truncation shows only in the task log (https://docs.aws.amazon.com/dms/latest/userguide/CHAP_BestPractices.html). Connecting their incident to this setting is my inference.
  - Missed hand-written SQL (top-Pens query, a staff dashboard) needed PG syntax.

### 2.6 Pattern: Oracle stewardship of MySQL (licensing / governance motive)
- **2013, MySQL -> MariaDB (same family)**: Wikimedia moved en/de Wikipedia from MySQL 5.1 to MariaDB 5.5. "Not performance driven"; motive was preference for free software and no split community/enterprise codebase. Sources: https://mariadb.com/kb/en/wikipedia-adopts-mariadb ; https://www.i-programmer.info/news/84-database/5801-wikipedia-switches-to-mariadb.html
- **2025–2026, current**:
  - Oracle cut a large share of the core MySQL team in Sept 2025; Monty Widenius said he was "heartbroken" (https://www.theregister.com/2025/09/11/oracle_slammed_for_mysql_job/).
  - Reports said the public MySQL repo had no commits for over three months (https://www.devclass.com/databases/2026/01/13/open-source-mysql-repository-has-no-commits-in-more-than-three-months/4079594 ; https://infoq.com/news/2025/12/mysql-declining-development).
  - Percona-led open letter asking Oracle for a neutral foundation, 17 Feb 2026 (https://www.percona.com/blog/an-open-letter-to-oracle-lets-talk-about-mysqls-future/ ; https://www.theregister.com/2026/02/17/mysql_foundation_oracle_letter/).
  - Oracle promised more Community Edition features and a roadmap in Feb 2026 (https://heise.de/-11179437).
  - "OurSQL Foundation" launched May 2026 (https://www.theregister.com/databases/2026/05/26/mysql-faithful-launch-oursql-foundation-to-keep-oracle-honest/5246451). Overview: "devs mull future options" (https://www.theregister.com/2026/01/23/mysql_post_oracle/).
  - Caveat: the "50% cut" framing comes from advocacy sources, and Percona itself argues MySQL is not abandoned.
  - Believable 2026 board-level motive: "is MySQL's future safe?". The calm answers are MySQL 8.4 LTS, Percona Server or MariaDB, not necessarily PG.
- **MariaDB is not a drop-in MySQL 8 replacement**:
  - JSON is a LONGTEXT alias; `CAST(... AS JSON)` fails.
  - GTID formats are incompatible, so hybrid replication must use file/position.
  - No `caching_sha2_password`; no `SET PERSIST`.
  - Sources: https://mariadb.com/kb/en/incompatibilities-and-feature-differences-between-mariadb-104-and-mysql-80 ; https://mariadb.com/kb/en/replication-compatibility-between-mariadb-and-mysql/

### 2.7 Pattern: lifecycle / managed-service pricing as the trigger
- **MySQL 8.0 reached end of life in April 2026** (8.0.46). Oracle points to 8.4 LTS or Innovation releases. HeatWave cloud patches 8.0 until April 2027, then auto-upgrades. Sources: https://dev.mysql.com/doc/relnotes/mysql/8.0/en/ ; https://blogs.oracle.com/mysql/endoflife-of-heatwave-mysql-80-version
- **AWS RDS/Aurora Extended Support**:
  - Old major versions are billed per vCPU-hour after standard support ends.
  - RDS MySQL 5.7: charged from 1 Mar 2024. Aurora MySQL v2: billed from 1 Dec 2024.
  - In June 2026, 5.7 Extended Support was extended to 30 Jun 2029 at "Year 3" pricing.
  - Sources: https://aws.amazon.com/blogs/aws/your-mysql-5-7-and-postgresql-11-databases-will-be-automatically-enrolled-into-amazon-rds-extended-support ; https://aws.amazon.com/about-aws/whats-new/2026/06/rds-mysql-es-extension ; https://docs.aws.amazon.com/AmazonRDS/latest/AuroraMySQLReleaseNotes/AuroraMySQL.release-calendars.html
  - Story use: an upgrade forced by the bill becomes the occasion to ask "upgrade, or switch engines?". That is CodePen's reasoning in 2.5.
- **PlanetScale Hobby tier removed** (announced 6 Mar 2024, databases slept from 8 Apr 2024). Hobby users moved to Neon or Supabase (both PG, so a cross-engine move) or to TiDB Serverless (MySQL-compatible). Sources: https://planetscale.com/docs/plans/hobby-plan-deprecation-faq ; https://smashingmagazine.com/2024/04/end-of-free-tier/ ; https://blog.logrocket.com/11-planetscale-alternatives-free-tiers ; layoffs context https://www.theregister.com/2024/03/11/planetscale_lays_off_staff_and/
- **Neon acquired by Databricks** (announced 14 May 2025, ~$1B reported). The acquisition itself is a "vendor changed hands" motive. Sources: https://databricks.com/company/newsroom/press-releases/databricks-agrees-acquire-neon-help-developers-deliver-ai-systems ; https://siliconangle.com/2025/05/14/databricks-buys-serverless-database-startup-neon-reported-1b/
- **Aurora MySQL -> Aurora PostgreSQL**: no public customer case study found. AWS's public PG migration stories are almost all Oracle/SQL Server -> Aurora PG (e.g. NYT, https://aws.amazon.com/blogs/database/the-new-york-times-cut-oracle-migration-time-from-18-months-to-18-weeks/). **UNCONFIRMED** as a common real-world move; fine as fiction.

### 2.8 Pattern: framework / ORM defaults (generic)
- **WordPress**: recommends MySQL 8.4+ or MariaDB 10.11+; PostgreSQL isn't mentioned (https://wordpress.org/about/requirements/). A WordPress estate cannot "move to PG" without dropping WordPress or using unsupported shims, so a "migrate the WP site to PG" request is a wrong call.
- **Django**: works on both, but its MySQL notes are a trap list (https://docs.djangoproject.com/en/5.2/ref/databases/):
  - The default `utf8mb4_0900_ai_ci` collation compares case-insensitively; formsets validate uniqueness case-sensitively, so you get an `IntegrityError` on save.
  - Django wants READ COMMITTED, not MySQL's REPEATABLE READ ("data loss is possible", `get_or_create` anomalies).
  - `TextField` can't be unique; unique `CharField` is capped at 255; `TIMESTAMP` needs `USE_TZ=False`.
  - PG extensions are first-class via `CreateExtension`.
- **Laravel 11**: default connection changed from MySQL to SQLite (https://laravel.com/docs/11.x/database ; https://laraveldaily.com/post/laravel-11-change-default-sqlite-to-mysql).
- **Rails**: default is SQLite. **UNCONFIRMED**: no Rails page checked here. GitLab (2.1) shows the Rails side: features gated on `jsonb` and CTEs.

---

## 3. Technical differences that drive the moves and break the migrations (official docs)

| Topic | MySQL / InnoDB | PostgreSQL | Typical breakage |
|---|---|---|---|
| MVCC & cleanup | In-place update; old versions in undo; purge thread; history list length grows under long transactions (https://dev.mysql.com/doc/refman/8.4/en/innodb-purge-configuration.html) | New tuple per update; VACUUM/autovacuum; 32-bit XID wraparound protection stops writes (https://www.postgresql.org/docs/current/routine-vacuuming.html) | MySQL->PG: update-heavy "counter" tables bloat; nobody tunes autovacuum. PG->MySQL: long reporting transactions bloat undo. |
| Table layout | Clustered on PK; secondaries carry the PK (https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html) | Heap + indexes with tuple pointers; HOT updates | Random UUID PKs fragment InnoDB; wide PKs inflate every secondary index (inferred from the docs) |
| Replication | Binlog (row/statement/mixed), GTID; cross-version replicas | Physical WAL streaming (same major); logical replication since PG 10 (https://www.postgresql.org/docs/current/logical-replication.html) | PG logical replication doesn't copy DDL or sequences; MariaDB/MySQL GTIDs incompatible |
| Connections | Thread per connection | Process per connection; pooler (pgbouncer) usual (Uber post) | MySQL->PG: an app with 3,000 connections and no pooler falls over at cutover |
| DDL | Atomic DDL since 8.0 but implicit commit, not transactional (https://dev.mysql.com/doc/refman/8.4/en/atomic-ddl.html ; https://dev.mysql.com/doc/refman/8.4/en/implicit-commit.html) | DDL inside transactions (most statements) | PG->MySQL: a half-applied migration can't be rolled back |
| Strictness | Default 8.4 sql_mode = ONLY_FULL_GROUP_BY, STRICT_TRANS_TABLES, NO_ZERO_IN_DATE, NO_ZERO_DATE, ERROR_FOR_DIVISION_BY_ZERO, NO_ENGINE_SUBSTITUTION. Without strict mode, bad values are "adjusted" with a warning (https://dev.mysql.com/doc/refman/8.4/en/sql-mode.html) | Always strict | Legacy databases with `sql_mode=''` hold `0000-00-00` dates, silently truncated strings, `'abc'`->0; pgloader turns zero dates into NULL (https://pgloader.readthedocs.io/en/latest/ref/mysql.html) |
| GROUP BY | Lenient without ONLY_FULL_GROUP_BY | Strict (functional dependency on PK allowed) | Reports that "worked" on MySQL error out on PG, or were silently wrong all along |
| Upsert | `INSERT ... ON DUPLICATE KEY UPDATE` (fires on *any* unique key) | `INSERT ... ON CONFLICT (cols) DO UPDATE` (named target) (https://www.postgresql.org/docs/current/sql-insert.html) | Semantics differ on tables with several unique keys |
| Keys | AUTO_INCREMENT | sequences / `GENERATED ... AS IDENTITY`; pgloader maps to serial/bigserial | Explicit-ID inserts leave sequences behind -> duplicate-key errors after cutover (Yelp 1.2) |
| Types | UNSIGNED ints, inline ENUM, SET, TINYINT(1) used as boolean, DATETIME vs TIMESTAMP | No unsigned (pgloader widens: unsigned int->bigint), ENUM as `CREATE TYPE`, no SET, real boolean; DATETIME/TIMESTAMP -> timestamptz by default (pgloader doc) | `TINYINT(1)` holding 0..9 statuses becomes boolean; time zone shift on DATETIME -> timestamptz |
| Charset / case | utf8 = utf8mb3 (deprecated; 3-byte, no emoji) (https://dev.mysql.com/doc/refman/8.4/en/charset-unicode-utf8mb3.html); default collation is case- and accent-insensitive (Django doc) | Deterministic collations by default; `citext` or nondeterministic ICU collations for CI (https://www.postgresql.org/docs/current/collation.html) | Logins/emails that matched case-insensitively stop matching; unique indexes that allowed only one "Bob"/"bob" now allow both |
| Identifiers | Table names case-sensitive on Linux depending on `lower_case_table_names` | Unquoted identifiers folded to lowercase; pgloader downcases by default (pgloader doc) | Mixed-case names need quoting everywhere |
| Code | Stored procedures, triggers, events in MySQL dialect | PL/pgSQL, trigger functions, pg_cron | pgloader: "Triggers are not migrated"; DMS doesn't migrate secondary indexes, FKs, users or procs (https://docs.aws.amazon.com/dms/latest/userguide/CHAP_BestPractices.html) |
| Auth | caching_sha2_password default; mysql_native_password disabled in 8.4, removed in 9.0 | SCRAM-SHA-256 | Older migration tools and drivers can't connect (Mattermost 2.2) |

**Tools**:
- pgloader for MySQL -> PG (casting rules, no triggers, `downcase identifiers`): https://pgloader.readthedocs.io/en/latest/ref/mysql.html
- AWS DMS (+ DMS Schema Conversion) both directions; limited LOB mode truncates and the truncation appears only in the task log: https://docs.aws.amazon.com/dms/latest/userguide/CHAP_BestPractices.html
- Debezium CDC reads the MySQL binlog / PG logical decoding: https://debezium.io/documentation/reference/stable/connectors/mysql.html
- mysqldump / pg_dump: same engine only, plus hand conversion.
- Application dual writes (Yelp).
- Vendor tools: Mattermost migration-assist, the SonarQube migrator.
- A practitioner reported pgloader heap exhaustion on big tables, zero-date and 63-character identifier problems, then used Debezium instead (individual blog, anecdotal): https://dev.to/wwr0ngn4m3/zero-downtime-mariadb-postgresql-migration-why-the-usual-tools-fell-short-and-how-debezium-cdc-424f

---

## 4. Scenario seeds
"Sourced" names the case the story borrows from. Everything about the fictional customer is invented.

**S1. MySQL -> PG: "The bill made us do it" (sourced: CodePen 2.5, AWS Extended Support 2.7).** A mid-size ticketing firm runs RDS MySQL 5.7 and has paid Extended Support since 2024. Finance wants it gone. The CTO says "if we must upgrade anyway, go to Aurora PostgreSQL and drop Elasticsearch". DMS full load plus CDC is already configured in limited LOB mode at the default 32 KB.
- Traps: the venue `seating_json` and event descriptions above 32 KB are truncated; the truncation shows only in the DMS task log.
- Traps: `sql_mode=''` on the old parameter group hides 0000-00-00 dates and silently truncated strings.
- Traps: there is no rollback path back to MySQL.
- A good DBA asks whether going to MySQL 8.4 is cheaper. The PG move can still be right, but players must show the trade-off.

**S2. MySQL -> PG: "The vendor dropped MySQL" (sourced: Mattermost 2.2 / SonarQube 2.3 / GitLab 2.1).** The customer's self-hosted chat or code-quality tool announces MySQL end of support. The ops team upgraded MySQL to 8.4 last month.
- Traps: the vendor's pgloader image can't authenticate with `caching_sha2_password`, and `mysql_native_password` is off by default in 8.4.
- Traps: the same MySQL instance also hosts a MariaDB-era plugin schema.
- Traps: ops want to `pg_dump` back into MySQL "in case".
- Correct move: migrate on the current app version first, then upgrade the app (the SonarQube rule).

**S3. MySQL -> PG: "We need PostGIS" (generic; OSM 2.4 for flavour, motive UNCONFIRMED).** A delivery-zones startup does geo math in PHP over MySQL lat/lon columns and wants PostGIS.
- Traps: the main tables use `utf8` (= utf8mb3), and Brazilian and emoji street names were already mangled on insert.
- Traps: the default collation is case-insensitive, so customer emails `Bob@x` and `bob@x` were "the same" user. After migration, logins fail and the unique index lets duplicates in. Answer: `citext` or a nondeterministic collation.
- Traps: `TINYINT(1)` `status` holds 0..4, and pgloader's default casts it to boolean.

**S4. MySQL -> PG: "Our upserts double-count" (generic).** A loyalty-points service migrated last quarter, and finance sees drift.
- Traps: `ON DUPLICATE KEY UPDATE` on a table with two unique keys was translated to `ON CONFLICT (id)`. Conflicts on the other key now error, and a retry loop re-adds points.
- Traps: rows inserted with explicit IDs during the backfill left the identity sequence behind, so new inserts hit duplicate keys (Yelp 1.2 bug pattern).
- Traps: a nightly report used non-aggregated columns in GROUP BY and was silently wrong on MySQL all along.

**S5. PG -> MySQL: "Nobody here knows Postgres" (sourced: Yelp 1.2).** After an acquisition, the parent company runs a MySQL platform team and the acquired booking service runs on PostgreSQL. The plan: dual writes from the app, then cutover.
- Traps: triggers enforcing no double-booking have no MySQL equivalent in the plan.
- Traps: array columns and a `jsonb` GIN index.
- Traps: bulk ORM updates bypass the dual-write hooks.
- Traps: the BI team reads PG directly.
- Traps: DDL is no longer transactional, so a failed migration leaves half a schema.
- Players should audit trigger usage via logs before switching.

**S6. PG -> MySQL: "Vacuum ate our weekend" (sourced: Sentry 2015 / Mandrill 2019 mechanism).** A payments-webhook processor hit wraparound-protection shutdown on one shard. The CEO now wants MySQL "because it has no vacuum".
- Traps: autovacuum was throttled with defaults on a 2 TB append-and-update table, XID-age monitoring was a backlog ticket, and an idle-in-transaction session from a reporting tool held back the xmin horizon.
- A good DBA fixes the monitoring and the vacuum settings, and points out that MySQL's purge lag has the same root cause (long transactions). **WRONG-CALL candidate if they still push the migration.**

**S7. PG -> MySQL: "We need to shard" (sourced: Uber 1.1, Slack/Vitess 1.4).** A ride-hailing-style dispatch service with update-heavy trip rows and 14 indexes is saturating its single PG primary on writes. A staff engineer proposes MySQL + Vitess.
- Traps: Uber-style write amplification is real here (non-HOT updates on many indexes).
- Traps: the PK is a random UUIDv4, which will fragment InnoDB's clustered index.
- Traps: cross-shard joins are used by the ops dashboard.
- A strong answer weighs dropping redundant indexes, fillfactor/HOT, PG sharding options (Figma-style proxy, PlanetScale Neki preview) against Vitess. Either answer can be right if justified.

**S8. PG -> MySQL: "The free tier vanished" (reversed: PlanetScale 2024 drove the opposite direction).** A small SaaS on a serverless PG provider sees prices change after its vendor is acquired, and a MySQL-compatible serverless offer looks cheaper.
- Traps: PG-only features (`RETURNING`, partial indexes, `ON CONFLICT ... WHERE`, enums as types, `timestamptz` semantics) appear throughout the ORM code.
- Traps: identifiers are mixed-case and quoted.
- Traps: the app relies on transactional migrations.
- **Mostly invented (UNCONFIRMED as a real pattern).**

**S9. WRONG CALL: "Move WordPress to Postgres" (sourced: WordPress requirements 2.8).** Marketing's WordPress plus WooCommerce runs on MySQL 5.7. A new IT director wants "everything on PostgreSQL" for standardisation.
- WordPress supports only MySQL/MariaDB, so the right advice is to upgrade to MySQL 8.4 or MariaDB 10.11+, fix the `utf8mb3` tables, and leave the engine alone.
- Traps: a shim plugin "that works on dev".

**S10. WRONG CALL: "Oracle is killing MySQL, flee to Postgres" (sourced: 2.6 news 2025–26).** After headlines about Oracle's MySQL layoffs, the board orders a 6-week migration of a 40-table MySQL 8.0 order system with 200 stored procedures and events.
- MySQL 8.0 is end of life (Apr 2026), so *something* must happen. The calm answer: MySQL 8.4 LTS (or Percona Server) now, then a planned evaluation.
- The rushed move loses procedures (pgloader doesn't migrate triggers; DMS doesn't migrate procedures).
- Traps: `ONLY_FULL_GROUP_BY` and strict-mode surprises even on the 8.0 -> 8.4 path.

**S11. WRONG CALL: "Move to MariaDB, it's the same thing" (sourced: MariaDB compatibility docs 2.6).** A team escaping Oracle picks MariaDB as a "drop-in" for MySQL 8.4 and plans replication-based cutover.
- Traps: GTID formats are incompatible, so file/position replication is needed.
- Traps: JSON columns are LONGTEXT on MariaDB, and `CAST(... AS JSON)` and `->>` usage breaks.
- Traps: the app user uses `caching_sha2_password`, which MariaDB doesn't support.
- Not necessarily wrong, but "drop-in" is the lie the players should catch.

**S12. Counter-move: "We left, now we're going back" (sourced loosely: Uber 1.1).** A company moved MySQL -> PG in 2019 for JSONB. It now has 3,000 app connections without a pooler, constant `too many clients`, and a vocal ex-MySQL team lead proposing a return.
- The real fault is connection handling (process per connection, no pgbouncer) plus idle-in-transaction sessions, not the engine.
- **WRONG-CALL candidate.** Players should find the pooler gap and the ORM holding transactions open.

---

## 5. Gaps and uncertainty
- I did not read the full text of the GitLab blog post (page didn't render). GitLab motives come from issue 51173; usage percentages are second-hand.
- Etsy's PG exit motive and year are not confirmed.
- OSM's specific MySQL problems are not confirmed.
- Rails' default database was not checked.
- No first-hand Aurora MySQL -> Aurora PG customer case study exists in what I searched.
- No verified "moved and moved back" case beyond Uber's LAMP -> (rewrite with PG) -> MySQL path.
- Robert Haas's EDB post: only excerpts were read.
- The PlanetScale for Postgres GA date is not pinned (2025, per InfoQ Oct 2025). Neki is in preview per PlanetScale docs; page titles say "now available", which is inconsistent.
