# Transformations: dbt and the like: draft

Status: research draft v1, 2026-12-02, **v1.5** (D740). Everything here
is `(proposed)` except what the owner settled on 2026-12-02: dbt Core
1.x with dbt-postgres (D749); the `transformer` role and the
`sql-exporter` path for its run metrics (D750).
Sources: [log.md](log.md) L2. Questions: [open-questions.md](open-questions.md).

## 1. The choice (checked 2026-12-02)

| | dbt Core 1.x | dbt 2 (ex-Fusion) | SQLMesh |
|---|---|---|---|
| Version | 1.12.8 (2026-12-02); 1.13 announced as the last 1.x minor, with 3 to 5 years of critical support | 2.0.11; GA 2026-09 | 0.236.4, still 0.x |
| Licence | Apache-2.0 | `dbt-oss` Apache-2.0; the `dbt` binary proprietary (free for internal use); ELv2 gone since 2026-06-01 | Apache-2.0; at the Linux Foundation since 2026-03-25 |
| PostgreSQL | `dbt-postgres` 1.11.0 | **not supported** (GA: Snowflake, BigQuery, Databricks, Redshift, DuckDB; ClickHouse beta) | yes, and PostgreSQL is its recommended state store |
| ClickHouse | `dbt-clickhouse` 1.10.4 (ClickHouse Inc.) | beta | yes (not as state store) |
| Owner | dbt Labs, merged with Fivetran 2026-06-01; says Core stays open source | | Fivetran contributed it |

**Recommendation: dbt Core 1.12 with dbt-postgres**: what DBAs
recognise, no licence ambiguity, years of support left, and its
PostgreSQL failure modes are real, documented in source and plantable
(§4). dbt 2 cannot target PostgreSQL. SQLMesh is a good later variant
(its virtual environments leave physical tables and schemas behind
until its janitor runs; its state database is one more PostgreSQL
database to audit) but less known. O343.

## 2. How it runs in real shops

`dbt build` (models, tests, snapshots, seeds in order) or `dbt run`
then `dbt test`, a one-shot command line, started by cron in small
shops and by Airflow, Dagster or Prefect in larger ones. Airflow alone
needs 4 to 8 GB: out of the game's reach, a name in the lore only. The
warehouse of a small shop is often its PostgreSQL primary itself (an
`analytics` schema or database), sometimes a reporting instance fed
from it, later ClickHouse for the large facts.

## 3. How it fits the game

### 3.1 The brick

- **A `dbt` brick of role `transformer`**: Python on the game's base,
  `dbt-core` and `dbt-postgres` pinned (and `dbt-clickhouse` when the
  scenario has ClickHouse), a cron daemon running a wrapper around
  `dbt build`, the dbt project in its seed files, `profiles.yml` with
  the target. Idle most of the time; a run costs roughly 100 to 300 MB
  (estimate). Proposed limits 0.5 CPU, 384M; 256M disk.
- Alternative weighed: dbt inside the `scheduler` image as a new job
  method. Rejected (proposed): dbt's dependency tree (and its CVEs,
  §4) would weigh on every scheduler node; a brick of its own is what
  real shops run (a dbt container), and its node is where the players
  find `profiles.yml`, the project and the `target/` artifacts.
- **A purpose job of `method: dbt`** (proposed): the job names the dbt
  selector it runs (`dbt build --select tag:nightly`), its cadence in
  the dbt node's crontab, its connections the `profiles.yml` targets;
  the purpose's trace reads dbt's `run_results.json`. The loader's
  checks extend as for `pg_cron` jobs (formats.md, "A `pg_cron` job on
  a database part").
- **The control panel** (v1.2 6.4): `run-job` runs a dbt job now, the
  "rerun last night's models" the owner foresaw ("starting batch
  processing for report manually"). `--full-refresh` would be a
  catalogue action of its own, if a scenario needs it.

### 3.2 What it runs against

The customer's **PostgreSQL primary**, an `analytics` schema: realistic
and itself the first finding (it should be the reporting instance or a
standby-fed one). The reporting instance as the "right" target in the
answer key. ClickHouse only in a scenario that has it.

### 3.3 What the players see from the bastion

The dbt node over SSH (read access to the project, `profiles.yml`,
`target/`, the cron entries and the wrapper's log); on PostgreSQL, dbt's
connections in `pg_stat_activity` (`application_name` `dbt`, its query
comments), its locks in `pg_locks`, its tables in `analytics`. The
documentation site's dbt page; the game assistant reads dbt projects
(its stance: a DBA, not an analytics engineer).

### 3.4 Monitoring

No maintained Prometheus exporter for dbt exists. The wrapper parses
`run_results.json` after each run and publishes `dbt_last_run_success`,
`dbt_last_run_timestamp_seconds`, `dbt_run_duration_seconds`,
`dbt_node_failures`, `dbt_test_warnings`. **How they reach Prometheus
is open**: the game has no node_exporter (each node carries the
node-health script instead); options are a metrics file the
node-health script serves (to check in its code), a Pushgateway brick,
or the `sql-exporter` brick of [timescaledb.md](timescaledb.md) reading
an `analytics.dbt_runs` table the wrapper writes (Elementary's
approach, without Elementary). O345. The alert that matters is "no
successful run for N hours", not only "a run failed".

## 4. What a DBA audits on it, and the trap catalogue

Read in dbt-postgres's macros at dbt-adapters `836b14c`: a `table`
model is built as `<model>__dbt_tmp`, the old table renamed to
`__dbt_backup`, the new one renamed in, then the backup dropped with
`CASCADE` (ACCESS EXCLUSIVE locks); `copy_grants` is false on
PostgreSQL; drops of relations and schemas cascade.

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
