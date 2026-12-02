# Known failure points of PL/pgSQL and server-side procedural code in PostgreSQL

Date checked: 2026-12-02. Target: PostgreSQL 19 on Debian.
Version anchor: the "current" docs at postgresql.org/docs/current are the PostgreSQL 19.0
documentation. PG 19.0 was released 2026-11-19 (https://www.postgresql.org/docs/release/19.0/).
All doc quotes below were read from those current (19) pages on 2026-12-02 unless marked otherwise.

Confidence markers:
- [V] = verified against the cited source on 2026-12-02.
- [V-snippet] = source located and its content confirmed only via search-result summary or a
  secondary summary, not read in full.
- [UNCONFIRMED] = from general knowledge; no source was read today. Check before relying on it.

Each entry: WHAT / SYMPTOMS & EVIDENCE (views, logs, metrics) / PROOF (how a DBA proves it) /
FIX / SOURCES. A "Game note" line suggests how it can be planted.

---------------------------------------------------------------------------------------------
## A. Security
---------------------------------------------------------------------------------------------

### A1. SECURITY DEFINER function without a pinned search_path (CVE-2007-2138 / CVE-2018-1058 class)
- WHAT: A SECURITY DEFINER function runs with its owner's privileges. If it doesn't set
  search_path, the caller controls name resolution: they can shadow a table, function or
  operator the function uses unqualified (e.g. a temp table `pwds`, or a `public.lower(varchar)`
  that outranks pg_catalog.lower for varchar input). The pg_temp schema is searched first by
  default and is writable by anyone.
- SYMPTOMS: usually none until it's exploited. Evidence is static: `pg_proc.prosecdef = true`
  and `proconfig` has no `search_path=` entry; the body references unqualified objects. If it is
  exploited: unexpected role grants (pg_auth_members), new objects owned by a privileged role,
  objects in pg_temp_N or public shadowing catalog names.
- PROOF:
  `SELECT p.oid::regprocedure, pg_get_userbyid(p.proowner), p.proconfig
     FROM pg_proc p WHERE p.prosecdef AND NOT EXISTS
     (SELECT 1 FROM unnest(coalesce(p.proconfig,'{}')) c WHERE c LIKE 'search_path=%');`
  Then show exploitability as a low-privilege role: create a temp object with the shadowed name
  and call the function.
- FIX: `ALTER FUNCTION ... SET search_path = <trusted_schema>, pg_temp` (pg_temp LAST), or an
  empty search_path with every reference schema-qualified. Revoke EXECUTE from PUBLIC (A5).
- SOURCES:
  - CREATE FUNCTION, "Writing SECURITY DEFINER Functions Safely" [V]: "search_path should be set
    to exclude any schemas writable by untrusted users ... Particularly important in this regard
    is the temporary-table schema, which is searched first by default, and is normally writable
    by anyone ... write pg_temp as the last entry in search_path."
    https://www.postgresql.org/docs/current/sql-createfunction.html#SQL-CREATEFUNCTION-SECURITY
  - CVE-2007-2138, the original insecure search_path with SECURITY DEFINER [V-snippet]:
    https://www.postgresql.org/support/security/CVE-2007-2138
  - CVE-2018-1058, the "trojan horse" via the public schema and search_path; fixed by docs and
    mitigation guidance, not code [V]:
    https://wiki.postgresql.org/wiki/A_Guide_to_CVE-2018-1058:_Protect_Your_Search_Path
  - CVE-2019-10208: a TYPE created in pg_temp (via CREATE DOMAIN) runs arbitrary SQL during
    SECURITY DEFINER execution; "similar to CVE-2007-2138"; fixed in 11.5/10.10/9.6.15/... [V-snippet]:
    https://www.postgresql.org/support/security/CVE-2019-10208
  - CVE-2023-2454: CREATE SCHEMA ... schema_element defeated protective search_path changes made
    by called functions; database-level CREATE was enough to run code as the bootstrap
    superuser [V-snippet]: https://www.postgresql.org/support/security/CVE-2023-2454
  - Cybertec, "Abusing SECURITY DEFINER functions" (Laurenz Albe). It recommends setting
    search_path on the function and revoking PUBLIC EXECUTE [V-snippet]:
    https://www.cybertec-postgresql.com/en/?p=8278
  - PG 15 removed PUBLIC's CREATE on schema public for new clusters. Upgraded clusters and
    restored dumps KEEP the old permission [V]: https://www.postgresql.org/docs/release/15.0/
- Game note: a PG 19 cluster that was pg_upgraded from old versions or restored from an old dump
  can legitimately still have `CREATE` on public for PUBLIC. That makes the attack real.

### A2. Unpinned search_path in functions used by indexes, matviews, constraints (PG 17+ behavior change)
- WHAT: Since PG 17, maintenance operations (ANALYZE, CLUSTER, REFRESH MATERIALIZED VIEW,
  REINDEX, VACUUM) run functions with a safe search_path. Expression-index or matview functions
  that reference non-default schemas without their own SET search_path now fail during
  maintenance. This closes the CVE-2020-25695 class, where an index function runs as whoever
  maintains the table.
- SYMPTOMS: autovacuum/ANALYZE/REINDEX errors in the server log ("relation/function ... does not
  exist" from inside the index function); stale statistics (pg_stat_user_tables.last_autoanalyze
  doesn't advance); failed nightly REFRESH MATERIALIZED VIEW jobs.
- PROOF: reproduce with `ANALYZE tbl;` or `REINDEX INDEX ...` and read the error context line;
  inspect `pg_get_functiondef` of the index function; `proconfig` is NULL.
- FIX: add `SET search_path = myschema, pg_temp` to the function, or schema-qualify references.
- SOURCES:
  - PG 17 release notes (migration section) [V-snippet]: "Functions used by expression indexes
    and materialized views that need to reference non-default schemas must specify a search path
    during function creation." https://www.postgresql.org/docs/17/release-17.html
  - pgsql-hackers, "CREATE INDEX regression in 17 RC1 or expected behavior?" [V-snippet]:
    https://www.postgresql.org/message-id/ZvTR9g-t5SVNInLj%40nathan
  - CVE-2020-25695, "Multiple features escape 'security restricted operation' sandbox": anyone
    who can create non-temp objects can run SQL as superuser via autovacuum/ANALYZE/index
    functions; CVSS 8.8 [V-snippet]: https://www.postgresql.org/support/security/CVE-2020-25695
    Exploit write-up (index function swapped for a non-immutable one, run by ANALYZE/autovacuum)
    [V-snippet]: https://staaldraad.github.io/post/2020-12-15-cve-2020-25695-postgresql-privesc

### A3. SQL injection through dynamic SQL (EXECUTE with string concatenation)
- WHAT: `EXECUTE 'SELECT ... WHERE name = ''' || p_name || ''''` or `... FROM ' || p_table`.
  Combined with SECURITY DEFINER it gives privilege escalation.
- SYMPTOMS: no metric. pg_stat_statements (track=all) can show odd one-off texts from the
  function; server log syntax errors with fragments of user input (`syntax error at or near`)
  in the function's CONTEXT line; log_statement does not show nested statements.
- PROOF: grep `prosrc` for `EXECUTE` combined with `||` and without `format(`/`USING`/`quote_`:
  `SELECT oid::regprocedure FROM pg_proc WHERE prosrc ~* 'execute\s+''[^;]*\|\|';`
  Then show a payload (`x' OR '1'='1`) as a low-privilege user.
- FIX: data values through `USING $1..$n`; identifiers through `format('%I')` / `quote_ident`;
  literals through `%L` / `quote_nullable` only when they can't be parameters.
- SOURCES:
  - PL/pgSQL "Executing Dynamic Commands" [V]: USING "is much less prone to SQL-injection
    attacks"; "To safely quote text that is not known in advance, you must use quote_literal,
    quote_nullable, or quote_ident"; `%I` is equivalent to quote_ident, `%L` to quote_nullable.
    https://www.postgresql.org/docs/current/plpgsql-statements.html#PLPGSQL-STATEMENTS-EXECUTING-DYN
  - Related core CVEs where quoting inside server-side scripts was the bug: CVE-2023-39417
    (extension script @substitutions@ inside quoting) [UNCONFIRMED, not re-read today]:
    https://www.postgresql.org/support/security/CVE-2023-39417

### A4. Functions owned by superusers / application owning SECURITY DEFINER functions as superuser
- WHAT: A SECURITY DEFINER function owned by `postgres` turns any flaw (A1, A3) into full
  superuser and OS command execution (COPY ... PROGRAM, untrusted PLs).
- SYMPTOMS / PROOF:
  `SELECT oid::regprocedure FROM pg_proc p JOIN pg_roles r ON r.oid = p.proowner
    WHERE p.prosecdef AND r.rolsuper;` plus `\df+` for owner and ACL.
- FIX: a dedicated NOLOGIN owner role with the minimum privileges; pin search_path; restrict
  EXECUTE.
- SOURCES: the CREATE FUNCTION security section [V] (link in A1); CVE-2020-25695 shows the
  impact of running code as superuser [V-snippet] (link in A2). No single post-mortem was found
  for this exact misconfiguration [UNCONFIRMED as an incident].

### A5. EXECUTE granted to PUBLIC by default on new functions
- WHAT: Every new function and procedure is executable by PUBLIC unless revoked or changed with
  ALTER DEFAULT PRIVILEGES. A sensitive SECURITY DEFINER function (password reset, refund,
  export) is then callable by every login role, including reporting/Grafana users.
- SYMPTOMS: `proacl IS NULL` (meaning default: PUBLIC has EXECUTE) or `=X/owner` in proacl;
  `has_function_privilege('grafana_ro', 'f(int)', 'EXECUTE')` returns true.
- PROOF: `SELECT oid::regprocedure, proacl FROM pg_proc WHERE prosecdef AND (proacl IS NULL OR
  proacl::text LIKE '%=X/%');` Then call the function as the read-only monitoring role.
- FIX: `REVOKE ALL ON FUNCTION ... FROM PUBLIC; GRANT EXECUTE ... TO <role>;` in the same
  transaction as CREATE; `ALTER DEFAULT PRIVILEGES ... REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC`.
- SOURCES:
  - CREATE FUNCTION [V]: "by default, execute privilege is granted to PUBLIC for newly created
    functions ... To avoid having a window where the new function is accessible to all, create
    it and set the privileges within a single transaction."
    https://www.postgresql.org/docs/current/sql-createfunction.html#SQL-CREATEFUNCTION-SECURITY
  - Privileges overview (default privileges table): https://www.postgresql.org/docs/current/ddl-priv.html
    [UNCONFIRMED: page not re-read today]
  - Secondary claim that three Supabase security incidents shared this root cause (SECURITY
    DEFINER plus default PUBLIC EXECUTE); a community blog, not a vendor post-mortem [V-snippet, secondary]:
    https://dev.to/michelfaure/3-supabase-security-incidents-one-shared-root-cause-security-definer-inherits-execute-to-public-coa

### A6. Untrusted languages (plpython3u, plperlu) reachable by app roles
- WHAT: Only superusers can create functions in untrusted languages, because they can read and
  write files, open sockets and run commands as the postgres OS user. The audit failures are:
  (a) the app connects as a superuser, so it can create them; (b) an untrusted-language function
  is SECURITY DEFINER and EXECUTE is PUBLIC, so it is a command-execution gadget; (c) someone
  flipped `pg_language.lanpltrusted` by hand. Trusted PL/Perl itself had CVE-2024-10979: PL/Perl
  code could change process environment variables (PATH and similar), often enough for code
  execution. Fixed in 17.1/16.5/15.9/14.14/13.17/12.21.
- SYMPTOMS: `SELECT lanname, lanpltrusted FROM pg_language;` lists plpython3u/plperlu;
  pg_proc rows with prolang pointing to them; outbound network connections from the postgres
  process; files written under the data directory.
- PROOF: list untrusted-language functions with their owner, prosecdef and ACL; call one as an
  app role.
- FIX: drop the untrusted language if it isn't needed; otherwise owner-only functions with
  revoked PUBLIC EXECUTE; never set lanpltrusted by hand; patch minor versions.
- SOURCES:
  - PL/Python docs (only superusers can create functions in untrusted languages; there is no
    trusted PL/Python) [V-snippet]: https://www.postgresql.org/docs/19/plpython.html
  - CVE-2024-10979, PL/Perl environment variable changes [V-snippet]:
    https://www.postgresql.org/support/security/CVE-2024-10979 ;
    discoverer write-up (Varonis): https://www.varonis.com/blog/cve-postgresql-pl/perl
  - Mailing list on hand-editing lanpltrusted ("huge, gaping security hole", 2003; historical)
    [V-snippet]: https://postgresql.org/message-id/3F023C1D.4050401%40joeconway.com
  - PG 19 adds event triggers in PL/Python [V], which widens where untrusted code can hook in:
    https://www.postgresql.org/docs/release/19.0/

### A7. LEAKPROOF misuse with RLS / security_barrier views
- WHAT: The planner may evaluate LEAKPROOF functions BEFORE RLS policy quals. A function marked
  LEAKPROOF that raises errors carrying its argument (or does RAISE NOTICE with it, or writes it
  anywhere) leaks rows the policy should hide. Only a superuser can set LEAKPROOF, so a
  "performance fix" by a DBA is the usual cause. The reverse is also seen: correctly
  non-leakproof functions in WHERE clauses defeat index use on RLS tables, and someone "fixes"
  that by marking them LEAKPROOF.
- SYMPTOMS: `SELECT oid::regprocedure FROM pg_proc WHERE proleakproof AND pronamespace <>
  'pg_catalog'::regnamespace;` (psql 18+ shows a leakproof column in `\df+`). On RLS tables, an
  EXPLAIN showing the user's filter evaluated below/alongside the policy filter.
- PROOF: as a restricted user, `SELECT * FROM t WHERE leaky_fn(secret_col)` and capture
  NOTICEs or errors containing values from rows the user can't see.
- FIX: remove LEAKPROOF (`ALTER FUNCTION ... NOT LEAKPROOF`) unless the function provably
  cannot throw data-dependent errors.
- SOURCES:
  - CREATE FUNCTION, LEAKPROOF [V]: "a function which throws an error message for some argument
    values but not others, or which includes the argument values in any error message, is not
    leakproof ... Functions and operators marked as leakproof are assumed to be trustworthy, and
    may be executed before conditions from security policies and security barrier views ... This
    option can only be set by the superuser."
    https://www.postgresql.org/docs/current/sql-createfunction.html
  - PG 18 release notes: leakproof indicator added to psql \df+ [V]:
    https://www.postgresql.org/docs/release/18.0/
  - Related RLS CVEs involving cached plans and role switches: CVE-2023-2455 and CVE-2024-10976
    (RLS below subqueries, WITH, security invoker views, SQL functions disregarded user ID
    changes; reused query could see or change wrong rows) [V-snippet]:
    https://www.postgresql.org/support/security/CVE-2024-10976

### A8. Functions that contain or read secrets
- WHAT: credentials hard-coded in function bodies (dblink/postgres_fdw connection strings, API
  keys for http extensions, "encryption keys" as constants). `pg_proc.prosrc` is readable by
  every role, so any login role can read the source.
- SYMPTOMS / PROOF: `SELECT oid::regprocedure FROM pg_proc WHERE prosrc ~* '(password|secret|
  api[_-]?key|host=.*password=)';` run as a low-privilege role to prove exposure. Also look for
  secrets passed as literal arguments: they appear in pg_stat_statements only if not normalised,
  and in the server log with log_statement / log_min_duration_statement.
- FIX: user mappings (postgres_fdw) or .pgpass / service files; a key fetched from a protected
  table through a narrowly granted SECURITY DEFINER function; rotate exposed credentials.
- SOURCES: pg_proc is world-readable and prosrc holds the body
  (https://www.postgresql.org/docs/current/catalog-pg-proc.html) [UNCONFIRMED: not re-read today,
  standard catalog behavior]. No public post-mortem found [UNCONFIRMED as an incident].

---------------------------------------------------------------------------------------------
## B. Performance
---------------------------------------------------------------------------------------------

### B1. Row-by-row loops (RBAR) instead of set-based SQL
- WHAT: `FOR r IN SELECT ... LOOP UPDATE ... WHERE id = r.id; END LOOP;` is one executor
  start/stop per row, plus a per-row subtransaction if the loop body has an EXCEPTION block.
  Typical in ETL/"nightly" procedures ported from Oracle.
- SYMPTOMS: a scheduled job's duration grows linearly with data; with track=all,
  pg_stat_statements shows a nested `UPDATE ... WHERE id = $1` with calls in the millions and
  rows = calls; with track=top only the outer `CALL nightly_etl()` with huge total time; high
  WAL and CPU with low per-statement time.
- PROOF: pg_stat_statements with `toplevel = false` rows grouped against the outer CALL; or
  pg_stat_user_functions self_time vs total_time; rewrite to a single UPDATE ... FROM and time
  both.
- FIX: set-based UPDATE ... FROM / INSERT ... SELECT / MERGE; batch by key range if needed.
- SOURCES: pgsql-performance thread "procedure using CURSOR to insert is extremely slow"
  (cursor "RBAR ... eliminates the power of set-based sql operations") [V-snippet]:
  https://www.postgresql.org/message-id/020f01d72c97%249a1ee9c0%24ce5cbd40%24%40runbox.com
  No vendor post-mortem found [UNCONFIRMED as an incident].

### B2. Functions in WHERE preventing index use; wrong volatility
- WHAT:
  (a) VOLATILE is the default. A VOLATILE function on the comparison side cannot be used as an
      index scan key (`WHERE created_at > report_start()`), so the result is a seq scan.
  (b) A function wrapping the column (`WHERE my_lower(email) = $1`) can't use an index unless
      there's a matching expression index, which requires IMMUTABLE.
  (c) PL/pgSQL is never inlined; SQL functions are inlined only if LANGUAGE SQL, not SECURITY
      DEFINER, no SET clause, and the volatility conditions hold. Adding `SET search_path` to a
      SQL function (the fix for A1!) disables inlining. That is a security vs performance
      trade-off.
- SYMPTOMS: EXPLAIN shows `Seq Scan ... Filter: (col > f())` on a large table; reports slow;
  pg_stat_user_tables.seq_scan / seq_tup_read climbing on a big table.
- PROOF: `SELECT provolatile FROM pg_proc WHERE oid = 'f'::regproc;` ('v'); EXPLAIN before and
  after ALTER FUNCTION ... STABLE.
- FIX: mark correctly (STABLE for functions that read tables or depend on GUCs); compute the
  value once into a variable/CTE; expression index on an IMMUTABLE function.
- SOURCES:
  - Function volatility [V]: "VOLATILE is the default"; STABLE: "it is safe to use an
    expression containing such a function in an index scan condition. (Since an index scan will
    evaluate the comparison value only once, not once at each row, it is not valid to use a
    VOLATILE function in an index scan condition.)"
    https://www.postgresql.org/docs/current/xfunc-volatility.html
  - Inlining conditions (not SECURITY DEFINER, no SET clauses, LANGUAGE SQL, volatility rules)
    [V; the page says it was checked for 8.4-9.5, so treat details as indicative]:
    https://wiki.postgresql.org/wiki/Inlining_of_SQL_functions

### B3. IMMUTABLE lies: wrong results, stale cached constants, broken expression indexes
- WHAT: a function marked IMMUTABLE that reads a table, depends on TimeZone/DateStyle/
  search_path, or calls now(). The planner folds it to a constant, PL/pgSQL plan caching reuses
  the stale value, and expression indexes built on it go silently wrong when the underlying
  data/GUC changes. Rows go "missing" from index scans but appear with seq scans.
- SYMPTOMS: query results differ between index scan and seq scan (`SET enable_indexscan = off`);
  reports differ per session TimeZone; amcheck may flag the index.
- PROOF: `SELECT oid::regprocedure FROM pg_proc WHERE provolatile = 'i' AND prolang =
  (SELECT oid FROM pg_language WHERE lanname = 'plpgsql');` and read
  bodies for SELECT/now()/current_setting; compare results with enable_indexscan off; check
  the index with `bt_index_check` (amcheck).
- FIX: relabel STABLE; drop and recreate the expression index (or redesign it); REINDEX after
  any change to an IMMUTABLE function's behavior.
- SOURCES:
  - Volatility [V]: "Labeling a function IMMUTABLE when it really isn't might allow it to be
    prematurely folded to a constant during planning, resulting in a stale value being re-used
    during subsequent uses of the plan. This is a hazard when using prepared statements or when
    using function languages that cache plans (such as PL/pgSQL)." / "A common error is to label
    a function IMMUTABLE when its results depend on a configuration parameter ... TimeZone" /
    "It is generally unwise to select from database tables within an IMMUTABLE function."
    https://www.postgresql.org/docs/current/xfunc-volatility.html
  - CHECK constraints with user functions [V]: changing the function behind a CHECK does not
    re-validate rows and "would cause a subsequent database dump and restore to fail."
    https://www.postgresql.org/docs/current/ddl-constraints.html

### B4. Plan caching: the generic plan after 5 executions
- WHAT: static SQL in PL/pgSQL is prepared once per session. With plan_cache_mode=auto, the
  first 5 executions get custom plans, then the generic plan is used if its estimated cost isn't
  much worse than the average custom plan. With skewed data (one huge tenant, a status column),
  the generic plan can be catastrophically wrong. Pooled long-lived sessions make the slowdown
  "start some minutes after a deploy/restart".
- SYMPTOMS: the same function call is fast in a fresh psql session and slow in the app pool;
  latency jumps after a few calls; auto_explain (with log_nested_statements) logs plans with
  `$1` parameters. PG 19: pg_stat_statements has generic/custom plan counts.
- PROOF: in one session, run the call 6+ times with `\timing`; `SET plan_cache_mode =
  force_custom_plan` and compare; `EXPLAIN (GENERIC_PLAN)` on the inner statement (PG 16+)
  [UNCONFIRMED: GENERIC_PLAN option version not re-checked today]; PG 19 pg_stat_statements
  generic/custom counters.
- FIX: `ALTER FUNCTION f SET plan_cache_mode = force_custom_plan` (note: a SET clause disables
  inlining and, on procedures, transaction control — see C3); dynamic EXECUTE for that
  statement; better stats (extended statistics).
- SOURCES:
  - PL/pgSQL plan caching [V]: "If the statement has no parameters, or is executed many times,
    the SPI manager will consider creating a generic plan ... and caching that for re-use."
    https://www.postgresql.org/docs/current/plpgsql-implementation.html#PLPGSQL-PLAN-CACHING
  - PREPARE (5-custom-plans heuristic, plan_cache_mode) [UNCONFIRMED: not re-read today]:
    https://www.postgresql.org/docs/current/sql-prepare.html
  - PG 19 release notes [V]: "Add generic and custom plan counts to pg_stat_statements."
    https://www.postgresql.org/docs/release/19.0/
  - pgsql-bugs #19076 "Generic query plan is extremely slow" (choosing a generic plan is a
    heuristic and sometimes wrong) [V-snippet]:
    https://www.postgresql.org/message-id/281ae4783e0174e1cb77a560936b86a9f542bba4.camel%40cybertec.at
  - User report: force_custom_plan restored procedure performance [V-snippet]:
    https://www.postgresql.org/message-id/CANzqJaB_1B0YCMCLnY5-y3AS2jcTyzOftc3d9bs6G0On9zeTBg%40mail.gmail.com
  - Blog posts: "The sixth execution" (Christophe Pettus) https://thebuild.com/blog/the-sixth-execution/ ;
    "PostgreSQL's generic plan trap" (partial index stops being used after the 6th run)
    https://dev.to/msdousti/postgresqls-generic-plan-trap-1382 [both V-snippet]

### B5. SETOF / table functions hiding cost and row counts
- WHAT: the planner assumes a fixed ROWS estimate for set-returning functions (default 1000) and
  COST 100 for non-C functions, so joins against `FROM my_srf()` are misplanned (nested loop
  over "1000" rows that are really 5M, or the reverse). Also, an expensive scalar function gets
  the same cost as a cheap one, so the planner won't push it last in a filter.
- SYMPTOMS: EXPLAIN ANALYZE shows `Function Scan ... (rows=1000)` vs actual rows far off; bad
  join choices in reports.
- PROOF: `SELECT procost, prorows FROM pg_proc WHERE ...`; EXPLAIN ANALYZE estimate vs actual.
- FIX: `ALTER FUNCTION ... ROWS n COST m`; a planner support function (C); rewrite as a view or
  an inlinable SQL function.
- SOURCES: CREATE FUNCTION, COST and ROWS parameters (defaults 100 / 1000)
  https://www.postgresql.org/docs/current/sql-createfunction.html [UNCONFIRMED: defaults not
  re-quoted today]. PG 19 lets extensions replace SRFs in FROM with SQL queries [V]:
  https://www.postgresql.org/docs/release/19.0/

