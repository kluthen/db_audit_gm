# v1.5 engines: research log

Status: append-only research log. Each entry is dated and says what was
**verified** (read in source at a cited commit, or on a live official
page) and what is **inferred** or estimated. No image was built, no
container run and no stack touched: every footprint figure is a vendor
figure or an estimate, to measure.

## L1 (2026-12-02): the game, as it stands

Read by the spec writer on `dev` `6578d4b` (this branch's base).

- **Roles** (formats.md "Roles", a proposed list): `bastion`,
  `producer`, `queue`, `database`, `pooler`, `transformer`, `consumer`,
  `monitoring`, `backup`, `api`. `queue` exists and has no brick yet.
- **Bricks' limits**: `postgres` 1 CPU / 1G; exporters 0.245 / 122M;
  Prometheus and Grafana 0.495 / 378M; scheduler 0.25 / 128M; bastion
  0.5 / 256M. v0.2's one-host scenario fits 2 CPU / 4G / 8G
  (platform.md).
- **Every node carries the node-health script**, mounted by
  `prometheus` as companion material; a receiving image must provide
  s6-overlay v3 and the script's commands (formats.md, "Companion
  material mounted into other nodes"). So no upstream image (apache/kafka,
  clickhouse, timescale) fits as it is: each v1.5 brick is built on the
  game's `debian:13-slim` base, as v1.2 already decided for MySQL.
- **No node_exporter** in the game; metrics come from the exporters,
  the node-health script and Prometheus's own targets.
- **Purpose job methods**: `script`, `procedure`, `pg_cron` (formats.md,
  the purpose format); a `pg_cron` job's loader rules are the model for
  a new `dbt` method.
- **`postgres_exporter` already collects `replication_slots`**
  (`bricks/postgres-exporter/docs/gm.md`), and the catalogue has
  `pg-abandoned-replication-slot` (a physical slot): the PostgreSQL side
  of CDC monitoring exists.
- **v1.2** (`git show v1.2-spec:...`, approved, unbuilt): engines inside
  a brick (5), the control panel and its action catalogue (6.4), the
  `change` resolution with `propose` for plan-only missions (7.1), MySQL
  designed for later (14, D654, D655, D672), the MySQL-to-PostgreSQL
  trap catalogue (trap-catalogues.md 4).
- **v1.1**: the `managed-db` kind is the `postgres` brick's managed mode
  (fogbank-managed-db.md 2).

## L2 (2026-12-02): upstream, by area

Read by four `web-researcher` agents, all pages checked 2026-12-02.
Their claims on licences and the field are their reading; where they
marked an estimate or an unverified claim it is said so here.

### MySQL

