# PL/pgSQL: trap catalogue

Status: companion of the [master spec](master-spec.md), consolidated
2026-12-02 from the research's catalogue, awaiting the owner's approval
with it. Format of the [v1.2 trap catalogues](../v1.2/trap-catalogues.md),
with two columns added: **Aging** and **Source**.

**The module's scope** (master spec 1, 2): PL/pgSQL is an optional
module; trusted languages only, so the untrusted-language trap is in
section 9, later; the players may report, edit an existing routine or
create a new one, so every row's accepted resolution may be met by new
code; **v1.4 tests the S rows only**, the T and R rows stay
catalogued, untested in v1.4. Every module fault declares
that it needs the `plpgsql` option (master spec 5.2; the field,
`requires_option` or `option_present`, is open in master spec 18).

This is a catalogue: the GM picks a scenario's traps, and the owner does
not. A row becomes a fault definition when a scenario first needs it
(section 8 says what that takes for four of them). Every row targets
PostgreSQL 19 on the `postgres` brick; a version note says where an
older engine changes it.

**Provider moves** (v1.3, built before v1.4): a move of a database
carrying the module meets v1.3's [trap catalogue](../v1.3/trap-catalogue.md)
rows on objects owned by `postgres`, an extension the provider does not
offer, a preload library and an event trigger. They stay v1.3's rows,
not repeated here; master spec 13 says how the module's code meets
them. A move's restore is also a restore drill for "A restore that
fails on a function" (section 5).

**Source** points into the research reports, kept verbatim in the
research record: `F-A1` is
[failures.md](../../research/plpgsql/sources/failures.md) entry A1,
`U-1.3` is [usage.md](../../research/plpgsql/sources/usage.md) section
1.3. A trap leaning on an [UNCONFIRMED] or [V-snippet] claim of the
report says so.

**Aging** (v0.6 master spec 9; master spec 11.1):

- **S**, short: evidence in the catalogs or reproducible on demand by
  the players; fits a fake-aged game and a short test (`supported`).
- **T**, tail: evidence from statistics, the log or a job's runs, which
  start at the clean restart; `tail-only` with a tail covering the run,
  or real aging.
- **R**, real load: needs concurrent writers or hours of growth; the
  fill emulates outcomes, not contention. `real-only` or a long tail; a
  long-run gating session, never a milestone's short test.

**Self-hosted only** (managed `admin` can't plant or meet it, master
spec 9) is marked *SH*.

## 1. Security

| Trap | Planted as | Shows up | Accepted resolution | Aging | Source |
|---|---|---|---|---|---|
| **A definer function with no pinned `search_path`** | a domain's `SECURITY DEFINER` function (the portal's, a monitoring wrapper) without its `SET search_path`, unqualified names in its body; `PUBLIC` keeping `CREATE` on `public`, as a cluster upgraded from before 15 does | `prosecdef` with no `search_path=` in `proconfig`; a low-privilege role shadows a name in `pg_temp` and runs code as the owner | `SET search_path = <schema>, pg_temp` (pg_temp last) or an empty path with every name qualified; revoke `CREATE` on `public` from `PUBLIC`; report the exposure | S | F-A1, U-1.7 |
| **Definer `EXECUTE` left to `PUBLIC`** | a sensitive definer function (a refund, an export, a password reset) created without `REVOKE ... FROM PUBLIC` | `proacl` null or `=X/`; the Grafana or monitoring role can call it | revoke from `PUBLIC`, grant to the one role; `ALTER DEFAULT PRIVILEGES` for the future | S | F-A5 (Supabase incidents: V-snippet, secondary) |
| **Injection through dynamic SQL** | `EXECUTE '... WHERE name = ''' || p_name || ''''` in a definer function, beside the domain's correct `format(%I, %L)` code | `prosrc` with `EXECUTE` and `||`, no `USING` or `format`; a payload as a low-privilege role; syntax errors in the log with input fragments | parameters through `USING`, identifiers through `%I`; report | S | F-A3, U-1.9 |
| **Definer functions owned by a superuser** | the definer functions owned by `postgres`, not a dedicated role | owner `rolsuper`; combined with any of the above, full superuser | a `NOLOGIN` owner with the least privileges | S | F-A4 (no incident found: UNCONFIRMED) |
| **A secret in a function body** | a dblink or foreign-server connection string with a password, an API key, in `prosrc` | `prosrc ~* 'password'`, readable by every role | a user mapping or a service file; rotate the credential; report | S | F-A8 (catalog readability: UNCONFIRMED, standard) |
| **`LEAKPROOF` set as a "performance fix"** | a function in an RLS policy's query, marked `LEAKPROOF`, that raises errors carrying its argument | `proleakproof` outside `pg_catalog` (`\df+` shows it from 18); a restricted user sees hidden values in errors | `NOT LEAKPROOF`; fix the index problem another way | S | F-A7 |
| **A definer RLS helper reachable by all** | the portal's keeper helper granted to `PUBLIC` and callable with any arguments | any role learns who granted access to which animal | revoke; the policy's role only | S | U-1.2, F-A5 |

