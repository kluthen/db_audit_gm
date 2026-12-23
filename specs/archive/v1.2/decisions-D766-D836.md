> **Archived 2026-12-23.** v1.2 was released on 2026-12-07 with v1.1 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); entries D766 to D836 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`.

- **D766 (2026-12-03, spec-writer under D679's delegation; the owner
  may revisit): v1.2's overlaps re-read against v1.1 as built.** Items
  2–5, 7–16 stand or are done; 1 stands with changes (D768, D769); 6
  changed (D767); new: the request limits (D770), the loop's lifecycle
  (D771), domain ranges (D772), O354 for the owner, v1.1's release as
  a gate. Now in: [v1.2 README](versions/v1.2/README.md#the-overlaps-against-v11-as-built-2026-12-03).
- **D767 (2026-12-03, as D766): the press log is written by
  `requests.py`, in its event form** (`seq`, `at` in game time;
  `request` and `outcome` the library's, `press`, `action`, `state`
  the panel's), not 6.7's separate UTC and scenario times: the library
  appends every event, and a second format would be a second writer.
  Now in: [v1.2 master spec](versions/v1.2/master-spec.md#67-the-press-log-and-the-state-file) 6.7;
  [control-panel-author.md](versions/v1.2/control-panel-author.md) 6.
- **D768 (2026-12-03, as D766): the panel kind on v1.1's layout:**
  `/var/spool/panel` linked to `/run/spool/panel` (the root filesystem
  is read-only), `/run/panel/state.json`, origins `cli` and `console`
  (`requests.py`'s fixed set), never `gm`. Now in:
  [v1.2 master spec](versions/v1.2/master-spec.md#66-fixed-behaviour-and-look) 6.6, 6.7.
- **D769 (2026-12-03, as D766): `bastion` 0.10.0 makes v1.1's request
  front serve every kind:** the form handler, its `fcgiwrap` gate, the
  spools, the sudoers lines and the limits file were Fogbank-only in
  the code. Still one handler, so "no web handler of its own" holds.
  Now in: [v1.2 master spec](versions/v1.2/master-spec.md#66-fixed-behaviour-and-look) 6.6.
- **D770 (2026-12-03, as D766): v1.1's request limits option covers the
  panel kind,** and `fit --request-limits on` is accepted in a game
  with a panel and no servers: the same front and the same risk.
  Now in: [v1.2 master spec](versions/v1.2/master-spec.md#66-fixed-behaviour-and-look) 6.6;
  [v1.2 access model](versions/v1.2/access-model.md#7-denial-behaviour) 7.
- **D771 (2026-12-03, as D766): the panel's unit lives as the
  provider's** (installed at deployment, presses refused before the
  hand-over), not started at the hand-over, a hook the code doesn't
  have; **and it delivers scheduled handouts and releases,** so it
  runs in any game that has either. Rejected: the scheduler delivering
  them, as it cannot write on the bastion. Now in:
  [v1.2 master spec](versions/v1.2/master-spec.md#66-fixed-behaviour-and-look) 6.6, 7.5.
- **D772 (2026-12-03, as D766): a domain gets an optional engine
  range,** checked by the loader as a fault's; `shop`'s `GRANT
  MAINTAIN` (17) would otherwise fail on a 13 node at `load-data`, not
  at the loader. Now in: [v1.2 master spec](versions/v1.2/master-spec.md#54-faults-and-engines) 5.4, 9.
- **D773 (2026-12-03, the owner: "approved"): v1.2's build plan v1 is
  approved as written (G1); O354 settled yes, `scheduler` 0.5.0
  re-raises the fill's own refusal (G6, chunk 3); D766–D772 kept, D770
  and D771 included.** All three as recommended. Resolves O354. Now in:
  [v1.2 build plan](versions/v1.2/build-plan.md#gates) G1, G6, chunk 3.
- **D774 (2026-12-03, capture W1, chunk 1): the engine pin.** A node's
  `Definition` carries `engine` (the default filled in) and `pair`;
  `implementation.yaml` records `{id, version, engine}`, `pair` when
  set; a brick without `engines:` has one implicit engine, its
  `technology.version`, so wave 1 loads every scenario as before; ranges
  are lists or comma-joined comparisons. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#1-the-engine-pin-chunk-1) §1.
- **D775 (2026-12-03, capture W1, chunk 2): images and the major.** One
  image key per pin, bare for the current engine; an engine's build
  passes `ENGINE`, `ENGINE_SOURCE` and its `source.packages` as build
  arguments; the image sets `PG_MAJOR`; the volume path takes an
  `{engine}` token the loader resolves, so the data stays at
  `/var/lib/postgresql/<major>/data` and a 19 node is unchanged. Generic
  argument names keep the tools free of `postgres`'s. Rejected: one
  volume at `/var/lib/postgresql` for every image, which would move a 19
  node's data. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#2-images-and-the-major-chunk-2) §2.
- **D776 (2026-12-03, capture W1, chunk 1): the panel, the answer key's
  `panel:` and `changes:`, and scheduled deliveries as loaded,** through
  `panelspec.expand` (every default filled in), with computed choices'
  tokens and the `cutover` template's expansion; release folders per
  node, mounted at `/opt/gm/releases/<release>/`. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#3-the-panel-as-loaded-chunk-1) §3–§5.
- **D777 (2026-12-03, capture W1, chunk 3): the scheduler's control
  commands,** `gm-scheduler-control <operation>`, root only through
  exec, idempotent, exits 0 to 3, one `control` log line each, the live
  state kept in the state directory, and `error_seconds` on the minute
  lines. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#6-the-schedulers-control-commands-chunk-3) §6.
- **D778 (2026-12-03, capture W1): in-play times are offsets from the
  hand-over,** `handover+<N>m`, for scheduled handouts and releases and
  a change's window, as v0.3's timeline writes `handover-<N>h`. A
  clock time would depend on when each game is handed over. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#51-in-scenarioyaml-as-loaded) §5.1, §4.
- **D779 (2026-12-03, chunk 1 as built): capture W1's loader interfaces
  amended.** `choice_values(choice, today, scenario=None)`, the `jobs`
  tokens needing the scenario (capture W2 says who passes it);
  `Scenario.scheduled` and `model.scheduled_deliveries(data)`, the raw
  data left as written; the answer key's `panel:` and `changes:`
  normalised only when present. `formats.md` stays chunk 13's. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#31-where) §3.1, §4, §5.1;
  [build plan](versions/v1.2/build-plan.md#chunk-5--the-panels-loop) chunks 5, 13.
- **D780 (2026-12-03, the owner, during chunk 1): the format's details
  the spec left open,** as chunk 1 checks them: an engine entry's
  `minor`, `built`, `knobs`; handouts' files; `queries.yaml` in a
  release folder; `gm/` paths, downtime in seconds, `data_loss: none`
  by default, `mapping/v<n>.yaml` with no gap. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#11-a-bricks-engines-as-loaded) §1.1, §4, §5.1, §5.2.
- **D781 (2026-12-03, chunk 1 as built): the `cutover` expansion's
  conditions.** Roll back's actions follow Start's "when there is one"
  and "when it is another node"; no held jobs, no `pause-jobs` or
  `resume-jobs`; states no button names are removed, which is how a
  blue/green declaration keeps Freeze and Close only (6.5). Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#35-the-cutover-templates-expansion) §3.5.
- **D782 (2026-12-03, chunk 1 as built): the domain range check reads
  `domains:` entries with `at:` only.** The one-domain form is a
  design-time source the GM copies and adapts, on no node of its own
  (formats.md, "Domain"); the GM's copy must suit the node's engine.
  Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#12-the-node-pin-and-the-pair-pin) §1.2.
- **D783 (2026-12-03, chunk 3 as built): capture W1's control channel
  and `status`.** A Unix socket, `/run/scheduler/control.sock`
  (`scheduler`, `0600`), its path derived from the status file's, so
  `scheduler.yaml` is unchanged; the live state in
  `/var/lib/scheduler/control.json`; `status` not logged, so chunk 5
  polls it freely. Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#61-the-wrapper) §6.1–§6.4.
- **D784 (2026-12-03, chunk 3 as built): runs on request and the
  maintenance gate.** A hold or a maintenance stops no run on request,
  so a migration job runs inside a maintenance window; the maintenance
  gates stream calls only. A scheduled run already going at
  `maintenance-on` writes on: O362, for the owner. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#62-the-operations) §6.2, §6.4.
- **D785 (2026-12-03, chunk 3 as built): `deploy-release` and
  `repoint`.** The deploy writes through directory handles, removing a
  planted symlink, keeps the previous files in memory only (a killed
  wrapper can leave them half-replaced on disk), exits 2 on an unknown
  release; `repoint` is saved and reapplied at start, ended by pointing
  back, stated for SQL only. Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#62-the-operations) §6.2.
- **D786 (2026-12-03, chunk 3 as built): the per-second count is taken
  as is.** `error_seconds` counts every second touched, up to about
  1.5 s over (10.9 s read 12, 50.7 s read 52), and only seconds a call
  ended in; chunk 11 reads it as is and states the rounding. Tolerance
  at the budget: O363. Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#64-the-log) §6.4;
  [build plan](versions/v1.2/build-plan.md#chunk-11--change-checks-and-the-downtime-measure) chunk 11, measurements.
- **D787 (2026-12-03, chunk 3 as built): O354's re-raise built.**
  `scripts.call(reraise=…)`, `fill.py` passing `FillError`; `gmctl
  fill`'s v1.1 check for the old line stays, for `scheduler` 0.4.0. Now
  in: [build plan](versions/v1.2/build-plan.md#chunk-3--scheduler-050-live-operations-the-per-second-count) chunk 3.
- **D788 (2026-12-03, chunk 3 as built): the READMEs' re-pin by sed
  stands until chunk 13.** No game deploys from `dev` meanwhile, but
  the skill says regenerate, never edit, and nobody checked the sed's
  text against a regeneration; chunk 13a regenerates every scenario and
  fixture README through the updated `scenario-document`. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-13--the-gms-skills-the-specs-and-the-game-assistant) chunk 13.
- **D789 (2026-12-03, wave 2 preflight, capture W2): the panel kind,
  its request, state file and front.** A choice travels as an object
  argument `{<choice name>: <value>}` (the library's value check), so
  `requests.py` stays unchanged; the state file carries a `history`
  the front and CLI wait on; the form handler keeps its path; the
  request limits move to a top-level `request_limits`; the choice date
  is the planned hand-over's, fixed for the game. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#8-the-panel-kind-and-a-press-chunks-5-6) §8, §9, §12.1.
- **D790 (2026-12-03, wave 2 preflight): wave 2 runs 4, 6, 7, 5, with
  the edges 6 → 5 and 7 → 5.** Chunk 5's stack test presses through
  `bastion` 0.10.0's wrapper (6 tests on a hand-written state), and 5
  amends `model.py`'s `valid_when` (W2 §11) after 7's checks there:
  two chains of two, W2 fixing 6 → 5. Now in:
  [build plan](versions/v1.2/build-plan.md#waves) waves, chunks 5 to 7.
- **D791 (2026-12-03, capture W2): `valid_when` runs as root on a
  named node**, as a sealed check, before the actions, 20 s each,
  recorded never blocking; `{script, on}` or a bare path defaulting to
  the change's `to.node`, else the only `postgres` node, else refused.
  Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#11-valid_when-checks-spec-d791) §11, §4;
  [control-panel-author.md](versions/v1.2/control-panel-author.md#11-example-the-cutover-template-and-a-report-run) 1.1.
- **D792 (2026-12-03, capture W2): `repoint-apps` moves an app's
  database connections**, those on the host its first stream (else
  job) uses, as seeded; `run-report`'s `on=` points the job's
  `connection:` or a script's `source`. The loader refuses an app with
  none and a cutover whose apps are not on its source. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#104-the-actions-on-the-nodes) §10.4.
- **D793 (2026-12-03, capture W2): a press's course.** Presses only at
  stage `handed-over`; `delay` after the last action; a failed action
  ends the press; a non-repeatable button is used by its accepted
  press; outage marks on the `done` events; a `complete` event added;
  deliveries count from the first hand-over. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#103-a-presss-course) §10.3–§10.6, §13.1.
- **D794 (2026-12-03, after chunk 7): Freeze's held jobs are a
  player field.** The expansion gives every button `holds` (default
  `[]`; the `cutover` Freeze button: its `held_jobs`, as written), the
  page prints it after the label, the lint checks it: the generator
  still reads the expanded panel alone. Built by chunk 5. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#32-the-expanded-panel) §3.2;
  [control-panel-player.md](versions/v1.2/control-panel-player.md#part-3--example-of-a-generated-game-page) Part 3.
- **D795 (2026-12-03, capture W3): the pair node.** Build arguments
  `PAIR`, `PAIR_SOURCE`, `PAIR_<NAME>`; one volume at `pair_path`
  `/var/lib/postgresql`; the active major in `gmstate`'s `pg-active`,
  exported as `PG_MAJOR` before s6 so every script follows it; the
  wrappers' verbs and allow-lists; the snapshot rooted at the volume.
  Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#14-the-pair-image-chunk-10) §14.
- **D796 (2026-12-03, capture W3, under D679's delegation): one
  configuration for both majors, and no pair standby in v1.2.** Per-major
  configuration directories would touch every script reading
  `/etc/postgresql`; no v1.2 mission uses the pair (chunk 15 upgrades
  by logical replication), so a pair with a standby is refused until a
  mission needs it. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#142-the-volume) §14.2.
- **D797 (2026-12-03, capture W3): change checks, downtime, mapping.**
  `check` runs `end_state` with `CHANGE_*` figures; downtime read per
  minute, planned by overlap with the outage marks, handed over in
  `downtime-<id>.yaml`; new optional `downtime.consumers` and
  `degraded_p99_ms`; mapping GM keys (`databases`, `key`, `sql`,
  `added_tables`), the digest line, one checksum SQL, `reference-<id>.yaml`.
  Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#15-change-checks-and-the-downtime-chunk-11) §15, §16.
- **D798 (2026-12-03, wave 3's preflight): wave 3's order and scopes.**
  Runs 8, 10, 12, 11, 9 (edges 8 → 9, 10 → 12 → 11); chunk 9 built on
  `dev` now, v1.1's known fill fixes being in, G2 a re-check; its 13
  run on a shop copy (`fixture-engines` never deploys); the five
  provider faults ranged `">=17"`; chunk 5's partial-deploy risk left
  a documented limit (no wave 3 chunk touches `panel.py`). Now in:
  [build plan](versions/v1.2/build-plan.md#waves) waves, chunks 8 to 13.
- **D799 (2026-12-04, chunk 8's pause): load-data's sourced runs on a
  source below 14.** Before each derivation, history or coherence check,
  a source node below 14 gives `gm_check` its read rights through the
  brick's `check-psql` (one definition of 13's read rights, already
  unseen and incremental); nothing on 14 and later. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-8--faults-and-domains-per-engine) chunk 8.
- **D800 (2026-12-04, chunk 8's pause): vet-core on 13 and the 30-minute
  runs.** A same-output speed-up of vet-core's key-function load
  (proved by hashed rows) and the runner's runs split; no domain range
  (it would move six faults), no JIT change (measured no gain), no
  longer test: a run still over 30 minutes stops the chunk for the
  owner. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-8--faults-and-domains-per-engine) chunk 8.
- **D801 (2026-12-04, chunk 8's pause): the runner's harness steps.**
  Commented unknown settings, `scram-sha-256` written in, +1G disk, the
  host-hygiene WARN, `too-soon`/`error` as `smoke-scenario.sh`: test
  detail, each logged; `tools/tests/legacy-faults/` (dev-only) keeps the
  shipped `bookshop-new-server` free of legacy overlays. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-8--faults-and-domains-per-engine) chunk 8.
- **D802 (2026-12-04, chunk 8 merged): chunk 8's deviations accepted.**
  13's `extract(epoch …)` returns double precision, so the `::numeric`
  fix had to reach the vet-working-time purpose and its copies;
  D799's tests sit with the sourced runs in `test_coherence.py`;
  `reports` stays one game (1135 s on 13), D800's limit being 30
  minutes, not a split. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-8--faults-and-domains-per-engine) chunk 8.
- **D803 (2026-12-04, chunk 10 merged): `pg_stat_statements` created on
  a temporary server.** Single-user mode gave it an OID below 16384 and
  no array type, which `pg_dump` and `pg_upgrade` read as built in;
  every engine. No repair of older clusters: no game outlives its image
  and none before 0.7.0 is upgraded or dumped by a mission. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#144-the-wrappers) §14.4.
- **D804 (2026-12-04, chunk 10 merged): `gm-pg-upgrade` as built.** Its
  choices within §14.4 (output and scripts in the players' log
  directory, sockets, ports, initdb's clean environment as a trap) are
  interface; four files outside Files accepted; the 03:30 UTC base
  backup a gate timing rule, not a fix in v1.2. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#144-the-wrappers) §14.4,
  [build plan](versions/v1.2/build-plan.md#workflow-deltas) workflow deltas, chunk 10.
- **D805 (2026-12-04, chunk 12 merged): the mapping's seed file is
  chunk 17's, in wave 3.** `bastion` 0.10.0 lacks W3 §16.2's
  `mapping-v1.md`; no later chunk touches the bastion, and wave 3's gate
  then tests it before chunk 16 deploys on it. It keeps 0.10.0
  (unreleased, no re-pin); run last, after 11 and 9, with a peek. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-17--bastion-0100-the-schema-missions-handouts) chunk 17, waves.
- **D806 (2026-12-04, chunk 12 merged): the schema handouts with it.**
  Master spec 8.3 hands the players `legacy-schema.sql` and
  `target-schema.sql` on the bastion; nothing built them either. Chunk 17
  makes them optional seed files, home only. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-17--bastion-0100-the-schema-missions-handouts) chunk 17, chunk 16.
- **D807 (2026-12-04, chunk 12 merged): the reference at setup is the
  GM's step.** `game-master-setup` runs `gmctl mapping reference` after
  the hand-over check, before the snapshot, as it runs the snapshot;
  `gmctl check` reruns it (O366's default). `scenario-format` gains a
  mapping template. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-13--the-gms-skills-the-specs-and-the-game-assistant) chunks 13a, 16.
- **D808 (2026-12-04, chunk 12 merged): `test_aging.py` accepted.** Its
  verb list had to name `mapping`. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-12--the-mapping-and-the-reference-migration) chunk 12.
- **D809 (2026-12-04, chunk 11 merged): the expected figures carry
  each table's `key`.** A mapping `key` other than the primary key (a
  natural key over a generated one) is kept, so `rows-match.sh` must
  order as the reference did; built at wave 3's gate. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#152-a-change-checks-inputs) §15.2, §16.4;
  [build plan](versions/v1.2/build-plan.md#workflow-deltas) wave gate.
- **D810 (2026-12-04, chunk 11 merged): D786's bound, both ways.** Live,
  a 65 s cutover read 63 s and a ~10.2 s stop 9 s: the maintenance acts
  before its `done` mark and only seconds a call ended in count. The
  count reads from about 1.5 s above to about 2 s below. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#64-the-log) §6.4, §15.3;
  [build plan](versions/v1.2/build-plan.md#chunk-11--change-checks-and-the-downtime-measure) chunk 11; O363.
- **D811 (2026-12-04, chunk 11 merged): fixture-panel fixed at wave 3's
  gate.** Its releases lack `builders/revenue.py`, and its `data/db.sql`
  (fixture-change's too) creates no producer role and no `orders.id`
  default. A coding-executor on the wave branch, before the gate's runs;
  no later chunk owns the fixtures. Now in:
  [build plan](versions/v1.2/build-plan.md#workflow-deltas) wave gate.
- **D812 (2026-12-04, chunk 11 merged): the standard checks' limits are
  interface.** A scenario's answer key must set `on:` for the old-node
  check and design around the rest; chunk 13a writes them and the two
  downtime keys into `scenario-format`. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#152-a-change-checks-inputs) §15.2;
  [build plan](versions/v1.2/build-plan.md#chunk-13--the-gms-skills-the-specs-and-the-game-assistant) chunk 13a.
- **D813 (2026-12-04, chunk 9's gap): `gmctl check` gives `gm_check`
  its read rights below 14.** Once per run, before any check, on every
  non-standby database node below 14, through D799's `check-psql` call,
  so a check reading 13 over the network (a scheduler's `check-sql`,
  `check-psql --node`) finds what a local one does; one site covers the
  early and hand-over checks. Placed in wave 3's gate fix, not a new
  chunk: one call site, the 13 smoke already its gate rerun. Rejected:
  granting in `check-sql` (a scheduler node has no root on the database).
  Now in: [master spec](versions/v1.2/master-spec.md#55-postgresql-13) 5.5;
  [build plan](versions/v1.2/build-plan.md#workflow-deltas) wave gate, chunk 9.
- **D814 (2026-12-04, wave 3's gate, the 13 smoke's one FAIL): the
  autovacuum tell without run R allows twice a table's dirtied rows
  over its threshold, plus one;** the ×1 ceiling (v0.6's implementer's
  choice) is no bound a real server keeps: R made 216 runs on
  `products` against about 206, the 13 copy 129 and 143 against 128
  and 129 while its per-update rate matched R's (×1.06, ×1.16). ×2 is
  the rule with R's own tolerance. Rejected: R's rate on 13 (chunk 9
  keeps R's comparisons unjudged there); the ceiling a FIGURE on 13
  (it would lose the over-eager-fill check). Technical, not the owner's.
  Now in: [build plan](versions/v1.2/build-plan.md#workflow-deltas) wave gate, chunk 9.
- **D815 (2026-12-04, wave 4's preflight): capture W4, the scenario
  document's `## Changes` and `## Control panel`,** unnumbered, after
  section 7 and before "Fake aging", each present only when the
  scenario has changes, or a panel or scheduled deliveries; filled by a
  snippet from the loader, `panelspec.expand` and `mapping.revision`;
  the node table shows the engine. Unnumbered so no anchor of sections
  1 to 7 moves. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#17-the-scenario-documents-changes-and-control-panel-chunk-13a) §17.
