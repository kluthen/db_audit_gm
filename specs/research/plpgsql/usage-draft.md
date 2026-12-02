# PL/pgSQL: how the customer uses server-side code

Status: draft v2, 2026-12-02, research for v1.4 (D734). The owner's
rulings D736 to D739 are stated as fact; the rest is `(proposed)` until
the owner rules on [open-questions.md](open-questions.md) (PL-Q4 to
PL-Q9). Sources: `usage §n` and
`failures Xn` are sections of the two reports in [sources/](sources/);
`L2`, `L3` are entries of [log.md](log.md).

## 1. The idea

The customer's systems use server-side code the way real shops do.
Players meet it while auditing, read it, measure it, and sometimes write
some to fix things. Its failure points become faults (the trap
catalogue, [trap-catalogue.md](trap-catalogue.md)).

**An optional module** (D736): present in a game at the GM's
discretion, or because the initiator's brief asks for that tech. It is
not every scenario's baseline; the code the domains carry today
(section 2) stays in every game, as it is. A full scenario built around
PL/pgSQL comes in a later version, not v1.4.

**Trusted languages only, PL/pgSQL mostly** (D737, narrowing D734): SQL
and PL/pgSQL. No plpython3u or plperl(u) in the brick; plv8 and PL/Rust
were out anyway (no PGDG package for 19, usage §1.11, §3).
Oracle-heritage code is kept in its trusted forms only: package schemas,
package variables as `current_setting('pkg.var')`, `RAISE NOTICE` for
`dbms_output`. orafce (its `utl_file` writes server files) and dblink
"autonomous" logging go to a later version.

**Tests short and to the point** (D739): v1.4 tests the short traps
only (trap catalogue, aging class S).

**How a scenario opts in** (proposed, PL-Q9): a `postgres` brick
option, `options: [plpgsql]` on a node, the existing mechanism
(`monitoring` is one; v0.5 master spec 6.8). It brings plpgsql_check
(section 4) and the module's domain material (section 3); the module's
faults name the option in their preconditions, so the loader refuses
them on a node without it. The initiator asks for it in the brief
(concept.md "Brief"); the GM may choose it unasked.

## 2. What the customer already has (L2)

The game's domains already carry server-side code, and **every
persistent routine pins its own `search_path`**: the healthy baseline is
the safe form, which is what a fault degrades.

| Where | What | Pattern (usage §) |
|---|---|---|
| `vet-portal` | the portal's API as `SECURITY DEFINER` functions (login, session, reset, consent), SQL and PL/pgSQL; definer helpers called from row-level security policies | business logic / RPC (§1.2), definer wrappers (§1.7), RLS helpers (§1.2) |
| `vet-machinery` (biomed, vitals) | partition creation and drop in PL/pgSQL with `EXECUTE format(%I, %L)`, two of them definer | hand-rolled partition maintenance (§1.4), dynamic SQL (§1.9) |
| `vet-scheduling` | a set-returning SQL function for free slots; an `AFTER UPDATE` row trigger releasing allocations | report functions (§1.6), triggers (§1.1) |
| `shop-sales-reporting` (purpose) | `rpt.close_day()`, a set-based PL/pgSQL procedure run nightly from the runner | scheduled jobs (§1.5), ETL (§1.6) |

Two faults already plant server-side code through a seed snippet
(`purpose-day-boundary-wrong-zone`, `purpose-heavy-job-on-database-node`).
v1.4 generalises what they started; it doesn't need a new injection kind
for most traps (section 9).

## 3. Where more code would live (proposed)

This code lands only with the module (section 1). Extending the
existing domains, through the domain procedure
([v0.5 domain procedure](../../versions/v0.5/domain-procedure.md)), not
a new domain (PL-Q5). Each line is a usage pattern the report found in
production, placed where it fits the story.

| Pattern (usage §) | Proposed home | Runs how |
|---|---|---|
| `updated_at` and audit triggers, row and statement level (§1.1) | the shop's orders and customers; the clinic core's medical records | on every write by the producers |
| denormalised counters / summary rows maintained by triggers (§1.1) | the shop's stock or the lab's daily counts | per insert |
| `pg_notify` fan-out from triggers (§1.1) | the lab's results to the portal | per insert |
| purge and archive procedures with `COMMIT` in batches (§1.3) | the portal's expired sessions and messages; the machinery's readings (beside the partition drop) | nightly, crontab `psql -c 'CALL ...'`, `pg_cron`, or a scheduler job |
| partition maintenance: the hand-rolled one kept, pg_partman as an alternative (§1.4) | machinery | nightly |
| ETL / upsert functions, `MERGE`, row-by-row loops (§1.6) | the purposes' targets (`rpt`, the head office's figures) | the purposes' runners |
| report functions `RETURNS TABLE` / `SETOF` (§1.6) | reporting purposes; scheduling | the BI side, Grafana |
| `SECURITY DEFINER` wrappers for monitoring or ops roles (§1.7) | any database with a `monitoring` or ops role | on demand |
| event triggers: DDL audit, "no DROP in prod" guard, a login trigger (§1.8) | one database per scenario at most | on DDL / login |
| Oracle heritage, trusted forms only (D737): package schemas (`billing_pkg.calc_invoice()`), package variables as `current_setting('pkg.var')`, `RAISE NOTICE` for `dbms_output` (§1.10) | one domain whose story has an Oracle past (PL-Q5) | the domain's jobs |


