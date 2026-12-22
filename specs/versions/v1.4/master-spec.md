# db_audit_gm v1.4 — Master specification: the PL/pgSQL module

Status: **approved by the owner on 2026-12-09** ("specs are approved";
spec D900), with its access model and trap catalogue; the two open
points settled as recommended (D901, D902).

The owner asked for it on 2026-12-02 ("have the spec writer consolidate
these new versions"), and the same day accepted every recommendation
the research still held open ("i'll bow to your recomendations"). It is
consolidated from the research record `specs/research/plpgsql/` and
the owner's rulings of that day. Every point is stated as fact. Three
points are the consolidation's own readings of those rulings, confirmed
with the approval (section 18).

Revised on 2026-12-09, after v1.3 (provider moves) was built and merged
in, as the build order puts v1.3 first: the `postgres` brick version
after v1.3's (7.1); the managed mode's lists beside v1.3's (9); what a
provider move meets in a database carrying the module (13); the game
assistant, which reaches no database, held to its stance (3, 8.1, 12,
17); the grounding re-read (16); two points for the owner (18). After an
independent review the same day: a purpose's module material in its
per-part form (6.2), the open points pointed to wherever they bear,
and `gm_check`'s reach corrected (11.2). The
module's settled content is otherwise unchanged.

Companions:

- [trap-catalogue.md](trap-catalogue.md), the module's trap catalogue;
- [access-model.md](access-model.md), a delta on the access model in
  force at v1.1's release.

## 1. Concept and objective

The customer's systems use server-side code the way real shops do:
triggers, functions behind an application's API, procedures run by
nightly jobs, report functions, definer wrappers. Until now the game
carried some of it in its domains, healthy and unremarked, and two
faults changed it. v1.4 makes it a subject of the game:

1. **Usage.** Players meet the customer's code while auditing, read it,
   measure it, and fix it: by reporting a fault, editing an existing
   function or procedure, or writing a new one.
2. **Failure points.** The known ways server-side code goes wrong in
   production (security, performance, transactions, correctness,
   operations, monitoring blind spots) become a trap catalogue the GM
   plants faults from.

It is **an optional module**, not every game's baseline: a game has it
when the GM chooses it, or when the initiator's brief asks for that
technology to be present. It covers **trusted languages only**, SQL and
PL/pgSQL, mostly PL/pgSQL. v1.4's own tests are **short and to the
point**: they use the traps whose evidence is present at once. A full
scenario built around server-side code comes in a later version.

The objective is DBA work closer to production practice, where much of
a database's behaviour, and many of its incidents, live in code the
DBA did not write.

## 2. Scope

### In scope

- The module and its opt-in, a `postgres` brick option `plpgsql`
  (section 5).
- The module's code in the existing domains and purposes, landing only
  on a node with the option (section 6).
- plpgsql_check in the `postgres` image (section 7).
- What players read, measure and do, and their documentation
  (section 8).
- Fogbank's managed database: `track_functions` made modifiable,
  plpgsql_check on the extension allowlist and the preloadable
  libraries, an amendment to v1.1 (section 9).
- An exporter query for function statistics and subtransaction waits,
  and a Grafana panel (section 10).
- The trap catalogue, two of its short traps written as fault
  definitions and tested (section 11).
- One short fixture scenario with the module, played through
  (section 17).

### Out of scope

- **Untrusted languages**: plpython3u, plperl and plperlu are not
  installed. The untrusted-language trap is catalogued for later.
- **orafce and dblink**: Oracle-heritage code that writes server files
  or opens "autonomous" connections. The heritage stays in its trusted
  forms only (section 6.2).
- **A full scenario** built around server-side code: a later version.
- **Testing the tail and real-load traps** (aging classes T and R,
  section 11.1): they stay in the catalogue, untested in v1.4.
- **Version traps** (PostgreSQL 17's safe `search_path` during
  maintenance, 15's `public` schema rights kept by an upgrade, an
  extension updated with the engine): they belong to v1.2's upgrade
  missions, as rows of an upgrade's trap catalogue, not to this module
  (section 13).
- **Event-trigger traps on a managed server**: event triggers need a
  superuser, which a managed server's master user is not (section 9).
- plprofiler, pldebugger and every other procedural language or
  debugger (section 7.3).
- pgwatch's function metric (section 10).

## 3. Actors

The actors of earlier versions stand, with their rights as the
[access model](access-model.md) states. The module changes no actor's
rights on a self-hosted node; it changes what Fogbank's provider
accepts on a managed one.

- **The players** read, measure, edit and create server-side code. On
  a `fixable` node they are the superuser `dba`, as before, so every
  such change is already open to them. On a `report-only` node they
  read and report only, as for every other fault.
- **The game assistant** never connects to a database, as since v0.7:
  it writes the SQL the players run to read the code, reads what they
  show it, and drafts function code for them to run. It never runs a
  write.
- **The GM agent** is unchanged: it plants through the seed and the
  injection, judges through sealed checks, and takes no action during
  play other than stopping the game.
- **Fogbank's provider** accepts two more requests on a managed server
  (section 9).

## 4. Glossary (additions)

| Term | Meaning |
|---|---|
| **Server-side code** | Functions, procedures and triggers stored in the database, in SQL or PL/pgSQL |
| **The PL/pgSQL module** | The optional part of a game that brings more server-side code and the faults planted in it; on with the `plpgsql` option |
| **`plpgsql` option** | The `postgres` brick option a node chooses to carry the module: `options: [plpgsql]` |
| **Module material** | The server-side code a domain or purpose adds only on a node choosing the option |
| **Aging class** | A trap's class by when its evidence exists: **S** (short: in the catalogs, or reproducible on demand), **T** (tail: statistics, the log or a job's runs, which start at the clean restart), **R** (real load: needs concurrent writers or hours of growth) |
| **Collision fault** | A two-layer fault where the textbook fix for one trap breaks another part of the system; the sealed check judges both |

