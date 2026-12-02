# v1.6 — other engines beside PostgreSQL: MySQL in coexistence, ClickHouse

Status: **consolidated 2026-12-02, awaiting the owner's approval.**
Branch `v1.5-spec`, from `research/v1.5-engines` (`44db00d`). No build
plan (not asked yet). No register ID was taken by the consolidation.

The owner asked on 2026-12-02: "have the spec writer consolidate these
new versions" (v1.5 and v1.6, split by D740).

**Proposed, to be settled by the owner's approval of this spec** (the
owner, of the earlier questions: "i'll bow to your recomendations";
these two came after and are not answered, so they are not recorded as
decided):

- **O352, the order inside v1.6**: MySQL first (coexistence, then
  `mysql-to-pg`, then `pg-to-mysql`), ClickHouse second. Master spec 2.
- **O353, the PostgreSQL-to-MySQL tool**: a scripted dump and load
  (`psql \copy` to CSV, `LOAD DATA`, the schema converted by a
  GM-written script) as the method that always works; Debezium's
  PostgreSQL source with its JDBC sink to MySQL for low downtime, which
  reuses v1.5's Kafka and brings a `kafka-connect` brick (the JDBC sink
  is a Connect connector); both tested in the migration-tool prototype.
  Master spec 9.3.

**The approval also settles** what the owner has not ruled on as such
(master spec 20): the expected recommendation's shape and judging
(D741 left it "proposed until the spec"); the engine family the tools
dispatch on; the cross-engine change checks; fake aging's limits on the
new engines; and **the assistant's stance kept** for MySQL and
ClickHouse. On that last one the research draft (mysql.md 3.4) proposed
`mysql -e` read verbs for the assistant, which would contradict the
access model in force since v0.7 (the assistant never connects to a
database); the spec keeps the standing rule. If the owner wants the
assistant to read MySQL itself, that is a change to its stance for
every engine, to rule on separately.

## Goal

Plural estates (D743): MySQL beside PostgreSQL for its own reasons,
the players navigating either; migrations in both directions carried
out (D742); recommendations, "do not migrate" included (D741);
ClickHouse beside PostgreSQL (D744). Both engines share the GM's first
non-PostgreSQL tooling (D740).

## Scope

The non-PostgreSQL GM path; `mysql` (9.7 `current`, 8.4 `supported`,
no 8.0, D746) with its exporter and a replica; MySQL-first domains;
cross-engine purposes; `mysql-to-pg` and `pg-to-mysql` change kinds;
recommendation missions; `clickhouse` (26.8 LTS, one server, role
`warehouse`, D744, D750). Master spec 2.

Out: MariaDB, MySQL 8.0, Group Replication, a managed MySQL (D750),
ClickHouse replication, pg_duckdb and the rest of the columnar survey.

## Dependencies

- **v1.2** (approved, not built; branch `v1.2-spec`), **hard**: the
  engine axis (MySQL's two engines, fault ranges), the `change`
  resolution and plan-only missions, the control panel and its
  `cutover` template; v1.2's MySQL design (master spec 14) and
  MySQL-to-PostgreSQL trap catalogue (trap-catalogues.md 4) carried
  on. **v1.6 is built after v1.2.**
- **v1.5**, soft: ClickHouse's Kafka path, `dbt-clickhouse`, and O353's
  low-downtime method need v1.5's streaming and dbt.
- **v1.1** (Fogbank, building): no hard dependency; no managed MySQL in
  v1.6; capacity faults apply to the new nodes.
- Master spec 17.

## Tests

Short only (D314's rule): each under thirty minutes on a 4 GB dev box,
one or two areas per scenario; five fixture scenarios (coexistence, each
migration direction, a `no-go` recommendation with no MySQL node, a
ClickHouse audit). No aged run. Master spec 12, 19.

## Documents

| Document | What |
|---|---|
| [master-spec.md](master-spec.md) | The consolidated deliverable |
| [access-model.md](access-model.md) | What v1.6 changes about who may do what: the players' `dba` on MySQL and ClickHouse, `gm_check`, cross-engine cutovers, the assistant |
| [trap-catalogues.md](trap-catalogues.md) | A MySQL estate; MySQL to PostgreSQL (additions to v1.2's); PostgreSQL to MySQL; ClickHouse |

**The research behind it** is
[specs/research/v1.5-engines/](../../research/v1.5-engines/README.md):
`mysql.md` v2, `columnar.md`, `sources/mysql-pg-motives.md` (the
motives report and its twelve seeds), the log, the owner's answers
(D740–D750) and O352, O353. Where the research and this version differ,
this version wins.

## Gates before the build plan

1. The owner's approval of the master spec, its access model and its
   trap catalogues, which also settles O352 and O353 (to do).
2. Dependency checks by the security-advisor (master spec 16; to do).
3. v1.2 built.
4. The build plan, when the owner asks for it.
