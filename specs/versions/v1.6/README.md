# v1.6 — other engines beside PostgreSQL: MySQL in coexistence, ClickHouse

Status: **consolidated 2026-12-02, approved by the owner on 2026-12-23
(D946)** and merged into `dev` that day, no ID renumbered. **Next: its
build plan**, when the owner asks for it.

**Read against `dev` at the merge.** v1.1 to v1.4 have been released
since the spec was written, so v1.2, its one hard dependency, is met.
v1.4.1, which builds before, asks that `mysql`, `clickhouse` and their
exporter carry a version recipe (D935; O401 for a source its command
cannot read) and that `growth.md` be written first. The grounding
(master spec 18) reads `dev` at `6578d4b`: the build plan re-reads the
code first.

The owner asked on 2026-12-02: "have the spec writer consolidate these
new versions" (v1.5 and v1.6, split by D740).

**Proposed, then settled by the owner's approval of this spec** (D946):

- **O352, the order inside v1.6**: MySQL first (coexistence, then
  `mysql-to-pg`, then `pg-to-mysql`), ClickHouse second. Master spec 2.
- **O353, the PostgreSQL-to-MySQL tool**: a scripted dump and load
  (`psql \copy` to CSV, `LOAD DATA`, the schema converted by a
  GM-written script) as the method that always works; Debezium's
  PostgreSQL source with its JDBC sink to MySQL for low downtime, which
  reuses v1.5's Kafka and brings a `kafka-connect` brick (the JDBC sink
  is a Connect connector); both tested in the migration-tool prototype.
  Master spec 9.3.

**The approval also settled** what the owner had not ruled on as such
(master spec 20): the expected recommendation's shape and judging
(D741 left it "proposed until the spec"); the engine family the tools
dispatch on; the cross-engine change checks; fake aging's limits on the
new engines.

**Settled by the owner the same day** (spec D759): the game assistant
executes no query or command on any engine or tool, MySQL and
ClickHouse included; it drafts them for the players (master spec 14).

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

- **v1.2** (released 2026-12-07), **hard**, met: the
  engine axis (MySQL's two engines, fault ranges), the `change`
  resolution and plan-only missions, the control panel and its
  `cutover` template; v1.2's MySQL design (master spec 14) and
  MySQL-to-PostgreSQL trap catalogue (trap-catalogues.md 4) carried
  on.
- **v1.4.1** (approved, builds first): the engines' files and the
  bricks' recipes.
- **v1.5**, soft: ClickHouse's Kafka path, `dbt-clickhouse`, and O353's
  low-downtime method need v1.5's streaming and dbt.
- **v1.1** (Fogbank, released): no hard dependency; no managed MySQL in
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
   trap catalogues, O352 and O353 with them: done, 2026-12-23 (D946).
2. Dependency checks by the security-advisor (master spec 16; to do).
3. v1.2 built: done. v1.4.1 built, and `growth.md` written (to do).
4. The build plan, the next step, when the owner asks for it.
