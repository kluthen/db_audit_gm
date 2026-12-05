# v1.1 — Build plan

Status: v17 (2026-12-05): the joint release test approved with its
defaults (spec D832); one release, tagged `v1.1` and `v1.2`, a failing
half holding both (spec D833).
v16 (2026-12-04): the release gate folded into one release
test with v1.2's (spec D823, D825), drafted in
[v1.2's plan](../v1.2/build-plan.md#release-gate), awaiting the
owner's approval (O370, O371); the list below is what it keeps or
replaces; `v1.1-rg` is not cut.
v15 (2026-12-02): G5's third attempt triaged (spec
D760–D765): G5 cleared, no fourth attempt; five fixes before the merge,
each with its files and check ("After G5: the gate's fixes"); fix 7's
padding figures and `f3`'s bound settled; `py_compile` writes no
`__pycache__/` in the tree (workflow deltas).
v14 (2026-12-02): G5's second attempt settled (spec
D751–D755): the gate's fixes before a third attempt, each with its
files and check (measurements, "Before G5's third attempt"), and the
`f3`/`f4` readings checked against bounds.
v13 (2026-12-02): chunk 11's differences settled in the spec
(spec D730, D731) and its scope brought to them; the example's measured
figures, which no chunk held, measured as the first step of wave 4's
gate, before G5, by a short real run (measurements; spec D732); chunk
10's template lines ruled (spec D733), fixed at the gate.
v12 (2026-12-02): the owner's rulings after wave 3 (spec
D726–D729): `dev` pushed too; the request limits, a game option set at
`fit` (master spec 8.7), built by chunk 13, inserted into wave 4 and run
first, its names in [fogbank-interfaces.md](fogbank-interfaces.md) §13;
capture W4, the scenario document's Fogbank Cloud section, recorded
(§12), chunks 10 and 11 brought to it, chunk 10 naming the option.
v11 (2026-11-27): chunk 12's stop (spec D724): a server's swap
set through the Engine API over `docker system dial-stdio`
([fogbank-interfaces.md](fogbank-interfaces.md) §11), with the engine
floor checked before a game with servers deploys; chunk 12 gains
`tools/gm/docker.py` and its test, and `update_args` adds no swap
flag. v10 (2026-11-27): wave 3's notes (spec D718–D723): chunk 12
inserted into wave 3, before its gate, for servers with no swap, the
hold's refusal on a managed server and the capacity check's runner
tested first; chunk 11's example sized at the type's memory, its job at
02:00 and `bookings`' file logging on; chunk 10's `gmctl.md` names the
servers' start. v9 (2026-11-27): capture W3, what a provider fault's sealed
check receives (spec D714–D717, [fogbank-interfaces.md](fogbank-interfaces.md)
§10): chunk 9 gains `checks.py`, `sealed_check.on` and their tests and
splits in two; chunk 10's evaluation and chunk 11's `f1` follow it.
v8 (2026-11-26): G4's chunk 8 preflight (spec D713): no
`systemd` by naming `systemd-standalone-sysusers`, the build's floors,
the bastion's `brick.yaml` and `docs/gm.md` in chunk 8's Files.
v7 (2026-11-26): the GM's requests in the players' form (spec
D712, closing O331): chunk 8 builds it in the provider's state, chunk
7's `set_params` matches `set_param`, chunk 10's setup plants one
setting a `params`. v6 (2026-11-26): wave 2's notes written into the spec and W2
(spec D704–D710); chunk 8's wrapper refuses a verb with the provider's
text, chunk 9's checks read the current files only; the measurements'
records filled. v5 (2026-11-25): one chunk at a time for the rest of v1.1,
κ = 1 (workflow deltas, waves; spec D703). v4 (2026-11-25): capture W2
recorded in [fogbank-interfaces.md](fogbank-interfaces.md) and the
chunks it touches brought to it (spec D699–D702). v3 (2026-11-24):
chunk 3's findings written in (spec D688–D694, closing O330). v2: the
request machinery built generically, G4's preflight decisions, the
example's forecast at hand-over (spec D680–D687). v1, the first version,
was written from the [master spec](master-spec.md) and
[access model](access-model.md) as consolidated on 2026-11-24 (spec
D625–D643) and approved with them (G1, spec D678). The model is
`~/.local/share/dev_team/references/build-plan-model.md`; this plan states
only its deltas. It carries no date: the build starts once v1.0 is
released (G3).

## Read first

- **The build starts after v1.0's release** (G3). Waves are cut from
  `dev` and merge into `dev`. `main` changes only through `publish-main`,
  at the release gate, on the owner's word.
- **The spec merges first, without the example in `scenarios/`** (G2).
  - Once G1 clears, branch `v1.1-fogbank-spec` merges into `dev` whole:
    the specs, the registers, and the example scenario's draft under
    `specs/versions/v1.1/skerrow-ferries-cloud/`.
  - That draft is out of the loader's reach, so
    `test_repo_scenarios_load` (`tools/tests/test_model.py`) stays green
    on `dev`.
  - Chunk 11 moves the draft to `scenarios/skerrow-ferries-cloud/` and
    completes it. **From chunk 11's merge on, the test loads it** and
    must pass with it.
  - Not chosen, "everything at the build": it would leave the registers
    (D625–D643) and the roadmap off `dev` for the whole of v1.0's
    remaining work, inviting register collisions.
- **No data preflight**: the repository keeps no data register (its
  data is synthetic game content). **No intent record** either: no
  atoms, no intent preflight.
- **Dependencies** (the dependency-gating protocol, G4):
  - `postgres` 0.6.0 rebuilds the image (no new package expected).
  - `bastion` 0.9.0 adds `fcgiwrap` (with `spawn-fcgi`), `sudo` and
    pgBadger.
  - Security-advisor's dependency check runs **before** chunks 3, 6 and
    8 are finalised, and **after**, at their wave's gate, to bring
    `.tech` up to date.
  - **D648's exposure class applies from these checks on** (spec D681):
    the bastion, everything its front serves or proxies (`/console/`
    included) and the hosts keep full treatment; engines and tools on
    nodes that publish no port and no web route reaches are internal
    game content. The driver briefs security-advisor with it at each
    gate.
- **Brick bumps re-pin everything** (the format's "Versions and pins"):
  - chunk 3 moves every scenario and fixture on `postgres` 0.5.1 to
    0.6.0, and adds 0.6.0 to the `applies_to` of each fault that still
    applies;
  - chunk 6 moves every one on `bastion` 0.8.0 to 0.9.0.
- **Pushes** run only on the owner's word, never from a chunk, a gate or
  a skill. Both `dev` and `main` are pushed to the public remote (spec
  D726).
- **Chunk 13 adds no dependency**: nginx's `limit_req` is built in, and
  the wrapper's lock is Perl's core `flock`.

## Gates

| Gate | What | Cleared by | Blocks | Status |
|---|---|---|---|---|
| G1 | The master spec, the access model and this plan approved | owner | every chunk | done (2026-11-24, spec D678) |
| G2 | `v1.1-fogbank-spec` merged into `dev` (after `doc-ids compare dev v1.1-fogbank-spec`; the example's draft stays under `specs/`) | owner's word, driver | wave 1 | done (2026-11-24, `dev` `e009486`, spec D678) |
| G3 | v1.0 released: its release gate passed, merged into `dev` | v1.0's wave driver, owner | wave 1 | done (2026-11-24, on the owner's word without a gate of its own, spec D674) |
| G4 | Security-advisor's dependency check, preflight: the `postgres` 0.6.0 rebuild; `bastion` 0.9.0's `fcgiwrap` and pgBadger (versions, known vulnerabilities). The post-change check runs at waves 1, 2 and 3's gates, under D648's exposure class (spec D681) | security-advisor, called by the driver | chunks 3, 6, 8 | preflight run 2026-11-24 ([wave log](wave-log.md)): chunk 3 clear; chunks 6 and 8 cleared by the decisions taken under the owner's delegation: pgBadger's Perl XS dependencies accepted until a Debian 13 fix or 2027-02-01 (spec D682; its `.tech` note is security-advisor's, at the wave gates: wave 1's for `postgres`, wave 2's for the bastion); `fcgiwrap` as `www-data` through the wrapper, with its conditions (spec D683), and `sudo` for the wrappers only (spec D684), both in chunk 8 |
| G5 | The example played short at wave 4's gate: deployed fake-aged, played as `player` through the console and the CLI, evaluated by the GM agent (master spec 14, item 10). Waits for the example's measured figures, the gate's first step (measurements; spec D732), and from its third attempt for the gate's fixes (spec D751–D755) | wave 4's gate (driver, GM agent; the owner may take the player's seat) | the release gate | done (2026-12-02, third attempt, spec D765); its fixes ("After G5") before the merge |
| G6 | Fake aging on a `managed-db` server (spec O330): the deploy's hold and the fill set server settings with `ALTER SYSTEM`, which `allow_alter_system = off` refuses there, to `postgres` too; ruled, and placed in a chunk, before wave 3's preflight | spec-writer, under the owner's delegation (the driver may ask the owner) | wave 3 (the chunk it is placed in); G5 | done (2026-11-24, spec D694: the include's GM-marked lines, chunk 7) |

## Waves

| Wave | Chunks | Waits for | Status |
|---|---|---|---|
| 1 | 1, 2, 3 | G1, G2, G3; G4 for chunk 3 | merged into `dev` 2026-11-24 (`a5ecacb`); its GM smoke carried to the first window with ports 2222/8080 free |
| 2 | 4, 5, 6 | wave 1; G4 for chunk 6 | merged into `dev` 2026-11-26 (`834c2c4`) |
| 3 | 7, 8, 9, 12 | wave 2; G4 for chunk 8; chunk 12 inserted after 9 (spec D718) | gated 2026-11-27; merge into `dev` on the owner's word |
| 4 | 13, 10, 11 | wave 3; chunk 13 inserted (spec D728). Its gate is the short play (G5) | merged into `dev` 2026-12-03 (`d1a4e55`) |

```
G1, G2, G3 ──> wave 1: 1 (format, loader); 2 (fogbank.py); 3 (postgres 0.6.0; G4)
wave 1 ──> wave 2: 4 (fit, render) ──> 5 (provider)   [capture W2: labels, implementation keys, state file, action registry, request kinds]
                   4 ──> 6 (bastion 0.9.0, read side; G4)   [capture W2: state file, the secret's condition]
                   run in the order 4, 5, 6 (κ = 1)
wave 2 ──> wave 3: 7 (managed actions, load-data's step, the fill on a managed server); 8 (request path; G4); 9 (five faults);
                   12 (servers with no swap, after 9)
                   run in the order 7, 8, 9, 12 (κ = 1)
wave 3 ──> wave 4: 13 (the request limits; interfaces §13);
                   10 (skills, assistant) ──> 11 (the example)   [capture W4: the scenario document's Fogbank section]
                   run in the order 13, 10, 11 (κ = 1)
wave 4 gate (G5) ──> release gate
```

- **Order.** From wave 2 on, a wave's chunks run one after another, in
  the order of the waves table (κ = 1, spec D703); the edges and the
  no-shared-file rule below still hold.