## 2. Performance

| Trap | Planted as | Shows up | Accepted resolution | Aging | Source |
|---|---|---|---|---|---|
| **A per-row audit trigger on a bulk table** | an `AFTER ... FOR EACH ROW` audit trigger on a table a nightly load writes in bulk | the load's time; with `track_functions = pl`, the trigger function's `self_time` on top | a statement-level trigger with transition tables, or audit off for the load where allowed; report | T | U-5 idea 1, F-B7, U-1.1 |
| **Row-by-row loops in a nightly job** | an ETL procedure looping `FOR r IN SELECT ... LOOP UPDATE ... WHERE id = r.id` | with `track = all`, a nested `UPDATE` with calls equal to rows; a job duration growing with the data | one set-based `UPDATE ... FROM` / `MERGE`; batches by key range if needed | T (growth: R) | F-B1 (V-snippet) |
| **A volatile function in `WHERE`** | a report's filter `created_at > report_start()`, the function `VOLATILE` by default | a sequential scan on a large table; `provolatile = 'v'` | `STABLE`, or the value computed once | S | F-B2 |
| **An `IMMUTABLE` lie** | a function marked `IMMUTABLE` that reads a table or the time zone, used in an expression index | rows found by a sequential scan, missed by the index; `bt_index_check` | `STABLE`; rebuild or redesign the index | S | F-B3 |
| **The generic plan after five calls** | a function filtering on a skewed column (one huge tenant, a status) in pooled sessions | fast in a fresh `psql`, slow in the pool after six calls; 19's generic/custom plan counts | `SET plan_cache_mode = force_custom_plan` on the function (see section 7), dynamic `EXECUTE` for the statement, or extended statistics | S to reproduce, T for the history | F-B4 (V and V-snippet) |
| **A set-returning function's estimate** | a report joining `FROM report_fn()`, default `ROWS 1000` against millions | `Function Scan (rows=1000)` far from actual; a bad join | `ALTER FUNCTION ... ROWS n`; an inlinable SQL function or a view | S | F-B5 (defaults: UNCONFIRMED) |
| **Scalar functions per row in a report** | `SELECT ..., customer_name(o.customer_id)` over every order | invisible at `track = top`; nested calls equal to rows at `all` | a join; an inlinable SQL function | S (EXPLAIN), T (statistics) | F-B6 |
| **A hot counter row** | a trigger updating one summary row per insert | `Lock` waits on `transactionid` / `tuple`; huge `n_tup_upd` on a one-row table | statement-level or periodic aggregation | R | F-B7, U-1.1 |
| **`RAISE NOTICE` in a loop** | debug notices per row in a nightly job, carrying row data | the log volume at the job's time; personal data in the log | removed or guarded by a setting; the log's personal data reported (a governance link) | T | F-B8 (UNCONFIRMED sources) |

## 3. Concurrency and transactions

