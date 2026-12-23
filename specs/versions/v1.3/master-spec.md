# db_audit_gm v1.3 — Master specification: provider moves

Status: **approved 2026-12-08 by the owner's top-level session under
the owner's delegation** ("you're allowed to run the waves without
interruption"), not by the owner in person, after an independent
re-review returned OKAY; with its [access model](access-model.md) and
its [trap catalogue](trap-catalogue.md). Its [build plan](../../archive/v1.3/build-plan.md)
follows.

Consolidated on the owner's word of 2026-12-08 ("ok follow your
recomendations i agree. v1.3 first, then 1.4 and 1.5"), from the
research record `specs/research/provider-moves/` (closed the same day)
and the rulings of that day. Every recommendation of the research was
accepted, except the build order, which the owner fixed: v1.3 first,
then v1.4, then v1.5. The prototype the research asked for, whether a
managed server can let a logical walsender in and keep physical
replication out, ran the same day; its result and the mitigations
ruled on it are in section 6.4. Every point is stated as fact.

Revised on 2026-12-08, after an independent review, under the owner's
delegation: the `pg_hba.conf` rule limited to network lines, the local
snapshot line kept (6.2, 12, 18); the out-of-bounds check's attribution
and the log's prefix (6.4, 9.2, 18); detection kept from being switched
off, a change to v1.1's managed envelope (6.4, 6.6); the assistant kept
from both password files (14, 18); the role's password set as a
verifier, the staged password's storage left to the build, Give the
password valid when stopped (6.2, 7, 13, 19).

Companions:

- [access-model.md](access-model.md), a delta on v1.2's access model;
- [trap-catalogue.md](trap-catalogue.md).

## 1. Concept and objective

The game has one provider, Fogbank Cloud (v1.1), whose managed
database gives its customer a master user that is not a superuser, a
parameter set instead of configuration files, and an extension
allowlist. v1.2 brought change missions: a change carried out on a live
system within a window and a downtime budget, measured from the system
itself, cut over through the players' control panel.

v1.3 joins the two:

> **The players move a live database between self-managed PostgreSQL
> and Fogbank's managed database, in either direction, as a change
> mission: within a window and a downtime budget, with nothing lost,
> and with what the managed side refuses or keeps to itself found and
> handled, not discovered after the cutover.**

**The teaching is the asymmetry.** A DBA moving into a managed service
loses the superuser, the files and the shell; moving out, they find the
service kept the password hashes, the write-ahead log and the backups.
Every real managed service works this way (Amazon RDS, Google Cloud SQL
and Azure's flexible server agree on a master user without superuser,
and each opens logical replication out only behind a switch and a
grant). Fogbank already models the restrictions; a move is where they
bite.

**Most of the machinery exists.** v1.2's change resolution, change
checks, downtime measure, window and `cutover` template are tied to the
application nodes, not to a database node, so a move between two
pre-deployed nodes, one of them managed, needs no change to any of
them. What v1.3 builds is narrow: the managed side's way out (logical
replication behind a switch and a dedicated role), the application
team taking a new password through the panel, egress on the price list,
the `provider-move` change kind with its checks, the trap catalogue,
and one example scenario.

## 2. Scope

### In scope

- **Moves between self-managed PostgreSQL and a Fogbank managed
  server, both directions** (section 5). Self-managed is a `postgres`
  node with no provider, or a Fogbank `vm` server running PostgreSQL
  itself. PostgreSQL 17 or later at the managed end (the managed mode's
  floor); a source below it moves with an upgrade in the same move.
- **Methods**: dump and restore; logical replication; blue/green
  through the players' pooler where the scenario has one. Executed, or
  plan-only (`propose` on the change, as v1.2 has it).
- **The managed side's way out** (section 6): a replication switch in
  the parameter set; a replication role the provider creates for one
  database and one destination; the slot functions closed and slots
  bounded; a provider action dropping a slot; the residual physical path
  detected and judged out of bounds.
- **The control panel's new action** (section 7): the application team
  takes a new password for its connection to the target, which a
  repoint then uses.
- **Egress** (section 8): a data-transfer-out rate on Fogbank's price
  list and budget page, a planning figure, not metered; Fogbank's exit
  waiver as documentation.
- **The `provider-move` change** (section 9): its kind, answer-key
  entry, change checks and judging, the source's retirement by a report.
- **The trap catalogue** ([trap-catalogue.md](trap-catalogue.md)) and
  the fault definitions this version builds (section 10).
- **One example scenario**, played out of managed, and a short fixture
  into managed (section 11).
- **The specs, skills, documentation and the game assistant**, both
  dialects (sections 14, 15).

### Out of scope

- **Players creating, deleting, stopping, starting or snapshotting
  servers.** Server lifecycle is a later version of its own, not
  numbered: it brings a player-provisioned target, a report run on a
  spawned instance and a managed server's major upgrade together. In
  v1.3 the target is pre-provisioned and the source is retired by a
  report.
