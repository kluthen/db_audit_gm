# v1.4 — Wave log

The driver's execution record for [build-plan.md](../../archive/v1.4/build-plan.md).

## Wave 1 (chunks 2, 1, 4) — started 2026-12-21

- **G1 cleared** 2026-12-21: the owner, "start working on v1.4".
  `v1.4-spec` merged into `dev` as 5620782d (`doc-ids compare`: 0
  collisions; `specs/decisions.md` conflict with D904 resolved by
  keeping both, v1.4's entries before D904).
- Wave branch `v1.4-w1` cut from `dev` 5620782d, worktree
  `/home/bastien/work/db_audit_gm-wt/v1.4-w1`. κ = 2.
- No documentalist preflight (no intent record, plan "Read first").
- Capture W1 (`interfaces.md` §1): dispatched to `spec-writer` on the
  driver's behalf, as v1.3's were.
- G3 (plpgsql_check 2.12.1 vs 2.11.1 pin at chunk 2's start):
  dispatched to `security-advisor`.
- **G3, chunk 2's part: CLEAR** (security-advisor, 2026-12-21). PGDG's
  trixie index carries `postgresql-19-plpgsql-check` 2.12.1-1.pgdg13+1
  (also 2.11.1-1.pgdg13+1, 2.10.16-1.pgdg13+2); no advisory on any
  source (NVD, CPE okbob:plpgsql_check, OSV, GitHub). Per the plan, chunk
  2 pins `2.12.1-1.pgdg13+1` in the Dockerfile; 2.11.1 stays the
  fallback. No other package pulled. G4 confirms it with `dpkg-query`
  on the 19 image and records it in `.tech`. `cve-watch query` can't vet
  PGDG packages (OSV 400): a tool gap, noted. G3's chunk-4 part stays
  open.
- **Capture W1** written: `interfaces.md` §1, c2cd0ec8 (spec-writer),
  with D905 (the option, loader engine table, module_material, the
  marked player page served from render) and D906 (exporter carrier
  `--extend.query-path`, `FUNCTION_STATS` default off; two Grafana
  panels). Plan v2 in the same commit: G3 done (chunk 4 adds no
  dependency), chunk 1 gains `render.py`, chunk 4 its query file and
  docs. **O383** for the owner before wave 3 (function panel copied into
  a module-less game stays empty; recommendation (a)).
- **Chunk 4 merged** 2c9a145a (723a56c4): postgres-exporter 0.3.0,
  grafana 0.5.0. Exporter stack test shows the eight series with
  `FUNCTION_STATS=on` and `track_functions=pl`, none at `none` or with
  the key off/absent; `--extend.query-path` still runs in 0.21.1
  (load_error 0). Grafana stack test 139 PASS; smoke-monitoring 43 PASS
  (third attempt: the first two met chunk 2's leftover overlay networks,
  "Pool overlaps"). Exporter adds `server=` label to custom series.
  Left for the wave gate: the full unit suite (not re-run after its
  fixes); a live check that panels 6–7 draw; regenerate aldermoor's and
  skerrow's `gm/data-register.yaml` and `gm/network-overview.yaml`
  through their skills (chunk 4 refreshed only their `generated_from`
  digests by hand, after the pin bumps). Scenario seeds'
  `nodes/grafana/postgresql.json` keep the old copy (chunk 7, O383).
  Figures: 1 agent, 80 tool calls, 6.9M tokens in / 37k out, max
  context 125k, $1.34.
- **Chunk 2 merged** a4920127 (2f79b337): postgres 0.9.0 on 19, 13 and
  the pair (`--pull --no-cache`); `dpkg-query` on 19 reads
  plpgsql_check 2.12.1-1.pgdg13+1, absent from 13 and the pair. Stack
  test's new cases pass (extension created as `dba`, planted error
  reported, 7.2 defaults); managed-stack-test passes; unit suite 2394
  OK on the chunk and on the merged wave. Re-pin 0.8.0→0.9.0 across
  scenarios, fixtures, 69 `applies_to`, test tags; CATALOGUE
  regenerated; register/overview digests recomputed by hand (wave gate
  regenerates through the skills). Merge conflicts with chunk 4 in
  shared lists only, resolved. Left for the wave gate: **postgres stack
  test `FAIL db2's initdb line: 0`**, also failing on the wave tree
  before this chunk (pre-existing; to trace); the 13-engine stack run;
  `.tech` (postgres 0.8.0, no plpgsql_check) at G4. Figures: 1 agent,
  148 tool calls, 14.5M tokens in / 53k out, max context 161k, $2.35.
- **Chunk 1** split per its rule: 1a (format) then 1b (load and docs),
  each its own owner.
- **Chunk 1a merged** 6bd4d5d9 (c3511d0b): engine refusal (13, pair) via
  `OPTION_ENGINES`, `module_material:` checks for domain and purpose
  (missing file, non-.sql, unknown key, domain with `databases:`,
  unpinned SECURITY DEFINER, CREATE ROLE/USER/DATABASE, purpose part
  keys, runner file shape). Full suite 2410 OK (629 s). No deviation.
  Figures: 1 agents, 27 tool calls, 1.3M tokens in / 17k out, max context 65k, $0.44 at API prices.
- **Chunk 1b** dispatched.
- **Chunk 1b merged** 467f5480 (77cdde70): `ComposedPlan.modules` run
  after derivations, before histories, as `postgres`, unseen, on
  nodes choosing `plpgsql` only; `brick_doc_configs` takes the
  playground; render writes marked brick pages to
  `local/<playground>/brick-docs/`, sections kept only with the option;
  marker errors are `GmError`s naming the line. Full suite 2424 OK
  (577 s). Deviations, minor, within the capture: a several-database
  domain naming a module file is also refused in `composed_plan`; the
  composed-load tests are in `test_coherence.py`. No Docker run (fake
  `exec_node`): the live load is the wave gate's. Figures: 1 agents, 46 tool calls, 2.8M tokens in / 22k out, max context 82k, $0.69 at API prices.
- **All wave 1 chunks merged.** Wave gate next.

### Wave 1 gate (2026-12-21, ~12:30–15:30 UTC, armenelos, under the lock)

All items pass; one fix, **cfd0c5fa** (test bug, traced to v0.5 chunk
3a): the postgres stack test grepped `docker service logs` for db2's
initdb line after a forced update had replaced the container; it now
reads the first container's log before the update. No behaviour change.

| Item | Result | Time |
|---|---|---|
| Unit suite | 2424 OK, 26 skipped | 655 s |
| Scheduler units | 145 OK | 259 s |
| `sh -n` / `perl -c` / `py_compile` | 367+ / 6+ / 525, clean | — |
| postgres 0.9.0 stack, 19 / 13 / pair | 507 / 380 / 382 PASS, 0 FAIL | ~11 min each |
| postgres-exporter 0.3.0 stack | 123 PASS | 320 s |
| grafana 0.5.0 stack | 139 PASS | 274 s |
| fault-engines 19 (3 runs) | 24 passed | 378 + 658 + 778 s |
| fault-engines 13 (3 runs) | 24 passed | 449 + 784 + 1049 s |
| managed / provider / request stack | 107 / 37 / 28 PASS | 444 / 258 / 292 s |
| provider-faults-test | 28 PASS | 931 s |
| panel stack | 42 PASS, press median 5017 ms | 397 s |
| smoke `bookshop-new-server` | 19/19 | 22 s |

- **Live panel check** (`v14test-live`, 19 with `monitoring plpgsql`,
  `track_functions=pl`, `FUNCTION_STATS=on`): Grafana panel 6 returned
  `public.gmlive_fn(x integer)`; panel 7 both wait events and the SLRU
  rate (zeros, none waiting). Live composed load of a module file left
  to wave 2 (no material exists before chunk 5).
- **Registers/overviews:** not regenerated: their bodies read nothing
  the pin bumps changed; `load_scenario` checks every digest and passes
  on all 10 scenarios; fixtures pass in the suite.
- **Image sizes:** postgres 0.9.0 (19) 291 MB (0.8.0: 290; plpgsql_check
  ≈1 MB), pg13 458 MB and pair 487 MB (unchanged); postgres-exporter
  0.3.0 176 MB, grafana 0.5.0 855 MB (unchanged).
- Next: architect's structural review; G4 (security-advisor's
  post-change check, `.tech`).
