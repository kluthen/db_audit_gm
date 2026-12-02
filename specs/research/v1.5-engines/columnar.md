# Columnar databases: draft

Status: research draft v1, 2026-12-02. Everything here is `(proposed)`.
**Placed in v1.6** with MySQL (D740); "v1.5" below, written before the
split, reads v1.6. **Settled by the owner, 2026-12-02**: ClickHouse
(D744), no replication at first, the `warehouse` role, the bastion's
client (D750); the rest stays proposed.
Sources: [log.md](log.md) L2. Questions: [open-questions.md](open-questions.md).

## 1. The survey (checked 2026-12-02)

| Candidate | Version | Licence | Health | Audit surface | Prometheus | Verdict |
|---|---|---|---|---|---|---|
| **ClickHouse server** | 26.11.8 (2026-12-02), monthly releases plus LTS | Apache-2.0 | very active; Docker Official Image since 2024-11 | large: users, roles, grants, quotas, parts and merges, mutations, TTL, `BACKUP`, disks, ReplicatedMergeTree and Keeper | built in (`:9363/metrics`), **commented out by default** | **recommended** |
| ClickHouse Keeper | as the server | Apache-2.0 | as the server | quorum, snapshots | built in | with replication only |
| DuckDB | 2.0.1 (2.0 LTS out 2026-10-21) | MIT | very active | small: a file, one writer; the 2.0 "Quack" server has a single token, no users | none | a side artefact only |
| **pg_duckdb** | 1.2.2 (2026-11-23), DuckDB 2.0.1, PG 19 builds | MIT | active | PostgreSQL's, plus the extension's secrets and file access | through PostgreSQL | optional second |
| Citus columnar | Citus 14.3 / 13.5 | AGPL-3.0 | active | append-only tables, no logical decoding | through PostgreSQL | no (one trap at most) |
| Hydra columnar | 1.1.2 (2024-04) | Apache-2.0 | dormant (team joined Supabase 2026-02) | | | no |
| pg_mooncake | 0.3 (2026-11-29) | MIT | Databricks-owned since 2025-10, a 21-month gap; its own pg_duckdb fork on an unsupported DuckDB | | | no |
| ParadeDB pg_analytics | archived 2025-03 | | discontinued, folded into pg_search (AGPL) | | | no |
| Parquet/Iceberg on object storage, queried by Trino | Trino 484, Iceberg 1.12 | Apache-2.0 | active; **MinIO CE archived 2026-04** | catalogs, credentials | JMX | no: Trino's image is about 1.1 GB and a GB-scale heap |

**What DBAs meet beside PostgreSQL in 2026** (the researcher's
assessment, consistent with the tooling): ClickHouse is the open-source
analytics server most often put beside PostgreSQL, fed by CDC
(ClickHouse bought PeerDB in 2024; its managed PostgreSQL CDC went GA
in 2025). DuckDB is everywhere, but on analysts' laptops and in
pipelines, not as something a DBA runs. In-PostgreSQL columnar has
consolidated around DuckDB-based extensions; Hydra and pg_analytics
fell away.

**Recommendation: ClickHouse as the columnar engine of v1.5**, a single
server; pg_duckdb as an optional `postgres` brick option for a later
scenario; DuckDB files only as a governance artefact (an analyst's
`.duckdb` holding copied personal data, which the data register
already knows how to treat). O337.

## 2. How ClickHouse fits the game

### 2.1 The brick

- `bricks/clickhouse/`, from ClickHouse's APT repository on the game's
  `debian:13-slim` base. **Not the official image**: every node carries
  the node-health script, which needs s6-overlay (formats.md,
  "Companion material mounted into other nodes"), so the official
  images do not fit as they are. This holds for every brick of v1.5.
- Role: a new role `warehouse` (proposed; formats.md "Roles" calls its
  list proposed). Alternative: `database`, with the brick telling them
  apart. O346.
- `engines:` (v1.2): one, the latest LTS line (ClickHouse ships two LTS
  a year, the `.3` and `.8` releases); the monthly stable releases
  move too fast for a pinned game. Proposed: 26.8 LTS, `current`.
- **Footprint, the largest of v1.5.** The vendor recommends 32 GB; the
  docs' low-memory profile works in 2 GB (mark cache 500 MB, one
  query thread, `max_block_size` 8192, the `metric_log`, `trace_log`,
  `text_log` and `asynchronous_metric_log` system tables off).
  Proposed limits 1 CPU, 2G; reservations 0.5 CPU, 1G, 2G disk; to
  measure. `max_server_memory_usage_to_ram_ratio` (0.9) applied to the
  cgroup limit is assumed, not verified in source.
- **Access**: an SSH account for the players on a fixable node, a
  `dba` user with `access_management`, `config.d`/`users.d` fragments
  group-writable, restart and reload wrappers; the validator checks
  memory settings against the envelope.
- **Snapshot**: `BACKUP DATABASE ... TO Disk(...)` at a stop point, or
  stop and copy; to choose in the prototype.