- **D816 (2026-12-04, wave 4's preflight): chunk 13b also brings the
  GM agent to v1.2:** `control-panel` among its helpers in both
  dialects and in `tools/play` (a game session switched it off, though
  setup runs it), and its "No load control" bullet in 6.10's wording.
  The assistant's live 13 reading moves to G5 (chunk 13 has no
  Docker). G7 unruled at 13a's start: the words stay, a later "move"
  is a gate fix. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-13--the-gms-skills-the-specs-and-the-game-assistant) chunk 13, G5, G7.
- **D817 (2026-12-04, the owner may not have time to play): G5's
  plays have a player agent in the players' seat,** a fresh session
  outside the repository, denied its paths, given only the GM's
  hand-over; the GM agent sets up and evaluates; the driver relays
  verbatim. Not the game assistant: it never presses and never acts on
  the system (master spec 11). Now in:
  [build plan](versions/v1.2/build-plan.md#gates) G5.
- **D818 (2026-12-04, the owner's OpenSSL ruling of the day):
  `postgres`' `LIBSSL_FLOOR` to 3.5.10-1~deb13u1 as wave 4's gate's
  first item,** no bump (0.7.0 unreleased), then 19, 13 and the pair
  rebuilt `--no-cache --pull` and stack-tested before G5. No wave 4
  chunk rebuilds the brick. Now in:
  [build plan](versions/v1.2/build-plan.md#workflow-deltas) wave gate,
  release gate item 4.
- **D819 (2026-12-04, wave 4's preflight): wave 4 runs 13, 15, 16,
  then 14, which waits for O369 (G8);** no wrapper lets the players
  turn an empty node into a standby, and the player docs forbid
  `COPY ... TO PROGRAM`. 15 bounded by chunks 8, 9 and 11's figures,
  16 by chunk 12's risks (no writes to the mapped tables in play, no
  enum or domain columns, small tables); 14's `standby-streams.sh` on
  the primary. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-14--mission-setting-up-replication) chunks 14 to 16, waves.
- **D820 (2026-12-04, the owner's ruling on O369, G8): the players
  build a standby through a wrapper,** chunk 18, inserted in wave 4
  before chunk 14, in `postgres` 0.7.0 with no bump: on a node the
  scenario marks, it stops the server, empties the data directory, runs
  `pg_basebackup` as `postgres` with allow-listed options and starts it.
  Closes O369. Now in: [access model](versions/v1.2/access-model.md) 4 to 7;
  [build plan](versions/v1.2/build-plan.md#chunk-18--postgres-070-the-players-standby-build) chunk 18, G8, waves.
- **D821 (2026-12-04, chunk 18's peek): the marker is the brick option
  `standby_build`, the wrapper `gm-pg-basebackup`,** refusing on a pair
  image and a GM standby; the options and the order of its steps fixed
  before any code. No package: `pg_basebackup` is in the image already
  (`clone-standby`'s), so no G3 preflight. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#18-the-players-standby-build-chunk-18) §18.
- **D822 (2026-12-04, the owner's ruling on O365, G7): the spoiler
  words stay in `game-mode/spoiler-words`;** on `main` the page's lint
  keeps its fault-instance half. Closes O365. Now in:
  [build plan](versions/v1.2/build-plan.md#gates) G7, chunk 13, wave gate.
- **D823 (2026-12-04, the owner's ruling): v1.1 and v1.2 share one
  release test, this weekend, after wave 4 merges,** from a
  `--no-cache --pull` rebuild of every brick, played by D817's player
  agent, the GM agent setting up and evaluating. Real aging of at most
  8 hours on an idle host is allowed for this one test, an exception
  to both plans' "no real aging" and "tests under 30 minutes"; aged runs
  stay one-off, never a standing release item. Now in:
  [build plan](versions/v1.2/build-plan.md#release-gate) release gate.
- **D824 (2026-12-04, chunk 13's deviation): the engine is on the
  network overview's Applications line** ("PostgreSQL 13", the pin's
  major), not its System line, which stays the node's OS as every
  overview has it; master spec 5.6 meant the version the players read,
  and the minor is the node's (the assistant reads it). No overview
  regenerated. Now in: [master spec](versions/v1.2/master-spec.md#56-what-players-and-agents-see) 5.6.
- **D825 (2026-12-04, with D823): G2 folded into the joint release
  test;** v1.1's release gate runs as part of v1.2's, on one branch,
  with both release notes and one `publish-main`; v1.1's plan points
  there, and chunk 9's re-check against v1.1's gate is its 13 smoke.
  Now in: [build plan](versions/v1.2/build-plan.md#release-gate) release gate, G2;
  [v1.1's build plan](versions/v1.1/build-plan.md#release-gate).
- **D826 (2026-12-05, chunk 15's finding): the `cutover` template's
  delays bound the outage at Stop's delay only,** as master spec 6.5
  and W2 §10.3 already have it (a delay is slept after the actions);
  Start's and Roll back's run after the maintenance is lifted. Stated,
  no behaviour changed; whether the defaults should change is O372.
  Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#35-the-cutover-templates-expansion) §3.5.
- **D827 (2026-12-05, chunk 16's finding): 8.3's release folder is in
  the topology only when the mission has a cutover through the panel,**
  which 8.3 makes optional; `wrayholme-allotments-migration` has none.
  Now in: [master spec](versions/v1.2/master-spec.md#83-schema-to-schema-migration-with-a-mapping) 8.3.
- **D828 (2026-12-05, chunk 18 as built): `standby_build` brings
  `{secrets: [], roles: []}`; `-d` refuses a URI, short options go one
  per argument (values attached accepted), and the wrapper exits 0 and
  says so when the server runs but refuses connections after 60 s.**
  Readings the peek left open, kept. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#18-the-players-standby-build-chunk-18) §18.1, §18.2.
- **D829 (2026-12-05, chunk 14's findings): 8.1's monitoring is a
  change check only with a monitoring node, else judged in the report;
  a standby seeded below its primary's `max_*` settings is a teaching
  point, not a fault,** as `kilnworth-playhouse-standby` has both.
  Now in: [master spec](versions/v1.2/master-spec.md#81-setting-up-replication) 8.1.
- **D830 (2026-12-05, chunk 14 outside its Files): the fake-aging
  assessments of `pg-abandoned-replication-slot` and
  `pg-hba-trust-remote` kept** (`supported`, `plant_in: any`, history
  `none`, versions unchanged), as v0.6 9.5 requires of a fault a fake
  game uses. The slot's exporter series would be flat where real
  retained WAL grows: a scenario pairing it with an exporter on its
  node reassesses it first. Now in: the two `fault.yaml` files.
- **D831 (2026-12-05, wave 4's gate, G5's assistant check): the game
  assistant learns a node's version from the handouts or the players,
  never from the node;** item 10's check, G5 and the release gate's
  player agent say so. v0.7's trust line (no `psql`, no `ssh` to a
  node, v0.7 master spec 6.3) still holds and the definitions follow
  it; master spec 11's "`SELECT version()`" was the query it gives the
  players. G5's play met the check. Owner may overturn. Now in:
  [master spec](versions/v1.2/master-spec.md#11-the-game-assistant) 2, 5.6, 11, 15 item 10;
  [build plan](versions/v1.2/build-plan.md) v18, G5, chunk 13, release gate.
- **D832 (2026-12-05, the owner's ruling on O370, "approved release
  test draft"): the joint v1.1 + v1.2 release test approved with its
  defaults;** no longer a draft. Closes O370. Now in:
  [build plan](versions/v1.2/build-plan.md#release-gate) release gate.
- **D833 (2026-12-05, the owner's ruling on O371, "we ship both
  version as one (although both will be tagged independently)"): one
  release, tagged `v1.1` and `v1.2` on the one `main` commit;** being
  one release, a failing half holds both: fix, replay that half short,
  one `publish-main`. Closes O371. Now in:
  [build plan](versions/v1.2/build-plan.md#release-gate) release gate.
- **D834 (2026-12-05, the owner's ruling on O372, "ok for O372"): the
  `cutover` template's delays kept as built** (D826's default). Closes
  O372. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#35-the-cutover-templates-expansion) §3.5.
- **D835 (2026-12-05, the owner: "I had expected that the openssl cve
  would be fixed when building for the test"): the release gate's
  `--no-cache --pull` rebuild is the fix for the DSA-6682-1 CVEs still
  in images not rebuilt since,** and its post-change check proves it
  in every rebuilt image before step 2. Now in:
  [build plan](versions/v1.2/build-plan.md#release-gate) step 1, pass.
- **D836 (2026-12-05, the owner: "Postgresql is at the end of its life,
  true, so we will endure the security risk inherent to it (this should
  carry on with any older version of any tool we may use)"): an engine
  or tool the game runs old or end-of-life on purpose carries its
  inherent risk, accepted,** as a real case DBAs meet; PostgreSQL 13
  first. Answers security-advisor's question of wave 2's G3 (does D648
  cover a deliberate EOL engine): yes, within D648's internal class;
  its limits are spec-writer's reading. Now in:
  [master spec](versions/v1.2/master-spec.md#10-security) 10.
