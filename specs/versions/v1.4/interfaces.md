# v1.4 — Interfaces (captures W1 to W3)

Status: v5 (2026-12-21): O383 ruled (a) (spec D914): §1.5's key is on
wherever the function panel is seeded, module or not. v4 (2026-12-21): §2.4 states chunk 6 as built (spec D911,
D912): the definer planting's `TEMPORARY` grant and its check's exit 2,
the ETL fault's `node` parameter and `scheduler` in `applies_to`, its
bad rows' ids, the overlays' dropped instances and test-time data file.
v3 (2026-12-21): O384 ruled (a) (spec D910): §2.1 has no
customers' audit trigger. v2 (2026-12-21): capture W2 (§2) recorded at
wave 2's start, before any code (spec D907–D909); chunks 5, 6 and 3
build to it. v1
(2026-12-21): capture W1 (§1), spec D905, D906; O383 open.

The [master spec](master-spec.md) and its companions win on behaviour.
This document fixes what they leave to the build: the names, keys,
types, paths, commands and texts that chunk owners share without seeing
each other's code. Nothing here is a chunk's to change. A change is a
plan revision, made by spec-writer. Code cites it as "capture W1
§1.<n>" (or W2 §2.<n>).

It was read against `dev` `5620782d` (the wave branch's base):
`bricks/postgres/brick.yaml` (`engines:`, `options:`),
`bricks/postgres/Dockerfile` (its package arguments, the pair's),
`gm-entrypoint` (`OPTIONS_KNOWN`, step 3), `bricks/postgres/docs/player.md`
(its level-2 sections), `tools/gm/model.py` (`_check_node`,
`_check_engine_pin`, `_check_node_options`, `brick_options`,
`check_domain_dir`, `check_purpose_dir`, `_domain_sql_files`,
`_check_security_definer`, `data_file_creates`, `base_part`,
`_check_purpose_jobs`), `tools/gm/inject.py` (`composed_plan`,
`ComposedPlan`, `composed_steps`, `run_file`, `LoadResult`),
`tools/gm/localimpl.py` (`node_options`, `documented_bricks`,
`brick_doc_configs`, `fogbank_state_file`), `tools/gm/render.py` (the
brick pages' fit check, the files render writes), the
`postgres-exporter` brick (`exporter-conf`, the Dockerfile's
`--help` checks, `docs/player.md`), postgres_exporter 0.21.1's
`--help` run from the image `postgres-exporter:0.2.2` (2026-12-21), the
`grafana` brick's `companion/postgresql.json` and `companion:` rule,
and the purpose `shop-sales-reporting` (its material, its runner's
`jobs.yaml` and `queries.yaml`).

## 1. Capture W1 (wave 1)

### 1.1 `postgres` 0.9.0: the option, the package, the marked section (chunk 2)

**The option** in `brick.yaml`'s `options:`, after `standby_build`:

```yaml
  - name: plpgsql                   # v1.4 (chunk 2; capture W1 §1.1): the PL/pgSQL module;
                                    #   engine 19 only (the loader, §1.2); changes nothing at
                                    #   start: the module material (§1.4), the player doc's
                                    #   marked section (§1.4) and the faults' requires_option
    brings: {secrets: [], roles: []}
    docs: docs/gm.md#option-plpgsql
```

No other key: the engine rule is the loader's (§1.2), not a field of
the option (spec D905). `docs/gm.md` gains `### Option \`plpgsql\``
under Configuration, beside the other two.

**The entrypoint**: `OPTIONS_KNOWN="monitoring standby_build plpgsql"`,
its comment saying that `standby_build` and `plpgsql` change nothing
there. A node with `GM_OPTIONS=plpgsql` starts as one without; an
unknown option still dies (step 3, unchanged).

**The package**:

- `Dockerfile`: `ARG PLPGSQL_CHECK_PACKAGE=` (empty by default),
  installed as `"postgresql-${PG_MAJOR}-plpgsql-check=${PLPGSQL_CHECK_PACKAGE}"`
  in the same `apt-get install` as `pg_cron` and pgaudit, only when
  non-empty (`${PLPGSQL_CHECK_PACKAGE:+...}`, as `pgcluu`); when
  non-empty the build checks `dpkg-query -W -f '${Version}'` equals it.
- Engine 19's `source.packages` gains
  `PLPGSQL_CHECK_PACKAGE: "2.12.1-1.pgdg13+1"` (G3, cleared
  2026-12-21; 2.11.1-1.pgdg13+1 the fallback). Engine 13's does not list
  it, so the 13 image is built with it empty.
- The pair image: `ARG PAIR_PLPGSQL_CHECK_PACKAGE=` is declared (the
  pair build passes engine 19's packages as `PAIR_<NAME>`) and never
  installed, as `PAIR_PG_CLUU_PACKAGE`; the 13-19 image carries no
  plpgsql_check (D902).

**The player doc's marked section** (`docs/player.md`), the one
mechanism by which a brick's player page shows a section only in a game
that chooses an option:

```markdown
<!-- gm-option plpgsql -->
## Server-side code

...
<!-- /gm-option plpgsql -->
```

- Each marker is a whole line, exactly `<!-- gm-option <name> -->` or
  `<!-- /gm-option <name> -->`, `<name>` an option the brick declares;
  outside code fences; an opening line is closed by its own closing
  line before another opens (no nesting).
- In `postgres` 0.9.0 the one marked section is `## Server-side code`,
  placed between `## Query statistics` and `## Scheduled jobs`, the
  markers enclosing the heading and its whole body and nothing else.
  Its text is chunk 2's (master spec 8.4: the tools of 8.1 and 8.2,
  generically; no query pointing at a fault).
- How the served page drops it: §1.4.

### 1.2 The loader's engine refusal (chunk 1a)

- `model.py` gains
  `OPTION_ENGINES = {("postgres", "plpgsql"): ("19",)}`: a brick's
  option that runs on those engines only. `_check_node_options`, after
  its declared-option check, refuses an option of that table on a node
  whose engine (the `Definition`'s `engine`, the default filled in by
  `_check_engine_pin`, which runs first) is not listed, or which pins a
  `pair`.
- Its messages:
  - `scenario.yaml: nodes[<name>].options: plpgsql runs on engine 19 only (master spec 5.2), but the node runs engine 13`
  - `scenario.yaml: nodes[<name>].options: plpgsql runs on engine 19 only (master spec 5.2), but the node runs the pair image 13-19`
- A managed server (`provider.kind: managed-db`) is engine 19 and may
  choose the option; nothing else is added for it.
- The faults: `requires_option: plpgsql` uses the existing check
  (`gmctl` refuses the fault on a node not choosing the option); chunk
  1 tests it with this option. No new field (D901).

### 1.3 `module_material:` in both forms (chunk 1a)

`model.py` gains `MODULE_OPTIONS = ("plpgsql",)`: the keys
`module_material:` may hold. An unknown key is refused:
`<label>: module_material.<key>: not a module (plpgsql)`.

**A domain** (`domain.yaml`, optional):

```yaml
module_material:                    # optional: the domain's module code (v1.4 master spec 6.2)
  plpgsql: data/plpgsql.sql         # run on a node choosing the option, after the derivations
```

- The value is one path, inside the domain folder, ending in `.sql`,
  naming a file that exists (else `missing file (domain.yaml
  module_material.plpgsql)`, as the other keys).
- **Refused on a domain with `databases:`** (`module_material: a domain
  with databases: has no module material yet; one file runs in one
  database`): v1.4's material is the shop's, one database. A per-database
  form is later, added when a scenario first needs it.
- The file is one of `_domain_sql_files`, so the `SECURITY DEFINER`
  check (a pinned path) applies to it: the healthy baseline.
- **The file creates no role and no database**: `check_domain_dir`
  refuses a line `data_file_creates` reads as either
  (`<file>:<line>: the module material creates no role or database
  (master spec 5.2); its grants go to the domain's roles`). It grants to
  roles the schema creates, and sets its routines' owners itself, as the
  load does.

**A purpose** (`purpose.yaml`, optional):

```yaml
module_material:                    # optional: the purpose's module code (v1.4 master spec 6.2),
  plpgsql:                          #   copied by the GM, never loaded (its gm.md says where)
    target: material/target/plpgsql.sql    # a database part: appended to its node's data file
    runner: material/runner/plpgsql.yaml   # a runner part: merged into its jobs.yaml, queries.yaml
```

- Each key is a part the purpose's `parts:` declares whose base part
  is `source`, `target` or `runner` (`source_<w>` and `runner_<w>`
  included); a consumer, receiver, api or undeclared part is refused
  (`module_material.plpgsql.<part>: not a database or runner part of
  the purpose`).
- A database part's file ends in `.sql`, and gets the domain file's
  two checks (the pinned path; no role, no database). A runner part's
  file ends in `.yaml` and is a mapping holding only `jobs:` (a list,
  each entry in the runner's `jobs.yaml` form) and `queries:` (a
  mapping, each entry in `queries.yaml`'s form), at least one of them.
  The loader checks that shape only; the GM merges the entries.
- **A module job is not listed in the purpose's `jobs:`**: that list is
  checked against every scenario's runner (`_check_purpose_jobs`), with
  or without the option. A module job uses a connection the runner's
  schedule already has, and moves no data the purpose's `data_moved`
  does not already cover: it works on data its part holds, so the
  scenario's data register is the same with or without the module
  (capture W2 picks the job within this).
- The placement rule stays the GM's (master spec 6.2: the database
  part's node governs), written in the purpose's `gm.md` and the setup
  skill; no loader reads a purpose's module material.

**The templates** (chunk 1): `domain.yaml` and `purpose.yaml` carry the
keys as above; `scenario.yaml`'s node `options:` comment names
`plpgsql` beside `monitoring` and `standby_build`, engine 19 only.

### 1.4 The composed load and the served player page (chunk 1b)

**Where the composed load runs a domain's file**:

- `ComposedPlan` gains `modules: list` (`[FileRun]`). `composed_plan`,
  for each domain of `composition.yaml`'s `order` whose `domain.yaml`
  has `module_material.plpgsql`, adds
  `FileRun(f"{did} {rel}", node, database, keys + [path])` (the keys as
  its load gets them) when the node of its one location chooses
  `plpgsql`, and nothing otherwise. A domain at several locations is
  refused (as in §1.3). The file goes through `_check_connected`.
- **How it learns the node's options**: from the scenario as loaded
  for the game (`scenario.nodes`, `localimpl.node_options(node)`),
  never from a container.
- `composed_steps` runs them **after every derivation and before the
  first history**: the derivations' loop and the histories' loop are
  split, the modules run between them in domain order, through
  `run_file` (as `postgres`, unseen, with the psql variables and, in a
  fake game, the clock), after the read policies (step 2c). So the
  domain's schema, load, partner files, cron file and derivation have
  all run, and no load or derivation fires a module trigger.
- `LoadResult` gains `modules: list` (`[(domain, node, database)]`),
  shown as `  <node>/<db>: <domain>'s module material (plpgsql), unseen`
  after the derivations' lines. A restart that reloads (no snapshot)
  runs them as `load-data` does.

**How the served page drops the marked section**:

- `localimpl.brick_doc_configs(scenario, game_id, playground)` (the
  playground added; both callers, the implementation and render's fit
  check, have it). A brick whose `docs/player.md` holds no marker keeps
  its config as today, its `file` the source. A brick whose page holds
  a marker gets `file: local/<playground>/brick-docs/<brick id>.md`
  (`BRICK_DOCS_DIR = "brick-docs"`); the config's name, path, owner and
  mode are unchanged.
- `localimpl.brick_doc_text(scenario, brick)` gives that file's text:
  the source with every marker line removed, and each marked section
  removed whole unless a node of the scenario whose brick is that brick
  chooses the section's option. Render writes it with the other
  rendered files (beside the Fogbank state file), at every render.
- A marker that is malformed, unclosed, nested or names an option the
  brick does not declare is a `GmError` at fit naming the file and the
  line (`docs/player.md:<line>: ...`).
- So a game with the option serves the section without its markers,
  a game without it serves neither, and every brick and game before
  `postgres` 0.9.0 serves the source as before.

### 1.5 The exporter's function query and the Grafana panels (chunk 4)

**The carrier**: postgres_exporter 0.21.1's custom-query file,
`--extend.query-path`, still listed by its `--help` (marked
"DEPRECATED"; read 2026-12-21 from `postgres-exporter:0.2.2`). No
package and no binary is added: G3's chunk-4 part does not arise. The
Dockerfile's `--help` checks gain `--extend.query-path=`, so an
exporter release that drops it fails the build; the other carrier is
then a plan revision. The stack test proves the query runs beside the
collectors (the legacy path still executing in 0.21.1).

- The file: `/usr/local/lib/gm/queries-functions.yaml`, in the image
  (`rootfs/`), root-owned `0644`, listed in `brick.yaml`'s
  `protected_files`. `postgres-exporter` 0.3.0.

**The switch**, in `exporter.conf`:

| Key | Values | Default |
|---|---|---|
| `FUNCTION_STATS` | `on` or `off` | `off` (absent) |

- `exporter-conf` knows it beside `DATA_SOURCE_URI`, `DATA_SOURCE_USER`
  and `COLLECTORS` (the "known:" text names all four); any other value
  is a problem: `line <n>: FUNCTION_STATS is not on or off`.
- `run` appends `--extend.query-path=/usr/local/lib/gm/queries-functions.yaml`
  when `on`, and nothing when `off` or absent, so a game whose file
  has no key runs the exporter exactly as 0.2.2. The starting line
  adds `function statistics: on|off`.
- The exporter's `docs/player.md` documents the key in its
  `exporter.conf` table, generically ("function and subtransaction
  statistics"); the GM's `docs/gm.md` says what it adds.

**The queries and the metric names the panels read** (namespaces and
columns fixed; the SQL is the chunk's within them):

| Metric | Type | Labels | From |
|---|---|---|---|
| `pg_stat_user_functions_calls_total` | counter | `schemaname`, `function` | `pg_stat_user_functions.calls` |
| `pg_stat_user_functions_seconds_total` | counter | same | `total_time / 1000` |
| `pg_stat_user_functions_self_seconds_total` | counter | same | `self_time / 1000` |
| `pg_subtrans_waits_backends` | gauge | `wait_event` (`SubtransSLRU`, `SubtransBuffer`) | backends in `pg_stat_activity` with `wait_event_type = 'LWLock'` and that event, 0 when none |
| `pg_stat_slru_subtransaction_blks_hit_total` | counter | — | `pg_stat_slru`, the subtransaction row |
| `pg_stat_slru_subtransaction_blks_read_total` | counter | — | same |
| `pg_stat_slru_subtransaction_blks_zeroed_total` | counter | — | same |
| `pg_stat_slru_subtransaction_blks_written_total` | counter | — | same |

- `function` is the name with its identity arguments
  (`funcname || '(' || pg_get_function_identity_arguments(funcid) || ')'`),
  so overloads stay apart; the function query keeps the top 20 by
  `self_time`, bounding the series. Each query is `master: true`.
- The subtransaction row is matched as `lower(name) IN
  ('subtransaction', 'subtrans')` (17's name and the older one); the
  stack test checks both wait events exist in 19's `pg_wait_events`.
- With `track_functions = none` the function query returns no row, so
  the function series are absent; the other two always report.

**The panels**, in the `grafana` companion's `postgresql.json`
(`grafana` 0.5.0, or the minor after v1.2.1's if that lands first),
after panels 2 to 5, one row at `y: 23`:

| id | Title | Expression | gridPos |
|---|---|---|---|
| 6 | Functions: self time per second, top 10 | `topk(10, sum by (schemaname, function) (rate(pg_stat_user_functions_self_seconds_total[5m])))` | `{h: 9, w: 12, x: 0, y: 23}` |
| 7 | Subtransactions: waiting backends and SLRU reads | `sum by (wait_event) (pg_subtrans_waits_backends)`; `rate(pg_stat_slru_subtransaction_blks_read_total[5m])` on a right axis | `{h: 9, w: 12, x: 12, y: 23}` |

- Two panels, not one: the series have three units (spec D906).
- **No panel text names `track_functions`** or says why panel 6 is
  empty: its emptiness is the trap's evidence (master spec 10). The
  grafana brick's `docs/gm.md` says it.
- Wherever a game seeds this companion with panels 6 and 7, module or
  not, the setup skill turns the exporter's `FUNCTION_STATS` on, so
  panel 6 fills once the players turn function statistics on (spec
  D914, chunk 7). The key's default stays `off` in the brick.

### 1.6 Who builds what

| Section | Built by | Read by |
|---|---|---|
| §1.1 | chunk 2 | 1 (the option's name, the markers), 3 (Fogbank leaves the image alone), 7 |
| §1.2 | chunk 1a | 6 (the faults' `requires_option`), 7, 8 |
| §1.3 | chunk 1a | 5 (the material's form), 6, 7 |
| §1.4 | chunk 1b | 5, 8 (the fixture's load and page) |
| §1.5 | chunk 4 | 7 (the setup skill turns the key on), 8 |

## 2. Capture W2 (wave 2)

Read against `dev` `84524841` (the wave branch's base, wave 1 merged):
the `shop` domain (`domain.yaml`, `data/schema.sql`, `classification.yaml`,
`producers/producer/queries.yaml`), the purpose `shop-sales-reporting`
(`purpose.yaml`, `gm.md`, `material/target/data.sql`, the runner's
`jobs.yaml`, `queries.yaml`, `schedule.yaml`), `tools/gm/inject.py`
(`MODULE_OPTION`, `composed_plan`'s module loop, `_check_connected`,
`check_role_sql`, `composed_steps`, `grant_sql`, `virtual_sql`),
`tools/gm/model.py` (`MODULE_OPTIONS`, `OPTION_ENGINES`, the Fogbank
lists, `modifiable_setting`, `_extension_enabled`), `tools/gm/managed.py`
(`check_setting`, `_apply`, `set_param`'s and `enable_extension`'s
texts, `CREATE_NEEDS_PRELOAD`, `EXTENSION_GRANTS`), `tools/gm/governance.sh`
(its readings), the scheduler's `fill.py` (`COVER_SQL`) and `docs/gm.md`
(`run-job`, sessions in autocommit), the `postgres` brick's
`gm-entrypoint` (`gm_check`'s grants, `FOGBANK_SET_PARAMETERS`, the
`monitoring` role) and `docs/gm.md` ("The role `gm_check`"),
`tools/tests/fault-engines-test.sh` (`prepare`, the groups),
`tools/tests/planted.py`, `tools/tests/provider-faults-test.sh`,
`tools/tests/fixtures/fixture-fogbank` (its managed `db`, its
`planted/merge.py`), `scenarios/tarnbeck-outdoor-campaign` (`db`,
`reporting`, `bi`, `data/`), the faults `purpose-day-boundary-wrong-zone`
and `purpose-etl-role-expired`. Run on the image `postgres:0.9.0`
(engine 19), 2026-12-21: plpgsql_check 2.12.1 preloaded alone
(`shared_preload_libraries = plpgsql_check`, without `plpgsql`), the
extension created and the profiler turned on; as a non-superuser,
`plpgsql_check_function`, `plpgsql_check_profiler` and the profiler's
tables run, the tracer refused until the superuser-only
`plpgsql_check.enable_tracer`; the extension's script revokes nothing.

### 2.1 The shop's module file (chunk 5)

`domains/shop/data/plpgsql.sql`, declared as
`module_material: {plpgsql: data/plpgsql.sql}` in `domain.yaml`.

- It opens with `SET ROLE shop;` and ends with `RESET ROLE;`, so its
  objects are `shop`'s, as the schema's are. No `\connect`: the composed
  load runs it in the shop's database (`_check_connected`); a
  data-file scenario's GM appends it right after the shop's `load.sql`,
  where the session is in that database.
- **No column `DEFAULT` reads the clock**; each body calls `now()`
  unqualified. The fill's cover (`fill.py`'s `COVER_SQL`, master spec
  11.4) puts `gm_vclock` before `pg_catalog` in a pinned routine's
  path, so the triggers date their rows in virtual time; a default is
  bound to `pg_catalog.now()` at `CREATE` (`virtual_sql` qualifies it
  so) and would stamp the real clock in a fake game.
- Every routine: `REVOKE EXECUTE ... FROM PUBLIC`, then its one grant
  (none for a trigger function: a trigger fires without `EXECUTE`).

| Routine | Language | Security | `SET` | Owner | `EXECUTE` to |
|---|---|---|---|---|---|
| `public.orders_touch_updated_at()` `RETURNS trigger` | plpgsql | invoker | `search_path = public, pg_temp` | `shop` | nobody |
| `public.orders_log_status()` `RETURNS trigger` | plpgsql | definer | `search_path = public, pg_temp` | `shop` | nobody |
| `public.order_customs_status(integer)` (§2.3) | plpgsql, `STABLE` | definer | `search_path = public, pg_temp` | `shop` | `shop_app` |
| `public.order_backlog()` (§2.3), guarded | plpgsql, `STABLE` | definer | `search_path = public, pg_temp` | `shop` | `monitoring` |

- **`orders_touch_updated_at`**, `BEFORE UPDATE ON orders FOR EACH ROW`:
  `NEW.updated_at := now()` only when the statement left it unchanged
  (`NEW.updated_at IS NOT DISTINCT FROM OLD.updated_at`). The producer's
  updates set `updated_at` themselves (`queries.yaml`, the status update
  and the noon invoicing), so their rows, the hourly roll-up's watermark
  and R1 are what they were.
- **`orders_log_status`**, `AFTER UPDATE OF status ON orders FOR EACH ROW
  WHEN (OLD.status IS DISTINCT FROM NEW.status)`: one row in
  `public.order_status_history (order_id integer NOT NULL, old_status
  text, new_status text NOT NULL, changed_by text NOT NULL, changed_at
  timestamptz NOT NULL)`, indexed on `(order_id, changed_at)`, no
  foreign key (orders are archived away); `changed_by` is
  `session_user` (the writer's login, not the definer); `SELECT` to
  `shop_reports`, which reads every business table. Definer, so the
  writers need no `INSERT` on the history.
- The history holds no personal or customer-linked data (an order id,
  two statuses, a role name, a time): it stays out of
  `classification.yaml`, which describes the shop every game has, and the
  data register is the same with or without the module.
- **No customers' audit trigger** in v1.4 (spec D910, master spec 6.3):
  a row naming a customer is `customer-linked` by the domain's own
  classification, so its table would sit outside the register (a false
  finding) or inside it in every game. It comes with the first scenario
  that needs it, with its register entries.

### 2.2 The sales reporting purpose's module material (chunk 5)

Declared in `purpose.yaml`:

```yaml
module_material:
  plpgsql:
    target: material/target/plpgsql.sql
    runner: material/runner/plpgsql.yaml
```

`jobs:` and `data_moved:` are unchanged (§1.3); `gm.md`'s material table
gains a row per file ("after `material/target/data.sql` in the target
node's data file, on a node choosing `plpgsql`"; "merged into the
runner's `jobs.yaml` and `queries.yaml` when the target's node chooses
it").

**The target file** `material/target/plpgsql.sql`:

- It opens with `\connect reporting` (the GM adapts the name with
  `data.sql`'s), so it stands wherever the GM appends it after
  `data.sql`; `SET ROLE reporting` for its schema, tables and function,
  `RESET ROLE` for the foreign table (as `data.sql`: `reporting` has no
  `USAGE` on `shop_db`) and the grants after it.
- **The landing area**: schema `stg` (owner `reporting`) and
  `stg.order_lines (line_id bigint PRIMARY KEY, order_id integer,
  product_id integer, category text, quantity integer, line_total
  numeric(10,2), created_at timestamptz, landed_at timestamptz NOT NULL,
  loaded_run bigint REFERENCES rpt.etl_runs (id))`, the landed columns
  nullable (landed as found), with a partial index on `line_id WHERE
  loaded_run IS NULL`.
- **The published table**: `rpt.product_sales_daily (day_local date,
  product_id integer, category text NOT NULL, units integer NOT NULL
  CHECK (units >= 0), revenue numeric(14,2) NOT NULL CHECK (revenue >=
  0), run_id bigint NOT NULL REFERENCES rpt.etl_runs (id), PRIMARY KEY
  (day_local, product_id))`.
- **The source**: `src.order_line_details (id bigint, order_id integer,
  product_id integer, quantity integer, line_total numeric(10,2),
  created_at timestamptz) SERVER shop_db OPTIONS (schema_name 'public',
  table_name 'order_lines')`, owner `postgres`, `SELECT` to `bi_etl`;
  `src.products` as `data.sql` has it.

| Routine | Language | Security | `SET` | Owner | `EXECUTE` to |
|---|---|---|---|---|---|
| `rpt.load_product_sales()` `RETURNS bigint` | plpgsql | invoker | `search_path = pg_catalog, pg_temp` (every name qualified, as `rpt.close_day()`) | `reporting` | `bi_etl` |

**What it does**, healthy:

1. one `rpt.etl_runs` row, job `load-product-sales`, `started_at`
   `clock_timestamp()`, `watermark` the end of the day it lands;
2. **lands** yesterday in `rpt.business_settings`' zone (cut as
   `rpt.close_day()` cuts it): the lines of `src.order_line_details`
   whose `created_at` falls in it, their `category` from `src.products`,
   `INSERT ... ON CONFLICT (line_id) DO NOTHING`;
3. **loads** every landed row with `loaded_run IS NULL`, whatever its
   day, in `line_id` order, one at a time: upserted into
   `rpt.product_sales_daily` at its local day (`created_at` in the zone)
   and product (`units` and `revenue` added, `category` and `run_id`
   set), then marked `loaded_run`;
4. the run row's `finished_at`, `rows_read` (lines landed) and
   `rows_written` (lines loaded); returns the lines loaded.

**No exception handler**: a row the table refuses (a `NULL` category, a
negative quantity) fails the call, the run's one transaction rolls
back, and the job's run ends `result=error`. Run again the same day, it
lands nothing new and loads only what is unloaded.

**Grants**: `bi_etl` `USAGE` on `stg`, `SELECT, INSERT, UPDATE` on
`stg.order_lines` and `rpt.product_sales_daily`; `bi_reader` `SELECT` on
`rpt.product_sales_daily`. It reads only `internal` columns
(`order_lines`', `products`'), through `bi_etl`'s existing mapping to
`shop_etl` (no new reach for governance's G3), and writes nothing
personal.

**The runner file** `material/runner/plpgsql.yaml`:

```yaml
jobs:
  - name: load-product-sales
    key: products.load
    connection: reporting
    at: "15 2 * * *"
queries:
  products.load:
    sql: SELECT rpt.load_product_sales()
```

- `run-job load-product-sales` runs it (the panel's `run-job {job}`
  takes the job's name; the key is the repository's).
- No `transaction:`: the scheduler's sessions are in autocommit, so
  the statement is its own transaction.
- 02:15 scenario time, after the close (01:30). The fill runs it at its
  virtual 02:15 each night; the function's pin is under the cover.
- It uses the `reporting` connection the schedule already has, as
  `bi_etl`, and moves no personal data (§1.3).

### 2.3 The definer function the fault degrades; the monitoring wrapper (chunk 5)

**The fault's function** is a definer wrapper in the shop's module file,
not the portal's API: the fixture carries the shop and not the portal
(chunk 8), and the managed test needs one schema to load (§2.4). No
folder of `vet-portal` changes.

- `public.order_customs_status(p_order_id integer) RETURNS TABLE
  (ack_status text, ack_reference text, acked_at timestamptz)`: the web
  shop's order page shows an export order's latest answer from the
  customs gateway without `shop_app` reading `customs_outbox`, whose
  `payload` is personal, or `customs_acks`. Its body names
  `customs_outbox` and `customs_acks` unqualified, as the domain's code
  does under a pinned path; with no export declarations purpose the
  tables are empty and it returns no row.
- **Called by nothing the fill runs**: no producer stream, no job, no
  crontab. The application calling it is `shop_app` (the web shop); the
  sealed check stands in for that call (§2.4).

**The monitoring wrapper**: `public.order_backlog() RETURNS TABLE
(status text, orders bigint, oldest_placed_at timestamptz)`, the orders
not yet invoiced per status, for an operations dashboard reading as
`monitoring` (`pg_monitor`, no table). **The guard**: created only where
the role `monitoring` exists (the option `monitoring` creates it at
initdb, before any load), by psql's own conditional, so the body stays
static for plpgsql_check:

```sql
SELECT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'monitoring') AS shop_has_monitoring \gset
\if :shop_has_monitoring
CREATE FUNCTION public.order_backlog() ...;
REVOKE EXECUTE ON FUNCTION public.order_backlog() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.order_backlog() TO monitoring;
\endif
```

### 2.4 The two faults (chunk 6)

**Calling a function as the application's role** (master spec 11.2,
18):

- **The fault's own injection grants it**:
  `GRANT <role> TO gm_check WITH INHERIT FALSE, SET TRUE` (engine 19;
  the form exists from 16), run as `postgres` by the fault's state
  script beside its other changes. `gm_check` gains no privilege in its
  own sessions, only `SET ROLE <role>`. `gm-entrypoint` re-applies
  `gm_check`'s grants at every start and revokes none, so the grant
  survives a restart and the snapshot.
- **No load-time grant**: `inject.check_role_sql` is unchanged. It runs
  only on the composed load's reading nodes and is reset after, and a
  data-file game (the `campaign` group, the managed test) never runs it.
- **The call**, through `check-psql`, in one transaction the check rolls
  back: `SET LOCAL ROLE <role>`; `SET LOCAL search_path` to the role's
  own setting in that database (`pg_db_role_setting`: role and database,
  then role, then database), else the server's; `SELECT * FROM <call>`;
  `ROLLBACK`. The name resolves as the application's call does, so a
  replacement created in any form is judged like an edited function. A
  membership gone (a player revoked it) is exit 2, `cannot judge`,
  never a verdict.
- **Seen by the players**: `\drg` shows `gm_check` may `SET` to
  `shop_app`. It names the application's role, not the function; the
  fault's `gm.md` says so (master spec 6.4).
- **The state is judged by behaviour as well** (built in chunk 6): in a
  second transaction rolled back, as the role on its own path, the
  check creates temporary tables `customs_outbox` and `customs_acks`
  (the names the function reads), filled for order ids 0 to 99 and
  granted to `PUBLIC` (the definer's owner is another role, as an
  attacker's `GRANT` would make them), and runs the call again. A
  function that reads them is captured (`pg_temp` is searched first
  unless the path places it last). Exit 0: the call works and reads no
  temporary table; 1: the call fails, or reads them; 2, `cannot judge`:
  no membership, `TEMPORARY` revoked from `PUBLIC`, or no connection.
  A player who revokes either leaves the check unable to judge, never
  a verdict (spec D911).

**`pg-definer-path-unpinned` against the fill** (master spec 11.4):
`public.order_customs_status(integer)` is run by nothing the fill runs
(§2.3), so its unpinned version never reads the fill's session path:
11.4's first case. `aging.fake: {support: supported, plant_in: any}`,
`history: [{kind: none}]`; nothing more to document. While pinned it is
under the cover like any routine, and restored.

**`pg-definer-path-unpinned`**:

- `injection.kind: state` (the membership needs a script; a seed-file
  fault runs none), `inject/10-unpin.sh`: `ALTER FUNCTION {FUNCTION}
  RESET search_path`, `GRANT CREATE ON SCHEMA public TO PUBLIC`,
  `GRANT TEMPORARY ON DATABASE {DATABASE} TO PUBLIC`, the membership.
  The `TEMPORARY` grant restates PostgreSQL's own default (on every
  engine, 19 included), in case a data file revoked it; the shadow
  tables of the check need it. It leaves the database's ACL explicit
  (`\l` shows `=Tc/postgres` where it showed none): the one trace
  beyond master spec 11.2's two changes and the membership (spec D911).
- `applies_to`: `postgres` `0.9.0`, `engines:` 19, a self-hosted node
  and a `managed-db` server alike (master spec 11.2);
  `requires_option: plpgsql`.
- Parameters:

| Parameter | Default | What |
|---|---|---|
| `function` | `public.order_customs_status(integer)` | the definer function |
| `call` | `order_customs_status(0)` | what the application runs, resolved through its path |
| `role` | `shop_app` | the application's role |
| `database` | `shop` | the database holding it |

**`pg-etl-swallowed-exceptions`**:

- `injection.kind: state`, `inject/10-swallow.sh`, run on the target's
  node: `rpt.load_product_sales()` replaced by its degraded body (each
  line in a block of its own ending `WHEN OTHERS THEN NULL`), and the
  bad rows inserted into `stg.order_lines` with `loaded_run` `NULL`.
  **The bad rows sit in the function's source, the landing table**, on
  the target's node: a fault plants on one node, and the purpose's
  source (`shop`) is another node wherever the target has its own
  (`campaign`). They are category-less lines (as if the shop sold a
  product not yet categorised), a few days old, one a day, one shop
  product each, with ids from 9000000001; the check knows them by that
  range. The degraded handler leaves the rows it swallows unmarked, so
  a fixed function's next run loads them or fails loudly.
- `applies_to`: `postgres` `0.9.0`, `engines:` 19, self-hosted, and
  `scheduler` `0.6.0`, the runner's brick (the loader requires the brick
  of the node the sealed check runs on; spec D912);
  `purposes: [shop-sales-reporting]`; `requires_option: plpgsql`;
  `aging.minimum: 0m` (the handler and the lines are state at once),
  `aging.fake: {support: supported, plant_in: any}`,
  `history: [{kind: none}]`; precondition: the target node's
  `pg_hba.conf` admits `gm_check` from the game network.
- `sealed_check: {"on": runner, judges: runs}`, reading the job's runs
  with `check-runs` and the target with `check-sql` as `gm_check` (no
  call as a role), on the node `{NODE}`; it never runs a job. The run
  judged is the latest `phase=end` of `{JOB}` since `CHECK_SINCE`.
  Exit 0 (fixed): it ended ok with every landed line loaded and
  published, the planted ones included, or it ended in an error with
  its sqlstate (master spec 11.2's "fails loudly": the lines wait for
  the next run). Exit 1 (present): it ended ok with a landed line
  unloaded, a planted line gone, or the published units or revenue
  differing from the lines marked loaded. Exit 3 (too soon): no run
  since, `remaining=` to the job's next time. Exit 2: cannot judge.
- Parameters:

| Parameter | Default | What |
|---|---|---|
| `function` | `rpt.load_product_sales()` | the ETL function |
| `node` | `reporting` | the purpose's target node, holding the function and the landing table; the check's `check-sql` host (spec D912) |
| `database` | `reporting` | the target database |
| `runner` | `bi` | the runner node (the check's `"on"`) |
| `job` | `load-product-sales` | the module job `run-job` runs |
| `bad-rows` | `3` | how many, 1 to 9: category-less lines `rpt.product_sales_daily` refuses, ids from 9000000001 |

**The overlays**:

- `fault-engines-test.sh` gains the group `module`: source
  `scenarios/tarnbeck-outdoor-campaign`, overlays
  `merge.py@tools/tests/module-faults:pg-definer-path-unpinned,pg-etl-swallowed-exceptions`,
  both faults; engine 19 only (on 13, `fit` refuses the copy). `prepare`
  runs `<dir>/merge.py` for `merge.py@<dir>` (today it runs only the
  copy's `planted/merge.py`).
- `tools/tests/module-faults/merge.py` (new) does the GM's copy: `plpgsql`
  added to `db`'s and `reporting`'s `options:`; the shop's module file
  appended to `data/db.sql`, the target file to `data/reporting.sql`;
  the runner file merged into `nodes/bi/jobs.yaml` and `queries.yaml`;
  then each named fault's overlay (`tools/tests/module-faults/<fault
  id>/`: `scenario.yaml` and `answer-key.yaml` fragments, as
  `planted.py` merges them). The campaign's own fault instances, issues
  and answer-key entries are dropped, the difficulty score following:
  its f5 expires `shop_etl`, which would end the module job's runs, and
  each instance is a minute of the run.
- `tools/tests/module-faults-test.sh` and
  `tools/tests/test_module_faults.py` (new) run each sealed check on
  the four states of Measurements on a live game.
- `provider-faults-test.sh` plants the definer fault, as f5, on
  `fixture-fogbank`'s managed `db` through that fixture's
  `planted/merge.py` (its `nodes:` merge and data files exist): an
  overlay `planted/pg-definer-path-unpinned/` (`gm/scenario.yaml` and
  `gm/answer-key.yaml` fragments) giving `db` `options: [plpgsql]`, the
  database `shop`, and the instance. The data file, the shop's
  `schema.sql` then its module file (no load: the function runs on
  empty tables), is written into the copy's `data/db.sql` by
  `provider-faults-test.sh` at each run, not committed.

**`inject.py`**: `composed_plan` loops over `model.MODULE_OPTIONS` for
the domain's key and the node's option alike; `inject.MODULE_OPTION` is
removed (the wave-1 architect's finding); its test in
`tools/tests/test_coherence.py`. No other change there.

### 2.5 Fogbank: the lists and the texts (chunk 3)

**`model.py`**:

- `MODIFIABLE_SETTINGS` gains `"track_functions"`. Its values are
  PostgreSQL's (`none`, `pl`, `all`); any other is put back by `_apply`
  and refused. It applies by a reload (not in `STATIC_SETTINGS`).
- `EXTENSION_SETTINGS` gains `"plpgsql_check.": "plpgsql_check"`: every
  `plpgsql_check.*` setting, once the extension is enabled or preloaded
  (`_extension_enabled`), `plpgsql_check.enable_tracer` included (its
  context is superuser, so the parameter set is its only way). None of
  them is `log_min_messages` or `log_line_prefix`.
- `PRELOAD_LIBRARIES` gains `"plpgsql_check"`; preloaded alone it works
  (§2 above).
- `EXTENSION_ALLOWLIST` gains `"plpgsql_check"`.
- `NEVER_MODIFIABLE` and `STATIC_SETTINGS` are unchanged, and so is
  `gm-entrypoint`'s `FOGBANK_SET_PARAMETERS`: `track_functions` stays
  off the master user's `SET` allowlist, with no brick change.

**`managed.py`**:

- `enable_extension` adds an extension of `PRELOAD_LIBRARIES` to the
  preload. plpgsql_check is exempt, through a new
  `PRELOAD_ON_REQUEST = ("plpgsql_check",)`: enabling creates it (no
  preload needed) and is applied at once; its preload is a separate
  `set-param` on `shared_preload_libraries`, pending reboot (master spec
  5.2, 9; 17 item 5).
- `CREATE_NEEDS_PRELOAD` and `EXTENSION_GRANTS` are unchanged: enabling
  grants `admin` nothing, as every plpgsql_check function is `EXECUTE`
  to `PUBLIC` (§2 above).

**The texts**, all from forms that exist:

| Request or attempt | Result |
|---|---|
| `set-param` `track_functions` `pl` | done: `track_functions set to pl` |
| `enable-extension` `plpgsql_check` `shop` | done: `plpgsql_check enabled in shop` |
| `set-param` `shared_preload_libraries` `pg_stat_statements, plpgsql_check` | done: `shared_preload_libraries set to pg_stat_statements, plpgsql_check, pending reboot` |
| `set-param` `plpgsql_check.profiler` `on`, before the extension is enabled or preloaded | refused: `plpgsql_check.profiler is not modifiable` |
| `set-param` `track_functions` `some` | refused: `track_functions: some is not a valid value` |
| `shared_preload_libraries` naming another library | refused: `shared_preload_libraries: <lib> is not one of pg_stat_statements, pgaudit, auto_explain, plpgsql_check` |
| `enable-extension` `plpgsql_check` `shop`, again | refused: `plpgsql_check is already enabled in shop` |
| `SET track_functions` as `admin` | PostgreSQL's `permission denied to set parameter "track_functions"` |

**Tests**: a unit test per entry and refusal above; `plpgsql` accepted
on a `managed-db` node (engine 19) by the loader (`test_model.py`; the
wave-1 architect's note). The docs: "Managed by Fogbank" names
`track_functions` in the parameter set and plpgsql_check on the
provider's list and preloadable; the `scenario-format` skill's and
template's extension lists gain it.

### 2.6 Who builds what

| Section | Built by | Read by |
|---|---|---|
| §2.1 | chunk 5 | 7 (the shop's `gm.md`, the setup skill), 8 |
| §2.2 | chunk 5 | 6 (the function, the landing table, the job), 7, 8 (the panel's `run-job`) |
| §2.3 | chunk 5 | 6 (the definer fault), 8 |
| §2.4 | chunk 6 | 7 (the faults in the skills), 8 (the fixture plants both) |
| §2.5 | chunk 3 | 7, 9 (the assistant's managed requests) |