| Trap | Planted as | Shows up | Accepted resolution | Aging | Source |
|---|---|---|---|---|---|
| **`EXCEPTION` blocks per row** | a loader with `BEGIN ... EXCEPTION WHEN unique_violation` per row inside a long transaction | `SubtransSLRU` / `SubtransBuffer` waits across sessions, worst on a standby; fast XID use | `INSERT ... ON CONFLICT`; no `EXCEPTION` in per-row loops; short transactions | R | F-C1 (GitLab post-mortem, V) |
| **A purge as one huge transaction** | the nightly purge written as a function (no `COMMIT`), or its `COMMIT`s inside an `EXCEPTION` block | an old `xact_start` and `backend_xmin` at the job's time; dead rows not removable; bloat | a procedure committing in batches, called by `CALL` at top level | T | F-C2, U-1.3 |
| **`COMMIT` where it can't run** | a batching procedure called through `SELECT`, from a function, or in a client transaction | `invalid transaction termination` in the job's log | `CALL` at top level, in autocommit | T (S to reproduce) | F-C3 (message text: UNCONFIRMED) |
| **An advisory lock never released** | a job taking `pg_advisory_lock` at session level through PgBouncer in transaction mode | the job skips every run; an idle backend holding an advisory lock | `pg_advisory_xact_lock`; no session locks through the pooler | T | F-C4 (PgBouncer page: UNCONFIRMED) |
| **Triggers updating parent rows** | a child-table trigger updating `orders.total` | deadlocks naming the trigger in `CONTEXT`; `pg_stat_database.deadlocks` | a consistent lock order, or the aggregation deferred | R | F-C5 |

## 4. Correctness

| Trap | Planted as | Shows up | Accepted resolution | Aging | Source |
|---|---|---|---|---|---|
| **Swallowed exceptions** | an ETL function with `WHEN OTHERS THEN NULL` (or `RAISE NOTICE` and go on); a few bad rows in the source | target counts short of the source's; no error anywhere; the job "succeeds" | specific conditions only; errors logged to a table and re-raised, or the job failed over a threshold; the missing rows reloaded | S (state from the fill) | F-D1 |
| **Triggers silently off** | `session_replication_role = replica` left in a role's settings after a load, or a trigger left `DISABLE`d | the audit table stops growing; orphan rows; `tgenabled <> 'O'`; `pg_db_role_setting` | the setting removed, the trigger enabled; the orphans and the gap reported and repaired | S | F-D2 |
| **A `BEFORE` trigger returning `NULL`** | a branch of a `BEFORE` row trigger ending `RETURN NULL` | inserts for a subset of inputs silently skipped (`INSERT 0 0`) | `RETURN NEW`; the lost rows reported | S | F-D3 |
| **`SELECT INTO` without `STRICT`; `FOUND` after `EXECUTE`** | a price lookup with a duplicate key; an upsert checking `FOUND` after dynamic SQL | arbitrary prices; duplicates | `INTO STRICT`; `GET DIAGNOSTICS`; a unique key | S | F-D4 |
| **`NULL` in `IF`** | `IF v <> 'X'` skipping rows where `v` is null | the rule not applied to some rows | `IS DISTINCT FROM` | S | F-D5 (UNCONFIRMED source, standard) |
| **`plpgsql.variable_conflict` changed** | the server set to `use_variable`; a parameter named like a column | an `UPDATE` hitting every row on one server and not another | the setting back to `error`; prefixed names | S | F-D6 |
| **`now()` in a long batch; the `'now'` literal** | a batch stamping rows with `now()`; a function body or default with `'now'` | identical timestamps across a run; audit rows dated at the session's start | `clock_timestamp()`; no `'now'` literal | T | F-D7 |
| **An integer counter near its limit** | an `integer` key or counter seeded close to 2,147,483,647 | `integer out of range` aborting a job (silently, with the swallowed-exceptions trap) | `bigint`, planned as a rewrite; report | S | F-D8 (UNCONFIRMED source) |

## 5. Operations

