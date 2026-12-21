# PL/pgSQL: research log

Status: append-only research log. Each entry is dated and says what was
checked, by which report, and what is **verified** (read in source at a
cited commit, or on a live official page) against **inferred**.

## L1 (2026-12-02): the upstream facts, two reports

Two research reports, written by research agents for this branch and
kept verbatim in [sources/](sources/) as the research's record. Every
claim there carries its source beside it, checked on 2026-12-02.

| Report | What it covers | Marks |
|---|---|---|
| [sources/usage.md](sources/usage.md) | How server-side code is used in production PostgreSQL: prevalence (§0), the usage patterns with what the code looks like (§1: triggers, business logic and RPC, procedures with `COMMIT`, partition maintenance, scheduled jobs, ETL and report functions, `SECURITY DEFINER` wrappers, event triggers, dynamic SQL, Oracle-migrated code, other languages); how DBAs observe it (§2: `track_functions`, `pg_stat_statements.track`, `auto_explain`, plpgsql_check, plprofiler, the catalogs, with audit queries); managed providers' languages (§3); what changed in PostgreSQL 14 to 19 for procedural code (§4); ideas for the game (§5, the author's synthesis) | sources beside each claim; "UNCONFIRMED" where no source was read; inference flagged as such |
| [sources/failures.md](sources/failures.md) | The known failure points, each as WHAT / SYMPTOMS / PROOF / FIX / SOURCES with a game note: A security (A1–A8), B performance (B1–B8), C concurrency and transactions (C1–C5), D correctness (D1–D8), E operations (E1–E6), F monitoring blind spots (F1–F4), and version notes for a PostgreSQL 19 scenario | [V] verified against the source that day; [V-snippet] located, confirmed through a summary only; [UNCONFIRMED] general knowledge, to check before relying on it |

The drafts cite these as `usage §n` and `failures Xn`. Where a draft
leans on an [UNCONFIRMED] or [V-snippet] claim, it says so.

## L2 (2026-12-02): the game's code, read by the spec writer

Read in this worktree at `6578d4b` (`dev`). Verified in source unless
marked inferred. Paths are from the repository root.

**Server-side code the customer already has.** Every persistent routine
pins its own `search_path`; the healthy baseline is already the safe
form.

- `domains/vet-portal/data/schema.sql:292–600`: the portal's API as
  `SECURITY DEFINER` functions, SQL and PL/pgSQL (`portal_login`,
  `portal_session`, `portal_activate`, `portal_reset`, ...), each
  `SET search_path = public, pg_temp`; `portal_keeper_granted` and
  `portal_owner_since`, definer SQL functions called from row-level
  security policies (:316–330).
- `domains/vet-machinery/data/biomed/schema.sql:131–200` and
  `vitals/schema.sql:141–185`: partition maintenance in PL/pgSQL,
  `EXECUTE format('... %I ... %L', ...)`, `mach_create_partitions` and
  `mach_drop_shipped` `SECURITY DEFINER`, all pinned.
- `domains/vet-scheduling/data/schema.sql:313`: `sched_free_slots`, a
  `LANGUAGE sql STABLE` set-returning function; :469–477 an `AFTER
  UPDATE ... FOR EACH ROW WHEN (...)` trigger in PL/pgSQL.
- `purposes/shop-sales-reporting/material/target/data.sql:100`:
  `rpt.close_day()`, a PL/pgSQL procedure, `SECURITY INVOKER SET
  search_path = pg_catalog, pg_temp`, set-based, no `COMMIT` (a
  procedure with a `SET` clause could not commit, failures C3).
