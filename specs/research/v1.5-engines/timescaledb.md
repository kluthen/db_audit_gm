# TimescaleDB: draft

Status: research draft v1, 2026-12-02, **v1.5** (D740). Everything here
is `(proposed)` except what the owner settled on 2026-12-02: PostgreSQL
19 support re-checked at the spec, else an 18 engine (D747); the TSL
build for local games, the owner asked before hosting one for others,
else the Apache build (D748, the owner's rule, not a legal ruling); the
`sql-exporter` brick (D750).
Sources: [log.md](log.md) L2. Questions: [open-questions.md](open-questions.md).

## 1. What it is, for the game

TimescaleDB is an **extension inside a PostgreSQL cluster**
(`shared_preload_libraries = 'timescaledb'`), not a server of its own.
The typical estate is one or two hypertables (metrics, sensor or
machine readings, events) beside an ordinary OLTP schema in the same
database, with compression and retention policies and continuous
aggregates feeding dashboards. So it is the cheapest of v1.5's five
areas: the `postgres` brick, its exporter, standbys, backups and the
players' access all apply as they are.

The clinic franchise already has a natural home for it: `vet-machinery`
(the machines' readings). The shop has none; a ferry company (the v1.1
example, skerrow-ferries) has vessel telemetry.

## 2. Versions and licence (checked 2026-12-02)

- **2.32.2** (2026-12-01); 2.32.x supports **PostgreSQL 16, 17 and 18
  only** (up to 18.6, 17.11, 16.15).
- **The game's `postgres` brick is PostgreSQL 19.** TimescaleDB does not
  build on 19 yet. This is the main dependency finding of this area:
  either TimescaleDB waits for a 19-capable release, or it runs on an
  **18 engine of the `postgres` brick**, which needs v1.2's engines.
  O340.
- **The licence split**: code outside `tsl/` is Apache-2.0; `tsl/` is
  the Timescale License (TSL), built into a separate library.

| Apache-2.0 (the `-oss` build) | TSL ("Community") only |
|---|---|
| hypertables, chunks, `set_chunk_time_interval`, `drop_chunks` | compression / columnstore (hypercore) and its policies |
| `time_bucket`, `first`/`last`, `histogram` | continuous aggregates and their refresh policies |
| the `timescaledb_information` views (jobs, job_stats, chunks...) | `add_retention_policy`, reorder, `move_chunk` |
| `timescaledb_pre_restore`/`post_restore` | `add_job`/`alter_job`/`run_job`, gap filling, SkipScan, Toolkit |

- **Almost every interesting trap needs the TSL build** (§5): an Apache
  build gives hypertables and chunk intervals only.
- **Does the TSL allow the game?** The TSL grants use "for your own
  internal business purposes" and forbids offering the database as a
  service. A player cloning the game and building the image on their
  own machine is, on the researcher's reading, an internal user. A game
  **hosted on the shared VPS for outside players** (as in the junior
  week) is the grey zone: the players get DDL on a server someone else
  runs. Not legal advice. O341: proposed, TSL build for local games;
  ask before hosting a TimescaleDB game for others, or fall back to
  the Apache build there with a reduced trap list.
- Runtime check: `SHOW timescaledb.license` (`timescale` or `apache`).

## 3. How it fits the game

### 3.1 A brick option, not a brick

- An **option of the `postgres` brick** (options exist since v0.5,
  D236, D262): `timescaledb: true` adds the package (Timescale's APT
  repository for Debian, the TSL build) and the preload line, on the
  engines its range allows (`engines: ">=16,<=18"` until a 19 release).
- Footprint: the library adds a few tens of MB to the image; memory as
  plain PostgreSQL plus its background workers. The official image's
  `timescaledb-tune` is **not** used: the brick's envelope sets the
  memory (and "an untuned container sized from the host's memory" is a
  trap of its own, §5).
- `timescaledb.max_background_workers` (default 16) must fit
  `max_worker_processes`; the validator checks it.

### 3.2 Domain, purposes, jobs

- A **telemetry stream**: a producer writing readings into a hypertable
  (the scheduler's existing producer model, PostgreSQL driver
  unchanged).
- **Policies** (compression, retention, cagg refresh) are Timescale's
  own background jobs, not scheduler jobs: they show in
  `timescaledb_information.jobs`, which is where the players look.
- A **purpose** reads the continuous aggregate (a dashboard of the
  customer's, a daily report job) and states its invariant: "the
  figures are at most an hour old", "readings are kept 13 months" (the
  regulatory or contractual figure), which the retention policy can
  break.
- Fake aging (v0.6 D489): the history of a hypertable is just rows with
  past timestamps; chunks and their compression state must be produced
  by actually running the policies on the filled history (to verify in
  a prototype: the fill writes rows, then `CALL run_job()` compresses
  the old chunks). Real aging needs nothing new.

### 3.3 What the players see from the bastion

`psql` as today; the documentation site gains a TimescaleDB page (the
information views, the policies); the game assistant knows the views.

### 3.4 Monitoring

- `postgres_exporter` v0.21.1 still runs custom queries
  (`extend.query-path`) but marks them **deprecated**. Proposed: a
  `sql-exporter` brick (`burningalchemist/sql_exporter` 0.24.14) for
  Timescale's metrics (jobs failed and seconds since last success,
  chunks per hypertable, uncompressed chunks older than the policy,
  cagg lag), reusable for dbt's run results ([transformations.md](transformations.md))
  and any other SQL-sourced metric. Alternative: keep the deprecated
  custom queries while they work. O345.
