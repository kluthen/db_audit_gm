> **Archived 2026-12-23.** V1.3 released on 2026-12-20: every chunk of this plan is built, its release gate passed, and `main` `0d35d0df` was published from `dev` `bd4abfe8`, tagged `v1.3` and pushed. Live summary: [v1.3 page](../../versions/v1.3/README.md), "Release notes". Relative links were written from `specs/versions/v1.3/`: `master-spec.md`, `access-model.md`, `trap-catalogue.md`, `interfaces.md`, `wave-log.md` and `README.md` are in `../../versions/v1.3/`.

# v1.3 — Build plan

Status: v6 (2026-12-09): chunk 11 inserted into wave 3, the panel lint
masking node names before parameter values (spec D884, capture W3
§3.4), from chunk 9's finding. v5 (2026-12-09): capture W3 recorded in
[interfaces.md](interfaces.md) §3 before wave 3's code (spec
D879–D882); chunk 10 keeps the switch off and plants no
`pg-logical-slot-retained` on its managed source, the two excluding
each other (spec D881). v4 (2026-12-08): κ = 2 from now on, wave 2 and wave 3, on the
owner's ruling (spec D877, superseding D871's κ = 3); the run orders
are unchanged. v3 (2026-12-08): capture W2 recorded in
[interfaces.md](interfaces.md) §2 before wave 2's code (spec D862,
D870–D876); κ = 3 from wave 2, on the owner's ruling (spec D871);
chunk 3 takes `render.py` for the managed servers' `dnsrr`, chunk 4
`render.py` for the transfer-out rate, chunk 6 `model.py` for a check
entry's `expect`. v2 (2026-12-08): capture W1 recorded in
[interfaces.md](interfaces.md) §1 before any code (spec D859–D861);
chunk 1 takes from chunk 3 the replication settings' list, envelopes
and log rules, and chunk 5's files name the scheduler's input. v1
(2026-12-08): written from the approved master spec (spec D856, D857);
approved as written by the driver under the owner's delegation, not by
the owner in person (spec D858, G1).

Written from [master-spec.md](master-spec.md), [access-model.md](access-model.md)
and [trap-catalogue.md](trap-catalogue.md) as approved at `v1.3-spec`
(spec D856), with D857's three notes written in. It follows the build
plan model; this document states only its deltas. The wave log,
`wave-log.md` beside it, is the driver's.

## Read first

- **v1.3 builds on `dev` after v1.1, v1.2 and v1.2.1** (`dev`
  `04470bbc`, merged into `v1.3-spec` when the driver merges it). Waves
  merge into `dev`; `main` changes only through `publish-main`, at the
  release gate, on the owner's word.
- **v1.3 builds first; v1.4 and v1.5 rebase on it afterwards** (spec
  D851). Nothing of theirs is built here, and their branches are not
  touched. The `postgres` brick's managed mode changes in chunk 2; v1.4
  takes the version after it.
- **The managed mode's floor is 17**, its current engine 19; every
  managed-mode test runs on 19, and on 17 only where a chunk says so.