## 5. The module and its opt-in

### 5.1 An optional module

- A game carries the module when its scenario chooses the `plpgsql`
  option on at least one `postgres` node.
- **Who chooses**: the initiator asks for it in the brief, by naming
  the technology; the GM may choose it unasked, as with any other
  design choice of a scenario.
- **Without the option**, a game is exactly as before v1.4. The
  server-side code the domains carry today (section 6.1) stays in every
  game, as it is.

### 5.2 The `plpgsql` option

Declared in the `postgres` brick's `options:`, beside `monitoring` and
v1.2's `standby_build`, under the options model in force since v0.5. A node chooses it with
`options: [plpgsql]` (or with both options).

It brings:

- **the module material** of every domain and purpose loaded on that
  node (section 6.2);
- **the player documentation's module section** (section 8.4);
- **the faults' precondition**: every fault of the module declares
  `requires_option: plpgsql`, the fault format's existing field, and
  `gmctl` refuses a fault instance whose node does not choose the
  option. No new field is added.
- **on engine 19 only**: the loader refuses the option on a node whose
  engine is not 19, the module's target; a module on the legacy engine
  13 comes with the version traps, in an upgrade mission.

It brings **no software and no image change**: plpgsql_check is in
the engine-19 `postgres` image whatever the option (section 7.1), inert
until a `CREATE EXTENSION`,
as pgaudit is installed in every image and turned on only by a seed.
Options still change a node's setup at start, never its image.

It creates **no role and no secret**. It does not create plpgsql_check
in any database and does not preload it: the players create it, and a
seed may preload it for its profiler when a scenario wants that.

### 5.3 Trusted languages only

- SQL and PL/pgSQL, with PL/pgSQL the main language of the module's
  code.
- No untrusted language is installed in the brick, so none can be
  created, by a seed, a fault or a player.
- PL/v8 and PL/Rust have no package for PostgreSQL 19 and were never
  candidates.

## 6. The customer's code

### 6.1 What every game already carries

Read in the code at the research's start. Every persistent routine pins
its own `search_path`: **the healthy baseline is the safe form**, and a
fault degrades it.

| Where | What |
|---|---|
| `vet-portal` | the portal's API as `SECURITY DEFINER` functions in SQL and PL/pgSQL (login, session, activation, reset, consent), each `SET search_path = public, pg_temp`; definer helpers called from row-level security policies |
| `vet-machinery` (biomed, vitals) | partition creation and drop in PL/pgSQL with `EXECUTE format('%I', '%L')`, two of them definer |
| `vet-scheduling` | a set-returning `LANGUAGE sql STABLE` function for free slots; an `AFTER UPDATE ... FOR EACH ROW WHEN (...)` trigger in PL/pgSQL |
| `shop-sales-reporting` (purpose) | `rpt.close_day()`, a set-based PL/pgSQL procedure with a pinned path and no `COMMIT`, run nightly by the purpose's runner |

Two existing faults already change server-side code through a seed
snippet: the close's procedure with its own time zone
(`purpose-day-boundary-wrong-zone`), and a heavy rollup job on the
database node (`purpose-heavy-job-on-database-node`). They are not part
of the module and need no option.

### 6.2 Where the module's code lives

**In the existing domains and purposes**, never a new domain. Each
domain or purpose that carries module material declares it with a new
optional key, `module_material:`, in the form its other material
already takes.

**A domain** (`domain.yaml`):

```yaml
module_material:
  plpgsql: data/plpgsql.sql      # run after the schema, the load and the derivation
```

- The file runs only on a node that chooses the option, after the
  domain's own schema and load, under the same contract as its `load:`
  file. Who runs it depends on how the scenario takes the domain
  (D913):
  - **composed** (`domains:`): `gmctl load-data` runs it after the
    derivations, on a node choosing the option;
  - **copied** (`domain:`, the domain's files copied into the scenario
    at design time): the GM appends it right after the domain's
    `load.sql` in the data file of the node holding the business, and
    only when that node chooses the option. It has no `\connect` of its
    own: it relies on the session `load.sql` left in the domain's
    database.
- The loader checks the file statically either way; for a copied
  domain, its placement and "without the option nothing lands" rest on
  the GM's copy.