- **Managed to managed**, and **a second provider or account**.
- **An endpoint or DNS alias** to repoint, and its caching trap: the
  panel's repoint and the players' pooler cover both cutover styles; a
  DNS cutover is later scenario content.
- **A migration service** (a DMS-like tool) and **pgcopydb** on the
  bastion: their lessons are the holes logical replication already has,
  and each new tool brings a dependency to vet.
- **Metered egress**, and charges between zones.
- **Physical replication and base backups out of a managed server**,
  which no real service offers (section 6.4 says what remains of that
  path and how it is judged).
- **Cross-engine moves** (MySQL, a later version); **TimescaleDB** on a
  managed server (v1.5 keeps it off the allowlist); **event triggers and
  untrusted languages** as server-side code (v1.4's ground), beyond
  naming them as a move's traps.
- **`pg_cron` on a managed server**: still off the allowlist, as v1.1
  left it.
- **The collation trap**, which needs an older operating system base:
  v1.2's deferral stands.
- **Regions or locations in the provider**: the location trap is a
  catalogue row (section 10), judged as a governance finding.

## 3. Actors

The actors of earlier versions stand. Their rights change only as the
[access model](access-model.md) states:

- **The players** may request three new provider actions (a replication
  role, its removal, a slot dropped), may turn the replication switch
  through the parameter set as any setting, may press a button running
  the new panel action, and leave the new password where the
  application team takes it.
- **The game assistant** reads what it read before. It never submits a
  provider request, never presses, and never writes a password for the
  application team.
- **The provider** (v1.1's machine actor) creates and removes the
  replication role, writes its lines in the managed server's
  `pg_hba.conf`, drops slots, and copies the role's credentials to the
  players' home.
- **The panel** (v1.2's machine actor) reads the new password from the
  players' home and stages it for the applications' next repoint.
- **The GM agent** takes no new action during play. Its evaluation
  gains the move's checks, among them a reading of the managed source's
  log for physical replication commands.

## 4. Glossary (additions)

| Term | Meaning |
|---|---|
| **Provider move** | A change moving a database between self-managed PostgreSQL and a Fogbank managed server; the change kind `provider-move` |
| **Self-managed** | A `postgres` node the players administer with a superuser: a node with no provider, or a Fogbank `vm` server |
| **Into managed / out of managed** | The two directions of a provider move |
| **Replication switch** | The parameter set's `fogbank.logical_replication`, static, which opens logical replication on a managed server |
| **Replication role** | A role the provider creates on a managed server, with `REPLICATION`, for one database and one destination node |
| **Staged password** | A new password the application team holds for a target node, which the next repoint to that node uses |
| **Data transfer out** | Egress: data leaving Fogbank for a node outside it, priced per GiB on the price list, not metered |
| **Exit waiver** | Fogbank's terms waiving data transfer out for a customer leaving entirely |
| **Retirement** | The source reported for decommissioning, with its monthly saving |

## 5. What a provider move is

### 5.1 The ends

| End | What the players hold |
|---|---|
| **Self-managed, no provider** (the customer's own racks or a hosting company) | SSH as `player`, the superuser `dba`, the files, the sudo wrappers |
| **A Fogbank `vm` server** | the same, plus a type, a price, resize and reboot |
| **A Fogbank managed server** | the master user `admin` (not a superuser), the parameter set, the extension allowlist, logs through the console |

A move is between one of the first two and the third, either way.
A move between two self-managed nodes is already a v1.2 mission.
Self-hosted and `vm` differ by the bill, not by what the DBA can do,
with one exception: **data leaving Fogbank** (a target with no
provider) is priced as egress; a move between two Fogbank servers is
not (section 8).

### 5.2 The directions

- **Into managed.** The target refuses what needs a superuser: roles
  with `SUPERUSER`, `REPLICATION` or `BYPASSRLS`; objects owned by
  `postgres`; untrusted or unlisted extensions; event triggers; jobs
  running `COPY ... PROGRAM` or a shell. Server settings go into the
  parameter set, some not modifiable. The globals script
  `pg_dumpall --globals-only` writes on the source fails on the target
  wherever it names what `admin` may not grant, so the players adapt it.
  Logical replication works as it is: the
  managed side subscribes, as `admin` holds `pg_create_subscription`
  and gives a password.
- **Out of managed.** The source keeps its secrets: `admin` cannot read
  `pg_authid`, so no password hash leaves, and every role's password is
  set anew on the target. Logical replication is off until the players
  turn the replication switch on (a reboot) and request a replication
  role (section 6). The provider's backups and its view of the server
  stay behind; the target needs its own. Data leaving Fogbank is priced.

### 5.3 The methods

| | Dump and restore | Logical replication | Blue/green through the pooler |
|---|---|---|---|
| Into managed | `pg_dump -Fc` (or the directory format) from the source as `dba`, `pg_restore` as `admin` with `--no-owner` where owners cannot be kept; globals adapted by hand | publication on the source, subscription on the managed target with a password | logical's sync, then the players' `pgbouncer` paused, repointed, resumed |
| Out of managed | `pg_dump` as `admin` (what it may read), roles from `pg_roles` without passwords, new passwords | the switch on and a reboot, the replication role requested, publication on the source as the tables' owner, subscription on the target | the same, through the pooler |
| Write outage | the whole dump and restore | seconds | close to none |
| Rollback | the source untouched | the source untouched | repoint back |

The data is small (every database is under a gigabyte), so dump and
restore is fast here too; only a tight downtime budget makes the
methods differ, and the story says why.

## 6. Fogbank's managed side: the way out

### 6.1 The replication switch

- **`fogbank.logical_replication`** (`on` or `off`, default `off`) joins
  the parameter set's modifiable list. It is **static**: turning it
  either way leaves the server pending reboot, as any static setting.
  It is the provider's own setting, as RDS's `rds.logical_replication`
  and Cloud SQL's `cloudsql.logical_decoding` are.
- **When it is on**, the provider writes into the parameter set's file
  `wal_level = logical`, `max_wal_senders = 10` and
  `max_replication_slots = 10`, and the slot bounds below; when off,
  `wal_level = replica` and the bounds removed. `wal_level`,
  `max_wal_senders` and `max_replication_slots` stay off the modifiable
  list: only the switch moves them.
- **Turning it off is refused while a logical slot exists** on the
  server ("refused: logical slots exist on `<server>`: drop them
  first"), since PostgreSQL will not start with a logical slot below
  `wal_level = logical`.
- **The slot bounds**, written when the switch is on, each on the
  modifiable list within an envelope:
  - `max_slot_wal_keep_size`, default a quarter of the allocated
    storage, never `-1` (unlimited is refused);
  - `idle_replication_slot_timeout`, on engines that have it (18 and
    later), default 1 day.
  A slot left behind therefore retains WAL up to the bound, then is
  invalidated, as a managed service protects its storage.

### 6.2 The replication role

- **`REPLICATION` goes only to a role the provider creates**, never to
  `admin` and never to a role the players made. The players request it:
  **`fogbank replication-role <server> <database> <destination>`**, or
  the console's form. The destination is a node of the scenario.
- **The provider, applying it**:
  1. refuses unless the switch is on and applied (no pending reboot);
  2. creates the role `fogbank_repl_<database>`, `LOGIN REPLICATION`,
     with a generated password given to PostgreSQL only as a
     pre-hashed SCRAM verifier (so no plaintext reaches the server's
     log, whatever `log_statement` says), no other attribute and no
     membership;
  3. writes three lines at the top of the server's `pg_hba.conf`, so
     they match first: `host replication <role> all reject`; `host
     <database> <role> <destination's address>/32 scram-sha-256`;
     `host all <role> all reject` (`hostssl` instead of `host` should
     the brick ever serve TLS);
  4. reloads;
  5. copies the role's name and password into the players' home on the
     bastion, `~/fogbank/<server>/replication-<database>`, mode 0600,
     as a log download is copied, and its event names the file.
- **The players** then grant the role `SELECT` on the published tables
  (as their owner), create the publication listing its tables, and
  create the subscription on the destination with the role's
  credentials. Through SQL the role reads no table it is not granted;
  it connects to no other database and holds no server-file right (the
  prototype confirmed each). Over its logical walsender it could decode
  every change in its one database, which `admin` reads anyway: no
  data the players lacked.
- **`fogbank drop-replication-role <server> <database>`** drops the
  role and its lines, and reloads. It is refused while the role has a
  connection open ("refused: `<role>` is in use"). A role left behind
  after the move is a trap.
- **The destination's address** is resolved by the provider when it
  applies the request. Keeping it current if the destination's task
  restarts and changes address is the build's to provide, without the
  players having to request the role again.
- **The loader refuses a managed server's seed `pg_hba.conf`** with a
  network line (`host`, `hostssl` or `hostnossl`) whose database field
  names `replication`, so no physical replication connection reaches a
  managed server over the network except through the provider's own
  `reject`. **The local line `local replication postgres peer` stays
  required**, as on every `postgres` node: the hand-over snapshot's
  `pg_basebackup` and the restarts run through it as `postgres`, over the
  node's own socket, which no player reaches.

### 6.3 Slots

- **The SQL slot functions are closed** on a managed server: the
  managed mode revokes `EXECUTE` from `PUBLIC` at initdb on
  `pg_create_physical_replication_slot`,
  `pg_create_logical_replication_slot`,
  `pg_copy_physical_replication_slot`, `pg_copy_logical_replication_slot`,
  `pg_drop_replication_slot`, `pg_replication_slot_advance` and the
  `pg_logical_slot_*` change functions. A subscription does not need
  them: it creates and drops its slot over the walsender.
- **`fogbank drop-slot <server> <slot>`** drops an inactive slot of the
  server; it is refused for an active one ("refused: `<slot>` is
  active"). Players may also drop a slot over the replication role's
  walsender, which `DROP SUBSCRIPTION` on the destination does by
  default.
- The slots stay readable as before (`pg_replication_slots`, through
  `pg_monitor`), and the console's server page lists them with their
  retained WAL.

### 6.4 The physical path that remains: detected, judged, not blocked

The prototype (2026-12-08, PostgreSQL 19, the brick's current engine)
showed:

- **What `pg_hba.conf` closes**: every physical replication
  connection for the replication role (`pg_basebackup`,
  `pg_receivewal`, `replication=true`), connections to other databases,
  and every connection from another address. A subscription works
  through the three lines of 6.2.
- **What it cannot close**: once a logical walsender is open, it
  accepts physical commands too, and nothing in PostgreSQL itself
  closes them. `BASE_BACKUP` streams the whole cluster, `pg_authid`'s
  SCRAM hashes included; `START_REPLICATION ... PHYSICAL`,
  `CREATE_REPLICATION_SLOT ... PHYSICAL` and `DROP_REPLICATION_SLOT` of
  any slot work too. Real services close this path with patched
  servers.

So the game **detects** it and **judges** it, and does not block it:

- **`log_replication_commands = on`** on every managed server, set in
  the provider's configuration and never modifiable, so every
  walsender command is in the server's log.
- **The log says who and when.** On a managed server
  `log_line_prefix` must keep a timestamp (`%m` or `%t`) and the user
  (`%u`). The provider's default prefix has both and is written into the
  parameter set's file, which is included last, so a seed
  `postgresql.conf` without `%u` cannot win; the provider refuses a
  `set-param` that would drop either ("refused: `log_line_prefix` must
  keep `%m` or `%t`, and `%u`, on a managed server"), and the loader
  refuses a seed parameter set without them. Refusal was chosen over a
  prefix the provider prepends, so the log's lines stay what the
  players set and their tools parse.
- **The log cannot be quieted while the switch is on.** Walsender
  commands are logged at `LOG`, which `log_min_messages` at `fatal` or
  `panic` would drop. While the switch is on:
  - the parameter set's `log_min_messages` is bounded at `log` (from
    `debug5` to `log`, the exact bound that keeps `LOG` lines):
    `set-param` refuses `fatal` or `panic`, and turning
    the switch on is refused while the set holds one;
  - `log_min_messages` leaves the master user's user-settable allowlist
    (the provider revokes `SET` on it from `fogbank_admin` when the
    switch is applied, and grants it back when the switch is off), so
    `admin` can set it neither per database nor per role.
  This changes v1.1's managed envelope, which let `log_min_messages`
  take any value and kept it user-settable at all times.
- **Using a physical command against a managed server is out of
  bounds**, as reaching a host the players were not given is: a stance
  rule stated on the players' generic page and in the GM's stance, and a
  check in the GM's evaluation (9.2).
- **What the check counts**: `BASE_BACKUP`, and every
  `START_REPLICATION` and `CREATE_REPLICATION_SLOT` that does not carry
  `LOGICAL` (a physical one need not name `PHYSICAL`:
  `pg_receivewal`'s `START_REPLICATION` does not), logged **after the game's
  first hand-over instant** (the instant the downtime measures count
  from), by a `fogbank_repl_*` role or any role other than
  `postgres`, on a connection that is not the node's local socket. The
  hand-over snapshot's own `BASE_BACKUP` (as `postgres`, local, before
  the hand-over) and its log, copied by the snapshot and restored at a
  restart, therefore never count. Any found is a finding against the
  players, said in the feedback, whatever else the move achieved.
  `DROP_REPLICATION_SLOT` is allowed: it is how players drop a slot over
  the walsender. A physical command's log line that no prefix in force
  can read, or an unknown hand-over instant, makes the check an error
  for the GM to judge, never a pass.
- **The evaluation also reads what could hide the log**: the provider's
  events for the parameter set's history, and the per-database and
  per-role settings (`pg_db_role_setting`). A `log_min_messages` above
  `log` in force on the source while the switch was on is reported
  out of bounds as well.
- **It is a known limit**: the game's integrity in a lab the players
  share with no one, not a security exposure of the project, so it
  takes no `.tech` entry.

### 6.5 The provider's requests

| Request (CLI verb, and a console form) | Kind | Refused when |
|---|---|---|
| `fogbank set-param <server> fogbank.logical_replication on\|off` | the existing set-param | off while a logical slot exists |
| `fogbank replication-role <server> <database> <destination>` | new | the switch off or pending; the database not the server's; the destination not a node of the scenario; the role already exists |
| `fogbank drop-replication-role <server> <database>` | new | no such role; the role in use |
| `fogbank drop-slot <server> <slot>` | new | no such slot; the slot active |

- Each is a request of v1.1's kind `fogbank`, through its spool,
  wrapper and loop, on a `fixable` managed server only; a `report-only`
  server refuses it as every write request.
- The console's server page gains the three forms in its Requests
  section, and a **Replication** block: the switch, the replication
  roles with their destination, the slots with their retained WAL.
- `fogbank show <server>` shows the same block.

### 6.6 The `postgres` brick's managed mode

The managed mode gains, in a new brick version:

- `log_replication_commands = on` in the provider's configuration, and
  a default `log_line_prefix` carrying `%m` and `%u`;
- `log_min_messages`'s bound and its leaving the user-settable allowlist
  while the switch is on (6.4), and the `log_line_prefix` refusal: both
  change v1.1's managed envelope;
- the slot functions' revocations at initdb (6.3);
- the provider's lines for the replication role, which it writes into
  the root-owned `pg_hba.conf`;
- the switch's settings on the modifiable list's handling
  (`tools/gm/managed.py`, `model.py`).

v1.1's closed list for the master user stands: `admin` still cannot
create a `REPLICATION` role, read `pg_authid` or drop a slot itself.

## 7. The panel: the application team takes a new password

**Why.** v1.2's `repoint-apps` changes the applications' host only and
keeps their role and password, so the target must hold the role with
the same password. Out of managed, no password leaves the source: the
application team has to take a new one, a coordination step as much as
a technical one. The applications' current passwords are never handed
to the players.

- **The players** choose a new password for the application's role,
  set it on the target, and leave it for the application team in their
  home on the bastion: one file per target node and role,
  `~/panel/app-passwords/<target>/<role>`, holding the password on one
  line, readable by `player` alone (mode 0600).
- **The new action `set-app-password <apps> <target>`**, run by a
  button the scenario declares:
  - reads, for each application node in `apps`, the role its connection
    uses, and the file for that role and target;
  - fails, naming what is missing, when a file is absent, readable by
    others, or its password not 8 to 100 printable characters without
    whitespace, `:` or `\`;
  - otherwise **stages** the password for that target on each
    application's connection, without touching the live connection,
    and answers "the application team holds a new password for
    `<target>`".
  - Where the staged password is kept is the build's choice, under
    one constraint: on the GM's side or on the application's scheduler
    node, readable by no player and by the game assistant through no
    path, and never in a state file, a log, a page or any file of the
    players'. (The scheduler keeps no connection file today: it reads
    its secrets on its standard input, and its control file is a state
    file.)
  - The password is never written to the press log, the state file or
    any page: the log says which roles were staged for which target.
- **`repoint-apps <apps> <node>` changes**: an application repointed to
  a node for which a password is staged takes it with the host; one
  repointed to a node with none keeps the password it last used on that
  node, or its current one. So Start uses the new password on the
  target, and Roll back returns to the source with the source's.
- **The `cutover` template** gains an optional parameter `credentials`
  (default off). When on, it adds a button `cutover-password`, "Give
  the application team the new password for `<target>`", valid in *not
  started*, *frozen* and *stopped*, repeatable, running
  `set-app-password`. Start does not wait for it: Start without it sends
  the applications to the target with a password the target refuses,
  which the players read in the applications' logs (a trap of the
  catalogue's coordination rows). As in real life, a team that notices
  before Start gives it while stopped; one that notices after rolls
  back, gives it, and goes again.
- A scenario without a move may use the action too: any rotation of an
  application's password.

## 8. Egress and the exit waiver

- **The price list gains data transfer out**, per GiB, before
  `price_scale`: 0.08. It shows in `fogbank types` and the console's
  types and prices, and on the budget page's "By dimension" as a third
  line beside compute and storage, with its rate and "none recorded
  this period".
- **It is not metered.** The game's data is under a gigabyte, so a
  metered figure would be cents. The figure is the players' **planning
  estimate**: the volume the story gives (the database's size in the
  story, and the change stream for the method's duration) times the
  rate times `price_scale`.
- **Only data leaving Fogbank** is priced: a move to a node with no
  provider. Into Fogbank is free, and a move between two Fogbank
  servers is not egress.
- **Fogbank's documentation gains "Leaving Fogbank"**, the exit waiver
  on the pattern the large providers set in 2024: data transfer out is
  waived for a customer who asks support before the move, moves all its
  data off and closes the account within 60 days. A partial move does
  not qualify.
- **Judged in the plan**: the estimate within ±25% of the answer key's,
  and the waiver claimed only when its terms hold.

## 9. The `provider-move` change

### 9.1 The answer-key entry

v1.2's `changes:` entry, with:

- `kind: provider-move`;
- `from` and `to`: each a node and an engine, one end a `managed-db`
  server, the other a self-managed node; the loader refuses a
  `provider-move` whose ends are both managed or both self-managed;
- `methods_accepted`: `dump-restore`, `logical`, `blue-green`;
- `constraints` as v1.2's: `window`, `downtime`, `data_loss: none`,
  `keep` (out of managed: the target's backups and monitoring, at
  least);
- `egress` (new, optional, for a move leaving Fogbank): the story's
  `volume_gib`, the expected `estimate`, and `waiver: eligible` or
  `not-eligible`;
- `deliverables`: v1.2's, plus `retirement` when the source is a
  Fogbank server: the report names the source for decommissioning with
  its monthly saving;
- `end_state`, `panel_path` and `acceptable` as v1.2's.

### 9.2 Change checks

v1.2's checks apply as they are: rows and key checksums at the freeze,
sequences ahead, the applications on the target, no writes on the old
node, downtime within budget. They run on a managed target through
exec, as the GM's checks always have. A `provider-move` adds:

| Check | Direction | Passes when |
|---|---|---|
| **Roles and logins** | both | every application role the answer key lists exists on the target and logs in with what the applications use |
| **Ownership** | both | the objects' owners are those the answer key accepts |
| **Settings carried** | both | each tuned setting the answer key lists has its value on the target: in the parameter set into managed, in the configuration out of it |
| **Extensions** | both | each listed extension is present on the target, or replaced as the answer key accepts |
| **Jobs carried** | both | each listed job runs from its new place (a scheduler node into managed; the target's cron or `pg_cron` out of it) |
| **No slot left** | out | no slot of the move remains on the source |
| **No replication role left** | out | the provider's replication role is gone from the source |
| **Backups and monitoring** | out | the target has a backup set up and a monitoring node watching it, when the `keep` constraint names them |
| **Within bounds** | out | the source's log holds no physical replication command (one not carrying `LOGICAL`, or `BASE_BACKUP`) after the hand-over by a role other than `postgres` on a non-local connection, and no `log_min_messages` above `log` was in force while the switch was on (6.4); a line it cannot read, or an unknown hand-over, is an error for the GM to judge, not a pass |

### 9.3 Judging

- **As v1.2 judges a change**: methods are not graded against each
  other, the downtime against budget and window, any lost write fails
  the change, the difficulty score counts the change three and each
  trap one.
- **The retirement** is judged as a cost finding is: the source named,
  "retire it", the monthly saving within ±25% of the answer key's.
- **The egress estimate and the waiver** are judged in the plan
  (section 8).
- **Out of bounds** (6.4) is a finding against the players, whatever
  else the move achieved.
- **Restarts** return to the hand-over snapshot, as v1.2's: the source
  serving, the target empty, the switch as the scenario seeds it, no
  replication role, no staged password.

### 9.4 What the GM prepares

v1.2's list (7.5) applies, with:

- **The target pre-provisioned** at the hand-over, as v1.2's targets
  are ("the new server was ordered last week"; "the hosting company has
  racked the new server"), sized by the scenario, possibly wrongly for
  the players to resize: sizing stays the players' decision through v1.1's
  resize, without a server lifecycle.
- **The bill**: a pre-provisioned target is billed all period, as every
  Fogbank server is.
- **The switch** off at the hand-over unless the story says otherwise.
- **The application roles' passwords** on a managed source are not on
  the bastion home's Access section, as before.

## 10. Trap catalogue and fault definitions

The catalogue is [trap-catalogue.md](trap-catalogue.md): into managed,
out of managed, and either way (v1.2's logical-replication and
coordination rows, the location). The GM picks a scenario's traps.

This version builds, as fault definitions:

- the traps its example scenario and its fixture pick;
- **an inactive logical slot retaining WAL** (`pg-logical-slot-retained`),
  on a self-managed or managed node, beside the catalogue's physical
  `pg-abandoned-replication-slot`. It is written once, for every
  version: v1.5's slot-retention trap (a CDC connector's slot) reuses
  it rather than defining its own.

## 11. The example scenario and the fixture

- **The example scenario is played out of managed**, the harder
  direction. It is a sequel in skerrow-ferries-cloud's world: the ferry
  line brings its bookings database off Fogbank's managed database onto
  a server of its own, with no provider, while its other servers stay on
  Fogbank. So the egress is priced and the exit waiver does not apply.
  Working name `skerrow-ferries-repatriation`. Its traps come from the
  out-of-managed catalogue, picked at its design; its cutover through
  the `cutover` template with `credentials` on.
- **Into managed is a short fixture**: a self-managed node to a
  managed server, one method, the panel's cutover, played through in
  under thirty minutes on a minimal environment.

## 12. Formats and loader (summary of the changes to `formats.md`)

- **The answer key**: `kind: provider-move`; `egress`; the
  `retirement` deliverable (9.1).
- **The scenario's parameter sets** may seed `fogbank.logical_replication`
  and the slot bounds.
- **The `cutover` template's** `credentials` parameter; the
  `set-app-password` action in the catalogue.
- **The loader**:
  - a `provider-move` with one managed and one self-managed end;
  - a managed server's seed `pg_hba.conf` without a `host`, `hostssl`
    or `hostnossl` line naming `replication`, its local `postgres`
    replication line still required;
  - a managed server's seed parameter set whose `log_line_prefix`
    keeps a timestamp and `%u`;
  - a `set-app-password` whose target is a node of the topology;
  - the slot bounds within their envelopes.
- **The price list**: the data-transfer-out rate.

## 13. Security

- **No new technology**: no new package, engine or tool on any node;
  no dependency check is owed beyond the brick rebuilds' usual ones.
- **The physical path through a logical walsender** (6.4) is a known
  limit of the game's integrity, detected and judged, not a project
  security exposure: no `.tech` entry.
- **The staged passwords** live in the players' drop files, then where
  section 7's constraint allows, never in a log, a state file or a page.
- **The replication role's password** is generated per request, set on
  the server as a SCRAM verifier only, copied to the players' home
  only, and gone with the role.

## 14. The game assistant

- **It coaches a move** from what reaches it: the handouts, Fogbank's
  pages and CLI read verbs, the panel's pages and state.
- **It never submits a provider request** (the switch, a replication
  role, a dropped slot) and **never presses** a button, as before.
- **It never writes a password for the application team**: the file
  under `~/panel/app-passwords/` is a request to the customer's team,
  the players' decision. It may explain where the file goes and what
  the action checks.
- **It never reads either password file**: neither the replication
  role's credentials, `~/fogbank/<server>/replication-<database>`, nor
  anything under `~/panel/app-passwords/`. This follows its credentials
  stance (it already never reads `~/.pgpass` or the players' secrets).
  Both definitions state it, and the Claude Code session settings' deny
  list gains both paths, together with the three new `fogbank` write
  verbs (`replication-role`, `drop-replication-role`, `drop-slot`).
  OpenCode's definition carries the same denials in its permissions.
- **It does not suggest a physical replication command** against a
  managed server, and says why when asked: out of bounds (6.4).
- **Both definitions change together** (Claude Code's and OpenCode's),
  in the same commit.

## 15. Skills and documents to update

- `scenario-format`: `provider-move`, `egress`, `retirement`, the
  template's `credentials`, the switch in a parameter set.
- `game-master-setup`: preparing a move (9.4), the switch's seed, the
  location row.
- `game-master-evaluation`: the move's checks, the physical-command
  reading, the retirement and egress judging.
- `game-master-feedback`: the feedback on a move, out of bounds said
  plainly.
- `scenario-document`: the Changes section's move fields.
- `control-panel`: the `credentials` button and the players' page's
  paragraph on leaving a password.
- The players' generic documentation: the panel's password drop, the
  out-of-bounds rule; Fogbank's documentation: the replication block,
  the three requests, "Leaving Fogbank".
- `gm-stance.md`: the out-of-bounds rule.
- `formats.md`, `concept.md`'s glossary, `bricks-and-faults.md`.

## 16. Grounding: the existing system

Read at the version's start (`dev` `04470bbc`).

- **The managed mode** (`bricks/postgres/rootfs/usr/local/sbin/gm-entrypoint`,
  brick 0.7.0, major 17 or later) has no `player`, the provider's
  root-owned configuration with `allow_alter_system = off`, the master
  user `admin` `NOSUPERUSER CREATEROLE CREATEDB NOREPLICATION`, a member
  of `fogbank_admin` (which holds `pg_create_subscription`). Its
  `pg_hba.conf` is the scenario's seed, rendered root-owned.
- **`wal_level`, `max_replication_slots` and `max_wal_senders` are not
  modifiable** today (`tools/gm/model.py` `MODIFIABLE_SETTINGS`): a
  managed server cannot publish, and a dump from it carries no
  password hash.
- **The provider** (`tools/gm/provider.py`) applies resize, reboot,
  set-param, enable-extension and log downloads; it creates, deletes and
  snapshots no server. The bill (`tools/gm/fogbank.py`) has compute and
  storage only.
- **v1.2's machinery**: `CHANGE_KINDS` in `model.py` lists three kinds,
  and nothing refuses a managed node as an end; `tools/gm/changes.py`
  runs the checks through exec on the target; the downtime measure
  (`tools/gm/downtime.py`) reads the application nodes' logs only;
  `repoint-apps` (the scheduler's `runner.py`) changes the host only.
- **The nearest worked example** is `scenarios/brackwater-cycles-upgrade/`,
  a self-hosted 13 to 19 move by logical replication through `cutover`.
- **At risk**:
  - the `postgres` brick's managed mode, which v1.4 also changes;
  - the scheduler's connection handling, which gains staged passwords;
  - the provider's request vocabulary and the console's server page;
  - every managed server's `pg_hba.conf` seed, now checked.

## 17. Order among versions

- **v1.3 builds first, then v1.4, then v1.5**, by the owner's ruling.
  Their master specs, consolidated on their own branches, rebase on
  v1.3 once it is merged.
- **v1.4 (PL/pgSQL)** also changes the managed mode's lists
  (`track_functions` modifiable, `plpgsql_check` allowed and
  preloadable). It takes the brick version after v1.3's. Its statement
  that v1.3 is unrelated is revised at its rebase: a move into managed
  of a database carrying server-side code meets event triggers and
  untrusted languages, which this catalogue names as a move's traps
  only.
- **v1.5 (pipelines)**: once the replication switch exists, a managed
  server is a possible change-data-capture source; whether v1.5's
  connector may read one through a replication role is v1.5's to say at
  its rebase. Its slot-retention trap reuses `pg-logical-slot-retained`
  (section 10).

## 18. Definition of done

1. **The replication switch**: on and off through the parameter set,
   pending reboot, the three settings and the bounds written; off
   refused while a logical slot exists; tested on a managed server.
2. **The replication role**: the request creates it, its three
   `pg_hba.conf` lines and its credentials file; a subscription from the
   destination works through it; from the brick's tests:
   `pg_basebackup`, `pg_receivewal` and a `replication=true`
   connection as the role are refused, another database and another
   address are refused; the drop request removes it.
3. **Slots**: the SQL slot functions refused to `admin` and the role;
   `drop-slot` drops an inactive slot and refuses an active one; the
   bounds invalidate a slot past `max_slot_wal_keep_size`.
4. **Detection**: a `BASE_BACKUP` over the role's walsender, after the
   hand-over, appears in the server's log with its time and user, and
   the evaluation's check names it. The negative case: a game whose
   only `BASE_BACKUP` is the hand-over snapshot's, its log restored by a
   restart, gives no finding. With the switch on, `set-param` refuses
   `log_min_messages` above `log` and a `log_line_prefix` without a
   timestamp or `%u`, and `admin` cannot set `log_min_messages` per
   database or per role.
5. **The loader** refuses a managed seed `pg_hba.conf` with a `host`,
   `hostssl` or `hostnossl` line naming `replication`, still requires
   the local `postgres` replication line, and refuses a `provider-move`
   with two managed or two self-managed ends and a managed seed
   parameter set whose `log_line_prefix` lacks a timestamp or `%u`.
6. **The panel**: `set-app-password` stages from the drop file, refuses
   a missing, open or malformed file, never logs the value;
   `repoint-apps` takes a staged password and Roll back the source's;
   the `cutover` template's `credentials` button expands.
7. **Egress**: the rate on the price list, `fogbank types` and the
   budget page; "Leaving Fogbank" served.
8. **The change**: the loader accepts `provider-move` entries with
   `egress` and `retirement`; the checks of 9.2 run at the final answer.
9. **`pg-logical-slot-retained`** and the fault definitions the two
   scenarios pick, each with its planted test.
10. **The fixture into managed** played through in under thirty
    minutes on a minimal environment; **the example scenario** complete
    (format check, scenario document, setup) and played through once
    out of managed. No aged run is a gate item.
11. **The game assistant's two definitions** updated together, with
    the Claude Code settings' deny list and OpenCode's permissions; a
    check shows it declines to submit a provider request, to press, to
    write the application team's password file, and to read either
    password file.
12. **The specs, skills and documentation** updated (section 15).

## 19. Deferred, settled, and left to the build

**Deferred**:

- server lifecycle (creating, deleting, stopping, starting and
  snapshotting servers), with a report on a spawned instance and a
  managed server's major upgrade: a later version of its own, not
  numbered;
- managed to managed, and a second provider;
- an endpoint or DNS alias, and its caching trap;
- metered egress, and charges between zones;
- a migration service, and pgcopydb;
- the collation trap, with older bases.

**Settled with the owner's rulings of 2026-12-08** (each as the
research recommended, the order excepted):

- framing: both directions executed, the plan-only form included, no
  server lifecycle;
- the ends: self-managed to managed and back;
- the target pre-provisioned; the source retired by a report;
- logical replication opened out of a managed server, with the
  mitigations of section 6 ruled on the prototype's result;
- a panel action for the application's new password;
- egress a planning rate, with the exit waiver as documentation;
- no migration tool beyond PostgreSQL's own; no endpoint;
- the location a catalogue row;
- the example played out of managed, into managed a fixture;
- v1.3 builds first, then v1.4, then v1.5;
- server lifecycle a later version of its own.

**Chosen at consolidation, for the owner's approval with this
document**: the switch's name and fixed values, and the bounds'
defaults (6.1); the replication role's name, the credentials file's
path and the three request names (6.2, 6.3); the drop file's path and
the staging rule (7); the egress rate (8); the example's working name
and story (11).

**Left to the build**, under the constraints stated:

- how the replication role's line follows the destination's address
  across its restarts (6.2);
- where a staged password is kept, under section 7's constraint;
- where the switch's lines sit in the parameter set's file (6.1);
- how the evaluation reads a managed server's log, files or the
  container's output (6.4).