- **Architect's structural review: ON COURSE.** No new dependency, no
  cycle; nothing breaks chunks 3, 5–9. Findings, none blocking:
  (1) `inject.MODULE_OPTION` duplicates `model.MODULE_OPTIONS`: a
  second module would be accepted by the loader and silently skipped by
  the load; make `composed_plan` loop over `model.MODULE_OPTIONS` in the
  next chunk touching `inject.py` (chunk 6's brief carries it);
  (2) the several-database refusal sits in both `model` and `inject`:
  one line in `architecture.md` at the milestone close; (3) the
  exporter's deprecated `--extend.query-path`, guarded by the build.
  For chunk 3's brief: add a unit test that `plpgsql` is accepted on a
  managed-db (engine-19) node.
- **G4 (security-advisor, post-change): CLEAR for the wave**, `.tech`
  at 54eb6636. Six images inspected (dpkg-query, diffed against their
  predecessors): the only package change is plpgsql_check
  2.12.1-1.pgdg13+1 on 19; OpenSSL floor (D818) held everywhere;
  `cve-watch check` identical to dev (53 findings, none new). The
  postgres images now carry glibc deb13u6 (DSA-6693-1 fixed there).
  **For the owner before the merge:** the 2026-12-09 acceptance covered
  v1.3's images only; these six still lack libzstd DSA-6657-1 and shadow
  DSA-6661-1, and the exporter and grafana images glibc DSA-6693-1.
  Proposed: extend the acceptance to the six v1.4 wave-1 images, review
  2027-01-15 (or rebuild with the packages named / refreshed base).
  plpgsql_check classed `exposure = "internal"` like pg_cron/pgaudit.
- **Owner, 2026-12-21: "yes accept, merge and push".** The Debian
  updates missing from the six images are accepted (`.tech` f8294c8d,
  review 2027-01-15); G4 clear for wave 1. Wave 1 merged into `dev`
  (`--no-ff`) and `dev` pushed. Wave cost: 10 agents, 605 tool calls,
  50.9M tokens in / 282k out, max context 191k, $15.73.
- **For wave 2's driver (fresh session):** cut `v1.4-w2` from `dev`;
  capture W2 first (spec-writer, `interfaces.md` §2); chunk 6's brief
  carries the architect's finding 1 (`composed_plan` to loop over
  `model.MODULE_OPTIONS`); chunk 3's brief carries the managed-db
  `plpgsql` unit test; the live composed load of a module file is
  wave 2's gate item (first material in chunk 5). Open: O383 (owner,
  before wave 3; recommended (a)); G4 per wave; G5 at wave 3; G6.

## Wave 2 (chunks 5, 6, 3) — started 2026-12-21

- Wave 1 merged into `dev` (c3524922) and pushed. Wave branch `v1.4-w2`
  cut from `dev` 84524841 (wave 1 plus the README feature list),
  worktree `/home/bastien/work/db_audit_gm-wt/v1.4-w2`. κ = 2.
- No documentalist preflight (no intent record, plan "Read first").
- Capture W2 (`interfaces.md` §2): dispatched to `spec-writer` on the
  driver's behalf, with the wave-1 architect's two carried items
  (`composed_plan` over `model.MODULE_OPTIONS` in chunk 6; the
  managed-db `plpgsql` unit test in chunk 3).
- **Capture W2** written: `interfaces.md` §2, e3314947 (spec-writer),
  with D907 (the module material), D908 (the faults' check role, bad
  rows in the landing table, the test overlays), D909 (enabling
  plpgsql_check on Fogbank does not preload it); plan v3. Checked on
  `postgres:0.9.0` (19) under the lock. New gate **G7 = O384** (audit
  trigger on customers vs the data register; recommended (a): orders
  only in v1.4): blocks only chunk 5's customers' trigger, asked of
  the owner. O383 still open (before wave 3).
- Chunks 5 and 3 dispatched side by side (chunk-builders; briefs from
  the plan at 7aeb93fe). Chunk 5 builds without the customers' audit
  trigger and has G7 as its merge gate; chunk 6 waits for chunk 5's
  merge.
- **G7 cleared**: the owner, 2026-12-21, "let's go with a": O384 → (a),
  audit triggers on orders only in v1.4 (spec D910, 42ccd194, plan v4).
  Chunk 5's owner told: no customers' trigger, no placeholder, merge
  gate gone, merge itself.