**A purpose** (`purpose.yaml`) has no loader: its material sits per
part under `material/<part>/`, and the GM copies it into each part's
node's seed files (the purpose's `gm.md`, "What the material holds").
Its module material follows that form:

```yaml
module_material:
  plpgsql:
    target: material/target/plpgsql.sql   # appended to the target node's data file
    runner: material/runner/plpgsql.yaml  # module jobs merged into the runner's jobs and schedule
```

- One file per part that carries module code: SQL for a database part
  (the source or the target), jobs for the runner.
- **The database part's node governs**: the GM copies the SQL part only
  into a node that chooses the option, and the runner's module jobs
  only when the database part they call is on such a node. The runner
  is a scheduler node, which has no option of its own.
- A module job is a scheduler job like the purpose's others, so the
  control panel's `run-job` reaches it (section 13).
- The purpose's `gm.md` says, in its material table, where each module
  file goes, as for the rest.
- Either way it is **healthy code**, written as the customer's: it pins its path,
  uses `format()` with `%I` and `%L` or `USING` for dynamic SQL, grants
  `EXECUTE` to the one role that needs it. A fault degrades it.
- The usage patterns it draws from, and their homes:

| Pattern | Home | Runs how |
|---|---|---|
| `updated_at` and audit triggers, row and statement level | the shop's orders and customers; the clinic core's medical records | on every write by the producers |
| counters or summary rows kept by triggers | the shop's stock, or the lab's daily counts | per insert |
| `pg_notify` fan-out from a trigger | the lab's results, to the portal | per insert |
| purge and archive procedures committing in batches | the portal's expired sessions and messages; the machinery's readings | nightly: a scheduler job, a crontab `psql -c 'CALL ...'`, or `pg_cron` |
| ETL and upsert functions (`MERGE`, loops) | the purposes' targets (`rpt`, the head office's figures) | the purposes' runners |
| report functions returning a table or a set | the reporting purposes; scheduling | the reporting side, Grafana |
| `SECURITY DEFINER` wrappers for a monitoring or operations role | a database with a `monitoring` or operations role | on demand |
| event triggers: DDL audit, a "no `DROP` in production" guard | one database per scenario at most, self-hosted only | on DDL |
| Oracle heritage in trusted forms: package schemas (`billing_pkg.calc_invoice()`), package variables as `current_setting('pkg.var')`, `RAISE NOTICE` for `dbms_output` | one domain whose story has an Oracle past, as an optional story of its own | the domain's jobs |

### 6.3 What v1.4 builds

v1.4 writes the module material its fixture scenario and its two faults
need (section 11.2), and enough around them that the code reads as a
real shop's:

- **the shop**: `updated_at` and audit triggers on its orders only. A
  customers' audit row is customer-linked data, which the shop's
  classification and register would have to list in every game; that
  trigger comes with the first scenario that needs it, with its
  register entries (D910);
- **the shop's sales reporting purpose**: an ETL function on the
  reporting target, called by a module job of its runner (6.2),
  the function the swallowed exceptions fault degrades;
