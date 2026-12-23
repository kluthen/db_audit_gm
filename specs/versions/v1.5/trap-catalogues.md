# v1.5 — Trap catalogues

Status: companion of the [master spec](master-spec.md), consolidated
2026-12-02, approved with it on 2026-12-23 (D946). The slot that eats
the disk reuses v1.3's `pg-logical-slot-retained` (D851).

These are catalogues: the GM picks a scenario's traps, and the owner
does not. Each row becomes a fault definition when a scenario first
needs it (or when the definition of done asks for a few, master spec
16). The sources are the research's, checked on 2026-12-02: dbt's
PostgreSQL macros read in source, Debezium's and Kafka's documentation,
TimescaleDB's source and documentation
(`specs/research/v1.5-engines/log.md` L2).

## 1. Transformations: dbt

**What a DBA audits**: the role dbt logs in as and where its password
lives; the target (the primary, or the reporting instance); the
materialisations and their locks (a `table` model is built as
`<model>__dbt_tmp`, the old table renamed to `__dbt_backup`, the new
one renamed in, then the backup dropped with `CASCADE`, under ACCESS
EXCLUSIVE locks); grants (`copy_grants` is false on PostgreSQL);
objects outside dbt depending on its tables; incremental keys;
snapshots' growth; tests' severity; leftovers; the schedule and the
alert on the last success; the docs server's exposure; the version.

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **dbt as superuser** | `profiles.yml` logs in as `postgres` | the file; `pg_stat_activity` | a role owning the `analytics` schema with `SELECT` on its sources; report |
| **Password in clear** | `profiles.yml` with the password inline, world-readable, also in the image | the file and its mode | `env_var()` from a secret; rotate the password; report |
| **Grants that vanish nightly** | the reporting role's `SELECT` granted by hand on dbt's tables | each morning the BI tool fails until someone re-grants; the grants are absent after every run | `grants:` in the model config or default privileges; report |
| **A view dropped by the rebuild** | an analyst's (or the BI tool's) view on a dbt table, not in dbt | the view disappears at each run (`DROP ... CASCADE`) | bring the view into dbt, or point it at a stable view dbt manages; report |
| **The swap blocks the application** | a dbt table model on a table the application reads, rebuilt at 09:00 | lock waits behind the rename's ACCESS EXCLUSIVE lock; the application stalls; dbt deadlocks on `__dbt_backup` drops with `threads` > 1 | schedule off-peak, incremental models, or a separate reporting instance; report |
| **Runs on the primary** | the prod target is the primary | the load spike at the run's hour on the primary's dashboard; WAL and replication lag spikes | point the target at the reporting instance (or a standby for reads); report |
| **Incremental duplicates** | an incremental model whose `unique_key` is not unique, or nullable | duplicated rows in the figures; totals too high | fix the key, full refresh, agreed; report the wrong figures' span |
| **Snapshot grows without end** | a snapshot every 5 minutes with the `check` strategy on a noisy column | the snapshot table the largest of the database | the `timestamp` strategy, a daily cadence; prune, agreed; report |
| **Tests that cannot fail** | the key tests at `severity: warn`, no `--warn-error` | the run green, `run_results.json` full of warnings; the data wrong | errors on the tests that matter; report |
| **Leftovers** | `__dbt_tmp`, `__dbt_backup` from failed runs, `dbt_<dev>` schemas from developers on prod | relations in the catalog; disk | drop them, agreed; report the process gap |
| **The run that never happened** | the cron entry commented out (or the timezone wrong, as the v0.4 scheduler fault) | the dashboards' data a day old; no alert, since only failures alert | restore the schedule; alert on the last success's age; report |
| **Artifacts exposed** | `dbt docs serve` on all interfaces (CVE-2024-36105's case), `manifest.json` with compiled SQL readable | the docs site reachable from the bastion | stop it or bind it locally; report |
| **Old dbt with advisories** | dbt-core below 1.12.6 (`dbt deps` path escape, GHSA-xwgp-43x8-639j) | the version | upgrade; report |

## 2. Streaming: Kafka and CDC from PostgreSQL

**What a DBA audits.** On PostgreSQL: `wal_level = logical`; the slots
(active, retained WAL, `wal_status`), `max_slot_wal_keep_size`
(unlimited by default) and, from 18, `idle_replication_slot_timeout`;
the publication's tables; REPLICA IDENTITY on captured tables without a
key; the CDC role (a superuser, or a dedicated replication role);
failover slots (`sync_replication_slots`, `synchronized_standby_slots`,
from 17) when there is a standby. On Kafka: topic replication factor
and `min.insync.replicas`; retention (`retention.ms` of -1); compaction
of the internal topics; consumer lag and dead groups; listeners
(PLAINTEXT), authentication and ACLs; the data directory; the version
against Kafka's CVE list.

The rows marked *Connect only* wait for a `kafka-connect` brick (master
spec 2, out of scope); they are kept so they are not lost.

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **The slot that eats the disk** | the connector stopped (or crashed) for days, its slot kept; `max_slot_wal_keep_size = -1` | `pg_wal` growing; the slot inactive, retained WAL in GB; the disk alert, eventually the primary stopping | restart the connector if wanted (it catches up), or drop the slot and plan a re-snapshot, agreed; set `max_slot_wal_keep_size`; alert on retained WAL; report the trade (full disk against a broken CDC) |
| **The quiet database** | the captured database idle beside a busy one on the same cluster; no heartbeat | the slot's `restart_lsn` never advancing although the connector is healthy | `heartbeat.interval.ms` and a heartbeat action query; report |
| **A table not captured** | publication `filtered` without a table the purpose needs | the consumer never sees its changes; the purpose's invariant broken | add the table (and snapshot it), agreed; report |
| **Updates and deletes lost** | a captured table without a primary key, REPLICA IDENTITY DEFAULT | inserts arrive, updates and deletes never do; the partner keeps deleted rows | a key or REPLICA IDENTITY FULL; report what was missed |
| **TOAST placeholders** | a large text column unchanged in an update, REPLICA IDENTITY DEFAULT | `__debezium_unavailable_value` in the target table | REPLICA IDENTITY FULL or the consumer keeps the old value; clean the target; report |
| **Slot lost on failover** | a standby promoted (in the scenario's history) with no failover slots | the connector re-snapshotted, or silently skipped changes | failover slots (17+); report the gap |
| **CDC as superuser** | the connector logs in as `postgres` | `pg_stat_replication` / `pg_stat_activity`'s user; the connector config | a role with `REPLICATION` and `SELECT` on the published tables; report |
| **Topics kept forever** | `retention.ms = -1` on the CDC topics | the broker's disk growing | a retention that covers the consumers' worst lag, agreed; report |
| **A consumer that stopped** | a consumer group dead for days, retention shorter than its lag | lag climbing, then offsets out of range: data skipped | restart and replay from the source; report the loss window |
| **Internal topic not compacted** | Debezium's or Connect's offsets topic created with `cleanup.policy=delete` | offsets lost after retention; a re-snapshot | `compact`; report |
| **Open broker** | PLAINTEXT listener advertised beyond the internal network, no ACLs | kcat from the bastion reads any topic, personal data included | SASL/TLS or network restriction, ACLs; report (governance: the topics carry what the source tables carry) |
| **Combined mode, replication factor 1** | the defaults | the broker's config; the topics' description | report as an accepted risk with the customer, or plan a three-node cluster |
| **Old broker with CVEs** | a 3.9.0 or 4.3.1 broker (Kafka's CVE list: the 2025 JAAS login-module CVEs, the 2026 Connect and DoS batch) | the version | upgrade within the line; report |
| **Connect wide open** (Connect only) | REST port 8083 reachable without authentication, override policy `All`, a database password in a connector config | `curl` from the bastion returns the configs | close the port, `None` or `Allowlist`, config providers for secrets; report |
| **Dead letter queue that cannot exist** (Connect only) | a sink with a DLQ on a single broker (DLQ replication factor default 3) | the sink task failed at start | replication factor 1 for the DLQ, or no DLQ; report |

## 3. TimescaleDB

**What a DBA audits**: chunk interval against ingest rate (default 7
days); chunk count; compression state and ratio; `job_stats` and
`job_errors` (failures, `scheduled = false`, `next_start`); continuous
aggregates (`materialized_only`, the refresh window; real-time
aggregation is off by default since 2.13); the extension's version
against the installed library, the standby's and the restore host's;
`max_background_workers` against databases and jobs; backups (a logical
restore needs `timescaledb_pre_restore()`/`post_restore()`, the same
TimescaleDB version, and no `pg_restore -j`); retention against the
business's requirement; unique keys (they must include the time
column); known CVEs (CVE-2026-29089, fixed in 2.25.2).

**The Apache build** (`license: apache`, master spec 8.3) has
hypertables and chunks only: a game hosted for outside players without
the owner's word draws only from the rows marked **A** below.

| Trap | A | Planted as | Shows up | Accepted resolution |
|---|---|---|---|---|
| **Chunk interval wrong** | A | 5 minutes on a slow stream (thousands of chunks), or a year on a fast one (one huge chunk never compressed) | `timescaledb_information.chunks` count; planning time; locks per query | `set_chunk_time_interval` for new chunks; report; old chunks stay as they are |
| **Compression policy not running** |  | the policy's job `scheduled = false`, or failing (a column order the policy refuses) | `job_stats.last_run_status`, `job_errors`; the hypertable's size grows; old chunks uncompressed | fix and run the job; report the disk it gives back |
| **Background workers starved** |  | `timescaledb.max_background_workers` below the jobs, or `max_worker_processes` too low | jobs run late or never; `next_start` in the past | raise both within the envelope; restart; report |
| **Retention shorter than the requirement** |  | a 90-day retention policy where the purpose's invariant says 13 months | data older than 90 days gone; the yearly report wrong | stop the policy at once; report the loss (the data is gone); tell the customer what the requirement is |
| **Retention drops what a cagg still needs** |  | retention on the raw hypertable shorter than the aggregate's refresh window | a refresh recomputes a bucket from partial raw data, and the dashboard's past changes | align the windows; report |
| **Stale aggregate** |  | the cagg's refresh policy removed or hourly, the dashboard believed live (real-time off) | the dashboard lags by hours; `materialized_only = true` | a refresh policy that matches the need, or real-time on; report |
| **Restore that cannot work** | A | the nightly logical backup restored with `pg_restore -j`, or without `pre_restore`, or a `pg_dump -t` of one hypertable as "the backup" | a restore test fails or loses the catalog | document and test a working procedure; report |
| **Extension version mismatch** | A | the library upgraded, `ALTER EXTENSION timescaledb UPDATE` never run; or the standby on another version | `pg_extension.extversion` against the library's; warnings in the log | update the extension in a fresh session; align the standby; report |
| **PostgreSQL ahead of Timescale** | A | a PostgreSQL minor past what the installed Timescale supports | the release notes' compatibility line; errors on start in the worst case | pin the minor or upgrade Timescale first |
| **Unique key without the time column** | A | the application's dedupe key on the device and reading id only, refused on the hypertable, so dropped | duplicates in the readings | a unique key including the time column; clean the duplicates, agreed |
| **Apache build where policies are expected** | A | the node built without the TSL library | `SHOW timescaledb.license` = `apache`; `add_retention_policy` missing; the customer's runbook fails | install the TSL build, or replace the policies with scheduled `drop_chunks`; report |
| **Untuned memory** | A | `timescaledb-tune`'s output sized from the host, not the container's limit | `shared_buffers` above the envelope; OOM kills under load | size from the limit; report |
| **Old version with a CVE** | A | an engine before 2.25.2 | the version | upgrade; report |

"Apache build where policies are expected" is plantable on either
build: on a hosted Apache game the customer's runbook names a policy
the server cannot run.
