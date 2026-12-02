# v1.5 engines: questions for the owner

Status: research, 2026-12-02. These are register IDs, reserved with
`doc-ids` (O337 to O351) and listed in the main register
([../../open-questions.md](../../open-questions.md), "v1.5: other
databases and data-pipeline tools (research)"). The full argument for
each is here; the register keeps one line. Each question has a
recommended answer, tagged `(proposed)` until the owner rules.

**Needs the owner**: O337, O338, O339, O340, O341, O343, O344, O350,
O351. **Technical defaults** the spec writer would settle at the master
spec unless the owner objects: O342, O345 to O349.

## The choices of tools

- **O337: which columnar engine?** Recommended **(proposed)**:
  **ClickHouse**, one server, 26.8 LTS, built on the game's base.
  Apache-2.0, the largest audit surface, a built-in Prometheus endpoint,
  what DBAs meet beside PostgreSQL. **pg_duckdb** as a later `postgres`
  brick option (MIT, almost no footprint); a DuckDB file only as a
  governance artefact. Not Hydra (dormant), pg_analytics (archived),
  pg_mooncake (fragile pins, new owner), Citus columnar (AGPL,
  append-only), Trino and object storage (1 GB image, MinIO CE
  archived). Cost: the largest footprint of v1.5 (2G limit, to
  measure). [columnar.md](columnar.md) 1.
- **O338: Kafka or Redpanda?** Recommended **(proposed)**: **Apache
  Kafka 4.4**, one node in KRaft combined mode, Apache-2.0. Redpanda's
  Community Edition moved to a proprietary licence in November 2026
  (repository archived; no embedding or bundling in a distributed
  product, no hosting for third parties), which a published game that
  also hosts games for others should not take on. Kafka's vocabulary is
  also what DBAs meet. [streaming.md](streaming.md) 2.1.
- **O339: which MySQL engines?** D654 named 8.4 LTS as the first
  engine; the lines have moved (9.7 LTS since 2026-04; 8.0 past its end
  of life; calendar-numbered innovation releases). Recommended
  **(proposed)**: **9.7 `current`, 8.4 `supported`**, both built (the
  owner's "latest version" rule and D654's migration starting point
  both hold); **no 8.0 engine** (no Debian 13 build from Oracle). This
  amends D654's "first engine", not its direction. [mysql.md](mysql.md) 2.
- **O340: TimescaleDB on PostgreSQL 19?** TimescaleDB 2.32 supports
  PostgreSQL 16 to 18 only; the game's `postgres` brick is 19.
  Recommended **(proposed)**: check again when v1.5's spec is written;
  if no 19-capable release exists, TimescaleDB runs on an **18 engine**
  of the `postgres` brick, which makes it depend on v1.2's engine axis.
  [timescaledb.md](timescaledb.md) 2.
- **O341: TimescaleDB's licence for hosted games.** Most traps need the
  TSL ("Community") build (compression, continuous aggregates,
  retention and job policies). The TSL allows internal use and forbids
  offering the database as a service; a player's own clone is internal
  use on the researcher's reading, a game hosted on the shared VPS for
  outside players (as in the junior week) is a grey zone. Recommended
  **(proposed)**: the TSL build for local games; ask before hosting a
  TimescaleDB game for others, or use the Apache build there with the
  reduced trap list. Not legal advice. [timescaledb.md](timescaledb.md) 2.
- **O343: dbt Core or SQLMesh?** Recommended **(proposed)**: **dbt Core
  1.12** (1.13, the last 1.x minor, when out) with dbt-postgres,
  Apache-2.0. dbt 2 cannot target PostgreSQL; SQLMesh (Linux
  Foundation, 0.x) is a later variant. [transformations.md](transformations.md) 1.

## The shape of the version

- **O344: one v1.5, or split? In what order?** The five areas differ in
  cost and in what they need from v1.2:

  | Area | New bricks | Non-PostgreSQL GM tooling | Needs from v1.2 | Footprint added |
  |---|---|---|---|---|
  | dbt | `dbt` | none | the panel's `run-job` (optional) | small (idle) |
  | Streaming | `kafka`, `debezium`, `kafka-exporter` | the broker only (no database) | nothing hard | about 1.3–1.5G |
  | TimescaleDB | none (a `postgres` option) | none | an 18 engine, unless O340 resolves upstream | none |
  | ClickHouse | `clickhouse` | yes: a second non-PostgreSQL database | engines (one) | about 2G |
  | MySQL | `mysql`, `mysql-exporter` | yes | engines (two), `change`, the panel | about 1.1G |

  The non-PostgreSQL GM tooling (the `gm_check` role and sealed checks,
  the validator and wrappers, snapshot and fake aging, the data register
  and overview generators reading schemas, the scheduler's drivers) is
  the largest one-time cost, shared by MySQL and ClickHouse alone.
  Recommended **(proposed)**: **split**.
  - **v1.5, "pipelines around PostgreSQL"**: dbt, then streaming
    (Kafka and Debezium), then TimescaleDB. Everything stays on the
    PostgreSQL side of the GM's tooling; little depends on v1.2, so it
    can follow v1.1 or v1.2 in either order; TimescaleDB last because
    of O340.
  - **v1.6, "other engines"**: ClickHouse, then MySQL (with v1.2's
    MySQL-to-PostgreSQL change missions and the migration-tool
    prototype), sharing the non-PostgreSQL tooling, after v1.2 is built.
  - Alternative: one v1.5 in that same order, with the split as its
    waves.
- **Footprint rule (proposed, part of O344)**: a scenario takes one or
  two of the areas, not all five. A "full pipeline" (PostgreSQL,
  Debezium, Kafka, ClickHouse, dbt, monitoring) is about 6 to 7G of
  limits, beyond a dev box's 4G; it belongs to a two-host game or a
  v1.0-gating-style session.

## Technical defaults

- **O342: a Fogbank managed MySQL?** **(proposed)** later, not v1.5: the
  `managed-db` kind's managed mode on the `mysql` brick (parameter set,
  master user, no SSH). [mysql.md](mysql.md) 5.
- **O345: how job-style tools' metrics reach Prometheus.** The game has
  no node_exporter; dbt and TimescaleDB's jobs are SQL-visible.
  **(proposed)** a `sql-exporter` brick (burningalchemist's
  sql_exporter, MIT) running the GM-written queries: TimescaleDB's job
  stats and chunks, and dbt runs, which the dbt wrapper writes to an
  `analytics.dbt_runs` table. It also replaces `postgres_exporter`'s
  deprecated custom queries. Alternatives: a Pushgateway; a metrics file
  served by the node-health script. [transformations.md](transformations.md) 3.4.
- **O346: roles.** **(proposed)** a new `warehouse` role for ClickHouse;
  Kafka takes the existing `queue`; dbt and Debezium take `transformer`.
- **O347: ClickHouse replication.** **(proposed)** not in the first cut;
  a replicated pair with one Keeper later, as a scenario option.
- **O348: the bastion's clients.** **(proposed)** `kcat`; Oracle's
  `mysql` client; `clickhouse-client` if its size is acceptable, else
  the HTTP interface with `curl`; no web UI for Kafka (Kafka UI and
  Redpanda Console are JVM- or licence-bound).
- **O349: Debezium Server or Kafka Connect?** **(proposed)** Debezium
  Server first (one process, no Connect cluster); Connect when a
  scenario wants its findings or a sink.

## Migrations as scenarios

- **O350: the PostgreSQL-to-MySQL direction.** D654 left it out ("later,
  if ever"). The motives research ([sources/mysql-pg-motives.md](sources/mysql-pg-motives.md))
  gives five PostgreSQL-to-MySQL seeds (S5, S6, S7, S8, S12). Recommended
  **(proposed)**: play them only as **plans** (`propose` on a change, v1.2
  7.1), judged on the report: no reverse tooling, no MySQL target node.
  [mysql.md](mysql.md) 8.
- **O351: "do not migrate" as the expected answer.** Four seeds (S6,
  S9, S10, S12) are wrong calls a good DBA advises against. v1.2's
  `propose` judges the report alone, but its answer key cannot say
  which recommendation is expected. Recommended **(proposed)**: the
  change entry gains `expected_recommendation: go | no-go | either`,
  with `acceptable` naming the reasoning that must appear.