The scheduler's repository entries call functions as any SQL
(`SELECT f()`, `CALL p()`), so producers and consumers reach the code
without new machinery. Inferred: not checked that the scheduler runs
`CALL` outside an explicit transaction, which a `COMMIT`ting procedure
needs (failures C3); to verify before a scenario relies on it.

## 4. The `postgres` brick (proposed)

Packages, all from PGDG `trixie-pgdg`, the brick's source (L3):

- **`postgresql-19-plpgsql-check`** 2.11.1, the players' main tool
  (lint, profiler, tracer; usage §2.4), on a node with the `plpgsql`
  option (PL-Q4, PL-Q9), created by the players (`CREATE EXTENSION`) or
  a seed. Needs a server package newer than 19.0-1 (L3).
- **No untrusted language** (D737): neither `postgresql-plpython3-19`
  nor `postgresql-plperl-19`. No orafce (later, D737).
- Not proposed: plprofiler (last release 2024; plpgsql_check's profiler
  covers it), pldebugger, pllua, plr, plsh, plv8, PL/Rust.

Each is a dependency change: the security-advisor's dependency check
before and after, and `.tech` brought up to date (CLAUDE.md "Dependency
security"). plpgsql_check's footprint is 800 kB installed (L3).

Settings the seeds keep at upstream's defaults, because the defaults
are the blind spots (failures F1–F3): `track_functions = none`,
`pg_stat_statements.track = top`, `auto_explain` not loaded,
`plpgsql.variable_conflict = error`, `check_function_bodies = on`.
A scenario changes them only as a fault or a story choice.

## 5. What players see and do from the bastion

Reading the code (usage §2.6, verified column names):

- `\df[+]`, `\sf`, `\dy`; `pg_get_functiondef(oid)`;
- `pg_proc` (`prosecdef`, `proconfig`, `proacl`, `provolatile`,
  `proleakproof`, `prosrc`), `pg_language` (`lanpltrusted`),
  `pg_trigger` (`tgenabled`), `pg_event_trigger`, `pg_db_role_setting`;
- the report's audit queries (usage §2.6, failures A1–A8), which the
  player documentation may offer as a starting point (PL-Q8).

Measuring it, all reachable as `dba` on a self-hosted node:

| Tool | How | What it shows | Blind spot when off |
|---|---|---|---|
| `track_functions` | `SET` (session) or the seed / `ALTER SYSTEM` + reload | `pg_stat_user_functions`: calls, `total_time`, `self_time`, `stats_reset` (19) | empty view (F2); inlined SQL functions never tracked |
| `pg_stat_statements.track = all` | the seed or `ALTER SYSTEM` + reload | nested statements, `toplevel = false`; 19's generic/custom plan counts | only `SELECT f($1)` (F1) |
| `auto_explain` with `log_nested_statements` | `LOAD 'auto_explain'` in a session, or preloaded | inner plans in the log, read with pgBadger | one "Function Scan" plan (F3) |
| plpgsql_check | `CREATE EXTENSION plpgsql_check`; profiler needs the preload | static errors, injection-prone `EXECUTE`, hidden casts; per-statement profile | none built in; `plpgsql.extra_warnings` partly |
| the server log | pgBadger, `less` | `CONTEXT: PL/pgSQL function f() line N` on errors | nested statements not logged (F4, unconfirmed) |

**The players' resolutions** (D738): reporting the fault, editing an
existing function or procedure, or creating a new one. On a `fixable`
node the players are superuser, so `CREATE [OR REPLACE]`, `ALTER
FUNCTION ... SET`, `REVOKE EXECUTE`, `ALTER TABLE ... ENABLE TRIGGER`
are open today; on `report-only` nodes they read and report only, as
for every other fault. A fault's sealed check judges behaviour (the
state, a run), never the code's text, so a new function that replaces
a faulty one passes as an edited one does.

## 6. The managed database (Fogbank, v1.1)