- Lines: 8.4 LTS (8.4.13), 9.7 LTS (9.7.4, notes 2026-10-20; GA
  2026-04-21), innovation 26.10 (calendar versions since 26.7, next LTS
  28.4, per Percona's statement); 8.0 end of life April 2026, 8.0.46
  final. Sources: dev.mysql.com/doc/refman/9.7/en/mysql-releases.html;
  the 9.7.0, 9.7.4 and 26.7.0 release notes; mysql.com/support/eol-notice.html.
- Docker tags: `lts` = 9.7.4.1, `latest` = 26.10.0.1, `8.4` = 8.4.13.1
  (docker-library/official-images, `library/mysql`).
- `mysql_native_password`: deprecated 8.0.34, off by default 8.4,
  removed 9.0 (refman 8.4, native-pluggable-authentication). 8.4's
  changed InnoDB defaults, removed `SLAVE`/`MASTER` syntax and
  `FLUSH HOSTS` (refman 8.4, mysql-nutshell). Binlog on by default,
  30-day expiry (replication-options-binary-log). Buffer pool default
  128 MiB, minimum 5 MiB (innodb-parameters).
- `mysqld_exporter` v0.21.0 (2026-10-22): metric types changed, new
  `innodb_trx` and `schema_size` collectors (GitHub release; README at
  `8feed91`).
- October 2026 CPU: about 98 MySQL fixes, from press reports
  (securityweek); Oracle's risk matrix not opened. **Unverified.**
- Image sizes from Docker Hub's API (compressed). The small-instance
  settings and their 300–400 MB are the researcher's **estimate**.

### MySQL and PostgreSQL migrations, motives

- [sources/mysql-pg-motives.md](sources/mysql-pg-motives.md), copied
  verbatim, a separate report commissioned by the owner "as food for
  thought for scenarios" (checked 2026-12-02): the cases in both
  directions (Uber, Yelp, Etsy, GitLab, Mattermost, SonarQube,
  OpenStreetMap, CodePen; the vacuum outages of Sentry and Mandrill),
  the technical differences table, twelve scenario seeds. Every claim
  carries its URL there; its **UNCONFIRMED** items (Etsy's year and
  motive, OSM's MySQL problems, Rails' default, S8 as a real pattern)
  stay unconfirmed. Used in [mysql.md](mysql.md) 7 and 8.

### TimescaleDB

- 2.32.2 (2026-12-01), 2.32.0 (2026-11-12); PostgreSQL 16, 17, 18 only
  (to 18.6, 17.11, 16.15). Source: GitHub releases.
- Licence: `LICENSE` at `7cd6caa`; `tsl/LICENSE-TIMESCALE` (posted
  2020-09-24); the `-oss` image built `APACHE_ONLY` with the TSL library
  removed (timescaledb-docker `Dockerfile` L119–123 at `35b6091`); the
  feature split from tigerdata.com's editions page (no version stamp,
  taken as current). The TSL reading for the game is the researcher's,
  **not legal advice**.
- Default chunk interval 7 days (`src/dimension.h` L115);
  `max_background_workers` 16 (`src/loader/bgw_counter.c` L23); real-time
  aggregation off by default since 2.13 (PR #6077); logical backup
  rules (tigerdata docs, logical-backup); unique indexes must include
  the partitioning column.
- CVE-2026-29089 (fixed 2.25.2), CVE-2023-25149, CVE-2022-24128 (NVD).
- `postgres_exporter` v0.21.1 (2026-11-18): `extend.query-path`
  deprecated (README at `05ec47a`); `sql_exporter` 0.24.14 (2026-11-16).
- The cagg-lag query through an internal function is **unverified** on
  2.32.

### Columnar

- ClickHouse 26.11.8 (2026-12-02), Apache-2.0; Docker Official Image
  since 2024-11. At `2fe137f`: the entrypoint's `default` user
  (localhost only unless `CLICKHOUSE_SKIP_USER_SETUP`); the
  `<prometheus>` block commented out (config.xml L1252–1269);
  `max_server_memory_usage_to_ram_ratio` 0.9 (L504); parts thresholds
  1000/3000 (MergeTreeSettings.cpp L1216); `merge_with_ttl_timeout` 4h
  (L2294). Low-memory profile: clickhouse.com/docs/operations/tips.
  The cgroup reading of the RAM ratio is **assumed**.
- DeepSeek's exposed ClickHouse (Wiz, January 2025).
- PeerDB v0.37.17, AGPL-3.0; ClickPipes PostgreSQL CDC GA May 2025
  (vendor blog); the "100x" growth is a vendor claim.
- DuckDB 2.0.1 (2.0 LTS 2026-10-21; Quack token server; files not
  readable by older versions); DuckLake 1.0 (2026-04-13); pg_duckdb
  1.2.2 (2026-11-23, PG 19 builds); pg_mooncake 0.3 (2026-11-29,
  Databricks since 2025-10); Citus columnar limits (README at
  `0151b10`); Hydra 1.1.2 (2024-04, team to Supabase 2026-02);
  pg_analytics archived 2025-03-19; MinIO CE archived 2026-04-25; Trino
  484, image about 1.1 GB.
- An unverified "CVE-2026-116366" for ClickHouse was left out.
- The "what DBAs meet" judgement is the researcher's assessment.

### Streaming

- Kafka 4.4.0 (2026-10-22), 4.3.2, 4.2.2; KRaft only since 4.0
  (2025-03-18); combined mode "should be avoided in critical
  deployment environments" (kafka.apache.org/44/operations/kraft). The
  image's `server.properties` at `1156b27` (combined, PLAINTEXT, RF 1,
  `/tmp`); 1 GB default heap (`kafka-server-start.sh`); the native
  image experimental (its README); DLQ replication factor default 3
  (`SinkConnectorConfig.java` L65); override policy default `All`.