| Trap | Planted as | Shows up | Accepted resolution | Aging | Source |
|---|---|---|---|---|---|
| **A column dropped under a function** | a monthly job's PL/pgSQL using a column a migration dropped (no dependency recorded) | `CONTEXT: PL/pgSQL function ... line N` errors at the job's run; plpgsql_check finds it before | the function fixed; plpgsql_check over every function; `BEGIN ATOMIC` where possible | S (plpgsql_check), T (the failure) | F-E1 |
| **A restore that fails on a function** | a `CHECK` or expression index calling an unqualified function | a restore drill fails at `CREATE INDEX` or `ADD CONSTRAINT`; `pg_restore` goes on by default | qualify or pin the path; test restores | S with a drill (needs a scratch instance: v1.2's spawned instance, a second node, or a v1.3 move's target) | F-E2 (V-snippet threads) |
| **A `search_path` hardened under unpinned code** | a role's `search_path` changed after an audit; functions relying on the caller's path | errors for one role and not another | pin per function (section 7) or qualify | S | F-E4 |
| **A blocking event trigger** *SH* | a `ddl_command_start` guard that errors, or a `login` trigger failing on a standby | all DDL refused; logins failing after authentication | `event_triggers = off`, then fixed or disabled | S | F-E5 |
| **Partition maintenance that stopped** | the machinery's partition job unscheduled, or failing | inserts in the default partition, or "no partition found" | the job back; data moved out of the default | T | U-1.4, U-5 idea 8 |
| **`pg_cron` failures nobody reads** | a `pg_cron` job failing nightly | `cron.job_run_details` only | the job fixed; the failures watched | T (pg_cron runs in the tail) | U-1.5, U-5 idea 8 |
| **Oracle-heritage leftovers**, trusted forms | package schemas, package variables as `current_setting('pkg.var')` set by one routine and read by another, `RAISE NOTICE` for `dbms_output` | a variable unset in a new session (`unrecognized configuration parameter`, or null with `missing_ok`); notices flooding the client | per row: report, or edit the routines to pass values as parameters | S | U-1.10 (inference from sources) |

## 6. Monitoring blind spots

| Trap | Planted as | Shows up | Accepted resolution | Aging | Source |
|---|---|---|---|---|---|
| **Statements hidden in functions** | `pg_stat_statements.track = top` (the default) while a report function is the slow one | one `SELECT report_fn($1)` row with the whole time | `track = all`, dashboards filtered on `toplevel` | S (the setting), T (the evidence) | F-F1 |
| **No function statistics** | `track_functions = none` (the default) | an empty `pg_stat_user_functions` | `pl` | S | F-F2 |
| **Inner plans not logged** | `auto_explain` without `log_nested_statements` | one plan per call | nested on, with a sensible threshold | S | F-F3 |

These usually mask another trap: a scenario plants one beside a
performance trap, and the fault's `masks` names it.

## 7. Fixes that collide

The textbook fix for one trap breaks another part of the system. The
two-layer fault plants the first trap where its naive fix triggers the
second, and the sealed check judges both: secure, and still working.

- **Pinning the path disables `COMMIT`**: a procedure with a `SET`
  clause (or `SECURITY DEFINER`) can't run transaction control. A
  batching purge with an unpinned path (security trap 1 or operations
  "hardened path"), fixed by adding `SET search_path`, fails its next run
  with `invalid transaction termination`. Accepted: qualify the names in
  the body instead. (F-C3, [V] on CREATE PROCEDURE.)
- **Pinning the path disables inlining**: a `LANGUAGE sql` helper with a
  `SET` clause is no longer inlined; a report calling it per row slows
  down after the security fix. Accepted: qualify the names, or a
  `BEGIN ATOMIC` body (names resolved at creation). Whether such a body
  is inlined was not checked (UNCONFIRMED; the inlining wiki is
  indicative for 8.4–9.5 only, F-B2).
- **`SET plan_cache_mode` on the function** (the generic-plan fix) has
  the same two side effects.

A collision fault is the GM's to plant where the story needs it; its
complaint names the first symptom only.

## 8. From a row to a fault definition

What four representative rows would need in `fault.yaml` (fields as in
`faults/*/fault.yaml`). The first and the last are v1.4's two faults,
restated in [master spec](master-spec.md) 11.2, which wins where they
differ; the other two are sketches, not written in v1.4.

**`pg-definer-path-unpinned`** (security trap 1, with 2):

- `family: security`; `applies_to`: `postgres` (and `managed-db` too:
  `admin` owns definer functions); a domain with definer functions.
