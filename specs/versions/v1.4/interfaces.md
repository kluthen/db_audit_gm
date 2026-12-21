# v1.4 — Interfaces (captures W1 to W3)

Status: v1 (2026-12-21): capture W1 (§1) of the
[build plan](build-plan.md), recorded at wave 1's start, before any
code (spec D905, D906; O383 open); chunks 2, 1 and 4 build to it.

The [master spec](master-spec.md) and its companions win on behaviour.
This document fixes what they leave to the build: the names, keys,
types, paths, commands and texts that chunk owners share without seeing
each other's code. Nothing here is a chunk's to change. A change is a
plan revision, made by spec-writer. Code cites it as "capture W1
§1.<n>".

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
- A game without the module that seeds this companion shows panel 6
  empty whatever the players turn on, its exporter's key being off:
  O383, for the owner before wave 3 (chunk 7's setup steps).

### 1.6 Who builds what

| Section | Built by | Read by |
|---|---|---|
| §1.1 | chunk 2 | 1 (the option's name, the markers), 3 (Fogbank leaves the image alone), 7 |
| §1.2 | chunk 1a | 6 (the faults' `requires_option`), 7, 8 |
| §1.3 | chunk 1a | 5 (the material's form), 6, 7 |
| §1.4 | chunk 1b | 5, 8 (the fixture's load and page) |
| §1.5 | chunk 4 | 7 (the setup skill turns the key on), 8 |
