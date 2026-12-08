# db_audit_gm v1.3 — Access model: provider moves

Status: companion of the [master spec](master-spec.md), consolidated
2026-12-08, approved with it the same day by the owner's top-level
session under the owner's delegation, not by the owner in person.

It revises [v1.2's access model](../v1.2/access-model.md), itself a
delta on [v1.1's](../v1.1/access-model.md), which stays in force for
v1.3 games in everything this document does not change. It states only
what v1.3 adds or changes. Where they disagree, this one wins.

## 1. Purpose and scope

v1.3 changes three things about who may do what in a game:

- **A managed server's way out**: players may open logical replication
  out of a Fogbank managed server, through the parameter set's
  replication switch and a replication role only the provider creates
  and removes.
- **Slots on a managed server**: players drop them through the provider
  or over the replication role's walsender, never through SQL.
- **The application team's new password**: players leave a password for
  the application team, which the panel stages for the applications'
  next repoint.

Not covered here: the fiction's own staff and roles inside the
customer's data; the repository; the playground's infrastructure.

## 2. Actors

No actor is added. The earlier actors stand: `initiator`, `player`,
`session-participant`, `gm`, `assistant`, `network-visitor`, v1.1's
`provider` and v1.2's `panel`. Two of them gain operations:

| Actor | What changes |
|---|---|
| `provider` (changed) | creates and drops a managed server's replication role, writes and removes its `pg_hba.conf` lines, drops slots, copies the role's credentials to the players' home |
| `panel` (changed) | reads the application team's new password from the players' home and stages it on the applications' connections |

The replication role itself (`fogbank_repl_<database>`) is not an
actor: it is a credential the provider makes for the players' tools on
the destination node, used by a subscription.

Roles are scoped to one game.

## 3. Role assignment and lifecycle

- **A replication role** exists from the provider's applying of a
  `replication-role` request to its applying of `drop-replication-role`,
  or to a restart or the teardown. A restart returns to the hand-over
  snapshot, which has none.
- **Its credentials file** in the players' home is written with the
  role and left there after the role is dropped (a dead password).
- **A staged password** lives from the press that stages it to the
  restart or teardown; a later press for the same target replaces it.
- Nothing else in the earlier models' lifecycles changes.

## 4. Resources and operations (new or changed)

| Resource | Operations |
|---|---|
| A managed server's replication switch (`fogbank.logical_replication` in its parameter set) | read; edit and apply (the existing parameter-set request) |
| A managed server's replication role | request (`replication-role`); request its removal (`drop-replication-role`); create and drop (`provider`); connect as it (logical walsender, from its destination only) |
| The role's credentials file (`~/fogbank/<server>/replication-<database>`) | write (`provider`); read |
| A managed server's slots | read; request a drop (`drop-slot`); drop over the role's walsender; drop through SQL |
| A managed server's physical replication commands over the role's walsender (`BASE_BACKUP`, `START_REPLICATION ... PHYSICAL`, `CREATE_REPLICATION_SLOT ... PHYSICAL`) | run |
| A managed server's log of walsender commands | read |
| The application team's password drop (`~/panel/app-passwords/<target>/<role>`) | write; read |
| A staged password on an application's connection | stage (`set-app-password`); use (`repoint-apps`) |

## 5. Permission matrix

**The replication switch**

| Operation | `player` | `assistant` | `gm` | `provider` | `panel` | `network-visitor` |
|---|---|---|---|---|---|---|
| read | yes (console, CLI) | yes (CLI read verbs) | yes | — | deny | deny |
| edit and apply | `fixable-server` | deny (by stance) | `not-in-play` | applies it | deny | deny |

**The replication role**

| Operation | `player` | `assistant` | `gm` | `provider` | `panel` | `network-visitor` |
|---|---|---|---|---|---|---|
| request it, or its removal | `fixable-server` | deny (by stance) | `not-in-play` | — | deny | deny |
| create, drop | deny | deny | through exec, `not-in-play` | `switch-applied` | deny | deny |
| connect as it | `from-destination` | deny (never a database) | allow | — | deny | deny |

**The role's credentials file**

| Operation | `player` | `assistant` | `gm` | `provider` | `panel` | `network-visitor` |
|---|---|---|---|---|---|---|
| read | `on-bastion` | deny (its credentials stance; its settings' deny list) | allow | writes it | deny | deny |

**A managed server's slots**

| Operation | `player` | `assistant` | `gm` | `provider` | `panel` | `network-visitor` |
|---|---|---|---|---|---|---|
| read | yes, as `admin` (`pg_monitor`), console, CLI | yes (CLI read verbs) | allow | — | deny | deny |
| request a drop | `fixable-server` | deny (by stance) | `not-in-play` | `inactive-slot` | deny | deny |
| drop over the role's walsender | `from-destination` | deny | allow | — | deny | deny |
| drop through SQL (`pg_drop_replication_slot`) | deny (closed to `admin` and the role) | deny | allow | — | deny | deny |

**Physical replication commands over the role's walsender**

| Operation | `player` | `assistant` | `gm` | `provider` | `panel` | `network-visitor` |
|---|---|---|---|---|---|---|
| run | **out of bounds**: not blocked, logged, judged | deny (by stance) | deny | — | deny | deny |

**The log of walsender commands**

| Operation | `player` | `assistant` | `gm` | `provider` | `panel` | `network-visitor` |
|---|---|---|---|---|---|---|
| read | through a log download, when the server logs to files | a downloaded copy, when a player asks | allow (evaluation) | — | deny | deny |

**The application team's password drop**

| Operation | `player` | `assistant` | `gm` | `provider` | `panel` | `network-visitor` |
|---|---|---|---|---|---|---|
| write | `on-bastion` | deny (by stance) | deny during play | — | deny | deny |
| read | `on-bastion` | deny (its credentials stance; its settings' deny list) | allow | — | `declared` | deny |

**A staged password**

| Operation | `player` | `assistant` | `gm` | `provider` | `panel` | `network-visitor` |
|---|---|---|---|---|---|---|
| stage | only by pressing | deny | deny during play | — | `declared` | deny |
| use (a repoint) | only by pressing | deny | deny during play | — | `declared` | deny |

## 6. Conditions

| Condition | Holds when |
|---|---|
| `fixable-server` | The request goes through v1.1's spool to a managed server whose `write_policy` is `fixable`, past the hand-over |
| `switch-applied` | The server's replication switch is on with no reboot pending, the database is the server's, the destination is a node of the scenario, and no replication role exists for that database |
| `from-destination` | The connection comes from the destination node's address, to the role's one database, as a logical walsender or a plain connection; the provider's `pg_hba.conf` lines reject it otherwise, and reject every physical replication connection |
| `inactive-slot` | The slot exists on the server and no walsender holds it |
| `on-bastion` | The reader is logged in to the bastion as `player`, directly or through the player's shared connection |
| `declared` | The action is one the scenario's `panel:` declares for the button just pressed, with those arguments; `set-app-password` reads only the drop files for the declared target and the roles the declared applications use |
| `not-in-play` | Before the hand-over (setup, planting) or after the final answer (evaluation, teardown) |

## 7. Denial behaviour

| Attempt | What the actor sees | Rationale |
|---|---|---|
| A replication role requested with the switch off or pending | the event "refused: logical replication is off on `<server>`" or "… pending reboot" | the provider's order, as on a real service |
| A second role for the same database | the event "refused: `<role>` exists" | one role per database |
| A role's removal while it is connected | the event "refused: `<role>` is in use" | a running subscription is not cut under the players |
| The switch turned off with a logical slot left | the event "refused: logical slots exist on `<server>`: drop them first" | PostgreSQL would not start |
| A drop of an active slot | the event "refused: `<slot>` is active" | as a managed service refuses |
| The role connecting from another address, to another database, or for physical replication (`pg_basebackup`, `pg_receivewal`) | PostgreSQL's `pg_hba.conf` rejection | the provider's lines |
| `pg_drop_replication_slot` or another SQL slot function as `admin` or the role | PostgreSQL's "permission denied for function" | closed on a managed server |
| A physical command over the role's open walsender | **not blocked**: it runs, it is logged, and the evaluation names it a finding against the players | PostgreSQL cannot close it without a patched server; the game detects and judges |
| A `set-app-password` press with a drop file missing, readable by others, or malformed | the action fails; the press log and the panel's history say which role and why, never the value | a real team asks for the secret again |
| `log_min_messages` above `log` (`fatal`, `panic`) through `set-param` while the switch is on, or the switch turned on while the set holds one | the event "refused", with the bound | the walsender log must survive (master spec 6.4) |
| `log_min_messages` set by `admin` per database, per role or per session while the switch is on | PostgreSQL's "permission denied to set parameter" | the provider revoked `admin`'s `SET` on it for that time |
| A `log_line_prefix` without a timestamp or `%u` through `set-param` | the event "refused: `log_line_prefix` must keep `%m` or `%t`, and `%u`, on a managed server" | the evaluation reads who and when |
| The assistant asked to request a role, drop a slot, write the drop file or press | it declines in one sentence and says what it can do: explain, check, time it | its stance: it never acts for the players |
| The assistant asked to read the role's credentials file or a drop file | it declines in one sentence: they are credentials, which it never reads; its Claude Code settings deny the paths, OpenCode's permissions likewise | its credentials stance |

Every request outcome is a provider event, as v1.1's; every press
outcome is in the press log, as v1.2's.

## 8. Elevation, delegation and non-human actors

- **`provider`** creates the only role on a managed server that holds
  `REPLICATION`. Neither the players nor `admin` can create, alter or
  grant `REPLICATION`; `admin` cannot drop a slot or read `pg_authid`.
- **The replication role** is a delegation of read access to one
  database's published tables, from one address, for the length of a
  move: it reads only what the players grant it.
- **`panel`** reads the players' drop files on the bastion as root, as
  it claims the spool. It keeps the staged password where no player
  and no assistant path reaches it, on the GM's side or the
  application's scheduler node, never in a log, a state file, a page
  or a players' file (master spec 7).
- **No break-glass**: the GM agent runs none of these during play.

## 9. Audited operations

- **Every walsender command on a managed server** is logged
  (`log_replication_commands` on, never modifiable), and the evaluation
  reads them.
- **Every provider request**, as v1.1's events; **every press**, with
  which roles were staged for which target, as v1.2's press log.

## 10. Out of scope

- Server creation, deletion, stopping and snapshots: a later version.
- A second provider, and access across accounts.
- The customer's in-world roles and data access: the scenarios'
  governance, as before.

## 11. Known gaps

- **The physical path through a logical walsender.** Once the
  replication role's logical walsender is open, it accepts
  `BASE_BACKUP` (the whole cluster, password hashes included),
  `START_REPLICATION ... PHYSICAL`, `CREATE_REPLICATION_SLOT ... PHYSICAL`
  and `DROP_REPLICATION_SLOT` of any slot. PostgreSQL offers no way to
  close them without a patched server. The game logs them and judges
  the physical ones out of bounds; it does not block them. This is the
  game's integrity in a lab, accepted, not a security exposure of the
  project.
- **Dropping another slot over the walsender** is possible and allowed:
  a slot the players should have kept is their mistake to answer for.
- **The assistant's restraint is its stance**, as before: through the
  player's access it could write a drop file or submit a request. Its
  settings' deny list covers the two password paths and the new write
  verbs as far as command patterns can; a command naming them another
  way is held by the stance alone.
- **The out-of-bounds check reads a log.** It counts physical commands
  after the game's first hand-over, by a role other than `postgres`, on
  a non-local connection, and reads the parameter set's history and the
  per-database and per-role settings for a quieted log. A server whose
  log was lost (a disk filled to failure) leaves the GM to judge from
  what remains.
- **A restart loses the walsender log before it.** A restart restores
  the managed server's log from the hand-over snapshot, so walsender
  commands logged between the hand-over and the restart are gone, and
  the check cannot see them. Accepted: a restart is rare, asked for by a
  player and confirmed, and it also undoes whatever such a command
  achieved on the game's state.
- **The drop file is the players' own**: a password left readable by
  others is refused by the action, but nothing stops a player from
  writing it elsewhere.

## 12. Changes from v1.2's access model

- `provider`: creates and drops the replication role and its
  `pg_hba.conf` lines, drops slots, writes the role's credentials file.
- `panel`: reads the drop files, stages and uses a password.
- `admin`: loses `SET` on `log_min_messages` while the replication
  switch is on; `set-param` bounds it at `log` then, and refuses a
  `log_line_prefix` without a timestamp or `%u` at all times. Both change
  v1.1's managed envelope.
- Players: the replication switch, three new requests, a connection as
  the replication role from its destination, the drop file; the SQL
  slot functions closed to them on a managed server; physical commands
  over the walsender out of bounds.
- The assistant: reads the Replication block; never reads the role's
  credentials file or the drop files, never requests, presses or writes
  the drop file.
- The GM: reads the walsender log at evaluation; no new right during
  play.
