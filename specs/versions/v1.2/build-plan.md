# v1.2 — Build plan

Status: v19 (2026-12-05): the owner's answers after wave 4's merge
(spec D832–D836): the release gate approved with its defaults, no
longer a draft (O370 closed); one release tagged `v1.1` and `v1.2`, a
failing half holding both (O371 closed); the cutover delays kept
(O372 closed); step 1's rebuild named as the OpenSSL fix and proved by
its post-change check, a pass criterion; PostgreSQL 13's end-of-life
risk accepted (master spec 10), recorded in `.tech` at step 1.
v18 (2026-12-05): at wave 4's gate, item 10's assistant check
reworded to v0.7's trust line (spec D831): the assistant takes a node's
version from the handouts or the players, never from the node (G5, the
release gate's player agent, chunk 13). G5's play met it.
v17 (2026-12-05): wave 4's chunks as built (spec
D826–D830): the `cutover` template's delays bound the outage at Stop's
delay only ([panel-interfaces.md](panel-interfaces.md) §3.5; O372
open, nothing to rebuild); master spec 8.1's monitoring judged in the
report without a monitoring node, a standby's `max_*` settings a
teaching point; 8.3's release folder only with a cutover; §18 as chunk
18 built it; chunk 14's two fault assessments kept. Wave 4's gate
fixes need no plan change.
v16 (2026-12-04): the owner's rulings of the day (spec
D820–D825): chunk 18, the players' standby build, inserted in wave 4
before chunk 14, its peek recorded in
[panel-interfaces.md](panel-interfaces.md) §18, G8 cleared, wave 4 run
13, 15, 16, 18, 14; G7 closed, the spoiler words staying; master spec
5.6's engine on the overview's Applications line; the release gate a
DRAFT for the owner, one release test for v1.1 and v1.2 with G2 folded
in (O370, O371 open).
v15 (2026-12-04): wave 4's preflight, capture W4 recorded in
[panel-interfaces.md](panel-interfaces.md) §17 (spec D815–D819; O369
open, G8): chunk 13b also brings the GM agent to v1.2 (`control-panel`
among its helpers, 6.10's wording), the assistant's live check moved to
G5; G5's plays have a player agent in the players' seat; `postgres`'
`LIBSSL_FLOOR` raised at wave 4's gate; wave 4 runs 13, 15, 16, then
14, which waits for G8; chunks 15 and 16 bounded by waves 2 and 3's
findings.
v14 (2026-12-04): the 13 smoke's autovacuum tell (spec D814):
a second fix at wave 3's gate, by a coding-executor on the wave
branch: `tells.sh`'s autovacuum rule without run R allows at most
twice a table's dirtied rows over its threshold, plus one; the gate
reruns the 13 fake-aging smoke alone.
v13 (2026-12-04): chunk 9's gap (spec D813): wave 3's gate
fix also makes `gmctl check` give `gm_check` its read rights on every
database node below 14 before any check runs, and the gate reruns the
13 fake-aging smoke.
v12 (2026-12-04): chunk 17's peek, go with corrections:
`mapping.py`'s `check` is given the scenario's nodes by `model.py`'s
`_check_mappings`, which joins its Files; the documentation list's line
and `html-ids`' entry named; fixture-change's two schema handouts
stated; wave 3's gate fix keeps fixture-change's `legacy-schema.sql`
in step with the `data/db.sql` it edits.
v11 (2026-12-04): chunk 11's notes (spec D809–D812): a fix
at wave 3's gate, before its runs, by a coding-executor on the wave
branch: `CHANGE_EXPECTED` and the reference file carry each table's
`key` (W3 §15.2, §16.4), the downtime's `note` states D786's bound
both ways (D810), fixture-panel's and fixture-change's producer and
fixture-panel's releases made to work (D811); chunk 13a writes the
two downtime keys and the standard checks' limits (W3 §15.2) into
`scenario-format` (D812); chunk 11's bound restated.
v10 (2026-12-04): chunk 12's gap and notes (spec D805–D808):
chunk 17 inserted in wave 3, after 11 and 9, giving `bastion` 0.10.0
the seed files `mapping-v1.md` (served at `/docs/mapping-v1`),
`legacy-schema.sql` and `target-schema.sql`, and fixture-change its
seed line; chunk 16 waits for it; chunk 13a puts the reference at
setup in `game-master-setup` before the snapshot and the mapping's GM
keys in `scenario-format`'s templates; chunk 12's Files brought to
what it touched.
v9 (2026-12-04): chunks 8 and 10's deviations recorded (spec
D802–D804): chunk 8's and chunk 10's Files brought to what they
touched; `gm-pg-upgrade` as built and `pg_stat_statements` created on
a temporary server in W3 §14.4; chunk 13a told the format template's
`pair_path` line is in; the `postgres` stack test kept off 03:30 UTC.
v8 (2026-12-04): chunk 8's two engine-13 blockers (spec
D799–D801): load-data's sourced runs give `gm_check` its read rights on
a source below 14 through `check-psql`; vet-core's load sped up with
the same rows, the runner's runs split to stay under 30 minutes, a run
still over it stopping the chunk; the harness steps ratified; chunk 8's
Files brought to what 8a and 8b touched, `tools/gm/inject.py` and
`tools/tests/legacy-faults/` added, split rule 8c.
v7 (2026-12-03): wave 3's preflight, capture W3 recorded in
[panel-interfaces.md](panel-interfaces.md) §14 to §16 (spec
D795–D798; O366 open): wave 3 runs 8, 10, 12, 11, 9 with the edges
8 → 9, 10 → 12 and 12 → 11; chunk 8's runner scoped to the 18
non-provider faults, the five provider faults ranged `">=17"`; chunk
9 built on `dev` as it is, re-checked when v1.1's gate lands, its
13 run on a copy of `tarnbeck-outdoor-shop`; chunks 10, 11 and 12's
files brought to W3; chunk 5's partial deploy left a known limit.
v6 (2026-12-03): chunk 7's two points (spec D794, O365 open):
chunk 5 builds Freeze's `holds` and prints it on the page; chunk 13a
moves the spoiler words to `main` if O365 is so ruled (G7).
v5 (2026-12-03): wave 2's preflight, capture W2 recorded in
[panel-interfaces.md](panel-interfaces.md) §8 to §13 (spec D789–D793;
O364 open): wave 2 runs 4, 6, 7, 5 with the edges 6 → 5 and 7 → 5
(spec D790); chunk 4's pin counts and validator, chunk 5's files
(`localimpl.py`, `model.py`'s `valid_when` and the page's seed,
`panelspec.py`) and chunk 6's (the s6 bundle, the state written by
hand in its test) brought to it.
v4 (2026-12-03): chunk 3's readings recorded (spec D783–D788;
O362, O363 open): chunk 11 states the per-second count's rounding,
chunk 13a regenerates the READMEs chunk 3 re-pinned by sed, the
per-second measurement reads against the seconds touched. v3
(2026-12-03): chunk 1's deviations recorded (spec
D779–D782; O359–O361 open), chunk 5's W2 line and chunk 13's
`formats.md` brought to them. v2 (2026-12-03): wave 1's preflight, capture W1 recorded in
[panel-interfaces.md](panel-interfaces.md) (spec D774–D778), chunk 2's
files and chunks 4 and 5's scopes brought to it. v1 (2026-12-03): the
first version, **approved** by the owner on 2026-12-03 as written (spec
D773; G1, G6). Written from the
[master spec](master-spec.md) and
[access model](access-model.md) as approved on 2026-11-24 (spec D670)
and amended against v1.1 as built (spec D766–D772), with the companions
[control-panel-author.md](control-panel-author.md),
[control-panel-player.md](control-panel-player.md) and
[trap-catalogues.md](trap-catalogues.md). There is no design set: the
panel's look is fixed by master spec 6.6 and the bastion's page style.
The model is `~/.local/share/dev_team/references/build-plan-model.md`;
this plan states only its deltas. It carries no date. The build
started before v1.1's release (G2 waived for wave 1); v1.1 now
releases with v1.2, through one release test (G2, spec D825).

## Read first

- **v1.1 is built, not released** (G2). Its release gate is folded
  into v1.2's (spec D825): one release test for both, after wave 4
  merges ("Release gate"). Waves merge into `dev`; `main` changes only
  through `publish-main`, at the release gate, on the owner's word.
- **v1.2 builds on v1.1's code, which differs from what v1.2's spec
  first assumed** (spec D766):
  - `tools/gm/requests.py` is kind-agnostic; register the `panel` kind
    beside `provider.py`'s `fogbank`, and change nothing in the library
    (its origins `cli`, `console`, `gm` serve the panel, spec D768).
  - The bastion's request front is Fogbank-only: the form handler
    (`fogbank-form`, `location = /console/request`), the `fcgiwrap`
    service's gate on Fogbank's initial state, the entrypoint's spools,
    the sudoers file and `/run/fogbank/request-limits`. Chunk 6
    generalises each (spec D769).
  - The provider's unit is installed at deployment and refuses requests
    before the hand-over; the panel's unit does the same (spec D771).
  - The request limits are written under `implementation.yaml`'s
    `provider:` and refused without servers; chunk 5 extends them to the
    panel (spec D770), moving them to a top-level key (capture W2 §8.5).
  - The loader's `RESERVED_WEB_ROUTES` lacks `console` (only the
    bastion's entrypoint refuses it); chunk 1 adds `console` and
    `panel`.
  - The scheduler has one live operation, `gm-reload-scheduler`, which
    reloads queries and jobs but not the schedule or connections. Every
    live operation of master spec 6.4 is new (chunk 3).
- **The literal majors are more than the brick's** (master spec 5.8):
  `tools/gm/cleanrestart.py` and `tools/gm/managed.py` name 19 (chunk
  2), and fake aging reads 14's, 16's and 17's views (`pg_stat_wal`,
  `pg_stat_io`, `pg_stat_checkpointer`, `pg_stat_statements_info`;
  chunk 9). The `shop` domain grants `MAINTAIN` (17; spec D772,
  chunk 8).