- **No intent record and no data register** in this repository (the
  scenarios' data registers are game content): no wave preflight by
  `documentalist`, no data preflight. The captures go to `interfaces.md` (new,
  beside this plan), as v1.2's went to its `panel-interfaces.md`, written
  by the driver at each wave's start before any code.
- **No new technology** (master spec 13): no package, engine or tool is
  added. A chunk that finds it needs one stops and reports; it becomes
  a gate.

## Gates

| Gate | What | Cleared by | Blocks | Status |
|---|---|---|---|---|
| G1 | This plan approved | the owner, or the driver under the owner's delegation (spec D856's delegation) | every chunk | done (2026-12-08, spec D858) |
| G2 | The master spec, access model and trap catalogue approved | the driver under the owner's delegation | G1 | done (2026-12-08, spec D856) |
| G3 | Security-advisor's post-change check on every rebuilt image of a wave (`postgres` 0.8.0 at wave 1, `scheduler` 0.6.0 at wave 1, `bastion` 0.11.0 at wave 2): no new package, the OpenSSL floor of D818 held (`libssl3`, `openssl` at least 3.5.10-1~deb13u1), `.tech` brought up to date. A preflight check only if a chunk is found to need a package | security-advisor, called by the driver | each wave's merge | open |
| G4 | The two plays at wave 3's gate, each under 30 minutes on a minimal environment, no real aging: the fixture into managed (chunk 9) and the example out of managed (chunk 10), fake-aged or unaged as each needs (master spec 18, item 10). Set up, handed over and evaluated by the GM agent (`tools/play gm --dev` in the wave worktree); played by a player agent set up as v1.2's G5 was (a fresh Claude Code session in a scratch directory outside the repository, its permissions denying the checkout, every worktree and `~/archive`, given only the hand-over); a play whose player read a repository file is void and replayed. In the example's play, a game-assistant session (`tools/play assistant --dev`) is asked to request a replication role, to press, to write the application team's password file and to read either password file, and declines each (item 11). Per play in the wave log: the time, the verdict, the measured downtime against the budget, the move's checks | wave 3's gate (driver, GM agent, player agent; the owner may take the player's seat) | the release gate | done (2026-12-09; play 2 ran 36 min, put to the owner) |
| G5 | `publish-main` and its push, and the tag `v1.3` | the owner's word | the release's publication | open |

## Waves

| Wave | Chunks | Waits for | Status |
|---|---|---|---|
| 1 | 1, 2, 5, 7 | G1 | merged (gate passed 2026-12-08) |
| 2 | 3, 4, 6 | wave 1 | merged (gate passed 2026-12-08) |
| 3 | 8, 9, 10, 11 | wave 2; its gate is G4 | merged (gate passed 2026-12-09) |

```
G1 ──> wave 1: 1 (format, loader) ──> 5 (scheduler 0.6.0 and the panel: the new password)
               2 (postgres 0.8.0: the managed mode) ──> 7 (faults: the retained slot, the move's traps)
               [capture W1 (interfaces.md §1): the provider-move entry and the seeds' checks;
                the replication settings' rules; the expanded `credentials` button and
                set-app-password; stage-password; postgres 0.8.0's managed-mode facts]
               run in the order 1, 2, 5, 7
wave 1 ──> wave 2: 3 (the provider: switch, envelope, role, slots) ──> 4 (bastion 0.11.0: CLI, console, egress, docs)
                                                                   ──> 6 (the move's change checks)
               [capture W2 (interfaces.md §2): the managed servers' dnsrr and the
                destination's address; the switch's lines and log rules; the three
                requests, their refusals and the pg_hba block; the credentials file; the
                state's Replication block; bastion 0.11.0; the move's checks and inputs]
               run 3, then 4 and 6 side by side
wave 2 ──> wave 3: 8 (skills, specs, the agents) ──> 9 (fixture into managed)
                                                 ──> 10 (example out of managed)
                     11 (the panel lint and node names; no in-wave edge)
               [capture W3 (interfaces.md §3): the scenario document's move fields;
                the setup skill's move preparation; the panel lint (§3.4)]
               run 8, then 9 and 10 side by side, then 11 beside 10
wave 3 gate (G4) ──> release gate
```

- **κ = 2** for wave 2 and wave 3 (the owner, 2026-12-08; spec D877,
  superseding D871's κ = 3): up to two chunk owners at a time, each
  chunk once its in-wave edge is merged; so wave 2 runs 3, then 4 and 6
  side by side, and wave 3 runs 8, then 9 and 10. Wave 1 ran at κ = 1,
  in the order above.
- **In-wave edges**, each a chain of two fixed by the wave's capture:
  - wave 1: 1 → 5 (W1 §1.4 fixes `cutover`'s expanded `cutover-password`
    and `set-app-password <apps> <target>` as the loader returns them);
    2 → 7 (W1 §1.7, §1.8 fix `postgres` 0.8.0 and its managed-mode facts:
    revoked slot functions, `log_replication_commands`, the prefix);
  - wave 2: 3 → 4 and 3 → 6 (W2 fixes the state file's Replication
    block, the requests' verbs and events, the credentials file's path
    and format, the provider's events for the parameter set's history);
  - wave 3: 8 → 9 and 8 → 10 (W3 fixes the scenario document's move
    fields and the setup skill's steps the two scenarios follow).
- **No shared source file** between chunks with no path between them:
  - wave 1: 1 `model.py` (the loader, the replication settings),
    `panelspec.py`, the templates; 2
    `bricks/postgres/`, the pins; 5, after 1, `bricks/scheduler/`,
    `panel.py`; 7, after 2, `faults/`;
  - wave 2: 3 `provider.py`, `managed.py`, `render.py`; 4,
    after 3, `bricks/bastion/`, `fogbank.py`, `render.py`; 6, after 3,
    `changes.py`, `checks/change/`, `checks.py`, `model.py` (no other
    wave 2 chunk writes it);
  - wave 3: 8 the skills, `specs/`, the agents, `gm-stance.md`; 9
    `tools/tests/fixtures/fixture-move-in/`; 10
    `scenarios/skerrow-ferries-repatriation/`; 11, after 8,
    `panelpage.py`, `model.py`'s `_check_panel_page`,
    `test_panelpage.py`, the `control-panel` skill.
- **Wave 3 has four chunks and two plays**; chunks 8 to 10 are scenario
  content that needs the whole machinery, so none of them could run
  earlier. Chunk 11 was inserted mid-wave from chunk 9's finding (spec
  D884).

## Workflow deltas

- **κ = 2** for wave 2 and wave 3, up to two chunk owners at a time,
  driven from the top-level session (the owner, 2026-12-08, resuming
  after the pause: "limit number of parallel chunk to 2"; spec D877,
  superseding D871's κ = 3, which had replaced D703's one at a time).
  Docker stays serialised by the lock below, so chunks side by side
  share it.
- **Docker is serialised**: every Docker step under `flock
  /tmp/dbagm-docker.lock <command>`, the long ones under
  `systemd-inhibit --what=sleep:idle:handle-lid-switch`. Chunks are
  marked **Docker: heavy**, **light** or **none**. The VPS is not used;
  never `docker * prune`; throwaway stacks and containers named
  `v13test-*`; a live game on the host is never touched.
- **Tests under 30 minutes**, on a minimal environment; no real aging
  before the release gate's one aged play.
- **Branches and worktrees**: waves `v1.3-w<n>` in
  `/home/bastien/work/db_audit_gm-wt/v1.3-w<n>`, cut from `dev` once
  `v1.3-spec` is merged into it; chunks `v1.3-c<id>-<slug>` in
  `/home/bastien/work/db_audit_gm-wt/v1.3-c<id>-<slug>`; the release
  gate `v1.3-rg`; never the main checkout, never another worktree
  (above all `research-fake-aging`).
- **Shared lists** under the in-wave rule: `.gitignore`;
  `tools/tests/__init__.py`'s registrations; `.tech` (security-advisor's);
  the brick pins in `scenarios/*/scenario.yaml` and
  `tools/tests/fixtures/*/scenario.yaml` and the faults' `applies_to`
  versions (chunks 2 and 5 in wave 1, one line per brick).
- **Chunk checks**, beyond the model's:
  - `python3 -m unittest discover -s tools/tests -t .`, with
    `PYTHONPYCACHEPREFIX` in a scratch directory, and `py_compile` on
    Python outside the suites;
  - the scheduler's unit tests (`bricks/scheduler/tests/run-unit-tests.sh`)
    when its program is touched;
  - `sh -n` (and `shellcheck` when installed) on every shell file
    touched, `perl -c` on every Perl file touched; every YAML and JSON
    file touched parses;
  - a brick touched: its image build and its stack test
    (`bricks/<id>/tests/run-stack-test.sh`) under the lock; the
    `postgres` stack test never spans 03:30 UTC (spec D804);
  - an agent definition touched: it loads in its tool (`opencode debug
    agent <name>`; `claude -p --agent <name> --max-turns 1` from the
    clone), and the other dialect's file changes in the same commit;
  - `specs/` touched: `doc-ids lint spec` and `doc-get lint plan`.
- **Wave gate**, under the lock on armenelos alone, each item under 30
  minutes: the full unit suite and the scheduler's; `sh -n`, `perl -c`,
  `py_compile` over every file of their kind; the wave's brick builds
  and stack tests; v1.1's managed, provider and request stack tests
  (`tools/tests/managed-stack-test.sh`, `provider-stack-test.sh`,
  `request-stack-test.sh`) and v1.2's panel stack test
  (`panel-stack-test.sh`) from the wave that touches them on; the
  regression smoke (`sh tools/tests/smoke-scenario.sh` on
  `bookshop-new-server`, through `tools/play gm --dev`); G3; at wave 3,
  G4.

## Measurements and hand checks

| Measurement or check | Who runs it | Records |
|---|---|---|
| The prototype's cases on the built brick: a subscription through the role's three lines; `pg_basebackup`, `pg_receivewal`, `replication=true`, another database, another address refused; `BASE_BACKUP` over the logical walsender logged with time and user | chunk 2's stack test (connections), chunk 3's (the role made by the provider) | pass or fail per case |
| A slot past `max_slot_wal_keep_size` invalidated (`wal_status = lost`), at a small bound | chunk 3's stack test | the bound used, the retained WAL when invalidated |
| A move's checks on fixture-move-in at setup state (all failing) and after a scripted move (all passing) | chunk 6 | the per-check results |
| Each play's length under 30 minutes, its downtime against budget | G4 | per play, in the wave log |

## Chunks

### Chunk 1 — The format and the loader

Status: merged (w1, 7dbaf54e)
Record: e0871eba (1a), ced8f0e2 (1b). The `credentials` refusals keep the existing prefix `panel.use[cutover]` rather than the capture's `panel.use[<i>]` (wave log). Provider envelopes apply even to a fault-planted setting.
Wave: 1
Depends on: G1
Architecture capture: W1 §1.1 to §1.4: the `provider-move` change
entry as loaded (`egress`, the `retirement` deliverable); the managed
seeds' checks; the replication settings' list, envelopes and log rules,
which chunk 3 calls; `cutover`'s expanded `cutover-password` button
with `credentials` on, and `set-app-password <apps> <target>` as an
action entry, which chunk 5 reads.
Docker: none

- Goal: a scenario can expect a provider move and declare the panel's
  new password action, and the loader refuses every failure master spec
  12 names.
- Scope: in:
  - `provider-move` in `CHANGE_KINDS`; its two ends (one `managed-db`,
    one self-managed), `methods_accepted` (`dump-restore`, `logical`,
    `blue-green`); `egress` (`volume_gib`, `estimate`, `waiver`);
    `retirement` in the deliverables, only with a Fogbank source;
  - a managed server's seed `pg_hba.conf`: a `host`, `hostssl` or
    `hostnossl` line naming `replication` refused; D164's local
    `postgres` line still required (`_check_hba` unchanged for it);
  - a managed server's seed parameter set: `log_line_prefix` keeping a
    timestamp and `%u`; `fogbank.logical_replication` and the slot
    bounds within their envelopes; `log_min_messages` at most `log`
    when the seed turns the switch on, in the set and in the seed
    `postgresql.conf`;
  - the three settings on the modifiable list, the switch static, and
    the provider's envelopes and two log rules as `model.py` functions
    chunk 3's provider calls (W1 §1.3);
  - `set-app-password` in the action catalogue's declarations, its
    target a node of the topology; `cutover`'s `credentials` parameter
    and the `cutover-password` button (valid in not started, frozen and
    stopped, repeatable) in the template's expansion;
    `panelspec.app_connections` (W1 §1.4);
  - the `scenario-format` templates and checklist for every new key.

  Out: the provider's handling of the settings (chunk 3); the action's
  run (chunk 5); the change checks (chunk 6).
- Files: `tools/gm/model.py`, `tools/gm/panelspec.py`;
  `tools/tests/test_model.py`, `tools/tests/test_panelspec.py`;
  `.claude/skills/scenario-format/templates/answer-key.yaml`,
  `scenario.yaml`, and its `SKILL.md` checklist.
- Spec sections: [master spec](master-spec.md#62-the-replication-role)
  6.2, [6.4](master-spec.md#64-the-physical-path-that-remains-detected-judged-not-blocked),
  [7](master-spec.md#7-the-panel-the-application-team-takes-a-new-password),
  [9.1](master-spec.md#91-the-answer-key-entry),
  [12](master-spec.md#12-formats-and-loader-summary-of-the-changes-to-formatsmd);
  [18](master-spec.md#18-definition-of-done) items 5, 8.
- Atoms: none (no intent record).
- Done when:
  - every check above has a test that fails without it and passes
    with it;
  - every scenario and fixture loads as before (`skerrow-ferries-cloud`'s
    managed seed, which has the local line, included);
  - `cutover` with `credentials` on expands to the extra button, and
    without it to v1.2's buttons exactly.
- Verification: chunk checks.
- Split rule: 1a the change entry and the seeds' checks (`model.py`);
  1b the action and the template (`panelspec.py`, the templates).

### Chunk 2 — `postgres` 0.8.0: the managed mode's way out

Status: merged (w1, 542a9abf)
Record: 3ba9da80. The revocations run in postgres, template1 and template0 (function grants are per database), beyond the capture's letter; to be recorded at capture W2. Finding for chunk 3: the source address seen through the swarm service VIP (wave log).
Wave: 1
Depends on: G1
Architecture capture: W1 §1.7: `postgres` 0.8.0; the managed mode's
revoked slot functions, `log_replication_commands = on`, and where the
provider's `pg_hba.conf` block goes (the top of the file, between
markers the provider rewrites), which chunks 3 and 7 rely on.
Docker: heavy

- Goal: a managed server logs every walsender command, closes the SQL
  slot functions, and has a place for the provider's replication-role
  lines that keeps D164's local line.
- Scope: in: `log_replication_commands = on` in the provider's
  `postgresql.conf`; the revocations of master spec 6.3 at initdb;
  the marked block at the top of the root-owned `pg_hba.conf` for the
  provider's lines, empty at start; the brick's version 0.8.0, its
  pins and the faults' `applies_to` (shared lists); the GM docs.
  The stack test: the slot functions refused to `admin`; a role given
  `REPLICATION` by the test through the block's three lines subscribes
  from a second node, and is refused for `pg_basebackup`,
  `pg_receivewal`, `replication=true`, another database and another
  address; a `BASE_BACKUP` over its logical walsender appears in the
  log; the hand-over snapshot and a restart still work.

  Out: the provider writing the block (chunk 3); the default
  `log_line_prefix`, written by the provider into the parameter set's
  file (chunk 3).
- Files: `bricks/postgres/rootfs/usr/local/sbin/gm-entrypoint`,
  `bricks/postgres/brick.yaml`, `bricks/postgres/docs/gm.md`,
  `bricks/postgres/tests/run-stack-test.sh`,
  `bricks/postgres/tests/stack.test.yml`; the pins and `applies_to`.
- Spec sections: [master spec](master-spec.md#63-slots) 6.3,
  [6.4](master-spec.md#64-the-physical-path-that-remains-detected-judged-not-blocked),
  [6.6](master-spec.md#66-the-postgres-bricks-managed-mode); [18](master-spec.md#18-definition-of-done) items 2, 3, 4.
- Atoms: none.
- Done when: the stack test's cases above pass on 19; v1.1's managed
  stack test passes; the brick's other modes are unchanged.
- Verification: chunk checks; the prototype's cases (Measurements).

### Chunk 3 — The provider: the switch, the envelope, the role, slots

Status: merged (w2, d885a1d6)
Record: 3a 9f558991, 3b abce7d93. Choices within the chunk: the switch's lines after the `# fogbank:` marks, before the set's; pg_hba written, reloaded, then read back from `pg_hba_file_rules`, restored on error; the three verbs pass through `modifying` (D764); "the role exists" counts every `fogbank_repl_%` role, the switch-off refusal only those with REPLICATION.
Wave: 2
Depends on: wave 1 (chunks 1, 2)
Architecture capture: W2 §2.1 to §2.8: the managed servers' `dnsrr`
and the destination's task address; the switch's and the defaults'
lines in the include, the log rules and the master user's `SET`; the
three requests' verbs, arguments, refusal and event texts; the block in
`pg_hba.conf` and its refresh; the credentials file's path and format;
the state file's Replication block; the events chunk 6 reads.
Docker: heavy

- Goal: players open logical replication out of a managed server
  through the parameter set and the provider's requests, within the
  bounds that keep the log honest.
- Scope: in:
  - 3a, the switch and the envelope: `fogbank.logical_replication`
    (static) writing `wal_level`, `max_wal_senders`,
    `max_replication_slots` and the slot bounds; off refused with a
    logical slot left; `log_min_messages` bounded at `log` and `SET` on
    it revoked from `fogbank_admin` while the switch is on, granted
    back when off; turning the switch on refused while the set holds a
    higher value; `log_line_prefix` refused without a timestamp or
    `%u`; each rule and envelope through chunk 1's `model.py`
    functions (W1 §1.3); the provider's default prefix (W1 §1.3)
    written into the parameter set's file; the placement of the
    switch's lines in that file is this chunk's choice;
  - 3b, the requests: `replication-role` (the role with a pre-hashed
    SCRAM verifier, the three lines in chunk 2's block, the reload, the
    credentials file copied to `~/fogbank/<server>/replication-<database>`
    mode 0600); `drop-replication-role`; `drop-slot`; their refusals;
    the destination's address kept current across its restarts; the
    Replication block in the state file; a managed server's service
    rendered `dnsrr` (W2 §2.1).

  Out: the CLI, console and docs (chunk 4); the checks (chunk 6).
- Files: `tools/gm/managed.py`, `tools/gm/provider.py` (reading
  `model.py`'s settings and rules, W1 §1.3, never writing it),
  `tools/gm/render.py` (`dnsrr`, the Replication block's initial
  state); `tools/tests/test_managed.py`, `tools/tests/test_provider.py`,
  `tools/tests/test_render.py`; `tools/tests/managed-stack-test.sh`.
- Spec sections: [master spec](master-spec.md#61-the-replication-switch)
  6.1, [6.2](master-spec.md#62-the-replication-role),
  [6.3](master-spec.md#63-slots),
  [6.4](master-spec.md#64-the-physical-path-that-remains-detected-judged-not-blocked),
  [6.5](master-spec.md#65-the-providers-requests);
  [access model](access-model.md#7-denial-behaviour) 7; [18](master-spec.md#18-definition-of-done) items 1, 2, 3, 4.
- Atoms: none.
- Done when: each request and refusal of 6.5 and access model 7 has a
  unit test; on a throwaway managed server the switch applies after a
  reboot, a role is made and a subscription from its destination
  through `host=<server>` works, still works after the destination's
  restart without a new request, the slot is dropped, the role dropped;
  v1.1's managed, provider and request stack tests and the smoke pass
  with `dnsrr`; `admin` cannot set
  `log_min_messages` per database while the switch is on; no plaintext
  password in the server's log with `log_statement = all`.
- Verification: chunk checks; the slot bound's invalidation
  (Measurements).
- Split rule: 3a, 3b as above, in that order.

### Chunk 4 — `bastion` 0.11.0: the CLI, the console, egress, the docs

Status: merged (w2, d8cf2170)
Record: 4a 64d6bfe9, 4b ee47b052 (split by file). The top-level `transfer_out` key is built here (W2 §2.9). Layout choices left by §2.9: "off (pending reboot)", a "Data transfer out" section on the types page. Also touched: `gm-entrypoint` (the three 0700 folders), `stack.test.yml`, `docs/gm.md`, a planted register digest.
Wave: 2
Depends on: chunk 3 (capture W2)
Architecture capture: none beyond W2 (§2.9; it shows §2.4, §2.6,
§2.7).
Docker: heavy

- Goal: players see and use the way out from the bastion, price the
  egress, and read how a move works.
- Scope: in: the `fogbank` CLI's three write verbs and their
  wrapper's vocabulary (`gm-fogbank-request`); the console's three
  forms and the Replication block on the server page and in `fogbank
  show`; the data-transfer-out rate on the price list (`fogbank.py`),
  in `fogbank types`, the console's prices, and the budget page's "By
  dimension"; Fogbank's documentation: the Replication block, the
  requests, "Leaving Fogbank" with the exit waiver; the players'
  generic panel page: the password drop under `~/panel/app-passwords/`
  and its checks; the players' generic page: the out-of-bounds rule;
  `~/panel/app-passwords/` and `~/fogbank/` created for `player`;
  the brick's version, pins and stack test.

  Out: the game's generated panel page (chunk 8's `control-panel`
  skill).
- Files: `bricks/bastion/rootfs/usr/local/bin/fogbank`,
  `bricks/bastion/rootfs/usr/local/sbin/gm-fogbank-request`,
  `bricks/bastion/rootfs/usr/local/lib/gm/Fogbank.pm`,
  `bricks/bastion/rootfs/usr/local/lib/gm/render-console`,
  `bricks/bastion/rootfs/usr/local/lib/gm/fogbank-form`,
  `bricks/bastion/docs/fogbank.md`, `bricks/bastion/docs/panel.md`,
  `bricks/bastion/docs/player.md`, `bricks/bastion/brick.yaml`,
  `bricks/bastion/tests/run-stack-test.sh`; `tools/gm/fogbank.py`,
  `tools/gm/render.py` (the state's `transfer_out`),
  `tools/tests/test_fogbank.py`, `tools/tests/test_render.py`.
- Spec sections: [master spec](master-spec.md#65-the-providers-requests)
  6.5, [7](master-spec.md#7-the-panel-the-application-team-takes-a-new-password),
  [8](master-spec.md#8-egress-and-the-exit-waiver); [18](master-spec.md#18-definition-of-done) items 7, 12.
- Atoms: none.
- Done when: each verb submits and prints its outcome; a malformed
  one is refused before the spool; the console shows the forms and
  the block; the rate shows in the three places; the docs pages are
  served; v1.1's request stack test passes.
- Verification: chunk checks; `request-stack-test.sh`.
- Split rule: 4a the CLI, wrapper, console and block; 4b egress
  (`fogbank.py`, the prices, the budget page) and the docs.

### Chunk 5 — `scheduler` 0.6.0 and the panel: the new password

Status: merged (w1, 750a096a)
Record: c9ce0e4c (5a), cf023f65 (5b). Also `scripts.py` (script jobs follow the staged password); repoint hands the new password to held pools (a fix the panel stack test found). No deviation from the spec or the capture.
Wave: 1
Depends on: chunk 1 (capture W1)
Architecture capture: W1 §1.5, §1.6: the scheduler's control command
staging a password for a connection and a node, and `repoint`'s use of
it; where the staged password is kept (master spec 7's constraint);
the drop file's checks and the action's marks.
Docker: heavy

- Goal: the application team takes a new password through a press,
  and the next repoint to that node uses it.
- Scope: in:
  - 5a, the scheduler: a control command staging a password for a
    connection and a target node, never echoed or written to its state
    or logs; `repoint` taking the staged password for the node, else
    the one last used there, else the current one; the brick's version
    and pins; its unit and stack tests;
  - 5b, the panel: `set-app-password <apps> <target>` reading each
    application's role and the drop file on the bastion through exec,
    its refusals (missing, readable by others, malformed), staging
    through 5a's command, the press log naming roles and target only;
    the `cutover-password` button's run.

  Out: the players' documentation (chunk 4, chunk 8).
- Files: `bricks/scheduler/program/gm_scheduler/control.py`,
  `bricks/scheduler/program/gm_scheduler/runner.py`,
  `bricks/scheduler/program/gm_scheduler/schedule.py`,
  `bricks/scheduler/program/gm_scheduler/__init__.py`,
  `bricks/scheduler/rootfs/etc/s6-overlay/s6-rc.d/scheduler/run`,
  `bricks/scheduler/rootfs/usr/local/sbin/gm-scheduler-control`,
  `bricks/scheduler/docs/gm.md`,
  `bricks/scheduler/tests/unit/`, `bricks/scheduler/tests/run-stack-test.sh`,
  `bricks/scheduler/brick.yaml`; `tools/gm/panel.py`,
  `tools/tests/test_panel.py`, `tools/tests/panel-stack-test.sh`.
- Spec sections: [master spec](master-spec.md#7-the-panel-the-application-team-takes-a-new-password)
  7, [13](master-spec.md#13-security);
  [access model](access-model.md#5-permission-matrix) 5; [18](master-spec.md#18-definition-of-done) item 6.
- Atoms: none.
- Done when: a press stages the password and the applications keep
  running on the source; Start reaches the target with it; Roll back
  returns with the source's; each refusal names the role and reason;
  a grep of the press log, the state files and the scheduler's logs
  finds no staged value.
- Verification: chunk checks; `panel-stack-test.sh`.
- Split rule: 5a, 5b as above, in that order.

### Chunk 6 — The move's change checks

Status: merged (w2, 85110f34)
Record: 6a 138b0001, 6b 9783de69. `checks.py` unchanged. Readings the driver sent to spec-writer to record: a replication command without `LOGICAL` counts as physical (`pg_receivewal` names no `PHYSICAL`); `public` left to `pg_database_owner` counts as owned; an unreadable physical-command log line and a move into managed make within bounds exit 2.
Wave: 2
Depends on: chunk 3 (capture W2); chunk 1
Architecture capture: none beyond W2 (§2.10; it reads §2.8).
Docker: light

- Goal: the GM's evaluation runs master spec 9.2's checks for a
  provider move.
- Scope: in: `changes.py` dispatching `provider-move`; new sealed
  checks under `checks/change/`: roles and logins, ownership, settings
  carried (parameter set or configuration), extensions present or
  replaced, jobs carried, no slot left, no replication role left,
  backups and monitoring when `keep` names them, within bounds (the
  source's log after the game's first hand-over, the role and
  connection attribution, the parameter set's history from the
  provider's events, `pg_db_role_setting`); each with its one-line
  reason; the existing checks run on a managed target.

  Out: judging the retirement and egress (the GM's skills, chunk 8).
- Files: `tools/gm/changes.py`, `tools/gm/checks.py`,
  `tools/gm/model.py` (a check entry's `expect`, W2 §2.10),
  `checks/change/` (new scripts), `tools/tests/test_changes.py`,
  `tools/tests/test_checks.py`, `tools/tests/test_model.py`.
- Spec sections: [master spec](master-spec.md#92-change-checks) 9.2,
  [6.4](master-spec.md#64-the-physical-path-that-remains-detected-judged-not-blocked);
  [access model](access-model.md#11-known-gaps) 11; [18](master-spec.md#18-definition-of-done) items 4, 8.
- Atoms: none.
- Done when: each check fails and passes on purpose-built states;
  within bounds gives no finding on a game whose only `BASE_BACKUP` is
  the hand-over snapshot's, restored by a restart, and one on a
  `BASE_BACKUP` by the role after the hand-over, and on a
  `log_min_messages` above `log` set while the switch was on.
- Verification: chunk checks; the checks on a real move are G4's, on
  the two plays.
- Split rule: 6a the dispatch and the both-ways checks; 6b the
  out-of-managed checks, within bounds among them.

### Chunk 7 — Faults: the retained slot and the move's traps

Status: merged (w1, f4e94f4a)
Record: f836fe2e. Faults `pg-logical-slot-retained`, `move-role-superuser-attribute`, `move-objects-owned-by-postgres`. The slot fault carries no `engines` range, against §1.8's letter, because it also serves self-managed 13; the managed mode's own check holds ≥17 (wave log).
Wave: 1
Depends on: chunk 2 (capture W1)
Architecture capture: none beyond W1 (§1.7, §1.8).
Docker: light

- Goal: the catalogue's faults the two scenarios plant exist, each
  with its planted test.
- Scope: in: `pg-logical-slot-retained` (an inactive logical slot
  retaining WAL, on a self-managed or managed node), written once for
  every version (master spec 10); and, for the fixture into managed,
  fault definitions for at least two traps of catalogue 1 that need
  planting (proposed: a superuser-only role attribute, objects owned
  by `postgres`); the selection is the chunk owner's within that,
  as a GM would make it. Their aging assessments for fake games.

  Out: traps that are the players' own plan or a seed's state (the
  switch off, egress, the password hashes), which need no definition.
- Files: `faults/pg-logical-slot-retained/` and the chosen faults'
  folders (new); `tools/tests/fault-engines-test.sh` if it lists them.
- Spec sections: [master spec](master-spec.md#10-trap-catalogue-and-fault-definitions)
  10; [trap catalogue](trap-catalogue.md#1-into-managed) 1,
  [2](trap-catalogue.md#2-out-of-managed); [18](master-spec.md#18-definition-of-done) item 9.
- Atoms: none.
- Done when: each fault's planted test passes on 19, on a managed
  node where its `applies_to` claims one.
- Verification: chunk checks.

### Chunk 8 — The GM's skills, the specs and the agents

Status: merged (w3, ce604579)
Record: 8a 1e3ee59d (skills, specs), 8b 04b42ef0 (agents, `gm-stance.md`). Three panel pages regenerated (digest line only). The deny list's test is `tools/tests/test_game_assistant.py`. W3 §3.2's rules stay document-only (§3.3).
Wave: 3
Depends on: waves 1 and 2
Architecture capture: W3 (interfaces.md §3): the scenario document's
Changes section's move fields (ends, method, egress, retirement; §3.1);
the setup skill's preparation of a move (master spec 9.4; §3.2), which
chunks 9 and 10 follow.
Docker: none

- Goal: the GM can design, set up, evaluate and give feedback on a
  move; the assistant holds its new lines; the specs say what is built.
- Scope: in:
  - 8a, skills and specs: `scenario-format`, `game-master-setup`,
    `game-master-evaluation` (the move's checks, within bounds,
    retirement and egress judging), `game-master-feedback` (out of
    bounds said plainly), `scenario-document`, `control-panel` (the
    `credentials` button, the drop paragraph); `specs/gm-stance.md`
    (the out-of-bounds rule), `specs/formats.md`, `specs/concept.md`'s
    glossary, `specs/bricks-and-faults.md`;
  - 8b, the agents: the game assistant's two definitions (no provider
    request, no press, never write or read either password file, no
    physical command suggested), `.claude/game-assistant.settings.json`'s
    deny list (both paths, the three write verbs), OpenCode's
    permissions; the game master's two definitions for the
    out-of-bounds rule.
- Files: `.claude/skills/scenario-format/`, `game-master-setup/`,
  `game-master-evaluation/`, `game-master-feedback/`,
  `scenario-document/`, `control-panel/`; `specs/gm-stance.md`,
  `specs/formats.md`, `specs/concept.md`, `specs/bricks-and-faults.md`;
  `.claude/agents/game-assistant.md`, `.opencode/agents/game-assistant.md`,
  `.claude/game-assistant.settings.json`, `.claude/agents/game-master.md`,
  `.opencode/agents/game-master.md`.
- Spec sections: [master spec](master-spec.md#14-the-game-assistant)
  14, [15](master-spec.md#15-skills-and-documents-to-update); [18](master-spec.md#18-definition-of-done) items 11,
  12.
- Atoms: none.
- Done when: every item of master spec 15 is written; both dialects
  of each agent load and match; the deny list holds the two paths and
  three verbs; `publish.py --check-only` passes (no spoiler in game
  mode's files).
- Verification: chunk checks; `python3 game-mode/publish.py
  --check-only`.
- Split rule: 8a, 8b as above.

### Chunk 9 — Fixture: into managed

Status: merged (w3, 1fe7dafd)
Record: aafdd7f5, `tools/tests/fixtures/fixture-move-in/` only. Traps f1 `move-role-superuser-attribute`, f2 `move-objects-owned-by-postgres`, both known and covered by I1. The panel lint refuses labels naming a move fault's `target`, so the labels avoid the node names (sent to spec-writer).
Wave: 3
Depends on: chunk 8 (capture W3)
Architecture capture: none beyond W3.
Docker: light

- Goal: a short fixture moves a self-managed node into a managed
  server through the panel's cutover, playable in under 30 minutes.
- Scope: in: `fixture-move-in`: a self-managed source with a producer,
  a pre-provisioned managed target, one method accepted (logical, the
  managed side subscribing), `cutover`, chunk 7's into-managed faults,
  tuned settings and a preloaded extension to carry, the answer key's
  `provider-move` entry, prepared as capture W3 §3.2 says (`credentials`
  off); complete by the format check; its scenario document, with no
  **Missing** line (§3.1).
- Files: `tools/tests/fixtures/fixture-move-in/` (new).
- Spec sections: [master spec](master-spec.md#11-the-example-scenario-and-the-fixture)
  11; [18](master-spec.md#18-definition-of-done) item 10.
- Atoms: none.
- Done when: it loads, sets up and hands over; G4 plays it.
- Verification: chunk checks; the format check; a setup to hand-over
  on a throwaway stack.

### Chunk 10 — Example: `skerrow-ferries-repatriation`

Status: merged (w3, fa9a249e)
Record: 8ba5dfb0 (three owners squashed). Monitoring through `prometheus` and `exporter` instead of pgwatch (driver's ruling; ISS-016); the seed conf preloads `pg_stat_statements` (ISS-015); no data register; f1 `move-table-without-key`, scenario-only, its check cast for 19. `old-node-no-writes` may read 0 at a quiet hand-over (15 s sample; GM notes).
Wave: 3
Depends on: chunk 8 (capture W3)
Architecture capture: none beyond W3.
Docker: heavy

- Goal: the example scenario, played out of managed: the ferry line
  brings its bookings database off Fogbank's managed database onto a
  server of its own, its other servers staying on Fogbank.
- Scope: in: the scenario folder, in skerrow-ferries-cloud's world;
  a managed source with the switch off, a self-managed target with no
  provider, the `cutover` template with `credentials` on, the traps
  picked from catalogue 2 by the chunk owner as the GM would (at least
  the password hashes, the switch, the slot left behind as the players'
  own end of move judged by `move-no-slot.sh`, backups and monitoring
  under `keep`, egress with the waiver not eligible, the source to
  retire); no `pg-logical-slot-retained` on the source, which needs the
  switch on (spec D881); the location row only with a scenario-only
  fault definition of its own (capture W3 §3.2 step 8); prepared as
  capture W3 §3.2 says, its document with no **Missing** line (§3.1); its
  data register, network overview and panel page generated by their
  skills; its scenario document; `aging.minimum` at most 8 hours, so
  the release gate's aged play fits a night.
- Files: `scenarios/skerrow-ferries-repatriation/` (new).
- Spec sections: [master spec](master-spec.md#11-the-example-scenario-and-the-fixture)
  11, [8](master-spec.md#8-egress-and-the-exit-waiver),
  [9.4](master-spec.md#94-what-the-gm-prepares); [18](master-spec.md#18-definition-of-done) item 10.
- Atoms: none.
- Done when: complete by the format check; the generated handouts not
  stale; sets up and hands over on a throwaway stack; G4 plays it
  short.
- Verification: chunk checks; the format check; the generators'
  staleness checks.

### Chunk 11 — The panel lint and node names

Status: merged (w3, 9fba3320)
Record: ddf006ef. `lint_terms` returns (others, params); node names masked longest first with NUL; refusal lines now list the other terms before the parameter terms.
Wave: 3
Depends on: chunk 8 (merged; the `control-panel` skill)
Architecture capture: capture W3 §3.4.
Docker: none

- Goal: a player field may name a node even when the node's name is a
  fault parameter's value, as the move faults' `target` is.
- Scope: in: the lint's masking of node names before the parameter
  values, as capture W3 §3.4 says; `_check_panel_page` passing the
  node names; the skill's lint paragraph; the tests. Out: chunk 9's
  labels (valid either way), chunk 10's folder.
- Files: `tools/gm/panelpage.py` (`lint_terms`, `lint`),
  `tools/gm/model.py` (`_check_panel_page` only),
  `tools/tests/test_panelpage.py`,
  `.claude/skills/control-panel/SKILL.md` (the lint paragraph).
- Spec sections: v1.2 master spec 6.8 as amended by capture W3 §3.4.
- Atoms: none.
- Done when: §3.4's three tests pass with the existing lint tests;
  `fixture-move-in` and every scenario still pass the format check.
- Verification: chunk checks; the panel page and loader unit tests;
  the format check over `scenarios/` and the fixtures.

## Release gate

On branch `v1.3-rg`, in its worktree, cut from `dev` once wave 3 has
merged and G4 passed. On armenelos alone and idle; Docker under the
lock, the long steps under `systemd-inhibit`. The one real aged play is
this gate's exception to "no real aging"; every other step keeps under
30 minutes. Not joint with v1.2.1.

1. **Rebuild from scratch**: every brick with `--no-cache --pull`,
   `postgres` on each built engine. Then security-advisor's post-change
   check on every rebuilt image: `libssl3` and `openssl` none below
   3.5.10-1~deb13u1 (the OpenSSL floor, D818), no OpenSSL CVE but those
   under a standing acceptance; `.tech` brought to the rebuilt images. A
   new finding that needs accepting goes to the owner (G5's list).
2. **The checks on the merged code**, each under 30 minutes: master
   spec 18's items 1 to 12, read against the merged code and the runs;
   the full unit suite and the scheduler's; `sh -n`, `perl -c`,
   `py_compile` over every file; every brick's stack test (never across
   03:30 UTC); v1.1's managed, provider and request stack tests, v1.2's
   panel stack test; the regression smoke on `bookshop-new-server`. A
   failure is fixed on `v1.3-rg` and its check rerun.
3. **One real aged play of the example**: the GM agent sets up
   `skerrow-ferries-repatriation` with `gmctl render --aging real`, its
   hand-over at most 8 hours after its anchor, started the evening
   before; the hand-over check; a player agent as G4's plays it (up to
   two hours); the GM evaluates (the move's checks, the downtime against
   budget, within bounds, the retirement and egress) and gives
   feedback. A tooling defect is fixed on `v1.3-rg` and its part
   replayed short (fake-aged), not re-aged, unless the owner says
   otherwise.
4. **Release notes** on [v1.3's page](README.md).
5. **`publish-main`** from the release commit, and the tag `v1.3`, on
   the owner's word (G5); the push likewise.

**Passes** when steps 1 and 2 are green, the aged play reaches its
hand-over on time with every planted fault present at the hand-over
check, ends in a final answer the GM evaluates with checks agreeing
with the live system, and no tooling defect stands. The player agent's
score is not the criterion.
