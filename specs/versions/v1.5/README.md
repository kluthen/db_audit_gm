# v1.5 — data pipelines around PostgreSQL: dbt, streaming, TimescaleDB

Status: **consolidated 2026-12-02, awaiting the owner's approval.**
Branch `v1.5-spec`, from `research/v1.5-engines` (`44db00d`). No build
plan (not asked yet). No register ID was taken by the consolidation.

The owner asked on 2026-12-02: "have the spec writer consolidate these
new versions" (v1.5 and v1.6, split by D740).

**The owner's approval settles**:

- the master spec, its access model and its trap catalogues as
  written;
- the points the owner has not ruled on as such, listed in master spec
  17: CDC as a `pulled` purpose with `capture` and `broker` parts and a
  `consume` method; the `dbt` job method and part; the TimescaleDB
  licence chosen by an option field on one image (or a separate
  Apache-only image, if the owner prefers); the three new wrappers;
- settled by the owner the same day (spec D759): the assistant
  executes no query or command on any engine or tool, `kcat` and dbt
  included; it drafts them for the players (master spec 12);
- **O352 and O353 are v1.6's** and stay open until v1.6's approval
  ([v1.6](../v1.6/README.md)). One touches v1.5: O353's proposed
  low-downtime PostgreSQL-to-MySQL method reuses v1.5's Kafka and adds
  a `kafka-connect` brick in v1.6, which v1.5 leaves out.

## Goal

The pipelines other teams build around the customer's PostgreSQL, and
which page its DBA when they hurt it: dbt rebuilding tables on the
primary, Debezium's slot keeping WAL, TimescaleDB's policies. All on
the PostgreSQL side of the GM's tooling (D740, D745, D747–D750).

## Scope

In order: **dbt** (D749), **streaming** (Kafka 4.4 and Debezium
Server, D745, D750), **TimescaleDB** on a PostgreSQL 18 engine (D747,
D748), with a shared `sql-exporter` brick (D750). Master spec 2.

Out: MySQL, ClickHouse and other engines (v1.6); Kafka Connect, a
schema registry, Redpanda, dbt 2, SQLMesh, an orchestrator; full
pipeline scenarios on one box.

## Dependencies

- **v1.2** (approved, not built; branch `v1.2-spec`): the engine axis
  is **hard for TimescaleDB** (its 18 engine, fault ranges); the
  control panel's `run-job` is soft for dbt. So dbt and streaming can
  be built before v1.2; TimescaleDB after v1.2's engine axis.
- **TimescaleDB re-checked at this consolidation** (D747's condition):
  2.32.2 (2026-12-01) supports PostgreSQL 16–18 only, no 19 release
  announced: the 18 engine it is.
- **v1.1** (Fogbank, building): no hard dependency; its capacity faults
  apply to the new nodes; TimescaleDB is not offered on a managed
  server.
- Master spec 5.

## Tests

Short only (D314's rule): each under thirty minutes on a 4 GB dev box,
one or two of v1.5's areas per scenario; three fixture scenarios, one
per area. No aged run, no full pipeline. Master spec 10, 16.

## Documents

| Document | What |
|---|---|
| [master-spec.md](master-spec.md) | The consolidated deliverable |
| [access-model.md](access-model.md) | What v1.5 changes about who may do what: the new nodes, `kcat`, the panel's `run-job` on dbt, the assistant |
| [trap-catalogues.md](trap-catalogues.md) | dbt, streaming, TimescaleDB (the Apache build's rows marked) |

**The research behind it** is
[specs/research/v1.5-engines/](../../research/v1.5-engines/README.md):
the drafts `transformations.md`, `streaming.md`, `timescaledb.md`, the
log with its sources, the owner's answers (O337–O351, D740–D750).
Where the research and this version differ, this version wins.

## Gates before the build plan

1. The owner's approval of the master spec, its access model and its
   trap catalogues (to do).
2. Dependency checks by the security-advisor (master spec 14; to do).
3. v1.1 built; v1.2's engine axis built before the TimescaleDB area.
4. The build plan, when the owner asks for it.