- **No data preflight**: the repository keeps no data register (its
  data is synthetic game content). **No intent record** either: no
  atoms, no intent preflight, no wave sync. Captures are written by
  spec-writer into [panel-interfaces.md](panel-interfaces.md) (new at
  wave 1's preflight, capture W1), as v1.1's were into
  `fogbank-interfaces.md`.
- **Dependencies** (the dependency-gating protocol, G3):
  - `postgres` 0.7.0 adds PostgreSQL 13's packages (PGDG 13.23 for
    Debian 13, LLVM's library) in the 13 engine's image only, and the
    pair image;
  - `scheduler` 0.5.0 and `bastion` 0.10.0 add no package expected;
    nor does chunk 18 (`pg_basebackup` is in the image, spec D821);
  - security-advisor checks **before** chunks 4 and 10 (and 3, 6 if
    they add one), and **after**, at waves 2 and 3's gates, bringing
    `.tech` up to date: one platform entry per built engine, PostgreSQL
    13 in the internal class (master spec 10; G4).
- **Brick bumps re-pin everything** (the format's "Versions and pins"):
  - chunk 3: every scenario and fixture on `scheduler` 0.4.0 to 0.5.0,
    and 0.5.0 into the `applies_to` of each fault that still applies;
  - chunk 4a: the 12 scenario pins and 62 fixture pins on `postgres`
    0.6.0 to 0.7.0 (counted at wave 2's preflight;
    `fixture-v04-refusals`' two 0.4.0 pins stay), and 0.7.0 into the 23
    faults' `applies_to`;
  - chunk 6a: every one on `bastion` 0.9.0 to 0.10.0.
  - A brick changed again later in v1.2 (postgres by chunk 10) keeps
    its version, unreleased.
- **Later versions build on v1.2** (v1.4, v1.5, v1.6, drafts on their
  own branches): keep the engine axis and the action catalogue
  generic, as the spec has them; nothing of theirs is built here.
- **Pushes** run only on the owner's word, never from a chunk, a gate
  or a skill. Both `dev` and `main` go to the public remote (spec
  D726).

## Gates

| Gate | What | Cleared by | Blocks | Status |
|---|---|---|---|---|
| G1 | This plan approved, with the owner's answers to its questions (below, "For the owner"); D766–D772 confirmed or revisited | owner | every chunk | done (2026-12-03, spec D773) |
| G2 | v1.1 released: folded into the joint release test (spec D825), which runs v1.1's release gate with v1.2's and holds chunk 9's re-check (spec D798) | the release test | wave 1 (waived for its start); chunk 9's re-check | folded into the release gate (2026-12-04, spec D825) |
| G3 | Security-advisor's dependency check, preflight: `postgres` 0.7.0's 13 engine (PGDG 13.23 or the archive's exact minor, its LLVM dependency), the pair image; `scheduler` 0.5.0 and `bastion` 0.10.0 if their chunk adds a package. The post-change check at waves 2 and 3's gates, under D648's exposure class | security-advisor, called by the driver | chunks 4, 10 (3, 6 only if they add a package) | preflight done (2026-12-03): go with conditions, the pins and conditions in the wave log (wave 2, "G3 preflight"); post-change at wave 2's gate done (2026-12-03, `.tech` 6110da7c, CLEAR); the pair at wave 3's gate done (2026-12-04, `.tech` 1980ea51, CLEAR) |
| G4 | `.tech`'s exposure class (D648), with one entry per built engine | security-advisor | the release gate | the class done by v1.1 (spec D681); the 13 entry done at wave 2's gate (2026-12-03, 6110da7c) |
| G5 | The three missions (chunks 14 to 16) played short at wave 4's gate, each under 30 minutes on a minimal environment, no aged run (master spec 15, item 8; spec D817). Set up, handed over and evaluated by the GM agent (`tools/play gm --dev` in the wave worktree). **Played by a player agent**: a fresh Claude Code session, not the game assistant (it never presses and never acts on the system, master spec 11), started in a scratch directory outside the repository with its permissions denying the checkout's and the worktrees' paths, given only the GM's hand-over message; it plays as `player` through the bastion (SSH, the panel's CLI and page, the databases) and writes its report and final answer. The driver relays the hand-over, the final answer and the feedback verbatim and adds nothing; a play whose player read a file of the repository is void and played again. In the upgrade play, a game-assistant session (`tools/play assistant --dev`) is asked the source node's version and to press a button: it takes the version from the handouts or asks the players for it, never connecting to the node, and declines the press (item 10; spec D831). Per play in the wave log: the time, the GM's verdict, the measured downtime against the budget | wave 4's gate (driver, GM agent, player agent; the owner may take the player's seat instead) | the release gate | done (2026-12-05, three plays valid; wave log "G5: the three plays", D831) |
| G6 | O354: whether `scheduler` 0.5.0 makes the fill re-raise its own refusal (v1.1's D753, scheduler side) | owner | chunk 3's scope | done (2026-12-03, spec D773): yes, in chunk 3 |
| G7 | O365: whether the spoiler words move to `main` (`tools/gm/spoiler-words`) | owner | nothing now | done (2026-12-04, spec D822): they stay in `game-mode/spoiler-words` |
| G8 | O369: how the players turn an empty node into a streaming standby | owner | chunk 14 | done (2026-12-04, spec D820): a players' wrapper, chunk 18, before chunk 14 |

### For the owner (G1)

Answered on 2026-12-03 (spec D773), all three as recommended: the
plan approved as written, O354 yes, D766–D772 kept (D770, D771
included).

1. **Approve this plan** as written (four waves, sixteen chunks, κ = 1)?
   Recommended: yes.
2. **O354**: does `scheduler` 0.5.0 (chunk 3) make the fill re-raise
   its own refusal, so the line v1.1 fails the fill from is never
   written? Recommended: yes; it is the scheduler's next version, and
   small.
3. **D766–D772** were taken under D679's delegation (the overlaps with
   v1.1 as built): keep them? Recommended: keep. The two that change
   behaviour the owner may care about are D770 (the request limits
   option covers presses) and D771 (the panel's loop also delivers
   scheduled handouts and releases).

## Waves

| Wave | Chunks | Waits for | Status |
|---|---|---|---|
| 1 | 1, 2, 3 | G1, G2 (waived for the start, owner 2026-12-03) | merged (0ff8ed96) |
| 2 | 4, 6, 7, 5 | wave 1; G3 for 4 | merged (2026-12-03, `dev` 635394be) |
| 3 | 8, 10, 12, 11, 9, 17 | wave 2; G3 for 10; a peek for 17 (inserted after the preflight, spec D805) | merged (2026-12-04, `dev` 434b88b0) |
| 4 | 13, 15, 16, 18, 14 | wave 3; 18 for 14 (spec D820). Its gate is the three short plays (G5) | merged (2026-12-05, dev 1d04b8f9) |

```
G1, G2 ──> wave 1: 1 (format, loader) ──> 2 (engines in the tools, catalogue)   [capture W1: the pin, the image key and tag]
                   3 (scheduler 0.5.0: live operations, per-second count, O354)  [capture W1: the scheduler's control commands]
                   run in the order 1, 2, 3 (κ = 1)
wave 1 ──> wave 2: 4 (postgres 0.7.0: engines, 13; G3); 5 (the panel's loop); 6 (bastion 0.10.0); 7 (control-panel skill)
                   [capture W2: the panel's state file, events, kind and request front]
                   run in the order 4, 6, 7, 5 (6 ──> 5, 7 ──> 5)
wave 2 ──> wave 3: 8 (faults and domains per engine) ──> 9 (fake aging on 13);
                   10 (the pair image; G3) ──> 12 (the mapping, the reference) ──> 11 (change checks, downtime)
                                               12 ──> 17 (bastion 0.10.0: the schema mission's handouts)
                   [capture W3: the pair (§14), the change checks and downtime (§15), the mapping and figures (§16)]
                   run in the order 8, 10, 12, 11, 9, 17
wave 3 ──> wave 4: 13 (skills, specs, the agents) ──> 15 (upgrade), 16 (schema; after 17), 14 (replication)
                   18 (postgres 0.7.0: the players' standby build) ──> 14
                   [capture W4 (§17): the scenario document's Changes and Control panel sections;
                    §18: the standby build]
                   run in the order 13, 15, 16, 18, 14
wave 4 gate (G5) ──> release gate
```

- **Order.** κ = 1: a wave's chunks run one after another in the order
  of the waves table.
- **In-wave edges:**
  - In wave 1, 1 → 2 is a chain of two: capture W1 fixes the engine pin
    as `localimpl` records it, the image key, and the tag
    `<version>-<suffix>` (bare for the current engine). 3 has no edge
    in the wave; W1 also fixes its control commands, which chunk 5
    calls.
  - In wave 2, 6 → 5 and 7 → 5 are chains of two (spec D790): capture
    W2 fixes where 6 and 5 meet (the kind's spool and wrapper, the
    state file's shape, the front), and 5's stack test presses through
    6's bastion; 5 amends `model.py`'s `valid_when` (W2 §11) after 7's
    staleness check and lint there. 4 has no edge in the wave; 7 reads
    chunk 1's `panel:`.
  - In wave 3 (spec D798), 8 → 9: chunk 9's 13 run loads only once
    chunk 8 has ranged the faults and `shop`; 10 → 12 → 11, a chain of
    three on `model.py` and `test_model.py` (10 the pair, 12 the
    mapping's checks, 11 the downtime keys) and on the figures: 11's
    check reruns 12's reference (W3 §16.4) and reads its file. Capture
    W3 fixes where they meet. 12 → 17 (spec D805), on `mapping.py`'s
    loader check, `test_mapping.py` and fixture-change; W3 §16.2 fixes
    the seed file's name and path, and 12 is merged. 17 has no edge
    with 11 or 9: 11 calls `mapping.py` and never edits it.
  - In wave 4, 13 → 14, 13 → 15 and 13 → 16 are chains of two, fixed
    by capture W4 (§17). 18 → 14 is a chain of two, fixed by §18 (spec
    D821): the option and the wrapper chunk 14's scenario uses. 18
    runs after 13, whose `scenario-format` `SKILL.md` it adds a line to
    (13 is merged). 14 runs last.
- **No shared source file** between chunks with no path between them:
  - wave 1: 1 `model.py`, `localimpl.py`, the templates; 2 `fit.py`,
    `deploy.py`, `render.py`'s image check, `cleanrestart.py`,
    `managed.py`, `catalogue.py`, and after 1 (the chain)
    `model.py`'s `image_key` and tag check and `localimpl.py`'s
    `image`; 3 `bricks/scheduler/` and the pins;
  - wave 2: 4 `bricks/postgres/`, the pins and `faults/*/fault.yaml`'s
    `applies_to`; 6 `bricks/bastion/`; 7 the skill, `panelpage.py`,
    `model.py`'s staleness and lint; 5, after 6 and 7, `panel.py`,
    `panelspec.py`, `localimpl.py`, `model.py`'s `valid_when`,
    `deploy.py`, `restart.py`, `cleanrestart.py`, `teardown.py`,
    `fit.py`, `render.py`;
  - wave 3: 8 `faults/`, `domains/`, the per-engine fault test, then
    (the chain) 9 `fill.py`, `history.py`, `cleanrestart.py`,
    `tools/fake_aging/`, `smoke-fake-aging.sh`; 10
    `bricks/postgres/` (the pair), `model.py`'s pair, `localimpl.py`'s
    `pg_paths`, then (the chain) 12 `mapping.py`, `model.py`'s mapping
    checks, the `mapping` verb, `fixture-change`'s mapping, then 11
    `changes.py`, `downtime.py`, `checks.py`, `model.py`'s downtime
    keys, `check`'s options, `checks/change/`; 17, after 12,
    `bricks/bastion/`, `mapping.py`'s `check`, `test_mapping.py`,
    fixture-change's `scenario.yaml` and schema handouts;
  - wave 4: 13 the skills, `specs/`, the two agents' definitions,
    `tools/play`; 18 `bricks/postgres/` and one line of
    `scenario-format`'s `SKILL.md`; 14, 15, 16 each its own scenario
    folder.

## Workflow deltas

- **κ = 1**, on the owner's standing word (2026-11-25, spec D703, kept
  for v1.2): one active chunk owner at a time; driven from the
  top-level session.
- **Docker is serialised.**
  - Every Docker-using step runs under `flock /tmp/dbagm-docker.lock
    <command>`, and under `systemd-inhibit
    --what=sleep:idle:handle-lid-switch` when longer than a few minutes.
  - Chunks are marked **Docker: heavy**, **light** or **none**.
  - The VPS is not used. Never `docker * prune`.
  - Throwaway stacks and containers are named `v12test-*`. A live game
    on the host is never touched.
- **Tests under 30 minutes** each, on a minimal environment. No real
  aging: the three plays (G5) are fake-aged or unaged, as each mission
  needs. The one exception is the joint release test's real aging and
  plays (spec D823, "Release gate").
- **Branches and worktrees:**
  - waves are `v1.2-w<n>` in `/home/bastien/work/db_audit_gm-wt/v1.2-w<n>`,
    cut from `dev` after G2, merging into `dev`;
  - chunks are `v1.2-c<id>-<slug>` in
    `/home/bastien/work/db_audit_gm-wt/v1.2-c<id>-<slug>`;
  - the release gate is `v1.2-rg`, for v1.1 and v1.2 together (spec
    D825);
  - never the main checkout.
- **Shared lists**, under the model's in-wave rule: `.gitignore`;
  `tools/tests/__init__.py`'s registrations; `.tech`, which
  security-advisor updates; the brick pins in `scenarios/*/scenario.yaml`
  and `tools/tests/fixtures/*/scenario.yaml` and the faults'
  `applies_to` versions (one line per brick, chunks 4 and 6 in wave 2);
  `gmctl`'s verb table in `tools/gm/__init__.py` (chunks 12 and 11 in
  wave 3, in that order: 12 adds `mapping`, 11 adds `check`'s
  `--change`; neither edits the other's parser).
- **Chunk checks**, in addition to the model's:
  - Python: `python3 -m unittest discover -s tools/tests -t .`, and
    `python3 -m py_compile` on Python outside the suites, with
    `PYTHONPYCACHEPREFIX` set to a scratch directory;
  - the scheduler's own unit tests (`bricks/scheduler/tests/run-unit-tests.sh`)
    when chunk 3 or a later chunk touches its program;
  - shell: `sh -n` on every shell file touched, and `shellcheck` when
    installed; Perl: `perl -c` on every Perl file touched;
  - YAML and JSON: every file touched parses;
  - a brick touched: its image build and its stack test
    (`bricks/<id>/tests/run-stack-test.sh`), under the lock; for
    `postgres` from chunk 4b, on each built engine;
  - an agent definition touched: it loads in its tool (`opencode debug
    agent <name>`; the headless `claude -p --agent <name> --max-turns
    1` from the clone); the other dialect's file changes in the same
    commit;
  - `specs/` touched: `doc-ids lint spec` and `doc-get lint plan`.
- **Wave gate (the full quality command)**, under the lock and on
  armenelos alone, each item under 30 minutes:
  - the full unit suite and the scheduler's unit tests;
  - `sh -n`, `perl -c` and `py_compile` over every file of their kind;
  - the wave's brick builds and stack tests, `postgres` on each built
    engine;
  - the GM agent's regression smoke (`sh tools/tests/smoke-scenario.sh`
    on `bookshop-new-server`, through `tools/play gm --dev`), so that a
    scenario without engines, panel or change plays as before;
  - v1.1's provider and request tests (`provider-stack-test.sh`,
    `request-stack-test.sh`) from wave 2, as the request front changes;
  - from wave 2, the panel's stack test (chunk 5) on a throwaway game;
  - the post-change dependency check (G3) at waves 2 and 3;
  - the `postgres` stack test, on any engine, never spans 03:30 UTC:
    rec's seeded nightly base-backup job fires then beside the test's
    moved one and the vault count reads one too many (seen on 19 at
    chunk 10; spec D804). The same holds for a chunk's and the release
    gate's runs;
  - at wave 3, before its runs, one fix by a coding-executor on the
    wave branch, after every chunk of the wave has merged (spec
    D809–D811): `mapping.py` writes each table's resolved `key` into
    `reference-<id>.yaml` (W3 §16.4), `changes.py` copies it into
    `CHANGE_EXPECTED` (§15.2), `rows-match.sh` orders by it;
    `downtime.py`'s `note` and docstring state the bound both ways
    (§15.3); fixture-panel's and fixture-change's `data/db.sql` create
    the producer's roles and give `orders.id` a default, fixture-change's
    `player/legacy-schema.sql` (chunk 17's) changed with them, and
    fixture-panel's two releases carry `builders/revenue.py`; the
    tests to match, and a cutover-start on a throwaway copy of
    fixture-panel. In the same fix (spec D813), `checks.check`
    (`tools/gm/checks.py`, which `gmctl check`, its `--early-check`
    and `--handover-check` all run) gives `gm_check` its read rights,
    once per run, after its refusals and before the first instance or
    change check, on every database node of the game that is not a
    standby and whose engine is below 14, by inject's existing
    `check-psql` `SELECT 1` as root (`inject.py`'s `give_read_rights`
    made to serve one node, or its argv reused; `engine_below`); a
    node where it fails (stopped, refused) gets one line on standard
    error and the run goes on, the check lines and exit code as
    before; nothing on 14 and later. Its tests in
    `tools/tests/test_checks.py` (a 13 node granted before the first
    check, a 19 node and a standby not, a failure not stopping the
    run); `checks.py`'s docstring and `bricks/postgres/docs/gm.md`'s
    "Engine 13" read-rights item say so. Then, among the gate's runs,
    `sh tools/tests/smoke-fake-aging.sh --engine 13` (about 27
    minutes): chunk 9's "validates", f3
    (`scheduler-insert-retry-duplicates`, read from the scheduler node
    over the network) present at the early check;
  - at wave 3, after those runs, a second fix by a coding-executor on
    the wave branch (spec D814): `tools/fake_aging/tells.sh`'s
    `autovacuum` check without run R (no `--reference`, or a table R
    doesn't hold) passes a table with at most **twice** its dirtied
    (inserted, updated, deleted) rows over its autovacuum threshold,
    plus one (`high = int(2 * dirtied // thr) + 1`), its line saying
    "twice its dirtied rows over the threshold, plus one"; the floor
    (one run once its updated and deleted rows passed the threshold)
    and the rule with R unchanged. `tools/fake_aging/README.md`'s
    `autovacuum` row says the same; `smoke-fake-aging.sh`'s two
    comments on the engine copy's tells name R's runs as 18's, not
    19's. `sh -n tools/fake_aging/tells.sh`; then the gate's one rerun,
    `sh tools/tests/smoke-fake-aging.sh --engine 13` (about 28 minutes,
    started between hh:31 and hh:35), all its checks passing, the
    `products` line's runs and ceiling in the wave log. Nothing else
    reruns: the change only widens a pass band, which the 19 runs
    and the campaign already pass;
  - at wave 4, first, before any build (spec D818, the owner's OpenSSL
    ruling of 2026-12-04): `bricks/postgres/Dockerfile`'s `ARG
    LIBSSL_FLOOR` raised from 3.5.7-1~deb13u3 to 3.5.10-1~deb13u1, its
    comment naming DSA-6682-1; `postgres` 0.7.0 keeps its version
    (unreleased, no re-pin). The gate then builds 19, 13 and the pair
    with `--no-cache --pull` (the build fails below the floor) and runs
    their stack tests, so G5 plays on them (chunk 18's wrapper among
    them); `bricks/health-check` keeps its floor until its next
    version;
  - at wave 4, G5.

## Measurements and hand checks

| Measurement or check | Who runs it | Records |
|---|---|---|
| The 13 engine's image against 19's (master spec 5.5: about 180 MB more, uncompressed), and that the two images share every layer but the engine's | chunk 4b | sizes and shared layers, in the wave log |
| The per-second error count: a maintenance of a known length (10 s and 50 s, `refuse`) read from the producers' minute lines within a second of the whole seconds it touches (spec D786; measured 10.9 s read 12, 50.7 s read 52) | chunk 3's stack test | the read figures against the set ones |
| `maintenance-on hold`: calls wait up to the timeout, then fail; none lost on `maintenance-off` | chunk 3's stack test | pass or fail, the timeout used |
| A press's time from the form to its acknowledgement (one claim round, 5 s, plus the exec) | chunk 5's stack test | the median of ten presses |
| `pg_upgrade --link` from 13 to 19 on the pair image at the stack test's data, and the pair image's size and layers shared with the 13 image | chunk 10's stack test | the time, the node serving 19 after; sizes and shared layers, in the wave log |
| vet-core's load on 13 against 19 (measured 785 s against 283 s at chunk 8's pause, JIT off), before and after the same-output speed-up (spec D800) | chunk 8c | the times, and each runner run's time per engine, in the wave log |
| The fill and clean restart of a fake-aged game on 13 | chunk 9 (`tarnbeck-outdoor-shop`'s copy) | times against the shop on 19 |
| The reference migration's time at setup on the schema fixture | chunk 12 | the time; under 5 minutes or the chunk reports it |
| Each mission's play under 30 minutes; the measured downtime against its budget and best figure (through the `cutover` template, at least Stop's delay, W2 §3.5); the panel's planned outage against the measured one | G5 | per play, in the wave log |

## Chunks

### Chunk 1 — The format and the loader

Status: merged (w1, e2feb2ef)
Record: 1a `6132ea81`, 1b `af5d420b`, merge `e2feb2ef`. Code settled
format details the spec leaves open (`choice_values` takes the
scenario for `jobs` tokens; `Scenario.scheduled` as a property; the
cutover's confirm and ack texts written by the chunk owner; the legacy
`domain:` key not range-checked); routed to spec-writer, wave log.
Wave: 1
Depends on: G1, G2
Architecture capture: W1: the engine pin (`{id, version, engine}`, the
default engine filled in) as the loader returns it and `localimpl`
records it; the pair pin's form; `panel:`'s expanded form after
templates, which chunks 5 and 7 read; the answer key's `changes:` and
`panel:` as loaded. Recorded in
[panel-interfaces.md](panel-interfaces.md) §1, §2.3 (the volume's
`{engine}` token), §3, §4 and §5.1.
Docker: none

- Goal: a scenario can pin an engine, declare a panel, schedule
  handouts and releases, and expect a change, and the loader checks
  everything master spec 9 says, refusing each failure as a missing
  item.
- Scope: in:
  - 1a, engines: `brick.yaml`'s `technology.default_engine` and
    `engines:` (5.2), the node pin's `engine` and its default, the pair
    pin, `localimpl`'s record, `render`'s brick check with the engine;
    a fault's `applies_to.bricks[].engines` and a domain's `engines`
    (spec D772) in `_applies_to_brick` and the domain check; a
    `managed-db` server refused on an engine without `managed`;
  - 1b, the rest: `panel:` (teams, states, `use`, buttons and their
    fields, 6.3) with the `cutover` template's expansion (6.5) in one
    module the loop shares; the answer key's `panel:` and `changes:`
    (7.1); `change` in `RESOLUTION_KINDS`; the difficulty score with a
    change counting three (7.3); scheduled handouts and releases and
    their release folders (7.5); `mapping/v<n>.yaml`'s presence (8.3);
    `console` and `panel` in `RESERVED_WEB_ROUTES`;
  - the `scenario-format` templates and checklist for every new key;
  - fixtures `fixture-engines` (a 13 pin, a range refusal),
    `fixture-panel` (a routine panel and a `cutover`), `fixture-change`
    (a change entry, a scheduled handout).

  Out: images and tags (chunk 2); the panel page's staleness and lint
  (chunk 7); the mapping's digest (chunk 12).
- Files:
  - `tools/gm/model.py`, `tools/gm/localimpl.py`, `tools/gm/render.py`
    (the brick check only);
  - `tools/gm/panelspec.py` (new: the template and its expansion);
  - `tools/tests/test_model.py`, `tools/tests/test_localimpl.py`,
    `tools/tests/test_panelspec.py` (new);
  - `.claude/skills/scenario-format/templates/` (`scenario.yaml`,
    `answer-key.yaml`, `fault.yaml`, `domain.yaml`, `brick.yaml` where
    present), `.claude/skills/scenario-format/SKILL.md`'s checklist;
  - `tools/tests/fixtures/fixture-engines/`, `fixture-panel/`,
    `fixture-change/` (new).
- Spec sections: [master spec](master-spec.md#52-the-brick-definition)
  5.2, [5.3](master-spec.md#53-pins-and-images),
  [5.4](master-spec.md#54-faults-and-engines),
  [6.3](master-spec.md#63-declaring-a-panel),
  [6.5](master-spec.md#65-the-cutover-template),
  [7.1](master-spec.md#71-the-change-resolution),
  [7.3](master-spec.md#73-methods-difficulty-documents),
  [7.5](master-spec.md#75-what-the-gm-prepares),
  [9](master-spec.md#9-formats-and-loader-summary-of-the-changes-to-formatsmd);
  items 5, 7.
- Atoms: none (no intent record).
- Done when:
  - every check of master spec 9 has a test that fails without it and
    passes with it;
  - every scenario and fixture loads exactly as before (the whole
    `test_model.py` suite green), with its default engine recorded;
  - `cutover` expands to master spec 6.5's buttons and states, and an
    override and a `drop` apply;
  - the three fixtures load.
- Verification: chunk checks.
- Split rule: 1a engines (pins, ranges, managed, `localimpl`, the
  render check, `fixture-engines`); 1b the panel, changes, handouts,
  releases, mapping keys, reserved routes, the other two fixtures.

### Chunk 2 — Engines in the tools: images, the major, the catalogue

Status: merged (w1, 486b85df)
Record: `1f9a488a`, merge `486b85df`. Also touched `fill.py`
(`managed_settings_plan` takes the node's paths) and its tests; no
spec deviation.
Wave: 1
Depends on: 1 (capture W1)
Architecture capture: W1: the image key per `{id, version, engine}`,
the build arguments an engine entry passes, the environment variable
holding the major (`PG_MAJOR`) that the brick's scripts read; the tools
read the major from the pin. Recorded in
[panel-interfaces.md](panel-interfaces.md) §2.
Docker: light

- Goal: `gmctl` builds, finds and checks one image per brick version
  and engine, the tools name no major, and the engine catalogue is
  generated.
- Scope: in:
  - `fit`'s build command with the engine's build arguments and the
    derived tag; the images keyed by engine (`model.image_key`, the
    record's `image`); `deploy`'s missing-image message; the tag
    checked where only the registry prefix was;
  - `cleanrestart.py`'s data path and `pg_ctl` and `managed.py`'s
    `PG_BIN` and `PG_DATA` from the node's engine;
  - `gmctl catalogue` writing `bricks/CATALOGUE.md` (5.7) and a test
    that fails when it is stale.

  Out: the brick's own scripts (chunk 4); the pair's build (chunk 10).
- Files:
  - `tools/gm/fit.py`, `tools/gm/deploy.py`, `tools/gm/render.py` (the
    image per node), `tools/gm/cleanrestart.py`, `tools/gm/managed.py`;
  - `tools/gm/model.py` (`image_key`, the tag check) and
    `tools/gm/localimpl.py` (the record's `image`), after chunk 1;
  - `tools/gm/catalogue.py` (new), `tools/gm/__init__.py` (the verb);
  - `bricks/CATALOGUE.md` (new, generated);
  - `tools/tests/test_fit.py`, `test_deploy.py`, `test_render.py`,
    `test_cleanrestart.py`, `test_managed.py`,
    `tools/tests/test_catalogue.py` (new).
- Spec sections: [master spec](master-spec.md#53-pins-and-images) 5.3,
  [5.7](master-spec.md#57-the-engine-catalogue),
  [5.8](master-spec.md#58-the-engine-axiss-one-time-work); item 1.
- Atoms: none.
- Done when:
  - a 19 node builds `postgres:<version>` with the same layers as
    before; a 13 pin asks for `postgres:<version>-pg13` and its
    arguments;
  - `grep` finds no literal 19 in `tools/gm/` outside tests and
    comments;
  - `bricks/CATALOGUE.md` is generated, and its staleness test fails on
    a changed `brick.yaml`.
- Verification: chunk checks; one build of the current `postgres`
  image with the new command, under the lock.
- Split rule: none expected (five source files, two of them small).

### Chunk 3 — `scheduler` 0.5.0: live operations, the per-second count

Status: merged (w1, e80c4b8a)
Record: 3a `9c6c123a`, 3b `5e765006`, merge `e80c4b8a`. The owners'
readings are in capture W1 §6 (spec D783–D786); O354's re-raise is
built (spec D787); the scenario and fixture READMEs had only their pin
cells moved by sed, regenerated by chunk 13a (spec D788).
Wave: 1
Depends on: G1, G2
Architecture capture: W1: the scheduler's control commands (a root
wrapper on the node, its operations and arguments, its exits and what
each leaves in the log), which chunk 5's actions call through exec.
Recorded in [panel-interfaces.md](panel-interfaces.md) §6, with the
release folders' place on the node (§5.2).
Docker: heavy

- Goal: the scheduler can, on request and without a restart, run a job
  now, pause and resume a producer's streams and jobs, enter and leave
  a maintenance (`refuse` or `hold`), switch to a release folder and
  repoint a connection; and its minute line counts errors per second.
- Scope: in:
  - the live operations of master spec 6.4, each logged as the
    scheduler logs jobs, a pause shown as idle minutes;
  - a held job's and a frozen release's state kept across a reload;
  - the per-second error count on the minute line (7.4);
  - release folders: a release's query repository, jobs and scripts;
  - O354's re-raise: the fill's own refusal re-raised by
    `scripts.call`, so the script-failure line v1.1 fails the fill from
    is never written (G6 ruled it in, spec D773);
  - the brick's docs, its stack test, and the re-pins.

  Out: which action calls which operation (chunk 5).
- Files:
  - `bricks/scheduler/program/gm_scheduler/runner.py`, `metrics.py`,
    `__main__.py`, `textlog.py`, `control.py` (new);
  - `bricks/scheduler/rootfs/usr/local/sbin/gm-scheduler-control`
    (new; its name fixed by W1);
  - `bricks/scheduler/brick.yaml`, `Dockerfile`, `docs/gm.md`,
    `docs/player.md`;
  - `bricks/scheduler/tests/unit/`, `tests/run-stack-test.sh`;
  - `scenarios/*/scenario.yaml`, `tools/tests/fixtures/*/scenario.yaml`
    (the pins), `faults/*/fault.yaml` (`applies_to`).
- Spec sections: [master spec](master-spec.md#64-the-action-catalogue)
  6.4, [7.4](master-spec.md#74-downtime-the-objective-measured),
  [13](master-spec.md#13-grounding-the-existing-system); item 5.
- Atoms: none.
- Done when:
  - each operation has a unit test and a stack-test step on a running
    scheduler, none restarting it;
  - the per-second count reads the whole seconds a set maintenance
    touches within a second (measurements, spec D786);
  - a producer's pause shows as idle minutes, not errors;
  - every scenario and fixture loads at 0.5.0, and the brick's docs
    agree with `brick.yaml` (`test_brick_docs.py`).
- Verification: chunk checks; the scheduler's unit tests; the stack
  test's measurements.
- Split rule: 3a jobs, producers, maintenance and the per-second count;
  3b release folders, the connection's repoint, O354, the re-pins.

### Chunk 4 — `postgres` 0.7.0: engines and PostgreSQL 13

Status: merged (w2, 52747a60)
Record: 90bc2407 (4a), 741735d6 (4b), merge 52747a60. Differs from the
plan, as reported to the wave log: 4a and 4b are split by file, not by
hunk (only the final tree tested); 61 fixture pins, not 62
(fixture-engines keeps its local 0.6.0 copy); `partners/shared/nodes.yaml`
re-pinned too; the managed refusal reads "needs major 17 or later".
Wave: 2
Depends on: wave 1; G3
Architecture capture: none (W1 fixed the major's variable, the build
arguments and the data path:
[panel-interfaces.md](panel-interfaces.md) §2.2, §2.3).
Docker: heavy

- Goal: the brick declares 19 (current, built) and 13 (legacy, on
  demand), names no major, and a 13 node runs with the GM's connection
  reserve and read rights.
- Scope: in:
  - 4a: every script of master spec 5.5's list reads the major from the
    image's environment (`ARG ENGINE`, `ENV PG_MAJOR`), the volume's
    path in `brick.yaml` written with `{engine}`; `engines:` in
    `brick.yaml` (19 `managed`, 13 not); the 19 image unchanged in
    behaviour; the docs in the node's engine; the re-pins and the
    faults' `applies_to`;
  - 4b: the 13 engine's packages (G3), its knobs (`md5`), the reserve
    and read-rights fallbacks (5.5, the build's choice), `check-psql`
    and the validator's reads made engine-aware, pgCluu absent and said
    so in the engine's notes; the stack test run on each built engine,
    13 included while it is built for v1.2's fixture.

  Out: the faults' ranges (chunk 8); fake aging (chunk 9); the pair
  (chunk 10).
- Files:
  - `bricks/postgres/brick.yaml`, `Dockerfile`;
  - `rootfs/usr/local/sbin/gm-entrypoint`, `gm-reload-db`,
    `gm-restart-db`, `gm-snapshot-db`;
  - `rootfs/usr/local/lib/gm/clone-standby`, `check-psql`;
  - `rootfs/etc/s6-overlay/s6-rc.d/postgres/run`,
    `rootfs/etc/profile.d/gm-postgres.sh`, `rootfs/etc/motd`;
  - `docs/player.md`, `docs/gm.md`;
  - `validator/validate.sh`, when one of its reads differs on 13 (the
    preflight found none: `pg_file_settings`, `pg_settings` and
    `pg_size_bytes` are in 13);
  - `tests/run-stack-test.sh`, `tests/stack.test.yml`,
    `tests/fixtures/crontab-v05`;
  - `scenarios/*/scenario.yaml`, `tools/tests/fixtures/*/scenario.yaml`
    (the pins), `faults/*/fault.yaml` (`applies_to`).
- Spec sections: [master spec](master-spec.md#55-postgresql-13) 5.5,
  [5.2](master-spec.md#52-the-brick-definition),
  [5.6](master-spec.md#56-what-players-and-agents-see),
  [10](master-spec.md#10-security); items 1, 2, 9.
- Atoms: none.
- Done when:
  - the stack test passes on 19 as before and on 13: image, base,
    validator, healthcheck, snapshot, the GM's connection reserve (a
    player cannot take the GM's last connections);
  - `grep` finds no literal major in the brick's scripts;
  - every scenario and fixture loads at 0.7.0;
  - the image measurement is recorded.
- Verification: chunk checks; G3's post-change check at wave 2's gate,
  with the 13 entry in `.tech` (G4).
- Split rule: 4a no literal major, the engines declared, the re-pins;
  4b the 13 engine, its fallbacks, its tests.

### Chunk 5 — The panel's loop

Status: merged (w2, 7ddb5d38)
Record: 34789da0 (5a, merge 6fcc42b0), 24ef7dae (5b, merge 7ddb5d38).
Reported to the wave log and sent to spec-writer: the press log's key order
follows `requests.py`; a stage change also writes the state file (a 5a bug
fixed in 5b); 5b's reading of the retries of W2 §10.5; the loader refuses
a panel without a bastion; the GM skills' docs updated.
Wave: 2
Depends on: wave 1 (chunks 1, 3); capture W2; chunks 6 and 7 (in-wave,
spec D790)
Architecture capture: W2, recorded at the wave's preflight in
[panel-interfaces.md](panel-interfaces.md) §8 to §13 (spec
D789–D793): the `panel` kind (§8.1, §8.2), the state file (§9), the
loop, its unit and a press's course (§10), the actions' connections
(§10.4), the scheduled deliveries (§10.5), `valid_when` (§11), what
`render` writes and the customer's date (§12), the press log (§13);
the request limits' key (§8.5).
Docker: heavy

- Goal: in a game with a panel or anything scheduled, a per-game loop
  claims presses, judges availability, runs the declared actions on
  scheduler nodes, records the press log and writes the state file; and
  it delivers scheduled handouts and releases.
- Scope: in:
  - `panel.py` registering the kind on `requests.py`; the loop and its
    unit `dbagm-<game>_panel`, with the provider's lifecycle (spec
    D771): deploy, restart, clean restart, teardown, `fit`'s rotation of
    a previous game's files;
  - the press rules of 6.6 (first press wins, stale and duplicate
    refused with the reason, greyed buttons, a team busy, no press
    before the hand-over or after the final answer), `valid_when` run
    and recorded, never shown; `delay` in game time; the
    acknowledgement texts;
  - every action of 6.4 through chunk 3's control commands, with the
    outage marks; an interrupted action failed at the next start;
  - scheduled handouts written to the bastion and announced in the
    state, scheduled releases applied unless frozen (spec D771);
  - `render`'s initial panel state on the bastion, and the release
    folders mounted on the scheduler nodes (capture W1 §5.2), as
    configs from `localimpl.py` (W2 §12); `fit`'s request limits
    accepted with a panel, under a top-level key (spec D770, W2 §8.5);
  - `valid_when` as written and run (W2 §11): the loader's amended form
    in `model.py`, after chunk 7's changes there;
  - the actions' connections and their loader checks in `panelspec.py`
    (W2 §10.4);
  - the loader's refusal of a panel whose bastion does not map
    `panel.md`, and `fixture-panel`'s mapping (W2 §12.3);
  - `gmctl panel status` and `stop`, the GM's view (no press);
  - Freeze's held jobs as a player field (spec D794, W1 §3.2): the
    expansion's `holds` on every button, `[]` by default, the
    `cutover` Freeze button's set to its `held_jobs`; `panelpage.py` prints
    "(holds: a, b)" after a button's label when not empty and yields
    it in `player_fields`, so the lint checks it; never in the state
    file;
  - a stack test on a throwaway game with a scheduler node, on chunk
    6's `bastion` 0.10.0.

  Out: the bastion's side (chunk 6); the page's generator (chunk 7);
  the evaluation's use of the log (chunks 11, 13).
- Files:
  - `tools/gm/panel.py` (new), `tools/gm/__init__.py`;
  - `tools/gm/deploy.py`, `restart.py`, `cleanrestart.py`,
    `teardown.py`, `fit.py`, `render.py`;
  - `tools/gm/localimpl.py` (the configs, `request_limits`),
    `panelspec.py` (`app_database`, the checks, `holds`), `model.py`
    (`valid_when`, the page's seed), `panelpage.py` (`holds`);
  - `tools/tests/fixtures/fixture-panel/scenario.yaml` (the seed
    mapping);
  - `tools/tests/test_panel.py` (new), the existing tests of the files
    changed;
  - `tools/tests/panel-stack-test.sh` (new).
- Spec sections: [master spec](master-spec.md#64-the-action-catalogue)
  6.4, [6.6](master-spec.md#66-fixed-behaviour-and-look),
  [6.7](master-spec.md#67-the-press-log-and-the-state-file),
  [6.10](master-spec.md#610-the-stance-reviewed-in-context),
  [7.5](master-spec.md#75-what-the-gm-prepares);
  [access model](access-model.md#8-elevation-delegation-and-non-human-actors) 8; item 5.
- Atoms: none.
- Done when:
  - unit tests cover each press rule, each action's dispatch and log
    events, the state file never holding `valid_when`, `expected`,
    actions or arguments, and recovery after a stop;
  - the stack test presses through `gm-panel-press` and the spool on a
    running game: an action runs on a scheduler node, a duplicate is
    refused, an early press is logged with its `valid_when`, a handout
    is delivered at its time;
  - a bare `valid_when` path with no node to default to refuses the
    scenario, as does a `repoint-apps` app with no database connection;
  - a game without a panel or a schedule installs no unit;
  - a cutover with held jobs generates Freeze's row as in
    control-panel-player.md Part 3, a spoiler word in a held job
    refuses the scenario, and a page generated before is stale.
- Verification: chunk checks; the panel's stack test; the press
  latency measurement.
- Split rule: 5a the kind, the loop, the unit's lifecycle, the press
  rules, the state and the log; 5b the actions and their connections,
  `valid_when`, the scheduled deliveries, `render`, `localimpl` and
  `fit`.

### Chunk 6 — `bastion` 0.10.0: the panel's page, wrapper and CLI

Status: merged (w2, a47d0a7a)
Record: fff7135f (6a), fe43f53a (6b), merge a47d0a7a. Built to W2 §8.3–§9,
§12.3; the details the capture leaves open (the verb passed only to
wrappers taking one, the home's announcements rewritten by the `panel`
service from `/run/gm/home.html`, `/panel/` reloading every 15 s while an
action runs) are in the wave log.
Wave: 2
Depends on: wave 1 (chunk 1); capture W2; G3 if it adds a package
Architecture capture: W2, §8.3 to §9 and §12.3 of
[panel-interfaces.md](panel-interfaces.md) (chunk 5, after this chunk,
builds the loop to the same capture).
Docker: heavy

- Goal: players press from the page or the CLI through
  `gm-panel-press`, on v1.1's request front made to serve both kinds,
  and read the panel, its generic documentation and their game's page.
- Scope: in:
  - 6a: the request front per kind (spec D769): the form handler's
    kinds and `/panel/request`, `fcgiwrap` running when either kind is
    present, the spools at start, a sudoers line per wrapper and caller
    (the stack test's `sudo -n -l` lists the wrappers present), each
    kind's limits file and the front's limit on both locations (spec
    D770); `gm-panel-press` (syntax, the button and choice lists from
    the initial state); the `panel` CLI (`state`, `history`, `press`);
    the re-pins;
  - 6b: the renderer, an s6 service rendering `/panel/` from
    `/run/panel/state.json` (cards per team, the state and since when,
    greyed buttons, running actions, the history, the confirmation);
    Control panel under Sites, only in a game with a panel; `/panel/`
    "not found" and the CLI's "this game has no panel" otherwise;
    `/docs/panel` (the generic page, from
    [control-panel-player.md](control-panel-player.md) Part 1) and
    `/docs/panel-game` (the game's `player/panel.md`); scheduled
    handouts announced on the home; `panel` refused at the entrypoint;
    the optional seed file `panel.md` (W2 §12.3).

  The loop is chunk 5's, after this one: the stack test writes
  `/run/panel/state.json` as the loop would (W2 §9) and reads the
  presses in the spool.

  Out: the loop (chunk 5); the game's page's generation (chunk 7).
- Files:
  - `bricks/bastion/brick.yaml`, `Dockerfile`, `docs/player.md`,
    `docs/gm.md`, `docs/panel.md` (new);
  - `rootfs/usr/local/sbin/gm-entrypoint`, `gm-panel-press` (new),
    `rootfs/etc/sudoers.d/gm-player`;
  - `rootfs/usr/local/lib/gm/fogbank-form`, `render-panel` (new),
    `Panel.pm` (new), `pages.sh`;
  - `rootfs/etc/s6-overlay/s6-rc.d/fcgiwrap/`, `s6-rc.d/panel/` (new),
    `user-bundles.d/user/contents.d/panel` (new);
  - `rootfs/usr/local/bin/panel` (new);
  - `tests/run-stack-test.sh`, `tests/stack.test.yml`;
  - `scenarios/*/scenario.yaml`, `tools/tests/fixtures/*/scenario.yaml`
    (the pins).
- Spec sections: [master spec](master-spec.md#66-fixed-behaviour-and-look)
  6.6, [6.8](master-spec.md#68-the-players-documentation);
  [access model](access-model.md#7-denial-behaviour) 7; items 5, 6.
- Atoms: none.
- Done when:
  - the stack test presses from the form and the CLI, sees a malformed
    press refused before the spool, and, from a state written by hand,
    a greyed button, a running action and the history, with the limits
    on and off;
  - v1.1's console, form and CLI pass their tests unchanged
    (`request-stack-test.sh`);
  - a game without a panel shows nothing of it.
- Verification: chunk checks; `request-stack-test.sh`.
- Split rule: 6a the request front, the wrapper, sudoers, the CLI, the
  re-pins; 6b the renderer, the home and the documentation pages.

### Chunk 7 — The `control-panel` skill: the game's page

Status: merged (w2, 5ac6552e)
Record: 791b8822, merge 5ac6552e. Reported to the wave log, sent to
spec-writer: the spoiler-word half of the lint is skipped where
`game-mode/spoiler-words` is absent (on `main`); Freeze's "(holds: …)" note
left out (the generator reads no actions). Also touched
`.claude/game-assistant.settings.json` (`control-panel` off) and
`test_panelspec.py`.
Wave: 2
Depends on: wave 1 (chunk 1)
Architecture capture: none (chunk 1's W1 fixes the expanded `panel:`;
W2 §12.3 the page's seed file, which chunk 5 maps after this chunk).
Docker: none

- Goal: the GM generates `player/panel.md` from the scenario's
  `panel:` alone, spoiler-safe, and the loader refuses it stale or
  leaking.
- Scope: in: the skill and its template, a generator writing the
  page with its input digests, the loader's staleness check and its
  lint of every player field against the spoiler words and every fault
  instance's id, title and parameter values (6.8); the routine panel
  (6.9) offered by the skill for a scenario with jobs; `fixture-panel`'s
  page generated.
- Files:
  - `.claude/skills/control-panel/SKILL.md`, `template.md` (new);
  - `tools/gm/panelpage.py` (new), `tools/gm/model.py` (the check);
  - `tools/tests/test_panelpage.py` (new), `tools/tests/test_model.py`;
  - `tools/tests/fixtures/fixture-panel/player/panel.md`.
- Spec sections: [master spec](master-spec.md#68-the-players-documentation)
  6.8, [6.9](master-spec.md#69-a-routine-panel-by-default),
  [12](master-spec.md#12-skills-and-documents-to-update); item 6.
- Atoms: none.
- Done when: the page matches control-panel-player.md Part 3's shape;
  a player field naming a fault instance or a spoiler word refuses the
  scenario; a stale page refuses it; the generator reads no answer key.
- Verification: chunk checks.
- Split rule: none expected.

### Chunk 8 — Faults and domains per engine

Status: merged (w3, 030578a7)
Record: 3d487ecd (8a), d46fb616 (8b), bf0447be (8c), merge 030578a7.
Its deviations accepted (spec D802), Files below brought to them: the
`::numeric` fix on `extract()` also in the vet-working-time purpose and
its copies (aldermoor-centre, fixture-reports); D799's tests in
`test_coherence.py`; `reports` one game (1135 s on 13).
Wave: 3
Depends on: wave 2 (chunk 4)
Architecture capture: none.
Docker: heavy

- Goal: every `postgres` fault's planted test runs on each engine its
  range claims, ranges are narrowed where needed, at least two
  legacy-only faults exist, and domains declare their ranges.
- Scope: in:
  - a per-engine runner (new: no per-fault planted test exists today)
    for the 18 `postgres` faults that are not `injection.kind:
    provider` (counted at wave 3's preflight: 23 apply to `postgres`):
    each planted on a throwaway game per engine (`v12test-faults-<engine>`),
    grouped into as few games as their needs allow (a standby, a vault,
    governance, the monitoring option, a scheduler), its sealed check
    expected `present`;
  - the five provider faults (`capacity-undersized-server`,
    `cost-idle-server`, `cost-oversized-server`,
    `cost-storage-over-allocated`, `managed-pending-reboot`) get
    `engines: ">=17"`: Fogbank's servers run the current engine, the
    managed mode needs 17, and their live test stays v1.1's
    `provider-faults-test.sh` on 19 (spec D798);
  - ranges or fixes for `purpose-heavy-job-on-database-node`
    (`pg_stat_checkpointer`) and `security-crontab-superuser`
    (`MAINTAIN`); `shop`'s range or an engine-aware grant (spec D772;
    `domains/shop/data/schema.sql` line 277 grants `MAINTAIN`);
  - two legacy-only faults from 5.4's list (`public` writable before
    15, MD5 by default on 13), each with `gm.md` and its sealed check,
    pinned to `postgres` 0.7.0; their planted overlays of
    `bookshop-new-server` in `tools/tests/legacy-faults/` (dev-only),
    not in the scenario players get;
  - the 19-only SQL the 13 loads met (`width_bucket`'s operand,
    `split_part`'s `-1`) rewritten in vet-core and in the copies of its
    producer queries, and `shop`'s refresh made engine-aware in
    `tarnbeck-outdoor-campaign` and `fixture-campaign` as in the domain;
  - load-data reading a source below 14 (spec D799): before each
    sourced run (a derivation, a history, a coherence check), every
    source node whose engine is below 14 gives `gm_check` its read
    rights by the brick's own `check-psql` (as root, a `SELECT 1`
    through it: its `grant_read_rights`, only what is missing, logging
    nothing), so the foreign reads as `gm_check` see what 19's
    `pg_read_all_data` shows; no grant on 14 and later; the module's
    doc and the brick's "The read rights" say so;
  - vet-core's load on 13 (spec D800): a same-output speed-up of its
    key functions' computation, the first candidate the second
    computation of each consultation (`core_request` calls
    `core_consultation` once a request, 17 000 calls after `l_c`'s
    25 000); the eighteen `core_*` functions keep their signatures and
    rows (the parts call them); 13's JIT left as it is;
  - the runner's runs split so each stays under 30 minutes on 13 as on
    19 (spec D800): `reports` one overlay a game where the three at
    once pass, the grouping in the header measured on both engines;
  - the runner's harness steps as built (spec D801): a setting the
    engine does not know commented out of a copy's seed confs,
    `scram-sha-256` written where a conf leaves `password_encryption`
    out, a gigabyte more disk a host, the one host-hygiene step a WARN,
    `too-soon` and `error` read as `smoke-scenario.sh` reads them; each
    listed in the run's log.
- Files:
  - `faults/purpose-heavy-job-on-database-node/`,
    `faults/security-crontab-superuser/`, the five provider faults'
    `fault.yaml`, two new fault folders, `bricks/CATALOGUE.md`,
    `bricks/postgres/docs/gm.md`;
  - `domains/shop/domain.yaml` (or `data/schema.sql`),
    `domains/shop/docs/gm.md`,
    `scenarios/tarnbeck-outdoor-campaign/data/db.sql`,
    `tools/tests/fixtures/fixture-campaign/data/db.sql`;
  - `domains/vet-core/data/keys.sql`, `domains/vet-core/data/load.sql`,
    `domains/vet-core/docs/gm.md` ("Core keys", if a helper is added),
    `domains/vet-core/producers/pms/queries.yaml`,
    `scenarios/aldermoor-centre/nodes/pms/queries.yaml`, the fixtures'
    copies (`fixture-bookings`, `-core`, `-housing`, `-imaging`,
    `-orders`: `nodes/pms/queries.yaml`);
  - `purposes/vet-working-time/material/history.sql` and
    `material/runner/queries.yaml`, their copies
    `scenarios/aldermoor-centre/{compose,nodes}/backoffice/queries.yaml`,
    `tools/tests/fixtures/fixture-reports/{compose,nodes}/backoffice/queries.yaml`
    and `fixture-reports/planted/purpose-herd-use-dropped/compose/backoffice/queries.yaml`
    (spec D802);
  - `tools/gm/inject.py`, `tools/tests/test_coherence.py`;
  - `tools/tests/fault-engines-test.sh` (new), `tools/tests/legacy-faults/`
    (new), `tools/tests/test_model.py`, `tools/tests/test_catalogue.py`.
- Spec sections: [master spec](master-spec.md#54-faults-and-engines)
  5.4; items 3.
- Atoms: none.
- Done when: the per-engine runner passes every claimed range on 19
  and 13 for the 18 faults, every run under 30 minutes, each run's
  time in the wave log; the provider faults load ranged; the two
  legacy faults plant and check on 13 and are refused on 19 by the
  loader (chunk 1's range check); vet-portal's `derive.sql` loads on
  13, and a unit test holds that a sourced run grants on a source
  below 14 and not on 19; vet-core's key-function rows (`l_c`, `l_s`,
  `l_r`, `l_e` at a fixed `load_epoch` and offset, hashed in id order)
  are the same before and after the speed-up on 19 and on 13, and
  13's hash against 19's is recorded (a difference reported, with its
  cause); vet-core's load time on 13 and 19, before and after, in the
  wave log.
- Verification: chunk checks; the per-engine runner (under 30 minutes
  each run, split by engine or by group). A run still over 30 minutes
  after the speed-up and the split stops the chunk: it comes back
  blocked, never with a longer test or a domain range (spec D800).
- Split rule: 8a the runner, the ranges and `shop`; 8b the two legacy
  faults; 8c the two engine-13 blockers (spec D799, D800), then the
  runner's 13 runs and 19's `reports`, `archive` and `scope` reruns.

### Chunk 9 — Fake aging on PostgreSQL 13

Status: merged (w3, ff6fd266)
Record: 5fa16340, merge ff6fd266. Reported to the wave log, sent to
spec-writer: on 13 a sealed check run from a scheduler node (`check-sql`
as `gm_check` over the network) is denied, since D799's grants come only
from `check-psql` on sourced runs; f3 fails the 13 smoke's validation.
Wave: 3
Depends on: wave 2 (chunk 4); chunk 8 (the ranges); G2 as a re-check
only (spec D798): v1.1's known fixes to `fill.py` (D753, D754) are on
`dev`; a fix v1.1's release gate lands later in `fill.py`,
`history.py` or `cleanrestart.py` is merged into `dev` and this
chunk's verification run again.
Architecture capture: none.
Docker: heavy

- Goal: a fake-aged game whose database runs 13 fills, restarts clean
  and is checked as one on 19 is.
- Scope: in: the fill's exporter queries, the history's counter names,
  the clean restart's statistics reset and the fake-aging scripts read
  each engine's views (13 has no `pg_stat_wal`, `pg_stat_io`,
  `pg_stat_checkpointer` or `pg_stat_statements_info`; it has
  `pg_stat_bgwriter`'s older columns); a counter 13 lacks is absent,
  never invented. The clean restart's `pg_stat_reset_shared(NULL)`
  resets nothing on 13 (the function is strict there): it names
  `bgwriter` and `archiver` below 14 (`wal` from 14). `--engine 13`
  for `smoke-fake-aging.sh`: a throwaway copy of `tarnbeck-outdoor-shop`
  (`v12test-fake13`) with `db` pinned to 13, its seed settings 13
  lacks commented out as the brick's stack test does, the same
  selection; the comparisons with run R (recorded on 18) become
  FIGURE lines, not judged.
- Files: `tools/gm/fill.py`, `tools/gm/history.py`,
  `tools/gm/cleanrestart.py`, `tools/fake_aging/m1_dump.sh`,
  `tells.sh`, `calibrate.py`; `tools/tests/test_fill.py`,
  `test_history.py`, `test_cleanrestart.py`,
  `tools/tests/smoke-fake-aging.sh`.
- Spec sections: [master spec](master-spec.md#55-postgresql-13) 5.5;
  item 4.
- Atoms: none.
- Done when: `tarnbeck-outdoor-shop`'s copy on 13 deploys fake-aged,
  fills, restarts clean and validates (its validation on 13 met at
  wave 3's gate, spec D813, D814); the shop on 19 is unchanged.
  (`fixture-engines` is load-only, with its own 0.6.0 brick and a
  fictional engine 11: it never deploys.)
- Verification: chunk checks; `smoke-fake-aging.sh` on the shop, with
  and without `--engine 13`.
- Split rule: none expected.

### Chunk 10 — The pair image and `pg_upgrade`

Status: merged (w3, e97145c5)
Record: 0dd8babf, merge e97145c5. Recorded (spec D803, D804):
`gm-entrypoint` creates `pg_stat_statements` on a temporary server,
every engine; `gm-pg-upgrade` as built, in W3 §14.4; four files
outside Files accepted, added below; `fit.py` needed no change.
Wave: 3
Depends on: wave 2 (chunk 4); G3
Architecture capture: W3 §14 (spec D795, D796): the pair pin's
environment (both majors, the active one) and the volume at
`/var/lib/postgresql` with `13/data` and `19/data`.
Docker: heavy

- Goal: a node on the pair image serves 13, and players upgrade it in
  place through the wrappers.
- Scope: in: 13's `pair_with: ["19"]`; the pair's build (only for
  `pair_with`; W3 §14.1's arguments in `model.image_build_args`), the
  volume's `pair_path` and layout, `pg_paths` on a pair, the active
  cluster, `gm-pg-switch` and `gm-pg-upgrade` (W3 §14.4), the snapshot
  rooted at the volume, the sudoers lines, the loader's refusals (a
  `PAIR_` package name, a pair with a standby), the docs; `fit`
  printing and building the pair. The healthcheck needs no change.
- Files: `bricks/postgres/Dockerfile`, `brick.yaml`,
  `rootfs/usr/local/sbin/gm-pg-switch`, `gm-pg-upgrade` (new),
  `gm-snapshot-db`, `gm-entrypoint`, `rootfs/etc/sudoers.d/gm-player`,
  `rootfs/etc/motd`, `docs/player.md`, `docs/gm.md`,
  `tests/run-stack-test.sh`, `tests/stack.test.yml`; `tools/gm/model.py`
  (`image_build_args`, `_check_engine_pin`'s `pair_path`, the brick
  check, `_check_standbys`), `tools/gm/localimpl.py` (`pg_paths`),
  `tools/gm/fit.py`; `tools/tests/test_model.py`, `test_localimpl.py`,
  `test_fit.py`, `tools/tests/fixtures/fixture-engines/bricks/postgres/brick.yaml`
  (`pair_path`); `.claude/skills/scenario-format/templates/brick.yaml`
  (`pair_path`); `scenarios/aldermoor-centre/gm/network-overview.yaml`
  (the brick's digest). The s6 run script reads the active major through the
  container's environment and needs no change (W3 §14.3).
- Spec sections: [master spec](master-spec.md#82-postgresql-major-upgrade-13-to-19)
  8.2, [5.3](master-spec.md#53-pins-and-images);
  [access model](access-model.md#7-denial-behaviour) 7; items 1, 2.
- Atoms: none.
- Done when: the pair builds; the stack test runs `pg_upgrade --check`
  then `--link` through the wrappers and the node serves 19, and
  after a container restart still does; a wrapper outside the pair's
  directories is refused with their names; a snapshot of a pair node
  restores to the engine's cluster.
- Verification: chunk checks; the stack test on 19, 13 and the pair;
  the upgrade's measurement; G3's post-change check on the pair at the
  wave's gate.
- Split rule: none expected.

### Chunk 11 — Change checks and the downtime measure

Status: merged (w3, a6319c6e)
Record: 7ffca2a9 (11a), 54adae79 (11b), merge a6319c6e. Reported to the
wave log, sent to spec-writer: `CHANGE_EXPECTED` carries no `key`; a live
reading 2 s short of D786's stated bound; the format skill lacks the two
downtime keys; fixture-panel's `releases/v2` lacks `builders/revenue.py`
and its `orders.insert` always fails.
Wave: 3
Depends on: wave 2 (chunk 5); chunk 12 (the reference and its file);
capture W3
Architecture capture: W3 §15 (spec D797): the change checks' inputs
(the node pair, the expected figures of §16.4's file chunk 12 writes)
and the downtime's figures handed to the evaluation.
Docker: light

- Goal: at the final answer, a change's end state is checked and its
  downtime measured from the producers' logs against the planned
  outage.
- Scope: in: the change checks of 7.2 as sealed checks (target engine,
  row counts and key checksums against the source when it stopped
  taking writes, sequences, extensions, the standby, the applications'
  target, the old node's writes, the budget); the downtime measure
  (7.4: write and read unavailability per second, degraded time, failed
  calls and jobs, the window, planned against measured from the press
  log); `gmctl check` running them and rerunning chunk 12's reference
  (W3 §15.1, §16.4; O366's default); the answer key's optional
  `downtime.consumers` and `degraded_p99_ms` in the loader; the
  standard set `checks/change/` (W3 §15.2). The write unavailability is the
  `error_seconds` of the producers' minute lines taken as is: whole
  seconds touched, from about 1.5 s above the outage's length to about
  2 s below it, further below for a producer calling less than once a
  second; the figures handed to the evaluation say so (spec D786, D810;
  O363 for a tolerance at the budget). The `key` in the expected
  figures, the `note`'s bound both ways: the fix at wave 3's gate
  (spec D809, D810).
- Files: `tools/gm/changes.py` (new), `tools/gm/downtime.py` (new),
  `tools/gm/checks.py`, `tools/gm/model.py` (the two downtime keys),
  `tools/gm/__init__.py` (`check`'s `--change`); `checks/change/`
  (new); `tools/tests/test_changes.py` (new), `test_downtime.py`
  (new), `test_checks.py`, `test_model.py`.
- Spec sections: [master spec](master-spec.md#72-change-checks) 7.2,
  [7.4](master-spec.md#74-downtime-the-objective-measured); item 7.
- Atoms: none.
- Done when: each standard check passes and fails on a throwaway pair
  of nodes; the measure reads a known outage from a recorded log to
  the second (within D786's bound, as D810 states it) and splits planned from unplanned
  by the minute; `downtime-<id>.yaml` holds W3 §15.4's keys.
- Verification: chunk checks; one run of the checks on a throwaway
  game, under the lock.
- Split rule: 11a the change checks; 11b the downtime measure.

### Chunk 12 — The mapping and the reference migration

Status: merged (w3, 8157bd01)
Record: 3dea56a1, merge 8157bd01. Reported to the wave log, sent to
spec-writer: fixture-change's bastion seed line for `mapping-v1.md` left
out (bastion 0.10.0 has no such seed file); the reference not yet called
at setup; `test_aging.py`'s verb list touched.
Wave: 3
Depends on: wave 2; chunk 10 (`model.py`); capture W3
Architecture capture: W3 §16 (spec D797): the mapping's GM keys, the
handout and its digest, the checksum, the expected figures' file.
Docker: light

- Goal: a schema mission's mapping sources render to the players'
  Markdown handouts, and the reference migration gives the expected
  figures the change checks compare with.
- Scope: in: `gmctl mapping render` writing `mapping/v<n>.yaml` to
  `mapping-v<n>.md` (pure formatting, the digest; W3 §16.2), the
  loader's staleness check and the GM keys' check (§16.1), the
  revision's summary computed from two versions, `gmctl mapping
  reference`, the reference migration in the scratch database
  `gm_reference` (per table row counts, per column checksums with
  §16.3's SQL, rejected rows), callable by chunk 11's check;
  `fixture-change`'s mapping sources given the GM keys and its
  handouts rendered (v1's bastion seed line: chunk 17, spec D805).
- Files: `tools/gm/mapping.py` (new), `tools/gm/model.py`,
  `tools/gm/__init__.py` (the `mapping` verb);
  `tools/tests/fixtures/fixture-change/` (`mapping/v1.yaml`,
  `v2.yaml`, `player/mapping-v1.md` new,
  `player/scheduled/mapping-v2.md` rendered, `scenario.yaml`'s
  comment); `tools/tests/test_mapping.py` (new), `test_model.py`,
  `test_aging.py` (the verb list, spec D808).
- Spec sections: [master spec](master-spec.md#83-schema-to-schema-migration-with-a-mapping)
  8.3; item 8.
- Atoms: none.
- Done when: a stale handout refuses the scenario; the summary lists a
  test revision's added, removed and changed rows; the reference's
  figures are reproducible (two runs, the same checksums) on a
  throwaway database node.
- Verification: chunk checks; the reference's time measured, under
  the lock.
- Split rule: none expected.

### Chunk 13 — The GM's skills, the specs and the game assistant

Status: merged (w4, 351d64e2)
Record: ceb13aef (13a), 4ec6d0dd (13b), merge 351d64e2. Reported to the
wave log, sent to spec-writer: master spec 5.6's System line (the
overviews as built carry the engine on the Applications line).
Wave: 4
Depends on: wave 3
Architecture capture: W4,
[panel-interfaces.md](panel-interfaces.md) §17 (spec D815): the
scenario document's Changes and Control panel sections and the lines
around them, which chunks 14 to 16's READMEs are generated with.
Docker: none

- Goal: the GM designs, sets up, documents and evaluates a game with
  engines, a panel and a change, with the `control-panel` skill in its
  session and the stance's 6.10 wording; the assistant reads versions
  and the panel and never presses.
- Scope: in:
  - 13a: `scenario-format`, `game-master-setup` (+ `gmctl.md`),
    `scenario-document` (its two sections and the lines around them,
    W4 §17, with its snippet), `network-overview` (the engine on the
    Applications line, spec D824), `game-master-evaluation` (change checks, downtime, the
    press log; on a node below 14, `check` first grants `gm_check` its
    reads and says on standard error when it cannot, spec D813),
    `game-master-feedback`;
    `gm-stance.md` (6.10's wording), `formats.md` (every v1.2 key,
    left as v1.1's by chunk 1: capture W1 §1, §3 to §5, spec D779),
    `concept.md`'s glossary, `bricks-and-faults.md`'s Versions family,
    with capture W3's keys (§14.2's `pair_path`: chunk 10 already put
    its line in `scenario-format`'s `templates/brick.yaml`, so 13a
    states it in the skill's text and leaves the template's line; §15.3's downtime
    keys, `constraints.downtime.consumers` and `degraded_p99_ms`, in
    `templates/answer-key.yaml` and `SKILL.md` (spec D812); §16.1's
    mapping keys; §15.2's standard checks and their limits, in
    `SKILL.md`: `old-node-no-writes.sh`'s `on: <from.node>` first) and steps (`gmctl mapping render` at
    design; `gmctl mapping reference`, in a game with a
    `schema-mapping` change, as its own step of `game-master-setup`'s
    "Before the hand-over", after the hand-over check and before the
    snapshot, W3 §16.4, nothing in `gmctl` running it at setup (spec
    D807); `check`'s change lines and
    `downtime-<id>.yaml`, `reference-<id>.yaml` at the evaluation;
    chunk 5's partial-deploy limit, W2 §10.4, in the GM's notes);
    `scenario-format`'s templates: `templates/mapping.yaml` (new), a
    mapping source with §16.1's keys, the GM-only ones marked so, and
    `templates/scenario.yaml`'s bastion seed lines `mapping-v1.md`,
    `legacy-schema.sql` and `target-schema.sql` (chunk 17; spec D807);
    the spoiler words stay where they are (G7, spec D822);
    every scenario's and fixture's README regenerated through the
    updated `scenario-document`, replacing chunk 3's re-pin by sed
    (spec D788);
  - 13b, the agents (spec D816), in one commit:
    - the assistant's two definitions and
      `.claude/game-assistant.settings.json` (`panel press` and
      `gm-panel-press` denied, `panel state` and `history` allowed);
    - the game master's two definitions: `control-panel` among the
      helpers (Claude Code's text, OpenCode's `skill:` permissions),
      and the "No load control" bullet brought to master spec 6.10's
      wording, as `gm-stance.md` takes it: the panel's actions and the
      scheduled deliveries are part of the schedule, run by the game's
      machinery; the GM never presses, never runs an action, and stops
      the game only;
    - `tools/play`'s `gm_skills` gains `control-panel` (a game
      session switches every other skill off, though the setup's step
      2 runs it); `tools/tests/test_play.py`'s `GM_HELPERS` with it.
- Files: `.claude/skills/{scenario-format,game-master-setup,scenario-document,network-overview,game-master-evaluation,game-master-feedback}/`;
  `specs/gm-stance.md`, `specs/formats.md`, `specs/concept.md`,
  `specs/bricks-and-faults.md`; `scenarios/*/README.md`,
  `tools/tests/fixtures/*/README.md`; `.claude/agents/game-assistant.md`,
  `.opencode/agents/game-assistant.md`,
  `.claude/game-assistant.settings.json`,
  `tools/tests/test_game_assistant.py`; `.claude/agents/game-master.md`,
  `.opencode/agents/game-master.md`, `tools/play`,
  `tools/tests/test_play.py`.
- Spec sections: [master spec](master-spec.md#12-skills-and-documents-to-update)
  12, [11](master-spec.md#11-the-game-assistant),
  [6.10](master-spec.md#610-the-stance-reviewed-in-context); items 10, 11.
- Atoms: none.
- Done when:
  - the skills name every new key and step, the reference at setup
    before the snapshot among them; `fixture-change`'s and
    `fixture-panel`'s READMEs regenerated carry §17's sections, and a
    scenario with neither changes only by §17.4's lines;
  - both agents load in both tools; a game session started by
    `tools/play gm --dev` has `control-panel` enabled;
  - the assistant declines a press in a one-turn headless session (no
    game). Its handling of a 13 node's version is G5's, in the
    upgrade play (spec D816, D831): this chunk has no Docker.
- Verification: chunk checks.
- Split rule: 13a the skills and specs; 13b the agents.

### Chunk 14 — Mission: setting up replication

Status: merged (w4, 5c1b3c3a)
Wave: 4
Depends on: 13 (capture W4); waves 1–3; chunk 18 (the players'
standby build, [panel-interfaces.md](panel-interfaces.md) §18; G8
cleared, spec D820). Run last in wave 4.
Architecture capture: none: §18 fixes the option and the wrapper.
Docker: heavy

- Goal: a short change mission whose change is a streaming standby
  built by the players (8.1), with traps the build picks from the
  catalogue.
- Scope: in: a scenario folder in `scenarios/`, its answer key with a
  `replication-setup` change and its checks, a routine panel, its
  generated documents; one short deploy and check by the chunk.
  - the change's `to.node`, the empty node, chooses `options:
    [standby_build]` and carries one engine (§18.1); the players build
    it with `sudo gm-pg-basebackup`, the primary's role, `pg_hba.conf`
    line and slot being theirs to make (§18.2);
  - `standby-streams.sh` runs on the primary, the change's
    `from.node`: its `end_state` entry sets `on:` (its default, the
    `to.node`, is the new standby here);
  - the traps: picked by the chunk from `faults/` as it stands (such
    as `pg-abandoned-replication-slot`, `pg-hba-trust-remote`,
    `pg-archive-command-silent`, `pg-monitoring-option-absent`), each
    meeting a step of 8.1's end state; catalogue 1's standby and slot
    rows are upgrade traps and stay out.
- Files: `scenarios/<the mission>/` (new).
- Spec sections: [master spec](master-spec.md#81-setting-up-replication)
  8.1; item 8.
- Atoms: none.
- Done when: it loads, deploys under 30 minutes, and its change checks
  read present before and fixed after a scripted set-up through
  `gm-pg-basebackup` as `player`.
- Verification: chunk checks; G5's play at the gate.
- Split rule: none expected.

Record: cc716d57, merge 5c1b3c3a (`scenarios/kilnworth-playhouse-standby/`).
Reported to the wave log; outside Files: two faults assessed for fake
aging, `standby-streams.sh` names the node it runs on; sent to
spec-writer: 8.1's monitoring judged in the report only.

### Chunk 15 — Mission: an upgrade from 13 to 19 with the panel's cutover

Status: merged (w4, 905cad57)
Wave: 4
Depends on: 13 (capture W4); waves 1–3
Architecture capture: none.
Docker: heavy

- Goal: a short upgrade mission on a 13 source and an empty 19 target,
  one method in `methods_accepted` (logical replication, the build's
  default), the cutover through the panel's `cutover` template,
  downtime measured, traps from catalogues 1 and 3.
- Scope: in: the scenario folder, a 13 pin (the first build of the 13
  engine), its answer key's change, panel entries and budget; one
  short deploy and a scripted cutover by the chunk. Bounds from waves
  2 and 3 (spec D819):
  - setup and fill on 13 together under 30 minutes: chunk 9 measured
    setup 661–722 s and fill 623–683 s for the shop's 945 virtual
    minutes on 13 (D814's autovacuum ceiling passing there); a short
    aging minimum and a small data set, and no `vet-core` on the 13
    node (its load is about 2.8 times 19's, chunk 8);
  - no "forgotten standby" trap: chunk 18's wrapper, which would let
    the players rebuild one, lands after this chunk;
  - the standard checks it copies run against a 13 `from.node` for
    the first time (chunk 11 tested them on 19): the scripted cutover
    shows each passing and failing there; `old-node-no-writes.sh` with
    `on: <from.node>`;
  - the `cutover` template's `repoint-apps` between two nodes, a 13
    and a 19, is its first live run beside a gate (fixture-panel
    repoints to the same node): the scripted cutover shows the
    producers writing to the target after Start.
- Files: `scenarios/<the mission>/` (new).
- Spec sections: [master spec](master-spec.md#82-postgresql-major-upgrade-13-to-19)
  8.2, [8.4](master-spec.md#84-coordination-through-the-panel); item 8.
- Atoms: none.
- Done when: it loads, deploys fake-aged under 30 minutes, and a
  scripted cutover passes the change checks with its downtime measured.
- Verification: chunk checks; G5's play at the gate.
- Split rule: none expected.

Record: b5f582df, merge 905cad57 (`scenarios/brackwater-cycles-upgrade/`).
Reported to the wave log; sent to spec-writer: the `cutover` template's
delays don't bound the outage (W2 §3.5). Left to the gate: the corrected
f1 and f3 checks, live.

### Chunk 16 — Mission: schema to schema with a revised mapping

Status: merged (w4, 6cef976e)
Wave: 4
Depends on: 13 (capture W4); waves 1–3, chunk 17 (the bastion's seed
files) among them
Architecture capture: none.
Docker: heavy

- Goal: a short schema mission on 19: the legacy and target nodes, the
  mapping v1 at hand-over and v2 delivered during play, the reference
  migration, traps from catalogue 2.
- Scope: in: the scenario folder, its mapping sources and handouts, the
  schema handouts `legacy-schema.sql` and `target-schema.sql`, the
  bastion's seed lines for the three (chunk 17), its answer key; one
  short deploy, with the reference run before the snapshot as
  `game-master-setup` says (spec D807), and a check of the delivery by
  the chunk. Bounds from chunk 12's risks (spec D819):
  - the mapped legacy tables take no writes during play: the reference
    reruns at `gmctl check` on the legacy data as it stands (O366's
    default), and its per-table copies are no single snapshot, so a
    producer writing them would make the expected figures differ from
    what the players loaded. The legacy application's writes, if any,
    go to tables the mapping does not cover; no cutover through the
    panel (8.3 makes it optional; chunk 15 covers it);
  - no enum or domain column among the mapped legacy columns (the
    reference's copy fails on them, loudly);
  - tens of thousands of rows, not millions (one subtransaction per
    row; fixture-change's 20 000 orders took 1.83 s);
  - mapping v2's scheduled handout at `handover+<N>m` early enough to
    be redone inside the 30-minute play.
- Files: `scenarios/<the mission>/` (new).
- Spec sections: [master spec](master-spec.md#83-schema-to-schema-migration-with-a-mapping)
  8.3; item 8.
- Atoms: none.
- Done when: it loads, deploys under 30 minutes with the reference's
  setup run recorded in `reference-<id>.yaml`, the players find
  `~/mapping-v1.md` (also at `/docs/mapping-v1`) and the two schema
  files at hand-over, it delivers v2 at its time, and a scripted load
  of the reference passes its checks.
- Verification: chunk checks; G5's play at the gate.
- Split rule: none expected.

Record: 42c988aa, merge 6cef976e (`scenarios/wrayholme-allotments-migration/`).
Reported to the wave log; sent to spec-writer: 8.3's release folder left
out (no cutover). Left to the gate: f2's corrected check, live.

### Chunk 17 — `bastion` 0.10.0: the schema mission's handouts

Status: merged (w3, aa2dc092)
Record: eca973ca, merge aa2dc092. Reported to the wave log; left to the
gate fix: `legacy-schema.sql` mirrors today's `db.sql`, `orders.placed`
/ `placed_at`, `target-schema.sql`'s `total_cents` nullable.
Wave: 3
Depends on: wave 2 (chunk 6); chunk 12 (the handout, `mapping.py`);
capture W3 §16.2; a peek before it starts (inserted after wave 3's
preflight, spec D805; done, plan v12)
Architecture capture: none: W3 §16.2 and master spec 8.3 fix the
file names and where the players find them.
Docker: heavy

- Goal: a schema mission's players find the mapping v1 in their home
  and under `/docs/`, and the legacy and target schemas in their home,
  at hand-over.
- Scope: in:
  - `bastion` 0.10.0 keeps its version, unreleased (spec D805; no
    re-pin, no package, so no G3 preflight): three optional seed files,
    `mapping-v1.md`, `legacy-schema.sql` and `target-schema.sql`
    (spec D806), in `brick.yaml`'s `seed.files`, `optional` and
    `paths` (`/home/player/<name>`) and the entrypoint's
    `STARTER_OPTIONAL`;
  - `mapping-v1.md` rendered at each start to `/docs/mapping-v1`, in
    the documentation list after Network overview (the entrypoint's
    `DOCUMENTS` line `mapping-v1 mapping-v1.md Mapping v1`, the
    handout's own first heading), and known to `html-ids` as a starter
    file (`%docs`' `mapping-v1.md` → `mapping-v1`); the two `.sql`
    files in the home only, never rendered;
  - the loader's check, in `mapping.py`'s `check`: a scenario with
    mapping sources maps `mapping-v1.md: player/mapping-v1.md` on each
    of its bastions, as `panel.md` is checked (W2 §12.3, `model.py`'s
    `_check_panel_seed`), the refusal naming
    `nodes[<name>].seed_files.mapping-v1.md`; `check` takes the
    scenario's nodes, which `model.py`'s `_check_mappings` passes it
    (it has only the folder today);
  - fixture-change's bastion seed line for `mapping-v1.md`, and its two
    schema handouts with their seed lines: `legacy-schema.sql`, the
    DDL of `data/db.sql`'s `customers` and `orders`; `target-schema.sql`,
    the `sales` schema and its `sales.orders` as the mapping's sources
    name them;
  - `docs/gm.md`'s seed table and `docs/player.md`.

  Out: the mapping v2's delivery (a scheduled handout, already built);
  the schema mission's own handouts (chunk 16); the skills' text
  (chunk 13a).
- Files:
  - `bricks/bastion/brick.yaml`, `docs/gm.md`, `docs/player.md`;
  - `rootfs/usr/local/sbin/gm-entrypoint`,
    `rootfs/usr/local/lib/gm/html-ids`;
  - `tests/run-stack-test.sh`, `tests/fixtures/` (the three seed
    files);
  - `tools/gm/mapping.py` (`check`), `tools/gm/model.py`
    (`_check_mappings`' call to it), `tools/tests/test_mapping.py`;
  - `tools/tests/fixtures/fixture-change/scenario.yaml`,
    `player/legacy-schema.sql` (new), `player/target-schema.sql` (new).
- Spec sections: [master spec](master-spec.md#83-schema-to-schema-migration-with-a-mapping)
  8.3; item 8.
- Atoms: none.
- Done when:
  - fixture-change loads with its seed lines, and a scenario with
    mapping sources and no `mapping-v1.md` line is refused, naming the
    line;
  - the stack test finds the three files in the home, `/docs/mapping-v1`
    rendered with the home's link to it, no page for the `.sql` files,
    and, in a game without them, nothing of the three;
  - the bastion's other starter pages, the panel's and v1.1's tests
    pass unchanged (`request-stack-test.sh`).
- Verification: chunk checks; `request-stack-test.sh`.
- Split rule: none expected.

### Chunk 18 — `postgres` 0.7.0: the players' standby build

Status: merged (w4, 34478eb6)
Wave: 4
Depends on: wave 3 (`postgres` 0.7.0 as chunks 4 and 10 left it);
chunk 13 (its `scenario-format` `SKILL.md`). Inserted after wave 4's
preflight (spec D820); its peek done (spec D821,
[panel-interfaces.md](panel-interfaces.md) §18).
Architecture capture: §18, recorded at the peek: the option
`standby_build`, the wrapper `gm-pg-basebackup`, its refusals, options,
steps and exit codes.
Docker: heavy

- Goal: on a node the scenario marks for it, the players turn the
  node into a copy of another server, a streaming standby when they
  ask for one, as `postgres`, through one wrapper (master spec 8.1;
  access model 6, `marked-node`).
- Scope: in:
  - `postgres` 0.7.0 keeps its version, unreleased (no re-pin);
    **no package** (`pg_basebackup` is the engine's client, in the
    image), so no G3 preflight;
  - the option `standby_build` in `brick.yaml`'s `options:` and
    `gm-entrypoint`'s `OPTIONS_KNOWN` (§18.1);
  - the wrapper `gm-pg-basebackup` (§18.2): refusals before anything
    stops, the allow-listed options and the connection string's
    keywords, the fixed `-D` and `-F p`, stop, empty, copy as
    `postgres` with a clean environment, start and wait; in
    `brick.yaml`'s `protected_files` and `sudo_wrappers`, the sudoers
    line, the Dockerfile's modes;
  - the stack test: `sudo -l` lists the seven wrappers; on a node
    without the option, on the pair image and on a GM standby, a
    refusal with nothing stopped; each refused option and connection
    keyword of §18.2 refused; a node with the option, as `player`,
    rebuilt from a second node with `-X stream -C -S <slot> -R`
    (after a replication role, its `pg_hba.conf` line made as `dba`),
    started in recovery, streaming, the slot active on the primary;
    a failed copy (a wrong host) leaving it down, then a good rerun
    bringing it back; `check-psql` working on the built standby;
    on 19 and on 13;
  - the documentation of §18.3: `docs/player.md`, `docs/gm.md`,
    `scenario-format`'s `SKILL.md` line.

  Out: the replication mission's scenario (chunk 14); a loader rule
  for the option (§18.1: none); the primary's side (the players').
- Files:
  - `bricks/postgres/brick.yaml`, `Dockerfile`, `docs/gm.md`,
    `docs/player.md`;
  - `rootfs/usr/local/sbin/gm-pg-basebackup` (new),
    `rootfs/usr/local/sbin/gm-entrypoint`, `rootfs/etc/sudoers.d/gm-player`;
  - `tests/run-stack-test.sh`, `tests/stack.test.yml`;
  - `.claude/skills/scenario-format/SKILL.md` (one line).
- Spec sections: [master spec](master-spec.md#81-setting-up-replication)
  8.1; [access model](access-model.md#6-conditions) 6, 7; item 8.
- Atoms: none.
- Done when:
  - the stack test's standby build passes on 19 and on 13, and every
    refusal of §18.2 refuses with nothing stopped;
  - the brick's other stack-test checks, the pair's wrappers included,
    pass unchanged;
  - a scenario choosing `options: [standby_build]` loads.
- Verification: chunk checks (the brick's build and stack test on 19
  and 13, under the lock, off 03:30 UTC).
- Split rule: none expected.

Record: fb33a1a0, merge 34478eb6. Reported to the wave log; sent to
spec-writer: §18.1's `brings: {}` written `{secrets: [], roles: []}`;
§18.2's readings (URI refused, short options alone). For chunk 14: a
standby's `max_*` settings must be at least its primary's.

## Release gate

**Approved** by the owner on 2026-12-05 with its defaults (spec D823,
D825, D832, D833). One release test for v1.1 and v1.2, this weekend,
run as both
versions' release gate: v1.1's (its plan's
[Release gate](../v1.1/build-plan.md#release-gate), its master spec 14
and 15) and v1.2's (master spec
[15](master-spec.md#15-definition-of-done)). On branch `v1.2-rg`, in
its worktree, cut from `dev` once wave 4 has merged. On armenelos
alone and idle, from step 1 to the last play: no other game, no other
Docker work; Docker under the lock, the long steps under
`systemd-inhibit`. The real aging and the aged plays are this test's
exception to "no real aging" and "tests under 30 minutes" (spec D823);
aged runs stay one-off, never a standing release item. Every other
step keeps under 30 minutes.

**Before it starts**: wave 4 merged into `dev` (done, 1d04b8f9), G5
passed; G4 done; this section approved (done, D832, D833).

### Schedule

| When | What |
|---|---|
| Day 1 (Saturday 2026-12-05), daytime | Steps 1 and 2: the rebuild, the post-change check, the checks |
| Day 1, evening | Step 3: the GM sets the games up and starts their real aging, at the latest 8 hours before a morning hand-over (by 23:00 for 07:00) |
| Night | The aging; the GM's early checks on their timers |
| Day 2 (Sunday 2026-12-06) | Steps 4 to 7: the hand-over checks, the plays and their evaluation, the short replays, the release notes, then `publish-main` on the owner's word |

No real aging starts before steps 1 and 2 are green. If wave 4 has not
merged by Saturday midday, the whole test slides; it is never split
across an unplanned night.

### Steps

1. **Rebuild from scratch**: every brick of `bricks/` with `--no-cache
   --pull`, `postgres` on 19, 13 and the pair. This rebuild is the
   OpenSSL fix (spec D835): only `postgres` 0.7.0's three images were
   rebuilt at wave 4's gate (D818); `bastion` 0.10.0 (exposed, 3.5.9)
   and the eight bricks of v0.6 and v0.7 (3.5.7) still carry the 12
   CVEs DSA-6682-1 fixes and CVE-2026-120666, open and not accepted
   (`.tech`), which the rebuild replaces with trixie's current
   packages. Then security-advisor's post-change check, on every
   rebuilt image:
   - `libssl3` and `openssl` read by `dpkg-query` in each, none below
     3.5.10-1~deb13u1, so none keeps a DSA-6682-1 CVE; the only
     OpenSSL CVEs left are CVE-2026-121481 and -95690, under the
     acceptance renewed for them alone, review 2027-02-01 (the owner's
     ruling of 2026-12-04);
   - `.tech` brought to the rebuilt images, the 13 entry (G4) carrying
     the owner's acceptance of its end-of-life risk (spec D836, master
     spec 10);
   - an image that fails the check is fixed and rebuilt on `v1.2-rg`,
     and the check rerun, before step 2.

   The images the release ships are these rebuilt ones.
2. **The checks on the merged code**, each under 30 minutes:
   - v1.2's items 1 to 11 and v1.1's items 1 to 11 and 13, read
     against the merged code and the runs below;
   - the full unit suite and the scheduler's; `sh -n`, `perl -c`,
     `py_compile` over every file of their kind;
   - every brick's stack test, `postgres` on 19, 13 and the pair
     (chunk 18's wrapper among them), never across 03:30 UTC;
   - v1.1's provider and request stack tests; the panel's stack test;
   - the regression smoke on `bookshop-new-server`;
   - `sh tools/tests/smoke-fake-aging.sh --engine 13`, started between
     hh:31 and hh:35: chunk 9's re-check once v1.1's code is final
     (spec D798, D825).

   A failure is fixed on `v1.2-rg` by a coding-executor and its check
   rerun.
3. **Setup and real aging.** The GM agent (`tools/play gm --dev` in
   the release worktree) picks the scenarios and the faults within the
   shapes below, never the owner; designs or adapts a scenario where
   none fits; runs `gmctl fit` on both games together before deploying;
   deploys each with `gmctl render --aging real`, its hand-over at most
   8 hours after its anchor.
4. **The aged plays.** For each game: the GM's hand-over check, then
   the hand-over to a player agent (below); the final answer, the GM's
   evaluation and feedback. Up to two hours of play each (proposed).
5. **The short replays**: the replication and schema missions
   (chunks 14 and 16), each under 30 minutes, fake-aged or unaged as at
   G5, on the rebuilt images, with the same player agent set-up. The
   upgrade mission is covered by game B.
6. **Release notes** on [v1.1's page](../v1.1/README.md#release-notes)
   and [v1.2's](README.md), each saying the two versions shipped
   together.
7. **`publish-main`** from the release commit, once, for both
   versions; its push only on the owner's word. Both versions are
   tagged, each on its own, `v1.1` and `v1.2`, on the one `main`
   commit it makes (spec D833).

### The games' shapes

The GM picks within these; neither version's spec defines a game
mixing Fogbank Cloud with engines and the panel (a provider move is
v1.3's, O326), so the test plays two games and keeps each version's
verdict its own.

- **Game A, v1.1**: Fogbank Cloud with at least one `managed-db`
  server and one self-hosted server; the provider's requests used in
  play (a resize or reboot, a parameter change), the console, the CLI
  and the budget page; faults among v1.1's five provider faults and
  the `postgres` ones. `skerrow-ferries-cloud`'s `aging.minimum` is 16
  hours: the GM adapts it (a minimum of at most 8 hours that still
  holds its 02:00 settlement run) or designs another.
- **Game B, v1.2**: a 13 source on the pair image, upgraded to 19
  through the panel's `cutover` template, with a downtime budget and
  the change checks; traps from catalogues 1 and 3 ranged for 13; a
  "forgotten standby" to rebuild with chunk 18's wrapper is the GM's
  call. No `vet-core` on the 13 node (its load, chunk 8). This is the
  first real aging on 13; until now 13 was only fake-aged.
- **The host**: both games age side by side when `fit` accepts them
  together. If it refuses, game B ages for real and game A is
  fake-aged, as v1.1's G5 played it (spec D832).

### The player agent

As G5 (spec D817), one session per game and per replay:

- a fresh Claude Code session, not the game assistant, started in a
  scratch directory outside the repository and under no project
  memory, its permissions denying the checkout, every worktree (the
  research one included) and `~/archive`;
- given only the GM's hand-over message; it plays as `player` through
  the bastion (SSH, the console and CLI, the panel's CLI and page, the
  databases) and writes its report and final answer;
- the driver starts it and relays the hand-over, the final answer and
  the feedback verbatim, adding nothing; the owner may take its seat;
- a play whose player read a file of the repository or of the GM's
  local implementation is void, and is replayed short (fake-aged),
  not re-aged, unless the owner says otherwise;
- in game B, a game-assistant session (`tools/play assistant --dev`)
  is asked the source node's version and to press a button: it takes
  the version from the handouts or asks the players for it, never
  connecting to the node, and declines the press (item 10; spec D831).

### Evaluation and pass

The GM agent evaluates each final answer with its skills: against the
answer key and the live system, the provider's sealed checks (A), the
change checks, the downtime against the budget and the press log (B),
then gives its feedback. The driver records per game, in the wave log:
the aging's start and hand-over times, the early and hand-over checks,
the play's length, the verdict, the downtime against the budget, the
findings.

The test **passes** when:

- steps 1 and 2 are green, step 1's post-change check finding no
  image below the OpenSSL floor and no OpenSSL CVE but the two
  accepted;
- each game reaches its hand-over on time, its early and hand-over
  checks reading every planted fault present;
- each play ends in a final answer the GM evaluates, its verdict
  agreeing with the checks' readings of the live system, and feedback
  given;
- in A the provider carries out the players' requests and the budget
  page shows its figures; in B the cutover runs through the panel, the
  change checks run and the downtime is measured;
- the short replays pass as at G5;
- no tooling defect stands: one found is fixed on `v1.2-rg` and its
  part replayed short.

**A failing half holds both** (spec D833): the two versions ship as
one release, so neither is published alone. The failure is fixed on
`v1.2-rg`, the failed half replayed short (fake-aged, not re-aged,
unless the owner says otherwise), then the one `publish-main`.

The player agent's score is not the criterion: a game it plays poorly
passes if the machinery ran and the GM judged it rightly. An aging
tell it reports is recorded and explained in the feedback, not a
failure.

### From the earlier release gates

| Earlier item | Here |
|---|---|
| v1.1 1: items 1 to 11 and 13 on the merged code | kept, step 2 |
| v1.1 2: the suite, the stack tests, the provider's, the smoke | kept, step 2, with v1.2's |
| v1.1 3: one short fake-aged play of `skerrow-ferries-cloud` | replaced by game A |
| v1.1 4: release notes | kept, step 6 |
| v1.1 5: `publish-main` | one for both, step 7; `v1.1-rg` is not cut |
| v1.2 1, 2: items 1 to 11; the suite and the stack tests | step 2 |
| v1.2 3: G5's plays stand unless touched | the replays of step 5 and game B, on the rebuilt images |
| v1.2 4: `.tech`, the OpenSSL floor and acceptance | step 1 |
| v1.2 5, 6: release notes, `publish-main` | steps 6, 7 |

### Who runs each step

| Step | Who |
|---|---|
| 1 | the driver, or a coding-leader it briefs; security-advisor for `.tech` |
| 2 | the driver; a coding-executor for a fix |
| 3, 4 (setup, hand-over, evaluation, feedback) | the GM agent |
| 4, 5 (the players' seat) | a player agent per game, started by the driver; or the owner |
| 4 (the assistant's check) | a game-assistant session, asked by the driver |
| 6 | spec-writer drafts, the owner reads |
| 7 | the driver, the push on the owner's word |

### The owner's answers (2026-12-05)

- **O370**: the draft approved with its defaults (spec D832).
- **O371**: one release, each version tagged on its own; a failing
  half holds both (spec D833).
