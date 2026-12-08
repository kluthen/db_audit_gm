# v1.3 — Interfaces (captures W1 to W3)

Status: v1 (2026-12-08), settled: capture W1 of the
[build plan](build-plan.md), recorded at wave 1's start, before any
code (spec D859–D861). Chunks 1, 2, 5 and 7 build to it; chunks 3, 4,
6 and 8 to 10 read it in later waves. Captures W2 and W3 will be §2 and
§3.

The [master spec](master-spec.md) and its companions win on behaviour.
This document fixes what they leave to the build: the names, keys,
types, paths, commands and texts that chunk owners share without seeing
each other's code. Nothing here is a chunk's to change. A change is a
plan revision, made by spec-writer. Code cites it as "capture W1
§1.<n>".

It was read against `dev` `e1f73165`: `tools/gm/model.py`
(`CHANGE_KINDS`, `_check_changes`, `_check_endpoint`,
`_check_constraints`, `_check_hba`, `_check_postgres_seeds`,
`_check_parameter_set`, `MODIFIABLE_SETTINGS`, `STATIC_SETTINGS`,
`pg_value`), `tools/gm/panelspec.py` (`ACTIONS`, `CUTOVER_BUTTONS`,
`CUTOVER_PARAMETERS`, `_cutover`, `_check_action`, `_Context`),
`tools/gm/panel.py` (`action_nodes`, `Panel.operations`,
`Panel.control`), `tools/gm/managed.py` (the include's format),
`tools/gm/execnode.py` (`exec_node`'s `stdin` and `argv`), the
`postgres` brick's managed mode (`gm-entrypoint` steps 4 and 6, the s6
`postgres/run`), and the scheduler's program (`control.py`'s
operations and `LiveState`, `runner.py`'s `secret_for` and `repoint`,
`schedule.py`'s standard input, the s6 `scheduler/run`).

## 1. Capture W1 (wave 1)

### 1.1 The `provider-move` change as loaded (chunk 1)

**Constants** in `model.py`:

```python
PROVIDER_MOVE = "provider-move"
CHANGE_KINDS = ("pg-major-upgrade", "schema-mapping", "replication-setup", "provider-move")
MOVE_METHODS = ("dump-restore", "logical", "blue-green")
RETIREMENT = "retirement"          # a deliverable of a provider-move from a Fogbank server only
EGRESS_KEYS = ("volume_gib", "estimate", "waiver")
EGRESS_WAIVERS = ("eligible", "not-eligible")
KEEP_BACKUPS, KEEP_MONITORING = "backups", "monitoring"
```

`CHANGE_ENTRY_KEYS` gains `egress`. `CHANGE_DELIVERABLES` is unchanged;
`retirement` is accepted beside its four on a `provider-move` only.

**The ends.** A *managed end* is a node whose `provider.kind` is
`managed-db`. A *self-managed end* is a node whose brick is `postgres`
and which has no `provider:` or a `provider.kind` of `vm`. On a
`provider-move` whose `from` and `to` are both present, each end is a
`postgres` node, exactly one of them managed. The *direction* is
`into` when `to` is the managed end, `out` when `from` is. A plan-only
`provider-move` (its issue expecting `propose`) may still omit both
ends, as v1.2's.

**As written**, beside v1.2's keys (v1.2 capture W1 §4):

```yaml
changes:
  - id: bring-bookings-home
    issue: I1
    kind: provider-move
    from: {node: bookings, engine: "19"}        # a managed-db server
    to: {node: bookings-own, engine: "19"}      # no provider
    methods_accepted: [logical, dump-restore]   # a non-empty subset of MOVE_METHODS
    constraints:
      downtime: {budget: 5m, best: 60s, producers: [ferry-web]}
      keep: [backups, monitoring]               # the two words the move's check reads (§1.1)
    egress: {volume_gib: 40, estimate: 3.2, waiver: not-eligible}   # optional
    deliverables: [plan, rollback, execution-report, retirement]
    ...
```

- `methods_accepted`, on a `provider-move`: each one of `MOVE_METHODS`.
  On the other kinds it stays free text, as today.
- `egress`, optional, on a `provider-move` leaving Fogbank only: `from`
  a Fogbank server (any `provider.kind`) and `to` a node with no
  `provider:`. Exactly its three keys: `volume_gib` a positive number
  (GiB), `estimate` a number at or above zero (the scenario's currency,
  after `price_scale`), `waiver` one of `EGRESS_WAIVERS`. The loader does
  not recompute the estimate from the rate (chunk 4's, wave 2).
- `retirement` in `deliverables`: on a `provider-move` whose `from.node`
  is a Fogbank server (any `provider.kind`).
- `keep`: entries stay free text; the entries exactly `backups` and
  `monitoring` are the ones master spec 9.2's "Backups and monitoring"
  check reads on an out-of-managed move (chunk 6). The loader requires
  neither.

**Normalised** (`Scenario.answer_key["changes"]`), every entry of every
kind gains two keys:

```python
{..., "egress": {"volume_gib": float, "estimate": float, "waiver": str} | None,
      "direction": "into" | "out" | None}     # None but on a provider-move with both ends
```

**Refusals** (each prefixed `gm/answer-key.yaml: changes[<id>]`, as
today's):

| Case | Text after the prefix |
|---|---|
| an end not a `postgres` node | `.<from\|to>.node: <node> is not a postgres node (a provider-move's ends are; v1.3 master spec 9.1)` |
| both ends managed | `: from <a> and to <b> are both managed-db servers; a provider-move has one managed end and one self-managed end (v1.3 master spec 9.1)` |
| both ends self-managed | `: from <a> and to <b> are both self-managed; a provider-move has one managed end and one self-managed end (v1.3 master spec 9.1)` |
| a method outside the list | `.methods_accepted: <m!r> is not one of dump-restore, logical, blue-green (a provider-move's methods)` |
| `egress` on another kind, or not leaving Fogbank | `.egress: only on a provider-move leaving Fogbank (from a Fogbank server to a node with no provider; v1.3 master spec 8)` |
| `egress` of another shape | `.egress: not {volume_gib, estimate, waiver}` |
| a bad figure or waiver | `.egress.volume_gib: <v!r> is not a positive number of GiB`; `.egress.estimate: <v!r> is not an amount (a number, 0 or more)`; `.egress.waiver: <v!r> is not eligible or not-eligible` |
| `retirement` elsewhere | `.deliverables: retirement: only on a provider-move whose from.node is a Fogbank server (v1.3 master spec 9.1)` |

### 1.2 A managed server's seeds: the loader's new checks (chunk 1)

On a node whose `provider.kind` is `managed-db`, beside v1.1's checks
(each refusal names its file or key as today's do):

- **`pg_hba.conf`**: a line whose first field is `host`, `hostssl` or
  `hostnossl` and whose database field (comma-separated) names
  `replication` is refused:
  `<rel>: line <n>: <fields>: a network line naming replication on a managed server: no physical replication reaches it but through the provider's reject (v1.3 master spec 6.2)`.
  `_check_hba`'s local-line rule (D164) is unchanged and still applies.
- **The parameter set** (`provider.parameters.set` and `.pending`):
  - `log_line_prefix`, when present, passes `log_prefix_problem`
    (§1.3): `<vp>: <value!r> <problem> (a managed server's log says who and when; v1.3 master spec 6.4)`;
  - the switch and the slot bounds pass `replication_setting_problem`
    (§1.3): `<vp>: <value> <problem> (the provider's envelope; v1.3 master spec 6.1)`;
  - when `fogbank.logical_replication` is on in `set` or in `pending`,
    `set.log_min_messages`, when present, passes
    `log_min_messages_problem` (§1.3):
    `<vp>: <value> is above log: with the replication switch on, the walsender commands' LOG lines must reach the log (v1.3 master spec 6.4)`.
- **`postgresql.conf`**, when the parameter set turns the switch on as
  above: a `log_min_messages` above `log` is refused the same way,
  `<rel>: log_min_messages: <value> is above log, and the parameter set turns the replication switch on (v1.3 master spec 6.4)`,
  since nothing in the provider's file overrides a seed value the set
  does not name.

`<vp>` is `scenario.yaml: nodes[<node>].provider.parameters.<set|pending>.<setting>`,
as `_check_parameter_set` writes it now.

### 1.3 The replication settings and the two log rules (chunk 1; chunk 3 calls them)

Chunk 1 writes these in `model.py`; chunk 3's provider calls the same
functions for `set-param`, so the loader and the provider never
disagree.

```python
REPLICATION_SWITCH = "fogbank.logical_replication"
SLOT_KEEP_SIZE = "max_slot_wal_keep_size"
SLOT_IDLE_TIMEOUT = "idle_replication_slot_timeout"
SLOT_IDLE_TIMEOUT_SINCE = "18"      # the first engine that has it
LOG_LEVELS = ("debug5", "debug4", "debug3", "debug2", "debug1", "info", "notice",
              "warning", "error", "log", "fatal", "panic")   # log_min_messages' order
LOG_MIN_MESSAGES_BOUND = "log"
```

- **The modifiable list**: `MODIFIABLE_SETTINGS` gains the three
  names; `STATIC_SETTINGS` gains `fogbank.logical_replication` (so it
  may stand in `pending`); the two bounds are dynamic, `set` only.
  `wal_level`, `max_wal_senders`, `max_replication_slots` and
  `log_replication_commands` stay off the list.
- **The provider's envelopes**, applied whatever the node's `knobs:`
  (a knob envelope for the same setting applies as well):

  | Setting | Values | Default (written by chunk 3) |
  |---|---|---|
  | `fogbank.logical_replication` | `on` or `off` (a YAML boolean reads as either) | `off` |
  | `max_slot_wal_keep_size` | a size with a unit (`kB`, `MB`, `GB`, `TB`), from `64MB` to the server's `provider.storage.size`; `-1` refused | a quarter of the allocated storage |
  | `idle_replication_slot_timeout` | a time with a unit (`s`, `min`, `h`, `d`), from `1h` to `7d`; `0` refused; only on engine 18 or later | `1d` |

- **`replication_setting_problem(setting, value, engine, storage) -> str | None`**:
  `None` within the envelope, else the reason, one of: `is not on or
  off`; `is not a size with a unit (64MB, 4GB)`; `is -1 (unlimited),
  which the provider refuses`; `lies below the envelope's min 64MB`;
  `lies above the server's allocated storage <storage>`; `is not a time
  with a unit (1h, 1d)`; `lies below the envelope's min 1h`; `lies above
  the envelope's max 7d`; `does not exist on engine <engine> (from 18)`.
  `engine` is the node's engine id, `storage` its `provider.storage.size`
  as written. `None` for any other setting.
- **`log_prefix_problem(value) -> str | None`**: scans the prefix's
  escapes (`%%` a literal; `%` then optional padding digits, a `-` sign
  included, then a letter). `None` when it holds a `%m` or `%t` escape
  and a `%u` escape; else `keeps no timestamp (%m or %t)`, `keeps no
  user (%u)`, or `keeps neither a timestamp (%m or %t) nor the user
  (%u)`.
- **`log_min_messages_problem(value) -> str | None`**: every level word
  of the value (a comma-separated list's every entry, a `<process
  type>:` prefix stripped) is in `LOG_LEVELS` at or below `log`: `None`;
  else `<value> is above log`; a word not in `LOG_LEVELS`: `<word> is
  not a log level`.
- **The provider's default `log_line_prefix`**, which chunk 3 writes
  into the parameter set's file when the set names none:
  `'%m [%p]: user=%u,db=%d,app=%a,client=%h '` (the seeds' usual
  prefix, with `%m`).

### 1.4 The `set-app-password` action and the `cutover` template's `credentials` (chunk 1)

**The action** joins `panelspec.ACTIONS` as `"set-app-password":
"password"`, written `set-app-password <apps> <target>`, expanded as
v1.2 capture W1 §3.3 (one argument per app, then the target). The
loader checks it as `repoint-apps`'s shape: at least one app, each a
scheduler node with a database connection (`app_database`), and a last
argument naming a node of the topology; the same texts (`takes <apps>
and a node`, `<node> is not a node`, `<node> has no database
connection ...`). It takes no option.

**`panelspec.app_connections(scenario, node) -> [(connection, role)]`**
(new, public): the application's database connections, as
`app_database(scenario, node)[1]` lists them, each with its `role:` in
`schedule.yaml` as seeded. `[]` for a node with none. Chunk 5's panel
reads the roles from it.

**`cutover`'s `credentials`**: `CUTOVER_PARAMETERS` gains `credentials`,
a YAML boolean, default `false`. Refusals (prefix `scenario.yaml:
panel.use[<i>]`): `.credentials: <v!r> is not true or false`;
`.credentials: the target is the source (<node>): no repoint takes a
staged password`.

With `credentials: true` the expansion adds one button, `password`,
placed after `stop` and before `start` (`freeze`, `stop`, `password`,
`start`, `rollback`, `close`); without it, v1.2's buttons exactly:

| Field | Value |
|---|---|
| `id` | `cutover-password` |
| `label` | `Give the application team the new password for <target label>` |
| `description` | `The team takes the new password you left for each of its roles in ~/panel/app-passwords/<target>/ and uses it from its next start on <target label>. The application keeps running meanwhile.` |
| `valid_in` | `[not-started, frozen, stopped]`, each kept only while it is the initial state or another remaining button's `moves_to` (so a blue/green declaration, which drops `stopped`, leaves `[not-started, frozen]`); an override's `valid_in` is taken as written |
| `moves_to`, `confirm`, `choice` | none |
| `repeatable` | `true` |
| `actions` | `set-app-password <apps> <target>` |
| `delay` | `0` |
| `ack` | `running`: `Giving the application team the new password since {time}`; `done`: `The application team holds a new password for <target label> since {time}`; `failed`: `Giving the new password failed at {time}` |
| `template` | `cutover` |

`override: {password: ...}` is valid only with `credentials: true`;
otherwise `password` is not among the known buttons and the existing
`not a button of cutover` text names it.

### 1.5 The password drop and the action's run (chunk 5b)

**The drop file**: `/home/player/panel/app-passwords/<target>/<role>`
on the bastion, one per target node and role. `/home/player/panel/` and
`/home/player/panel/app-passwords/` are `player:player` `0700`, made by
`bastion` 0.11.0's entrypoint (chunk 4, wave 2; chunk 5's tests make
them); `<target>/` is the players'.

**A good file**, read by the panel as root through exec on the bastion
(access model 8), walking from `/home/player` down with every component
opened without following a symbolic link:

- a regular file owned by `player`, its mode granting nothing to group
  or others (`mode & 0o077 == 0`), at most 4096 bytes;
- its content one password, optionally followed by one `\n`: 8 to 100
  characters, each printable ASCII without whitespace, `:` or `\`
  (`^[\x21-\x39\x3b-\x5b\x5d-\x7e]{8,100}$`, `PASSWORD_RE`, the same in
  `panel.py` and the scheduler's `control.py`).

**The run of `set-app-password <apps> <target>`**:

1. the roles: every role of `panelspec.app_connections(scenario, app)`
   for the apps in order, each once;
2. one exec on the bastion reads every role's file and judges it; any
   problem fails the action with every problem, joined by `; `, in the
   roles' order, and stages nothing:

   | Problem | Text (`<file>` is `~/panel/app-passwords/<target>/<role>`) |
   |---|---|
   | absent | `<file> is missing` |
   | a link, not a regular file, or not `player`'s | `<file> is not a file of player's` |
   | readable by others | `<file> is readable by others than player (chmod 600)` |
   | malformed | `<file>: the password must be one line of 8 to 100 printable characters, without whitespace, ':' or '\'` |

3. on each app in order, for each of its database connections,
   `gm-scheduler-control stage-password <connection> <target>` as root
   through exec, the password on standard input (§1.6), never in an
   argument or the environment; every app even after one fails, the
   first error line kept as v1.2's (`<node>: <line>`; exit 3
   `<node>: outcome unknown`); exec timeout 60 s.

**Its marks** (v1.2 capture W2 §13.1's events):

- `action_nodes`: the apps, the target left out, as `repoint-apps`'s.
- Each `action` event of the action carries two more keys, `target`
  (the node) and `roles` (the step 1 list). The `done` event's
  `message` is `the application team holds a new password for
  <target>`; a failed one's, the step 2 text or the step 3 error line.
- When the press fails on a step 2 problem, its `complete` event's
  `message` (and so the history's `text`) is the failed ack, then `: `,
  then the step 2 text; a failure at step 3 keeps the plain failed ack,
  as every v1.2 action's.
- No event, state file, page, log line or exception text holds a
  password.

### 1.6 The scheduler's `stage-password` and `repoint`'s password (chunk 5a)

In `scheduler` 0.6.0 (`gm_scheduler.VERSION` `"0.6.0"`, image
`127.0.0.1:5000/dbagm/scheduler:0.6.0`).

**`gm-scheduler-control stage-password <connection> <node>`**, joining
`OPERATIONS` (v1.2 capture W1 §6.1's wrapper, caller and exits):

- the password on standard input, read whole by the wrapper (at most
  4096 bytes), one trailing `\n` dropped, checked against `PASSWORD_RE`
  (§1.5); then sent to the program over the control socket;
- `<connection>` an SQL connection of the schedule (`CONN_RE`),
  `<node>` a node name (`NODE_RE`);
- the program keeps it as the password staged for that connection and
  node, replacing an earlier one; it touches no open session or pool;
- exit 0, standard output `control op=stage-password status=done
  connection=<c> node=<n>` (no `already`, whatever was staged before);
  exit 1 the program not running; exit 2 `no connection <c> in the
  schedule`, `<c> is not an SQL connection`, `<node>: not a node name`,
  or `stage-password: the password on standard input is not 8 to 100
  printable characters without whitespace, ':' or '\'`; exit 3 as
  v1.2's.

**Where the staged passwords are kept** (master spec 7's constraint):

- in the program's memory, as the scheduler's role passwords are;
- for a restart of the program within the container, in
  `/run/gm-scheduler/passwords` (directory `root:root` `0700`, file
  `root:root` `0600`, rewritten atomically by the wrapper as root once
  the program has confirmed), one line per staged password,
  `staged <connection> <node> <password>`; the s6 `scheduler/run` script
  passes its lines on the program's standard input after the
  `credential` lines and before `schedule` (`schedule.py`'s framing
  gains the line);
- never in `control.json`, the log, the status or loaded files, or any
  file of the players'. `/run` is emptied at each container start, so a
  node's restart and a game's restart leave none (master spec 9.3).

**The password a connection uses on a node** (`resolve(c, N)`): the
one staged for `(c, N)`, else the one `c` last used on `N` (kept in
memory), else the one it uses now.

- **`repoint <connection> <node>`**: the connection's password becomes
  `resolve(c, N)`, recorded as last used on the node it leaves; its
  pools close as today when the host or the password changes. Its line
  gains `password=staged|last|current`, which rule gave it:
  `control op=repoint status=done connection=<c> node=<n> password=<rule>`,
  with `message="already"` only when neither the host nor the password
  changed. Pointing back at the schedule's own host still ends the
  repoint in `control.json`.
- **`run-job --on <c>=<N>`**: the run's session on `N` uses
  `resolve(c, N)`, changing nothing kept.
- **At a start of the program**: each SQL connection uses the password
  staged for the node it points at (its `repointed` node from
  `control.json`, else its own host), else its role's.
- **`status`** gains one line after `repointed`: `staged-passwords
  <connection>=<node>,...`, sorted, or `-`; names only.

### 1.7 `postgres` 0.8.0: the managed mode (chunk 2)

`postgres` 0.8.0, image `127.0.0.1:5000/dbagm/postgres:0.8.0` (other
engines' keys as v1.2 capture W1 §2.1). `model.MANAGED_DB_SINCE` stays
`"0.6.0"`. Every pin and every `postgres` fault's `applies_to` moves to
0.8.0 beside the versions it names (chunk 2, the shared lists); a
`scheduler` pin and every `scheduler` fault's `applies_to` gain 0.6.0
likewise (chunk 5). Outside the managed mode nothing
changes.

**The provider's trailer**, appended to `postgresql.conf` at seed time
(`gm-entrypoint` step 4), gains one line:

```
# --- Fogbank Cloud: the provider's, DO NOT TAMPER (gm-entrypoint) ---
allow_alter_system = off
log_replication_commands = on
include_if_exists = '/etc/fogbank/params.conf'
```

The provider never writes `log_replication_commands`, and it is off the
modifiable list (§1.3), so nothing after the trailer changes it.

**The provider's block in `pg_hba.conf`**: at seed time, the managed
mode writes the file as these two lines, then the seed verbatim:

```
# --- Fogbank Cloud: the provider's replication lines, DO NOT TAMPER (begin) ---
# --- Fogbank Cloud: the provider's replication lines (end) ---
```

The block is empty at start. Chunk 3 (wave 2) rewrites only the lines
between the first line equal to the first marker and the first line
after it equal to the second, keeping both markers; a file without
them is the provider's error, not repaired. `gm-reload-db` and
`gm-restart-db` restore the file's owner and mode and leave its content.

**The slot functions** (master spec 6.3): at initdb, in the managed
mode's single-user step, `EXECUTE` is revoked from `PUBLIC` on every
overload in `pg_catalog` of `pg_create_physical_replication_slot`,
`pg_create_logical_replication_slot`,
`pg_copy_physical_replication_slot`, `pg_copy_logical_replication_slot`,
`pg_drop_replication_slot`, `pg_replication_slot_advance`, and every
function whose name begins `pg_logical_slot_`; found by name in
`pg_proc`, not by a fixed signature, so 17 and 19 are served alike.
Nobody is granted them back. The stack test's assertion: no such
function is executable by `admin` (`has_function_privilege`), each name
matches at least one function, and a call as `admin` fails with
SQLSTATE `42501`. `postgres`, a superuser, is unaffected.

### 1.8 What the faults rely on (chunk 7)

- **Versions**: a fault for a `postgres` node names 0.8.0 in its
  `applies_to`; one planted on a managed server also gives `engines:
  ">=17"`, as `managed-pending-reboot` does.
- **Planting on a managed server**: a state fault's scripts run as root
  through exec, as on any node; SQL as `postgres` over the node's own
  socket is a superuser's, so §1.7's revocations do not stop it, and it
  is no walsender command and never counted out of bounds.
- **A logical slot needs `wal_level = logical`**: on a managed server
  that comes only from the switch, written by the provider (chunk 3,
  wave 2). So `pg-logical-slot-retained` on a managed server states as
  a precondition that the server's parameter set seeds
  `fogbank.logical_replication: on` in `set`; chunk 7's managed planted
  test seeds that, and also `wal_level = logical` in its node's seed
  `postgresql.conf`, which carries it in wave 1 and which the
  provider's file overrides with the same value from wave 2.
- **The log**: every walsender command is logged (§1.7), with the
  provider's default prefix (§1.3) from wave 2 or the set's own, which
  keeps a timestamp and `%u`.

### 1.9 Who builds what

| Section | Built by | Read by |
|---|---|---|
| §1.1 | chunk 1 | 6, 8, 9, 10 |
| §1.2 | chunk 1 | 3, 7 (the switch in a seed), 8 to 10 |
| §1.3 | chunk 1 (the list, envelopes and functions) | 3 (`set-param`, the default prefix), 6, 8 |
| §1.4 | chunk 1 | 5, 8 (the `control-panel` skill), 10 |
| §1.5 | chunk 5b | 4 (the bastion's folders, the players' page), 8, 10 |
| §1.6 | chunk 5a | 5b, 8 |
| §1.7 | chunk 2 | 3 (the block, the trailer), 6 (the log), 7 |
| §1.8 | chunk 7 | 9, 10 |