### 2.2 Replication: not in v1.5's first cut

A replicated pair needs two servers and a Keeper (three Keepers for a
real quorum), about two more nodes of footprint. The single server
already gives most of the traps (§4). Proposed: replication with one
Keeper later, as a scenario option once footprint allows (the Keeper
loss and read-only replica traps wait for it). O347.

### 2.3 How data reaches it

Three ways, in increasing cost:

1. **A purpose job** (method `script`): the scheduler reads PostgreSQL
   and inserts into ClickHouse in batches, on a watermark. The
   scheduler gains a ClickHouse driver (`clickhouse-connect`, Apache-2.0,
   HTTP). Cheapest; the v0.4 purpose model as is. Its traps are the
   v0.4 ones (watermark misses updates) plus ClickHouse's own (small
   inserts make too many parts).
2. **From Kafka** ([streaming.md](streaming.md)): ClickHouse's `Kafka`
   table engine and a materialised view, consuming the CDC topic. No
   extra node; real and common.
3. **PeerDB** (PostgreSQL CDC to ClickHouse, AGPL-3.0, several
   containers): too heavy. Not proposed.

Proposed: 1 in every scenario that has ClickHouse; 2 when the scenario
also has streaming.

### 2.4 Transformations on it

dbt runs against ClickHouse through `dbt-clickhouse` (1.10.4,
maintained by ClickHouse Inc.) when a scenario has both
([transformations.md](transformations.md)).

### 2.5 What the players see from the bastion

- `clickhouse-client` (the `clickhouse-client` package; the single
  `clickhouse` binary is large, about 500 MB unpacked; to measure, or
  use the HTTP interface with `curl` instead). O348.
- The documentation site's ClickHouse page: the `system` tables a DBA
  reads (`system.parts`, `merges`, `mutations`, `disks`, `users`,
  `grants`, `quotas`, `query_log`).
- The game assistant knows the `system` tables.

### 2.6 Monitoring

The built-in endpoint (`<prometheus>` block, port 9363), scraped by
Prometheus directly: no exporter brick. A Grafana dashboard: memory
against the limit, active parts per partition (max), merges running,
mutations not done, inserts delayed or rejected, query errors, disk
free. Leaving the endpoint off is a trap (§4).

## 3. What a DBA audits on it

Users and their passwords, host restrictions, grants, quotas and
settings profiles (`system.users`, `system.grants`); the `default`
user; `listen_host` and exposure; active parts per partition and the
partition key's cardinality; merges and mutations; TTL clauses and
whether they are applied; memory settings against the container;
disks and free space; backups (native `BACKUP`, incremental chains)
and a restore ever tested; the system log tables' own growth; the
monitoring endpoint.

## 4. Trap catalogue

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **`default` user open** | `default` without a password, listening beyond localhost (the image's `CLICKHOUSE_SKIP_USER_SETUP` case; the DeepSeek exposure of 2025 was this) | connect as `default` from the bastion with no password | a password or no network for `default`; named users; report as critical |
| **Too many parts** | the loader inserting row by row, or a partition key by hour on a year's data | `system.parts` active parts per partition climbing; inserts delayed, then `TOO_MANY_PARTS` | batch the inserts (the loader's team), a coarser partition key; report |
| **TTL not applied** | a 30-day TTL the customer believes enforced, `merge_with_ttl_timeout` 4h and no merges on old partitions | rows past their TTL still there; the retention promised to the data register broken | `ALTER TABLE ... MATERIALIZE TTL`, or `ttl_only_drop_parts`; report |
| **Stuck mutation** | an `ALTER TABLE ... UPDATE` that fails on some parts | `system.mutations` with `is_done = 0`, a `latest_fail_reason`; merges blocked behind it | `KILL MUTATION`, fix and rerun; report |
| **Memory over the container** | `max_server_memory_usage` above the cgroup limit, the low-memory profile not applied | OOM kills of the server; `MEMORY_LIMIT_EXCEEDED` on reports | settings within the envelope; report |
| **System logs filling the disk** | `query_log`, `trace_log`, `metric_log` with no TTL | the disk alert; `system.parts` of the `system` database | TTLs on the system tables, or off; report |
| **Monitoring endpoint off** | the `<prometheus>` block left commented, a scrape target configured | the target down in Prometheus; an empty dashboard | enable it; report the gap |
| **Backup chain broken** | incremental `BACKUP`s whose base was deleted | a restore test fails | a new full backup; a retention that keeps the chain; report |
| **Replica of a ghost** (with replication only, later) | Keeper lost or wiped | `system.replicas.is_readonly = 1`, inserts refused | `SYSTEM RESTORE REPLICA` after Keeper is back; report |
| **Analytics copy of personal data** | the loader copies the customers' names and emails where the data register says only aggregates go | the tables' columns against the register | drop or pseudonymise, agreed; report (a governance finding) |
| **An analyst's DuckDB file** | a `.duckdb` file of the customers' table on the reporting node, outside the register | a file listing; the register | report; delete with the customer's agreement |
