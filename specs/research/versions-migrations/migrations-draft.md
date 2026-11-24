# Migration missions: draft

Status: draft v2 (research, 2026-11-24). The owner accepted every
VM-Q's recommended answer on 2026-11-24, VM-Q15 replaced by a control
panel (§6.3). These are rulings on the research branch, not yet in the
main registers. VM-Q19 (an Abort button) is still open. What the VM-Q
answers settle here is settled. The rest stays `(proposed)` unless it
restates a decision of record (D9, D48, D117, D126, D131, D250, D269,
D272, D333, D396, D47) or the owner's direction of 2026-11-24 (quoted).
Questions are in [open-questions.md](open-questions.md). Evidence is in [log.md](log.md):
L1 is the game's code, L2 the upstream facts. The version model this
builds on is [versions-draft.md](versions-draft.md): an engine is a
version of a brick's tool, pinned per node (`engine: "13"`).

The owner (2026-11-24): "i want to add new missions to the game:
migration (for example from one version to a newer one, from one
database provider to another (let's say we add mysql to the bricks for
this)." Then, the same day: "migration, upgrade and such should also
come in with the objective to reduce down time to a maximum", and
"maybe synchronization with a 'dev team' to ensure the backend is
updated in sync (the dev team being contacted by the GM)". D272 already
lists major-version upgrades, hotfixes, moving providers and setting up
replication as v1.0-to-v2 exercises.

## 1. Recommendation in short

- **A migration is a requested change, not a complaint.** Today every
  issue asks the players to *report*, *propose*, *fix* or *improve*
  something wrong (D9). A migration asks them to carry out a change on a
  system that may be healthy. Proposed: a fifth expected resolution,
  **`change`**, with a `change:` entry in the answer key: the goal, the
  constraints, the end-state checks and the deliverables (§4).
- **A migration mission is a scenario whose central issue is a
  `change`** (proposed term; VM-Q8). It keeps everything an audit has:
  the aging, the story, the hidden faults, the final answer. The traps
  are ordinary fault instances, planted to make the change go wrong for
  a team that skips its checks.
- **Downtime is the objective, measured, never declared** (owner
  direction; §3). Every mission has a downtime budget; the evaluation
  reads the actual write unavailability, the failed queries and the
  lost data from the producers' own logs and the end state.
- **The target is pre-provisioned** (proposed). The players never spawn
  a node: "the new server has been racked" is a node of the topology,
  running the target engine, empty. Spawning waits for the fictional
  provider (D269, D205; the fake-cloud draft's §6, "not in the first
  cut"). Every step of the migration is the players'.
- **Four mission kinds**, each with a trap catalogue:
  - PostgreSQL major upgrade (§7): in place with `pg_upgrade`, dump and
    restore, logical replication, blue/green through the pooler;
  - **schema-to-schema migration with a mapping** (§8): a legacy schema,
    a target schema and a mapping workbook, a revised mapping arriving
    mid-game;
  - cross-engine, MySQL to PostgreSQL first (§9), with a `mysql` brick
    family (versions-draft §7);
  - moving providers (§10), once the fake cloud's managed database
    exists.
- **The dev team is a control panel, not the GM talking** (owner
  ruling on VM-Q15, 2026-11-24; §6). The players press one button per
  step of the procedure on a panel on the bastion's web front: ready,
  executing, done, plus abort (recommended, VM-Q19). Each press
  triggers the backend side's procedure for that step, as the mission
  defines it. There is no free text. The GM agent stays "stop only";
  the panel is game machinery, and the in-play procedures it runs
  amend D117 and D131 for `change` missions (§6.4).

## 2. What the players are asked

A mission's issue reads as a customer's request, with its constraints
in the story's words. Examples (illustrative; the places are the
game's own fictional ones):

- "`records` runs PostgreSQL 13, out of support for a year. Move it to
  19, our standard. Keep the shop's downtime as short as you can; five
  minutes is the most we can accept, between 14:00 and 15:00. The
  standby must still be there afterwards, and the nightly reports must
  run tonight."
- "The practice-management system's old schema is being replaced. The
  new schema is installed on `pms-new`, empty. Here are both schemas and
  the mapping the analysts wrote. Migrate the data, tell us what you
  could not map, and coordinate the switch with the application team."
- "The old booking system runs on MySQL. Move its database onto
  `clinic-pg` and switch the booking application over with the
  application team."

What the players hand in (proposed):

1. **The plan**, in the report: the method chosen and why, the
   pre-checks run and what they found, the runbook, the rollback plan,
   how the result is verified, and the expected downtime.
2. **The change itself**, done on the live system within the window.
3. **The execution report**: what ran when, the row counts, the
   rejects, the measured downtime as they saw it.
4. **The open questions for the customer**: what the mapping or the
   story left undecided, and what they assumed.
5. **The findings**: the traps they met and what they did about them,
   and anything else they saw, as in an audit.

A mission may also be **plan-only** (`propose` on the change; VM-Q10):
"we want to upgrade next quarter; tell us how and what will break." It
is cheaper to build (no target node, no pair image) and judged on the
report alone, as a register fault's *propose* is (D333).

## 3. Downtime as the objective

**Owner direction (2026-11-24)**: "migration, upgrade and such should
also come in with the objective to reduce down time to a maximum." Every
mission carries a downtime budget (the most the customer accepts) and
the objective to stay well under it.

### 3.1 What is measured (proposed)

| Measure | Read from | Resolution |
|---|---|---|
| **Write unavailability**: minutes in which the migrated database's producers saw errors | each producer node's scheduler log: `summary minute=... calls=N errors=N` every minute, and one `key ... errors=N p99_ms=x` line per key (bricks/scheduler/docs/gm.md, around :703; log.md L1) | one minute |
| **Degraded minutes**: no errors, but latency far above the baseline | the same `key` lines' `p95_ms`/`p99_ms` against the scenario's tolerance | one minute |
| **Failed queries** | the sum of `errors=` over the window; the jobs' `run ... status=error sqlstate=S` lines | per call |
| **Read unavailability** | the consumers' logs, as above | one minute |
| **Lost writes** | the end state: every row the source had accepted when it stopped taking writes is in the target (a change check); and no producer write succeeded on the old node after the cutover (a split brain, every such row lost) | per row |
| **The window** | the cutover's first and last error minutes against the window in scenario time | one minute |

- **A pooler's `PAUSE` turns errors into waiting**: clients queue
  instead of failing, so a blue/green cutover through PgBouncer shows as
  a latency spike, not as errors. That is why degraded minutes are
  counted apart, and why a pooler cutover is the best answer where it
  fits.
- **A one-minute resolution is coarse** for a cutover of a few seconds.
  Proposed: the scheduler adds a per-second error count to its
  per-minute line (`errors_by_second=` or a first/last error instant),
  a small scheduler change, so a 10-second cutover is told from a
  50-second one (VM-Q16).
- **The players read the same logs**: they can measure their own
  downtime and report it; the GM compares their figure with its own.

### 3.2 Strategies to weigh

| Strategy | Write outage | Needs | Where it fails |
|---|---|---|---|
| Dump and restore | the whole dump and restore | nothing | anything but a generous budget |
| `pg_upgrade --link` (or `--swap`, 18+ target) | the stop, the upgrade, the start: seconds to a minute on game-sized data | the pair image (§7.1) | no rollback once the new server starts; the standby rebuilt afterwards |
| Logical replication, then a cutover | seconds: stop writes, sync sequences, repoint | a target node; replica identities; `wal_level = logical` (a restart) | tables without a key, large objects, DDL during the sync |
| **Blue/green through the pooler** | close to none: `PAUSE`, repoint, `RESUME`, clients wait | a pooler in front, and a synced target (logical) | a client that bypasses the pooler; a pooler-only cutover with no sync |
| Dual write by the application | none, in theory | the dev team's release (§6) | divergence between the two copies; out of reach of the DBA alone |

The game's data is small (the `postgres` brick reserves 2.25G of disk
per node), so dump and restore is fast here too. A budget that makes
the methods differ has to be tight (a minute, or "no failed write"),
and the story says why. The GM's design records the best achievable
figure for the scenario (proposed), so the feedback can say "a pooler
cutover would have shown no error at all".

### 3.3 How it is judged (proposed)

- Over budget: the change misses a constraint, as a failed change
  check does; the feedback says where the time went.
- Within budget: credited; the closer to the scenario's best figure,
  the better, said in the feedback, not scored against other methods.
- Lost writes: the change failed, whatever the downtime.

## 4. The `change` resolution and the answer key (proposed)

An issue with `resolution: change` covers zero or more fault instances
(the traps it meets) and names a change entry of the answer key:

```yaml
# gm/answer-key.yaml (sketch)
changes:
  - id: upgrade-records
    issue: upgrade-to-19            # the issue of scenario.yaml
    kind: pg-major-upgrade          # pg-major-upgrade | schema-mapping | cross-engine | provider-move | replication-setup | hotfix
    from: {node: records, engine: "13"}
    to:   {node: records, engine: "19"}          # in place; or {node: records-new, engine: "19"}
    methods_accepted: [pg_upgrade, dump-restore, logical, blue-green]
    constraints:
      window: {from: "14:00", to: "15:00"}       # scenario time
      downtime: {budget: 5m, best: 0m, producers: [shop-orders, shop-web]}   # §3
      data_loss: none
      keep: [standby, reports]                   # what must still work after
    end_state:                                   # change checks, sealed, run at the final answer
      - checks/engine-is-19.sh
      - checks/rows-match.sh
      - checks/sequences-ahead.sh
      - checks/standby-streaming.sh
      - checks/apps-on-target.sh
      - checks/downtime.sh                       # reads the producers' logs (§3.1)
    panel:                                       # §6.3; absent: no backend coordination
      ready:     {triggers: [freeze-releases],                   valid_when: [checks/target-loaded.sh]}
      executing: {triggers: [app-maintenance-on],                valid_when: [checks/subscription-caught-up.sh]}
      done:      {triggers: [repoint-app records-new, app-maintenance-off], valid_when: [checks/rows-match.sh]}
      abort:     {triggers: [repoint-app records, app-maintenance-off, unfreeze-releases]}
    deliverables: [plan, rollback, execution-report, open-questions]   # judged on the report
    acceptable: >-
      any accepted method within the window and the downtime budget, no
      lost write; the plan names its pre-checks and its rollback
```

- **Change checks** are sealed checks of a new kind (proposed): each
  judges one property of the end state, with the exit codes of today's
  sealed checks (D43, D124) and its one-line reason for the feedback.
  Typical ones: the target runs the target engine; every table's row
  count and a checksum of its key columns match the source as it stood
  when it stopped taking writes; every sequence is ahead of its
  column's maximum; extensions are at the target's version; the standby
  streams from the new primary; the applications reach the target; the
  old node takes no more writes; the downtime is within budget.
- **Methods are not graded against each other** (proposed). The GM
  accepts any method in `methods_accepted` that meets the constraints;
  the feedback says what the others would have cost. A method left out
  of `methods_accepted` is one the story rules out (no disk for a copy,
  a zero-error budget), so the plan should have seen it.
- **The difficulty score**. Today it is the number of fault instances
  (D120, D134). A change is no fault instance. Proposed: a change counts
  as three toward the score, its traps one each, so a "normal" mission
  (10) is one change, a handful of traps and two or three hidden audit
  faults (VM-Q9).
- **The scenario document** gains a "Changes" section beside the answer
  key's faults (the `scenario-document` skill's template).