### B6. Scalar functions called per row in reports
- WHAT: `SELECT o.id, customer_name(o.customer_id), order_total(o.id) FROM orders o` — each
  function does its own SELECT, so N+1 queries execute server-side. Invisible at track=top.
- SYMPTOMS: the reporting query's mean_exec_time in pg_stat_statements is high with few
  shared_blks per row visible at the top level; with track=all, nested `SELECT ... WHERE id =
  $1` with calls = rows of the report; pg_stat_user_functions calls in the millions
  (track_functions=pl).
- PROOF: enable track_functions=pl (superuser, per session or reload) and compare calls with
  report row counts; EXPLAIN ANALYZE VERBOSE shows the function in the target list.
- FIX: join instead of a function; inlinable SQL function (LANGUAGE SQL, STABLE, no SET).
- SOURCES: track_functions doc [V] (link in F2); inlining wiki [V] (link in B2). No post-mortem
  found [UNCONFIRMED as an incident].

### B7. Triggers on hot tables: per-row overhead, cascades, recursion, counter rows
- WHAT:
  (a) FOR EACH ROW PL/pgSQL triggers on high-insert tables (audit, updated_at, denormalised
      counters) multiply write cost. A trigger function used on several tables is cached per
      (function, table).
  (b) A counter/summary row updated by every insert (`UPDATE stats SET n = n + 1 WHERE
      id = 1`) serialises all writers on one row lock — the "hot row" anti-pattern.
  (c) Cascading triggers (A updates B, whose trigger updates A) and recursion; guards with
      pg_trigger_depth() are often missing or wrong.