The module's trusted-only scope (D737) matches the managed server's.
What the master user `admin` can do there already (L2): create PL/pgSQL
and SQL functions, `SECURITY DEFINER` ones it owns, triggers; `SET
session_replication_role`; read `pg_proc`; change `pg_stat_statements.*`
and `auto_explain.*` through the parameter set. What it can't: untrusted
languages, event triggers, C functions. That matches the real providers
(usage §3: managed services offer trusted languages only).

Consequences, proposed (PL-Q7):

- **Event-trigger traps are self-hosted only** (`applies_to` excludes
  `managed-db`); on a managed server, that is the realistic story.
  (Untrusted languages are out of the module, D737.)
- **`track_functions` joins the provider's modifiable list.** Today it
  is on neither the list nor the `SET` allowlist, so a managed server's
  function statistics can't be turned on at all; a real parameter group
  allows it (inferred, not checked today: RDS's parameter list).
- **plpgsql_check joins the extension allowlist and the preloadable
  libraries**, as Azure and Cloud SQL offer it (usage §3); RDS doesn't,
  so leaving it out is also defensible.
- `session_replication_role = replica` left in a role default (failures
  D2) is plantable on managed as on self-hosted.

## 7. Monitoring (proposed, PL-Q8)

Nothing shows function statistics today (L2). Proposed:

- a `postgres-exporter` query for `pg_stat_user_functions`' top
  functions by `self_time` (only when `track_functions` is on: the
  series' absence is itself the blind spot), and the subtransaction
  waits (`wait_event` `SubtransSLRU`, `SubtransBuffer`) and `pg_stat_slru`
  for failures C1 (no standard exporter metric, F4, unconfirmed);
- a Grafana panel beside the statements' panel;
- pgwatch stays on `basic`; its function metric needs a preset with
  init SQL (not verified which), which the brick avoids.

A signature drawing these series is new for fake aging (9.5): the
exporter connects to the `postgres` database alone (v0.6 master spec
9.5), so per-database function series need the exporter to reach the
scenario's databases, or the series stay tail-only.

## 8. Aging (v0.6 master spec 9)

- **Static traps fit a short, fake-aged game**: the evidence is in the
  catalogs (`pg_proc`, `pg_trigger`, `pg_language`, grants), made by the
  seed or the inject and present after the fill. `supported`.
- **Measured traps need the tail or real aging**: function statistics,
  nested statements and job histories start at the clean restart
  (statistics reset, `pg_cron` and cron in the tail only). `tail-only`
  with a tail covering the job's run, or `real-only`.
- **Load traps need real concurrency**: hot rows, deadlocks between
  triggers, subtransaction SLRU contention need concurrent writers over
  time; the fill emulates outcomes, not contention (9.10's "time-driven
  behaviour" row). `real-only`, or `tail-only` with a long tail; candidates
  for the v1.0 gating sessions, not for short milestone tests.
- **The fill's cover** (9.4) rewrites, then restores, `proconfig` of
  routines pinning `search_path`. A trap that removes the pin is not
  covered: its routine reads the fill's session path and the virtual
  clock through it. A trap that adds a pin is covered like any other.
  Either way the catalog row's new version is a documented limit
  (9.10), which a definer-audit player could notice.

The catalogue marks each trap (trap-catalogue.md, column "Aging").
**v1.4 tests the S traps only** (D739); T and R stay in the catalogue,
untested in v1.4.

## 9. The game's agents

- **The game assistant** reads the code as the player does
  (`pg_proc.prosrc` is readable by every role) and writes SQL and
  function code for the players to run; it never runs a write
  (v0.7). No access change. A secret in a function body (failures A8)
  is readable by it as by the players, which is the point of the trap.
- **The GM** is unchanged: it plants through the seed and the inject,
  judges through sealed checks, never writes during play. Function and
  trigger names, comments and the code itself are spoiler surfaces, as
  seed files are today: the code reads like the customer's, never like
  a fault's description.

## 10. Dependencies

- **v1.2's control panel** (a rerun or run-now button) lets a fix be
  judged in a short test: "run the nightly purge now" instead of
  waiting for 01:30. Without it, a `runs` sealed check waits for the
  schedule (`tail_covers`), which a short test (D739) can't. v1.2
  builds before v1.4 (D673, D677), so v1.4 may use it (PL-Q6).
- **v1.2's engines and change missions** bring the version traps:
  PostgreSQL 17's safe `search_path` during maintenance (failures A2),
  15's `public` schema rights kept by an upgrade (A1's game note),
  `plpython2u` gone (15), extensions updated (E3). These are rows of an
  upgrade mission, not of v1.4's core (PL-Q6).
- **v1.1's managed database**: section 6.