- **a definer function** reached by an application role, the one the
  unpinned path fault degrades (the portal's existing API serves, or a
  definer wrapper in the module material: the build chooses, by the
  fault's needs);
- **a `SECURITY DEFINER` wrapper** for the `monitoring` role where a
  node chooses both options.

The rest of section 6.2's table is the catalogue of homes for later
scenarios; each lands through the domain procedure when a scenario
first needs it.

### 6.4 Spoiler surfaces

Function and trigger names, their comments and the code itself are
spoiler surfaces, as seed files are today. The code reads like the
customer's, never like a fault's description. A fault's degraded code
reads like a plausible change by the customer's developers.

## 7. The `postgres` brick

### 7.1 plpgsql_check

- **`postgresql-19-plpgsql-check`**, from PGDG's `trixie-pgdg`, the
  brick's own source, pinned as the brick pins `pg_cron` and pgaudit:
  **2.12.1** (upstream's crash fix of 2026-12-03) if the trixie index
  carries it when the build installs it, **else 2.11.1-1.pgdg13+1**
  (D903). On 2026-12-09, 2.12.1 was in PGDG's pool but not yet in the
  trixie index.
- **The security-advisor's preflight** (2026-12-09): 2.11.1-1.pgdg13+1
  is clear and pulls in no new package. A 2.12.1 pin gets its own
  check when the build takes it.
- In the image whatever the node's options; its 800 kB footprint does
  not justify an image variant per option.
- Its dependency on the server package is met by the brick's
  `postgresql-19` (19.0-1 satisfies it); it is installed beside it, as
  `pg_cron` and pgaudit are.
- It is the players' main tool for the module: lint of every function,
  injection-prone `EXECUTE`, hidden casts, dependencies on dropped
  columns, and, with a preload, a per-statement profiler and tracer.
- A dependency change: the security-advisor's check before the build
  plan and after the change, and `.tech` brought up to date (section
  14).
- **The brick's version** is the one after v1.3's: v1.3 shipped
  `postgres` 0.8.0 (the managed mode's way out), so v1.4's is 0.9.0,
  or the minor after whatever v1.3's release gate last published.
  Every fault pinning the brick gains it, as at 0.8.0.
- The package is for engine 19, the current engine, the managed
  mode's engine and the module's target, and only engine 19's image
  carries it: the legacy engine 13's image and the 13-19 pair image do
  not (5.2). PGDG's `postgresql-13-plpgsql-check` is frozen at 2.7.15,
  upstream supporting PostgreSQL 14 to 20 only, which backs that choice
  (D902).

### 7.2 Settings left at upstream's defaults

The seeds keep these at their defaults, because the defaults are the
blind spots players are expected to notice:

- `track_functions = none`;
- `pg_stat_statements.track = top`;
- `auto_explain` not loaded;
- `plpgsql.variable_conflict = error`;
- `check_function_bodies = on`.

A scenario changes one only as a fault or a deliberate story choice.

### 7.3 Not shipped

plprofiler (its last release was in 2024, and plpgsql_check's profiler
covers it), pldebugger, pllua, plr, plsh, plv8, PL/Rust, orafce,
plpython3u, plperl and plperlu.

## 8. The players

### 8.1 Reading the code

- psql's `\df[+]`, `\sf`, `\dy`; `pg_get_functiondef(oid)`;
- the catalogs: `pg_proc` (`prosecdef`, `proconfig`, `proacl`,
  `provolatile`, `proleakproof`, `prosrc`), `pg_language`
  (`lanpltrusted`), `pg_trigger` (`tgenabled`), `pg_event_trigger`,
  `pg_db_role_setting`.

`pg_proc.prosrc` is readable by every role, so a function's code is
readable by the players on any node they can connect to. The assistant
sees it only as the players show it (section 12).

### 8.2 Measuring it

All reachable as `dba` on a self-hosted node:

| Tool | How | What it shows | When off |
|---|---|---|---|
| `track_functions` | `SET` in a session, or `ALTER SYSTEM` and a reload | `pg_stat_user_functions`: calls, total and self time | an empty view; inlined SQL functions are never tracked |
| `pg_stat_statements.track = all` | `ALTER SYSTEM` and a reload | nested statements (`toplevel = false`), PostgreSQL 19's generic and custom plan counts | only the top-level `SELECT f($1)` |
| `auto_explain` with `log_nested_statements` | `LOAD 'auto_explain'` in a session, or preloaded | inner plans in the server log, read with pgBadger | one "Function Scan" plan per call |
| plpgsql_check | `CREATE EXTENSION plpgsql_check`; the profiler needs the preload | static errors and warnings; a per-statement profile | nothing built in; `plpgsql.extra_warnings` covers part of it |
| the server log | pgBadger, `less` | `CONTEXT: PL/pgSQL function f() line N` on errors | — |

### 8.3 What players may do

The accepted resolutions of a module fault are those of any fault, and
for a fix, **any of**:

- **report** the fault;
- **edit** an existing function, procedure or trigger: `CREATE OR
  REPLACE`, `ALTER FUNCTION ... SET`, `REVOKE EXECUTE`, `ALTER TABLE
  ... ENABLE TRIGGER`;
- **create** new code that replaces or wraps the faulty code.

A sealed check judges **behaviour**, the state and the outcome of a
run, **never the code's text**. A new function that replaces a faulty
one passes as an edited one does, and a fix that is textually right but
breaks the application fails.

### 8.4 The player documentation

The `postgres` brick's player documentation gains a section on
server-side code, shown in a game whose node chooses the option. It
names the tools of 8.1 and 8.2 generically: what each shows, how to
turn it on, that plpgsql_check is installed and can be created. It
holds no audit query that points at a particular fault.

## 9. The managed database (Fogbank)

**An amendment to v1.1's master spec, sections 7.4 (the parameter set)
and 7.5 (extensions)**, made by v1.4. v1.1's documents are not changed
on v1.1's branches: v1.4's build applies it to the provider, and v1.1's
master spec gains a status note pointing here when v1.4 merges.

- **`track_functions` joins the modifiable list**, with the values
  `none`, `pl` and `all`. Today a managed server's function statistics
  cannot be turned on at all: it is on neither the modifiable list nor
  the master user's `SET` allowlist, and it stays off the latter, as it
  is a superuser setting.
- **plpgsql_check joins the extension allowlist**, through the action
  "enable extension", **and the preloadable libraries** of
  `shared_preload_libraries`, so its profiler can be preloaded by a
  request and a reboot, as `auto_explain` can. Its settings
  (`plpgsql_check.*`) join the modifiable list with it.
- **Event-trigger traps are self-hosted only**: their faults'
  `applies_to` leaves out `managed-db`.
- The module's trusted-only scope matches the managed server's: the
  master user may already create SQL and PL/pgSQL functions, definer
  functions it owns, and triggers, and read `pg_proc`. The module adds
  nothing else there.
- A role default `session_replication_role = replica` is plantable on
  a managed server as on a self-hosted one, as v1.1 left it open by
  design.
- **Beside v1.3's managed mode.** The lists this section amends are the
  provider's (`tools/gm/model.py`), which v1.3 also changed: the
  replication switch's settings, `log_min_messages`' bound and the
  `log_line_prefix` rule while the switch is on. v1.4's additions leave
  those alone: no `plpgsql_check.*` setting lowers the server log's
  level or changes its prefix, so v1.3's detection of physical commands
  stands. The managed mode's floor stays 17 and its engine 19; v1.4's
  managed tests run on 19.

## 10. Monitoring

Nothing in the game shows function statistics today: pgwatch runs its
`basic` preset, which has no function metric, and the exporter has no
such collector. v1.4 adds, in a game with the module:

- **an exporter query**: `pg_stat_user_functions`' top functions by
  self time, and the backends waiting on subtransaction events
  (`SubtransSLRU`, `SubtransBuffer`) with `pg_stat_slru`'s
  subtransaction rows;
- **a Grafana panel** beside the statements' panel, drawing these
  series.

The seeds keep `track_functions` at its default, so **the function
panel stays empty until the players turn function statistics on**: the
blind spot is the trap, and the panel's emptiness is its evidence.

pgwatch stays on its `basic` preset: its function metric needs a
preset with initialisation SQL, which the brick avoids.

**Where the query is on.** The setup turns the exporter's function
query on wherever the game seeds the `grafana` companion's function
panel, module or not, so the panel never lies: a game without the
module shows it empty only until the players turn function statistics
on, as in a game with it (spec D914).

**The exporter's reach.** The exporter has one data source, which names
one database, and function statistics are per database. Its series
cover the database its data source names. A scenario whose module code
lives in another database points the exporter there, or accepts that
the panel shows that database's functions only. How the query is
carried is left to the build (section 18).

**Fake aging.** Statistics are reset at the clean restart, so the
function series start in the tail. A sealed check or a signature never
relies on the function series' history in a fake-aged game.

## 11. Faults and aging

### 11.1 Aging classes

Every row of the [trap catalogue](trap-catalogue.md) carries its class:

- **S, short**: the evidence is in the catalogs (`pg_proc`,
  `pg_trigger`, `pg_language`, grants) or in the state, made by the
  seed or the injection and present after the fill; or the players can
  reproduce it on demand. Fits a fake-aged game and a short test. Fake
  aging `supported`.
- **T, tail**: the evidence comes from statistics, nested statements,
  the log or a job's runs, which start at the clean restart. Fake aging
  `tail-only`, with a tail covering the run, or real aging.
- **R, real load**: hot rows, deadlocks between triggers,
  subtransaction contention need concurrent writers over time; the fill
  emulates outcomes, not contention. `real-only` or a long tail; a
  candidate for a long gating session, never a milestone's short test.

**v1.4 tests the S traps only.** T and R traps stay in the catalogue
and may be written and planted by the GM, untested by v1.4.

### 11.2 From the catalogue to faults

The catalogue is a menu: the GM picks a scenario's traps, and the owner
does not. A row becomes a fault definition when a scenario first needs
it. No module fault needs a new injection kind or resolution.

**v1.4 writes two S faults**, the fixture's:

- **`pg-definer-path-unpinned`** (security; a definer function with no
  pinned `search_path`, with `PUBLIC` keeping `CREATE` on `public`):
  - `applies_to`: `postgres` and `managed-db` (the master user owns
    definer functions); `requires_option: plpgsql`;
  - injection: the function without its `SET` clause, and `CREATE` on
    `public` granted back to `PUBLIC`; parameters: the function, the
    database;
  - aging: fake `supported`, no history;
  - evidence: the `pg_proc` query; a name shadowed in `pg_temp` by a
    low-privilege role;
  - sealed check: the state (the path pinned with `pg_temp` last, or
    every name qualified) **and** a run (the application still calls
    the function successfully as its own role), so a fix that breaks
    the function fails.
- **`pg-etl-swallowed-exceptions`** (data integrity; an ETL function
  with `WHEN OTHERS THEN NULL`, and a few bad rows in its source):
  - `applies_to`: `postgres`; `requires_option: plpgsql`, on the
    purpose's target; the purpose's runner a parameter;
  - injection: the handler in the function, and the bad source rows;
  - aging: fake `supported` (the fill runs the ETL, and the missing
    rows are state), no history;
  - sealed check: judges a run: the next run loads every row or fails
    loudly, and the missing rows are back. The run comes from the
    control panel's `run-job` within the test (section 13).

A sealed check that calls a function as an application role is new.
The `gm_check` role cannot do it today (a non-superuser with
`pg_monitor`, `pg_read_all_data` and reserved connections, no
application role, no `EXECUTE` revoked from `PUBLIC`); the build gives
it a way, or judges the application's own calls instead (18).

The catalogue sketches two T faults as well (a per-row audit trigger on
a bulk-loaded table, and the purge's commit collision of 11.3). They
are not written or tested in v1.4.

### 11.3 Fixes that collide

The two-layer faults of the catalogue's section 7. The first trap is
planted where its textbook fix triggers the second; the sealed check
judges both, secure and still working; the complaint names the first
symptom only.

- **Pinning the path disables `COMMIT`**: a procedure with a `SET`
  clause, or a definer one, cannot run transaction control. A batching
  purge with an unpinned path, fixed by adding `SET search_path`, fails
  its next run with "invalid transaction termination". The accepted fix
  qualifies the names in the body instead.
- **Pinning the path disables inlining**: a `LANGUAGE sql` helper with
  a `SET` clause is no longer inlined, and a report calling it per row
  slows down after the security fix. The accepted fix qualifies the
  names, or uses a `BEGIN ATOMIC` body.
- **`SET plan_cache_mode` on a function**, the generic-plan fix, has
  the same two side effects.

A collision fault is the GM's to plant where the story needs it.

### 11.4 Fake aging's cover of pinned paths

The fill temporarily rewrites, then restores, the `proconfig` of
routines that pin their `search_path`, so they read the virtual clock.

- A trap that **adds** a pin is covered like any other routine.
- A trap that **removes** a pin is not covered: the routine reads the
  fill's session path and, through it, the virtual clock. The unpinned
  path fault is therefore planted where the fill never runs its
  function, or its definition documents the effect (section 18).
- Either way the catalog row's new version is a documented limit of
  fake aging, which a player auditing definer functions could notice.

## 12. The game's agents

- **The game assistant** never connects to a database: `psql` is on
  its deny list since v0.7, and it reaches no node. It writes the SQL
  and commands the players run to read and measure the code (8.1,
  8.2), reads what they show it, and drafts function code for them to
  run. It never runs a write; asked to, it declines and tells the
  player to run it. A function body a player shows it falls under its
  minimisation rules like any other paste: a body with hard-coded
  values, a secret among them, is high-sensitivity and earns the full
  reminder; a definer function's signature and grants are attack
  surface. A planted secret in a body is the customer's fake
  credential, which the players find, not the assistant.
- **Its deny rules are unchanged.** The module's two managed requests
  go through `fogbank set-param` and `fogbank enable-extension`, verbs
  its Claude Code settings and OpenCode's permissions already deny, as
  they deny v1.3's replication verbs and both password files. Its two
  definitions, Claude Code's and OpenCode's, gain the module's reading
  and measuring tools in the same commit.
- **The GM** is unchanged. It chooses the module when the brief asks
  for it or when its design calls for it, picks the module's faults
  like any other, and keeps the code's spoiler surfaces clean
  (section 6.4).

## 13. Dependencies on other versions

- **v1.2's control panel**, built before v1.4: a fault whose sealed
  check judges a run uses the panel's `run-job` action, "run the job
  now", so a fix to a nightly job is judged within a short test rather
  than at the job's schedule. `run-job` runs a scheduler job, so a
  module job a short test must rerun is a scheduler job; one run by a
  crontab or `pg_cron` waits for its schedule, and its fault is T.
- **v1.2's engines** are not needed: the module targets PostgreSQL 19,
  the current engine. Its version traps are rows of an upgrade
  mission's catalogue, for v1.2's upgrade missions or a later version
  of them; a catalogue row names the version its behaviour changed in.
- **v1.1's managed database**: section 9 amends it.
- **v1.3's provider moves**, built before v1.4. v1.4 adds no move and
  no move trap; a move of a database carrying the module meets
  v1.3's catalogue rows, which v1.4 leaves as they are:
  - **into managed**, the module's functions and triggers owned by
    `postgres` meet the "objects owned by `postgres`" row: restored
    with `--no-owner`, a definer function then runs as `admin`; an
    event trigger meets the "event trigger" row (refused on the
    target, which is why the module's event-trigger traps are
    self-hosted only); plpgsql_check, once v1.4 allowlists it, is
    refused at the restore until a request enables it, and its
    profiler then meets the "preload library" row;
  - **by logical replication**, the target's triggers do not fire for
    replicated rows (their default `ENABLE` fires on local writes
    only): an audit or counter table must be published to arrive, and
    the module's triggers take over at the cutover;
  - **a move's dump and restore** is a restore drill: the module's
    "restore that fails on a function" trap may show up on a move's
    target as on a scratch instance.
  - The managed mode's lists are shared ground: v1.3 changed them,
    v1.4 adds to them (section 9).

v1.4 builds after v1.3 (the owner's build order: v1.3, v1.4, v1.5).

## 14. Security

- **Dependency checks by the security-advisor**, before the build plan
  and after the change: `postgresql-19-plpgsql-check` in the
  `postgres` image (before: 2.11.1 clear, 7.1; 2.12.1 checked if the
  build takes it), and whatever the exporter's query carrier adds
  (likely nothing). `.tech` brought up to date.
- **No untrusted language** in the image, so no seed, fault or player
  reaches the operating system through a procedural language.
- **plpgsql_check is a superuser-created extension on a self-hosted
  node** (the players are already superuser there) and an allowlisted
  one on a managed server, created by the provider as for every
  allowlisted extension.
- **Secrets in function bodies** are a trap, planted as the customer's
  own fake credentials, never a game secret.

## 15. Skills and documents to update

- `scenario-format`: the `plpgsql` option and its engine, `module_material:`
  in both its forms (6.2), and the module's faults' `requires_option`
  (5.2).
- The shop's sales reporting purpose's `gm.md`: its module files in
  the material table (6.2).
- `game-master-setup`: choosing the module (the brief's request or the
  GM's choice), the fixture's faults, the exporter's database.
- `scenario-document`: the module listed with the node's options.
- `network-overview`: unchanged (options are not on the overview).
- `formats.md`, `bricks-and-faults.md` (the module's faults and their
  families), `concept.md`'s glossary (section 4's terms).
- The `postgres` brick's `brick.yaml`, `docs/gm.md` (an "option
  plpgsql" section) and `docs/player.md` (section 8.4).
- The `postgres-exporter` brick's documentation, and the Grafana
  dashboard's.
- The game assistant's two definitions (section 12); its Claude Code
  settings and OpenCode's permissions unchanged.
- v1.1's master spec: a status note pointing at section 9, at v1.4's
  merge.

## 16. Grounding: the existing system

Read at the research's start (`dev` `6578d4b`), and again on
2026-12-09 after v1.3's merge (`dev` `999183aa`), which changed the
points marked "(v1.2, v1.3)".

- **The `postgres` brick** installs PostgreSQL 19 from PGDG, pgBadger,
  pgCluu, `pg_cron` and pgaudit (pinned, installed in every image,
  turned on by a seed only). `auto_explain` ships with the server.
  `pg_stat_statements` is created at initdb and preloaded by a seed.
- **The players' role on a self-hosted node is `dba`, a superuser**:
  creating and replacing functions, setting `track_functions`, loading
  `auto_explain` and creating extensions are already open to them.
- **The `postgres` brick is at 0.8.0** (v1.2, v1.3): engines 19,
  current, and 13, legacy, built on demand, with a 13-19 pair image
  for upgrades; the managed mode on 19 only, its floor 17, with v1.3's
  way out (slot functions revoked, replication commands logged, the
  provider's replication lines).
- **Options** are declared by the brick and chosen per node; there are
  two, `monitoring` and `standby_build` (v1.2, v1.3). They change a
  node's setup at start, never its image. Fault definitions already
  carry `requires_option` and `option_absent`.
- **The game assistant** (v1.3) never connects to a database
  (`psql` denied since v0.7) and is denied every `fogbank` write verb,
  v1.3's replication verbs and both password files among them.
- **Managed mode** (v1.1): the master user is not a superuser; its
  `SET` allowlist has no `track_functions`; no untrusted languages, C
  functions or event triggers; the modifiable list and the extension
  allowlist as section 9 recalls.
- **Monitoring**: pgwatch on `basic`; the exporter (postgres_exporter
  0.21.1, in the `postgres-exporter` brick 0.2.2) has one
  data source, no database auto-discovery, and no function statistics.
- **Fake aging** keeps statistics off during the fill, resets them at
  the clean restart, runs `pg_cron` and cron in the tail only, and
  covers routines that pin their path.
- **Faults**: 50 definitions (v1.2, v1.3); injection kinds `seed-file`, `state`,
  `provider`, `parameter`, `topology`; sealed checks judging the state,
  runs or triggers.
- **At risk**:
  - the `postgres` image and every stack test mounting it (one package
    more);
  - the domain loader, which gains `module_material:`, and the
    purposes' material, which the GM copies by hand (no loader);
  - Fogbank's provider vocabulary and the managed mode's lists, which
    v1.1's and v1.3's tests cover;
  - the fixture's ETL path, which the shop's sales reporting purpose
    shares with its existing faults.

## 17. Definition of done

1. **The option**: `postgres` declares `plpgsql`; a node choosing it
   deploys, its module material loaded; a node without it deploys as
   before, with no module material; `gmctl` refuses a fault with
   `requires_option: plpgsql` on a node without the option; the loader
   refuses the option on a node whose engine is not 19.
2. **The brick**: the version after v1.3's (7.1), with plpgsql_check
   (2.12.1, else 2.11.1) in the engine-19 image (7.1); its tests pass, v1.3's managed-mode
   tests among them;
   `CREATE EXTENSION plpgsql_check` succeeds as `dba`, and
   `plpgsql_check_function` reports on the module's functions; the
   seeds' defaults of section 7.2 checked.
3. **The module material** of section 6.3 loads, pins its paths, and
   passes plpgsql_check with no error.
4. **The two faults** of section 11.2: each planted test passes; each
   sealed check fails on the planted state, passes on an edited fix and
   on a created replacement, and fails on a fix that breaks the
   application.
5. **Fogbank**: a request setting `track_functions` is applied and
   `pg_stat_user_functions` fills; a request enabling plpgsql_check is
   applied, and its preload request waits for a reboot; the unpinned
   path fault plants on a managed server.
6. **Monitoring**: the exporter's query returns function and
   subtransaction series with `track_functions` on, none with it off;
   the Grafana panel shows them.
7. **One short fixture scenario played through**, under thirty
   minutes, on a minimal environment, fake-aged: the module on one
   node, the two faults planted, the swallowed exceptions' fix judged
   through the control panel's `run-job`. No real-aging run is a gate
   item.
8. **The game assistant**: its two definitions updated together, its
   deny rules unchanged; a check shows it writes the SQL that reads a
   function's code, drafts a fix from a body a player shows it, with
   the reminder that body's content calls for, and declines to run the
   fix and to submit either managed request.
9. **Security**: section 14's checks done, `.tech` up to date.
10. **The specs, skills and documents** of section 15 updated.

## 18. Deferred, settled, and left to the build

**Deferred**:

- untrusted languages, orafce, dblink, and their traps;
- a full scenario built around server-side code;
- tests of the T and R traps, and the two T faults sketched in the
  catalogue;
- the version traps, to upgrade missions;
- pgwatch's function metric.

**Settled with the owner's acceptance of the research's
recommendations (2026-12-02)**:

- **The players' tools**: plpgsql_check (2.11.1 then; the pin, 7.1), not preloaded; no
  plprofiler or pldebugger. The alternative, the players on
  `plpgsql.extra_warnings` and reading alone, was weaker and unlike a
  DBA's kit.
- **Where the code lives**: the existing domains and purposes, landing
  only with the option. A new domain built around server-side code is
  closer to the later full scenario than to this module.
- **v1.2**: the control panel's run-now for short tests; the version
  traps left to upgrade missions; v1.4 stands without v1.2's engines.
- **Fogbank**: `track_functions` modifiable, plpgsql_check allowlisted
  and preloadable, event triggers self-hosted only. Leaving managed
  servers as they are would have left function statistics impossible
  there, which no real provider does.
- **Monitoring**: the exporter query and the Grafana panel, the seeds
  keeping the defaults so the blind spot stays the trap.
- **The opt-in**: a `postgres` brick option, per node as the code is,
  rather than a scenario-level flag, one more format field.

**Confirmed with the approval** (the consolidation's readings of those
rulings, approved on 2026-12-09, D900):

1. **plpgsql_check whatever the option** (5.2, 7.1). The recommendation
   gave it "with the option"; the options model keeps one image per
   brick, options never changing it. The package is therefore in the
   engine-19 image whatever the node's options (engine 19 only: item 2
   below), inert until created, as pgaudit is, and the option governs the
   module material, the documentation and the faults. The alternative,
   an image variant per option, is new machinery for 800 kB.
2. **`module_material:`** (6.2): the one format addition the option
   needs; it takes a purpose's per-part form as well as a domain's file
   (6.2). The faults reuse `requires_option` (item 1 below), so the
   reading's second addition, `option_present`, is not made.
3. **The exporter's reach** (10): its series cover one database, the
   one its data source names.

**Settled at the approval** (raised on 2026-12-09, when v1.3 and v1.2
as built were re-read; settled as recommended):

1. **The fault field** (D901). The fault format already has
   `requires_option` (since v0.5: the fault needs its node to choose
   the option, and `gmctl` refuses it otherwise), which is what
   `option_present` was meant to add. The module's faults declare
   `requires_option: plpgsql`, and no new field (5.2, 11.2, 15, 17
   item 1). Rejected: `option_present` as an alias, two names for one
   check.
2. **The legacy engine** (D902). Since v1.2 the brick has two engines,
   19 and 13 (13 on demand, and a 13-19 pair image for upgrades).
   plpgsql_check is in the engine-19 image only, and the loader refuses
   the `plpgsql` option on a node whose engine is not 19, the module's
   target; a module on 13 comes with the version traps, in an upgrade
   mission (5.2, 7.1, 17 items 1 and 2). Rejected: plpgsql_check for 13
   as well, which the module's tests would not cover.

**Not taken**: a further catalogue row, audit triggers on a
logical-replication target's unpublished tables, was offered with the
approval and not taken up (D900); section 13's "by logical replication"
point stands as the module's only word on it.

**Left to the build**:

- **How the exporter's query is carried**: postgres_exporter 0.21.1's
  custom-query file if that release still supports one, otherwise
  another carrier; checked when the chunk starts, with the
  security-advisor if it adds a dependency.
- **The unpinned path fault and the fill** (11.4): planted where the
  fill never runs its function, or the effect documented in the fault's
  definition; the build chooses by where the function is called.
- **Which definer function the unpinned path fault degrades** (6.3):
  the portal's existing API or a wrapper in the module material.
- **The scheduler and `CALL`**: whether the scheduler runs `CALL`
  outside an explicit transaction, which a committing procedure needs,
  was not checked; to check before a scenario relies on a scheduler job
  calling one.
- **A sealed check calling a function as an application role**
  (11.2): `gm_check` cannot today; the build chooses the mechanism
  (a grant to `gm_check`, or judging the application's own calls)
  when it writes the definer fault's check.