- SYMPTOMS: pg_stat_activity wait_event_type=Lock, wait_event=transactionid/tuple on the
  counter table; pg_locks queues; pg_stat_user_tables.n_tup_upd and n_tup_hot_upd huge on a
  1-row table; dead tuples / bloat on the counter table; deadlocks in the log; "stack depth
  limit exceeded" for runaway recursion.
- PROOF: `SELECT tgname, tgrelid::regclass, tgenabled, tgtype FROM pg_trigger WHERE NOT
  tgisinternal;`; pg_locks blocking chains (`pg_blocking_pids()`); pgbench with and without the
  trigger.
- FIX: statement-level triggers with transition tables; batched/approximate counters
  (pg_stat_user_tables.n_live_tup, or sharded counter rows summed periodically); `WHEN`
  conditions on triggers; guard recursion with pg_trigger_depth().
- SOURCES:
  - Trigger docs (BEFORE/AFTER return semantics; summary-table example that handles races with
    a UNIQUE_VIOLATION retry loop, i.e. an EXCEPTION block, i.e. a subtransaction per row) [V]:
    https://www.postgresql.org/docs/current/plpgsql-trigger.html
  - "turning an insert into an update with contention on a single row is never a good idea ...
    a classic anti-pattern" (Dimitri Fontaine) [V-snippet]:
    https://tapoueh.org/blog/2018/07/postgresql-event-based-processing/
  - AWS re:Post, per-partition row-count trigger = hot row problem; recommends
    pg_stat_user_tables [V-snippet]:
    https://www.repost.aws/articles/ARXHqI3EnGSeSvixMQjvC9Mw/how-to-track-partition-row-counts-without-lock-contention-using-pg-stat-user-tables-on-aurora-postgresql
  - AWS, row lock contention part 1 [V-snippet]:
    https://aws.amazon.com/blogs/database/troubleshooting-row-lock-contention-in-amazon-aurora-postgresql-part-1-understanding-row-lock-contention-in-postgresql/
  - pg_trigger_depth(): https://www.postgresql.org/docs/current/functions-info.html
    [UNCONFIRMED: not re-read today]
  - PG 18 behavior change [V]: "Execute AFTER triggers as the role that was active when trigger
    events were queued" (previously the role at execution time, e.g. COMMIT).
    https://www.postgresql.org/docs/release/18.0/