- pgwatch (already a brick) has no Timescale presets worth relying on
  (not checked in source; to verify).

## 4. What a DBA audits on it

Chunk interval against ingest rate (default 7 days); chunk count;
compression state and ratio; `job_stats` and `job_errors` (failures,
`scheduled = false`, `next_start`); continuous aggregates
(`materialized_only`, the refresh window: real-time aggregation is
**off by default since 2.13**); the extension's version against the
installed library and against the standby's and the restore host's;
`max_background_workers` against databases and jobs; backups (logical
restore needs `pre_restore`/`post_restore`, the same Timescale version,
and no `pg_restore -j`); retention against the business's requirement;
unique keys (they must include the time column); known CVEs
(CVE-2026-29089, fixed in 2.25.2).

## 5. Trap catalogue

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **Chunk interval wrong** | 5 minutes on a slow stream (thousands of chunks), or a year on a fast one (one huge chunk never compressed) | `timescaledb_information.chunks` count; planning time; locks per query | `set_chunk_time_interval` for new chunks; report; old chunks stay as they are |
| **Compression policy not running** | the policy's job `scheduled = false`, or failing (a column order the policy refuses) | `job_stats.last_run_status`, `job_errors`; the hypertable's size grows; old chunks uncompressed | fix and run the job; report the disk it gives back |
| **Background workers starved** | `timescaledb.max_background_workers` below the jobs, or `max_worker_processes` too low | jobs run late or never; `next_start` in the past | raise both within the envelope; restart; report |
| **Retention shorter than the requirement** | a 90-day retention policy where the purpose's invariant says 13 months | data older than 90 days gone; the yearly report wrong | stop the policy at once; report the loss (the data is gone); tell the customer what the requirement is |
| **Retention drops what a cagg still needs** | retention on the raw hypertable shorter than the aggregate's refresh window | a refresh recomputes a bucket from partial raw data, and the dashboard's past changes | align the windows; report |
| **Stale aggregate** | the cagg's refresh policy removed or hourly, the dashboard believed live (real-time off) | the dashboard lags by hours; `materialized_only = true` | a refresh policy that matches the need, or real-time on; report |
| **Restore that cannot work** | the nightly logical backup restored with `pg_restore -j`, or without `pre_restore`, or a `pg_dump -t` of one hypertable as "the backup" | a restore test fails or loses the catalog | document and test a working procedure; report |
| **Extension version mismatch** | the library upgraded, `ALTER EXTENSION timescaledb UPDATE` never run; or the standby on another version | `pg_extension.extversion` against the library's; warnings in the log | update the extension in a fresh session; align the standby; report |
| **PostgreSQL ahead of Timescale** | a PostgreSQL minor past what the installed Timescale supports | the release notes' compatibility line; errors on start in the worst case | pin the minor or upgrade Timescale first |
| **Unique key without the time column** | the application's dedupe key on the device and reading id only, refused on the hypertable, so dropped | duplicates in the readings | a unique key including the time column; clean the duplicates, agreed |
| **Apache build where policies are expected** | the node built without the TSL library | `SHOW timescaledb.license` = `apache`; `add_retention_policy` missing; the customer's runbook fails | install the TSL build, or replace the policies with scheduled `drop_chunks`; report |
| **Untuned memory** | `timescaledb-tune`'s output sized from the host, not the container's limit | `shared_buffers` above the envelope; OOM kills under load | size from the limit; report |
| **Old version with a CVE** | an engine before 2.25.2 | the version | upgrade; report |
