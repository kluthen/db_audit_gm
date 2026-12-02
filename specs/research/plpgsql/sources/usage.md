# Server-side code (PL/pgSQL and other PLs) in production PostgreSQL: how it is really used, observed, and constrained

Date checked: 2026-12-02. All URLs below were fetched or resolved on that date.
Version baseline: PostgreSQL 19.0, released 2026-11-19 (https://www.postgresql.org/docs/release/19.0/ ; https://www.postgresql.org/versions.json lists 19 as current, 14 reached EOL on 2026-11-12).
Doc links point to /docs/19/ unless noted. "UNCONFIRMED" marks anything not backed by a source I read.

---------------------------------------------------------------------------------------------------

## 0. What we know about prevalence (short)

- There is no good public survey figure for "how many shops keep business logic in PL/pgSQL". I found none in the Timescale/Tiger "State of PostgreSQL" reports (searched; no matching question surfaced). UNCONFIRMED that any such figure exists.
- Datadog "State of Postgres" (data May 1-16 2026): pg_cron is the most common non-bundled extension, in 17% of production instances, "supporting everything from administrative cleanup tasks to application business logic"; the rest of the top 10 is mostly operational (pgaudit, pg_repack, pg_partman, hypopg, pglogical, aws_commons, pgaadauth). About half of production instances run at least one non-bundled extension. https://www.datadoghq.com/state-of-postgres/
  -> Inference (not a source claim): in-database scheduled jobs calling SQL/functions, and pg_partman maintenance, are mainstream; plv8/plrust are niche.
- Anecdotal: pgsql-general thread "Are stored procedures/triggers common in your industry" (2022) - answers range from "everything in the DB" (finance/gov, Oracle heritage) to app-only logic. https://www.postgresql.org/message-id/1D9B083B-8C41-4BB1-9A30-5ED2799AE963%40gmail.com
- Real large codebases using triggers sparingly but deliberately: GitLab's "loose foreign keys" install a DELETE trigger on parent tables (e.g. `projects`) that records deleted PKs into a partitioned `loose_foreign_keys_deleted_records` table, cleaned asynchronously by a worker. https://docs.gitlab.com/development/database/loose_foreign_keys/ ; a known failure mode is the table growing unbounded when the worker falls behind: https://gitlab.com/gitlab-org/gitlab/-/work_items/600628

Realistic picture for the game's customer (inference, flagged as such): a mix of (a) triggers bolted on by app teams (updated_at, audit, counters), (b) a "reporting" or "etl" schema full of PL/pgSQL functions written by a DBA/BI person years ago, (c) procedures called by cron/pg_cron for purges and partition maintenance, (d) a few SECURITY DEFINER wrappers for monitoring/ops users, (e) possibly Oracle-migrated code (ora2pg/orafce idioms) if the company has that heritage.

---------------------------------------------------------------------------------------------------

## 1. Common usage patterns (with what the code looks like)

### 1.1 Triggers

**updated_at / "who touched it" stamping (BEFORE ROW).**
- Canonical doc example `emp_stamp()`: BEFORE INSERT OR UPDATE, sets `NEW.last_date := current_timestamp; NEW.last_user := current_user;` and validates fields (raises on NULL/negative salary) - i.e. stamping + validation in one trigger. https://www.postgresql.org/docs/19/plpgsql-trigger.html (Example 41.3)
- Shipped C alternative: contrib-spi `moddatetime` ("Functions for Tracking Last Modification Time"). https://www.postgresql.org/docs/19/contrib-spi.html ; RDS lists contrib-spi modules (e.g. autoinc) as supported: https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-extensions.md
- PG18 made generated columns VIRTUAL by default (compute on read) - removes some trigger-maintained derived columns, but not updated_at (needs a trigger). https://www.postgresql.org/docs/release/18.0/

**Audit / history tables (AFTER ROW or AFTER STATEMENT with transition tables).**
- Doc Example 41.4 `process_emp_audit()`: `INSERT INTO emp_audit SELECT 'U', now(), current_user, NEW.*;` per row; Example 41.7 does the same with transition tables (`REFERENCING NEW TABLE ... FOR EACH STATEMENT`) - set-based, much cheaper for bulk DML. https://www.postgresql.org/docs/19/plpgsql-trigger.html
- Community generic audit trigger (2ndQuadrant/ringerc) "audit trigger 91plus": `audit.logged_actions`, rows stored as hstore with only changed fields on UPDATE, enabled by `SELECT audit.audit_table('t')`; warns the log is only trustworthy if the app role cannot write to the audit schema and is not owner/superuser. https://wiki.postgresql.org/wiki/Audit_trigger_91plus
- Supabase "Postgres Auditing in 150 lines of SQL": `audit.record_version` table, jsonb old/new records, `audit.insert_update_delete_trigger()`, a SECURITY DEFINER helper `audit.primary_key_columns()`. https://supabase.com/blog/postgres-audit ; pganalyze comparison of pgaudit vs supa_audit: https://pganalyze.com/blog/5mins-postgres-auditing-pgaudit-supabase-supa-audit
- EDB tutorial on audit triggers: https://www.enterprisedb.com/postgres-tutorials/working-postgres-audit-triggers
- Typical audit findings for the game (inference): audit table without index or partitioning growing forever; audit trigger capturing `current_user` that is always the pooled app role; per-row trigger on a bulk-loaded ETL table; audit writable by the app role.

**Denormalised counters / summary tables.**
- Doc Example 41.6 "A PL/pgSQL Trigger Function for Maintaining a Summary Table" (sales by time). https://www.postgresql.org/docs/19/plpgsql-trigger.html
- Typical problem (well-known, no single source cited - inference): `UPDATE parent SET child_count = child_count + 1` in a row trigger serialises concurrent inserts on hot parent rows (row lock contention, dead tuples/HOT churn on the parent).

**Cache invalidation / event fan-out via NOTIFY.**
- `pg_notify(channel, payload)` callable from trigger functions; documented on NOTIFY page. https://www.postgresql.org/docs/19/sql-notify.html
- Pattern: AFTER INSERT/UPDATE trigger calls `pg_notify('orders_changed', NEW.id::text)`; a listener invalidates cache. (Pattern is well known; illustrative.)

**Soft delete, validation, cross-table integrity.** Common app pattern (BEFORE DELETE trigger converting delete to `UPDATE ... SET deleted_at = now()` and `RETURN NULL`). No specific authoritative source read - pattern is standard but UNCONFIRMED by a cited article here.

**Async-cascade triggers** (GitLab LFK, above): statement-level AFTER DELETE trigger writing to a queue table.

### 1.2 Business logic / API in the database

- PostgREST exposes functions at `/rpc/<function>`; POST by default, and "If the function doesn't modify the database, it will also run under the GET method". Pinned: https://github.com/PostgREST/postgrest/blob/03035347ea72e32ae6ce44ca80765c16ca91631d/docs/references/api/functions.rst (tag v16.6, latest GitHub release on the check date). Docs site: https://docs.postgrest.org/en/stable/references/api/functions.html
- Supabase: "These functions live inside your database, and you can call them from your app with rpc()". https://supabase.com/docs/guides/database/functions
- Supabase guidance (current): prefer `security invoker`; for `security definer` you must `set search_path = ''` and schema-qualify everything; a definer function owned by `postgres` bypasses RLS and is callable by any role including `anon` by default. Same page. https://supabase.com/docs/guides/database/functions
- RLS helper functions: Supabase policies use `auth.uid()`/`auth.jwt()`; wrap calls as `(select auth.uid())` so the planner runs an initPlan once per statement instead of per row; use SECURITY DEFINER helper functions when the policy needs to read another table. https://supabase.com/docs/guides/database/postgres/row-level-security ; core RLS docs: https://www.postgresql.org/docs/19/ddl-rowsecurity.html

### 1.3 Procedures with transaction control (batch purge/archiving)

- `COMMIT`/`ROLLBACK` allowed in procedures invoked by CALL and in DO blocks, only if every frame up the stack is CALL/DO (CALL -> SELECT f() -> CALL cannot commit). No savepoints in PL/pgSQL; a block with an EXCEPTION clause is a subtransaction, so you cannot COMMIT inside it. A cursor loop is converted to a holdable cursor at first COMMIT (fully materialised; its locks are released). Not allowed in loops driven by non-read-only commands (e.g. UPDATE ... RETURNING). https://www.postgresql.org/docs/19/plpgsql-transactions.html
- Typical shape (illustrative):
  ```sql
  CREATE PROCEDURE ops.purge_old_events(p_keep interval, p_batch int DEFAULT 10000)
  LANGUAGE plpgsql AS $$
  DECLARE n bigint;
  BEGIN
    LOOP
      DELETE FROM app.events
       WHERE ctid = ANY (ARRAY(SELECT ctid FROM app.events
                               WHERE created_at < now() - p_keep LIMIT p_batch));
      GET DIAGNOSTICS n = ROW_COUNT;
      EXIT WHEN n = 0;
      COMMIT;
    END LOOP;
  END $$;
  -- cron:  psql -c "CALL ops.purge_old_events('90 days')"
  ```
- Mailing-list confirmation that shops do this (loop delete + commit, monthly archive): https://www.postgresql.org/message-id/CANzqJaBcHnScWQjsVLoNg3OiQqWh3RcNEyNxwFV65Ps6PErQNw%40mail.gmail.com
- Classic traps for the game (inference based on the doc rules above): someone wraps the loop in `BEGIN ... EXCEPTION WHEN others` -> "invalid transaction termination"; someone calls it via `SELECT` from a function, or from a client that wraps in an explicit transaction (e.g. psql with `-1`, or a driver in non-autocommit mode) -> COMMIT fails; a FUNCTION version without COMMIT runs as one huge transaction (bloat, replication lag, long xmin horizon).

### 1.4 Partition maintenance

- pg_partman (v5.5.1, 2026-11-17) is overwhelmingly PL/pgSQL (GitHub language stats: ~10 MB PLpgSQL vs ~21 KB C/Python). Declarative partitioning only since 5.0.1; trigger-based methods deprecated. Optional background worker (BGW) or external scheduler. https://github.com/pgpartman/pg_partman/blob/e0a6c384a6c77846d2560f9251089339c9637814/README.md
- `run_maintenance_proc(p_wait, p_analyze, p_jobmon)` commits after each partition set; BGW "is basically just a scheduler that runs run_maintenance_proc()"; `partition_data_proc` moves data out of the default partition in commit batches. https://github.com/pgpartman/pg_partman/blob/e0a6c384a6c77846d2560f9251089339c9637814/doc/pg_partman.md
- Cloud SQL ships pg_partman without the BGW; it tells you to call the maintenance procedure from pg_cron or Cloud Scheduler. https://cloud.google.com/sql/docs/postgres/extensions
- Hand-rolled equivalent (common in older shops; illustrative): a PL/pgSQL function building `CREATE TABLE ... PARTITION OF ... FOR VALUES FROM (...) TO (...)` with `format('%I', ...)` and `EXECUTE`, run nightly from cron; failure mode = job silently stops, inserts land in DEFAULT partition or fail "no partition of relation found" (cf. GitLab issue of that exact kind on their LFK partitioned table: https://gitlab.com/gitlab-org/gitlab-foss/-/issues/79923).

### 1.5 Scheduled jobs calling functions

- pg_cron (v1.6.8, 2026-09-08): `cron.schedule('job', '*/5 * * * *', 'CALL process_updates()')` - README shows calling stored procedures; runs from one database (`cron.database_name`, default `postgres`), `cron.schedule_in_database` for others; history in `cron.job_run_details` (`cron.log_run` on by default); jobs visible only to their owner via an RLS policy unless superuser/bypassrls. https://github.com/citusdata/pg_cron/blob/5cedfa472ccc83567aa23ec645925ed8489a7797/README.md
- Classic OS cron + psql (`psql -X -v ON_ERROR_STOP=1 -c 'CALL ...'`) remains the alternative on self-managed Debian. (Common practice; no single source cited.)
- Available as Debian PGDG packages for PG19: `postgresql-19-cron` 1.6.8, `postgresql-19-partman` 5.5.1, `postgresql-19-plpgsql-check` 2.11.1, `postgresql-19-plprofiler`, `postgresql-19-orafce`, `postgresql-19-pgaudit`, `postgresql-19-pldebugger`, `postgresql-19-pllua`, `postgresql-19-plr`, `postgresql-19-plsh`, and `postgresql-plperl-19`, `postgresql-plpython3-19`, `postgresql-pltcl-19`. No plv8 or plrust package in PGDG. https://apt.postgresql.org/pub/repos/apt/dists/trixie-pgdg/main/binary-amd64/Packages.gz

### 1.6 ETL / upsert functions and report functions

- PL/pgSQL `RETURN QUERY` can run the query in parallel since PG14. https://www.postgresql.org/docs/release/14.0/
- Report functions `RETURNS TABLE(...)`/`SETOF` are standard (docs: https://www.postgresql.org/docs/19/xfunc-sql.html , plpgsql RETURN NEXT/RETURN QUERY in https://www.postgresql.org/docs/19/plpgsql-control-structures.html ). Performance traps (inference, widely known): PL/pgSQL set-returning functions materialise the whole result before returning; they are opaque to the planner (default ROWS 1000 estimate), and SQL functions marked wrongly VOLATILE cannot be inlined. `track_functions` docs note inlined SQL functions are never tracked (see 2.1).
- PG18 improved SQL-language function plan caching. https://www.postgresql.org/docs/release/18.0/
- PG19 optimised the PL/pgSQL idiom `SELECT simple-expression INTO var`. https://www.postgresql.org/docs/release/19.0/
- ETL upserts: `INSERT ... ON CONFLICT` or `MERGE` (PG15) inside functions; row-by-row loops instead of set-based SQL are the classic "slow ETL function" finding (inference).

### 1.7 SECURITY DEFINER wrappers for narrow privileges

- Doc-mandated safe form: `SECURITY DEFINER SET search_path = admin, pg_temp` (pg_temp last), and `REVOKE ALL ON FUNCTION ... FROM PUBLIC` because EXECUTE is granted to PUBLIC by default. https://www.postgresql.org/docs/19/sql-createfunction.html (section "Writing SECURITY DEFINER Functions Safely")
- Cybertec (Laurenz Albe), "Abusing SECURITY DEFINER functions" (2019, updated 2023): shows exploiting a definer function with no fixed search_path; setting search_path on the role does not protect, only on the function. https://www.cybertec-postgresql.com/en/abusing-security-definer-functions/ (page is behind a bot check; content confirmed via search excerpts only)
- Background: CVE-2007-2138 (definer + search_path) https://www.postgresql.org/support/security/CVE-2007-2138/ ; CVE-2018-1058 and the wiki guide "Protect Your Search Path" https://www.postgresql.org/support/security/CVE-2018-1058/ , https://wiki.postgresql.org/wiki/A_Guide_to_CVE-2018-1058:_Protect_Your_Search_Path
- Typical uses: letting a monitoring role read something it otherwise couldn't, letting an app role kill its own sessions or refresh a materialized view, `check_password`-style lookups. Since PG17 some of these are better done with the MAINTAIN privilege / `pg_maintain` role (VACUUM, ANALYZE, REINDEX, REFRESH MATERIALIZED VIEW, ...). https://www.postgresql.org/docs/release/17.0/

### 1.8 Event triggers (DDL audit, guard rails)

- Events: `ddl_command_start`, `ddl_command_end`, `sql_drop`, `table_rewrite`, and since PG17 `login`; function returns `event_trigger`; `pg_event_trigger_ddl_commands()` inside ddl_command_end; failure of a ddl_command_end trigger rolls back the DDL. https://www.postgresql.org/docs/19/sql-createeventtrigger.html , https://www.postgresql.org/docs/19/event-trigger-definition.html , https://www.postgresql.org/docs/19/functions-event-triggers.html
- PG17: login event triggers, event triggers on REINDEX, and GUC `event_triggers` to disable them for debugging; event triggers are also disabled in single-user mode. https://www.postgresql.org/docs/release/17.0/ ; https://www.postgresql.org/docs/19/sql-createeventtrigger.html
- PG19: event triggers can now be written in PL/Python. https://www.postgresql.org/docs/release/19.0/
- Typical usage: DDL audit table (`audit.ddl_history`) fed from ddl_command_end + sql_drop; "block DROP TABLE in prod" guard. A buggy login trigger can lock everyone out (hence the GUC) - good game material.

### 1.9 Dynamic SQL generators

- `EXECUTE format('... %I ... %L', ...)` builders for partitions, pivot reports, maintenance loops. plpgsql_check can "check EXECUTE statements against SQL injection vulnerability" and has a documented "Dynamic SQL" limits section (it cannot statically check dynamic SQL). https://github.com/okbob/plpgsql_check/blob/08fe12edb7a2ea4de15a43722729948414fce136/README.md
- Typical finding (inference): `EXECUTE 'SELECT ... WHERE name = ''' || p_name || ''''` in a SECURITY DEFINER function = SQL injection with owner privileges.

### 1.10 Code migrated from Oracle (ora2pg, orafce)

- ora2pg (darold/ora2pg, latest release v25.0, repo active Nov 2026), README pinned: https://github.com/darold/ora2pg/blob/1083e95cde304a5cc79a3397053c0dd04e48b62d/README
  - `PACKAGE_AS_SCHEMA`: default is "to use a schema to emulate packages"; if disabled, `pkg.fn()` becomes `pkg_fn()`.
  - Package global variables become custom GUCs: `PERFORM set_config('pkgname.varname', value, false);` and reads become `current_setting('pkgname.varname')::type`.
  - `AUTONOMOUS_TRANSACTION`: translated into wrapper functions using dblink or pg_background.
  - `USE_ORAFCE`: keep calls to orafce functions instead of rewriting `add_months`, `to_char`, etc.
  - Docs site: https://ora2pg.darold.net/docs/configuration/plsql-conversion
- orafce (VERSION_4_17_3, 2026-11-30), pinned README: https://github.com/orafce/orafce/blob/c03eefe5fcfe59c4a5b564676be3ffb33e191e5d/README.asciidoc
  - Emulates `dbms_output`, `utl_file` (read/write any server-accessible file, max 10 open per session), `dbms_sql`, `dbms_pipe`, `dbms_alert`, `dbms_random`, `dbms_utility`, `dbms_assert`, `PLVdate/PLVstr/...`, table `dual`, `oracle.date`; requires `search_path` like `oracle, pg_catalog, "$user", public`; `oracle.decode/greatest/least` must be schema-qualified.
- Dalibo's guide: autonomous transactions via dblink "works but is costly" (new connection per call). https://dalibo.github.io/from-oracle-to-postgresql/pl-sql-specificities
- Older PG docs porting chapter: https://www.postgresql.org/docs/19/plpgsql-porting.html
- What that code looks like in practice (inference from the above): schemas named after packages (`billing_pkg.calc_invoice()`), `current_setting('pkg.var')` everywhere, `RAISE NOTICE` replacing `dbms_output.put_line`, dblink self-connections for logging ("autonomous" audit/log), `utl_file` writing CSVs to the DB server's disk, oracle-first `search_path`, `NUMBER`->`numeric` everywhere, cursor loops (row-by-row). Each of these is an audit finding (perf, security, search_path fragility).

### 1.11 Other languages in practice

- plpython3u: untrusted only ("A trusted variant plpython might become available in the future"); used for HTTP calls, ML scoring, file parsing on self-managed servers. https://www.postgresql.org/docs/19/plpython.html ; plpython2u/plpythonu removed in PG15. https://www.postgresql.org/docs/release/15.0/
- plperl (trusted) / plperlu (untrusted): docs warn trusted PL/Perl relies on Perl's Opcode module which Perl documents as not effective for this use case, and suggest `REVOKE USAGE ON LANGUAGE plperl FROM PUBLIC` if that uncertainty is unacceptable; plperlu can do anything the DB OS user can (e.g. send mail). https://www.postgresql.org/docs/19/plperl-trusted.html . Typical legacy use: regex-heavy text cleaning, sending mail from triggers (inference).
- plv8 (JavaScript): v3.2.5 tagged 2026-09; not packaged in PGDG; Heroku dropped it ("PLV8 package maintenance was discontinued for PG11+ for Debian/Ubuntu") https://devcenter.heroku.com/articles/heroku-postgres-extensions-postgis-full-text-search ; Supabase: deprecated on Postgres 17 projects, must be dropped before upgrading https://supabase.com/docs/guides/database/extensions/plv8 . Still on RDS and Cloud SQL (section 3).
- PL/Rust: trusted on x86_64/aarch64 Linux with proper setup; last release v1.2.8 (2024-03-07); https://github.com/tcdi/plrust/blob/bd76906a43c05a2afdb7839263431a066f5b42fb/README.md . RDS: available up to PG17, "Starting with PostgreSQL 18, Amazon RDS for PostgreSQL no longer supports the plrust extension". https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/PostgreSQL.Concepts.General.Using.PL_Rust.html
  -> For a PG19-on-Debian customer, plv8 and plrust are not realistic; plpython3u and plperl(u) are.

---------------------------------------------------------------------------------------------------

## 2. How DBAs observe and audit server-side code

### 2.1 Function-level stats: track_functions / pg_stat_user_functions
- `track_functions` = none (default) | pl | all; superuser or SET privilege to change; "SQL-language functions that are simple enough to be inlined ... will not be tracked". https://www.postgresql.org/docs/19/runtime-config-statistics.html
- `pg_stat_user_functions`: funcid, schemaname, funcname, calls, total_time (incl. callees), self_time (excl. callees), and `stats_reset` (column added in PG19). `pg_stat_xact_user_functions` = current transaction only. https://www.postgresql.org/docs/19/monitoring-stats.html ; PG19 note: https://www.postgresql.org/docs/release/19.0/
- Trigger functions are tracked like other functions (they are functions) - this is how a DBA finds an expensive audit trigger: high `self_time` for `process_emp_audit`. (Inference from the definition; not separately documented.)

### 2.2 Statements inside functions: pg_stat_statements
- `pg_stat_statements.track` = top (default) | all | none; `all` also tracks nested statements "such as statements invoked within functions"; superuser only. `track_utility` default on. https://www.postgresql.org/docs/19/pgstatstatements.html
- `toplevel` column (PG14+) separates the same query run at top level vs nested. https://www.postgresql.org/docs/release/14.0/
- PG17: CALL parameters replaced by placeholders (so `CALL purge(...)` aggregates). PG19: generic vs custom plan counts added - relevant because PL/pgSQL statements are prepared plans that may switch to generic plans; FETCH sizes normalised. https://www.postgresql.org/docs/release/17.0/ ; https://www.postgresql.org/docs/release/19.0/
- With track=top, a slow report shows only as `SELECT reporting.monthly_sales($1)`; with track=all the inner query appears with toplevel=false. pganalyze series on what pg_stat_statements does/doesn't track: https://pganalyze.com/blog/postgres-in-production-pg-stat-statements-deep-dive-part-2
- UNCONFIRMED/open: a July 2026 pgsql-performance thread reports function-internal queries not appearing even with track=all (found via search; resolution not read).

### 2.3 Plans inside functions: auto_explain
- `auto_explain.log_nested_statements` (off by default, superuser only): "statements executed inside a function" are considered for logging. https://www.postgresql.org/docs/19/auto-explain.html
- PG16: `log_parameter_max_length` (log bind values); PG19: `auto_explain.log_io` and `auto_explain.log_extension_options`. https://www.postgresql.org/docs/release/16.0/ ; https://www.postgresql.org/docs/release/19.0/

### 2.4 plpgsql_check (linter, profiler, tracer)
- Pinned README (HEAD 08fe12e, supports "PostgreSQL 14 - 20"): https://github.com/okbob/plpgsql_check/blob/08fe12edb7a2ea4de15a43722729948414fce136/README.md
  - Lint: `plpgsql_check_function('f()')` / `plpgsql_check_function_tb(...)`, checks referenced columns/types, unused vars, missing RETURN, hidden casts that defeat indexes, EXECUTE injection; mass check over pg_proc and pg_trigger (README has the query); trigger functions need the relation (`plpgsql_check_function('trgfn()', 'table')`).
  - Profiler: shared stats need `shared_preload_libraries = 'plpgsql_check'`; `SELECT plpgsql_check_profiler(true)`; results via `plpgsql_profiler_function_tb(...)`, `plpgsql_profiler_function_statements_tb(...)`, `plpgsql_profiler_functions_all()`; `plpgsql_check.max_stats_size` default 20 MB.
  - Tracer: NOTICEs on function/statement start/end with argument values (`plpgsql_check.enable_tracer`, `plpgsql_check.tracer`) - has an "Attention - SECURITY" section (it can leak argument values).
- PG19 Debian package: `postgresql-19-plpgsql-check` 2.11.1 in PGDG (see 1.5). Supabase and Azure offer it; RDS does not list it (section 3). Secondary write-ups: Percona https://www.percona.com/blog/using-plpgsql_check-to-find-compilation-errors-and-profile-functions/ ; AWS https://aws.amazon.com/blogs/database/identify-postgresql-semantic-issues-with-the-plpgsql_check-extension/
- Built-in alternative: `plpgsql.extra_warnings` / `plpgsql.extra_errors` (shadowed_variables, strict_multi_assignment, too_many_rows), recommended "all" in dev/test. https://www.postgresql.org/docs/19/plpgsql-development-tips.html

### 2.5 plprofiler
- PL/pgSQL profiler extension + Python CLI producing reports/flame graphs; can be enabled per-user via ALTER USER; last release REL4_2_5 (2024-08-15), still packaged for PG19 in PGDG; RDS lists it up to PG18 but N/A on the PG19 preview. https://github.com/bigsql/plprofiler/blob/92c4d4af1823b4e56740dd2c07d68f53c4188de4/README.md ; RDS table: https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-extensions.md

### 2.6 Catalog inspection (all column names verified on PG19 docs)
- pg_proc: `proowner, prolang, prokind ('f','p','a','w'), prosecdef, proleakproof, prosrc, prosqlbody, proconfig` https://www.postgresql.org/docs/19/catalog-pg-proc.html
- pg_language: `lanowner, lanpltrusted` https://www.postgresql.org/docs/19/catalog-pg-language.html
- pg_trigger: `tgfoid, tgenabled, tgisinternal` https://www.postgresql.org/docs/19/catalog-pg-trigger.html
- pg_event_trigger: `evtevent, evtfoid, evtenabled` https://www.postgresql.org/docs/19/catalog-pg-event-trigger.html
- `pg_get_functiondef(oid)` https://www.postgresql.org/docs/19/functions-info.html ; psql `\df[anptwSx+]`, `\sf[+]`, `\dy` (event triggers) https://www.postgresql.org/docs/19/app-psql.html ; PG16 note: function bodies "more easily viewed with \sf" (\df+ no longer shows source). https://www.postgresql.org/docs/release/16.0/

Audit queries a player would write (my own, built on the verified columns above; not copied from a source):
```sql
-- SECURITY DEFINER functions, owner, and whether search_path is pinned
SELECT p.oid::regprocedure, r.rolname AS owner, l.lanname,
       p.proconfig, has_function_privilege('public', p.oid, 'EXECUTE') AS public_exec
FROM pg_proc p JOIN pg_roles r ON r.oid = p.proowner JOIN pg_language l ON l.oid = p.prolang
JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE p.prosecdef AND n.nspname NOT IN ('pg_catalog','information_schema')
ORDER BY (p.proconfig IS NULL) DESC;

-- Untrusted languages and functions written in them
SELECT l.lanname, l.lanpltrusted, pg_get_userbyid(l.lanowner), count(p.oid)
FROM pg_language l LEFT JOIN pg_proc p ON p.prolang = l.oid GROUP BY 1,2,3;

-- User triggers, enabled state, function
SELECT tgrelid::regclass, tgname, tgenabled, tgfoid::regprocedure
FROM pg_trigger WHERE NOT tgisinternal ORDER BY 1;

-- Event triggers
SELECT evtname, evtevent, evtenabled, evtfoid::regprocedure FROM pg_event_trigger;

-- Hot functions
SELECT schemaname, funcname, calls, round(total_time) total_ms, round(self_time) self_ms,
       round((self_time/nullif(calls,0))::numeric,3) ms_per_call
FROM pg_stat_user_functions ORDER BY self_time DESC LIMIT 20;
```

---------------------------------------------------------------------------------------------------

## 3. Managed providers: which languages (checked 2026-12-02)

| Provider | PL languages offered | Notes / source |
|---|---|---|
| Amazon RDS for PostgreSQL | plpgsql, plperl (+ bool/hstore/jsonb_plperl transforms), pltcl, plv8 (3.2.5 on the 19 preview, 3.2.4 on 18), plrust only through PG17; no PL/Python; plprofiler through 18 (N/A on the 19 preview); no plpgsql_check listed; pg_tle (Trusted Language Extensions); orafce, pg_cron, pg_partman | https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-extensions.md ; `SHOW rds.extensions;` ; PL/Rust dropped from PG18: https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/PostgreSQL.Concepts.General.Using.PL_Rust.html ; pg_tle: https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/PostgreSQL_trusted_language_extension.html |
| Google Cloud SQL | "Language extensions": plpgsql, plv8 (3.2.2, V8 11.5); also plpgsql_check, PL/Proxy, orafce, pg_cron (flag `cloudsql.enable_pg_cron`), pg_partman without BGW | https://cloud.google.com/sql/docs/postgres/extensions . No plperl/plpython on that page. |
| Azure Database for PostgreSQL (flexible) | plpgsql, plpgsql_check (2.9.x), plv8 ("a trusted procedural language"); orafce, pg_cron, pg_partman; extensions must be allow-listed in `azure.extensions`; plperl/plpython not listed | https://learn.microsoft.com/en-us/azure/postgresql/extensions/concepts-extensions-by-engine (page dated 2026-11-20; per-engine-version tabs not individually verified), allow-listing: https://learn.microsoft.com/azure/postgresql/extensions/how-to-allow-extensions |
| Supabase | plpgsql; plpgsql_check; plv8 deprecated on Postgres 17 projects | https://supabase.com/docs/guides/database/extensions/plv8 ; https://supabase.com/docs/guides/database/extensions/plpgsql_check |
| Heroku Postgres | plpgsql; PLV8 withdrawn | https://devcenter.heroku.com/articles/heroku-postgres-extensions-postgis-full-text-search |

Rule of thumb (confirmed by the docs above): managed services offer only trusted languages to customers (no plpython3u, no plperlu, no untrusted C); self-managed Debian (the game's case) can install any of them, so untrusted-language functions owned by superusers are a realistic self-hosted audit finding.

---------------------------------------------------------------------------------------------------

## 4. What changed in PG14-19 for procedural code (from the official release notes)

PG14 (https://www.postgresql.org/docs/release/14.0/)
- SQL-standard function bodies (`BEGIN ATOMIC ... END` / `RETURN expr`) for LANGUAGE SQL functions and procedures: parsed at CREATE time, stored as a parse tree (`pg_proc.prosqlbody`), dependency-tracked (DROP ... CASCADE works), "can have security benefits" (names resolved at creation, not at call time). CREATE FUNCTION page: https://www.postgresql.org/docs/19/sql-createfunction.html
- Procedures can have OUT parameters.
- PL/pgSQL: improved expression/assignment parsing; RETURN QUERY can use parallelism; faster repeated CALLs in procedures.
- pg_stat_statements: query-id computation moved into core (compute_query_id), top vs nested tracked separately (`toplevel`), utility row counts, `pg_stat_statements_info`.

PG15 (https://www.postgresql.org/docs/release/15.0/)
- Removed plpython2u and plpythonu (only plpython3u remains).
- PUBLIC no longer has CREATE on schema public in new databases; public schema owned by pg_database_owner - the CVE-2018-1058 secure pattern becomes the default. Matters for SECURITY DEFINER and search_path hijack scenarios (upgraded clusters keep the old grant unless revoked).
- PL/pgSQL: CONSTANT markings enforced correctly.
- Views can run with the caller's privileges (security_invoker option).
- MERGE command.

PG16 (https://www.postgresql.org/docs/release/16.0/)
- Incompatibility: assignment rules for PL/pgSQL bound cursor variables changed (portal name assigned at OPEN).
- PL/pgSQL can get the current function's OID (`GET DIAGNOSTICS ... PG_ROUTINE_OID`).
- psql: function bodies viewed with \sf (removed from \df+ output).
- auto_explain can log bind parameters.

PG17 (https://www.postgresql.org/docs/release/17.0/)
- Incompatibility: "Change functions to use a safe search_path during maintenance operations" - ANALYZE, CLUSTER, CREATE INDEX, CREATE/REFRESH MATERIALIZED VIEW, REINDEX, VACUUM run functions with a safe search_path; functions used by expression indexes and materialized views that reference non-default schemas "must specify a search path during function creation". (Game hook: an unqualified-name function in an index expression or MV breaks after upgrade, e.g. on REFRESH or REINDEX.)
- MAINTAIN privilege and pg_maintain role (replaces many SECURITY DEFINER "let ops run VACUUM/REFRESH" wrappers).
- Event triggers: login event, REINDEX support, `event_triggers` GUC to disable.
- PL/pgSQL: %TYPE/%ROWTYPE arrays (`tbl.col%TYPE[]`), %TYPE of composite columns.
- pg_stat_statements: CALL parameters placeholdered; `stats_since`, `minmax_stats_since`.

PG18 (https://www.postgresql.org/docs/release/18.0/ ; released 2025-09-25)
- AFTER triggers now run as the role active when the event was queued, not at execution (e.g. COMMIT) time - matters for audit triggers using current_user with SET ROLE.
- PL/pgSQL: `=>` named cursor arguments.
- PL/Python "Limited API" support.
- SQL-language function plan caching improved.
- OLD/NEW in RETURNING; virtual generated columns default; temporal PK/UNIQUE/FK (WITHOUT OVERLAPS/PERIOD) - each removes some reasons for triggers.
- MD5 password auth deprecated.
- pg_stat_statements: CREATE TABLE AS/DECLARE tracked, SET values parameterised, parallel columns.

PG19 (https://www.postgresql.org/docs/release/19.0/ ; released 2026-11-19)
- Event triggers can be written in PL/Python.
- PL/pgSQL `SELECT simple-expression INTO var` optimised.
- `pg_stat_user_functions.stats_reset` column.
- pg_stat_statements: generic/custom plan counts; FETCH sizes as constants.
- auto_explain: `log_io`, `log_extension_options`.
- Compatibility items not specific to PLs but relevant to old code: `standard_conforming_strings` forced on server-side (old dumps relying on off will not load; legacy PL code using backslash escapes in plain '...' literals - inference: would now behave differently), RADIUS removed, MD5 warnings.
- I found no PG19 release-note item about SECURITY DEFINER or search_path changes for functions, and no removal of a PL. (Checked by grepping the full 19.0 notes for plpgsql/PL/Python/PL/Perl/procedure/search_path/SECURITY DEFINER.)

---------------------------------------------------------------------------------------------------

## 5. Ideas the evidence supports for the game (my synthesis, not sourced claims)

1. Audit trigger per row on a bulk ETL table -> high self_time in pg_stat_user_functions (needs track_functions=pl, often left at none -> finding), fix with transition-table statement trigger.
2. SECURITY DEFINER function without `SET search_path`, EXECUTE to PUBLIC, owned by postgres, + public schema still CREATE-able from an upgraded pre-15 cluster -> privilege escalation finding.
3. Purge "procedure" written as a function (no COMMIT) or wrapped in EXCEPTION block, run by cron nightly -> long transaction, bloat, replication lag.
4. Expression index / MV using an unqualified helper function -> REFRESH/REINDEX failures after the 17+ safe-search_path change.
5. Reporting function with row-by-row loop + dynamic SQL concatenation (injection) -> plpgsql_check findings; pg_stat_statements with track=top hides the inner query.
6. plpython3u function (superuser-owned) calling an external HTTP endpoint from a trigger -> latency + security (untrusted language) finding.
7. Oracle-migrated "billing_pkg" schema with current_setting() package variables, dblink "autonomous" logging, orafce utl_file writing to server disk.
8. pg_cron job failures visible only in cron.job_run_details; pg_partman maintenance not scheduled -> DEFAULT partition growth.
9. Login event trigger (PG17+) that errors -> lockout; fix needs event_triggers=off.