- Two faults already change server-side code through a seed snippet:
  `faults/purpose-day-boundary-wrong-zone/inject/close_day.sql.snippet`
  (the close's procedure with its own `SET TimeZone`) and
  `faults/purpose-heavy-job-on-database-node/inject/sales_detail_rollup.sql.snippet`.
- The other `CREATE FUNCTION`s in `domains/*/data/*.sql` are
  `pg_temp.` load helpers, gone after the load.

**The `postgres` brick** (`bricks/postgres/Dockerfile`, `brick.yaml`,
`docs/gm.md`, `docs/player.md`, `rootfs/usr/local/sbin/gm-entrypoint`):

- PGDG's `trixie-pgdg` source; installs `postgresql-19`, pgBadger,
  pgCluu, `postgresql-19-cron` (pinned 1.6.8-1.pgdg13+3) and
  `postgresql-19-pgaudit` (pinned, "always installed, turned on by a
  seed only"), the cron daemon. No other PL, no plpgsql_check.
  `auto_explain` ships in `postgresql-19` (contrib).
- `pg_stat_statements` is created at initdb in the `postgres` database;
  a seed preloads it (`shared_preload_libraries`), with `pg_cron`
  where a scenario wants it.
- The players' role on a self-hosted node is `dba`, `SUPERUSER`
  (entrypoint :437): they can already create and replace functions,
  set `track_functions`, `LOAD 'auto_explain'`, create extensions.
- **Managed mode** (v1.1): the master user `admin` is not a superuser;
  `SET` on an allowlist that has no `track_functions`, no
  `plpgsql.variable_conflict` (entrypoint :76); no untrusted languages,
  C functions or event triggers (player.md :219); the provider's
  modifiable list ([v1.1 master spec](../../versions/v1.1/master-spec.md)
  7.4) has no `track_functions`, has `pg_stat_statements.*` and
  `auto_explain.*`, and `shared_preload_libraries` from
  `pg_stat_statements`, `pgaudit`, `auto_explain` only; the extension
  allowlist (7.5) is `pg_stat_statements`, `pgaudit`, `pg_buffercache`,
  `pgstattuple`, `pg_prewarm`; `pg_cron` is off it (D689).
  `session_replication_role` is on the `SET` allowlist.

**Monitoring.** pgwatch runs the `basic` preset (`bricks/pgwatch/docs/gm.md`
:83–95), which has no function metric; a preset with init SQL is not
used. No function statistics collector was found in the
`postgres-exporter` brick (searched for `stat_user_functions`,
`track_functions`, `sproc`: no match in `bricks/`, `tools/`, `faults/`).
Inferred, not verified: no dashboard shows function statistics today.

**Fake aging** ([v0.6 master spec](../../versions/v0.6/master-spec.md) 9):
statistics stay off during the fill and are reset at the clean restart
(9.4 steps 3, 5, 6); `pg_cron` and the cron daemon run in the tail only;
routines pinning their own `search_path` are covered by the fill and
left with a new catalog row version (9.4, 9.10). So any evidence read
from `pg_stat_user_functions`, `pg_stat_statements` or a job's run
history is the tail's.

**Faults.** 45 fault definitions; fields read in
`faults/purpose-day-boundary-wrong-zone/fault.yaml` and
`faults/scheduler-transaction-held-open/fault.yaml`. Families in use
include security, performance, rules, maintenance, data-integrity,
monitoring; injection kinds `seed-file` (29), `state` (8), `provider`,
`parameter`, `topology`; sealed checks judging `runs` (10) or
`triggers` (1), the rest the state.

## L3 (2026-12-02): PGDG packages for PostgreSQL 19, checked by the spec writer

Fetched `https://apt.postgresql.org/pub/repos/apt/dists/trixie-pgdg/main/binary-amd64/Packages.gz`
(the brick's own source) on 2026-12-02. Verified:

| Package | Versions listed | Depends (newest) | Installed size |
|---|---|---|---|
| `postgresql-19-plpgsql-check` | 2.10.16-1.pgdg13+1, +2; **2.11.1-1.pgdg13+1** | `postgresql-19 (>> 19.0)`, `libc6` | 800 kB |
| `postgresql-plpython3-19` | 19.0-1.pgdg13+1, 19.0-2.pgdg13+1 | `postgresql-19 (= 19.0-2.pgdg13+1)`, `libpython3.13` | 482 kB, plus libpython3.13 |
| `postgresql-plperl-19` | 19.0-1, 19.0-2 | (not read) | |
| `postgresql-pltcl-19` | 19.0-1, 19.0-2 | (not read) | |
| `postgresql-19-orafce` | 4.17.1, 4.17.2, 4.17.3 | (not read) | |
| `postgresql-19-partman` | 5.5.0, 5.5.1 | (not read) | |
| `postgresql-19-plprofiler` | 4.2.5-6.pgdg13+1 | (not read) | |
| `postgresql-19-pldebugger` | 1:1.11-1.pgdg13+1 | (not read) | |

So the usage report's `postgresql-19-plpgsql-check` 2.11.1 is
confirmed against the brick's source. Two consequences, inferred:
plpgsql_check 2.11.1 needs a server package newer than 19.0-1, and the
in-core PLs pin the server's exact build, so they are installed in the
same `apt-get` as `postgresql-19`. libpython3.13's size was not read.
