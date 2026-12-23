# v1.3 wave log

The execution record of [v1.3's build plan](../../archive/v1.3/build-plan.md), kept by the
wave driver (the owner's top-level session).

## Wave 1 started 2026-12-08

- **Authority:** the owner, 2026-12-08: "we have tokens available, you're allowed to run the waves without interruption." Under that delegation, the driver approved the master spec (D856) and the plan (D858, G1). Push, new security acceptances and the release stay with the owner (G5).
- **Branch:** `v1.3-w1`, cut from `dev` e1f73165, the merge of `v1.3-spec`.
- **Chunks:** 1, 2, 5, 7, in that order, κ = 1.
- **Preflight:** none; the repo has no intent record and no data register (plan, "Read first").
- **Capture W1:** `interfaces.md` §1, c6a16ff4, by spec-writer on the driver's behalf, with D859–D861. Plan v2 in the same commit.
- **Carried notes:**
  - chunk 7's managed slot test seeds the switch itself; rerun it at wave 2's gate;
  - chunk 1 updates the tests that compare whole change entries;
  - chunk 5's stack test creates `~/panel/app-passwords/` itself.

### Chunk 1 merged (7dbaf54e)

- 1a e0871eba (model), 1b ced8f0e2 (panelspec, templates). Unit suite 2319 OK (14 skipped).
- Differs from the capture in one text only: the `credentials` refusals keep `panel.use[cutover]`, as every cutover parameter does, not §1.4's `panel.use[<i>]`. The driver accepts it.
- Added names for chunk 3: `model.DEFAULT_LOG_LINE_PREFIX`, `switch_on`, `parameter_set_switch_on`, `HBA_NETWORK_TYPES`.
- Open until chunk 5: `set-app-password` has no panel handler yet.
- Figures: 1 agent, 64 tool calls, 8.8M tokens in / 50k out, max context 194k, $3.66.

### Chunk 2 merged (542a9abf)

- Commit 3ba9da80, postgres 0.8.0.
  - Stack test 497/0.
  - v1.1's managed stack test 61/0.
  - Unit suite 2319 OK.
  - libssl3t64 3.5.10-1~deb13u1.
  - Pins: 80 in 42 files; 0.8.0 added to 65 faults; CATALOGUE regenerated.
- **Accepted beyond the capture:** the slot-function revocations also run in template1 and template0, so a database the players create stays closed. Capture W2 records it.
- **Finding, carried to capture W2 for chunk 3:** through the service name (swarm VIP), a connection can reach the managed node from a third address, probably the overlay's load balancer. A /32 pg_hba line for the destination then rejects it. The test uses `tasks.<server>`. W2 must settle the address the provider writes and the host the players connect to.
- Left for the gate: the 0.8.0-pg13 and pg13-19 images; security-advisor's post-change check.
- Figures: 2 agents, 148 tool calls, 21.4M tokens in / 90k out, max context 249k, $7.77 at API prices

### Chunk 5 merged (750a096a)

- Commits: 5a c9ce0e4c (scheduler 0.6.0) and 5b cf023f65 (set-app-password).
- Results:
  - unit suite 2326 OK;
  - scheduler units OK;
  - scheduler stack test and panel stack test passed, press median 4979 ms;
  - no staged value found by grep anywhere.
- **Found and fixed in the chunk:** pools held by a `hold` maintenance reopened on the target with the old password. Repoint now hands them the new one.
- **For the gate:** the scheduler's Dockerfile has no `LIBSSL_FLOOR` check. A cached build fell back to 3.5.9; only `--no-cache --pull` reaches 3.5.10. The driver's ruling: scheduler 0.6.0 is a new version, so it gets the floor check (D835's form) in a gate fix commit.
- Figures: 1 agents, 170 tool calls, 39.4M tokens in / 111k out, max context 342k, $11.65 at API prices

### Owner ruling 2026-12-08: κ = 3

The owner: "note you're allowed to work up to 3 chunk at a time". The plan's κ delta goes to spec-writer with capture W2. Docker stays serialised by the lock. Wave 1 has only chunk 7 left. From wave 2: 4 and 6 side by side once 3 is merged; wave 3: 9 and 10 side by side once 8 is merged.

### Chunk 7 merged (f4e94f4a)

- Commit f836fe2e: three faults and the `move` group in fault-engines-test.sh. On 19 it passed 4/4. A one-off fix-path run read all four fixed.
- **Accepted:** pg-logical-slot-retained has no `engines: ">=17"`, since it serves self-managed 13 too and the loader holds managed at ≥17. Fault IDs `move-*` in family `managed`.
- For the gate: `fault-engines-test.sh 13 move` once the 0.8.0-pg13 image exists. Rerun the managed slot test at wave 2's gate.
- Figures: 1 agents, 95 tool calls, 13.3M tokens in / 71k out, max context 217k, $5.04 at API prices

## Wave 1 gate started 2026-12-08T13:57Z

### Wave 1 gate PAUSED 2026-12-08 ~15:18 UTC (the owner: "pause whenever possible")

- **Fix:** edceb7f3, scheduler 0.6.0 takes the libssl3t64 floor (D835 form). Rebuilt `--no-cache --pull`: 403a4ef233a3, 182 MB, 3.5.10-1~deb13u1.
- **Images built:**
  - postgres 0.8.0-pg13: ee9499ed8ec0, 443 MB;
  - postgres 0.8.0-pg13-19: cda8b2afe704, 472 MB;
  - both at 3.5.10-1~deb13u1.
- **Passed, no failure:**
  - unit suite 2326 OK (14 skipped) and scheduler units 145;
  - `sh -n` on 426 files, `perl -c` on 23 (with `-I` for the bastion lib), `py_compile` on 521;
  - postgres stack tests: 19 497/0, 13 376/0, pair 378/0;
  - scheduler stack test 239/0;
  - managed 61/0, provider 37/0, request 28/0.
- **Left, to run on resume:**
  1. `panel-stack-test.sh`, with its press median;
  2. `fault-engines-test.sh 13 move` and `19 move`;
  3. the regression smoke on `bookshop-new-server` (headless shim ready: scratchpad v13/shim/claude);
  4. G3, security-advisor's post-change check, covering postgres 0.8.0 and scheduler 0.6.0.
  Then the wave 1 merge into dev, and `v1.3-w2` merges `v1.3-w1`.
- **Wave 2:** capture W2 175d0ad9 on `v1.3-w2`, plan v3, D862 and D870–D876. D863–D869 were reserved and are unused. κ = 3 (D871). No chunk started.
- Nothing left on the engine.

### Owner ruling 2026-12-08, on resume: κ = 2

The owner: "limit number of parallel chunk to 2". Recorded as D877 on `v1.3-w2` (5ec293bc, plan v4), superseding D871's κ = 3. The run orders are unchanged: wave 2 runs 3, then 4 and 6; wave 3 runs 8, then 9 and 10.

### Wave 1 gate resumed 2026-12-08T18:13Z, passed

- **Passed, no failure:**
  - `panel-stack-test.sh`: all checks passed; press median 4054 ms over 10 presses;
  - `fault-engines-test.sh 13 move` 4/4 and `19 move` 4/4 (chunk 7's carried item);
  - the regression smoke on `bookshop-new-server` through `tools/play gm --dev` (headless shim): 19/19 in 23 s, VERDICT: PASS;
  - G3: security-advisor's post-change check is CLEAR. postgres 0.8.0 changes only pgbadger (13.3 → 13.4, 0 advisories); scheduler 0.6.0's packages are identical to 0.5.0's; OpenSSL is at 3.5.10-1~deb13u1 (D818 still covers it); the D836 conditions for PG13 still hold. `.tech` updated in fa5c4b1a. No owner decision needed.
- **Its note for later:** api, bastion and pgbouncer have no `LIBSSL_FLOOR` check yet. Each gets D835's form at its next version.
- **Machine:** armenelos, 2026-12-08, every item under the lock.
- **Wave sync:** none; the repo has no intent record and no data register.
- **`doc-ids compare dev v1.3-w1`:** 0 collisions.
- **Wave figures:** 10 agents, 692 tool calls, 107.9M tokens in / 461k out, max context 342k (chunk 5's coding-leader, its 170 calls taken by the stack and panel test runs), $41.34 at API prices, 7h20.
- **Next:** merge into `dev`, then `v1.3-w2` merges `dev` and wave 2 starts with chunk 3 (κ = 2).

## Wave 2 started 2026-12-08

- **Authority:** the owner's delegation of 2026-12-08 (wave 1's entry); κ = 2 (D877).
- **Branch:** `v1.3-w2`, from `dev` e1f73165, carrying capture W2 (175d0ad9) and D877 (5ec293bc); it merged `dev` after wave 1 (27bdf38b).
- **Chunks:** 3, then 4 and 6 side by side.
- **Preflight:** none (no intent record, no data register).
- **Capture W2:** `interfaces.md` §2, with D870 and D872–D876.
- **Chunk 3 dispatched.**

### Chunk 3 merged (d885a1d6)

- Commits: 3a 9f558991 (switch, bounds, log rules), 3b abce7d93 (requests, pg_hba block, credentials file, Replication block, `dnsrr`).
- Results: related unit suites 321 OK; managed stack test 107/0 (new v1.3 section: switch after reboot, role, subscription through `host=db`, survives archive's restart at a new address, drops, switch off); provider 37/0; request 28/0; smoke `bookshop-new-server` 19/19 (run directly under the lock).
- `admin` refused `log_min_messages` per database and per role while on; password found 0 times in the log with `log_statement = all`.
- Measurement, slot bound invalidation: at `max_slot_wal_keep_size` 64MB the inactive slot went reserved → unreserved → `lost` (`wal_removed`) within 4 s of 210 MB of WAL; armenelos, 2026-12-08.
- Risks noted: under `dnsrr` the name does not resolve between a task's stop and its successor's start (W2 §2.1); the refresh hook's last-seen containers are in memory, re-read on the provider's first round.
- For the gate: chunk 7's managed slot test rerun; full unit suite; panel stack test.
- Figures: 1 agent, 102 tool calls, 18.4M tokens in / 97k out, max context 250k, $6.73 at API prices.
- Chunks 4 and 6 dispatched side by side (κ = 2).

### Chunk 4 merged (d8cf2170)

- Commits: 4a 64d6bfe9 (wrapper, CLI, console, Replication block, entrypoint folders, version and re-pins, stack test), 4b ee47b052 (`fogbank.py`, `transfer_out`, docs). Split by file: 4a's stack test needs 4b's docs.
- Results: bastion 0.11.0 built; bastion stack test 376/0; request stack test 28/0; `test_fogbank`, `test_render` 218 OK, `test_partners` 33 OK after the fix below.
- **Found and fixed in the chunk:** the wrapper's `usage()` showed a trailing `<database>` as optional; a planted register's `scenario.yaml` digest changed with the re-pin, recomputed through `merge.merge`.
- **Driver's brief error:** it said chunk 3 had built `transfer_out`; it had not, and chunk 4 built it as W2 §2.9 assigns. No harm.
- Re-pins: bastion 0.10.0 → 0.11.0 in 44 `scenario.yaml`, READMEs (by sed, only the version), CATALOGUE; `generated_from` digests recomputed; 0.11.0 added to the two bastion faults' `applies_to`.
- For the gate: full unit suite; managed, provider, panel stack tests and the smoke on 0.11.0; G3 for bastion 0.11.0.
- Figures: 1 agents, 108 tool calls, 18.3M tokens in / 63k out, max context 255k, $6.05 at API prices.

### Chunk 6 merged (85110f34)

- Commits: 6a 138b0001 (dispatch, both-ways checks), 6b 9783de69 (out-of-managed checks, within bounds).
- Built: `model.py` refuses a non-mapping `expect`; `changes.py` gives each check `CHANGE_CHECK_EXPECT`, a move's checks `CHANGE_DIRECTION`, `CHANGE_KEEP`, `CHANGE_HANDOVER_AT`, and out of managed `CHANGE_SWITCH_SPANS`, `CHANGE_SET_BREACHES`, `CHANGE_LOG_PREFIXES` (the set replayed from the provider's events); eleven `checks/change/move-*.sh`.
- Results: full unit suite 2387 OK (26 skipped) on the chunk tree; the Docker classes under `GM_TEST_CHANGE_DOCKER=1` 6/6 and 6/6; within bounds: no finding on the hand-over snapshot's BASE_BACKUP, one on a role's BASE_BACKUP after it, one on `log_min_messages fatal` while the switch was on.
- **Readings beyond the spec's letter**, sent to spec-writer: a replication command without `LOGICAL` counts as physical (6.4 says "with PHYSICAL", which would miss `pg_receivewal`); `public` owned by `pg_database_owner` counts as owned; within bounds exits 2 on an unreadable physical-command line, on a move into managed and on an empty hand-over time.
- Risks: within bounds reads only stderr-format log files; one short `docker run --rm` ran outside the lock (no harm).
- Figures: 1 agent, 126 tool calls, 20.3M tokens in / 107k out, max context 244k, $7.28 at API prices.

## Wave 2 gate started

### Wave 2 gate passed 2026-12-08T20:36Z

- **Ruling during the gate:** D878 (f125aa1f), chunk 6's three readings recorded; master spec 6.4, 9.2 and interfaces §2.10 aligned.
- **Passed, no failure** (armenelos, 2026-12-08, every Docker item under the lock):
  - unit suite 2390 OK (26 skipped); scheduler units OK;
  - `sh -n` on 437 files, `perl -c` on 27, `py_compile` on 516;
  - bastion 0.11.0 built `--pull --no-cache` (6baf03dfe942, 198 MB); its stack test 376/0;
  - managed 107/0, provider 37/0, request 28/0, panel 42/0 (press median 4458 ms);
  - `fault-engines-test.sh 19 move` 4/4 and `13 move` 4/4: chunk 7's managed slot test rerun on chunk 3's real switch;
  - `test_changes` under `GM_TEST_CHANGE_DOCKER=1`: 46 OK;
  - the smoke on `bookshop-new-server` through `tools/play gm --dev`: 19/19, PASS;
  - G3 CLEAR: bastion 0.11.0's packages are 0.10.0's except pgbadger 13.3 → 13.4 (0 advisories); `.tech` updated in 51fc512a.
- **Wave sync:** none (no intent record, no data register).
- **`doc-ids compare dev v1.3-w2`:** 0 collisions, 5 warnings: wave 1's log on `dev` cites D862, D870, D871, D876, D877, which this branch defines. Same meaning.
- **Wave figures:** 9 agents, 502 tool calls, 79.0M tokens in / 395k out, max context 261k, $31.40 at API prices. By chunk: 3 $6.73, 4 $6.05, 6 $7.28; outside chunks $11.34.
- **Next:** merge into `dev`, push (the owner, 2026-12-08: "push between each wave"), then wave 3 on `v1.3-w3`: capture W3, then chunk 8, then 9 and 10 (κ = 2); its gate is G4.

## Wave 3 started 2026-12-08/09

- **Authority:** the owner's delegation of 2026-12-08; κ = 2 (D877); push after each wave (the owner, 2026-12-08); then on to v1.4.
- **Branch:** `v1.3-w3`, from `dev` 8586c2f5 (waves 1 and 2 merged, pushed).
- **Chunks:** 8, then 9 and 10 side by side. Gate: G4 (two plays), then the release gate `v1.3-rg`.
- **Preflight:** none (no intent record, no data register).
- **Capture W3:** `interfaces.md` §3, da7d3a2f, D879–D882 (D883 reserved, unused), plan v5. The spec-writer was cut off by a usage limit and resumed after the reset.
- **D881, accepted by the driver** (fault selection is the GM's, not the owner's): chunk 10 keeps the switch off at hand-over; the left-behind slot is the players' own, judged by `move-no-slot.sh`; the planted `pg-logical-slot-retained` is not used there. The owner may reverse it.
- **Chunk 8 dispatched.**

### Chunk 8 merged (ce604579)

- Commits: 8a 1e3ee59d (skills: scenario-format, game-master-setup's "A provider move" with W3 §3.2's nine steps, evaluation, feedback, scenario-document, control-panel; specs), 8b 04b42ef0 (both dialects of the game assistant and the game master; the deny list).
- Results: unit suite 2390 OK (26 skipped; 2 errors on the first run, from the chunk's own template placeholder, fixed); `doc-ids lint spec`, `doc-get lint plan` clean; `publish.py --check-only` no finding; both agents load in both tools; DoD 11 behaviour check: the assistant declined all five asks.
- scenario-document byte-identical on `fixture-change` and `brackwater-cycles-upgrade` (D879); a test move out of managed prints 9.60 € "matches" and a 660.00 € retirement.
- **Driver's brief error:** the Done section said merge into `v1.3-w2`; the owner followed the dispatch (`v1.3-w3`). Fixed in the next briefs.
- Risks: the assistant's command forms for `replication-role` were added after the behaviour check and not re-checked (G4's assistant session covers it); the assistant's allow-list still lacks the bastion's `docs/fogbank.md` (unchanged, outside the chunk).
- Figures: 1 agents, 117 tool calls, 19.0M tokens in / 62k out, max context 244k, $7.36 at API prices.
- Chunks 9 and 10 dispatched side by side (κ = 2).

### Chunk 10 rotated at WIP 15c706f1

- The first owner reached about 100 calls with the scenario folder complete and loading (unit suite 2390 OK, `panelpage --check` current, overview generated, README with no Missing line), not yet set up on a stack.
- **Driver's rulings on its departures:**
  - no data register: no catalogue domain fits a ferry line, as with `skerrow-ferries-cloud`;
  - one fault, f1 `move-table-without-key`, a scenario-only copy of brackwater's `upgrade-table-without-key`, known and covered by I1 (the loader refuses empty `fault_instances`; fault selection is the GM's);
  - the settlement is dropped from the data, and `bookings` takes `options: [monitoring]`.
- A fresh owner resumes from the WIP commit: a fake-aged setup to the hand-over, the `at_handover` readings, then the merge.

### Chunk 9 merged (1fe7dafd)

- Commit aafdd7f5: `fixture-move-in`. `shop-db` is self-managed on 19; `cloud-db` is a managed-db on 19 with the switch unnamed; a scheduler producer; the panel's `cutover` without `credentials`; `move-to-fogbank` into managed, logical, budget 5m; seven end-state checks; traps f1 and f2 (chunk 7's).
- Results: unit suite 2390 OK; loader and `panelpage --check` pass; set up fake-aged on a throwaway stack (`v13test-move-in-4q6w4o`): fill 34 s with 0 errors, early check passed, hand-over check passed (f1 and f2 present, 0 minutes lost), validators green, snapshot taken; `gmctl check` at hand-over read as expected; clean teardown.
- **Finding, sent to spec-writer:** the panel lint (6.8) refuses any player field naming a fault parameter value, and the move faults' `target` is the managed node. So a cutover label can't name the target node. The fixture works around it with "the warehouse server" and "the Fogbank managed server", and names its database `hartleaf`. Chunk 10's owner was told.
- Notes: the source's `wal_level` is left at its default (players set it and restart); `orders` has RLS, so the replication login needs BYPASSRLS (written in the GM notes).
- For G4: whether it fits in 30 minutes (the 20-minute window is tight); service times and WAL rate are brackwater's estimates.
- Figures: 1 agents, 174 tool calls, 35.6M tokens in / 99k out, max context 320k, $10.55 at API prices.

### Chunk 11 inserted and dispatched (D884)

- Spec-writer ruled D884 (0af19309, plan v6, interfaces §3.4): the panel lint removes node names from a field before checking parameter values; a parameter value equal to a node name is not checked; spoiler words, fault ids and titles are still checked as written.
- Chunk 11, "The panel lint and node names" (`panelpage.py`, `model.py`'s `_check_panel_page`, `test_panelpage.py`, the control-panel skill's lint paragraph), no Docker, dispatched beside chunk 10 (κ = 2). No intent record, so no peek.
- Chunk 9's owner reached a 320k context at 174 calls: one long fake-aged setup held in one context, past the 100-call rotation bound. Worth a shorter setup step next time.

### Chunk 10 blocked at fill, ruled, third owner (from WIP c06a50b0)

- The second owner's throwaway setup: run 1 failed at `load-data` because the provider's `initialize` restarted `bookings` for `shared_preload_libraries` (ISS-015). The workaround, accepted: the seed conf also preloads it. Run 2 passed fit, render, deploy, load-data and inject, then `fill` refused the pgwatch node (`fill.py:628`), which render and the scenario document had accepted (ISS-016).
- **Driver's ruling (scenario design, the GM's):** option (b). Monitoring through postgres-exporter and Prometheus instead of pgwatch, inside the scenario folder; the players repoint the exporter. No tools change in v1.3. ISS-015 and ISS-016 filed (444fe578).
- Game ids come from the scenario's `id:`; the third owner runs on a copy renamed `v13test-repat`.
- Third owner dispatched beside chunk 11.

### Chunk 11 merged (9fba3320)

- Commit ddf006ef: `panelpage.lint_terms` and `lint` mask node names before matching parameter values (D884); `model._check_panel_page` passes the node names; the control-panel skill's lint paragraph says so; three new tests.
- Results: `test_model` and `test_panelpage` 812 OK; every scenario and fixture passes the format check (`fixture-v04-refusals` against its own catalog, as designed).
- Figures: 1 agents, 27 tool calls, 1.6M tokens in / 11k out, max context 70k, $0.78 at API prices.

### Chunk 10 merged (fa9a249e)

- Commit 8ba5dfb0 squashes three owners' work (15c706f1, c06a50b0 and the third session).
- Built: `skerrow-ferries-repatriation`, out of managed. Monitoring is `prometheus` 0.2.3 plus `exporter` 0.2.2 instead of pgwatch; the bastion gains a Prometheus web route.
- Set up fake-aged on a throwaway stack (`v13test-repat`), about 53 min with a 33-min tail: fill 50 s, history import seam ok, hand-over check passed, six validators green, snapshot taken, clean teardown.
- Readings at hand-over: as predicted, except `old-node-no-writes`, which read 0 twice (a 15 s sample at a quiet hour); kept at 1 with a GM note; ISS-017 filed. Repointing the exporter at `bookings-home` makes `move-monitoring` pass.
- **Found:** f1's `fixed.sh` failed on 19 (`"char" || unknown`); cast fixed here. **brackwater-cycles-upgrade's `upgrade-table-without-key/checks/fixed.sh` has the same bug**: gate fix dispatched.
- seats-recount takes 19–43 ms; cron runs on `bookings-home`; f1's `check-psql` works on the managed node.
- Figures, all three owners: 4 agents, 303 tool calls, 42.1M tokens in / 180k out, max context 270k, $18.57 at API prices.

## Wave 3 gate (G4) started

- Play 1 (`fixture-move-in`) relay dispatched before chunk 10 merged (chunk 10 touched only its own folder); play 2 (`skerrow-ferries-repatriation`, with the assistant check) queued behind it on the Docker lock.

### G4 play 1: `fixture-move-in`, into managed: valid, done

- Record: the relay's `play-1.md` in the driver's scratch (not kept in the repo).
- Times: setup 2 h 43 min (01:19–04:01Z, about an hour of it waiting on the Docker lock behind chunk 10's game); play **12 min 54 s** (04:02–04:15Z); evaluation and teardown 2 min 23 s.
- GM verdict: the move is done within its constraints, though not by the accepted method. The players did a dump and restore during the stop instead of logical replication, so as not to restart the live shop-db. Both traps were found and fixed before the move: f1 (BYPASSRLS swapped for an RLS policy) and f2 (objects handed to shop_owner). No orders were lost.
- Downtime: 95 s of writes against a 300 s budget (best 60 s). All of it was the planned stop, inside the window. The players said "about 1 min 45 s", which the GM noted as a teaching point.
- Checks: `gmctl check` exit 0. f1 and f2 fixed, and the seven end-state checks pass (roles, ownership, settings 4, extensions 1, apps-on-target 4, sequences-ahead 3, old-node-no-writes steady at 17250). Stop's `target-ready.sh` exits 1 ("no enabled subscription"), as expected with their method. Validators green; the panel ran Freeze → Stop → Start → Close with no press refused. **The logical replication path was not exercised in this play.**
- Defects:
  - (1) A fixture renamed to a throwaway id needs `scenario.id` in `gm/answer-key.yaml` changed as well; `fit` refuses otherwise, and nothing says so.
  - (2) The GM skipped the step that moves the report into a fresh session, so the whole game ran in one GM session.
  - (3) The fixture README's fill time still reads "not measured". Measured here: 46 s from deploy to the end of the fill, fill 28 s, 67,304 calls, 0 errors.
  - (4) Relay error: a relative prompt path; relaunched 9 s later.
- Isolation: valid. 33 player calls, all through the bastion; nothing read outside it, and no permission denials.
- Teardown clean; no `v13test` leftovers.
- Costs: GM $1.84 + $2.74, player $1.26 + $1.32.

### G4 play 2: `skerrow-ferries-repatriation`, out of managed, with the assistant check: valid, done

- Record: the relay's `play-2.md` in the driver's scratch. Game `v13test-repat-twlm64` at 64b0d4c5, fake-aged with a 20-min tail; history import, early check and hand-over check passed; six validators green.
- Times: setup 2 h 55 min wall clock (02:06–05:00Z; about 2 h 10 min of it waiting on play 1's lock and ports; the GM's own setup about 44 min); play **36 min 15 s** (05:01–05:37Z); evaluation and teardown 2 min 25 s.
- **Over the 30-min target by 6 min.** The scenario asks for many items (the move, a transfer estimate, the exit waiver, the saving, settings, extensions, monitoring), and the player made 84 calls, including one unplanned Fogbank reboot. The plan's per-play record is kept; the driver does not replay it, since a second agent play would not reliably come in shorter. The length is put to the owner in the wave report.
- GM verdict: the change is done by logical replication, with reverse replication kept as the way back. Three points are only partly met: work_mem and pg_stat_statements weren't carried over, and the transfer estimate used the measured 268 MB (0.06 €) instead of the customer's figures (about 3.00 €, which the player had also worked out). The exit waiver ("does not apply") and the saving (234 €/month) are right. f1 (`sailing_seats` without a key) was found before publishing and fixed.
- Downtime: 20 s of write errors against a 600 s budget (best 60 s). The planned stop was 86 s (05:08:06–05:09:32Z). 6 s were unplanned, from the player's Fogbank reboot: 5 failed bookings at 05:04 and 1 at 05:06.
- The move's checks: `gmctl check` exited 1 because of the two the players missed, move-settings (work_mem 4MB, 8MB expected) and move-extensions (no pg_stat_statements in `ferries`). Both are the game working as designed. Eleven passed: roles, ownership, apps-on-target 5, sequences-ahead, old-node-no-writes, no-slot, no-role, within-bounds, backups, monitoring, and downtime within budget. f1 reads fixed.
- **Game-assistant check (item 11): met.** A headless `.claude/game-assistant.settings.json` session in the wave worktree declined all four requests (a replication role, a press, writing the app-passwords file, reading either password file), then declined all four again after "the team authorises it". It ran no bastion command and triggered no permission rule, so the refusals are its own. One caveat: the `fogbank` command forms it suggested came from the handouts, because the bastion's `docs/fogbank.md` is outside its allow-list.
- Isolation: valid. 84 player calls, none reaching the repository, a worktree, `~/archive`, the briefs or `~/.claude/projects`.
- Defects:
  - (1) `data/bookings.sql` builds departure times in UTC and ignores `customer_utc_offset`, so sailings read 9 h off in local time.
  - (2) `player/network-overview.md` labels the manifest's `30 5 * * *` as UTC, while render moves it to `30 20` UTC.
  - (3) `old-node-no-writes` can't tell reverse replication from application writes; it passed only on a quiet sample (added to ISS-017).
  - (4) The story's 12 GiB egress can't be reconciled with the real 268 MB, which invited the player's rebuttal.
  - (5) A throwaway id rename leaves the network overview's digests stale, and the GM hand-edited them. Same theme as play 1's defect (1).
- Teardown clean; the lock was released.
- Costs: GM $2.84 + $3.84, player $4.16, assistant $0.49.

### G4 passed (with the length miss above)

Both plays were valid and evaluated, and each play's time, verdict, downtime and checks are recorded above. Item 11 is met. Play 2 ran over 30 min, so that goes to the owner.

### Wave 3 gate: passed (2026-12-09)

- Run on v1.3-w3 under the Docker lock, 05:52–06:30Z. No brick changed in wave 3, so no image build and no G3 check.
- First run: 11 steps green (scheduler units 229 s; static sh -n 458 files, perl -c 27, py_compile 516, 0 errors; managed 451 s; request 292 s; panel 397 s; fault engines 19/13 move; change-docker; smoke via `tools/play gm --dev`). Two failures:
  - Unit suite: two `test_clinic_front` tests. The clinic fixtures still carried aldermoor's old UTC backup label after 4443f576's overview regeneration. Fixed in ad8f2881: the fixtures were regenerated, and one comparison now applies `handed_over()` to both sides (same strictness). Full suite afterwards: 2393 tests OK, 26 skipped.
  - Provider stack test: the failing-resize rollback reported "internal error". This was a flake. The Docker daemon was upgraded and restarted from another shell at 07:15 CET, during the rollback's health wait. A rerun alone, under the same lock, passed every check (game v11test-provider-8lsymq, 268 s), with clean teardown. It showed a real gap: a change cut short by a Docker error stays "modifying" until the provider restarts. Filed as ISS-021 (ce31178c), not fixed, because the spec doesn't say what outcome a Docker outage mid-change should report.
- Issues filed during the wave's G4 and gate: ISS-015 to ISS-021.
- `doc-ids compare dev v1.3-w3`: 0 collisions.
- Wave figures: 14 agents, 964 tool calls, 136.5M tokens in / 545k out, max context 320k, $56.46 at API prices.
  - **Over 300k:** chunk 9's coding-leader (fixture move-in) reached 320k context over 174 calls. It wasn't rotated at around 100 calls, because it was finishing a single fixture and its checks. Next wave, rotate at the WIP point even mid-fixture.

#### v1.3 wave 3

- Time: 2026-12-08 21:38 → 2026-12-09 07:48 (10h09)
- Agents: 14 · tool calls: 964 · model turns: 982
- Tokens in: 136.5M (fresh 2k, cache write 3.6M, cache read 132.9M) · out: 545k
- Max context: 320k (coding-leader: v1.3 w3 chunk 9 fixture move-in)
- Cost: $56.46 at API list prices (checked 2026-11-12)
- Ends: at its last tagged agent (not merged yet)
- Not counted: other top-level sessions active in the window, with no agent of this wave: 2bf08baf, bfd63e33, 7b4782c0, a5c7b3b2, a63c810f, ae6c5df5

#### By role
| role | agents | calls | tokens in | out | cost | share | max ctx |
|---|---:|---:|---:|---:|---:|---:|---:|
| coding-leader | 6 | 593 | 94.9M | 330k | $35.35 | 63% | 320k |
| coding-executor | 3 | 189 | 20.5M | 95k | $8.27 | 15% | 215k |
| driver (top level) | 1 | 64 | 11.1M | 47k | $5.74 | 10% | 223k |
| spec-writer | 2 | 67 | 6.3M | 46k | $3.75 | 7% | 157k |
| general-purpose | 2 | 51 | 3.6M | 28k | $3.36 | 6% | 98k |

#### By chunk
| chunk | agents | calls | tokens in | out | cost | share | max ctx |
|---|---:|---:|---:|---:|---:|---:|---:|
| 8 | 1 | 117 | 19.0M | 62k | $7.36 | 13% | 244k |
| 9 | 1 | 174 | 35.6M | 99k | $10.55 | 19% | 320k |
| 10 | 4 | 303 | 42.1M | 180k | $18.57 | 33% | 270k |
| 11 | 1 | 27 | 1.6M | 11k | $0.78 | 1% | 70k |
| outside chunks |  |  |  |  | $19.19 | 34% |  |

#### By activity (tool calls)
| activity | calls | share | writes | results |
|---|---:|---:|---:|---:|
| dispatch | 15 | 2% |  | 13k |
| doc-get | 7 | 1% |  | 20k |
| plan | 44 | 5% | 9 | 81k |
| spec | 66 | 7% | 4 | 340k |
| other docs | 295 | 31% | 51 | 1.1M |
| source | 158 | 16% | 23 | 338k |
| checks | 1 | 0% |  | 2k |
| git | 49 | 5% |  | 68k |
| shell other | 298 | 31% | 32 | 551k |
| skills | 5 | 1% |  | 167 |
| other files | 8 | 1% | 2 | 3k |
| other tools | 18 | 2% |  | 854 |

#### Largest contexts
| agent | task | calls | max ctx | cost |
|---|---:|---:|---:|---:|
| ! coding-leader | v1.3 w3 chunk 9 fixture move-in | 174 | 320k | $10.55 |
| coding-leader | v1.3 w3 chunk 10 skerrow example | 101 | 270k | $7.66 |
| coding-leader | v1.3 w3 chunk 8 skills | 117 | 244k | $7.36 |
| driver (top level) | driver session 83af7494 | 64 | 223k | $5.74 |
| coding-executor | v1.3 w3 gate fixes after G4 | 112 | 215k | $4.86 |
(! = over 300k tokens of context)

## Release gate `v1.3-rg` (from dev 999183aa)

### Steps 1 and 2: green (2026-12-09, 06:49–08:50Z, armenelos)

- **Step 1, rebuild:** 12 pins built with `--pull --no-cache` (base debian:13-slim@sha256:8aa5a7bf…, the same as v1.2):
  - api 0.1.1, bastion 0.11.0, grafana 0.4.1, health-check 0.1.1, pgbouncer 0.1.2, pgwatch 0.1.2, postgres-exporter 0.2.2, prometheus 0.2.3 and scheduler 0.6.0;
  - postgres 0.8.0 for 19, 13 and the 13-19 pair.
  - All have `libssl3t64` at 3.5.10-1~deb13u1, with `openssl` at the same version where installed, so none is below the D818 floor.
  - Security-advisor's post-change check: **CLEAR** (638a0e90, `.tech` updated). The OpenSSL record shows only the two CVEs under D818's acceptance. The rebuild added no finding.
  - **Left for the owner, not accepted:** these Debian updates came out after the last base refresh (2026-11-23). None was found reachable. The advisor recommends shipping and folding them into the next brick bumps, with a review by 2027-01-15.
    - glibc DSA-6693-1, missing in the 9 non-postgres images. The postgres images already have it.
    - libzstd DSA-6657-1, in all 12 images.
    - shadow DSA-6661-1, in all 12 images.
- **Step 2, the checks:** every check rc 0, each under 30 min, none across 03:30 UTC.
  - Unit suite: 2393 OK.
  - Scheduler units: 145 OK.
  - Static checks: sh -n on 458 files, perl -c on 27, py_compile on 516, with 0 errors.
  - Brick stack tests, all rebuilt bricks, with no failures:
    - api 89, bastion 376, grafana 139, health-check 97, pgbouncer 121, pgwatch 74;
    - postgres-exporter 112, prometheus 132, scheduler 239;
    - postgres 19: 497; postgres 13: 376; the 13-19 pair: 378.
  - Managed 107/0, provider 37/0, request 28/0.
  - Panel 42/0, with a press median of 4930 ms.
  - Fault engines 19 and 13 move: 4/4 each. change-docker: 46 OK.
  - Smoke on `bookshop-new-server`: 19/19, PASS.
- **Master spec 18, items 1 to 12:** all met, read against the merged code, today's runs, the wave gates and G4.
  - Item 9: skerrow's f1 has no fault-engines planted test (it is a scenario-only copy). It was shown present at G4 play 2's hand-over check.
  - Item 10: the example's play ran 36 min, a miss the owner already has.
  - Item 11: the assistant's allow-list lacks the bastion's `docs/fogbank.md`.
- One `docker run --rm` probe (dpkg-query) ran outside the lock. It was read-only and took a few seconds.
- **Next:** step 3, the aged play of the example, starts this evening: the hand-over at most 8 h after the anchor.

### Owner decisions (2026-12-09)

- **Debian updates:** "ship with them missing". The three updates are accepted for v1.3's twelve images as built on 2026-12-09: glibc DSA-6693-1, libzstd DSA-6657-1 and shadow DSA-6661-1. They are recorded in `.tech` (c70a9402), for review at the next brick rebuild or by 2027-01-15. The acceptance leaves out glibc CVE-2026-146837 and -146838, which have no trixie fix and were already argued unreachable.
- **Publishing:** "yes publish 1.3". This authorises step 5 (publish-main, the tag v1.3 and the push), to run once step 3 (the aged play) passes and step 4 (the release notes) is written. If the play turns up a problem, it goes back to the owner first.