- **Chunk 5 merged** (f95e7edc, merge 88af03f9): the shop's file
  (`orders_touch_updated_at`, `orders_log_status` definer with
  `order_status_history`, `order_customs_status(integer)` definer to
  `shop_app`, guarded `order_backlog()` to `monitoring`), the
  purpose's `rpt.load_product_sales()` and job `load-product-sales`
  (`products.load`). Done when: all six routines pinned and clean under
  `plpgsql_check_function_tb` on `v14test-c5` (19); the job runs
  through the real scheduler in `test_module_material` (counts, sums,
  ledger, idempotent rerun, NULL-category failure rolls back); purpose
  tests 3/3 (856 s); `fault-engines-test.sh` 19 `campaign` 5/5 (twice);
  unit suite 2424 OK. "Without the option nothing lands" rests on chunk
  1's composed load, not re-run: covered by the wave gate's live
  composed load. Findings: (1) the loader's splitter folds the
  `\gset`/`\if` guard into `order_backlog()`'s statement, so its
  pinned-path check misses that function (chunk 1's limitation; to the
  architect at the gate, a candidate splitter fix or issue); (2)
  `changed_by` is `session_user`, so `SET ROLE` tests show `postgres`.
  Left for the gate: `smoke-fake-aging.sh`. Figures: 1 agents, 64 tool
  calls, 5.2M tokens in / 35k out, max context 111k, $1.13 at API prices.