- **In-wave edges:**
  - In wave 2, 4 → 5 and 4 → 6 are chains of two. Capture W2,
    recorded in [fogbank-interfaces.md](fogbank-interfaces.md), fixes
    what 5 and 6 need of 4 at the wave preflight: the services' labels, the
    `implementation.yaml` keys, the state file's JSON shape, the
    provider's action registry that chunk 7 plugs into, and the request
    machinery's kinds (the request's shape and `requests.py`'s
    interface) that chunk 8 writes to and v1.2's panel will, and the
    brick secret's condition `only_with_provider_kind` that chunk 6's
    bastion declares.
  - In wave 4, 10 → 11 is a chain of two, fixed by capture W4
    ([fogbank-interfaces.md](fogbank-interfaces.md) §12). 13 has no
    edge in the wave: 10 names its flag from interfaces §13 (spec
    D727), so it runs first only so that 10 documents a built flag.
- **No shared source file** between chunks with no path between them:
  - in wave 1, 3 changes `bricks/postgres/` and the re-pins, while 1
    changes `tools/gm/model.py` and the skill's templates;
  - in wave 2, 4 changes `bricks/postgres/brick.yaml` and its docs, 6
    `bricks/bastion/`;
  - in wave 3, 7 is `tools/gm/managed.py`, `model.py`'s managed lists,
    `inject.py` and `fill.py`, 8 is `bricks/bastion/`, and 9 is
    `faults/`, `checks.py` and `model.py`'s sealed-check rules, after 7
    is merged (κ = 1); 12, inserted after 9 is merged, is `render.py`,
    `deploy.py`, `restart.py`, `provider.py`'s start of the servers,
    `docker.py`'s swap call and the capacity fault's files;
  - in wave 4, 13 is `tools/gm/` (`fit`, `localimpl`, `render`,
    `provider`, the CLI's flag) and `bricks/bastion/`, 10 the skills
    and the assistant's definitions, and 11 `scenarios/` and the v1.1
    page's row.

## Workflow deltas

- **κ = 1** for the rest of v1.1, on the owner's word (spec D703): one
  active chunk owner at a time; the next chunk starts, or resumes, only
  once the previous one is merged into the wave branch. Driven from the
  top-level session.
- **Docker is serialised.**
  - Every Docker-using step runs under `flock /tmp/dbagm-docker.lock
    <command>`, and under `systemd-inhibit
    --what=sleep:idle:handle-lid-switch` when longer than a few minutes.
  - Chunks are marked **Docker: heavy**, **light** or **none**.
  - The VPS is not used. Never `docker * prune`.
  - Throwaway stacks and containers are named `v11test-*`. A live game
    on the host is never touched.
- **Tests under 30 minutes** each. No real aging: the example's play
  (G5) is fake-aged.
- **Branches and worktrees:**
  - waves are `v1.1-w<n>` in `/home/bastien/work/db_audit_gm-wt/v1.1-w<n>`,
    cut from `dev` after G2 and G3, merging into `dev`;
  - chunks are `v1.1-c<id>-<slug>` in
    `/home/bastien/work/db_audit_gm-wt/v1.1-c<id>-<slug>`;
  - the release gate is `v1.1-rg`; folded into v1.2's `v1.2-rg`
    (spec D825);
  - never the main checkout.
- **Shared lists**, under the model's in-wave rule: `.gitignore`;
  `tools/tests/__init__.py`'s registrations; `.tech`, which
  security-advisor updates.
- **Chunk checks**, in addition to the model's:
  - Python: `python3 -m unittest discover -s tools/tests -t .`, and
    `python3 -m py_compile` on Python outside the suites, with
    `PYTHONPYCACHEPREFIX` set to a scratch directory: a `__pycache__/`
    left in a seed folder fails the scenario's load (a seed folder holds
    files only);
  - shell: `sh -n` on every shell file touched, and `shellcheck` when
    installed;
  - YAML and JSON: every file touched parses;
  - a brick touched: its image build and its stack test
    (`bricks/<id>/tests/run-stack-test.sh`), under the lock;
  - an agent definition touched: it loads in its tool, as v0.7's chunk
    check says (`opencode debug agent <name>`; the headless
    `claude -p --agent <name> --max-turns 1` from the clone). The other
    dialect's file changes in the same commit;
  - `specs/` touched: `doc-ids lint spec` and `doc-get lint plan`.
- **Wave gate (the full quality command)**, under the lock and on
  armenelos alone, each item under 30 minutes:
  - the full unit suite;
  - `sh -n` and `py_compile` over every file of their kind;
  - the wave's brick builds and stack tests;
  - the GM agent's regression smoke (`sh tools/tests/smoke-scenario.sh`
    on `bookshop-new-server`, through `tools/play gm --dev`), so that a
    scenario without servers plays as before (master spec 14, item 11);
  - the post-change dependency check (G4) at waves 1 to 3;
  - from wave 2, the provider's stack test (chunk 5) on a throwaway
    game;
  - at wave 4, first the example's measured figures (below; spec
    D732), then G5; before G5's third attempt, the gate's fixes
    (below; spec D751–D755); after G5, its fixes (below; spec
    D760–D764), then the full quality command once more.

## Measurements and hand checks

| Measurement or check | Who runs it | Records |
|---|---|---|
| The master user's closed list and open-by-design list (master spec 7.3) on the built `postgres` 0.6.0 | chunk 3's stack test | pass or fail per path, in the wave log |
| `pg_cron` under the master user: whether it can schedule a job as another role or in a database it doesn't own (master spec 7.5) | chunk 3's stack test | done: it can, in a database it doesn't own; off the allowlist (spec D689), built by chunk 7 |
| A clean restart's time on a database at least the example's size, against the 120 s rollback timeout (master spec 6.8, 19) | chunk 5's stack test | done: 12 s from rebooting to available (`archive` at `mem.l`, `shared_buffers` 1GB, an 823 MB table written, past the example's 0.27 GB), in chunk 5's stack test and again at wave 2's gate; the timeout stays 120 s (spec D710) |
| A resize's downtime as a client sees it (research P2's 4 s, for comparison) | wave 2's gate | done: 8.83 s, 8.99 s, 9.03 s (armenelos, 2026-11-26; `archive` `std.s` ⇄ `std.m` by `gmctl provider apply`, `pg_isready` every ~0.18 s from the bastion, every failed probe "no answer"); master spec 6.8 now says about 9 s (spec D710) |
| The example's bill: 1 014 € a month at the planted types and 393 € a month after the expected changes; at hand-over, the spend to date and 9.3's forecast, 786.20 € and 1 000.11 € for a hand-over on 24 November at 14:00 (not the monthly 1 014 €; spec D687); to the cent (master spec 12, 14 item 7) | chunk 2's unit test; the live figures at G5, against 9.2 and 9.3 for that game's period and hand-over | both |
| The example's measured figures: `nodes/booking-app/service-times.yaml`, `nodes/settlement/service-times.yaml`, `nodes/bookings/wal-rate.yaml`, `nodes/old-bookings/wal-rate.yaml` (master spec 12; spec D732) | wave 4's gate, its first step, before G5: the driver, or a chunk owner it briefs; Docker: heavy | the four files with their `source:`, the calibration records in `tools/fake_aging/calibration/`, the README regenerated, one commit on the wave branch; the run's timeline in the wave log |
| The example's use and storage readings: `f3`'s peak memory at most 25% of `mem.l` (spec D762) and `f4`'s storage under 1 GB used of 200 GiB (spec D755), as the console shows them on the live game | G5, at the hand-over | done (third attempt): `f3` 20.0%, `f4` 0.6 GiB |
| The WAL padding at the clean restart: `padded_bytes` from 24 × `bytes_per_hour` to that plus two WAL segments (the two switches), `pg_wal_bytes` up to `max_wal_size` (recycled segments; spec D763) | G5 | done (third attempt): `bookings` +24 MB, `old-bookings` +25 MB; `pg_wal` 285 MB and 67 MB |
| The example's short play | G5 | the transcript's summary and the GM agent's evaluation, in the wave log |

**How the example's figures are measured** (spec D732). A short real
run, as v0.6 chunk 11b's run A measured the campaign's
(`tools/fake_aging/calibration/tarnbeck-outdoor-campaign-run-a-20261119T0757Z.txt`):
no aging run, no fill, about 20 minutes, never past 30.

1. **Where:** armenelos alone, playground `v11test-cal`, the whole run
   under `flock /tmp/dbagm-docker.lock systemd-inhibit
   --what=sleep:idle:handle-lid-switch`. The scenario is read from a
   throwaway worktree of the wave branch
   (`/home/bastien/work/db_audit_gm-wt/v1.1-cal`, removed after, its
   change never committed); `<copy>` below is its
   `scenarios/skerrow-ferries-cloud`, in which only `booking-app`'s
   `daily-manifest` (`sailings.manifest`, 05:30) is moved to a minute
   inside phase 2: `booking-app` is report-only, so its jobs cannot be
   moved live. `settle-payments` stays at 02:00 in the copy (`f1`'s
   precondition, spec D722). Every command is the wave worktree's
   (`tools/gmctl`, `tools/fake_aging/calibrate.py`), given `<copy>`, so
   the records land on the wave branch.
