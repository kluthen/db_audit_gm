# v1.4.1 — Wave log

The driver's execution record for [build-plan.md](build-plan.md).

## Wave 1 (chunks 1, 2, 3, 4) — started 2026-12-23

- **G1 cleared** 2026-12-23: v1.4 released (D945); `v1.4.1-spec` merged
  into `dev` (59ed2913); the architect's re-measure of `map.md` and
  `design.md` (ed65c8d9: every cut holds, cuts 4 and 5 with
  corrections); spec-writer's re-read, plan v2 7a3ee1bb (D948, O402
  raised) and v3 94e15247 (the architect's six corrections). G2 cleared
  2026-12-22 (D937).
- The owner, 2026-12-23: "ok let's go".
- Wave branch `v1.4.1-w1` cut from `dev` 94e15247, worktree
  `/home/bastien/work/db_audit_gm-wt/v1.4.1-w1`. κ = 2.
- No documentalist preflight (no intent record, plan's deltas).
- Capture W1 (`interfaces.md` §1–§3, for chunks 2, 3, 4): dispatched to
  `spec-writer` on the driver's behalf, as v1.3's and v1.4's were.
- Chunk 1 (probes, no capture) dispatched to a `chunk-builder` in
  parallel, branch `v1.4.1-c1-probes`.
- Open for the owner: O402 (G5 without fake aging; blocks only G5).
- **Capture W1** written: `interfaces.md` §1–§3, d5a43af4 (spec-writer),
  D949 (the kit asks the loader for every image; 36 names re-exported),
  D950 (a version's file joined into today's data shape; an unproven
  file is no fault of the brick; an upgrade image's tag names both
  releases), D951 (a game's record holds the exact release; an upgrade
  node names both, `release` and `pair_release`). Plan v4 in the same
  commit: chunks 2, 4, 12, 15 adjusted, nothing moved. No open question.
  **For the owner**: `pair_release` reads the approved spec's release
  key as applying to both versions of an upgrade node; cheap to rename
  until chunk 4 builds it.
- Chunk 2 dispatched (chunk-builder, branch `v1.4.1-c2-test-kit`),
  beside chunk 1 (κ = 2). Chunk 3 next, when a slot frees.
- **Chunk 2 merged** 29a14e96 (24509fbf). Unit suite 2467 OK, 25
  skipped; `publish.py --check-only` clean; postgres-exporter stack test
  123 PASS, api 89 PASS (exit 0, nothing left). Left for the wave gate:
  the other eight stack tests, postgres with `GMTEST_ENGINE=13` and with
  `GMTEST_PAIR=19`. Stack test objects are `gmtest-*` (the scripts fix
  the names), not `v141test-*`. Risk routed to spec-writer: `kit_ready`
  counts the base check as a pass (W1 §1.2), so a real script whose every
  `applies` part is not applicable still exits 0 (bears on chunks 9, 11).
  Figures: 1 agent, 49 tool calls, 5.8M tokens in / 55k out, max context
  213k, $1.63.
- Chunk 3 dispatched (chunk-builder, branch `v1.4.1-c3-engines`); its
  brief notes that `tools/brick-test/lib.sh` now imports seven of the
  moved names from `tools.gm.model`.
- **D952** (spec-writer, 0aaa6de1; interfaces v2, plan v5): the base
  check's pass no longer makes a run green by itself; exit 0 needs a pass
  of the script's own; health and other unranged checks still count;
  `applies` may guard only the two parts `ranges.md` lists (`postgres`'
  test); chunks 9 and 11 get the guard in their Done when. No owner
  question (enforces the approved rule). Kit fix dispatched to a
  `coding-executor` on branch `v1.4.1-c2fix-kit`, before the wave gate.
- **Chunk 1 merged** 74f6252c (c43154fc), probes run at 0e037d6f;
  results in `grounding.md`. Hold: point 2 with conditions (the version
  files must be joined in all three readers of `brick.yaml`:
  `check_brick_dir`, `find_definition`, `catalogue._read`), point 3
  (123 PASS from a published tree), Prometheus 3.13.7 (132 PASS), point
  5 (13-to-19), point 6 (13's 11 settings reproduced), the definer fault
  on 13 with a second form (planted exit 1, pinned 0, broken 1; session
  `postgres`). **Fail**: postgres_exporter 0.20.1 does not build (no
  `--datasource.uri`/`--datasource.pass-file` before 0.21; variables give
  121 of 123) — chunk 6, touches G4; pgwatch 4.2.0 starts but fails 11
  of 75 (Prometheus sink serves each measurement once; extra labels break
  `gm-restart-pgwatch`'s match) — chunks 10, 8. `check-psql`'s
  statements show on 13 in `pg_stat_statements`, point at no fault;
  chunk 9 should still hide them. One short `docker run` (`--help`, no
  network) ran without the lock. Figures: 1 agent, 93 tool calls, 12.0M
  tokens in / 62k out, max context 250k, $2.42.
- Results sent to the architect (structural verdict), then spec-writer
  (plan), before chunk 4 starts.
- **Architect's verdict on chunk 1** (a934beb7, `design.md` facts in
  6.1, 6.2, 13, 14): no probe breaks a cut or condition; no owner ruling.
  Join stays one function (`join_engine_files`) for all three readers
  (chunk 4). Exporter 0.20: per-version start-up form inside the brick,
  decided at build time, within cut 3 (chunk 6); advised against a config
  form in `additions:`. pgwatch 4.2: cause confirmed in source (cache
  cleared on every read); new: the brick's own health check (GET
  `/metrics` every 10 s) and `gm-validate` empty it too; 4.2 stays the
  target, Prometheus its only regular reader (chunks 8, 10). `inspect`
  takes two images (chunks 5, 9). Rest are plain corrections (9, 14).
  Corrections sent to spec-writer. Owner notes (no ruling): at G4, 0.20
  adds only because the brick was first taught the older start-up form;
  on 4.2 a hand reading of pgwatch's page leaves a short gap in graphs.
- **Chunk 3 merged** c81379c4 (a05e06a2). `engines.py` imports only
  `base`; 36 names textually identical and the same objects through
  `model`; structure test 7 tests, fails on a planted upward import;
  unit suite 2474 OK, 25 skipped (12 min 25 s); `test_brick_kit` 16
  pass; `publish.py --check-only` clean. Note for chunk 4: patching
  `model.<moved name>` no longer reaches calls inside `engines`.
  Figures: 1 agent, 23 tool calls, 996k tokens in / 16k out, max context
  71k, $0.41.
- Chunk 4 waits for spec-writer's plan revision from the probes (its
  join instructions), then starts (senior-executor).
- **Plan v6** (spec-writer, 0f7b741e; D953 version differences live in
  the brick's programs, D954 `inspect` reads two images; capture W1 v3):
  chunks 4, 5, 6, 8, 9, 10, 14 and G3, G4 adjusted, nothing moved.
  Master spec 4.3 (`inspect`) worded as a precision, no acceptance item
  changed: told to the owner.
- **Kit fix merged** d0a0c05c (e6a351bd, D952): `kit_end` needs a pass
  beside the base check. Unit suite 2469 OK before the merge;
  `test_brick_kit` 18 OK after; api stack test 89 PASS.
- Chunk 4 dispatched (senior-executor, branch
  `v1.4.1-c4-engine-files`). Last chunk of the wave.
- **Chunk 4 merged** ee22f3f4 (b85ba14e), senior-executor. Each row of
  4.4 and each refusal of 4.5/W1 §3.6 tested on its text; a tool file
  without PostgreSQL fields loads; a game recorded before renders (restart
  itself not run); adding a version changes no overview digest. Full
  suite 2561, 1 failure (`test_aging` verb list lacked `engine`), fixed
  in the commit; related 116 OK on the merged branch; full suite not
  rerun (wave gate). Choices to confirm: see the chunk's Record. Risks:
  `engines.py` 1186 lines (split is the architect's call); a build
  argument named like one of `show`'s own variables would overwrite it
  in an `eval`. For chunk 5: reader/writer names in `engines.py`
  (`load_brick` … `choose_version`), `RECIPE_REQUIRED`/`_OPTIONAL`,
  `SOURCE_TYPES`. For chunk 15: `scenario-format/SKILL.md` still says
  adding an engine bumps the brick. Figures: 1 agent, 58 tool calls,
  7.5M tokens in / 111k out, max context 323k, $5.26.

### Wave 1 gate — started 2026-12-23 14:56 UTC

- Every chunk merged. Gate run dispatched to a `coding-executor`
  (verification level: wave gate); the architect's structural review in
  parallel (reads only).
- **Architect's structural review: ON COURSE** (read-only, on 561fb966
  against 94e15247). Five new dependencies, all downward; no new cycle
  (the existing 25-module knot unchanged; `base`, `engines` outside it).
  `engines.py` not split (one responsibility; `list --newer` belongs in
  `engineadd.py`). Chunk 4's choices all confirmed. Findings for later
  chunks, sent to spec-writer: chunk 5 gains `engines.py` (remove and
  restore functions, sole writer) and a re-read with `find_definition`
  after each write, restoring on any missing item (the writer accepted
  three files the loader refused); `_build_arg_problem` refuses `show`'s
  own names, `KNOB_`/`READS_`/`KIT_`/`GMTEST_` and `PATH`; chunk 9's
  `postgres` stack test moves to `engine show` with the files; chunk 12
  keeps the joined `pair_with`. Suggestion: one find-a-brick-by-id
  function for `lib.sh`, `_cmd_engine` and chunk 5. The architect's
  context passed 350k (407k): it has carried G1's re-measure, the probe
  verdict and this review in one session; a fresh one for wave 2.
- **Plan v7** (spec-writer, 34e9f543; D955 a written version file counts
  only once the loader accepts the brick, else the previous state is put
  back; D956 chunk 4's choices confirmed, build-argument names refused;
  capture W1 v4, §3.7 corrected: `pair` is never filled). Chunks 5, 6, 9
  (split rule: the stack test's switch to `engine show` moves into 9a),
  12 adjusted; one find-a-brick-by-id function in `model.py` (chunks 5
  and 7 both edit `model.py` in wave 2, flagged and argued safe); chunk 5
  refuses a brick that already has a missing item before writing.
  Nothing moved; no open question.
- **Gate: PASSED** (coding-executor; armenelos, 2026-12-23 14:57–16:53
  UTC, at 561fb966; later commits touch `specs/` only, lints and
  publish check rerun clean on f56e0bed). No failure, no fix commit.
  - Unit suite 2561 OK, 25 skipped, 622 s (one pre-wave
    `DeprecationWarning`, `model.py:5255`).
  - `sh -n` 266 files, `py_compile` 536, 24 YAML files, publish check,
    `doc-ids lint spec`, `doc-get lint plan` (16 chunks), catalogue
    check: all clean. `shellcheck` not installed.
  - Stack tests, images already built, all 0 failed / 0 n/a: api 89,
    bastion 376 (13.6 min), grafana 139, health-check 97, pgbouncer 121,
    pgwatch 74, postgres 507 (11.7 min), postgres-exporter 123,
    prometheus 132, scheduler 239 (24.7 min: 5 min under the limit; its
    header still says about 20), postgres on 13: 380, 13 with pair 19:
    382.
  - Smoke `bookshop-new-server`: 19 PASS, 23 s, torn down.
  - Docker: nothing of the gate's left. 26 empty anonymous volumes
    appeared in the window, probably another project's
    (`rh-melon-redis` recreated meanwhile); left in place.
- G3: no dependency changed and no image rebuilt in wave 1, so no
  post-change check is due. No documentalist sync (no intent record).
- `doc-ids compare dev v1.4.1-w1`: 0 collisions.
- Wave figures: 8 agents, 407 tool calls, 44.0M tokens in / 377k out,
  max context 426k (spec-writer, which carried captures and three plan
  revisions in one session: marked; fresh one for wave 2), $23.20; by
  role spec-writer $10.22, senior-executor $5.26, chunk-builder $4.47,
  driver $2.20, coding-executor $1.04. The architect's session (407k)
  is not counted in the wave's tags.
- **For a fresh driver**: wave 1 gated, waiting on the owner's word to
  merge `v1.4.1-w1` into `dev` (not pushed). Branches kept:
  `v1.4.1-c2-test-kit`, `v1.4.1-c3-engines`, `v1.4.1-c4-engine-files`,
  `v1.4.1-c2fix-kit` (removed with the wave). Open: O402 (owner, before
  wave 4's gate); G3 (chunk 9's pin, each later wave's post-change
  check); G4 (the owner's stop after wave 2; its text carries the two
  owner notes). Wave 2 (chunks 5, 6, 7, 8) needs capture W2 written by
  spec-writer at its start, as W1 was.
- **Merged into `dev`** 2026-12-23 as 6a33b0d9, on the owner's word
  ("ok"). Not pushed. Wave worktree and branches `v1.4.1-w1`,
  `v1.4.1-c2-test-kit`, `v1.4.1-c3-engines`, `v1.4.1-c4-engine-files`,
  `v1.4.1-c2fix-kit` removed. Wave 2 starts in a fresh session.

## Wave 2 (chunks 5, 6, 7, 8) — started 2026-12-23

- Wave 1 merged into `dev` (6a33b0d9). The owner, 2026-12-23: "let's
  work on wave 2".
- Wave branch `v1.4.1-w2` cut from `dev` 052c5d01, worktree
  `/home/bastien/work/db_audit_gm-wt/v1.4.1-w2`. κ = 2.
- No documentalist preflight (no intent record, plan's deltas).
- **Capture W2** written by a fresh `spec-writer`: `interfaces.md` v5,
  W2 §1–§4, d1ce8ab5. D957 (the command works on the branch it commits
  to; a refusal or failure puts back branch and file; its commit skips
  the user's hooks; `test` commits only when the file does not already
  name this brick version), D958 (recipes gain optional `reads` and
  `note`), D959 (`blind_monitoring` in the answer key; the loader
  refuses a scenario lacking one when a fault leaves monitoring out),
  D960 (what counts as data per tool; pgwatch and health-check readings
  over ten minutes old do not count). Plan v8: chunks 5, 6, 7, 8, 10 and
  the shared-lists paragraph adjusted; nothing moved. A short probe
  under the Docker lock (`v141test-w2probe*`, removed) confirmed the
  data rules. Nothing for the owner.
- Dispatch notes: chunk 7 grew (three `blind_monitoring` entries in
  `aldermoor-centre`, one in `fixture-lab`, their documents and
  digests, and `monitor_sources` in `model.py` for chunk 8); chunks 6
  and 7 both touch `aldermoor-centre`'s digests, the second to merge
  recomputes them; chunk 8 makes the hand-over check take its full 75 s
  with a blind pgwatch source.
- Chunks 5 (senior-executor, `v1.4.1-c5-engine-add`) and 7
  (chunk-builder, `v1.4.1-c7-ranges`) dispatched side by side.
- **Chunk 7 merged** cc72f71b (31e3cbbd). Targeted suites 955 OK after
  two existing gap tests gained a `blind_monitoring` entry; the full
  suite (before that fix) had 6 errors, all traced; full rerun left for
  the gate. `publish.py --check-only` clean. Reading sent to
  spec-writer: fault and domain `engines` still judge only the version
  handed over (as `ranges.md` says; counting both broke
  `fixture-engines` with `pair: "19"`), while option, `reads` and change
  check count both versions of a pair node. `aldermoor-centre`'s
  digests updated by hand (chunk 6 recomputes if it merges second); the
  two scenario `README.md` tables filled by hand, not regenerated:
  **regenerate with `scenario-document` at the gate**. Chunk 9:
  `OPTION_ENGINES` still there, ignored when `brick.yaml` has `engines`.
  `model.py` +270 lines. Figures: 1 agents, 59 tool calls, 5.2M tokens
  in / 45k out, max context 161k, $1.36.
- Chunk 8 dispatched (chunk-builder, `v1.4.1-c8-monitor-data`), beside
  chunk 5.
- **Pair-range reading settled** (spec-writer, 79e2a3d0, D961): the
  builder's reading holds. On an upgrade node a fault's or a domain's
  range is judged on the version handed over; an option, a tool's
  `reads` and a change check count both. W2 §3 (interfaces v6) gains a
  table; one `ranges.md` bullet made precise; plan v9. No code change,
  nothing moved. **For the owner's wave report**: `ranges.md`, a
  companion of the approved spec, had that bullet sharpened (D961); no
  acceptance item changed.
- **Chunk 5 merged** 73e1a3c0 (885cb9bd), senior-executor. Unit suite
  before the merge 2676 OK, 25 skipped (12 min); on the merged branch
  the 8 related modules, 264 OK; full rerun left for the gate.
  `publish.py --check-only` clean. By hand: APT resolves PostgreSQL 15
  (15.20, pgcluu 4.0-2) and MySQL 8.4 (8.4.13.1); GitHub the exporter
  0.20 (0.20.1 and checksum); a throwaway brick through a failed and a
  good `add`, `list --newer` and an interrupted `test` under the lock,
  images removed. Figures: 1 agents, 62 tool calls, 10.1M tokens in /
  134k out, max context 336k, $6.31.
- Chunk 5's report items held chunk 6 back: sent to spec-writer
  (`bricks/CATALOGUE.md` goes stale after a one-file addition and its
  unit test fails on `dev`; W2 §1.4 row 11 looks for `dbagm.game` where
  deploy never puts it, the code also looks at configs and secrets; the
  builder's choices on hooks, committer, leftovers, no-recipe test,
  extra files; two risks) and to a fresh architect (`engineadd.py` is
  1,079 lines: split, and when).
- **Architect (fresh, read-only)**: split `engineadd.py` now, a pure
  move, before chunk 6 (G4's proof should run the code that ships):
  `runner.py`, `gitrepo.py`, `images.py`; `engineadd.py` keeps the
  steps, their undo and the report. No owner ruling (internal, cheap
  to reverse). Notes for chunk 12's capture W4 §1 passed to
  spec-writer.
- **Plan v10** (spec-writer, 50507a7c; interfaces v7, design §2):
  D962 the catalogue: the approved spec already settles it (6.3), the
  command commits one file, the red catalogue test is the reminder;
  chunk 6 shows the one-file commit failing `gmctl catalogue --check`
  and `go-sbom check` on a throwaway branch of `dev`, then a second
  commit (catalogue and inventory only) passing, the clone's catalogue
  untouched; chunk 15 gains: the GM reads versions from `gmctl engine
  list`, never runs `gmctl catalogue` in a game copy. D963 refusal 11
  corrected (configs, secrets, containers, services); the builder's
  choices accepted; chunk 12 renews a by-release pair on a raised
  brick and gains a `publish.py` pair-file test. D964 risks: chunk 12
  keeps a recorded end of life when the publisher gives none; SIGKILL
  needs nothing. D965 **chunk 17 inserted** (the split; chain 5 → 17 →
  6, three long, reason in the plan). Inserted chunk peeks: no intent
  record, no data register, no new dependency, so none due.
  **For G4**: the one-file commit alone turns `dev`'s catalogue and
  inventory checks red until the second commit, as the spec says.
- Chunk 17 dispatched (chunk-builder, `v1.4.1-c17-split`), beside
  chunk 8.
- **Chunk 17 merged** 06878d16 (2a4a2937). Pure move, checked by a
  syntax-tree comparison; `engineadd.py` 745 lines; full suite in its
  worktree 2704 OK, 25 skipped (679 s); after the merge
  `test_structure`, `test_engineadd` 86 OK. `publish.py --check-only`
  ran before the chunk's commit: rerun at the gate. Figures: 1 agents, 21 tool calls, 861k tokens in / 13k out, max context 78k, $0.39 at API prices.
- Chunk 6 dispatched (chunk-builder, `v1.4.1-c6-exporter`), beside
  chunk 8.
- **Chunk 8 merged** a14334ed (137cbdff). Full suite before the merge
  2722 OK, 25 skipped; after it `test_structure`, `test_aging`,
  `test_monitoring_data` 107 OK. `smoke-monitoring.sh` 49/49 (96 s),
  `smoke-monitoring-v05.sh` 35/35 (534 s), each tool passing healthy
  and failing after `NOLOGIN`. **pgwatch 6.2 on 13, recorded**:
  2026-12-23, a copy of `fixture-monitoring-v05` with `records` on
  `engine: 13`: exit 1, "pgwatch has NO data from records: only
  pgwatch_instance_up 1, in 75 s", every node healthy, health-check
  with data from the same node. Only `aldermoor-centre` declares blind
  entries; the other nine load and need none by their files (not
  deployed). New contract: `monitoring.py` and its in-node Perl
  reader (`GM_READ`, `GM_EVERY`, `GM_LIMIT`, `GM_SOURCES` in; one
  `GM <n> data|none <seen>` line per source out). **For chunk 10**
  (to spec-writer with the wave's other notes): the v0.5 fixture's
  `postgresql.conf` sets `log_autoanalyze_min_duration`, and a 13
  node does not become healthy with it. Risks for the owner: a
  database lost in the last ten minutes can still pass (D960's rule);
  the hand-over check asks nodes one after another, up to 30/75/300 s
  each. Figures: 1 agents, 55 tool calls, 4.3M tokens in / 44k out, max context 144k, $1.21 at API prices.
- **Chunk 6 merged** e037f6d8 (0fe7fb2f). **The G4 trial passed**, 0
  failures: output `/home/bastien/work/db_audit_gm-wt/v141test-chunk6-trial.txt`,
  work folder `/home/bastien/work/db_audit_gm-wt/v141test-engine-add`
  (106 MB, kept until the owner has seen G4). Exporter 0.20.1: resolve
  0–2 s, build 12 s with `--no-cache`, test 217 s. One commit of one
  file (`engines/0.20.yaml`), cherry-picked onto the scratch `dev`;
  `catalogue --check` and `go-sbom check` red on it, green after the
  second commit (`CATALOGUE.md`, `postgres_exporter-0.20.cdx.json`);
  the copy's catalogue untouched; `fernway-clinics-monitoring` loads
  on 0.20's release and is refused on another. Stack test 123/0 on
  0.21×19, 0.21×13, 0.20×19, 0.20×13. Unit suite 2708 OK on the
  chunk; 146 related OK on the merged tree. Figures: 1 agents, 91 tool calls, 12.7M tokens in / 64k out, max context 258k, $2.53 at API prices.
- Chunk 6's notes: **the swarm's VPS worker `vps-5718ad52`** took the
  13 test database's placement and refused it (pool overlap), eating
  the 180 s wait: any stack test may flake; nothing ran there, no node
  changed. Put to the owner before the gate. For chunks 9 and 10 (to
  spec-writer): pgwatch and pgbouncer tests still use the `postgres`
  seed, likely failing on 13; the trial script needs a scenario using
  the brick with no generated overview or register; `.tech` lists
  only 0.21's inventory, a later addition adds its path by hand (6.3);
  `.tech`'s image notes still describe exporter 0.3.0.

### Wave 2 gate — 2026-12-24 08:30 UTC

- Every chunk merged (5, 7, 17, 8, 6). The VPS swarm worker
  `vps-5718ad52` drained for the gate on the owner's word (2026-12-24),
  set back to active after it; no other node change.
- **Gate: PASSED** (coding-executor; armenelos, 2026-12-24, at
  7f7edfdd–c54f9e39). No check failed.
  - Unit suite 2727 OK, 25 skipped, 842 s.
  - `sh -n` 474 files, `py_compile` 545, YAML 983 (every tracked
    file; wave 1 counted a narrower set), `publish.py --check-only`,
    `doc-ids lint spec`, `doc-get lint plan` (17 chunks), `gmctl
    catalogue --check`, `go-sbom check`: all clean. `shellcheck` not
    installed.
  - Docker 08:33–08:48 UTC: exporter build (cached) 1 s; exporter stack
    test 123/0 on the default PostgreSQL (129 s) and with
    `GMTEST_READS_ENGINE=13` (124 s); `smoke-monitoring.sh` 49/49
    (91 s); `smoke-monitoring-v05.sh` 35/35 (553 s); smoke
    `bookshop-new-server` 19/19 (33 s). Nothing of the gate's left.
  - Fixes, each its own commit, all traced to chunk 6's raise to 0.4.0:
    c54f9e39 `aldermoor-centre` and `fixture-lab` documents regenerated
    (chunk 7's hand-filled blind tables were right; the exporter rows
    lacked `, engine 0.21`); d207cdbc nine more documents, the same row;
    64fd5f0d the overviews' exporter lines `0.21.1` → `0.21`
    (`aldermoor-centre`, `skerrow-ferries-repatriation`, two clinic
    fixtures' handouts), as the skill and the specs say. 902 related
    tests OK; 49 scenarios load and 17 refused, the same set as on
    `dev`. No test compares a document's node rows or an overview's
    Applications lines with the inputs: recomputing digests cleared
    the staleness without the text being regenerated.
  - Found, older than this version, not fixed: `aldermoor-centre`'s
    overview (and the two clinic fixtures) still say scheduler 0.5.0
    where `brick.yaml` gives 0.6.0 (since v1.3, player-facing);
    `wrayholme-allotments-migration`'s node blocks carry an engine the
    template's node line lacks; `skerrow-ferries-repatriation`'s
    vendor app with no version and its managed database line follow no
    rule of the skill. For the owner.
- **Architect's structural review: ON COURSE** (fresh session, at
  7f7edfdd). All dependencies down, no new cycle, `engines.py` the
  folder's one writer. In a throwaway clone, `prometheus` converted by
  data alone with nothing under `tools/` changed (chunk 13 holds).
  Findings breaking later chunks, folded into **plan v11** (spec-writer,
  02ed2cbc): D966 the kit gives the database version and a seed fit
  for it (`kit_pg_seed`, capture W3 §3 written now), chunk 10 owns the
  `lib.sh` change, chunk 11 moves four tools' `stack.test.yml` off the
  literal 19 path and removes `engine_seed` and the exporter's own seed;
  D967 chunk 10 drops `engine-add-test.sh` (no `pgwatch` scenario
  without generated files) and proves 4.2 by its own commits; D969
  chunk 12 first moves the report to `enginereport.py`, W4 §1 names the
  undo, the proof, the test's environment, the scenario line, and a
  failed pair run leaves `15.yaml` and `17.yaml` byte for byte; design
  §9 counts a new monitoring tool's `WAYS` entry; chunk 9 drops
  `model._range_text`; chunk 15 says a new inventory's path goes into
  `.tech` by hand. D968 unused. Nothing moved between waves. `model.py`
  is 10,139 lines: the architect records it in `architecture.md` at the
  close.
- **G3, post-change check: CLEAR** (security-advisor, fe4be5af `.tech`):
  exporter still 0.21.1, same binary; the 0.4.0 image differs only by
  `sudo` u8 → u9 (a regression update); D944's findings for this brick
  reviewed, unchanged (no trixie fix for the OpenSSL CVE; the Go
  findings wait on a new exporter release, internal per D648). The
  pre-existing `cve-watch check` exit 1 (37 exposed findings in other
  bricks, 8 internal on 13) is unchanged. Nothing for the owner.
- No documentalist sync (no intent record).
- `doc-ids compare dev v1.4.1-w2`: 0 collisions.
- Wave figures: 14 agents, 553 tool calls, 57.8M tokens in / 534k out,
  max context 493k, $28.86; by role spec-writer $8.52 (4 agents),
  senior-executor $6.31, chunk-builder $5.49 (4), driver $3.93,
  architect $2.40 (2), coding-executor $1.68, security-advisor $0.53;
  by chunk 5 $6.31, 6 $2.53, 7 $1.36, 8 $1.21, 17 $0.39, outside chunks
  $17.06. **Marked**: the capture W2 spec-writer reached 493k (capture
  plus a probe under Docker, plus GitHub and index reading, in one
  session); wave 3's capture goes to a fresh one, split by section if
  it runs long.
- **For a fresh driver**: wave 2 gated, waiting on **G4** (the owner's
  stop: shown the trial
  `/home/bastien/work/db_audit_gm-wt/v141test-chunk6-trial.txt`, work
  folder `/home/bastien/work/db_audit_gm-wt/v141test-engine-add`,
  106 MB, to delete after G4) and the owner's word to merge
  `v1.4.1-w2` into `dev` (not pushed). Branches kept until the merge:
  `v1.4.1-c5-engine-add`, `v1.4.1-c6-exporter`, `v1.4.1-c7-ranges`,
  `v1.4.1-c8-monitor-data`, `v1.4.1-c17-split`. Wave 3 (chunks 9, 10,
  11) needs captures W3 §1 (chunk 9) and §2 (chunk 11) at its start;
  W3 §3 is written. Open: O402 (owner, before wave 4's gate); G3
  (chunk 9's PostgreSQL 19 pin and pinned pgaudit/pg_cron still served;
  each later wave's post-change check); the VPS worker stays a swarm
  member and may take a 13 test's placement (drain it for Docker-heavy
  gates, on the owner's word).
- **Report to the owner** 2026-12-24 (gate, G4 trial, figures, older
  findings). The owner: "ok fix what you can. read and acknowledged. You
  may merge and push." **G4 cleared.**
- Older findings fixed before the merge (coding-executor, render and
  compare): fa406006 scheduler 0.5.0 → 0.6.0 in `aldermoor-centre`'s
  overview and the two clinic fixtures' handouts (no other overview
  version differs); d4ed5c37 `wrayholme-allotments-migration`'s `db`
  and `db-new` node lines as the template gives them. 902 tests OK,
  publish check clean, loads unchanged (49 load, 17 refused), 50
  documents and 271 node rows with no difference. Not fixable here,
  filed as an issue: `skerrow-ferries-repatriation`'s vendor app and
  managed-database lines need a rule in the `network-overview` skill
  (a regeneration would overwrite them), and no test compares
  documents' node rows or overviews' version lines with the inputs.
- **O402 settled** by the owner 2026-12-24: (b), G5 fake-aged, about
  40 minutes, for this run (spec-writer, 75516bc7, D970; plan v12;
  definition of done item 2 unchanged, chunk 16's script proves it).
- G4 trial work folder `v141test-engine-add` removed after G4; the
  trial's output file kept beside it.
- **Merged into `dev`** 2026-12-24 on the owner's word, and pushed.
  Wave worktree and branches `v1.4.1-w2`, `v1.4.1-c5-engine-add`,
  `v1.4.1-c6-exporter`, `v1.4.1-c7-ranges`, `v1.4.1-c8-monitor-data`,
  `v1.4.1-c17-split` removed. Wave 3 starts in a fresh session.