- **Restarts.** A game restart (D126) returns to the hand-over snapshot:
  the old engine, the target empty. It is also the players' last-resort
  rollback, at the cost the restart path already states.

## 5. What the GM plants and prepares

- **The source**: the node at the old engine (or the legacy schema, or
  MySQL), loaded and aged as any database node.
- **The target**, when the method needs one: a node at the target
  engine, empty, sized to hold the data with the aging's growth. For an
  in-place mission, the source node runs the pair image instead (§7.1).
- **The cutover point**: how the applications reach the database.
  - Through a **pooler**: the producers connect through a `pgbouncer`
    node, and the cutover is `PAUSE`, edit `[databases]` in
    `pgbouncer.ini`, `RELOAD`, `RESUME`. `pgbouncer.ini` is already
    player-writable on a fixable node (bricks/pgbouncer/brick.yaml,
    `writable_paths`). PostgreSQL to PostgreSQL only.
  - Through **the application's connection setting**: a scheduler
    node's connections are in `schedule.yaml`, hidden from the players
    (log.md L1). In a mission they belong to the dev team (§6), which
    repoints them when the players press the panel's button for that
    step. Needed for cross-engine and schema missions, where no pooler
    can switch.
- **The traps**: fault instances from the catalogues below, picked by
  the GM for the scenario (never by the owner; the catalogues are the
  specs' part). A trap is *known* when the issue warns of it ("the last
  attempt failed on the reporting extension"), *hidden* otherwise.
- **The other estate**: what depends on the migrated database (the
  standby, the reports, the monitoring, the backups, the data register's
  locations, the network overview's entries). A mission is realistic
  when forgetting one of them shows after the cutover.

## 6. The dev team

**Owner idea (2026-11-24)**: "maybe synchronization with a 'dev team' to
ensure the backend is updated in sync (the dev team being contacted by
the GM)."

### 6.1 Why a migration needs one

The dev team owns the applications: the producers' and consumers'
queries, the scheduler's jobs, the transformer scripts. A real cutover
is coordinated with it: a window announced, a code freeze, the
application changes (new column names, a new connection string, the
PostgreSQL release of a MySQL application), a go/no-go, and a rollback
agreed. Without it, the desync is the classic failure:

- the application still writes the old column names after the schema
  cutover, and every write fails;
- the connection string is not repointed, and the application keeps
  writing to the old node, whose rows are then lost;
- the release goes out before the data is there, and reads come back
  empty.

Each of these is visible in the producers' logs and counts in the
downtime and lost writes (§3).

### 6.2 The tension with the GM's stance

[gm-stance.md](../../gm-stance.md), "During the game", holds four rules
this meets:

- **Stop only**: on the players' request the GM takes no action but
  stopping the game.
- **The report is the only interaction**: the GM does not converse with
  the players mid-game (D18).
- **No events outside the schedule** (D117, D131): nobody touches the
  load during a game; timeline changes are written at design time and
  happen during the aging.
- **Customer interaction** (the GM answering in character) is a future
  idea, beyond v1.0 (D48).

A GM agent that plays the dev team breaks the first two and is D48.

### 6.3 The control panel (owner ruling, VM-Q15)

The owner, 2026-11-24, on the draft's scripted mailbox: "i believe
simplified communication would be even easier (a control pannel with
distinct button to notify our readiness, execution and end of
procedure from our side, and triggering whatever procedure need to be
done on the backend side) ?" Ruled: a control panel replaces the
mailbox. The details below are proposed.

**The buttons**, the same on every `change` mission:

| Button | The players say | The backend's procedure (examples; the mission defines it) |
|---|---|---|
| **Ready** | "we are prepared; get ready on your side" | freeze the application's releases; drain a queue; stage the release |
| **Executing** | "the cutover has started" | put the application in maintenance (writes refused, or held); stop a job |
| **Done** | "our side is finished" | repoint the application's connection; deploy the release (the new column names, the PostgreSQL release); leave maintenance; lift the freeze |
| **Abort** (recommended, VM-Q19) | "we are rolling back" | undo what Ready and Executing did: point back at the old node, the old release, leave maintenance, lift the freeze |

- **Why Abort** (proposed): a real cutover has a no-go. Without the
  button, players who press Executing and then find the target wrong
  cannot get the application back onto the old side, so every failed
  cutover becomes the backend's desync rather than a rollback they
  chose. Abort is valid after Ready and before Done; it returns the
  panel to its first state, so Ready can be pressed again. After Done
  there is no Abort: rolling back a finished cutover is a migration of
  its own. Four buttons is the minimum that covers a go and a no-go.
- **No other input**: no free text, no request types, no parameters.
  What each press does is the mission's, fixed at design time.
- **Order is enforced, readiness is not** (proposed). The panel greys
  out a button pressed out of order (Executing before Ready, Done
  before Executing). It never checks whether the players' side is
  really ready: pressing Executing before the target is in sync is
  allowed, and its consequence (lost writes, failed reads) is the
  lesson. Each button's `valid_when` checks (answer key, §4) run
  GM-side at the press and are recorded, never shown to the players.
- **Where**: a **Change** section on the bastion's home page, beside
  its existing sections (Sites, Access, the starter pack), present only
  in a game whose scenario has a `change` with a `panel:`; the page at
  `/change/`, behind the tools password like the rest of the front
  (`change` joins `docs`, `reports` and `status` among the paths a
  `web_routes` entry may not take). It shows the four buttons, the
  current step, and the history of presses with their times in the
  customer's time zone (D129) and the backend's acknowledgement ("the
  application is in maintenance since 14:12").
- **How a press travels**: the same path as the fake cloud's console
  forms (fake-cloud draft §2, §8): a small handler behind nginx writes
  the press to a spool on the bastion; a GM-side loop pulls it through
  the exec verb, runs the mission's procedure, and writes the step and
  its time back for the page. Built once, it serves both the provider's
  console and this panel. No new door into the infrastructure plane.
- **What the procedures act on**: the scheduler nodes the dev team owns
  (switch a node to the release's query repository; change one of its
  connections; set it in maintenance, so its streams' calls fail or
  wait, as the mission says), a job's schedule, the pooler when the
  dev team owns it. Each is a named action of a small fixed set the
  loop knows (`app-maintenance-on|off`, `deploy-release <name>`,
  `repoint-app <node>`, `freeze-releases`, `unfreeze-releases`,
  `pause-job <name>`), declared per mission in the answer key's
  `panel:`, run with an optional delay in game time ("the release takes
  two minutes to roll out").
- **The log**: every press, its scenario and UTC time, the `valid_when`
  results and each action's start and end, GM-side. It feeds the
  downtime measure (§3: the planned outage runs from Executing's
  maintenance to Done's; the measured one is still read from the
  producers' logs, and the two are compared) and the evaluation (§6.5).
- **The game assistant** reads the panel's state from a player-readable
  file on the bastion (the step and the history), as it reads the rest
  over SSH; it never presses a button: the cutover is the players'
  decision (both definitions, CLAUDE.md "Two dialects").
- **Reusable**: the panel, its handler, the loop and the action set are
  the same for every `change` mission; a mission only fills `panel:`. A
  change with no backend to coordinate (setting up a standby) has no
  panel, and the home shows no Change section.

### 6.4 The stance, with the panel in place

Checked again against [gm-stance.md](../../gm-stance.md), "During the
game":

- **Stop only**: kept. The GM agent takes no action during play; the
  panel's loop is game machinery, as the scheduler is and as the fake
  cloud's provider loop would be.
- **The report is the only interaction with the GM**: kept. A press is
  addressed to the customer's dev team, not to the GM; nothing comes
  back but the backend's fixed acknowledgement. No conversation, so
  nothing for the GM to interpret or answer, which the mailbox still
  had (its canned replies to free text).
- **Customer interaction (D48)**: not engaged. Nobody plays a character.
- **No events outside the schedule (D117, D131)**: **still changed**,
  less than by the mailbox. The panel's procedures change the load
  during play (maintenance, a release, a repoint) on the players'
  press, and the revised mapping is a handout delivered during play at
  a fixed scenario time. Both are written at design time and both are
  bounded (four buttons, a fixed action set, the scenario's scheduled
  handouts). The owner's ruling on VM-Q15 implies the amendment.
  Proposed wording for when it reaches the spec: "in a `change`
  mission, the panel's procedures and the scenario's scheduled handouts
  are part of the schedule; nobody else, GM or player, touches the
  load".

**Scheduled handouts** (proposed): a scenario may list files dropped on
the bastion at a scenario time during play (the revised mapping, §8.3),
each announced on the home page. They are not panel actions and need no
press.

### 6.5 Coordination traps and failure modes

What the panel makes playable, judged from its log and the producers'
logs. The failure modes are not planted. The last three rows are
planted fault instances the GM may pick.

| Failure mode or trap | What happens | Shows up | Judged |
|---|---|---|---|
| **Executing too early** | maintenance starts before the target is in sync or loaded | a long planned outage; or, if the method needs maintenance to stop writes, rows written between the last sync and Executing missing | the `valid_when` result at the press; downtime over budget; lost writes |
| **Done too early** | the application is repointed and released before the data is verified | reads come back empty or partial; writes fail on missing tables or columns | lost or failed writes after Done; the feedback names the step skipped |
| **The cutover without the panel** | the players repoint the pooler or switch the data by hand, never pressing Executing or Done | the application keeps writing to the old node (rows lost) or writes the old column names to the new schema (every write fails) | lost writes; errors after the cutover; a desync |
| **Never pressing Done** | the application stays in maintenance | downtime grows to the end of the game | downtime over budget |
| **Outside the window** | Executing pressed before or after the story's window | the press time against the window | a missed constraint |
| **Abort not used** | the target is found wrong after Executing, and the players push on | a broken application after Done | the feedback: Abort was the step |
| **The release still writes an old column** (planted) | the dev team's release has one query left on the legacy name | errors on one key after Done | *report*, or Abort and report; the dev team's bug, found by the players |
| **The release needs a column the mapping dropped** (planted) | the dev team built against mapping v1, the players migrated v2 | errors after Done | *report*: the mapping change was not passed on |
| **A job not paused** (planted) | a purpose's nightly job is not in the freeze, and runs during the cutover | writes to the old node mid-cutover | include it in the plan; *report* |

## 7. PostgreSQL major upgrade

### 7.1 The methods in the game

| | In place: `pg_upgrade` | Dump and restore | Logical replication | Blue/green through the pooler |
|---|---|---|---|---|
| Topology | the source node runs the **pair image** (old and new majors; versions-draft §5) | source + empty target | source + empty target | logical's, with a `pgbouncer` node in front |
| What the players run | stop the old server; `initdb` the new cluster matching the old one (checksums, encoding, locale); `pg_upgrade --check` with the mode flag, then `--link`, `--copy`, `--clone` or `--swap`; switch the node to the new cluster; `ALTER EXTENSION ... UPDATE`; rebuild the standby | `pg_dumpall --globals-only`, `pg_dump -Fd -j` from the newer client (it dumps servers back to 9.2), restore, `ANALYZE` | `wal_level = logical` on the source (a restart); `pg_dump --schema-only`; publication, subscription; wait for the sync; stop writes; `setval` the sequences; repoint; drop the subscription | logical's sync, then `PAUSE`, repoint `[databases]`, `RELOAD`, `RESUME` |
| Disk | `--link`/`--swap`: almost none; `--copy`: the data twice | the target's copy | the target's copy; WAL kept by the slot | as logical |
| Rollback | `--link`, `--swap`: none once the new server starts; `--copy`, `--clone`: the old cluster intact | the source untouched | the source untouched | repoint back |
| What it teaches | the pre-checks, link vs copy, the standby, the extensions | globals, ownership, parallelism | replica identity, sequences, DDL drift | the cutover with no failed write |

`pg_upgrade` accepts sources from 9.2 on, unchanged in 19 (log.md L2).
`pg_createsubscriber` (17+) needs both sides at one major, so it is not
an upgrade route from 13.

The pair image's platform needs (proposed):

- **Both clusters on one volume**: the volume is mounted at
  `/var/lib/postgresql`, holding `13/data` and `19/data`, so `--link`
  and `--swap` work (hard links need one file system). Today's volume
  is mounted at `/var/lib/postgresql/19/data` (log.md L1); the official
  images made the same move at 18 for the same reason (log.md L2).
- **Wrappers**: `gm-pg-switch <major>` switches which cluster the node's
  s6 service starts, and the healthcheck follows it; `gm-pg-upgrade`
  runs `initdb` and `pg_upgrade` as `postgres` with the players'
  arguments, within the fixed pair of data directories. No general
  `sudo -u postgres`.
- **The snapshot** (D142) copies the active cluster as today; the
  inactive one is empty at hand-over by construction.

### 7.2 Trap catalogue: PostgreSQL major upgrade

The version each change landed in, with sources, is in log.md L2. The
GM picks; each row is a fault definition to write when a scenario needs
it, its `applies_to` naming the engines it is planted on
(versions-draft §4).

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **A removed setting** | `postgresql.conf` carries a setting the target removed: `stats_temp_directory` (15), `vacuum_defer_cleanup_age`, `promote_trigger_file` (16), `old_snapshot_threshold`, `db_user_namespace` (17), `escape_string_warning` (19) | the new server refuses to start with the old file; `pg_upgrade` itself passes | carry the configuration over by hand; found by a pre-check or at the first start |
| **A removed authentication method** | a `radius` line in `pg_hba.conf` (RADIUS removed in 19) | the new server refuses its `pg_hba.conf` | replace the method; report who used it |
| **Checksums mismatch** | the 13 cluster has no data checksums; a 19 `initdb` enables them by default (18) | `pg_upgrade` refuses mismatched clusters | `initdb --no-data-checksums`, checksums enabled later with `pg_checksums`; say so |
| **An extension without a target build** | an extension's library missing from the target, or binary-incompatible | `pg_upgrade --check` reports it; a restore fails at `CREATE EXTENSION` | install it in the new tree, or drop it with the owner's agreement |
| **Extensions not updated** | extensions left at their old version after `pg_upgrade` | `\dx` against `pg_available_extensions` | `ALTER EXTENSION ... UPDATE` |
| **reg\* columns** | a table with a `regproc`-style column holding data | `pg_upgrade --check` refuses | change the column, or dump and restore |
| **19's own blockers** | a `btree_gist` index on `inet`/`cidr`; a role or database name with a line break | `pg_upgrade --check` refuses (new in 19) | rebuild the index another way; rename |
| **Not enough disk for a copy** | the node's volume too small for `--copy` (counted by `fit`, not enforced; the fake cloud's FC-Q15 caveat) | `df`; the plan | `--link` or `--swap` (and accept no rollback), or the other node |
| **Statistics** | dump and restore carries none; `pg_upgrade` to 18+ carries optimizer statistics but not extended statistics or the cumulative counters | slow plans after the cutover; `pg_stat_statements` empty | `vacuumdb --all --analyze-in-stages --missing-stats-only`, then `--analyze-only`; `ANALYZE` after a restore |
| **The forgotten standby** | the source has a standby (D250) | the standby still on 13, streaming from nothing | rebuild it from the new primary, or the rsync procedure (after `--link` only) |
| **Replication slots lost** | a logical slot a consumer depends on; `pg_upgrade` carries logical slots only from a 17+ source, physical slots never | the consumer's job fails after the upgrade | recreate the slot and resync |
| **Sequences behind** (logical) | from a 13 publisher sequences are not replicated (19's sequence sync needs a 19 publisher) | duplicate keys on the first inserts after the cutover | `setval` every sequence before the cutover |
| **A table without a replica identity** (logical) | a table with no primary key | updates and deletes fail on the source once published | a key, or `REPLICA IDENTITY FULL`; or another method |
| **Large objects** (logical) | data in large objects | silently absent from the target | move them by dump; report |
| **DDL during the sync** (logical) | a purpose's job altering a table during the sync (a timeline change, D127) | the subscription errors | pause the job, apply the DDL on both sides |
| **`public` schema rights** | applications relying on `PUBLIC`'s `CREATE` on `public` (revoked by default from 15; kept by `pg_upgrade`, lost by a restore into a fresh database) | an application's `CREATE TABLE` fails after a restore | grant it explicitly, or a schema of its own; report |
| **MD5 passwords** | roles with MD5 hashes (13's default; deprecated with warnings from 18) | warnings in the target's log at login | reset as SCRAM, `pg_hba.conf` to `scram-sha-256`; report |
| **`standard_conforming_strings`** | an application's strings relying on backslash escapes, or a dump made with the setting off | 19 forces it on: wrong strings, or a restore that fails | fix the queries (the dev team's), or the dump; report |
| **Changed defaults** | settings tuned around 13's defaults: `max_locks_per_transaction` (its meaning changed in 19), JIT (off by default in 19) | a lock-table error or a plan change under load | retune; report |
| **The monitoring left behind** | the exporter, pgwatch or a dashboard on the old node, or reading `pg_stat_bgwriter`'s columns moved in 17 | gaps in Grafana after the cutover | repoint and fix; report |
| **The register and the overview** | the move puts data on a new node | the data register's locations and the network overview still name the old node | *propose* the corrected entries, as a register or overview fault is judged (D333, D505) |

A collation trap (an index corrupted by a C library change) needs an
old engine on an older Debian; 13 and 19 on Debian 13 share one C
library (log.md L2). It waits for an engine with an older base
(versions-draft §13, VM-Q6).

## 8. Schema-to-schema migration with a mapping

A generic DBA mission, common in practice: an application's data
moves from its legacy schema into a new one, following rules the
customer's analysts wrote. Engines may be the same on both sides.

### 8.1 What the players receive

- **The legacy schema** (`legacy-schema.sql`) and **the target schema**
  (`target-schema.sql`), as handouts on the bastion.
- **The mapping workbook**: one sheet per table, legacy table to new
  table, each row `old_field, old_type, new_field, new_type, comment`
  (the comment free text: "format changed", "from extra_info.phone",
  "no legacy value, default false"). Proposed form: one CSV per sheet
  under `~/mapping/v1/`, readable in a shell, with the same workbook as
  `.xlsx` on the web front for those who prefer a spreadsheet; the GM
  generates both from one source (VM-Q17).
- **The topology**: the legacy node, loaded and aged; the target node,
  the new schema installed and empty (the dev team installed it); the
  application on the legacy schema, the dev team holding its new
  release (§6).

### 8.2 The work

- **The mapping's kinds of rows**: renamed columns; type changes (a date
  stored as text in a local format, a validity rule whose format
  changed); data in a JSON "extra info" column moving into real
  columns; new columns with no legacy equivalent, each needing its
  default (`NULL`, `false`); new `NOT NULL` columns that block the load;
  tables added or dropped.
- **The operational steps expected** (judged on the report and the end
  state):
  1. a test run into the empty target first, then emptied;
  2. indexes and constraints dropped or deferred around the bulk load,
     rebuilt afterwards; foreign keys added `NOT VALID` and validated
     after the load;
  3. large tables batched by id ranges;
  4. an execution report: per table, rows read, written, rejected and
     why, timings;
  5. the open questions for the customer, for every mapping row the
     players could not apply without guessing.
- **Tooling**: `psql` and `postgres_fdw` between the nodes, or `COPY`
  through a staging schema on the target; no new tool is needed for
  PostgreSQL to PostgreSQL.

### 8.3 The revised mapping, mid-game

The customer sends a **revised mapping** during the game: `~/mapping/v2/`
appears on the bastion at a scenario time the scenario sets, announced
on the home page (a scheduled handout, §6.4).
The players diff v1 against v2 (tables or rows added, removed or
changed) to see which of their scripts need updating, and redo the
tables already loaded that it touches. It is a natural inject: real,
cheap to build, and it rewards scripts written to be re-run.

### 8.4 How it is judged (proposed)

- **A reference migration** in the answer key: the GM's own scripts
  applying mapping v2 to the legacy data, run GM-side into a scratch
  database at setup, giving per table the expected row counts and a
  checksum per column. The change checks compare the target with it.
- **The rejects are judged, not just counted**: a row the reference
  rejects (an orphan, an unparseable date) is expected in the players'
  rejects or in their open questions; a row they silently dropped or
  silently altered is a finding against them.
- **The target's constraints must still be there**: a target whose
  `NOT NULL` or foreign key was dropped to get the load through fails a
  change check, whatever the row counts say.
- **Downtime**: the cutover's (§3), if the application switches during
  the game; a mission may stop at "migrated and verified, switch
  tomorrow", with no cutover.

### 8.5 Trap catalogue: schema-to-schema

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **A mapping row contradicting the target** | the workbook says `varchar(50)` where the target DDL says `varchar(30)`, or names a target column that does not exist | the load errors, or the players follow the workbook into a wrong type | follow the DDL, raise the row as an open question |
| **A lossy cast** | `numeric(10,2)` mapped to `integer`; a timestamp to a date | cents or times gone, silently | keep the precision, or ask; report |
| **Silent truncation** | a text value longer than the target's `varchar(n)`; an explicit `::varchar(n)` cast in the script truncates without error in PostgreSQL | shortened names in the target | no truncating cast; reject and report the rows |
| **`NOT NULL` with no default and no source** | a new required column the mapping leaves blank | the load fails on the first row | a default agreed with the customer, an open question meanwhile |
| **Orphan rows** | legacy child rows whose parent is gone (the legacy schema had no foreign key) | `VALIDATE CONSTRAINT` fails after the load | reject and report them, or ask; never drop the constraint |
| **The JSON key spelled three ways** | `extra_info` holding `phone`, `Phone` and `phone_number` across the years, numbers as strings and as numbers, a few rows not valid JSON | a third of the phones missing in the new column | coalesce the variants, report the invalid rows |
| **A date format that changed** | a text date column in `DD/MM/YYYY`, with older rows in `MM/DD/YY` or two-digit years; a validity rule stored as `"1Y"` text turned into an end date | dates shifted or rejected | parse per period; ask about the ambiguous ones |
| **Booleans from codes** | `Y`/`N`/`O`/empty mapped to `boolean` | the load errors on `O`, or empty becomes false silently | ask; report |
| **A new unique constraint** | duplicates in the legacy data the target forbids | the load fails, or the players drop the constraint | de-duplicate with a rule, report |
| **A dropped table still referenced** | a mapping row reading a legacy table the v2 mapping drops | a script fails after v2 | follow v2; report |
| **Reference data with no legacy source** | a new lookup table the target's foreign keys need, filled by nobody | every insert of a child fails | seed it from the target's documentation, or ask |
| **Triggers on the target during the load** | an audit trigger on the new tables | the load is slow and the audit table fills with the migration's rows | disable it for the load where allowed, or accept and report |
| **Sequences behind** | explicit ids loaded, sequences left at 1 | duplicate keys when the application starts | `setval` from each column's maximum |
| **v2 changes what is already loaded** | the revised mapping changes a type or a rule on a table already migrated | the target holds v1's values | reload that table; report the diff's effects |
| **Naive timestamps** | legacy timestamps without a zone, the target in `timestamptz` | times shifted by the zone offset | load in the customer's zone (D129) |

### 8.6 With a managed target

The engagement's usual shape is a managed cloud database as target,
rehearsed first on a throwaway instance. It meets the fake cloud
(§10): on a `managed-db`, the admin role is no superuser, so
`ALTER TABLE ... DISABLE TRIGGER ALL` cannot touch the foreign keys'
internal triggers, which turns "drop or defer constraints" into
`NOT VALID` and `VALIDATE`; `session_replication_role = replica` is
allowed and switches foreign keys off for the session, a foot-gun (the
fake-cloud research's P5). A throwaway rehearsal instance is the
provider's spawn, after its first cut; until then a scenario offers a
second empty target node as the rehearsal.

## 9. Cross-engine: MySQL to PostgreSQL

### 9.1 What it needs (proposed)

- **A `mysql` brick family** (versions-draft §7), engine 8.4 LTS first.
- **The scheduler's MySQL driver** (D137: drivers are pluggable; D118
  left other targets for later), so producers and purposes can load a
  MySQL database, and the dev team's PostgreSQL release of the same
  application (a second query repository) for the cutover (§6).
- **A legacy domain written for MySQL first** (VM-Q12), small: the
  "old booking system" whose schema uses what a MySQL schema really
  uses (`AUTO_INCREMENT`, `tinyint(1)`, `ENUM`, `ON UPDATE
  CURRENT_TIMESTAMP`, zero dates, `utf8` tables). Translating the
  clinic's PostgreSQL domains into MySQL would give a schema no MySQL
  shop writes.
- **The migration tools on the bastion**, each through the dependency
  check first. `pgloader` is the classic one-shot tool, but its state is
  poor (log.md L2): the last v3 release is from 2022, the v4 rewrite a
  JVM pre-release, and Debian 13's build likely cannot log in to MySQL
  8.4's default `caching_sha2_password`. On 8.4 the old
  `mysql_native_password` plug-in can still be enabled (it is removed in
  9.0). Proposed: a prototype before choosing; the `mysqldump` or CSV
  path with hand-written DDL always works (VM-Q18).
- **The cutover point** is the dev team's connection switch, triggered
  from the panel (§6.3), since no pooler bridges the two engines.

### 9.2 Trap catalogue: MySQL to PostgreSQL

| Trap | Planted as | Shows up after the move | Accepted resolution |
|---|---|---|---|
| **Zero dates** | `0000-00-00` values (data from before strict mode) | the load rejects the rows, or the tool turns them into `NULL` silently (pgloader does) | `NULL`, a sentinel or a fix at the source, agreed; report the rows |
| **Sequences not reset** | `AUTO_INCREMENT` values loaded, sequences left at 1 | duplicate keys on the first inserts | `setval` each |
| **`ON UPDATE CURRENT_TIMESTAMP` lost** | an `updated_at` maintained by MySQL itself | the column stops changing; a purpose's watermark misses updates (the `purpose-watermark-misses-updates` pattern) | a trigger on the target; report |
| **Case- and accent-insensitive comparisons** | the application relies on 8.4's default `utf8mb4_0900_ai_ci` | lookups that matched now miss; `Bob@x` and `bob@x` both inserted | a nondeterministic collation or `citext`, or `lower()` with a unique index |
| **Implicit coercion** | queries comparing strings to numbers (`'1abc' = 1` is accepted by MySQL) | errors in the PostgreSQL release | the dev team fixes the query; *report* |
| **`tinyint(1)`, `unsigned`** | flags and unsigned counters | type errors, or values out of range | `boolean`; a wider integer or a check |
| **`ENUM` and `SET`** | enumerated columns | a value the target rejects; `SET`'s multi-values | an enum type or a check; an array or a join table |
| **`utf8` (3-byte) and mojibake** | double-encoded text, 4-byte characters cut off | garbled names | fix at the source before the load; report |
| **`DATETIME` against `TIMESTAMP`** | naive local times in `DATETIME`, UTC-stored `TIMESTAMP` beside them | times shifted after the move | `timestamp` or `timestamptz` per column, in the customer's zone (D129) |
| **Identifier case** | mixed-case table names | the PostgreSQL release's queries miss them | lower-case on load; report |
| **Loose `GROUP BY`** | a report query written for a server without `ONLY_FULL_GROUP_BY` | the query errors on PostgreSQL | rewrite it (the dev team's); *report* |
| **The authentication plug-in** | the source account on `caching_sha2_password` | the migration tool cannot log in | a migration account on an accepted plug-in, or the dump path |
| **Triggers, procedures, events** | business logic in MySQL triggers or scheduled events | silently gone after a tables-only load | port them, or report what was dropped |

PostgreSQL to MySQL is rarer and has no pgloader-like tool; proposed
later, if ever (VM-Q11).

## 10. Moving providers (with the fake cloud)

The fake-cloud research (branch `research/fake-cloud`, 738f757,
`specs/research/fake-cloud/integration-draft.md` §5 and §10, its P5)
makes one end of a move a `managed-db`: an admin role that is not a
superuser (FC-Q4), no shell, parameter sets, logs through the console.
What that changes for each method, as it would in real life:

| Direction | Dump and restore | Logical replication | In place |
|---|---|---|---|
| Self-hosted to managed | restore as the admin role: `--no-owner`, roles recreated by hand, extensions only those the provider offers | the managed side subscribes (P5: the admin holds `pg_create_subscription`); the self-hosted source needs `wal_level = logical` and a replication role | not possible: no binaries, no shell |
| Managed to self-hosted | `pg_dumpall --globals-only` fails without a superuser (no `pg_authid`); `--no-role-passwords` and passwords reset | the managed admin has no `REPLICATION` (P5): the provider must offer a "logical replication" parameter, as real ones do | not applicable |
| Managed major upgrade | — | — | a provider action ("engine version"), not `pg_upgrade`; its trap is a parameter set carrying a removed setting |

- **Traps of their own**: an extension the managed side lacks; the
  parameter set not carried over; the "zone" in another region, so the
  move puts personal data outside the allowed locations or outside the
  EU (the register's `outside_eu`; D191's governance), a governance
  finding rather than a technical one.
- **When**: after the provider (D205, a v1.x layer). Until then a move
  between two self-hosted nodes is an ordinary §7 or §8 mission.

## 11. Setting up replication and hotfixes (D272, briefly)

- **Setting up replication** is a `change` too: the target an empty
  standby node, the end state a streaming standby with its slot, its
  `primary_conninfo` and its monitoring. It needs no engine axis, and is
  proposed as the first `change` mission (§12).
- **A hotfix** (a minor release) is a `change` between two minors of one
  engine. The version model pins one minor per engine (versions-draft
  §3), so a hotfix needs a node carrying the older minor and the newer
  packages: the pair image's shape at minor level. Proposed later than
  majors: few minor releases change anything a player sees but the
  release notes' "after upgrading, `REINDEX` ..." steps, which are the
  trap.

## 12. Order and cost

Proposed order, each a release's worth or less (VM-Q13):

1. **The `change` resolution, change checks, the downtime measure, the
   plan-only mission** (§2–§4), on today's single engine, with
   replication set-up as the first `change`: no new image.
2. **The schema-to-schema mission** (§8), PostgreSQL 19 on both sides:
   no engine axis needed, the mapping handout and the reference
   migration being the new parts; with **the dev-team control panel**
   (§6.3, VM-Q15 ruled), whose web handler it shares with the fake
   cloud's console forms.
3. **The engine axis** with a legacy PostgreSQL engine beside 19
   (versions-draft), and the first upgrade mission by dump/restore,
   logical replication or blue/green onto a pre-provisioned 19 node.
4. **The pair image** and in-place `pg_upgrade`.
5. **MySQL**: the `mysql` brick, the scheduler's driver, the legacy
   domain, the cross-engine mission.
6. **Moving providers**, once the fake cloud's `managed-db` exists.

The largest single piece is MySQL (a brick family, a driver, a domain,
a fault catalogue, a migration tool still to choose). The cheapest are
steps 1 and 2: they need no new image.