- Kafka's CVE list (kafka.apache.org/community/cve-list): CVE-2025-27817,
  27818, 27819 (fixed 3.9.1 / 4.0.0) and a 2026 batch fixed in 4.2.2 /
  4.3.2 / 4.4.0, as the researcher listed them; the 2026 IDs were not
  re-checked by the spec writer.
- Redpanda v26.3.1; repository archived 2026-11-12; the Redpanda
  Community Edition License (updated 2026-11-05) and the previous BSL
  1.1. The reading of its clauses for the game is the researcher's.
- Debezium 3.7.1 (2026-11-06): the PostgreSQL connector's doc at
  `4b4b894` (TOAST placeholder, publication auto-create, failover
  slots, WAL disk consumption); Debezium Server. Post-mortems: Gunnar
  Morling, "The Insatiable Postgres Replication Slot" (2022-11-30), and
  secondary write-ups (AWS blog, dev.to, the Debezium list, a
  Substack RCA).
- `kafka_exporter` 1.11.0 (2026-10-23); JMX exporter 1.7.0; kminion
  2.6.1 (MIT); Burrow 1.9.6; kafka-lag-exporter archived; Apicurio
  Registry 3.3.6; `clickhouse-kafka-connect` 1.7.0.
- PostgreSQL 19 is current (released 2026-11-19, per the researcher's
  reading of the docs); `idle_replication_slot_timeout` from 18
  (**not re-checked**).
- No memory figure was measured or documented for Debezium Server or
  Connect.

### Transformations

- dbt-core 1.12.8 (2026-12-02), 1.11.17; 1.13.0rc1, the last 1.x minor
  (licenses FAQ); dbt 2.0.11, GA 2026-09; the repository renamed
  `dbt-labs/dbt`; ELv2 removed 2026-06-01 (dbt blog "dbt Core v2 is
  here"); the proprietary `dbt` binary free for internal use; dbt 2's
  platforms page (2026-11-14) lists no PostgreSQL. Fivetran merger
  closed 2026-06-01; "Core stays open source" (dbt blog 2026-07-21).
- dbt-postgres 1.11.0, dbt-clickhouse 1.10.4, dbt-duckdb 1.11.1 (PyPI).
- dbt-adapters at `836b14c`: the `table` materialisation's swap
  (`table.sql` L31–59), `drop ... cascade` (`drop.sql` L2,
  `adapters.sql` L59), `copy_grants` false (`adapters.sql` L235);
  issues #9246 (deadlocks), #2185, dbt-adapters #1714.
- Advisories: GHSA-xwgp-43x8-639j (fixed 1.12.6), GHSA-pxwq-479r-hhwr,
  CVE-2024-40637, CVE-2024-36105, CVE-2026-29790 (dbt-common).
- SQLMesh 0.236.4, at the Linux Foundation since 2026-03-25; PostgreSQL
  the recommended state store; `sqlmesh run` from cron. Its
  `environment_ttl` default **unverified**.
- No maintained dbt Prometheus exporter; the Prometheus docs on
  Pushgateway against the textfile collector. Airflow needs 4–8 GB
  (its Compose guide).
- The run's 100–300 MB is an **estimate**.