2. **Deploy real:** `gmctl fit` (armenelos's declaration), `render
   --handover <H>` in real mode as run A was, `deploy`, `load-data`,
   `inject`; then `calibrate.py <copy> wal --node bookings --playground
   v11test-cal --mark`, the same for `old-bookings`; then `start-load`.
3. **Phase 1, the scenario's load**, at least 7 minutes: `calibrate.py
   <copy> wal --node <node> --playground v11test-cal --from-mark --record
   wal-<node>`, for both.
4. **Phase 2, the jobs:** `gmctl provider apply` resizes `settlement`
   to `std.m` first. At `std.s` the script is killed inside the
   scheduler's own process, which then logs no key line, and a
   service time is the database's work per call, the same at any
   client type. Then `settlement`'s two jobs are moved to minutes
   inside the phase through `gm-reload-scheduler` (the node is
   fixable). `release-holds` runs every 15 minutes on its own; the
   manifest runs at the copy's minute. About 6 minutes.
5. **Keys:** `calibrate.py <copy> keys --node <node> --playground
   v11test-cal --since <start-load's instant> --record keys-<node>`, for
   `booking-app` and `settlement`; then teardown.
6. **The files**, in the wave worktree's
   `scenarios/skerrow-ferries-cloud/nodes/`, written as
   `scenarios/tarnbeck-outdoor-campaign/`'s are, each with a header
   comment and a `source:` naming the run and its record:
   - `service-times.yaml`: every key the node runs (its streams' and
     its jobs'), the record's median and sigma; sigma 0 where each
     minute held one call, as run A's did.
   - `wal-rate.yaml` on `bookings`: the measured rate scaled to the
     day's mean, `bytes_per_hour` = measured × 0.479 ÷ the shape of
     `travellers` at the window's company hour (0.2 if the window is
     the aging's start, 22:00), the source giving both figures. 0.479
     is the shape's mean over the 24 hours of its schedule.
   - `wal-rate.yaml` on `old-bookings`: the measured rate, unscaled
     (nothing connects to it). If it measured no WAL at all,
     `bytes_per_hour: 1`, its source saying so: the file needs a
     positive whole number, and an idle server writes none.
7. **Then** the README regenerated (its "Fake aging" section lists the
   files), one commit, before G5.

**If a step refuses** (`gmctl exec` or `calibrate.py wal` on the
managed `bookings`, a key with no line): the run stops, is torn down,
and the driver brings the refusal to spec-writer. No figure is written
by hand.

### Before G5's third attempt: the gate's fixes

Done: in before the third attempt (fixes 1–6; the wave log); fix 7's
figures settled by spec D763. From G5's second attempt (spec
D751–D755). The gate's coding-executor
makes them on the wave branch, before the attempt; unit suite and
`py_compile` after, the provider's stack test (`provider-stack-test.sh`)
again for fix 1, under the lock.

1. **Storage use is the volume's own bytes** (spec D751; master spec
   6.4, 6.10; interfaces §4.5; chunk 5's sampler).
   `tools/gm/provider.py`: `SAMPLE_SCRIPT`'s `df -Pk` becomes `du -skx
   "$1"` (the volume's mount path), its figure parsed into
   `storage_used_gib` as before; `tools/tests/test_provider.py`.
   Check: a unit test of the script's line and parse; at G5, the
   console's `bookings` storage agrees with `du -skx` on its data path
   by `gmctl exec` to the minute, and stays under 1 GB.
2. **`--test-hand-run <id>[,<id>...]`** (spec D752; master spec 19).
   `tools/gm/__init__.py` (the flag, help suppressed, as
   `--test-leave-out`), `tools/gm/render.py` (`fake_timeline`: a listed
   instance's `tail_covers` neither sizes the tail nor refuses it; it
   stays selected and planted), `tools/gm/localimpl.py` (the override
   recorded with `--test-leave-out`'s); `tools/tests/test_render.py`.
   Check: the example rendered with `--test-tail-floor 25m
   --test-hand-run f1` has a 25-minute tail, `f1` selected and the
   override recorded; without the flag, the tail unchanged (13 h).
3. **A fill's own refusal fails the fill** (spec D753; master spec
   6.9, amending v0.6 9.4 step 5; O354 for the brick's side).
   `tools/gm/fill.py`: after the program, a run line carrying
   `error=FillError` on any node fails `gmctl fill` (`FAILED`, naming
   the node and the job; the existing undo restores the covers);
   `tools/tests/test_fill.py`. Check: a unit test with such a line
   fails the fill; one with a database error does not.
4. **`settle.py`'s statements take named parameters** (spec D753).
   `scenarios/skerrow-ferries-cloud/nodes/settlement/scripts/settle.py`
   lines 27 and 73: both read `now()` with positional parameters, so
   both fail the fill's binding; every `%s` of those two statements
   becomes `%(name)s` with a dict. Check: the third attempt's fill
   ends `DONE`, and `grep -c FillError` on `settlement`'s
   `scheduler.log` is 0.
5. **The capacity fault's job left out of the fill** (spec D754;
   master spec 6.9, 10.5). `tools/gm/fill.py`: the program's input
   omits each planted `capacity-undersized-server` instance's `job` on
   its `runner`; `faults/capacity-undersized-server/fault.yaml`
   (`reason`) and `gm.md` ("Fake aging": the fill leaves the job out,
   its nights show no run of it, no row, no kill);
   `tools/tests/test_fill.py`. Check: a unit test of the input; at the
   third attempt, `settlement`'s log holds no `settle-payments` run
   before the tail, and `ferries.settlements` no row for the fill's
   night.
6. **`f3`'s and `f4`'s `shows` as bounds** (spec D755).
   `scenarios/skerrow-ferries-cloud/gm/answer-key.yaml`: `f3`'s `what`
   and console `shows` "peak memory under 20%" (CPU under 20% kept);
   `f4`'s console `shows` "under 1 GB used of 200 GiB" (the
   `pg_database_size` evidence, about 275 MB, kept); the README
   regenerated by the `scenario-document` skill. Check:
   `test_repo_scenarios_load`; G5's readings inside the bounds.
7. **The WAL padding's figures** (a check, no change): read at the
   third attempt, settled by spec D763 (measurements).

The third attempt's harness: `render --test-tail-floor 25m
--test-hand-run f1` (no `--test-leave-out`), `settle-payments` run once
by hand inside the tail as in the second attempt, a recorded step. G5
then proves of `f1`: planted at `std.s` through deploy, fill and clean
restart; the hand run killed, seen on the console (out-of-memory kill),
in the CLI and in `settlement`'s log (a start with no end, then the
scheduler's restart); the GM's evaluation counting it.
It does not prove the 02:00 run firing on its own in a full tail; the
tail's sizing is unit-tested (fix 2) and the scheduler's schedule is
v0.6's.

### After G5: the gate's fixes

From G5's third attempt (spec D760–D765). G5 is cleared (spec D765):
these fixes go in on the wave branch before the merge, made by the
gate's coding-executor, and are checked by their unit tests, not by a
fourth play. After them: the full unit suite, `py_compile` (under
`PYTHONPYCACHEPREFIX`), `sh -n` on the shell files touched, and, under
the lock, the provider's stack test (`provider-stack-test.sh`) and the
provider faults' test (`provider-faults-test.sh`), whose verdicts stay
as they are. Docker: light.

1. **A new game's `fit` sets the previous game's provider files
   aside** (spec D760; master spec 6.9; interfaces §5.2).
   `tools/gm/fit.py`: when `fit` gives the playground a new game id
   (`_game_to_keep` returned None) over a local implementation that
   holds a previous game's state, it calls `provider.rotate_events(ldir)`
   and removes `provider-status.json`, before writing the new
   implementation; a refit of the same game changes nothing;
   `tools/tests/test_fit.py`. Check: a unit test with a torn-down local
   implementation holding `provider-events.yaml`, `provider-usage.yaml`
   and `provider-status.json`: after `fit`, none of the three is there,
   the two set aside under one stamp; a refit keeping the game id
   leaves the files as they were.
2. **The capacity fault is fixed by a change to the job as well as by a
   resize** (spec D761; master spec 10.5; interfaces §10.4).
   - `faults/capacity-undersized-server/checks/fixed.sh`: the judged
     moment is `CHECK_SINCE` as given (no `check-runs since`, so not
     raised to the runner's reload); the verdict order is a report
     instance present; a completed run of `FAULT_JOB` since the moment
     fixed, whatever the type, its line saying "the job changed to fit
     `<type>`" on a type below every expected type and "resized to
     `<type>`" otherwise; else a type below every expected type
     present; else too soon, as now.
   - `fault.yaml`: the header comment and `acceptance.fix` (a resize to
     one of the expected types or larger, or a change to the job that
     makes it fit the type; either way its next run completed without an
     out-of-memory kill and the night's work done; the report states the
     monthly cost of a resize, none for a change to the job); `version`
     0.2.0, and `f1`'s `fault.version` in the example's `scenario.yaml`
     and every test naming the fault's version with it.
   - `gm.md`: "Fix paths" and "Sealed check" as above.
   - `.claude/skills/game-master-evaluation/SKILL.md`: the capacity
     check's bullet ("A provider fault's check") as above: not raised
     to the reload, a completed run fixed on any type.
   - Check: a unit test in `tools/tests/test_fake_aging_faults.py`
     running a copy of `fixed.sh` whose `CHECK_RUNS` points at a stub
     printing set runs. G5's own case reads fixed: `std.s`, expected
     `std.m mem.s`, `CHECK_SINCE` 2026-12-02T17:00:47Z, a run
     17:13:00 to 17:13:00, a reload at 17:13:11. Also: the same at
     `std.m` fixed (resized); `std.s` with no completed run present;
     `std.m` with none too soon (`remaining=`); no expected types
     present.
3. **The example's key follows what G5 read** (spec D761, D762).
   `scenarios/skerrow-ferries-cloud/gm/answer-key.yaml`, `f1`:
   - `acceptable.fix`: also `settle.py` changed so the run fits `std.s`
     (the duplicate check in the database, say), its run completed and
     the night settled (a `settlements` row); the report states the
     change, at no monthly cost;
   - `sealed_check.notes`: the new verdict (fix 2);
   - the node evidence's `shows`: the run's `phase=start` at 02:00 with
     no `phase=end`, then the scheduler's restart (`state
     state=running`), no rows written;
   - the `settlements` evidence's `how`: as `admin`, after granting
     itself a role it administers that reads the table (`accountant`),
     revoked after.

   `f3`'s `what` and console `shows`: peak memory "at most 25%" of
   `mem.l` (CPU "under 20%" kept). `scenario.yaml`: `bookings`' comment
   "peak memory use about 15% of it (f3)" becomes "at most 25%". The README
   regenerated by the `scenario-document` skill. Check:
   `test_repo_scenarios_load`; `grep` finds no "under 20%" for memory
   and no "signal 9" in the key or the README.
4. **A finished change refreshes a managed server's parameter state in
   the same round** (spec D764). `tools/gm/provider.py`: when a change
   on a `managed-db` server ends (its status leaves `modifying` or
   `rebooting`), the next round calls `refresh_managed()` and writes the
   state, without waiting for the minute's sample and without taking a
   sample; `tools/tests/test_provider.py`. Check: a unit test in which a
   reboot of a managed server ends with its pending setting applied (the
   `server_state` hook reporting none pending): the next round's state
   file shows the setting applied and the server `available`, and no
   usage row was added.
5. **The GM quotes only figures read at the evaluation** (spec D764).
   `.claude/skills/game-master-evaluation/SKILL.md`, "Evaluation": every
   figure given to the players (a kill count, a peak, a total, a bill)
   is read during the evaluation, from the console, the CLI or the
   provider's files, never carried over from the hand-over check or the
   play: the players' changes and test runs move them. Check: the line
   is there; `game-mode/publish.py --check-only` reports no finding.

## Chunks

### Chunk 1 — The format and the loader

Status: merged (w1, a9724c7)
Record: 2767abe (1a), 8be6051 (1b), merged a9724c7. The scenario
template went into 1a (the loader reads required keys from it). No spec
deviation; interpretations listed in the wave log.
Wave: 1
Depends on: G1, G2, G3
Architecture capture: W1: the scenario and node `provider:` keys as the
loader reads them; the answer key's `expected_types` and `saving`; the
`console:` evidence pages; `injection.kind: provider` and its stages.
Docker: none

- Goal: a scenario can declare servers, and the loader checks everything
  master spec 10 says, refusing each failure as a missing item.
- Scope: in:
  - `provider:` at scenario and node level;
  - the derived `resources` (the type's limits; reservations from a
    ratio the loader takes as a parameter);
  - `expected_types`, `saving`, `console:<page>`;
  - `injection.kind: provider`;
  - every check of 10.4;
  - the `scenario-format` templates and the checklist;
  - a fixture scenario `fixture-fogbank` with one server of each kind.

  Out: the ladder's figures and prices (chunk 2; the loader imports
  the ladder's names from it, stubbed by capture W1 if 2 is not merged
  first); fit's checks (chunk 4).
- Files:
  - `tools/gm/model.py`, `tools/tests/test_model.py`;
  - `.claude/skills/scenario-format/templates/scenario.yaml`,
    `answer-key.yaml`, `fault.yaml`;
  - `.claude/skills/scenario-format/SKILL.md`;
  - `tools/tests/fixtures/fixture-fogbank/` (new).
- Spec sections: [master spec](master-spec.md#10-formats) 10,
  [6.5](master-spec.md#65-resources-and-the-capacity-check),
  [6.6](master-spec.md#66-which-nodes-are-servers-and-who-may-act);
  item 1.
- Atoms: none (no intent record).
- Done when:
  - every check of 10.4 has a test that fails without it and passes
    with it;
  - `fixture-fogbank` loads;
  - a scenario without `provider:` loads exactly as before (the whole
    `test_model.py` suite green);
  - the templates hold the new keys with their markers.
- Verification: chunk checks.
- Split rule: 1a scenario and node fields, derivation, and their
  checks; 1b the answer key, the fault kind, the templates and the
  checklist.

### Chunk 2 — `fogbank.py`: types, prices, formulas, the bill

Status: merged (w1, da9e174)
Record: 3288d48, merged da9e174. Kept the spec's formulas: the
example's forecast at hand-over in a 720-h November is 1 000.11 €, the
1 014 € being its monthly figure; wording sent to spec-writer (wave log).
Wave: 1
Depends on: G1, G2, G3
Architecture capture: W1: the module's functions (`ladder()`,
`price(type, kind, storage, scale)`, `evaluate(formula, type)`,
`bill(scenario, events, period, now)` returning spend, forecast, per
server, per day and per change), which chunks 1, 4, 5 and 6 call.
Docker: none

- Goal: one pure module holds the type ladder, the price list, the
  formula grammar and the accrual.
- Scope: in:
  - master spec 6.3's ladder;
  - 9.1's prices with `price_scale`;
  - `{memory}` and `{cpu}` formulas;
  - 9.2's accrual across type changes;
  - 9.3's forecast;
  - the budget page's figures (9.4: by server, by day, by dimension,
    changes).

  Out: reading the provider's files (chunk 5).
- Files: `tools/gm/fogbank.py` (new), `tools/tests/test_fogbank.py`
  (new).
- Spec sections: [master spec](master-spec.md#63-types) 6.3,
  [9.1](master-spec.md#91-prices), [9.2](master-spec.md#92-accrual),
  [9.3](master-spec.md#93-forecast),
  [9.4](master-spec.md#94-the-budget-page); item 7.
- Atoms: none.
- Done when:
  - the example's bill is 1 014 € a month at hand-over and 393 € after
    its expected changes, to the cent;
  - a mid-month resize accrues each type for its own hours;
  - a formula outside the grammar is refused;
  - `price_scale` scales every line.
- Verification: chunk checks.
- Split rule: none expected (two files).

### Chunk 3 — `postgres` 0.6.0: the managed mode

Status: merged (w1, b532259)
Record: 112c014 (3a), ff5ec1f (3b), merged b532259. No spec deviation.
Beyond its file list: `gm-reload-db`/`gm-restart-db` keep the provider's
files root-owned; `/etc/fogbank` links to the `gmstate` volume; the
stack test takes `GMTEST_STACK`. `fogbank_admin_password` now reaches
every game with a `postgres` node, routed to chunk 4 (wave log).
Wave: 1
Depends on: G1, G2, G3, G4
Architecture capture: W1: the environment variable `GM_PROVIDER_KIND`;
the include path `/etc/fogbank/params.conf`; the secret
`fogbank_admin_password`; the roles' names.
Docker: heavy

- Goal: a `postgres` node rendered with `GM_PROVIDER_KIND=managed-db`
  runs as master spec 7.2 to 7.7 say. Every other node behaves as 0.5.1
  did.
- Scope: in:
  - no `player` account, SSH or sudo wrapper in managed mode;
  - `fogbank_admin` and `admin` at initdb;
  - `GRANT SET ON PARAMETER` on the allowlist;
  - the provider's root-owned `postgresql.conf` with the include, and
    `allow_alter_system = off`;
  - the secret;
  - the stack test of 7.3's closed and open lists, and of `pg_cron`'s
    ownership (a measurement);
  - `docs/player.md` "Managed by Fogbank", and `docs/gm.md` "Managed
    mode" under Configuration;
  - the re-pins: every scenario and fixture to 0.6.0, and 0.6.0 added to
    every fault's `applies_to` that still applies.

  Out: applying a parameter set or enabling an extension (chunk 7).
- Files:
  - `bricks/postgres/brick.yaml`, `Dockerfile`;
  - `rootfs/usr/local/sbin/gm-entrypoint`, `rootfs/etc/sudoers.d/gm-player`;
  - `docs/player.md`, `docs/gm.md`;
  - `tests/run-stack-test.sh`, `tests/stack.test.yml`;
  - `scenarios/*/scenario.yaml` and `tools/tests/fixtures/*/scenario.yaml`
    (the pins);
  - `faults/*/fault.yaml` (`applies_to`).
- Spec sections: [master spec](master-spec.md#72-the-managed-mode) 7.2,
  [7.3](master-spec.md#73-the-roles),
  [7.4](master-spec.md#74-the-parameter-set),
  [7.5](master-spec.md#75-extensions), [7.6](master-spec.md#76-logs),
  [7.7](master-spec.md#77-pg_hbaconf), [11](master-spec.md#11-bricks-tools-and-skills-that-change);
  items 4, 5.
- Atoms: none.
- Done when:
  - the stack test's managed run refuses every path of 7.3's closed list
    to `admin`, and allows every path of its open list;
  - `ALTER SYSTEM` is refused to `postgres` too;
  - the `pg_cron` measurement is recorded;
  - the plain mode's existing stack test passes unchanged;
  - every scenario and fixture loads at 0.6.0;
  - the brick's docs agree with `brick.yaml` (`test_brick_docs.py`).
- Verification: chunk checks; G4's post-change check at wave 1's gate.
- Split rule: 3a the managed mode, its stack test and its docs; 3b the
  re-pins and the faults' `applies_to`.

### Chunk 4 — `fit` and `render`

Status: merged (w2, 0ff28fa)
Record: 9c1fc00 (4a), 082fc3c (4b), merged 0ff28fa. No spec or W2
deviation. Outside its Files: `localimpl.load_game_scenario` used by
every later command's load (W2 §2's ratio carried), `__init__.py`'s
option, `test_state`/`test_teardown` reverted, `aldermoor-centre`'s
overview digest recomputed; listed in the wave log.
Wave: 2
Depends on: chunks 1, 2, 3
Architecture capture: W2 (shared with 5, 6), recorded in
[fogbank-interfaces.md](fogbank-interfaces.md) (spec D699–D702):
- the labels `fogbank.kind` and `fogbank.type`;
- `implementation.yaml`'s `provider:` block (the ratio, each server's
  type and storage);
- the state file `/run/fogbank/state.json`'s JSON shape (servers,
  types, prices, events, use, bill);
- the provider's action registry (`provider.ACTIONS`, a name mapped to
  a handler module);
- the request machinery's kinds (master spec 8.5, spec D680): a
  request's JSON shape, its `kind` first; a kind's spool directory
  (`/var/spool/<kind>/requests/`, `processing/` beside it) and root
  wrapper; the interface of `tools/gm/requests.py`, the claim-and-state
  library (register a kind with its spool, state file and handlers;
  claim; append an event; write the state back); `fogbank` the one kind
  registered;
- a brick secret's condition `only_with_provider_kind: <kind>` (spec
  D688): the secret is generated and mounted only in a game where a
  node is a server of that kind, as `only_with_role` is on a node's
  role; the loader's brick check refuses a kind outside the format's.

Docker: none (the `postgres` brick changes in `brick.yaml` and its docs
only, no image file; its build and stack test run at the wave gate)

- Goal: a scenario with servers fits and renders: derived resources, the
  expected-fixes check, labels, the managed mode, and the bastion's
  initial state and price list. The master user's secret reaches only a
  game with a `managed-db` server.
- Scope: in:
  - `gmctl fit --reservation-ratio` (default 0.5);
  - the expected-fixes check;
  - the render of labels and of `GM_PROVIDER_KIND`;
  - the initial state file and price list delivered to the bastion
    (a config): `render.initial_fogbank_state`, its file and its
    config entry (W2 §2, §4; spec D699);
  - `localimpl` recording the provider's block;
  - the condition `only_with_provider_kind` (W2): the loader's brick
    check (`model.py`), `localimpl.node_secret_declarations`, and its
    line in the format's documentation beside `only_with_role`;
  - `postgres` 0.6.0's `fogbank_admin_password` declared with
    `only_with_provider_kind: managed-db`, still `handed_over: true`
    (master spec 7.2, spec D685), and its line in the brick's
    `docs/gm.md`; 0.6.0 is unreleased, so no version bump.

  Out: the live check and every action (chunk 5); the bastion's own
  declaration, its Access row and `~/.pgpass` (chunk 6).
- Files: `tools/gm/fit.py`, `tools/gm/render.py`,
  `tools/gm/localimpl.py`, `tools/gm/model.py` (the brick check),
  `tools/tests/test_fit.py`, `tools/tests/test_render.py`,
  `tools/tests/test_deploy.py`, `tools/tests/test_model.py`;
  `bricks/postgres/brick.yaml`, `docs/gm.md`;
  `.claude/skills/scenario-format/SKILL.md`,
  `templates/brick.yaml`.
- Spec sections:
  [master spec](master-spec.md#65-resources-and-the-capacity-check) 6.5,
  [6.11](master-spec.md#611-how-the-gm-sets-it-up-and-runs-it),
  [7.2](master-spec.md#72-the-managed-mode); item 2; capture W2
  [§1](fogbank-interfaces.md#1-labels-and-the-environment),
  [§2](fogbank-interfaces.md#2-the-implementations-provider-block),
  [§4](fogbank-interfaces.md#4-the-state-file),
  [§8](fogbank-interfaces.md#8-the-secret-condition-only_with_provider_kind).
- Atoms: none.
- Done when:
  - `fixture-fogbank` fits and renders, its stack file holding each
    server's type limits, ratio reservations and labels;
  - an expected type that doesn't fit is refused, naming the instance;
  - a scenario with no `managed-db` server generates, mounts and hands
    over no `fogbank_admin_password`: the expectations chunk 3 marked
    "until v1.1 chunk 4" or added for it in `test_fit.py` and
    `test_deploy.py` revert to their 0.5.1 form;
  - `fixture-fogbank` mounts it on its `managed-db` server, and
    `gmctl status` shows it handed over;
  - a brick naming an unknown kind in `only_with_provider_kind` is
    refused by the loader;
  - every existing fit and render test is green, and
    `test_brick_docs.py` passes.
- Verification: chunk checks.
- Split rule: 4a fit and render (`fit.py`, `render.py`, `localimpl.py`'s
  provider block, their tests); 4b the secret's condition (`model.py`,
  `localimpl.py`'s declarations, the `postgres` brick and its docs, the
  format's documentation, the reverted expectations).

### Chunk 5 — The provider

Status: merged (w2, 29d3c03)
Record: 278e324 (5a), 005130b (5b), merged 29d3c03. No spec or W2
deviation. Stack test passed (resize, unfit refusal, reboot, drift,
rollback via `wal_buffers` 1500MB on `std.m`, teardown with no unit
left); the web front stays on 8080 (the format fixes it), SSH on
22622. Clean restart of `archive` at `mem.l`: 12 s against 120 s.
For W2/spec notes: the usage file is set aside with the events file
at a restart; D700 followed over master spec 8.5's wording. Left: the
bastion's spool claimed live only from chunk 8; no GM reboot verb.
Wave: 2
Depends on: chunks 2, 4 (capture W2)
Architecture capture: W2 (above).
Docker: light (a throwaway `v11test-` game for its stack test)

- Goal: `gmctl provider` runs a game's servers as master spec 6 says,
  on a request machinery built generically with the provider as its
  one kind (master spec 8.5).
- Scope: in:
  - `tools/gm/requests.py`, kind-agnostic: a request carrying its
    kind; a kind registered with its spool directory, state file and
    handlers; the claim protocol through exec (claim into
    `processing/`, apply, remove; a file of another kind refused and
    recorded); the claim-and-state library (claim, append an event,
    write the state file back);
  - the provider registered as the first kind, `fogbank`, with its own
    loop and unit;
  - the loop (5 s; sampling from deployment, requests from the
    hand-over);
  - claiming `fogbank` requests from the bastion's spool through
    `requests.py`;
  - the vocabulary and policy checks, and the live fit;
  - resize (stop-first, health wait, rollback at the timeout) and
    reboot;
  - the events and usage files;
  - drift detection;
  - the state file written back, including `fogbank.bill`'s figures;
  - `gmctl provider run|status|apply|params|stop`: `apply` and `params`
    submit through the GM-side spool to the running loop, `params` as
    the GM-only verb whose handler is chunk 7's (W2 §6, §7; spec D700);
  - the action registry, `ACTIONS` and `HOOKS`, written whole with
    chunk 7's entries, which answer "not available" until it merges
    (W2 §7; spec D701);
  - the unit installed by `deploy`, removed by `teardown`, carried or
    restarted by `restart` and `clean-restart`;
  - `gmctl status`'s provider line.

  Out: the managed actions (chunk 7, through the registry); the
  bastion's write side (chunk 8); any second kind (v1.2's panel).
- Files:
  - `tools/gm/requests.py` (new), `tools/tests/test_requests.py` (new);
  - `tools/gm/provider.py` (new), `tools/gm/__init__.py`;
  - `tools/gm/deploy.py`, `tools/gm/teardown.py`, `tools/gm/restart.py`,
    `tools/gm/cleanrestart.py`, `tools/gm/state.py`;
  - `tools/tests/test_provider.py` (new), and the existing tests of the
    files changed;
  - `tools/tests/provider-stack-test.sh` (new).
- Spec sections: [master spec](master-spec.md#6-the-provider) 6
  (6.2, 6.5 to 6.11), [8.5](master-spec.md#85-the-request-spool);
  items 3, 6; capture W2
  [§1](fogbank-interfaces.md#1-labels-and-the-environment),
  [§2](fogbank-interfaces.md#2-the-implementations-provider-block),
  [§4](fogbank-interfaces.md#4-the-state-file),
  [§5](fogbank-interfaces.md#5-events-and-the-usage-file),
  [§6](fogbank-interfaces.md#6-requests-and-the-kinds-spools),
  [§7](fogbank-interfaces.md#7-the-action-registry).
- Atoms: none.
- Done when:
  - `test_requests.py` registers a second, test-only kind beside
    `fogbank`, and claims its requests and writes its state with no
    change to `requests.py`; a file of the wrong kind is refused;
  - nothing in `requests.py` names Fogbank, its verbs or its paths;
  - unit tests against a recorded Docker cover every action, refusal
    and rollback, the spool's claim, and the events;
  - the stack test on a throwaway game resizes a server, refuses an
    unfit resize with nothing changed, reboots, rolls back a resize
    that fails its healthcheck, and records the clean-restart time (a
    measurement);
  - a restart reverts the types;
  - teardown leaves no unit.
- Verification: chunk checks; the stack test.
- Split rule: 5a `requests.py`, the loop, the checks, resize and
  reboot, the events, the spool's claim (`requests.py`, `provider.py`,
  `__init__.py`, their tests); 5b
  sampling, drift, the state file, the unit's life across deploy,
  teardown, restart and clean-restart, and status.

### Chunk 6 — `bastion` 0.9.0: the console and the CLI's read side

Status: merged (w2, dcf603c)
Record: b428095 (6a), 52b0b2f (6b), merged dcf603c. No spec or W2
deviation. The split moved: 6a holds the whole brick (renderer, CLI,
pgBadger, tested together), 6b the re-pins (5 scenarios, 32
fixtures, the two bastion faults' `applies_to`). Stack test 186
checks; 0.9.0 without Fogbank inputs byte-identical to 0.8.0. The
Events page and `fogbank events` list status events too (spec 8.2
says requests and outcomes: for spec-writer). `report_tools:
[pgbadger]` not added to the bastion's `brick.yaml`.
Wave: 2
Depends on: chunk 4 (capture W2), G4
Architecture capture: W2 (above).
Docker: heavy

- Goal: the bastion renders the console from the state file and
  answers the CLI's read verbs. pgBadger is on the bastion.
- Scope: in:
  - an s6 service rendering `/run/fogbank/state.json` into
    `/console/` (Servers, a server, Types and prices, Events, Budget);
  - the initial state's config (W2 §2) copied into
    `/run/fogbank/state.json` at each start, before the renderer;
  - the home page's Sites entry when the state file exists;
  - `/docs/fogbank`;
  - the `fogbank` CLI's read verbs (`servers`, `show`, `types`,
    `events`, `budget`, `params`, `logs` without `--download`);
  - pgBadger installed;
  - the master user's password (master spec 7.2, spec D685, D688): the
    bastion declares `fogbank_admin_password` as the `postgres` brick
    does (`only_with_provider_kind: managed-db`, `handed_over: true`);
    when it is mounted, the home's Access section gains a row for the
    managed databases (role `admin`, its password) and `~/.pgpass` an
    `admin` line beside `dba`'s, one per `managed-db` server read from
    the initial state (W2 §8);
  - the re-pins to 0.9.0.

  Out: forms, write verbs, the spool and its wrapper (chunk 8).
- Files:
  - `bricks/bastion/brick.yaml`, `Dockerfile`;
  - `rootfs/usr/local/sbin/gm-entrypoint`;
  - `rootfs/usr/local/lib/gm/pages.sh`,
    `rootfs/usr/local/lib/gm/render-console` (new);
  - `rootfs/etc/s6-overlay/s6-rc.d/console/` (new);
  - `rootfs/usr/local/bin/fogbank` (new);
  - `docs/player.md`, `docs/gm.md`;
  - `tests/run-stack-test.sh`, `tests/stack.test.yml`;
  - `scenarios/*/scenario.yaml` and `tools/tests/fixtures/*/scenario.yaml`
    (the pins).
- Spec sections:
  [master spec](master-spec.md#81-where-the-console-sits) 8.1,
  [8.2](master-spec.md#82-pages), [8.4](master-spec.md#84-the-fogbank-cli),
  [9.4](master-spec.md#94-the-budget-page), [7.6](master-spec.md#76-logs),
  [7.2](master-spec.md#72-the-managed-mode);
  items 6, 7, 11; capture W2
  [§2](fogbank-interfaces.md#2-the-implementations-provider-block),
  [§4](fogbank-interfaces.md#4-the-state-file),
  [§5](fogbank-interfaces.md#5-events-and-the-usage-file),
  [§8](fogbank-interfaces.md#8-the-secret-condition-only_with_provider_kind).
- Atoms: none.
- Done when:
  - the stack test renders every page from a fixture state file;
  - every read verb prints its page;
  - with the secret mounted (a fixture value), the Access section shows
    `admin`'s password and `~/.pgpass` holds its `admin` line, `player`
    only;
  - a bastion with no state file and no master user's secret serves its
    home page and `~/.pgpass` exactly as 0.8.0 did;
  - pgBadger runs on a fixture log;
  - every scenario and fixture loads at 0.9.0.
- Verification: chunk checks; G4's post-change check at wave 2's gate.
- Split rule: 6a the renderer, the pages, the home and the docs; 6b
  the CLI's read verbs, pgBadger and the re-pins.

### Chunk 7 — The managed actions

Status: in progress
Wave: 3
Depends on: chunks 3, 5
Architecture capture: none (the registry and the request kinds are
W2's).
Docker: light (a `postgres` 0.6.0 throwaway; one fake-aged `v11test-`
game with a managed server, under 30 minutes)

- Goal: the provider applies a managed server's parameter set, enables
  an allowlisted extension, and lists and downloads its logs;
  `load-data` gives `admin` the application databases.
- Scope: in:
  - the actions as verbs of the `fogbank` kind, implemented as the
    `managed.py` functions that chunk 5's `ACTIONS` and `HOOKS` name,
    with their signatures (W2 §7; spec D701): `set_param`,
    `enable_extension`, `download_log`, `set_params`, `initialize`,
    `server_state`, `before_resize`; `requests.py` and `provider.py`
    are used as chunk 5 left them, never changed;
  - validating a set (the modifiable list, the envelopes, the formulas,
    shared memory within the type);
  - writing the include and reloading;
  - "pending reboot" read from `pg_settings`;
  - the `pending` settings planted at T0;
  - recomputing formulas at a resize;
  - enable extension, from the allowlist without `pg_cron` (spec D689);
  - `model.py`'s managed lists brought to 7.4 and 7.5 (spec D689,
    D690), which the loader and the provider both read: `pg_cron` out
    of `EXTENSION_ALLOWLIST` and `PRELOAD_LIBRARIES`, `"cron."` out of
    `EXTENSION_SETTINGS`, `"cron.enable_superuser_jobs"` added to
    `NEVER_MODIFIABLE` (`STATIC_SETTINGS` may keep its `cron.*` names);
  - log list and download into `~/fogbank-logs/<server>/` on the
    bastion;
  - `load-data`'s step on a `managed-db` server (master spec 7.2; spec
    D691, D692): before the node's first data file, `admin` and
    `fogbank_admin` checked present, else a stop naming the node; after
    its data files, each database of `data.databases` `OWNER TO admin`,
    and every role the files create granted to `admin` `WITH ADMIN
    OPTION, INHERIT FALSE, SET FALSE`, as `postgres`;
  - the fill on a `managed-db` server (master spec 6.9; spec D694):
    its `ALTER SYSTEM` settings written instead as GM-marked lines of
    the include through `managed.py`'s writer, then a reload; its
    restore (the existing root-`script` form) removes them and
    reloads; the writer keeps them through a parameter-set rewrite and
    never shows them as part of the set.
- Files: `tools/gm/managed.py` (new), `tools/tests/test_managed.py`
  (new); `tools/gm/model.py` (the lists), `tools/tests/test_model.py`;
  `tools/gm/inject.py` (`load-data`'s step), `tools/tests/test_inject.py`;
  `tools/gm/fill.py` (the managed branch), `tools/tests/test_fill.py`.
- Spec sections:
  [master spec](master-spec.md#72-the-managed-mode) 7.2,
  [7.4](master-spec.md#74-the-parameter-set),
  [7.5](master-spec.md#75-extensions), [7.6](master-spec.md#76-logs),
  [6.9](master-spec.md#69-drift-restarts-fake-aging),
  [8.2](master-spec.md#82-pages);
  items 4, 5; capture W2
  [§4](fogbank-interfaces.md#4-the-state-file),
  [§7](fogbank-interfaces.md#7-the-action-registry).
- Atoms: none.
- Done when:
  - on a throwaway managed server, a dynamic change applies;
  - a static change shows pending reboot, until a reboot applies it;
  - a setting off the list and a value out of its envelope are refused,
    with nothing written;
  - `cron.enable_superuser_jobs` and any `cron.*` setting are refused
    as not modifiable, by the loader and by the provider;
  - a downsize whose shared memory won't fit is refused;
  - an extension is enabled; `pg_cron` is refused, as an extension and
    as a preload, by the loader and by the provider;
  - a log file lands on the bastion owned by `player`;
  - after `load-data` on a throwaway managed server, `admin` owns each
    database of the node's `data.databases`, can `GRANT <a data role>
    TO admin` and `SET ROLE` to it, and a managed node lacking `admin`
    stops `load-data` with the node named;
  - a scenario without a managed server loads its data exactly as
    before (`test_inject.py`);
  - the fake-aged deploy of a game with a managed server passes its
    fill and clean-restart, sending no `ALTER SYSTEM` to it, and after
    the hand-over its include holds no GM-marked line;
  - a game without a managed server fills exactly as before
    (`test_fill.py`);
  - `set_params` with one setting appends the same status events and
    outcome, its message included, as `set_param` for that setting and
    value (W2 §7; spec D712);
  - `requests.py` and `provider.py` are unchanged by the chunk, and
    `test_requests.py` still passes.
- Verification: chunk checks.
- Split rule: 7a the parameter set, extensions and the lists
  (`managed.py`, `model.py`, their tests); 7b the logs, `load-data`'s
  step and the fill's managed branch (`managed.py`'s log actions,
  `inject.py`, `fill.py`, their tests).

### Chunk 8 — The request path: write verbs, forms, the spool

Status: in progress
Wave: 3
Depends on: chunks 5, 6, G4
Architecture capture: none (the request's shape and the kinds' spool
layout are W2's, used by chunk 5's claim).
Docker: heavy

- Goal: players submit requests from the CLI and the console's forms,
  through one wrapper into the spool, and see their outcome. The
  bastion's side of the request machinery is built generically, with
  one kind (master spec 8.5).
- Scope: in:
  - `gm-fogbank-request`: the `fogbank` kind's wrapper, writing
    requests that carry `kind: fogbank`;
  - `sudo` on the bastion (new, spec D684): the sudoers file holds only
    `NOPASSWD` lines for the wrappers, for `player` and for
    `www-data`, by absolute path; `player` is never in the `sudo`
    group (its password is empty since 0.8.0, and Debian's PAM
    `nullok` accepts it);
  - the root-owned spool in the kinds' layout,
    `/var/spool/fogbank/requests/` with `processing/` beside it, on the
    `run` volume: `/var/spool/fogbank` a link to `/run/spool/fogbank`,
    its directories made at each start (W2 §6.2; spec D702);
  - the form handler kind-agnostic: a form names its kind, the
    handler maps each kind to its wrapper and refuses any other, with
    `fogbank` the one kind mapped;
  - the write verbs (`resize`, `reboot`, `set-param`,
    `enable-extension`, `logs --download`), each waiting up to 60 s for
    its event;
  - the wrapper's verbs are the players' (`resize`, `reboot`,
    `set-param`, `enable-extension`, `download-log`); any other,
    `params` included, is malformed, with the provider's text `<verb>
    is not a verb of fogbank` (W2 §5.1; spec D707);
  - the forms and their handler, a CGI script under `fcgiwrap` behind
    nginx, **running as `www-data`, never root** (spec D683), which
    submits through `gm-fogbank-request` by sudo, as the CLI's write
    verbs do, and never writes the spool itself;
  - `fcgiwrap`'s conditions (G4): a unix socket, mode 0660,
    `root:www-data`, in a directory `player` cannot reach, never TCP;
    nginx sets a fixed `SCRIPT_FILENAME`; `spawn-fcgi` installed with
    it, and `systemd-standalone-sysusers` named in the install, so that
    neither `systemd` nor `libsystemd-shared` is installed and the image
    build's assert that `systemd` is not pulled in holds (spec D713; if
    sshd or the stack test breaks under it, the chunk stops and
    reports);
  - the build's floors (G4, spec D713), asserted with `dpkg
    --compare-versions`, no exact pins: `SUDO_FLOOR`
    1.9.16p2-3+deb13u5 (required), `LIBFCGI_FLOOR` 2.4.5-0.1
    (recommended); `visudo -c` at build;
  - "submitted" shown until the event arrives;
  - the players' form of a GM request (spec D712): `Provider.build_state`
    writes a `gm` request's events into the state file as a `console`
    request's, a `params` of one setting as `set-param` (W2 §5.1); the
    events file keeps `gm`.
- Files:
  - `tools/gm/provider.py` (`build_state` only),
    `tools/tests/test_provider.py`;
  - `bricks/bastion/Dockerfile`;
  - `bricks/bastion/brick.yaml` (`sudo_wrappers`, the capability
    comments, to name sudo), `bricks/bastion/docs/gm.md` (its "no
    `sudo` and no wrappers" line, and the "No `sudo`" of the packages
    and of what still holds);
  - `rootfs/usr/local/sbin/gm-fogbank-request` (new),
    `rootfs/etc/sudoers.d/gm-player` (new on the bastion);
  - `rootfs/usr/local/bin/fogbank`;
  - `rootfs/usr/local/lib/gm/fogbank-form` (new);
  - `rootfs/etc/s6-overlay/s6-rc.d/fcgiwrap/` (new);
  - `rootfs/usr/local/sbin/gm-entrypoint` (the nginx location);
  - `docs/player.md`;
  - `tests/run-stack-test.sh`.

  `bastion` stays 0.9.0, unreleased.
- Spec sections: [master spec](master-spec.md#83-forms) 8.3,
  [8.2](master-spec.md#82-pages),
  [8.4](master-spec.md#84-the-fogbank-cli),
  [8.5](master-spec.md#85-the-request-spool),
  [11](master-spec.md#11-bricks-tools-and-skills-that-change); access
  model 4 to 8; item 6; capture W2
  [§4](fogbank-interfaces.md#4-the-state-file),
  [§5](fogbank-interfaces.md#5-events-and-the-usage-file),
  [§6](fogbank-interfaces.md#6-requests-and-the-kinds-spools).
- Atoms: none.
- Done when:
  - the wrapper refuses a malformed request before the spool;
  - a well-formed one lands as one file, its kind `fogbank`;
  - a form posts the same file;
  - a form naming an unknown kind is refused before any wrapper runs;
  - no other path writes the spool (the stack test checks the
    permissions);
  - the form handler runs as `www-data`: no `fcgiwrap` or CGI process
    runs as root, the socket is 0660 `root:www-data` and unreachable to
    `player`, and no TCP port listens for it;
  - the image holds `spawn-fcgi` and no `systemd` (the build's
    assert);
  - `sudo -n -l` as `player` lists only the wrapper, `player` is not
    in the `sudo` group, and `sudo` as `player` refuses any other
    command (the stack test);
  - against a running provider, a CLI resize prints its outcome;
  - `test_provider.py`: from an events file holding a `gm` `resize` and
    a `gm` `params` of one setting beside a `console` `resize` and
    `set-param`, the built state's events for each pair differ only in
    `seq`, `at` and `request`, and the state's JSON holds no `gm`; the
    events file is unchanged;
  - the stack test: a `gmctl provider apply` before the hand-over shows
    in `/run/fogbank/state.json`, `fogbank events` and the Events page
    as a `console` resize, rendered as a console resize is, with no
    `gm` in any of them.
- Verification: chunk checks; G4's post-change check at wave 3's gate.
- Split rule: none expected (the files are small; one stack test).

### Chunk 9 — The five faults

Status: merged (w3, baee239)
Record: cd6a85f (9a), 9f35bd2 (9b), merged baee239. No spec deviation.
Outside the Files line, under `tools/tests/`: the fixture directory
`fixtures/fogbank-export/` and the live test `provider-faults-test.sh`.
`capacity-undersized-server` fixes `tail_covers: ["02:00"]` (driver's
ruling). Swap doubles a server's effective memory: the fault's `gm.md`
says so; ruled by spec D718 (no swap), built by chunk 12.
Wave: 3
Depends on: chunks 1, 3, 5
Architecture capture: W3
([fogbank-interfaces.md](fogbank-interfaces.md#10-a-provider-faults-sealed-check-capture-w3)
§10): the figures `gmctl check` hands a provider fault's check;
`sealed_check.on`; the capacity and oversized verdicts; the capacity
signature.
Docker: light

- Goal: the capacity and cost faults exist and their checks judge what
  master spec 10.5 says.
- Scope: in:
  - `gmctl check`'s figures for a provider fault's check (W3 §10.1 to
    §10.3) and `sealed_check.on` (§10.6): the loader, `checks.py`, and
    the `scenario-format` skill's lines;
  - `capacity-undersized-server` (`tail-only`, with `tail_covers` the
    job's time; W3 §10.4, §10.7);
  - `cost-idle-server`;
  - `cost-oversized-server` (W3 §10.5);
  - `cost-storage-over-allocated`;
  - `managed-pending-reboot`.

  Each fault has its `fault.yaml`, `checks/fixed.sh`, `checks/probe.md`,
  `gm.md`, `aging.fake` and history signature.

  The checks read the current `provider-events.yaml` and
  `provider-usage.yaml` only, through `gmctl check`'s figures: a game
  restart sets both aside, and the new game's use starts from its
  `use_since` (W2 §5.2; spec D704).
- Files:
  - `tools/gm/checks.py`, `tools/tests/test_checks.py`;
  - `tools/gm/model.py` (`sealed_check.on`), `tools/tests/test_model.py`;
  - `.claude/skills/scenario-format/SKILL.md`,
    `.claude/skills/scenario-format/templates/fault.yaml`;
  - `faults/capacity-undersized-server/`, `faults/cost-idle-server/`,
    `faults/cost-oversized-server/`, `faults/cost-storage-over-allocated/`,
    `faults/managed-pending-reboot/` (all new);
  - `tools/tests/test_fake_aging_faults.py`.
- Spec sections: [master spec](master-spec.md#105-the-five-new-faults)
  10.5, [10.3](master-spec.md#103-a-fault-planted-by-the-provider),
  [9.5](master-spec.md#95-how-evaluation-judges-capacity-and-cost-findings);
  item 9; capture W2
  [§5](fogbank-interfaces.md#5-events-and-the-usage-file); capture W3
  [§10](fogbank-interfaces.md#10-a-provider-faults-sealed-check-capture-w3).
- Atoms: none.
- Done when:
  - `gmctl check` hands a provider instance §10.2's figures, counts the
    hours as §10.2 says, raises a capacity check's `CHECK_SINCE` to the
    type's change, runs a check with `sealed_check.on` on the node its
    parameter names, and refuses one whose node the game lacks (unit
    tests, the files and the label faked);
  - the loader refuses a `sealed_check.on` as it refuses a script's
    `on` (unit tests);
  - each fault loads in `fixture-fogbank`; the capacity fault in a copy
    of it with a `scheduler` 0.4.0 server whose job outgrows `std.s`,
    the fixture itself unchanged;
  - each check reads `present` planted and `fixed` after its
    resolution, on a throwaway game; `cost-oversized-server`'s reads
    too soon after the downsize until a game hour at the new type has
    closed;
  - the two report-only checks read `present` throughout.
- Verification: chunk checks.
- Split rule: split, as the brief passes five source files, each half
  its own commit:
  - 9a: W3 §10.1 to §10.3 and §10.6 (`checks.py`, `model.py`, their
    tests, the `scenario-format` lines), with the three faults the WIP
    `9bd1ef6b` built (`managed-pending-reboot`, `cost-idle-server`,
    `cost-storage-over-allocated`), rechecked live on the new
    `checks.py`;
  - 9b: `capacity-undersized-server` and `cost-oversized-server` on it
    (W3 §10.4, §10.5, §10.7), and their lines of
    `test_fake_aging_faults.py`.

### Chunk 10 — The GM's skills and the game assistant

Status: merged (w4, 3942e7e)
Record: 10a `212eb72`, 10b `4f89b52`, merge `3942e7e`. Choices within
the spec: a server's network-overview sizing line names kind, type,
vCPU, memory and storage in place of the reserved figures (the ratio is
the playground's); the assistant also denies `gm-fogbank-request`.
OpenCode's rules checked by `debug agent` and a matching model, not a
live session. Reported in wave 4's log.
Wave: 4
Depends on: chunks 1, 5, 8
Architecture capture: W4, recorded
([fogbank-interfaces.md](fogbank-interfaces.md#12-the-scenario-documents-fogbank-cloud-section-capture-w4)
§12; spec D729): the scenario document's "Fogbank Cloud" section, which
chunk 11 generates.
Docker: none

- Goal: the GM sets up, hands over and evaluates a game with servers;
  the assistant reads the CLI.
- Scope: in:
  - `game-master-setup` (the ratio, the provider's unit, the hand-over
    naming the console and the master user; planting with `gmctl
    provider apply` and `params`, one setting a `params`, spec D712;
    the request limits, `fit --request-limits on|off`, default `off`,
    and when to turn them on: a bastion reachable beyond a trusted
    network, a VPS-hosted game above all; master spec 8.7, interfaces
    §13.1, spec D727);
  - `game-master-evaluation` (the events file, `expected_types`,
    `saving`, master spec 9.5; a provider check's too soon, capture W3
    §10.4, §10.5);
  - `scenario-document`'s template and skill, as capture W4 says: the
    Fogbank Cloud section, a server's resources line, section 4's
    servers, section 6's expected types, saving and `sealed_check.on`,
    and the `python3` snippet that prices it (W4 §12.4);
  - `network-overview` (a server's kind and type in its sizing line);
  - `gmctl.md` (with the deployment's servers started at zero replicas
    and their swap set to 0, master spec 6.9; spec D718; `fit`'s
    `--request-limits` and the provider block's `request_limits`,
    interfaces §13.1);
  - the assistant's read verbs, in both dialects.
- Files:
  - `.claude/skills/game-master-setup/SKILL.md`, `gmctl.md`;
  - `.claude/skills/game-master-evaluation/SKILL.md`;
  - `.claude/skills/scenario-document/SKILL.md`, `template.md`;
  - `.claude/skills/network-overview/SKILL.md`;
  - `.claude/agents/game-assistant.md`,
    `.opencode/agents/game-assistant.md`,
    `.claude/game-assistant.settings.json`;
  - `tools/tests/test_game_assistant.py`.
- Spec sections:
  [master spec](master-spec.md#11-bricks-tools-and-skills-that-change) 11,
  [6.9](master-spec.md#69-drift-restarts-fake-aging),
  [8.6](master-spec.md#86-the-game-assistant),
  [9.5](master-spec.md#95-how-evaluation-judges-capacity-and-cost-findings),
  [8.2](master-spec.md#82-pages),
  [8.7](master-spec.md#87-request-limits-a-game-option);
  access model 5; item 8; capture W4
  [§12](fogbank-interfaces.md#12-the-scenario-documents-fogbank-cloud-section-capture-w4);
  interfaces [§13](fogbank-interfaces.md#13-the-request-limits-option).
- Atoms: none.
- Done when:
  - both assistant definitions load in their tools, allow the read
    verbs and deny the write verbs;
  - the skills name every new step, the request limits' flag included;
  - every line W4 adds to the template sits in a block a scenario
    without `provider:` drops, so its document is unchanged (checked by
    reading);
  - W4's snippet, run on the example's draft, prints 1 014.00 € a
    month, "over" by 164.00 €, 1 000.11 € for a 30-day period and
    393.00 € after the expected changes;
  - `publish-main`'s spoiler check passes on the files it carries.
- Verification: chunk checks (the agent-definition load check).
- Split rule: 10a the GM's skills; 10b the assistant's two definitions
  and its settings.

### Chunk 11 — The example scenario, `skerrow-ferries-cloud`

Status: merged (w4, 6d3bd2b)
Record: 11a `da3e1a2`, 11b `a8772dc`, merge `6d3bd2b`. Differs from
master spec 12: the settlement script holds the season's payments (to
check a night's captures for duplicates), not a night's; `bookings`'
`shared_buffers` `{memory}/8` (`{memory}/4` exceeds the brick's
envelope at `mem.l`); `bookings` about 0.27 GB, not 1.5 GB; `f4`'s
`target` dropped. Not made: the measured figures
(`service-times.yaml`, `wal-rate.yaml`), which G5's fake deploy needs.
Reported in wave 4's log, sent to spec-writer.
Wave: 4
Depends on: chunks 1, 3, 6, 7, 8, 9, 10 (capture W4), 12
Architecture capture: W4 (above).
Docker: light (fit and render only; the deploy is G5's)

- Goal: the example is complete and loadable, and from this chunk's
  merge `test_repo_scenarios_load` loads it.
- Scope: in:
  - `git mv specs/versions/v1.1/skerrow-ferries-cloud scenarios/`;
  - the starter pack (`player/README.md`, `story.md`, `issues.md`,
    naming `settle-payments` as a job players may move);
  - `nodes/` (the two databases' configuration, `bookings`' seed
    `postgresql.conf` with the brick's logging block, `logging_collector
    = on`, so 7.6 has files (spec D720); `bookings`' parameter set with
    `shared_buffers = {memory}/8`, inside the brick's envelope at
    `mem.l` (spec D731); `booking-app`'s and
    `settlement`'s scheduler files, `settle-payments` scheduled at 02:00
    scenario time, the fault's `tail_covers` (spec D722), the settlement
    script holding the season's payments in memory to check the night's
    captures for duplicates: past 256 MiB, under 512 MiB, with no swap
    (spec D718, D730); `booking-app`'s jobs and the settlement's others
    within `std.s`);
  - the data files, `bookings` about 0.27 GB (spec D730);
  - `f1`'s parameters gain `runner: settlement` and `key`, the key of
    `settle-payments` in its `jobs.yaml` (capture W3 §10.4), and the
    instance `aging_minimum: 5h`; `f4` has no `target` (spec D730);
  - its README generated by the `scenario-document` skill, its Fogbank
    Cloud section as capture W4 says.

  It lists no domains, so it has no data register and no network
  overview, as the format requires (master spec 12). Its `gm/notes.md`
  "Missing items" is emptied.
- Files: `scenarios/skerrow-ferries-cloud/` (moved and completed);
  `specs/versions/v1.1/README.md` (the draft's row).
- Spec sections:
  [master spec](master-spec.md#12-the-example-scenario) 12,
  [6.3](master-spec.md#63-types), [7.6](master-spec.md#76-logs),
  [10.5](master-spec.md#105-the-five-new-faults); items 7, 10; capture W4
  [§12](fogbank-interfaces.md#12-the-scenario-documents-fogbank-cloud-section-capture-w4).
- Atoms: none.
- Done when:
  - `test_repo_scenarios_load` passes with it;
  - its README's Fogbank Cloud section reads 1 014.00 € a month,
    1 000.11 € for a 30-day period and 393.00 € after the expected
    changes;
  - `gmctl fit` and `render` succeed on armenelos's declaration;
  - the data files load into a throwaway `postgres` 0.6.0;
  - the settlement script is killed at 256 MiB and completes at 512 MiB
    on the data, with no swap (`memory.swap.max` 0, as chunk 12 runs a
    server), measured under the lock; `booking-app`'s jobs complete at
    `std.s` the same way;
  - `settle-payments` runs at 02:00 in the rendered schedule, and the
    rendered `bookings` seed has `logging_collector = on`.
- Verification: chunk checks; the deploy and the play are G5's.
- Split rule: 11a the move, the data files and the node files; 11b
  the starter pack, the script's measurement and the README.

### Chunk 12 — Servers with no swap

Status: merged (w3, a4e8006)
Record: 07a76ca, merged a4e8006. No spec deviation. Within D724's
mechanism: `docker.dial` keeps dial-stdio's input open until the engine
closes (a closed input gets 499), `Docker.run` gains `binary=`; a
reboot's `update --force` keeps `SwapBytes` (seen live). Outside the
Files line: the test doubles (`tools/tests/__init__.py`,
`test_inject.py`, `test_aging.py`).
Wave: 3 (inserted after chunk 9's merge, before the wave's gate; spec
D718)
Depends on: chunks 4, 5, 7, 9
Architecture capture: none (master spec 6.3 and 6.9 fix the
behaviour; [fogbank-interfaces.md](fogbank-interfaces.md#11-a-servers-swap)
§11 fixes the mechanism and the engine floor, spec D724).
Docker: light (one throwaway `v11test-` game, then
`provider-faults-test.sh` again, about 25 minutes, under the lock)

- Goal: a server's container has no swap, at deployment, after a
  resize and its rollback, and after a game restart, so a process is
  killed at its type's memory on any host (master spec 6.3; spec D718,
  D724).
  With it, two small notes of wave 3 (spec D719, D723).
- Scope: in:
  - `render.py`: every server (a node with `provider:`) at zero
    replicas in the stack file, since `docker stack deploy` refuses
    `memswap_limit`;
  - `docker.set_service_swap` (interfaces §11.2): the service's spec
    read and sent back with `SwapBytes` and its replicas set, through
    the Engine API's unversioned path over `docker system dial-stdio`
    via `Docker.run`, the answer parsed with `http.client` (chunked
    included), the spec read back and a `GmError` naming the engine
    when `SwapBytes` is not what was sent, because
    `docker service update` drops `--memory-swap`;
  - `provider.start_servers` (interfaces §11.2): `set_service_swap(…,
    0, replicas)` for each server, `replicas` being what render would
    otherwise have given it (0 for a held node, which keeps the swap
    when it is scaled later); called by `deploy.py` and `restart.py`
    right after their `stack_deploy` and before the health wait;
  - the engine floor (interfaces §11.3), API 1.52 (Docker Engine
    29.0): checked at the start of the deployment and of a game
    restart, for a game with servers only, on the manager (client and
    server) and on each server's host; below it, refused with §11.3's
    message, before anything changes;
  - `provider.update_args` unchanged: a CLI resize keeps the spec's
    `SwapBytes`, and its rollback restores the previous spec, swap
    included (interfaces §11.1);
  - nodes that are not servers keep Docker's default;
  - the hold (`deploy.py`'s `hold_actors`) on a `managed-db` node whose
    survey needs `pg_cron`'s launches or archiving turned off refuses
    with the fill's message (`fill.managed_settings_plan`'s), before
    sending anything to it (spec D719);
  - `capacity-undersized-server`'s `checks/fixed.sh` tests its runner
    (`check-runs` present) before any verdict (spec D723);
  - the capacity fault's `fault.yaml` precondition and `gm.md`
    placement brought to no swap: the job sized above the planted
    type's memory and under the smallest expected type's, once each,
    not twice;
  - the fixture `fogbank-export`'s job resized to fall between `std.s`
    and `std.m` with no swap (its 640 MiB would now die at `std.m`),
    and its comments and `provider-faults-test.sh`'s with it.

  `fill.py` is unchanged (interfaces §11.4): it reads the container's
  `HostConfig.MemorySwap`, which equals `Memory` when the service's
  swap is 0, whichever call set it, and restores that.
- Files:
  - `tools/gm/docker.py` (`set_service_swap`, the floor's version
    read), `tools/tests/test_docker.py` (new: the exchange over a
    stubbed `Docker.run`, a chunked answer, an error answer, a
    read-back without `SwapBytes`);
  - `tools/gm/render.py`, `tools/tests/test_render.py`;
  - `tools/gm/provider.py` (`start_servers`, the floor's check),
    `tools/tests/test_provider.py`;
  - `tools/gm/deploy.py` (the floor, the call, the hold's refusal),
    `tools/tests/test_deploy.py`;
  - `tools/gm/restart.py` (the floor, the call),
    `tools/tests/test_restart.py`;
  - `faults/capacity-undersized-server/checks/fixed.sh`, `fault.yaml`,
    `gm.md`; `tools/tests/test_checks.py` or
    `tools/tests/test_fake_aging_faults.py`, where the fault's tests
    are;
  - `tools/tests/fixtures/fogbank-export/`,
    `tools/tests/provider-faults-test.sh`;
    `tools/tests/provider-stack-test.sh`'s header comment (its failed
    resize no longer counts Docker's default swap; the test itself is
    not rerun).
- Spec sections: [master spec](master-spec.md#63-types) 6.3,
  [6.8](master-spec.md#68-what-a-resize-does),
  [6.9](master-spec.md#69-drift-restarts-fake-aging),
  [10.5](master-spec.md#105-the-five-new-faults); capture W3
  [§10.4](fogbank-interfaces.md#104-the-capacity-check-capacity-undersized-server);
  interfaces [§11](fogbank-interfaces.md#11-a-servers-swap).
- Atoms: none.
- Done when:
  - on a throwaway game, every server's container reads
    `memory.swap.max` 0, and its `HostConfig.MemorySwap` equals its
    `Memory`, after the deployment, after a resize and after its
    rollback, after a reboot, and after a game restart; its service
    keeps the stack's namespace label; a node that is not a server
    reads its memory, Docker's default;
  - the floor refuses a game with servers when the manager's client or
    server, or a server's host, answers an API version below 1.52, with
    the host named, before anything is deployed or replaced, and a game
    without servers is not checked (unit tests, the versions stubbed);
  - `set_service_swap` raises a `GmError` naming the engine when the
    read-back has no `SwapBytes` 0, and sends the update on the
    unversioned path with the inspected `Version.Index` (unit tests);
  - the health wait and the hold run as before on a game with servers;
    a held server keeps swap 0 when it is scaled up;
  - a game without servers renders and deploys exactly as before
    (`test_render.py`, `test_deploy.py`);
  - the hold on a `managed-db` node archiving or loading `pg_cron`
    refuses with the node named and sends no SQL (unit test);
  - `fixed.sh` with no `check-runs` on its node exits 2 at the planted
    type (unit test);
  - `provider-faults-test.sh` passes again: the fixture's job killed at
    `std.s`, completed at `std.m`, both with no swap.
- Verification: chunk checks.
- Split rule: none expected (small changes in six source files, one
  live test). If it grows, 12a the swap (docker, render, provider,
  deploy, restart, the fixture, the live test), 12b the hold's refusal
  and the capacity fault's files.

### Chunk 13 — The request limits, a game option

Status: merged (w4, df7dd0c)
Record: 13a `a168bc9`, 13b `188f28b`, merge `df7dd0c`. Outside the
Files line: `tools/gm/restart.py` (a restart keeps the option, master
spec 8.7). Within §13.2: nginx passes `HTTP_HOST`, `HTTP_ORIGIN`,
`HTTP_SEC_FETCH_SITE` to `/console/request` only when on; the 429 page
at `/run/web-front/www/too-many-requests.html`, served internally at
`/console/too-many-requests.html`; `GM_REQUEST_LIMITS=on` without a
Fogbank state stops the start. Reported in wave 4's log.
Wave: 4 (inserted, run first, before chunk 10; spec D728)
Depends on: chunks 5, 6, 8 (merged)
Architecture capture: none (master spec 8.7 fixes the behaviour,
[fogbank-interfaces.md](fogbank-interfaces.md#13-the-request-limits-option)
§13 the names; spec D727).
Docker: 13a none; 13b heavy (the bastion's image build and its stack
test, under the lock)

- Goal: the GM can turn on, at `fit`, the four request limits of master
  spec 8.7 for a game at risk; with them off, a game plays exactly as
  before.
- Scope: in:
  - `gmctl fit --request-limits on|off` (default `off`), its refusal on
    a scenario without servers, and `request_limits` in the provider
    block, a missing key read as `false` (§13.1);
  - `render`'s `GM_REQUEST_LIMITS=on` on the bastion alone (§13.1);
  - the provider's per-server limit in `route`: players' origins,
    turn-taking verbs only, at 3 waiting, the outcome `refused` with
    §13.1's text (§13.1);
  - on the bastion (§13.2): the entrypoint's flag file and nginx's
    `limit_req` on `POST` only, with the 429 page; the wrapper's pending
    limit under `flock`, exit 3; the CLI's exit 2 on it; the form
    handler's origin check (403) and its 429 on the wrapper's exit 3;
  - `/docs/fogbank`'s one line that a busy console may ask to wait;
    `docs/gm.md`'s option.

  `bastion` stays 0.9.0, unreleased. Out: the GM's skills (chunk 10
  names the flag).
- Files:
  - 13a: `tools/gm/__init__.py` (the flag), `tools/gm/fit.py`,
    `tools/gm/localimpl.py` (the provider block, its reader),
    `tools/gm/render.py`, `tools/gm/provider.py`;
    `tools/tests/test_fit.py`, `tools/tests/test_render.py`,
    `tools/tests/test_provider.py`;
  - 13b: under `bricks/bastion/`: `rootfs/usr/local/sbin/gm-entrypoint`,
    `rootfs/usr/local/sbin/gm-fogbank-request`,
    `rootfs/usr/local/lib/gm/fogbank-form`,
    `rootfs/usr/local/bin/fogbank`; `docs/fogbank.md`, `docs/gm.md`;
    `tests/run-stack-test.sh`, `tests/stack.test.yml`.
- Spec sections:
  [master spec](master-spec.md#87-request-limits-a-game-option) 8.7,
  [8.3](master-spec.md#83-forms), [8.4](master-spec.md#84-the-fogbank-cli),
  [8.5](master-spec.md#85-the-request-spool),
  [6.11](master-spec.md#611-how-the-gm-sets-it-up-and-runs-it); access
  model 7; items 6, 11, 13; capture W2
  [§6](fogbank-interfaces.md#6-requests-and-the-kinds-spools);
  interfaces [§13](fogbank-interfaces.md#13-the-request-limits-option).
- Atoms: none.
- Done when:
  - unit tests: `fit` records `request_limits` both ways and refuses
    `on` without servers; `render` puts `GM_REQUEST_LIMITS=on` on the
    bastion alone, and nothing when off; the provider refuses a fourth
    waiting change from `cli` or `console` with the busy text, never a
    `gm` request or a `download-log`, and refuses none when off;
  - the bastion's stack test, off: 17 pending requests are written, a
    form with a foreign `Origin` posts, and no `POST` gets 429;
  - the stack test, on: the 17th pending request is refused with exit
    3 and nothing written, the CLI exits 2 with the text, the form
    answers 429 with it; a form with a foreign `Origin`, or a
    `Sec-Fetch-Site: cross-site`, gets 403 before any wrapper runs; a
    burst of `POST`s past 12 a minute plus 6 gets nginx's 429 page,
    while the request's page (`GET`) does not;
  - a game without servers renders and fits as before
    (`test_render.py`, `test_fit.py`).
- Verification: chunk checks.
- Split rule: split, as the brief passes five source files, each half
  its own commit: 13a the GM side (§13.1), 13b the bastion (§13.2).

## Release gate

**Folded into the joint release test of v1.1 and v1.2** (spec D823,
D825; approved, D832, D833): it runs in
[v1.2's plan's release gate](../v1.2/build-plan.md#release-gate), on
`v1.2-rg`, with one `publish-main` for both. Its "From the earlier
release gates" table says which of the items below it keeps and which
it replaces; item 3's play becomes its game A. The list stays as
written, for that table.

Against master spec
[14](master-spec.md#14-definition-of-done) and
[15](master-spec.md#15-the-release-gate), on `dev`, after wave 4's
gate (G5), each test under 30 minutes, Docker under the lock:

1. Items 1 to 11 and 13 on the merged code.
2. The full unit suite, the bricks' stack tests, the provider's stack
   test, and the regression smoke on `bookshop-new-server`.
3. One short play of `skerrow-ferries-cloud` (fake-aged), its
   evaluation by the GM agent included. G5's play stands if nothing
   merged since touches the provider, the bricks or the example.
4. Release notes on [v1.1's page](README.md#release-notes) (item 12).
5. `publish-main` from the release commit; its push only on the
   owner's word.
