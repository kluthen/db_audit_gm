# Research: v1.5 and v1.6, other databases and data-pipeline tools

Status: **closed**. Research of 2026-12-02, on branch
`research/v1.5-engines` (from `dev` `6578d4b`), consolidated the same day
on the owner's word into [v1.5](../../versions/v1.5/README.md) and
[v1.6](../../versions/v1.6/README.md), approved and merged into `dev` on
2026-12-23 (D946). It reads as written then: v1.1 and v1.2, unbuilt
here, are released. Where they differ, the versions win. These drafts stay as the working
record. Nothing is built. **The owner answered the same
day** (D740–D750): the version is split, every tool choice and
technical default is accepted as recommended, coexistence is MySQL's
default shape and migrations go both ways. O352 and O353 were closed by
the approval (D946).

The owner's ruling of 2026-12-02: **v1.5 = other databases and
data-pipeline tools**: MySQL, TimescaleDB, columnar databases, Kafka
and the like (streaming), dbt and the like (transformations). The
ruling itself, and v1.5's row in the roadmap, are recorded on the
sibling branch `research/plpgsql` (D735's row); this branch does not
touch the roadmap or existing register entries. It carries D47's
"beyond v1.0" list (TimescaleDB, columnar, MySQL) and v1.2's MySQL
design (v1.2 master spec 14; D654, D655, D672). Then D740 split it
into v1.5 and v1.6.

## What the roadmap must become at merge

Done at the merge of 2026-12-23; kept as written.

`specs/versions/README.md` is not edited here. When this branch and
`research/plpgsql` both reach `dev`, the roadmap's rows become:

- **v1.5**, theme narrowed to "data pipelines around PostgreSQL:
  transformations (dbt Core), streaming (Kafka and Debezium CDC from
  PostgreSQL), TimescaleDB (D740, D745, D747–D749)", status "researched
  2026-12-02, [research](README.md); not
  opened";
- **v1.6**, a new row: "other engines beside PostgreSQL: MySQL in
  coexistence, with migrations both ways and recommendation missions
  (D741–D743, D746); ClickHouse (D744)", same status; its order inside
  is O352;
- the "Beyond v1.0" bullet on TimescaleDB, columnar and MySQL (D47,
  D654, D672) points to v1.5 and v1.6, and notes D742 revising D654's
  direction.
## Documents

| Document | Purpose |
|---|---|
| [mysql.md](mysql.md) | v1.6. Coexistence as the default shape (D743); the `mysql` brick v1.2 designed, carried on: engines (9.7 and 8.4), access, replication, monitoring (`mysqld_exporter`), the audit, a trap catalogue of a running estate; why organisations move between MySQL and PostgreSQL, more migration traps, and twelve scenario seeds |
| [timescaledb.md](timescaledb.md) | TimescaleDB as a `postgres` brick option: the PostgreSQL 19 gap, the Apache/TSL split and the hosting question, policies and continuous aggregates, monitoring, a trap catalogue |
| [columnar.md](columnar.md) | The survey (ClickHouse, DuckDB, PostgreSQL columnar extensions, object storage) and the recommendation, ClickHouse; the brick, how data reaches it, monitoring, a trap catalogue |
| [streaming.md](streaming.md) | Kafka (KRaft, one combined node) and Debezium from PostgreSQL's slots; why not Redpanda; Debezium Server against Kafka Connect; monitoring from both sides; a trap catalogue |
| [transformations.md](transformations.md) | dbt Core with dbt-postgres (against dbt 2 and SQLMesh); a `dbt` brick and a `dbt` job method; its PostgreSQL failure modes read in source; a trap catalogue |
| [open-questions.md](open-questions.md) | O337 to O353: the owner's answers of 2026-12-02 verbatim, O337–O351 closed (D740–D750) with their arguments; O352 (v1.6's order) and O353 (the PostgreSQL-to-MySQL tool) open |
| [log.md](log.md) | L1, the game as it stands; L2, upstream facts per area, dated 2026-12-02, with what is verified and what is estimated |
| [sources/mysql-pg-motives.md](sources/mysql-pg-motives.md) | Verbatim: why organisations move MySQL to PostgreSQL and back, cases, differences, seeds (a separate report for the owner, 2026-12-02) |

## Status snapshot

- **Split (D740)**: v1.5, pipelines around PostgreSQL (dbt, then
  streaming, then TimescaleDB); v1.6, other engines (ClickHouse and
  MySQL, which share the costly non-PostgreSQL GM tooling and need
  v1.2 built). Proposed for v1.6: MySQL first (O352).
- **Tools (D744–D749)**: ClickHouse 26.8 LTS; Apache Kafka 4.4, not
  Redpanda, whose Community Edition went proprietary in November 2026;
  dbt Core 1.x with dbt-postgres; MySQL 9.7 `current` and 8.4
  `supported`, no 8.0; TimescaleDB re-checked for PostgreSQL 19 at its
  spec, else an 18 engine; its TSL build for local games, the owner
  asked before hosting one for others (the owner's rule, not a legal
  ruling).
- **Technical defaults (D750)**: Debezium Server before Connect; a
  `sql-exporter` brick for job metrics; roles `warehouse` (new),
  `queue`, `transformer`; no ClickHouse replication at first; `kcat`,
  Oracle's `mysql`, `clickhouse-client` or `curl`; no managed MySQL.
- **MySQL is coexistence first (D743)**: estates run both engines for
  their own reasons, the players navigate either; migrations in both
  directions, carried out (D742; the reverse tool O353), and
  recommendation missions, "do not migrate" included (D741), sit on
  top. mysql.md 1.1 and 8.
- **Every new brick is built on the game's base** with s6, not from
  upstream images: the node-health script needs it (log.md L1).
- **Footprint**: a scenario takes one or two areas; a full pipeline is
  about 6–7G of limits. No figure is measured yet.

## Dependencies

- **On v1.2** (approved, unbuilt):
  - engines inside a brick (5): MySQL's two engines, ClickHouse's
    engine catalogue, a PostgreSQL 18 engine for TimescaleDB (D747);
  - the control panel (6): `run-job` reruns a dbt job; a connector
    restart or a producer pause would be new catalogue actions;
  - change missions (7): `mysql-to-pg` and `pg-to-mysql`, two new
    kinds (D742), and `propose` missions with the expected
    recommendation (D741);
  - the MySQL-to-PostgreSQL trap catalogue (trap-catalogues.md 4),
    extended in mysql.md 7.1; the reverse catalogue in mysql.md 7.2.
- **On v1.1** (building): a Fogbank managed MySQL later, not v1.6 (D750); its
  cost and capacity faults apply to the new, larger nodes (ClickHouse,
  Kafka) as they are.
- **On the game's tools**: the PostgreSQL-only GM side (the `postgres`
  brick id hard-coded, `gm_check`, sealed checks, fake aging, the
  register and overview generators) needs a path per non-PostgreSQL
  database (MySQL, ClickHouse); dbt, Kafka and TimescaleDB mostly do
  not.
