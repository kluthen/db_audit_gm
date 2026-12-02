# Research: v1.5, other databases and data-pipeline tools

Status: research, 2026-12-02, on branch `research/v1.5-engines` (from
`dev` `6578d4b`). Split drafts, **no master spec**: the owner has not
asked to consolidate. Nothing is built.

The owner's ruling of 2026-12-02: **v1.5 = other databases and
data-pipeline tools**: MySQL, TimescaleDB, columnar databases, Kafka
and the like (streaming), dbt and the like (transformations). The
ruling itself, and v1.5's row in the roadmap, are recorded on the
sibling branch `research/plpgsql`; this branch does not touch the
roadmap or existing register entries. It carries D47's "beyond v1.0"
list (TimescaleDB, columnar, MySQL) and v1.2's MySQL design (v1.2
master spec 14; D654, D655, D672).

## Documents

| Document | Purpose |
|---|---|
| [mysql.md](mysql.md) | The `mysql` brick v1.2 designed, carried on: engines (9.7 and 8.4), access, replication, monitoring (`mysqld_exporter`), the audit, a trap catalogue of a running estate; why organisations move between MySQL and PostgreSQL, more migration traps, and twelve scenario seeds |
| [timescaledb.md](timescaledb.md) | TimescaleDB as a `postgres` brick option: the PostgreSQL 19 gap, the Apache/TSL split and the hosting question, policies and continuous aggregates, monitoring, a trap catalogue |
| [columnar.md](columnar.md) | The survey (ClickHouse, DuckDB, PostgreSQL columnar extensions, object storage) and the recommendation, ClickHouse; the brick, how data reaches it, monitoring, a trap catalogue |
| [streaming.md](streaming.md) | Kafka (KRaft, one combined node) and Debezium from PostgreSQL's slots; why not Redpanda; Debezium Server against Kafka Connect; monitoring from both sides; a trap catalogue |
| [transformations.md](transformations.md) | dbt Core with dbt-postgres (against dbt 2 and SQLMesh); a `dbt` brick and a `dbt` job method; its PostgreSQL failure modes read in source; a trap catalogue |
| [open-questions.md](open-questions.md) | O337 to O351, with the recommended answers: which tools, the version's shape and order, technical defaults, migrations as scenarios |
| [log.md](log.md) | L1, the game as it stands; L2, upstream facts per area, dated 2026-12-02, with what is verified and what is estimated |
| [sources/mysql-pg-motives.md](sources/mysql-pg-motives.md) | Verbatim: why organisations move MySQL to PostgreSQL and back, cases, differences, seeds (a separate report for the owner, 2026-12-02) |

## Status snapshot

- **Recommended tools (proposed)**: ClickHouse 26.8 LTS (O337); Apache
  Kafka 4.4, not Redpanda, whose Community Edition went proprietary in
  November 2026 (O338); Debezium Server 3.7 (O349); dbt Core 1.12 with
  dbt-postgres (O343); MySQL 9.7 current and 8.4 supported (O339);
  TimescaleDB 2.32 with the TSL build (O341).
- **Every v1.5 brick is built on the game's base** with s6, not from
  upstream images: the node-health script needs it (log.md L1).
- **TimescaleDB does not support PostgreSQL 19** (2.32: 16 to 18), the
  game's only PostgreSQL today (O340).
- **Proposed split (O344)**: v1.5 "pipelines around PostgreSQL" (dbt,
  streaming, TimescaleDB); v1.6 "other engines" (ClickHouse, MySQL),
  which share the costly non-PostgreSQL GM tooling and need v1.2 built.
- **Footprint**: a scenario takes one or two areas; a full pipeline is
  about 6–7G of limits (O344). No figure is measured yet.
- **Migrations as scenarios**: PostgreSQL-to-MySQL seeds as plans only
  (O350); "do not migrate" needs an expected recommendation in the
  answer key (O351).

## Dependencies

- **On v1.2** (approved, unbuilt):
  - engines inside a brick (5): MySQL's two engines, ClickHouse's
    engine catalogue, a PostgreSQL 18 engine for TimescaleDB (O340);
  - the control panel (6): `run-job` reruns a dbt job; a connector
    restart or a producer pause would be new catalogue actions;
  - change missions (7): MySQL to PostgreSQL (a fourth `kind`), and the
    seeds' plan-only `propose` missions with O351's addition;
  - the MySQL-to-PostgreSQL trap catalogue (trap-catalogues.md 4),
    extended in mysql.md 7.1.
- **On v1.1** (building): a Fogbank managed MySQL later (O342); its
  cost and capacity faults apply to the new, larger nodes (ClickHouse,
  Kafka) as they are.
- **On the game's tools**: the PostgreSQL-only GM side (the `postgres`
  brick id hard-coded, `gm_check`, sealed checks, fake aging, the
  register and overview generators) needs a path per non-PostgreSQL
  database (MySQL, ClickHouse); dbt, Kafka and TimescaleDB mostly do
  not.