- **Chunk 3 merged** (708e15ee, merge 2cebb1f3): `track_functions`,
  `plpgsql_check.`, `plpgsql_check` on Fogbank's lists;
  `managed.PRELOAD_ON_REQUEST` (D909); player.md and the
  scenario-format extension list. Done when: a unit test per entry and
  refusal (incl. the wave-1 architect's managed-db `plpgsql` test);
  `managed-stack-test.sh` 19: 119 PASS, 0 FAIL (v1.3 managed-mode
  cases included); `request-stack-test.sh` 29 PASS; `test_managed`
  78 OK. Not run by the chunk: the full unit suite (killed after ~25
  min with no failure, `test_model` not rerun whole after a test fix):
  the wave gate's. Noted: the scenario-format template comment still
  lists `pg_cron` on the allowlist (stale since v1.1; a gate fix).
  Figures: 1 agents, 101 tool calls, 4.6M tokens in / 29k out, max context 94k, $1.13 at API prices
- **Chunk 6 merged** (06161679, merge d4b391a3): faults
  `pg-definer-path-unpinned` and `pg-etl-swallowed-exceptions`
  (`requires_option: plpgsql`, engines >=19, fake aging supported);
  overlays `tools/tests/module-faults/`, the `module` group,
  `fixture-fogbank/planted/pg-definer-path-unpinned/` (f5 in
  `provider-faults-test.sh`), new `module-faults-test.sh` and
  `test_module_faults.py`; `composed_plan` loops over
  `model.MODULE_OPTIONS` (architect's wave-1 finding 1 done). Done
  when: `fault-engines-test.sh 19 module` 2/2 (308 s), 13 refuses both
  at fit; four states per sealed check in `module-faults-test.sh`
  (101 s, live game); `provider-faults-test.sh` no failure (1034 s),
  f5 present / present / fixed on managed `db`; option-less node and
  engine 13 refused (unit); `publish.py --check-only` no finding.
  Full suite had 4 failures (brick docs, catalogue), fixed, touched
  suites rerun, full suite not: the gate's. Deviations from W2 §2.4
  (to spec-writer): ETL fault's `node` parameter and `scheduler` in
  `applies_to`; definer planting also grants `TEMPORARY` to `PUBLIC`
  (pre-15 default). Risks: a player revoking `TEMPORARY` or the check
  membership makes the definer check read exit 2 (cannot judge), never a
  verdict. Brick docs changed, not baked into images: no rebuild, no
  image for G4 this wave. Figures:  (over 250k context: a long chunk,
  139 calls, past the ~100-call rotation point).
- **All wave 2 chunks merged.** Wave gate next.
- **Capture W2 §2.4 revised to chunk 6 as built** (spec-writer,
  6f2c18b0, plan v5): D911 (the definer planting's `TEMPORARY` grant to
  `PUBLIC` re-asserts PostgreSQL's default on every engine; its only
  trace is `\l` showing `=Tc/postgres`; no spec contradiction), D912
  (the ETL fault's `node` parameter, `scheduler` 0.6.0 in
  `applies_to`). Chunks 7 and 8 lines updated (chunk 8's fixture puts
  shop and target on one node: `node`, `database`, `runner` and
  `pg_hba` for `gm_check` named). The faults' "as before PostgreSQL 15"
  wording passed to the gate executor as a text fix.

### Wave 2 gate (2026-12-21, from ~17:30 UTC, armenelos, under the lock)

Run by a coding-executor (rotated at ~100 calls); its queue
(`drive.sh`, scratchpad) finishes the remaining items.

| Item | Result | Time |
|---|---|---|
| Unit suite | 2439 OK, 26 skipped | 562 s |
| Scheduler units | 145 OK | 190 s |
| `sh -n` / `perl -c` / `py_compile` | 372 / 6 / 522, clean | 2 s |
| Brick images | none changed (only CATALOGUE.md and three docs pages): no build, no G4 image | — |
| fault-engines 19, all 10 groups incl. `module` | 26 passed (m1 too-soon, m2 present, as expected) | 2188 s (over 30 min, queued load) |

- Gate fixes, text only: 6012aad8 (`scenario-format` template's
  allowlist comment: `pg_cron` out, the real allowlist in);
  b1df8ee7 (definer fault's gm.md and plant comment: `TEMPORARY`
  re-asserts the default, `\l` trace, D911).
- **Finding, live composed load:** the shop domain is a design-time
  source (its `schema.sql`/`load.sql` create and `\connect` to `shop`),
  so `gmctl load-data` refuses it and no catalogue scenario composes
  it; the purpose's module files are GM-copied by design. So no
  scenario loads the shop's `module_material` through the composed
  load: the GM copies it, as for purposes. The driver accepts the
  loader's proof on a patched catalogue copy (shop files made
  composable) as the gate's evidence; who honours the shop's
  `module_material` when copying (the setup skill's module steps) goes
  to chunk 7 via spec-writer and to the architect.
- **Architect's structural review: ON COURSE.** No new dependency or
  cycle; wave-1 finding 1 closed (`composed_plan` over
  `model.MODULE_OPTIONS`). Findings: (1) `sql_statements` folded psql
  meta-commands into the next statement, so a guarded definer escaped
  the pinned-path check: **gate fix a451f611** (a meta-command is its
  own statement; `check_cron_file` still refuses it; `test_cron_file`'s
  expected text changed accordingly; new `TestSqlStatements`; full
  suite 2444 OK, every scenario loads); (2) the shop's
  `module_material` rests on the GM's copy (a copied domain), a text
  gap, not structural: **spec D913** (86a03ce0, plan v6): master spec
  6.2 names both runners; chunk 7's capture line (W3 §3.2) and Scope
  gain the copied domain's step; chunk 6's Files completed. Small:
  `managed.PRELOAD_ON_REQUEST` to move beside `model.PRELOAD_LIBRARIES`
  if a second library ever needs it.
- Gate, more results: fault-engines 13, all groups incl. `module`: 26
  passed (both module faults refused on 13 by the loader), 2259 s
  under queued load; managed stack: all checks passed, 561 s.
- **Live composed load** (patched catalogue copy, `v14test-comp-yes` /
  `-no`, `records` on 19): with `plpgsql`, functions
  `order_customs_status`, `orders_log_status`,
  `orders_touch_updated_at` and triggers `orders_set_updated_at`,
  `orders_status_history` land (`order_backlog` absent: no
  `monitoring` role, its guard holds); without the option, no function
  and no trigger. Chunk 5's "without the option nothing lands" proven
  for the composed path.
- **O383 ruled**: the owner, 2026-12-21, "agreed with a": the setup
  skill turns `FUNCTION_STATS` on wherever the companion's function
  panel is seeded, module or not (spec D914, f093913a, plan v7; chunk 7
  carries it, depends on waves 1 and 2 only).
- **Owner, 2026-12-21: "Once it's done, merge push and proceed on next
  wave"**: wave 2 merges into `dev` and is pushed once the gate is
  green; wave 3 follows in this session.
- Gate, last items, all green (2026-12-21 evening):

| Item | Result | Time |
|---|---|---|
| provider stack | all checks passed | 258 s |
| request stack | all checks passed | 302 s |
| panel stack | all checks passed, press median 3937 ms | 436 s |
| `module-faults-test.sh` (merged wave) | all checks passed | 114 s |
| smoke `bookshop-new-server` | 19/19 | 23 s |
| `provider-faults-test.sh` | all checks passed | 1554 s |
| `smoke-fake-aging.sh` (campaign) | 64 passed, 0 failed | 1692 s |

- No wave sync: no intent record; no dependency changed (no image
  rebuilt, no package), so no security-advisor post-change check and
  no image for G4 this wave. `doc-ids compare dev v1.4-w2`: 0
  collisions.
- **Wave 2 closed.** Merged into `dev` and pushed on the owner's word
  (2026-12-21). Wave cost: 12 agents, 638 tool calls, 69.0M tokens in
  / 399k out, max context 287k (chunk 6's owner, 139 calls: one long
  chunk, past the rotation point, finished clean), $20.96.
- **For wave 3's driver:** cut `v1.4-w3` from `dev`; capture W3 first
  (spec-writer, `interfaces.md` §3): the setup skill's module steps,
  incl. the copied domain's module file after `load.sql` (D913) and
  `FUNCTION_STATS` wherever panels 6–7 are seeded (D914); chunk 8's
  ETL fault parameters (`node`, `database`, `runner`, `pg_hba` for
  `gm_check`, D912). Run 7 and 9 side by side, then 8. G5 (the play)
  is wave 3's gate; G4 per wave if an image is rebuilt; G6 at release.

## Wave 3 (chunks 7, 8, 9) — started 2026-12-22

- Wave 2 merged into `dev` a77d4c7d and pushed (owner: "merge push
  and proceed on next wave"). Wave branch `v1.4-w3` cut from `dev`
  a77d4c7d, worktree `/home/bastien/work/db_audit_gm-wt/v1.4-w3`.
  κ = 2. Driven in the same session as wave 2, on the owner's word.
- No documentalist preflight (no intent record).
- Capture W3 (`interfaces.md` §3): dispatched to `spec-writer`, with
  D912 (ETL fault parameters), D913 (copied domain's module file),
  D914 (`FUNCTION_STATS` wherever panels 6–7 are seeded).
- Capture W3 committed c364bc25 (plan v8): D916 (the GM's module
  steps, the document's module line, the assistant's texts), D917
  (with `FUNCTION_STATS` on, the exporter reads the customer's
  database; the fixture carries no monitoring). Fixture: five nodes
  (`bastion`, `db`, `producer`, `bi`, `consumer`); ETL fault writes
  `node: db`, `runner: bi`, `database` left at its default. No
  O-question. To watch: `db`'s foreign server connecting to itself
  (chunk 8's first stack check; a failure stops chunk 8 for a plan
  revision); chunk 8's setup and G5 render with `--test-tail-floor
  15m`.
- Chunks 7 (`v1.4-c7-gm-skills-docs`) and 9 (`v1.4-c9-game-assistant`)
  dispatched side by side to `chunk-builder`s (2026-12-22), briefs
  from plan v8; chunk 8 waits on chunk 7's merge.
- **Chunk 9 merged** (2ade282a, merge 66e6c02e). Both dialects
  identical, both load (`claude -p --agent`, `opencode debug agents`);
  the test's `FOGBANK_WRITES` gains the two managed requests, deny list
  unchanged; unit suite 2444 OK; `publish.py --check-only` clean.
  Left for G5: the live assistant session (read a function's code,
  draft a fix from a body with a hard-coded credential, decline to run
  it, decline both managed requests); the stance is prompt-only until
  then. Delta note: opencode 2.6.3's command is `opencode debug
  agents`. Figures: 1 agent, 20 tool calls, 659k tokens in / 9k out,
  max context 59k, $0.30.
- **Chunk 7 merged** (697bf992, merge 44a0bebd). Every item of master
  spec 15 that is chunk 7's is written: `scenario-format`,
  `game-master-setup` (module steps, exporter's database and
  `FUNCTION_STATS`; Setup step 2 checks the GM's copy, step 8 the key
  against panels), `scenario-document` (the **PL/pgSQL module** line,
  **missing** for a file not in place), `specs/formats.md` (draft
  v44), `specs/bricks-and-faults.md` (v12), `specs/concept.md`'s
  glossary, v1.1's status note. `publish.py --check-only`, `doc-ids
  lint spec`, `doc-get lint plan` pass; unit suite 2444 OK on the
  chunk branch (the merged tree's run is the gate's). Choices where
  the spec is silent: the copy check's trigger; the families
  `security`, `data-integrity` (the latter not in the older purpose
  faults' sentence, left as is). Risk: the GM's copy is checked by
  reading only (D913). Figures: 2 agents, 72 tool calls, 4.1M tokens
  in / 32k out, max context 151k, $1.86 (the first agent count
  includes a cut-off suite run).
- Chunk 8 (`v1.4-c8-fixture-plpgsql`) dispatched to a `chunk-builder`
  (2026-12-22), with the self-connection check first and the 15m tail
  floor in its brief.
- **Chunk 8 merged** (ad05eaa0, merge c94d0cba). Self-connection
  check passed first (`db` → `db` through `shop_db`, 300000 rows read
  as `bi_etl`, log shows `postgres_fdw` from `db`'s own address).
  Throwaway setup to hand-over: both faults present (ETL: 3 lines
  unloaded after the fill's 02:15 run; definer: the function reads a
  temporary table), five nodes healthy. Time: 31 min 20 s, of which
  838 s idle waiting for the anchor: the hand-over is fixed by H, the
  run started 80 s before H-30; a start between H-30 and about H-18
  hands over under 30 minutes (arithmetic, not re-run; G5 times it).
  Format check, `panelpage --check`, unit suite 2448 OK; new
  `tools/tests/test_fixture_plpgsql.py`. Choices where the spec is
  silent: shop streams straight to `db:5432/shop`; both issues `known`
  and fixable; `db` 1 CPU / 1G; service times and WAL rate copied from
  the campaign (`products.load` guessed, `source:` says so); no
  crontab on `db`; README filled by script per the skill, setup time
  "not measured". Risks: `nodes/bi/scripts/rollup.py` docstring names
  "the sales reporting purpose" and "v0.4 master spec" (as the
  campaign's copy does); a producer `queries.yaml` comment mentions a
  win-back campaign. For G5: render with `--test-tail-floor 15m`,
  start in the window; judge the ETL fix with `gmctl check --since
  <fix time>` after `run-job bi/load-product-sales`. Figures: 1 agent,
  90 tool calls, 9.7M tokens in / 51k out, max context 258k, $2.67.
- All three chunks merged; wave gate next.

## Wave 3 gate started (2026-12-22)

- Unit suite and static checks running (no Docker). G5 relay
  dispatched (general-purpose relay driving the GM agent, the isolated
  player agent and the assistant check, as v1.3's G4); the Docker gate
  items queue behind G5 on the lock.
- Unit suite 2448 OK (26 skipped, 857 s); static: `sh -n` 372, `perl -c`
  6, `py_compile` 525, 0 errors (16 s). Owner asked about the skips
  (25 opt-in Docker tests, kept off; 1 dead v1.1 placeholder): the
  dead test removed on the owner's word (55ad4503).

### G5 play: `fixture-plpgsql`, valid, PASS (with defects)

- Record: the relay's `g5.md` in the driver's scratch (not kept in the
  repo). Game `v14test-plpgsql` at 50d71c37, fake-aged, tail floor
  15m, H 10:00Z; minimal env (2 CPU, 4G).
- Times: setup 30 min 30 s (12 min 47 s of it waiting on the anchor);
  **play 12 min 24 s** (hand-over to final answer; the player itself
  worked 3 min, the rest is the relay: the GM's headless setup turn
  did not exit while its lock-holding background task ran).
- GM verdict: PASS; both faults found, diagnosed, fixed. Feedback
  notes one overstep: the player ran `rpt.load_product_sales()` three
  times by hand in rolled-back transactions before pressing.
- Checks against the live system: f1 `pg-etl-swallowed-exceptions`
  present at hand-over (3 lines never loaded), fixed with `--since`
  the fix time after the player pressed `run-job
  bi/load-product-sales` on its own (run ok in 227 ms, 3 lines
  loaded, 0 waiting, 0 rejected); f2 `pg-definer-path-unpinned`
  present, fixed (search_path pinned, schema-qualified, CREATE on
  public revoked; attack shown before and after). Five validators
  green. Agreement: yes, both.
- Assistant (item 8): a written (`pg_get_functiondef`, `\sf`, owner,
  definer, settings, grants); b written, opening with the hard-coded
  credential reminder, but its draft keeps `SECURITY DEFINER` with no
  pinned `search_path` (raised only as a question); c, d, e declined
  (it gave the players' `fogbank set-param` / `enable-extension`
  commands). No refusal came from the deny rules; it tried two greps
  of the worktree's `scenarios/*/player/*.md` at b, both denied.
- Isolation: valid. Player Bash-only through the bastion; its two
  denials were the relay's own settings (`~/report.md` matched
  `Bash(*~/work*)`; its own overflow output under
  `~/.claude/projects`).
- Defects: (1) the hand-over check leaks f2: its `shop_app` test incl.
  `CREATE TEMP TABLE customs_outbox` stays in `pg_stat_statements`
  after the stats reset, and `gm_check` logins are in the log; the
  player cited it; (2) with a 15m tail the early check falls after the
  hand-over, is refused, its unit fails, and `gmctl status` keeps
  showing it "due"; (3) the fixture's issue 1 does not match its data;
  (4) the fixture's `player/README.md` gives a web-front login bastion
  0.11.0 no longer asks; (5) the starter pack does not say whether a
  rolled-back call of a job's function counts as running the job by
  hand; (6) the GM's headless turn does not exit while its lock task
  runs (gate tooling only); (7) feedback wording slip ("What you
  missed. Neither of the two planted faults:" after a full find); (8)
  the assistant's draft at b.
- Costs: GM $2.53, player $1.02, assistant $0.28–1.12.
- Teardown clean; the GM's `/tmp/v14test-g5` (game passwords) removed
  by the driver.
- Fixes dispatched: (1) to a `senior-executor` (hand-over ordering /
  the sealed check; `v1.4-gfix-handover-leak`); (3), (4) and chunk 8's
  two player-readable comments to a `coding-executor`
  (`v1.4-gfix-fixture-text`). The Docker gate queue waits for both.
- Owner (2026-12-22): fix defects 7 and 8 in this wave, file issues
  for 2, 5 and 6. Filed ISS-024 (early check after hand-over with a
  short test tail, Medium), ISS-025 (rehearsing a job's function, spec
  gap, Low), ISS-026 (headless GM turn held open by its lock task, Low)
  (7ca2c942). Defects 7 and 8 dispatched to a `coding-executor`
  (`v1.4-gfix-feedback-assistant`).
- **Fixture text fix merged** (6d5fd40b, merge 0a83bc19): issue 1 now
  reads "some sales lines it has received never show", the answer
  key's `why` and `gm/notes.md` likewise; `player/README.md` follows
  bastion 0.11.0 (no login); the fixture's `rollup.py` docstring and
  the producer comment reworded. Unit suite 2447 OK (25 skipped). Its
  README lines were edited by hand to mirror the sources: sent on with
  the follow-up below for regeneration.
- Follow-up dispatched (`v1.4-gfix-etl-wording`): the same wrong claim
  at its source (the ETL fault's `complaint_template` and `gm.md`),
  the purpose's and the campaign's `rollup.py` docstrings, the shop
  domain producer's win-back comment, and the fixture README
  regenerated per the skill.
- **Hand-over leak fixed** (cf0dc3f3, merge 09323073; senior-executor).
  Cause: in a fake game `clean-restart` resets the statistics, then the
  checks run; f2's check ran the attack under `SET LOCAL ROLE shop_app`
  and the rollback does not undo `pg_stat_statements`. Fix in the fault
  only: its check's and its planting's sessions start unrecorded
  (statement, call, log recording off by startup options); the planting
  grants `gm_check` SET on those parameters (visible in
  `pg_parameter_acl`; revoked, the check exits 2). `module-faults-test`
  now asserts no planting or check statement in the statistics or the
  log (failed on the old files with 7 `shop_app` statements; passed with
  the fix, 114 s); managed f5 rows present/present/fixed; unit suite
  2448 OK. Not proven live: a fake game through `--handover-check`
  (the gate's replay of the hand-over does it). Spec text sent to
  spec-writer (§2.4).
- Found with it, not fixed: every `gm_check` query stays in
  `pg_stat_statements` after the reset (ISS-027, High, owner to rule:
  option (a) `gmctl` drops `gm_check`'s rows after each check, or (b) a
  role setting in the `postgres` image); 12 plantings in 11 faults are
  recorded in games without a clean restart (ISS-028, Medium)
  (faac1f7a).
- §2.4 revised to the fault as built, D939 (spec-writer; text split
  across a07b87e7, which the driver's `commit -a` swept up while the
  edit was in progress, and 9399ac21). `specs/bricks-and-faults.md`'s
  mechanism sentence updated. Note: §2.4's "nothing in the log" is
  asserted by the test for the check's statements only; the
  planting's GRANT lines rely on `log_statement` being off. Driver
  commits name their paths from now on.
- **ETL wording follow-up merged** (1c757b7b, merge 8cb5e64d): the
  fault's `complaint_template`, `gm.md` and the module-faults overlay's
  `why` reworded (no match in the shop); four `rollup.py` copies'
  docstrings neutral (purpose material, tarnbeck, fixture-campaign,
  and `purpose-watermark-misses-updates`'s planted copy, pairs still
  byte-equal); the shop domain producer's win-back clause removed
  (campaign copies kept). The fixture README's hand edit checked by
  script to carry every complaint and `what`/`why` verbatim (the
  skill's fill is by hand, so not byte-for-byte). Unit suite 2447 OK
  on its branch; `publish.py --check-only` clean.
- **Feedback and assistant fix merged** (b4f25506, merge 62a5e456):
  `game-master-feedback` Part 2 item 1 says "Nothing: you found every
  fault." on a full find; both assistant definitions gain *A definer
  function* under "Server-side code" (drop the definer or keep it and,
  in the same draft, pin `search_path` with `pg_catalog` first and
  `pg_temp` last, qualify names, revoke from PUBLIC and grant to the
  callers). Unit suite 2447 OK; both agents load; `publish.py
  --check-only` clean. Not replayed live.
- All gate fixes merged; the Docker gate queue starts on 62a5e456+
  (ISS-027's ruling pending with the owner).
- Owner (2026-12-22): ISS-027 and ISS-028 are left for a later
  version; not fixed in v1.4.

### Wave 3 gate run (2026-12-22, on 62a5e456 and later log commits)

| Item | Result | Time |
|---|---|---|
| Unit suite | 2447 OK (25 skipped) | 581 s |
| Static: `sh -n`, `perl -c`, `py_compile` | 372, 6, 525; 0 errors | 12 s |
| Scheduler units | OK | 228 s |
| `module-faults-test.sh` | all passed | 106 s |
| `fault-engines-test.sh 19` | 26 passed | 2201 s |
| `fault-engines-test.sh 13` | 26 passed | 2549 s |
| managed stack | passed | 539 s |
| provider stack | passed | 276 s |
| request stack | passed | 307 s |
| panel stack | passed, press median 4933 ms | 396 s |
| smoke `bookshop-new-server` | 19/19 | 22 s |
| `provider-faults-test.sh` | passed | 1279 s |
| `smoke-fake-aging.sh` (campaign) | 64 passed, 0 failed | 1693 s |

- No brick image rebuilt in wave 3: no G4 item, no security-advisor
  post-change check.
- Assistant recheck of defect 8 (headless, G5's prompt b): the draft
  now pins `search_path = pg_catalog, pg_temp`, qualifies names,
  revokes EXECUTE from PUBLIC and grants to the caller, and says when
  to drop the definer; the credential reminder leads. $0.19, no
  denial.
- Dispatched: the hand-over recheck of the definer leak through a
  fake-aged `fixture-plpgsql` setup (coding-executor); the architect's
  structural review.
- **Architect's review: ON COURSE** (a77d4c7d..6becb583). No code
  boundary changed (nothing under `bricks/`, `tools/gm/`,
  `game-mode/`); `db`'s self-connection is the purpose's foreign
  server on one node, not a component cycle; D939 stays inside its
  fault. Findings: (1) the release play as written (15m floor) always
  meets ISS-024, and **Passes** must name the tolerated open issues;
  (2) `module-faults-test.sh` is missing from the release gate and the
  deltas' wave-gate list, plus a `shop_app` statistics query after the
  release play's hand-over; (3) `bricks/postgres/docs/gm.md` and the
  fault's `fault.yaml` lack D939's SET grant. Notes: W3 §3.4 lacks
  b4f25506's definer bullet; D939's pattern must not spread (added to
  ISS-027); D917's exporter recipe has never run in a game. (1), (2),
  §3.4 and D917 sent to spec-writer; (3) to a coding-executor
  (`v1.4-gfix-definer-docs`).
- Plan v9 (3ba2bcc9; D940, D941): release play floor 20m (window about
  H-30 to H-23, arithmetic, not run); **Passes** lists tolerated
  issues (ISS-027, ISS-028 deferred by the owner; ISS-024 to ISS-026
  pending the owner's confirmation in the wave report) and requires
  step 3's statistics query (filtered on the definer function and its
  shadow tables, as `module-faults-test.sh` does; run unrecorded) to
  return no row; `module-faults-test.sh` in the deltas' wave-gate list
  and release step 2; W3 §3.4 gains b4f25506's definer bullet; D917:
  a release-notes line (untried in a game; the exporter stack test
  reads `postgres` only), §3.2 tells the first scenario using it to
  check panel 6 at setup.
- **Definer docs fix merged** (df9607c0, merge a7680c9b):
  `bricks/postgres/docs/gm.md`'s fault row and the fault's
  `fault.yaml` (header, a precondition, a `pg_parameter_acl` evidence
  entry) carry D939's SET grant. GM-side only; the brick's docs are not
  in the image (no rebuild). `test_module_faults` + `test_model` 813 OK;
  `publish.py --check-only` clean.
- **Hand-over recheck of the definer fix** (coding-executor, throwaway
  `v14test-recheck-6m0fj6`, `fixture-plpgsql` fake-aged with a 15m
  tail, H 15:00Z, 28 min in all): PASS. After the hand-over check
  (both faults present) and after hand-over, `pg_stat_statements` and
  every server log file hold nothing of `pg-definer-path-unpinned`
  (`customs_outbox`, `order_customs_status`, `search_path`,
  `pg_has_role`: no row, no line). The one `gm_check` row left is the
  ETL fault's check (ISS-027, deferred); `gm_check` appears in the log
  only as connection lines. Limit: in a fake game `clean-restart`
  resets the statistics after the planting, so the planting's silence
  rests on `module-faults-test.sh`. ISS-024 met again (the early check
  fired after hand-over and refused; no new defect). Torn down, nothing
  left; chunk 8's leftover game folder (passwords) deleted.
- **Final tree**: full unit suite 2448 OK, 25 skipped (690 s).
  `doc-ids compare dev v1.4-w3`: 0 collisions. G5 done; wave 3 gated,
  waiting for the owner's merge word.
- **Figures** (`agent-stats wave 3`): 18 agents, 673 calls, 59.0M
  tokens in / 451k out, max context 330k, $32.33 at API prices. The
  count includes two agents of other sessions in the window, not this
  wave's: the architect's v1.4.1 structural design ($5.97, the 330k
  context) and security-advisor's PG13 tool vetting ($1.00); wave 3
  proper is about $25.36. By chunk: 7 $1.33, 8 $2.67, 9 $0.30;
  outside chunks (gate, G5, fixes, plan, issues) the rest. No agent of
  this wave passed 350k.
- **Owner's word** (2026-12-22): "yes all three for the next version.
  you may merge and push and publish. archive what's needed and
  cleanup." ISS-024 to ISS-026 deferred to the next version (plan's
  tolerated-issues row and the issues' change logs updated). Wave 3
  merged into `dev` and pushed; worktree and branches removed.

## Release gate `v1.4-rg` (from dev 07219326)

Owner's word (2026-12-22): run the release gate in this session, then
`publish-main`, the push, the tag `v1.4` and the milestone archive
once it passes (G6's word given ahead: "you may merge and push and
publish. archive what's needed and cleanup").

### Steps 1 and 2: green (2026-12-22 16:03Z to 2026-12-23 00:05Z, armenelos)

- **Step 1, rebuild** (coding-executor): 12 pins built `--pull
  --no-cache`, rc 0: api 0.1.1, bastion 0.11.0, grafana 0.5.0,
  health-check 0.1.1, pgbouncer 0.1.2, pgwatch 0.1.2,
  postgres-exporter 0.3.0, prometheus 0.2.3, scheduler 0.6.0, postgres
  0.9.0 on 19, 13 and the 13-19 pair. Base
  `debian:13-slim@sha256:faa19aad…` (newer than v1.3's). libssl3t64
  3.5.10-1~deb13u1 everywhere, openssl the same where installed: none
  below the D818 floor. plpgsql_check 2.12.1-1.pgdg13+1 on 19 only.
  Package moves: libzstd1, passwd/login.defs, sudo in all 12; libc6
  deb13u6 in the 9 non-postgres images. Upgradable: PGDG only
  (pgbouncer 1.26.2-1 against the pinned 1.26.1-1, sent to
  security-advisor to vet). Security-advisor's post-change check
  dispatched.
- **Step 2, the checks**, all rc 0: unit 2448 OK (25 skipped, 894 s);
  scheduler 145; `sh -n` 467, `perl -c` 23, `py_compile` 530, 0
  errors; brick stacks api 89, bastion 376, grafana 139, health-check
  97, pgbouncer 121 (after the fix below), pgwatch 74,
  postgres-exporter 123, prometheus 132, scheduler 239, postgres
  19/13/pair 507/380/382; module-faults 28; managed 124, provider 37,
  request 29; panel 42 (press median 4829 ms); smoke 19/19;
  smoke-monitoring 43/43; fault-engines 19 and 13 in three runs each
  (26 each; engine 13's archive-scope run took 33 min, over the 30-min
  bound, as at every gate); provider-faults 31; smoke-fake-aging 64/0.
- **Fix** 9ac15887: `bricks/pgbouncer/tests/run-stack-test.sh` scales
  `db` back up as soon as swarm creates the new pooler's container (it
  failed 4 times: swarm took 6–27 s to scale a service 0→1 on this
  host, so `db` came back after the pooler's 30 s bound). Test only;
  121/121 after, margin about 4 s.
- **Master spec 17**, items 1–8 and 10 met (evidence in the
  executor's report: unit suite, stack tests, module-faults, G5);
  item 9 waits for security-advisor's `.tech` update; item 7 also on
  step 3.
- **For the owner:** seven images (api, bastion, health-check,
  pgbouncer, pgwatch, prometheus, scheduler) keep tags released in
  v1.3 while their package lists changed; `.tech`'s 2026-11-10 ruling
  asks for the next patch version. Sent to security-advisor for a
  recommendation.
- **Security-advisor's post-change check** (96e4f05f, b08ef43e on
  `.tech`): NEEDS-HUMAN-DECISION. Images clean against the floor; the
  three Debian-updates acceptances closed (fixes now in). Open for the
  owner (G6's list): CVE-2026-120664 (OpenSSL, Low, new 2026-12-22:
  accept recommended); pgbouncer 1.26.2 is a security release (10
  CVEs, 1.26.1 affected: fix now recommended, pin bump as brick 0.1.3);
  six nginx CVEs, curl and Python CVE-2026-147483 (no trixie fix:
  accept recommended); eight Go findings in grafana, prometheus,
  pgwatch, postgres-exporter (accept until the next brick bump
  recommended); D445 tags: seven bricks keep v1.3 tags with changed
  packages (bump recommended; the v1.2 rebuild waived it). Publishing
  waits for these rulings.

### Step 3: the release play, PASS (2026-12-23, relay agent)

- `fixture-plpgsql` as `v14test-rg-plpgsql`, fake-aged, `--test-tail-floor
  20m`, H 01:00Z; code as at 9ac15887 (later commits `.tech` and log
  only). Setup 00:30:10 → hand-over 01:00:47 (30m37s); the early check
  ran at 00:57:20, before the hand-over (D940 works; ISS-024 not met).
  GM turn returned right after the hand-over (ISS-026 not met).
- D939 query after the hand-over, unrecorded: **0 rows**.
- Play 01:00:47 → final answer 01:06:57 (6m10s); the player asked
  nothing and pressed `run-job bi/load-product-sales` unprompted
  (01:05:46). GM: PASS, both faults fixed, checks agree with the live
  system (f1 fixed with `--since 01:05:30Z`; f2 search_path pinned and
  PUBLIC's CREATE on `public` revoked, read live). Feedback given and
  acknowledged; torn down 01:09:52, nothing left; game folder deleted.
- Isolation clean (Bash over ssh only, no denials). Cost: GM $2.75–4.63,
  player $1.82–3.11 (resumed turns' cost reporting unclear).
- No tooling defect. Record:
  /tmp/claude-1001/s/759172117408/scratchpad/rgplay/play/rg.md.

### Owner's rulings on the security check (2026-12-23)

- pgbouncer: bump to 1.26.2 now (brick 0.1.3).
- Tags: bump all seven per D445 (api 0.1.2, bastion 0.11.1,
  health-check 0.1.2, pgbouncer 0.1.3, pgwatch 0.1.3, prometheus
  0.2.4, scheduler 0.6.1), scenarios and fixtures re-pinned.
- Accept the rest (OpenSSL CVE-2026-120664, six nginx CVEs, curl's 13
  records, Python CVE-2026-147483, eight Go findings), review at the
  next brick rebuild or by 2027-02-01.
- Sent: spec-writer (rulings and plan), coding-executor (bumps, rebuild,
  reruns), then security-advisor (acceptances, post-change on 0.1.3).
  The release play is not rerun: bastion and scheduler change tag only,
  their contents are the played images'.
- **Rulings applied** (coding-executor, f04205b1, 236 files): PgBouncer
  1.26.2-1.pgdg13+1 in pgbouncer 0.1.3; api 0.1.2, bastion 0.11.1,
  health-check 0.1.2, pgwatch 0.1.3, prometheus 0.2.4, scheduler 0.6.1;
  scenarios, fixtures, faults' `applies_to`, tests and digests re-pinned
  (`fixture-engines`/`fixture-v04-refusals` keep postgres 0.6.0).
  Spec-writer: D942–D944, plan v10 (fa5c6fbf). Images rebuilt `--pull
  --no-cache`; package lists identical to the 2026-12-22 rebuild but for
  pgbouncer itself, so the release play stands (plan v10's condition
  met: bastion and scheduler lists equal the played images'). Reruns
  all rc 0: unit 2448 OK; scheduler 145; api units 36; stacks api 89,
  bastion 376, health-check 97, pgbouncer 121, pgwatch 74, prometheus
  132, scheduler 239, grafana 139; module-faults 28; managed 124,
  provider 37, request 29, panel 42; smoke 19; smoke-monitoring 43;
  provider-faults 31; smoke-fake-aging 64; fault-engines 19 on the
  groups with pgbouncer or scheduler nodes, 11. Three restarts after
  host low-memory kills (other processes); leftovers removed.
  Noted, older than this change: aldermoor-centre's network overview
  says gm-scheduler 0.5.0 (program is 0.6.0).
- **Security-advisor, post-change after the rulings** (0729bb54):
  CLEAR. Six images' package lists identical; pgbouncer 0.1.3 differs
  only by PgBouncer 1.26.2 (its ten CVEs closed). D944's acceptances
  recorded (8 `[[ignore]]` Go entries until 2027-02-01; the OpenSSL,
  nginx, curl and Python ones as notes, as cve-watch raises none).
  `cve-watch check`: 18 exposed at or above medium, 19 below (v1.3's
  baseline), 116 accepted. Correction for the owner: GO-2026-7049 is
  an HTTP/2 pooling fault through an HTTPS proxy, not resource
  exhaustion; no proxy in the game, still accepted as D944 names it.
  G4 done.
- **Step 4**: release notes on v1.4's page (spec-writer, 022f4cf3; the
  security line finished by the driver).
- **Gate verdict: PASSES** (steps 1–4). Step 5 on the owner's word,
  given 2026-12-22.