### B8. Unbounded RAISE NOTICE / RAISE LOG spam
- WHAT: debug RAISE NOTICE inside loops or per-row triggers. NOTICEs are sent to the client
  (driver buffering, memory) and, if log_min_messages <= notice or RAISE LOG is used, written to
  the server log: disk fill, log shipping lag, logging collector bottleneck. Message text often
  includes row data (a data-protection issue).
- SYMPTOMS: log volume spikes matching job schedules; /var/log or pg_log filling (node_exporter
  filesystem metrics); Prometheus postgres_exporter / log-based alerts; slow jobs whose time is
  spent in client receive.
- PROOF: count message lines per minute in the log; match their CONTEXT ("PL/pgSQL function f()
  line N at RAISE") to the function; `prosrc ~* 'raise (notice|log|info)'`.
- FIX: remove or guard with a debug GUC; `client_min_messages` / `log_min_messages` at warning;
  log rotation and size limits.
- SOURCES: message severity levels and RAISE
  (https://www.postgresql.org/docs/current/plpgsql-errors-and-messages.html) and
  log_min_messages (https://www.postgresql.org/docs/current/runtime-config-logging.html)
  [UNCONFIRMED: not re-read today]. No public post-mortem found [UNCONFIRMED as an incident].

---------------------------------------------------------------------------------------------
## C. Concurrency / transactions
---------------------------------------------------------------------------------------------

### C1. EXCEPTION blocks = subtransactions: SLRU overflow, XID burn (GitLab incident)
- WHAT: every entry into a PL/pgSQL block with an EXCEPTION clause starts a subtransaction
  (an internal savepoint); if the block writes, it consumes an XID. Per transaction, more than
  64 (PGPROC_MAX_CACHED_SUBXIDS) subxids overflow the per-backend cache. Snapshots then must
  consult pg_subtrans (an SLRU) for visibility, and all backends contend on it. Combined with a
  long-running transaction, standbys suffer even with few savepoints. Loops with
  `BEGIN ... EXCEPTION WHEN unique_violation THEN ... END` per row are the classic PL/pgSQL
  trigger.
- SYMPTOMS:
  - pg_stat_activity wait_event_type = LWLock, wait_event = SubtransSLRU (named
    SubtransControlLock before PG 13) and SubtransBuffer, across many unrelated sessions;
  - throughput collapse on replicas while the primary looks fine; stalls end when a long
    transaction ends;
  - pg_stat_slru counters for the subtransaction SLRU (blks_read climbing);
  - fast XID consumption (age(datfrozenxid) rising faster than the commit rate explains).
- PROOF: sample pg_stat_activity wait events over time (Grafana panel); find the transaction
  opening subxacts (PG 16+ `pg_stat_get_backend_subxact()` reports subxact_count and
  subxact_overflowed per backend [UNCONFIRMED: function name/version not re-checked today]);
  find the oldest xact_start / backend_xmin.
- FIX: remove EXCEPTION from per-row loops (use INSERT ... ON CONFLICT, validation before the
  write); keep transactions short; PG 17+ lets you raise `subtransaction_buffers` (default
  0 = shared_buffers/512, up to 1024 blocks, minimum 16; restart required). That mitigates the
  SLRU but does not remove the 64-subxid overflow.
- SOURCES:
  - PL/pgSQL [V]: "A block containing an EXCEPTION clause is significantly more expensive to
    enter and exit than a block without one. Therefore, don't use EXCEPTION without need."
    https://www.postgresql.org/docs/current/plpgsql-control-structures.html#PLPGSQL-ERROR-TRAPPING
  - PL/pgSQL transaction management [V]: "Under the hood, a block with exception handlers forms
    a subtransaction." https://www.postgresql.org/docs/current/plpgsql-transactions.html
  - GitLab post-mortem, 2021-09-29 [V]: "the database on GitLab.com would mysteriously stall for
    minutes, which would lead to users seeing 500 errors"; waits on SubtransControlLock (renamed
    SubtransSLRU in PG 13); "Only the replicas were affected"; "a single SAVEPOINT during a
    long-transaction could initiate this problem"; the fix was removing all SAVEPOINTs plus an
    alert on any savepoint. https://about.gitlab.com/blog/why-we-spent-the-last-month-eliminating-postgresql-subtransactions/
    Runbook: https://runbooks.gitlab.com/patroni/postgresql-subtransactions/ ; epic:
    https://gitlab.com/groups/gitlab-org/-/epics/6540 [V-snippet]
  - Nikolay Samokhvalov, "PostgreSQL subtransactions considered harmful" (2021-08-31) [V]: four
    problems (XID growth, >64 subxact overflow, MultiXact with SELECT FOR UPDATE, subtrans SLRU
    on standbys with a long primary transaction, ~10x TPS drop); lists PL/pgSQL
    BEGIN/EXCEPTION blocks as a source.
    https://postgres.ai/blog/20210831-postgresql-subtransactions-considered-harmful
  - Laurenz Albe on pgsql-performance ("SubtransControlLock and performance problems", 2020;
    "use shorter transactions, or start fewer subtransactions") [V-snippet]:
    https://www.postgresql.org/message-id/61eeb178848bdc2e0dd6c81ce94f3ace7c1348ff.camel%40cybertec.at
    and 2024 "huge SubtransSLRU and SubtransBuffer wait_event" thread [V-snippet]:
    https://postgresql.org/message-id/2e9c28409b28546235c68e6440e6f9e9cf4be995.camel%40cybertec.at
  - Wait event names SubtransBuffer / SubtransSLRU [V]:
    https://www.postgresql.org/docs/current/monitoring-stats.html
  - PG 17 configurable SLRU sizes; subtransaction_buffers [V]:
    https://www.postgresql.org/docs/current/runtime-config-resource.html ; pganalyze summary
    [V-snippet]: https://pganalyze.com/blog/5mins-postgres-17-configurable-slru-cache
  - The Cybertec blog article "Subtransactions and performance in PostgreSQL" is cited by GitLab
    but returned HTTP 403 today [UNCONFIRMED: not read].

### C2. Long-running functions/procedures holding xmin and blocking VACUUM
- WHAT: a nightly ETL function running for hours in one transaction (or a REPEATABLE READ report)
  holds a snapshot. Its backend_xmin pins the cluster-wide horizon, so VACUUM can't remove dead
  tuples anywhere: bloat, index growth, wraparound pressure. With hot_standby_feedback, standby
  queries do the same.
- SYMPTOMS: pg_stat_activity old xact_start and backend_xmin on a `CALL`/`SELECT f()`;
  autovacuum log lines "tuples: ... N are dead but not yet removable" and "removable cutoff:
  ..., which was N XIDs old when operation ended"; n_dead_tup rising in pg_stat_user_tables;
  table size growth in Grafana.
- PROOF: `SELECT pid, xact_start, backend_xmin, age(backend_xmin), query FROM pg_stat_activity
  ORDER BY age(backend_xmin) DESC NULLS LAST;` correlated with the cron schedule; also check
  pg_replication_slots.xmin and pg_prepared_xacts.
- FIX: procedures with COMMIT in batches (see C3 for the constraints); a statement_timeout /
  transaction_timeout (PG 17+) [UNCONFIRMED: transaction_timeout version not re-checked today];
  idle_in_transaction_session_timeout.
- SOURCES: pg_stat_activity.backend_xmin [V]:
  https://www.postgresql.org/docs/current/monitoring-stats.html ; pganalyze, "Autovacuum, dead
  tuples not yet removable, and the Postgres xmin horizon" [V-snippet]:
  https://pganalyze.com/blog/5mins-postgres-autovacuum-dead-tuples-not-yet-removable-postgres-xmin-horizon ;
  Cybertec, "Reasons why VACUUM won't remove dead rows" [V-snippet; article body not read]:
  https://www.cybertec-postgresql.com/en/reasons-why-vacuum-wont-remove-dead-rows/
  GitLab post-mortem (long transaction as the subtrans trigger) [V] (link in C1).

### C3. COMMIT inside procedures: where it fails
- WHAT: transaction control works only in CALL/DO at top level or nested CALL/DO "without any
  other intervening command". It fails when: the procedure is called from SELECT or a function;
  inside a block with an EXCEPTION handler; inside a cursor loop driven by a non-read-only
  command; in a SECURITY DEFINER procedure; in a procedure with a SET clause (e.g. the
  `SET search_path` you added for A1, or `SET plan_cache_mode` for B4). Also: a read-only
  cursor loop is materialised (made holdable) at the first COMMIT, and its row locks are released.
- SYMPTOMS: job logs `ERROR: invalid transaction termination` (SQLSTATE 2D000); a "batched"
  ETL that silently became one huge transaction after someone wrapped it in an EXCEPTION block
  [UNCONFIRMED: exact message text not re-read today].
- PROOF: read the procedure for SECURITY DEFINER/proconfig and EXCEPTION around COMMIT; run CALL
  in a test DB.
- FIX: move the security/setting requirements to a wrapper that doesn't need COMMIT, or
  schema-qualify instead of SET search_path; keep COMMIT outside exception blocks.
- SOURCES:
  - PL/pgSQL Transaction Management [V]: "Transaction control is only possible in CALL or DO
    invocations from the top level or nested CALL or DO invocations without any other
    intervening command ... CALL proc1() -> SELECT func2() -> CALL proc3(), then the last
    procedure cannot do transaction control"; "a block with exception handlers forms a
    subtransaction, which means that transactions cannot be ended inside such a block";
    "Transaction commands are not allowed in cursor loops driven by commands that are not
    read-only." https://www.postgresql.org/docs/current/plpgsql-transactions.html
  - CREATE PROCEDURE [V]: "A SECURITY DEFINER procedure cannot execute transaction control
    statements"; "If a SET clause is attached to a procedure, then that procedure cannot execute
    transaction control statements." https://www.postgresql.org/docs/current/sql-createprocedure.html

### C4. Advisory locks never released
- WHAT: session-level pg_advisory_lock() taken in a function as a job mutex. It survives
  ROLLBACK and errors, and holds until explicit unlock or disconnect. With a connection pooler
  (PgBouncer transaction mode) the lock stays on a pooled server connection: the "job is
  already running" state lasts forever, or another client's session releases it. Also the
  documented LIMIT trap: locking more rows than intended.
- SYMPTOMS: a scheduled job skipping every run ("lock not acquired"); pg_locks rows with
  locktype='advisory' and granted=true held by an idle backend for hours.
- PROOF: `SELECT l.pid, l.objid, a.state, a.state_change, a.application_name FROM pg_locks l
  JOIN pg_stat_activity a USING (pid) WHERE l.locktype = 'advisory';`
- FIX: pg_advisory_xact_lock() (transaction-scoped); or pg_try_advisory_lock plus an
  unconditional unlock in the caller; avoid session locks through transaction-mode poolers.
- SOURCES: Advisory locks [V]: "Once acquired at session level, an advisory lock is held until
  explicitly released or the session ends ... a lock acquired during a transaction that is later
  rolled back will still be held following the rollback"; the LIMIT example "might cause some
  locks to be acquired that the application was not expecting, and hence would fail to release
  (until it ends the session)."
  https://www.postgresql.org/docs/current/explicit-locking.html#ADVISORY-LOCKS
  PgBouncer transaction-mode incompatibility with session advisory locks
  (https://www.pgbouncer.org/features.html) [UNCONFIRMED: not re-read today].

### C5. Deadlocks between triggers; lock amplification from triggers updating parent rows
- WHAT: a child-table trigger that updates the parent row (orders.total, account.balance,
  last_activity_at) takes a row lock on the parent for every child write. Two transactions
  touching children of the same parents in different orders deadlock; in all cases, the parent
  row becomes a hot row (see B7). FK checks (FOR KEY SHARE on parent) combined with parent
  UPDATE add multixacts.
- SYMPTOMS: `ERROR: deadlock detected` in the log with "while updating tuple ... in relation
  parent" and CONTEXT naming the trigger function; pg_stat_database.deadlocks increasing
  (Prometheus pg_stat_database_deadlocks); MultiXact members growth; LWLock MultiXact* waits.
- PROOF: log_lock_waits=on plus deadlock log entries; reproduce with two sessions.
- FIX: consistent lock order (sort keys before updating), deferred/aggregated updates, avoid
  parent updates in row triggers.
- SOURCES: Deadlocks [V]: "The best defense against deadlocks is generally to avoid them by being
  certain that all applications using a database acquire locks on multiple objects in a
  consistent order." https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-DEADLOCKS
  MultiXact + SELECT FOR UPDATE + subtransactions lockups (MultiXactMemberControlLock) [V]:
  https://postgres.ai/blog/20210831-postgresql-subtransactions-considered-harmful
  Old pgsql thread on deadlocks from multi-table counter triggers [V-snippet]:
  https://www.postgresql.org/message-id/20060105065747.GA17322%40wolff.to

---------------------------------------------------------------------------------------------
## D. Correctness
---------------------------------------------------------------------------------------------

### D1. Swallowed exceptions (WHEN OTHERS THEN NULL / RAISE NOTICE and continue)
- WHAT: a broad handler hides failures. Rows are silently not loaded, the job reports success,
  and the subtransaction rolled back the block's writes. OTHERS does not catch
  QUERY_CANCELED, so statement_timeout still aborts (people then "fix" that by trapping it by
  name, which docs call unwise).
- SYMPTOMS: ETL row counts don't reconcile (source vs target); no errors in the log; only
  NOTICEs (if anything); pg_stat_database xact_commit normal while xact_rollback low; the
  subtransaction cost of C1.
- PROOF: `prosrc ~* 'when\s+others\s+then\s+(null|raise\s+notice)'`; inject a bad row into staging
  and watch the job report success.
- FIX: catch specific conditions only; log GET STACKED DIAGNOSTICS details to an error table and
  re-RAISE, or count and fail the job above a threshold.
- SOURCES: Trapping errors [V]: "OTHERS matches every error type except QUERY_CANCELED and
  ASSERT_FAILURE. (It is possible, but often unwise, to trap those two error types by name.)";
  "all changes to persistent database state within the block are rolled back."
  https://www.postgresql.org/docs/current/plpgsql-control-structures.html#PLPGSQL-ERROR-TRAPPING
  plpgsql_check flags some of these patterns [UNCONFIRMED which exact warnings]: https://github.com/okbob/plpgsql_check

### D2. Triggers silently not firing
- WHAT:
  (a) `session_replication_role = replica` set for a bulk load (or by a migration tool) and left
      in a role default or postgresql.conf: ordinary triggers AND foreign keys don't fire.
  (b) `ALTER TABLE ... DISABLE TRIGGER` (or DISABLE TRIGGER ALL, or pg_restore
      --disable-triggers) left disabled after maintenance.
  (c) Logical replication subscribers: the apply worker runs as replica, so ordinary (ORIGIN)
      triggers don't fire on the subscriber unless the trigger is set ENABLE REPLICA or ENABLE
      ALWAYS. Audit tables on the subscriber stay empty.
- SYMPTOMS: audit/history tables stop growing (a Grafana panel flatlines); orphan rows violating
  FKs; `pg_trigger.tgenabled = 'D'`; `pg_db_role_setting` with session_replication_role.
- PROOF:
  `SELECT tgrelid::regclass, tgname, tgenabled FROM pg_trigger WHERE NOT tgisinternal AND
   tgenabled <> 'O';` (O = origin/local, D = disabled, R = replica, A = always);
  `SELECT * FROM pg_db_role_setting;` `SHOW session_replication_role;` as each app role;
  an anti-join for orphan FK rows.
- FIX: re-enable triggers; remove the role/db default; validate the data (re-check FKs by
  dropping and re-adding the constraint, or with anti-joins); on subscribers, decide per
  trigger ENABLE REPLICA / ENABLE ALWAYS.
- SOURCES:
  - session_replication_role [V]: "triggers and rules (that have not been altered from their
    default configuration) will not fire on the replica ... Since foreign keys are implemented as
    triggers, setting this parameter to replica also disables all foreign key checks, which can
    leave data in an inconsistent state if improperly used."
    https://www.postgresql.org/docs/current/runtime-config-client.html#GUC-SESSION-REPLICATION-ROLE
  - Logical replication architecture [V]: "The apply process on the subscriber database always
    runs with session_replication_role set to replica. This means that, by default, triggers and
    rules will not fire on a subscriber."
    https://www.postgresql.org/docs/current/logical-replication-architecture.html
  - ALTER TABLE ENABLE REPLICA / ENABLE ALWAYS TRIGGER:
    https://www.postgresql.org/docs/current/sql-altertable.html [UNCONFIRMED: not re-read today]
  - Cybertec demo of FK bypass via replica role [V-snippet]: https://cybertec-postgresql.com/en/?p=50004
  - pgsql-bugs #17993 "FK issue on logical replication table" (corrupt-looking FK state,
    hypothesis: someone used replica role) [V-snippet]:
    https://postgresql.org/message-id/CAA4eK1KMAUWfmS4_kZS%3DCa09%2BT3bM-XJZLyefkciWf4cDSzKjg%40mail.gmail.com

### D3. BEFORE trigger returning NULL drops rows silently
- WHAT: a BEFORE ROW trigger that ends with `RETURN NULL` (copy-paste from an AFTER trigger),
  or falls through a branch that returns NULL, silently skips the INSERT/UPDATE/DELETE for that
  row. The application gets "INSERT 0 0" / fewer rows affected, and no error.
- SYMPTOMS: missing rows for a subset of inputs; pg_stat_user_tables.n_tup_ins lower than the
  app's insert count; command tags with 0 rows.
- PROOF: read the trigger function; `INSERT ... RETURNING *` returns nothing.
- FIX: `RETURN NEW` (or OLD for DELETE) in BEFORE triggers; tests.
- SOURCES: Trigger functions [V]: "Row-level triggers fired BEFORE can return null to signal the
  trigger manager to skip the rest of the operation for this row (i.e., subsequent triggers are
  not fired, and the INSERT/UPDATE/DELETE does not occur for this row)." "The return value of a
  row-level trigger fired AFTER ... is always ignored."
  https://www.postgresql.org/docs/current/plpgsql-trigger.html

### D4. FOUND / GET DIAGNOSTICS mistakes; SELECT INTO without STRICT
- WHAT:
  - FOUND is not set by EXECUTE (dynamic SQL); code that checks FOUND after EXECUTE reads a stale
    value. GET DIAGNOSTICS ROW_COUNT is the right tool there.
  - FOUND is overwritten by every subsequent statement (including PERFORM in logging helpers).
  - `SELECT ... INTO v FROM t WHERE ...` without STRICT takes "the first row" (undefined without
    ORDER BY) and silently discards the rest, or sets NULLs when nothing matched. A duplicate
    key in a lookup table returns an arbitrary price/rate.
- SYMPTOMS: nondeterministic results; NULLs propagating into reports; upserts that insert
  duplicates because the "IF NOT FOUND THEN INSERT" path ran after an EXECUTE.
- PROOF: `prosrc` review; plpgsql_check; make the lookup return two rows in a test and show
  the function doesn't error.
- FIX: `INTO STRICT`; GET DIAGNOSTICS after EXECUTE; unique constraints on lookup keys.
- SOURCES: [V] "If STRICT is not specified ... target will be set to the first row returned by
  the command, or to nulls if the command returned no rows. (Note that 'the first row' is not
  well-defined unless you've used ORDER BY.) Any result rows after the first row are discarded."
  "Note in particular that EXECUTE changes the output of GET DIAGNOSTICS, but does not change
  FOUND." https://www.postgresql.org/docs/current/plpgsql-statements.html
  PG 19 [V]: "Add function error_on_null()" (a new tool for asserting non-null):
  https://www.postgresql.org/docs/release/19.0/

### D5. NULL comparisons in IF
- WHAT: `IF v <> 'X' THEN` is NULL (treated as false) when v is NULL, so the branch is skipped
  silently; `IF NOT (a = b)` behaves the same. Same for `v = NULL`.
- SYMPTOMS / PROOF: wrong branch for rows with NULLs; test with NULL input.
- FIX: `IS DISTINCT FROM`, `coalesce`, explicit `IS NULL`.
- SOURCES: comparison operators and IS DISTINCT FROM
  (https://www.postgresql.org/docs/current/functions-comparison.html) [UNCONFIRMED: not re-read
  today; standard SQL three-valued logic].

### D6. Variable/column name conflicts (plpgsql.variable_conflict)
- WHAT: a PL/pgSQL variable or parameter named like a column (`customer_id`). The default
  `error` raises "column reference is ambiguous" at run time, only when that statement first
  executes. The dangerous case is a server set to `use_variable` or `use_column` (superuser
  GUC): the same function then silently means something different, e.g. `WHERE customer_id =
  customer_id` is always true and the UPDATE hits every row.
- SYMPTOMS: mass updates; behavior differs between servers (staging vs prod) with the same
  code; ambiguity errors appearing only in rarely-taken branches.
- PROOF: `SHOW plpgsql.variable_conflict;` on each server; `#variable_conflict` pragmas in
  prosrc; plpgsql_check.
- FIX: prefix variables (v_, p_), qualify columns with the table alias, keep the GUC at `error`.
- SOURCES: [V] "set the configuration parameter plpgsql.variable_conflict to one of error,
  use_variable, or use_column (where error is the factory default) ... Because changing this
  setting can cause unexpected changes in the behavior of PL/pgSQL functions, it can only be
  changed by a superuser." https://www.postgresql.org/docs/current/plpgsql-implementation.html#PLPGSQL-VAR-SUBST

### D7. now() inside long transactions; the 'now' literal cached in a plan
- WHAT: now()/CURRENT_TIMESTAMP is the transaction START time. In a long procedure without
  COMMITs, all rows get the same timestamp; "last 5 minutes" windows computed with now() inside
  an hour-long batch are wrong; durations measured with now() are 0. Worse: the literal 'now'
  (or `TIMESTAMP 'now'`) in a static PL/pgSQL statement is folded to a constant when first
  planned and reused for the life of the session (and in column DEFAULTs, at CREATE time).
- SYMPTOMS: identical timestamps across a batch; audit rows dated at session start (pooled
  connections: hours or days old); job-duration metrics of zero.
- PROOF: compare now(), statement_timestamp(), clock_timestamp() in the job; grep prosrc and
  column defaults (pg_attrdef) for `'now'`.
- FIX: clock_timestamp() for wall time; now() only when transaction time is intended; never
  the 'now' literal in function bodies or defaults.
- SOURCES: Current Date/Time [V]: "Since these functions return the start time of the current
  transaction, their values do not change during the transaction"; "clock_timestamp() returns
  the actual current time"; Tip: "The system will convert now to a timestamp as soon as the
  constant is parsed." https://www.postgresql.org/docs/current/functions-datetime.html#FUNCTIONS-DATETIME-CURRENT
  PL/pgSQL plan caching example [V]: "'now' will be converted to a timestamp constant when the
  INSERT is analyzed, and then used in all invocations of logfunc1 during the lifetime of the
  session." https://www.postgresql.org/docs/current/plpgsql-implementation.html#PLPGSQL-PLAN-CACHING

### D8. Integer overflow in counters and IDs
- WHAT: `integer` variables or columns used as counters (loop counters accumulating bytes,
  sequence-backed int4 keys, `count` columns updated by triggers) overflow at 2,147,483,647:
  `ERROR: integer out of range`, which then aborts a job or, if swallowed (D1), silently drops
  data.
- SYMPTOMS: sudden job failures with SQLSTATE 22003; sequences near max
  (`SELECT seqrelid::regclass, last_value, max_value FROM pg_sequences`).
- PROOF: compare sequence last_value with the column type's max; find int4 in DECLARE sections.
- FIX: bigint; ALTER SEQUENCE ... AS bigint plus a column type change (a rewrite: plan it).
- SOURCES: numeric types ranges (https://www.postgresql.org/docs/current/datatype-numeric.html)
  [UNCONFIRMED: not re-read today]. No public PostgreSQL post-mortem located in this pass
  [UNCONFIRMED as an incident].

---------------------------------------------------------------------------------------------
## E. Operations
---------------------------------------------------------------------------------------------

### E1. No dependency tracking for string-body functions (breaks at runtime only)
- WHAT: PL/pgSQL (and string-literal SQL) bodies are parsed at execution. Dropping or renaming
  a table/column they use succeeds without CASCADE complaints, and the function breaks on its
  next call (maybe a monthly job). Since PG 14, SQL-standard bodies (`BEGIN ATOMIC` / `RETURN
  expr`, LANGUAGE SQL only) are parsed at creation and record dependencies.
- SYMPTOMS: errors like `relation "x" does not exist` with CONTEXT "PL/pgSQL function f() line
  N" in the log, at the time of a cron job; Grafana/alert on job failures after a migration
  release.
- PROOF: `SELECT plpgsql_check_function('f()')` across all functions; pg_depend shows no
  dependency for PL/pgSQL functions on the tables they use.
- FIX: plpgsql_check in CI and after every migration; BEGIN ATOMIC SQL functions where
  possible.
- SOURCES:
  - CREATE FUNCTION sql_body [V]: "This form tracks dependencies between the function and
    objects used in the function body, so DROP ... CASCADE will work correctly, whereas the
    form using string literals may leave dangling functions." and "the string constant form is
    parsed at execution time." https://www.postgresql.org/docs/current/sql-createfunction.html
  - PL/pgSQL under the hood [V]: "errors in a specific expression or command cannot be detected
    until that part of the function is reached in execution."
    https://www.postgresql.org/docs/current/plpgsql-implementation.html
  - check_function_bodies [V]: on by default; "pg_dump does so automatically" (sets it off).
    https://www.postgresql.org/docs/current/runtime-config-client.html

### E2. pg_dump / pg_restore ordering and search_path failures
- WHAT: (a) CHECK constraints that call functions reading other tables, or functions whose
  behavior changed, restore in an order where the check fails. (b) Since the CVE-2018-1058
  fixes, pg_dump/pg_restore run with a minimal/empty search_path. Functions used in CHECK
  constraints, expression indexes or column defaults that call other objects UNqualified fail
  during restore with "function ... does not exist". The backup "works" until the day you need
  it.
- SYMPTOMS: restore test logs with errors at CREATE INDEX / COPY / ALTER TABLE ADD CONSTRAINT;
  missing indexes or constraints in the restored DB (pg_restore continues by default, so failure
  is easy to miss unless --exit-on-error).
- PROOF: run a restore drill to a scratch instance with `--exit-on-error`; diff index/constraint
  lists.
- FIX: schema-qualify inside such functions or add SET search_path; move cross-table checks to
  triggers or FKs; test restores routinely.
- SOURCES:
  - Constraints docs [V]: cross-table CHECK "would cause a database dump and restore to fail ...
    even when the complete database state is consistent", and changing a function used in a
    CHECK leads to the same. https://www.postgresql.org/docs/current/ddl-constraints.html
  - pgsql-bugs #15122 "can't import data if table has a constraint with a function calling
    another function" [V-snippet]:
    https://www.postgresql.org/message-id/87r2off4fc.fsf%40news-spur.riddles.org.uk
  - pgsql-bugs #15263 "When loading, psql does not see function-based constraints or indices"
    (Tom Lane reply) [V-snippet]: https://postgresql.org/message-id/70632.1530974886%40sss.pgh.pa.us
  - "[pg_dump] 'create index' statement is failing due to search_path is empty" [V-snippet]:
    https://postgresql.org/message-id/e009bb1f-be6d-160a-9752-243b465b7609%40enterprisedb.com
  - pgsql-bugs #18249 pg_dump/pg_restore single schema with function1 calling function2 [V-snippet]:
    https://www.postgresql.org/message-id/18249-630edb096ed98a50@postgresql.org

### E3. Extension upgrades breaking functions
- WHAT: `ALTER EXTENSION ... UPDATE` or a major upgrade changes function signatures, return
  types or behavior; PL/pgSQL wrappers fail at runtime (E1: no dependency tracking).
  Functions that hard-code an extension's schema break when the extension is relocated. Security
  side: extension scripts that CREATE OR REPLACE objects can be hijacked by pre-created objects
  (CVE-2022-2625).
- SYMPTOMS: errors after maintenance windows; `pg_extension.extversion` differing from
  `pg_available_extensions.default_version`.
- PROOF: compare versions; run plpgsql_check across functions after the upgrade.
- FIX: test upgrades in staging with plpgsql_check; schema-qualify extension objects.
- SOURCES: CVE-2022-2625 [UNCONFIRMED: not re-read today]:
  https://www.postgresql.org/support/security/CVE-2022-2625 . No specific post-mortem found
  [UNCONFIRMED as an incident].

### E4. search_path changes breaking unqualified references
- WHAT: someone hardens search_path (`ALTER ROLE app SET search_path = "$user"`, PG 15's public
  change, or removing public after an audit). Functions without their own SET search_path
  resolve names by the caller's search_path, so the same function works for one role and fails
  (or resolves a different object) for another.
- SYMPTOMS: errors only for some roles/jobs; `pg_db_role_setting` differences.
- PROOF: `SELECT * FROM pg_db_role_setting;` and call the function under each role.
- FIX: pin search_path per function (but see B2 inlining and C3 COMMIT trade-offs) or
  schema-qualify.
- SOURCES: CVE-2018-1058 guide [V] (link in A1); PG 17 maintenance search_path [V-snippet]
  (link in A2); PG 18 reports search_path changes to the client [V]:
  https://www.postgresql.org/docs/release/18.0/

### E5. Event triggers blocking DDL or locking admins out
- WHAT: a `ddl_command_start` event trigger (DDL audit or a "no DROP in prod" guard) that errors
  blocks all DDL, including migrations and extension updates. A buggy `login` event trigger
  (PG 17+) can prevent everyone from logging in, superusers included. Login triggers also fire
  on standbys and must not write there.
- SYMPTOMS: every DDL fails with the trigger function's error; connections fail right after
  authentication; on standbys, login failures with "cannot execute ... in a read-only
  transaction" [UNCONFIRMED exact message].
- PROOF: `SELECT evtname, evtevent, evtenabled, evtfoid::regproc FROM pg_event_trigger;`
- FIX: `event_triggers = off` (PG 17+, superuser; in a connection string or config file) or
  single-user mode; then fix or ALTER EVENT TRIGGER ... DISABLE.
- SOURCES: Event trigger behavior [V]: "Any bug in a trigger procedure for this event may prevent
  successful login to the system. Such bugs may be worked around by setting event_triggers to
  false either in a connection string or configuration file. Alternatively, you can restart the
  system in single-user mode"; "The login event will also fire on standby servers ... such
  triggers must avoid writing anything to the database when running on a standby"; "if a
  ddl_command_start trigger fails with an error, no further event triggers will fire, and no
  attempt will be made to execute the command itself."
  https://www.postgresql.org/docs/current/event-trigger-definition.html
  Christophe Pettus on the event_triggers GUC [V-snippet]:
  https://thebuild.com/blog/all-your-gucs-in-a-row-event_triggers/

### E6. Detection tool: plpgsql_check
- WHAT IT FINDS: semantic errors in embedded SQL (missing tables/columns, type mismatches) without
  executing, unused variables, dead code, performance warnings
  (plpgsql_check.show_performance_warnings), dependency listing (tables/functions a function
  uses), a profiler, and a passive mode (`plpgsql_check.mode = every_start`). Limitations: dynamic
  SQL and record types produce false positives/negatives. Packaged for Debian
  (postgresql-NN-plpgsql-check).
- SOURCES [V-snippet]: https://github.com/okbob/plpgsql_check ; PGXN
  https://pgxn.org/dist/plpgsql_check/2.7.14/ ; Debian
  https://tracker.debian.org/media/packages/p/plpgsql-check/control-2.9.2-1
  [UNCONFIRMED: availability of a PG 19 build on Debian as of 2026-12-02 was not checked].

---------------------------------------------------------------------------------------------
## F. Monitoring blind spots
---------------------------------------------------------------------------------------------

### F1. pg_stat_statements.track = top hides everything inside functions
- WHAT: the default tracks only client-issued statements. A slow report shows as one
  `SELECT report_fn($1)` row; the 40 statements inside, and their buffers/IO, are invisible.
  With track=all, the `toplevel` column (PG 14+) separates them, but outer and inner totals
  double-count.
- PROOF: `SHOW pg_stat_statements.track;` and `SELECT toplevel, count(*) FROM
  pg_stat_statements GROUP BY 1;`
- FIX: track=all (superuser; reload), with dashboards filtered on toplevel.
- SOURCES: [V] "Specify top to track top-level statements (those issued directly by clients),
  all to also track nested statements (such as statements invoked within functions) ... The
  default value is top." toplevel column: "always true if pg_stat_statements.track is set to top".
  https://www.postgresql.org/docs/current/pgstatstatements.html
  Commit "Track identical top vs nested queries independently in pg_stat_statements" [V-snippet]:
  https://postgresql.org/message-id/E1lUQ3v-0006sP-Io%40gemulon.postgresql.org
  PG 19 generic/custom plan counts [V]: https://www.postgresql.org/docs/release/19.0/

### F2. track_functions = none by default
- WHAT: pg_stat_user_functions is empty unless track_functions = pl or all. Inlined SQL
  functions are never tracked.
- PROOF: `SHOW track_functions;` / an empty `pg_stat_user_functions`.
- FIX: `track_functions = pl` (low overhead for PL functions) [UNCONFIRMED: overhead claim not
  sourced today].
- SOURCES: [V] "Enables tracking of function call counts and time used. Specify pl to track only
  procedural-language functions, all to also track SQL and C language functions. The default is
  none ... SQL-language functions that are simple enough to be 'inlined' into the calling query
  will not be tracked, regardless of this setting."
  https://www.postgresql.org/docs/current/runtime-config-statistics.html#GUC-TRACK-FUNCTIONS
  PG 19 adds stats_reset to pg_stat_user_functions [V]: https://www.postgresql.org/docs/release/19.0/

### F3. auto_explain doesn't log nested statements by default
- WHAT: auto_explain.log_nested_statements = off, so a slow function call is logged as one plan
  ("Function Scan" / "Result") with no inner plans.
- FIX: `auto_explain.log_nested_statements = on` (superuser), with a sensible
  log_min_duration.
- SOURCES: [V] "causes nested statements (statements executed inside a function) to be
  considered for logging. When it is off, only top-level query plans are logged. This parameter
  is off by default." https://www.postgresql.org/docs/current/auto-explain.html
  PG 19 adds auto_explain.log_io [V]: https://www.postgresql.org/docs/release/19.0/

### F4. Other blind spots worth planting (lower confidence)
- log_statement and log_min_duration_statement log only top-level statements, so function
  internals are not in the log [UNCONFIRMED: not re-read today].
- pg_stat_activity.query shows the outer CALL/SELECT, not the statement currently running inside
  the function [UNCONFIRMED: not re-read today; widely known behavior].
- Subtransaction pressure has no standard postgres_exporter metric; pg_stat_slru must be scraped
  by a custom query [UNCONFIRMED: depends on exporter version/config].

---------------------------------------------------------------------------------------------
## Version-specific notes for a PG 19 scenario (all [V] from release notes unless marked)
---------------------------------------------------------------------------------------------
- PG 13: SubtransControlLock renamed SubtransSLRU (per the GitLab post, [V]).
- PG 14: SQL-standard function bodies (BEGIN ATOMIC) with dependency tracking (CREATE FUNCTION
  page [V]; the version attribution to 14 is [UNCONFIRMED: not re-read in the 14 notes today]).
- PG 15: PUBLIC loses CREATE on schema public for NEW databases only; upgrades keep it.
- PG 17: safe search_path during maintenance; configurable SLRU buffers incl.
  subtransaction_buffers; login event triggers and the event_triggers GUC.
- PG 18: AFTER triggers run as the role active at queue time; leakproof shown in \df+.
- PG 19 (2026-11-19): generic/custom plan counts in pg_stat_statements; event triggers in
  PL/Python; stats_reset on pg_stat_user_functions; auto_explain.log_io; error_on_null(); faster
  `SELECT simple-expression INTO var` in plpgsql. No PG 19 item changes SECURITY DEFINER,
  LEAKPROOF/RLS, track_functions defaults or subtransaction mechanics.
  https://www.postgresql.org/docs/release/19.0/