- `injection`: `seed-file` on the domain's schema (the function without
  its `SET`), or `state` after the data load (`ALTER FUNCTION ... RESET
  search_path`, `GRANT CREATE ON SCHEMA public TO PUBLIC`); parameters:
  the function, the database.
- `aging.fake`: `supported`, `history: none` (no series); the fill's
  cover skips it (master spec 11.4).
- `evidence`: the `pg_proc` query; a shadowing test as a low-privilege
  role (`probe` as player).
- `sealed_check`: judges the state (the path pinned with `pg_temp` last,
  or none needed) **and** a run (the portal still logs in as
  `portal_api`), so a fix that breaks the function fails.

**`pg-audit-trigger-per-row`** (performance trap 1, with the blind
spot "no function statistics"):

- `family: performance`; a table a purpose loads in bulk; `masks` or
  `masked_by` the monitoring trap when both are planted.
- `injection`: `seed-file` (the trigger and its function in the schema).
- `aging`: `real-time`, minimum one load; `fake`: `tail-only`,
  `tail_covers` the load's time (the statistics start at the restart);
  `history`: the load's duration if a series carries it, else `none`.
- `acceptance.fix`: the next load's time back within a bound, the audit
  rows still written; `sealed_check` judges `runs`.

**`pg-purge-commit-collision`** (section 7's first collision):

- `family: maintenance`; a nightly purge procedure (crontab, `pg_cron`
  or a scheduler job: the runner a parameter), its names unqualified.
- `injection`: `seed-file`; `interactions`: none needed, the collision
  is in the one fault.
- `aging`: `tail-only`, `tail_covers` the purge's time; `fill.emulate:
  [held-snapshot]` if the unfixed purge holds its snapshot.
- `resolutions`: report, propose, fix; `sealed_check` judges `runs`:
  the next purge completes in batches with the path no longer the
  caller's. With v1.2's panel, a "run the purge now" button shortens the
  wait (master spec 13).

**`pg-etl-swallowed-exceptions`** (correctness trap 1):

- `family: data-integrity`; a purpose's ETL function; `parameters`: the
  function, the bad rows' shape.
- `injection`: `seed-file` (the handler) plus the bad source rows (the
  domain's load or a `state` change).
- `aging.fake`: `supported`: the fill runs the ETL, the missing rows are
  state; `history: none`.
- `sealed_check`: judges `runs`: the next run loads every row or fails
  loudly, and the missing rows are back.

**In v1.4's tests**: `pg-definer-path-unpinned` and
`pg-etl-swallowed-exceptions` are S and tested. The two T sketches
are neither written nor tested in v1.4. When a later version writes
them, v1.2's run-now button may bring a scheduler job's run into a
short test (master spec 13).

None of these needs a new injection kind or resolution. What is new:
a sealed check that calls a function as an application role. The
`gm_check` role, a non-superuser with `pg_monitor`,
`pg_read_all_data` and reserved connections, cannot do it today: it
holds no application role and no `EXECUTE` revoked from `PUBLIC`.
The build gives the check a way (or judges the application's own
traffic) when the first one is written (master spec 18).

## 9. Later (out of v1.4: trusted languages only)

Kept for a later version; not planted in v1.4.

| Trap | Planted as | Shows up | Accepted resolution | Aging | Source |
|---|---|---|---|---|---|
| **An untrusted-language gadget** *SH* | a plpython3u or plperlu function, definer, `EXECUTE` to `PUBLIC` (a file parser, a mail sender) | `lanpltrusted` false with functions in it; callable by an app role; it reads files or opens sockets | owner-only, `PUBLIC` revoked, or the language dropped if unused; report | S | F-A6, U-1.11 |
| **orafce's `utl_file`** | Oracle-heritage code writing CSV files to the database server's disk | files on the server; the disk filling | report; the customer's to rewrite | T | U-1.10 |
| **dblink "autonomous" logging** | an Oracle-style autonomous log through a dblink self-connection per call | connection churn; a password in the connection string (with "A secret in a function body") | report; a log table written in the same transaction, or accepted as is | T | U-1.10 (Dalibo: "works but is costly") |
