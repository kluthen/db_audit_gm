# v1.3 — Interfaces (captures W1 to W3)

Status: v4 (2026-12-09): §3.4, the panel lint and node names, added in
wave 3 for chunk 11 (spec D884). v3 (2026-12-09), settled: capture W3
(§3) recorded at wave 3's start, before any code (spec D879–D882);
chunks 8, 9 and 10 build to it. v2 (2026-12-08): capture W2 (§2) recorded at wave 2's
start, before any code (spec D862–D869), with wave 1's three accepted
departures written into W1 (§2.11). Chunks 3, 4 and 6 built to it. v1
(2026-12-08): capture W1 (§1) of the [build plan](../../archive/v1.3/build-plan.md),
recorded at wave 1's start (spec D859–D861); chunks 1, 2, 5 and 7 built
to it.

The [master spec](master-spec.md) and its companions win on behaviour.
This document fixes what they leave to the build: the names, keys,
types, paths, commands and texts that chunk owners share without seeing
each other's code. Nothing here is a chunk's to change. A change is a
plan revision, made by spec-writer. Code cites it as "capture W1
§1.<n>", "capture W2 §2.<n>" or "capture W3 §3.<n>".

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
panel.use[cutover]`, as every cutover parameter's; amended, §2.11):
`.credentials: <v!r> is not true or false`;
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
mode's single-user step, in each of `postgres`, `template1` and
`template0` (function privileges are per database, so a database
`admin` creates from either template is closed too; amended, §2.11),
`EXECUTE` is revoked from `PUBLIC` on every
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
  `applies_to`; one planted on a managed server only also gives
  `engines: ">=17"`, as `managed-pending-reboot` does. A fault that
  serves self-managed nodes on 13 too gives no `engines` range, the
  loader holding managed servers at 17 or later (amended, §2.11).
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

## 2. Capture W2 (wave 2)

Read against `v1.3-w1` `a3ad64a4` (wave 1's four chunks merged):
`tools/gm/provider.py` (`ACTIONS`, `HOOKS`, `Context`, `Provider.round`,
`run_turn`, `build_state`, `refresh_managed`, `players_form`),
`tools/gm/managed.py` (`Include`, `parse_include`, `include_text`,
`_LINE_RE`, `status_sql`, `Server`, `check_setting`, `_set`,
`_final_status`, `initialize`, `server_state`, `deliver_script`),
`tools/gm/model.py` (chunk 1's §1.3 names, `CHANGE_ENTRY_KEYS`,
`_check_changes`), `tools/gm/render.py` (`build_stack`,
`initial_fogbank_state`, `price_list`), `tools/gm/fogbank.py` (`bill`'s
`dimensions`), `tools/gm/changes.py`, `checks/change/`, the `postgres`
brick's `gm-entrypoint` (the block, the trailer, `FOGBANK_SET_PARAMETERS`)
and its stack test's chunk 2 section, the bastion's `fogbank`,
`gm-fogbank-request`, `render-console` and `fogbank-form`; v1.1's
capture W2 (`specs/versions/v1.1/fogbank-interfaces.md` §3 to §7), whose
rules hold here unless this section says otherwise.

### 2.1 The address the provider writes, and the host players use (chunk 3)

**What swarm does** (measured 2026-12-08 on Docker 29.10, one host, an
overlay network, three services; v1.1's partners measure in
`bricks/postgres/docs/gm.md` found the same):

| The client connects to | The server sees the connection from |
|---|---|
| `<service>`, the default `endpoint_mode: vip` | the network's load-balancer address (`<network>-endpoint`), the same for every client on that host |
| `tasks.<service>` | the client's task address |
| `<service>` with `endpoint_mode: dnsrr` | the client's task address |

So a `/32` line for the destination cannot work through a VIP, and a
line for the load-balancer address would let every node on the host in.

**Settled** (spec D862):

- **A `managed-db` server's service renders with `deploy.endpoint_mode:
  dnsrr`** (`render.build_stack`, chunk 3). Its name then resolves to its
  task's address, and every client arrives from its own task's address.
  Other services, `vm` servers included, keep `vip`. Published ports are
  already `mode: host` (`localimpl`), which `dnsrr` requires.
- **Players, subscriptions and applications connect to `<server>`**, as
  to any node; `tasks.<server>` gives the same address. Nothing in the
  players' documents names `tasks.`.
- **The provider writes the destination's task address**, `/32`, read
  from the destination's running container on the game's network
  (`impl["network"]`): `execnode.node_container` for the container, then
  `docker inspect` of its `NetworkSettings.Networks.<network>.IPAddress`
  through `docker.for_service` (any host of the game). Master spec 6.2's
  intent holds whole: only the destination may connect as the role.
- **What changes for every managed server**, from v1.1's scenarios on:
  between a task's stop and its successor's start the name does not
  resolve (a client reads "could not translate host name" instead of
  "connection refused"), and a client that caches a resolution past a
  reboot or a resize reconnects to a gone address until it resolves
  again (`pgbouncer`'s `dns_max_ttl`, 15 s by default). A service at zero
  replicas (the deployment's first moments) does not resolve either.
  Chunk 3 runs v1.1's managed, provider and request stack tests and the
  smoke to confirm nothing else depended on the VIP.
- **The players' own `pg_hba.conf` lines on a self-managed node** (into
  managed, the target subscribing to the source) still see the
  load-balancer address through the VIP, as since v0.1: unchanged, out
  of this version.

### 2.2 The switch in the parameter set (chunk 3a)

**The include gains a third kind of line**, the provider's own
(`managed.py`): `<name> = '<value>'  # provider: <tag>`, `PROVIDER_MARK
= "  # provider: "`, the tag `switch` or `default`. `_LINE_RE` reads the
three marks (`fogbank`, `gm`, `provider`); `Include` keeps them in
`provider`, `[[name, value, tag]]`, never in `params`. The file's order:
the header, `allow_alter_system = off`, the `# fogbank:` marks, **the
provider's lines**, the set's lines, the GM's lines (spec D694). So the
set's own `log_line_prefix` or slot bound wins over the provider's
default, and the GM's fill lines win over all.

**The switch's lines** (tag `switch`), rewritten in the same edit as the
set's `fogbank.logical_replication` (`set-param`, the GM's `params`,
`initialize`'s set and its planted `pending`):

| The set holds | The provider writes (tag `switch`) |
|---|---|
| `on` | `wal_level = 'logical'`, `max_wal_senders = '10'`, `max_replication_slots = '10'` |
| `off` | `wal_level = 'replica'` |
| nothing (the switch not named) | nothing: the seed's `postgresql.conf` governs, as in v1.1 |

**The slot bounds' defaults** (tag `default`), written while the set
holds the switch `on`, each only when the set names no value of its
own, removed when it goes `off` (the set's own values stay where the
players put them; they bound no slot without the switch):

- `max_slot_wal_keep_size = '<n>MB'`, `n` a quarter of
  `parse_size(provider.storage.size)` in MiB, rounded down;
- `idle_replication_slot_timeout = '1d'`, only when
  `localimpl.node_engine(ctx.impl, ctx.server, ctx.scenario)` is 18 or
  later.

**The default prefix** (tag `default`):
`log_line_prefix = '<model.DEFAULT_LOG_LINE_PREFIX>'`, written by
`initialize` in every game's fresh include, on every managed server,
whatever the switch, when the scenario's set names no
`log_line_prefix`. It stays when the players later set their own (theirs
comes after it and wins).

**The switch's state.** `fogbank.logical_replication` is a placeholder
setting, which PostgreSQL never marks `pending_restart`. Its state is
`pending` while any of its `switch` lines' names is in `pg_settings`'
`pending_restart`, else `applied`; `server_state` reports it so in
`parameters` and `pending_reboot`, and `_final_status` counts it, so
the server is `pending reboot` after the switch is turned either way
until a reboot. The `switch` and `default` lines never appear in
`parameters` (§2.7 shows the bounds in force).

**Refusals** of an edit naming the switch or a bound (`requests.
Refusal`, nothing written), after v1.1's checks (`check_setting`: the
list, the knob envelope):

| Case | The outcome's message |
|---|---|
| a value outside the provider's envelope (§1.3) | `<setting>: <value> <model.replication_setting_problem(...)>`, `engine` the node's engine id, `storage` its `provider.storage.size` |
| the switch to `off` while a logical slot exists (`pg_replication_slots`, `slot_type = 'logical'`, not temporary) | `logical slots exist on <server>: drop them first` |
| the switch to `off` while a replication role exists (§2.4) | `replication roles exist on <server>: drop them first` (spec D873) |
| the switch to `on` while the set holds a `log_min_messages` above `log` | `log_min_messages is <value>, above log: set it to log or below before turning logical replication on` |

### 2.3 The log rules and the master user's `SET` (chunk 3a)

- **`log_line_prefix`**, every managed server, every edit: refused when
  `model.log_prefix_problem(value)` is not `None`, with master spec
  6.4's text, `log_line_prefix must keep %m or %t, and %u, on a managed
  server`.
Each rule judges the set as the edit would leave it, so one `params`
naming both the switch and `log_min_messages` is judged whole.

- **`log_min_messages`** while the set holds the switch `on` (applied or
  pending): refused when `model.log_min_messages_problem(value)` is not
  `None`, `log_min_messages: at most log while logical replication is
  on` (the bound, access model 7).
- **The master user's `SET`**: in the same edit that sets the switch
  `on`, after the include is written and reloaded, the provider runs as
  `postgres` `REVOKE SET ON PARAMETER log_min_messages FROM
  fogbank_admin`; in the edit that sets it `off`, `GRANT SET ON
  PARAMETER log_min_messages TO fogbank_admin`. `initialize` does the
  same for a scenario's set or planted `pending` holding `on`. Revoking
  at the edit rather than at the reboot is stricter by a few minutes
  and needs no reconciling: no replication role can exist before the
  switch is applied (§2.4), nor after it is turned off (§2.2), and the
  catalog and the include are restored together at a game restart (both
  in the hand-over snapshot). The grant follows the entrypoint's form
  (`FOGBANK_SET_PARAMETERS`): no grant option.

### 2.4 The three requests (chunk 3b)

**Verbs** (v1.1 W2 §6.1's request form; every argument a name, §3 of
it), each an `ACTIONS` entry, `kinds ("managed-db",)`, `write True`,
`turn True`, `origins ("cli", "console", "gm")`, its handler in
`managed.py`:

| Verb | `args`, in order | Handler |
|---|---|---|
| `replication-role` | `server`, `database`, `destination` | `tools.gm.managed:replication_role` |
| `drop-replication-role` | `server`, `database` | `tools.gm.managed:drop_replication_role` |
| `drop-slot` | `server`, `slot` | `tools.gm.managed:drop_slot` |

The dispatcher's checks (origin, hand-over, server, kind, `fixable`) run
first, as for every verb; a `report-only` server refuses with `not
permitted on this server`. The role's name is `fogbank_repl_<database>`
(`REPLICATION_ROLE_PREFIX = "fogbank_repl_"`).

**`replication-role`**, its refusals in this order (each the outcome's
message after `refused: `):

| Case | Message |
|---|---|
| the set does not hold the switch `on` | `logical replication is off on <server>` |
| it does, pending (§2.2) | `logical replication is pending reboot on <server>` |
| `database` not one of the server's (`Status.databases`) | `<database> is not a database of <server>` |
| the role's name longer than 63 bytes | `<database>: the role fogbank_repl_<database> would be longer than 63 characters` |
| `destination` not a node of the scenario | `<destination> is not a node` |
| `destination` the server itself | `<destination> is <server> itself` |
| the role exists (`pg_roles`) | `fogbank_repl_<database> exists` |
| the destination has no running container | `<destination> is not running: its address cannot be read` |

Then, `modifying` (`creating the replication role for <database>`):

1. a password: 32 characters from `[A-Za-z0-9]` (`secrets.choice`),
   which also passes `PASSWORD_RE` (§1.5);
2. its SCRAM-SHA-256 verifier computed by the provider (RFC 5802, 4096
   iterations, a 16-byte random salt: `SCRAM-SHA-256$4096:<salt>$<StoredKey>:<ServerKey>`,
   base64), then as `postgres`, through `Server.sql` (standard input,
   `UNSEEN_SQL` first), `CREATE ROLE "fogbank_repl_<database>" LOGIN
   REPLICATION PASSWORD '<verifier>'`: no other attribute, no
   membership; the plaintext reaches no statement, argument, environment,
   event, log line or exception text;
3. the block rewritten with the role's lines (§2.5), reloaded, and
   `pg_hba_file_rules` read back: a line in error puts the previous
   file back, reloads, and fails;
4. the credentials file delivered (§2.6).

A failure at 3 or 4 undoes what was done (the lines, then the role) and
the outcome is `failed` with the step's reason. Done: `fogbank_repl_<database>
created for <destination>; its credentials are in
~/fogbank/<server>/replication-<database>`.

**`drop-replication-role`**:

| Case | Message |
|---|---|
| no role `fogbank_repl_<database>` | `fogbank_repl_<database> does not exist on <server>` |
| a session of the role exists (`pg_stat_activity.usename`) | `fogbank_repl_<database> is in use` |

Then the role's lines removed from the block and reloaded; the session
check again (a session that came in meanwhile puts the lines back and
refuses the same way); then, as `postgres`, `DROP OWNED BY` the role in
every database that takes connections (it revokes the players' grants
to it), and `DROP ROLE`. The credentials file stays in the players'
home: it is theirs, and its password is dead. Done:
`fogbank_repl_<database> dropped`.

**`drop-slot`**:

| Case | Message |
|---|---|
| no such slot (`pg_replication_slots`, temporary slots not counted) | `<slot> is not a slot of <server>` |
| the slot `active` | `<slot> is active` |

Then, as `postgres`, `pg_drop_replication_slot('<slot>')` in the slot's
database (a logical slot's; `postgres` for a physical one). A slot that
turned active meanwhile (SQLSTATE `55006`) is refused as above. Done:
`<slot> dropped`.

### 2.5 The block in `pg_hba.conf`, kept current (chunk 3b)

**Its content** between §1.7's two markers, for each role in creation
order, four lines (the database double-quoted, so a database named like
a keyword stays a name):

```
# fogbank: replication-role fogbank_repl_appdb database appdb destination bookings-own
host replication fogbank_repl_appdb all reject
host "appdb" fogbank_repl_appdb 10.0.1.7/32 scram-sha-256
host all fogbank_repl_appdb all reject
```

The `# fogbank:` line is the provider's record of the destination (the
catalog has none). The provider reads the file as root through exec
(`cat`), rewrites it GM-side and writes it back as root: a temporary file
in `/etc/postgresql`, `root:root` `0644`, renamed over it; then
`managed.reload_line`. A file without the markers fails the request
(`pg_hba.conf has no provider's block`), never repaired (§1.7). A block
line whose role does not exist (a game restart restores both the
catalog and the file from the hand-over, so this arises only by hand)
is dropped at the next rewrite.

**Keeping the address current** (master spec 6.2's last point):

- a new hook, `HOOKS["refresh_replication"] =
  "tools.gm.managed:refresh_replication"`, `refresh_replication(ctx) ->
  bool`, called by `Provider.round()` after `initialize_round`, for each
  `managed-db` server whose last `server_state` lists a role, never
  during a change: `Provider` holds a lock per server around each turn
  (`run_turn`) and around the hook;
- it compares each role's destination's running container
  (`node_container`) with the one it saw last (in memory); when it
  differs, it reads the destination's address (§2.1) and, when that
  differs from the block's, rewrites the role's line and reloads; a
  destination with no running container is left for a later round;
- no event, no status change: the players requested nothing. One line
  on the provider's standard error, `fogbank: <server>: <role>:
  destination <node> now at <address> (was <address>): pg_hba.conf
  rewritten`;
- so a subscription from a restarted destination is refused for at most
  one loop round (5 s) and its own retry, logged on the server as any
  rejected connection.

### 2.6 The credentials file (chunk 3b; chunk 4 documents it)

`/home/player/fogbank/<server>/replication-<database>` on the bastion,
written as `player` through exec (the password on standard input, never
in an argument): `umask 077`, `mkdir -p` the directory, `chmod 0700`
it, a temporary file there, `chmod 0600`, renamed over any earlier one.
`bastion` 0.11.0 creates `/home/player/fogbank/` (`player:player`
`0700`, §2.9); the provider does not rely on it. Its content, libpq's
keywords, one per line, after one comment:

```
# Fogbank Cloud: replication role for database appdb on bookings, from bookings-own only
host=bookings
port=5432
dbname=appdb
user=fogbank_repl_appdb
password=<the password>
```

So `grep -v '^#' <file> | tr '\n' ' '` is a connection string for
`CREATE SUBSCRIPTION ... CONNECTION`. `host` is the server's name
(§2.1), `port` the brick's `sql` port.

### 2.7 The state file's Replication block (chunk 3; chunk 4 shows it)

A managed server's `managed` mapping (v1.1 W2 §4.6) gains `replication`:

```json
"replication": {
  "switch": {"value": "on", "state": "applied"},
  "bounds": [{"name": "max_slot_wal_keep_size", "value": "51200MB", "source": "default"},
             {"name": "idle_replication_slot_timeout", "value": "1d", "source": "default"}],
  "roles": [{"role": "fogbank_repl_appdb", "database": "appdb",
             "destination": "bookings-own", "in_use": true}],
  "slots": [{"slot": "repat_sub", "type": "logical", "database": "appdb",
             "active": true, "retained_bytes": 1048576, "wal_status": "reserved"}]}
```

- `switch.value`: `on` or `off` as the set holds it, `off` when it names
  none; `state`: `applied` or `pending` (§2.2).
- `bounds`: the two settings in force while the set holds `on`, each
  with its value and whether it is the provider's `default` or the
  players' `set`; `[]` while `off`. `idle_replication_slot_timeout` is
  absent below engine 18.
- `roles`: every role `fogbank_repl_%` with `rolreplication`, by name;
  `destination` from the block's record, `null` without one; `in_use`
  whether a session of it exists. The address is not shown.
- `slots`: `pg_replication_slots` but temporary slots, by name;
  `retained_bytes` `pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)`,
  `null` without a `restart_lsn`; `wal_status` as PostgreSQL gives it
  (`lost` once the bound invalidated it).
- **Read by** `server_state` (`status_sql` gains the roles, slots and
  sessions; the block is read with `pg_read_file` as `postgres`), so it
  is refreshed with the parameter state: each minute and after each
  change (spec D764).
- **What `render` writes** (`_server_state`): `switch` from the
  scenario's `set` (`off` when unnamed), `state` `applied`; `bounds`,
  `roles`, `slots` `[]`.

### 2.8 The events chunk 6 reads (chunk 3's)

No new event kind. A parameter-set change stays v1.1's `set-param` (or
the GM's `params`) `request` event, its `args` naming the setting and
value, and its `outcome` event; the switch is `fogbank.logical_replication`
among them. The three new verbs' `request` events carry their `args`
(§2.4, never a password) and their `outcome` events the messages above.
The provider's lines (§2.2), its grants (§2.3) and its address refreshes
(§2.5) write none. `players_form` is unchanged.

### 2.9 `bastion` 0.11.0 (chunk 4)

Image `127.0.0.1:5000/dbagm/bastion:0.11.0`; every pin moves to it
(shared lists).

- **The wrapper** (`gm-fogbank-request`), `%VERBS` and `@ORDER` gain, in
  this order after `download-log`: `replication-role` `[server database
  destination]`, `drop-replication-role` `[server database]`,
  `drop-slot` `[server slot]`; each argument a name, checked as today.
- **The CLI** (`fogbank`): the three write verbs with those arguments,
  in its usage and header, waiting for the outcome as every write verb
  (60 s, the same exits). `fogbank show <server>` and the console's
  server page show a **Replication** block on a managed server from
  §2.7: "Logical replication: on", "off" or "on (pending reboot)"; the
  bounds in force with `(default)` or `(set)`; the roles (role,
  database, destination, in use); the slots (slot, type, database,
  active, retained WAL in MiB, status). The layout is chunk 4's.
- **The console's forms**, in the server page's Requests section on a
  `fixable` managed server: one per verb, posting `kind=fogbank`, the
  `verb` and the arguments by their `args` names to
  `/console/request`; `fogbank-form`'s `%KINDS{fogbank}` gains the
  three verbs with the wrapper's argument lists, nothing else of it
  changes.
- **Data transfer out** (master spec 8): `fogbank.TRANSFER_OUT_PER_GIB
  = Fraction(2, 25)` (0.08 a GiB before `price_scale`); the state file
  gains a top-level key after `storage`, `"transfer_out": {"per_gib":
  <the rate times price_scale, to the cent>}`, written by
  `render.initial_fogbank_state` (so by the provider too); `fogbank
  types` and the console's types and prices give it as "Data transfer
  out (leaving Fogbank): <per_gib> <currency> a GiB, not metered"; the
  budget page's "By dimension" gains a third row, "Data transfer out",
  its rate and "none recorded this period". `fogbank.bill` and its
  `dimensions` are unchanged: nothing is metered, so nothing is billed.
- **The players' home**: the entrypoint creates `/home/player/panel/`,
  `/home/player/panel/app-passwords/` (§1.5) and `/home/player/fogbank/`,
  each `player:player` `0700`, when absent, leaving an existing one's
  content.
- **Documents**: `fogbank.md` (the Replication block, the three
  requests and their refusals, the credentials file of §2.6, "Leaving
  Fogbank" with the exit waiver), `panel.md` (the drop file of §1.5 and
  its checks), `player.md` (the out-of-bounds rule: a physical
  replication command against a managed server is out of bounds).

### 2.10 The move's change checks (chunk 6)

**Each check's figures come from its `end_state` entry** (spec D876): a
change check entry may carry `expect:`, a mapping, the check's own
expectation (the roles, owners, settings, extensions, jobs the answer key
lists). The loader (`model._check_changes`, chunk 6) refuses an
`expect` that is not a mapping (`<cp>.expect: not a mapping`) and reads
nothing else of it; each script checks its own keys and exits 2 naming
a missing one.

**The variables** (beside v1.2 W3 §15.2's), for every check of a
`provider-move` (`changes.change_env`):

| Variable | Value |
|---|---|
| `CHANGE_DIRECTION` | `into` or `out` (§1.1's `direction`) |
| `CHANGE_KEEP` | `constraints.keep` as one-line JSON, `[]` when empty |
| `CHANGE_CHECK_EXPECT` | the entry's `expect` as one-line JSON, `{}` without one (every change kind) |
| `CHANGE_HANDOVER_AT` | the game's first hand-over (`aging.handover_instant`), `YYYY-MM-DDTHH:MM:SSZ`, empty when unknown |
| `CHANGE_SWITCH_SPANS` | the spans the source's set held the switch `on`, space-separated `<start>/<end>` (UTC, `YYYY-MM-DDTHH:MM:SSZ`; `<end>` `now` while still on): the scenario's `set` and planted `pending` from the hand-over, then each `done` `set-param` or `params` on the source in the events file; empty when never on |
| `CHANGE_SET_BREACHES` | from the same replay: each moment the set held a `log_min_messages` above `log` while the switch was on, `<at> <value>` separated by `; `; empty when none (the provider refuses it, so a breach means a bypass) |
| `CHANGE_LOG_PREFIXES` | every `log_line_prefix` in force on the source since the hand-over (the set's, else the provider's default, §2.2), newline-separated, oldest first |

Scripts read JSON through `psql` (the `postgres` brick) or `python3`
(the scheduler's).

**The standard scripts** (`checks/change/`, new; each exit 0 passed, 1
failed, 2 an error; one line; run as root):

| Script | Runs on | `expect` | Passes when |
|---|---|---|---|
| `move-roles.sh` | `to.node` | `{roles: [<role>...], within: <s, default 60>}` | each role exists with `LOGIN` and a network session of it shows on the target within `within` seconds (the application logged in with what it uses) |
| `move-ownership.sh` | `to.node` | `{databases: [<db>...], owners: [<role>...]}` | every schema but the system's, relation, sequence, function and type (not an extension's member) in those databases is owned by one of `owners`; the schema `public` left to `pg_database_owner` counts as owned, and an array type or a relation's row type follows its base object (spec D878) |
| `move-settings.sh` | `to.node` | `{settings: {<name>: <value>}}` | each setting's value in force equals the expected one, compared in its base unit, and comes from the parameter set's file into managed (`pg_settings.sourcefile` the include), from a configuration file out of it; one pending a restart fails |
| `move-extensions.sh` | `to.node` | `{extensions: [{name, database, or: [<name>...]}]}` | each `name`, or one of `or`, is installed in `database` |
| `move-jobs-scheduler.sh` | `on:` a scheduler node | `{jobs: [{runs: <text>}]}` | for each, a job of `jobs.yaml` whose query holds `runs`, its connection on `to.node`, has a `phase=end status=ok` run in the log after `CHANGE_HANDOVER_AT` (into managed) |
| `move-jobs-cron.sh` | `to.node` | `{jobs: [{runs: <text>}]}` | for each, an active entry of `postgres`'s crontab, or of `cron.job` where `pg_cron` is installed, whose command holds `runs` (out of managed) |
| `move-no-slot.sh` | `on:` `from.node` | `{except: [<slot>...]}`, optional | no slot but the temporary ones and `except` (a fault's planted slot) remains on the source |
| `move-no-role.sh` | `on:` `from.node` | none | no `fogbank_repl_%` role remains on the source |
| `move-backups.sh` | `to.node` | none | `CHANGE_KEEP` names `backups` and the target has a scheduled backup: an active entry of `postgres`'s crontab running `pg_basebackup`, `pg_dump` or `pg_dumpall`, or `archive_mode` on with a non-empty `archive_command`; exit 0 "not required" when `keep` does not name it |
| `move-monitoring.sh` | `to.node` | `{roles: [<role>...]}`, optional | `CHANGE_KEEP` names `monitoring` and a network session of one of `roles` (default: the members of `pg_monitor` but `gm_check`) shows within `MOVE_MONITORING_SECONDS` (default 60) s; "not required" as above |
| `move-within-bounds.sh` | `on:` `from.node` | none | out of managed: the source's log files hold no `received replication command:` line for `BASE_BACKUP`, or for `START_REPLICATION` or `CREATE_REPLICATION_SLOT` without `LOGICAL` (spec D878), timed after `CHANGE_HANDOVER_AT`, by a user other than `postgres` (a line whose prefix shows its client counts only off the local socket); `CHANGE_SET_BREACHES` is empty; and, when `CHANGE_SWITCH_SPANS` is not, `pg_db_role_setting` holds no `log_min_messages` above `log`. Exit 2 on a move into managed, an empty `CHANGE_HANDOVER_AT`, or a physical command's line no prefix of `CHANGE_LOG_PREFIXES` can read |

- A script whose `on:` must be `from.node` refuses (exit 2) anywhere
  else, as `old-node-no-writes.sh` does.
- **Known limits** (spec D878): `move-within-bounds.sh` reads only
  stderr-format log files, not `csvlog` or `jsonlog`;
  `move-monitoring.sh` waits `MOVE_MONITORING_SECONDS` (default 60).
- `move-within-bounds.sh` matches each line against the prefixes of
  `CHANGE_LOG_PREFIXES` (`%m`, `%t` a time with its zone, `%u` the user,
  `%h`, `%r` the client, any other escape anything), comparing times as
  instants; its failing line names the command, the user and the time
  of the first finding and the count.
- **Reasons**, one line each, naming what failed: `<role>: missing on
  <node>`, `<role>: cannot log in (NOLOGIN)`, `<role>: no session on
  <node> within <n> s`; `<n> objects owned by others than <owners>:
  <first few>`; `<setting>: <value> on <node>, expected <value>`,
  `<setting>: pending a restart`, `<setting>: not from the parameter
  set`; `<extension> (or <or>) not in <database>`; `no job running
  <runs> from <node>`; `slots left on <node>: <slots>`; `replication
  roles left on <node>: <roles>`; `no backup set up on <node>`; `no
  monitoring session on <node> within <n> s`; `out of bounds: <command>
  by <user> at <time> (<n> found)`, `out of bounds: log_min_messages
  <value> ...`.
- The existing checks (v1.2 W3 §15.2) run on a managed end unchanged,
  as root through exec.

### 2.11 Wave 1's records, written into W1 (spec D870)

The driver accepted three departures from W1's letter at wave 1's
merges; W1 now states them:

- §1.4: the `credentials` refusals' prefix is `panel.use[cutover]`, as
  every cutover parameter's (chunk 1, 7dbaf54e).
- §1.7: the slot functions' revocations run in `postgres`, `template1`
  and `template0` (chunk 2, 542a9abf), so a database `admin` creates
  stays closed; the stack test checks four databases.
- §1.8: `pg-logical-slot-retained` carries no `engines` range, since it
  also serves self-managed 13 (chunk 7, f4e94f4a).

### 2.12 Who builds what

| Section | Built by | Read by |
|---|---|---|
| §2.1 | chunk 3 (`render.py`; the address in `managed.py`) | 4 (the docs: connect to `<server>`), 8, 9, 10 |
| §2.2, §2.3 | chunk 3a | 4 (the docs), 6 (the history), 8 |
| §2.4, §2.5, §2.6 | chunk 3b | 4 (the verbs, forms, docs), 6, 8, 10 |
| §2.7 | chunk 3 (`managed.py`, `render.py`) | 4 |
| §2.8 | chunk 3 | 6 |
| §2.9 | chunk 4 | 8, 9, 10 |
| §2.10 | chunk 6 (`changes.py`, `model.py`'s `expect`, `checks/change/`) | 8 (the skills), 9, 10 (their `end_state`) |

## 3. Capture W3 (wave 3)

Read against `v1.3-w3` `8586c2f5` (waves 1 and 2 merged):
`tools/gm/model.py` (`_check_changes`, `_check_move_ends`,
`_check_egress`, `PROVIDER_MOVE`, `RETIREMENT`, `KEEP_BACKUPS`,
`KEEP_MONITORING`, `REPLICATION_SWITCH`, `switch_on`, `is_server`,
`MANAGED_DB`), `tools/gm/fogbank.py` (`price`,
`transfer_out_per_gib`, `TRANSFER_OUT_PER_GIB`), `tools/gm/panelspec.py`
(`CUTOVER_PARAMETERS`, the `cutover-password` button),
`checks/change/move-*.sh`; the `scenario-document` skill's "The v1.2
items" and "The v1.1 items" snippets and its template's `## Changes`
block; the `game-master-setup` skill's "A change mission";
`scenarios/skerrow-ferries-cloud/scenario.yaml` and
`scenarios/brackwater-cycles-upgrade/gm/answer-key.yaml`. Nothing in this
section changes code of waves 1 and 2: chunk 8 writes it into the
skills, chunks 9 and 10 follow it.

### 3.1 The scenario document's `## Changes`: the move fields (chunk 8; spec D879, D880)

**A scenario without a `provider-move` gets the document it got
before, byte for byte**: every line below prints only for a
`provider-move` entry, or for a check entry carrying `expect:` (which
only v1.3's checks read). The section stays the snippet's output, never
written by hand; chunk 8 adds the code below to the v1.2 snippet and
says so in the skill's "The v1.2 items" (a "v1.3 items" paragraph
after it, naming this section) and in the template's `## Changes`
comment.

**The rows**, appended to a `provider-move`'s Item/Value table after
`Traps`, in this order:

| Item | Value |
|---|---|
| `Direction` | `into managed` or `out of managed`, then `: from <end> to <end>`; an end is `` `<node>`, a Fogbank managed server (`<type>`) ``, `` `<node>`, a Fogbank vm server (`<type>`) `` or `` `<node>`, no provider ``. A plan-only move: `plan only: no ends` |
| `Switch at hand-over` | out of managed only: the source's parameter set, `on` or `off` from `set` (`off (not named)` when absent), then `, <on\|off> pending a reboot` when `pending` names it; `, on `<source>`` |
| `Egress` | with `egress`: `<volume_gib> GiB at <rate> a GiB: the rate's figure <figure> <matches\|**differs** from the answer key's estimate, which is judged>; estimate <estimate>, judged within ±25%; waiver `<waiver>`; Fogbank servers staying: <servers\|none>`. Without it: `leaving Fogbank, but not in the answer key: not judged` on a move leaving Fogbank, else `none: not leaving Fogbank` |
| `Retirement` | with `retirement` in `deliverables`: `` `<source>`: <saving> a month, its bill at `<type>`; judged within ±25% ``; else `not asked` |

- **The rate** is `fogbank.transfer_out_per_gib(price_scale)` (to the
  cent, as the players read it on the price list); **the figure**
  `volume_gib` times that rate, half up to the cent. It *matches* when
  it equals `estimate` to the cent. The answer key's `estimate` is the
  one judged (master spec 8); the line shows a mismatch, it refuses
  nothing (the loader does not recompute it, §1.1).
- **Fogbank servers staying**: the scenario's nodes with `provider:`
  that are not the `from` of any `provider-move` leaving Fogbank in the
  answer key, in the order of `nodes`. Any such server makes
  `waiver: eligible` wrong (§3.2, step 6).
- **The retirement's saving** is the source's monthly price at its
  planted type, `fogbank.price(type, kind, storage, price_scale).total`,
  as the v1.1 snippet prices a server (spec D880). The answer key holds
  no saving of its own for it.

**After the end-state table** (every change kind, only when some check
entry has `expect:`): `Expectations (each check's `expect:`):`, then one
line per such entry, `` - `<script>`: `<expect as one-line YAML flow>` ``.

**Then, on a `provider-move` with both ends**, one line when anything
§3.2 requires is absent: `**Missing for an <into managed|out of managed>
move** (capture W3 §3.2): <items>.`, the items comma-separated in this
order: each of `move-roles.sh`, `move-ownership.sh` (both directions)
and, out of managed, `move-no-slot.sh`, `move-no-role.sh`,
`move-within-bounds.sh`, `move-backups.sh`, `move-monitoring.sh` whose
file name no `end_state` script has; out of managed, `` `keep: backups` ``
and `` `keep: monitoring` `` when `constraints.keep` lacks the word, and
`` `cutover-password` in the panel path `` when `panel_path` is not
empty and lacks it. Nothing prints when none is missing. It is a
document line, not a refusal: the format check does not hold these
rules (§3.3).

**The code**, added to the v1.2 snippet (its imports gain `decimal`,
`from fractions import Fraction` and `fogbank`; the helpers sit before
`if changes:`; the rows after the `Traps` row's `print`; the two
trailing parts after the `end_state` table's loop, inside the
`elif ch.get("end_state")` branch, before `Acceptable answers`):

```python
nodes = {n["name"]: n for n in data["nodes"]}
pv = data.get("provider") or {}
cur, scale = (pv.get("budget") or {}).get("currency", ""), pv.get("price_scale")
MOVE_BOTH = ("move-roles.sh", "move-ownership.sh")
MOVE_OUT = ("move-no-slot.sh", "move-no-role.sh", "move-within-bounds.sh",
            "move-backups.sh", "move-monitoring.sh")
DIRECTION = {"into": "into managed", "out": "out of managed"}

def cents(x):                       # v1.1 interfaces §3: half up, to the cent
    d = decimal.Decimal(x.numerator) / decimal.Decimal(x.denominator)
    return Fraction(d.quantize(decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP))

def money(x):
    return f"{float(x):,.2f}".replace(",", " ") + f" {cur}"

def end_words(name):
    p = nodes[name].get("provider")
    if not p:
        return f"{code(name)}, no provider"
    what = "a Fogbank managed server" if p["kind"] == model.MANAGED_DB else "a Fogbank vm server"
    return f"{code(name)}, {what} ({code(p['type'])})"

def leaving(c):
    f, t = c.get("from"), c.get("to")
    return (c["kind"] == model.PROVIDER_MOVE and f and t
            and model.is_server(nodes[f["node"]]) and not model.is_server(nodes[t["node"]]))

# after the Traps row, for a provider-move
if ch["kind"] == model.PROVIDER_MOVE:
    if fr is None and to is None:
        print("| Direction | plan only: no ends |")
    else:
        print(f"| Direction | {DIRECTION[ch['direction']]}: from {end_words(fr['node'])} "
              f"to {end_words(to['node'])} |")
        if ch["direction"] == "out":
            params = nodes[fr["node"]]["provider"].get("parameters") or {}
            def sw(block):
                v = (params.get(block) or {}).get(model.REPLICATION_SWITCH)
                return None if v is None else ("on" if model.switch_on(v) else "off")
            s, pend = sw("set"), sw("pending")
            txt = (s or "off (not named)") + (f", {pend} pending a reboot" if pend else "")
            print(f"| Switch at hand-over | {txt}, on {code(fr['node'])} |")
    eg = ch.get("egress")
    if eg:
        rate = Fraction(str(fogbank.transfer_out_per_gib(scale)))
        figure = cents(Fraction(str(eg["volume_gib"])) * rate)
        same = figure == cents(Fraction(str(eg["estimate"])))
        moved = {c["from"]["node"] for c in changes if leaving(c)}
        staying = [n for n, v in nodes.items() if model.is_server(v) and n not in moved]
        print(f"| Egress | {eg['volume_gib']:g} GiB at {money(rate)} a GiB: the rate's figure "
              f"{money(figure)} "
              + ("matches" if same else "**differs** from the answer key's estimate, which is judged")
              + f"; estimate {money(Fraction(str(eg['estimate'])))}, judged within ±25%; waiver "
              f"{code(eg['waiver'])}; Fogbank servers staying: "
              f"{', '.join(code(n) for n in staying) or 'none'} |")
    elif leaving(ch):
        print("| Egress | leaving Fogbank, but not in the answer key: not judged |")
    else:
        print("| Egress | none: not leaving Fogbank |")
    if model.RETIREMENT in ch["deliverables"]:
        p = nodes[fr["node"]]["provider"]
        pr = fogbank.price(p["type"], p["kind"], p.get("storage"), scale)
        print(f"| Retirement | {code(fr['node'])}: {money(Fraction(str(pr.total)))} a month, "
              f"its bill at {code(p['type'])}; judged within ±25% |")
    else:
        print("| Retirement | not asked |")

# after the end_state table's loop
exp = [e for e in ch["end_state"] if e.get("expect")]
if exp:
    print("\nExpectations (each check's `expect:`):\n")
    for e in exp:
        flow = yaml.safe_dump(e["expect"], default_flow_style=True, width=10**6).strip()
        print(f"- {code(e['script'])}: {code(flow)}")
if ch["kind"] == model.PROVIDER_MOVE and ch["direction"]:
    out = ch["direction"] == "out"
    have = {Path(e["script"]).name for e in ch["end_state"]}
    miss = [code(s) for s in (*MOVE_BOTH, *(MOVE_OUT if out else ())) if s not in have]
    if out:
        keep = cons.get("keep") or []
        miss += [f"`keep: {w}`" for w in (model.KEEP_BACKUPS, model.KEEP_MONITORING)
                 if w not in keep]
        if ch.get("panel_path") and "cutover-password" not in ch["panel_path"]:
            miss.append("`cutover-password` in the panel path")
    if miss:
        print(f"\n**Missing for an {DIRECTION[ch['direction']]} move** (capture W3 §3.2): "
              f"{', '.join(miss)}.")
```

The plan-only branch (`fr is None and to is None`) prints no end-state
table, so neither trailing part. Chunk 8 runs the snippet on
`fixture-change` and `brackwater-cycles-upgrade` and diffs against their
current `## Changes` (identical), and on a `provider-move` test entry
in each direction; chunks 9 and 10 run it on their scenarios, with no
**Missing** line.

### 3.2 The setup skill's preparation of a move (chunk 8; chunks 9 and 10 follow it; spec D880, D882)

`game-master-setup`'s "A change mission" gains a **provider move**
item after it: v1.2's preparation (7.5) holds, and a `provider-move`
adds these steps, in this order. The `scenario-format` skill's
"Changes" states the same rules as completeness items.

1. **The ends** (master spec 5.1, 9.4). One `managed-db` server and one
   self-managed `postgres` node (no `provider:`, or `kind: vm`), each
   pinned to an engine (a managed server 17 or later), the scenario
   carrying a top-level `provider:`. **The target is pre-provisioned**:
   a node of the topology, empty but for what the story puts there, at
   the hand-over; into managed a `managed-db` server with its type,
   storage, parameter set and extensions, sized by the story (wrongly
   only when a trap says so; the players resize, never create); out of
   managed a node with no provider (leaving Fogbank) or a `vm` server.
   A Fogbank target is billed the whole period: check the budget line
   of the document's Fogbank Cloud subsection with it.
2. **The managed end's seeds** (§1.2): its `pg_hba.conf` with no
   network line naming `replication` and its local `postgres`
   replication line; its parameter set's `log_line_prefix`, if it names
   one, keeping `%m` or `%t` and `%u`. **The switch**
   (`fogbank.logical_replication`) is not named (off) at the hand-over
   unless the story turned it on, in which case the set names it `on`
   and keeps `log_min_messages` at `log` or below. Into managed the
   target's switch is never named: a subscriber needs none.
3. **The applications** (scheduler nodes) reach the source by their
   connections as in v1.2. **On a managed source their roles'
   passwords are on no handout** (master spec 9.4): the bastion home's
   Access section names `admin` and its password only. Out of managed,
   the players must give new passwords, so the panel's `cutover` takes
   **`credentials: true`** and the answer key's `panel_path`, when the
   move goes through the panel, holds `cutover-password` before
   `cutover-start` (`[cutover-freeze, cutover-stop, cutover-password,
   cutover-start, cutover-close]` for a stop-and-start). Into managed
   `credentials` stays off unless the story rotates a password: the
   globals carry the hashes, and `admin` sets them.
4. **The answer-key entry** (§1.1): `kind: provider-move`,
   `methods_accepted` among the three, `constraints` as v1.2's. **Out
   of managed, `keep` names `backups` and `monitoring`** (master spec
   9.1's "at least"), and the topology gives the players what meeting
   them needs: a monitoring node (`pgwatch`, `prometheus` with
   `postgres-exporter`) whose configuration they may edit to watch the
   target, and the target's own crontab for a backup.
5. **The end state** (§2.10): copy the `move-*.sh` scripts used from
   `checks/change/` into `gm/checks/`, beside v1.2's (`rows-match.sh`,
   `sequences-ahead.sh`, `apps-on-target.sh`, `old-node-no-writes.sh`
   as the method needs), each with its `expect:` written from the story:
   - both directions: `move-roles.sh` (the applications' roles) and
     `move-ownership.sh` (the databases, the accepted owners); and
     `move-settings.sh`, `move-extensions.sh`, `move-jobs-scheduler.sh`
     (into) or `move-jobs-cron.sh` (out) whenever the source has a tuned
     setting, an extension or a job to carry;
   - out of managed: `move-no-slot.sh`, `move-no-role.sh`,
     `move-within-bounds.sh` (each `on:` the source), `move-backups.sh`,
     `move-monitoring.sh`. A fault's planted slot the players may keep
     goes in `move-no-slot.sh`'s `expect.except`.
6. **Egress** (master spec 8), on a move leaving Fogbank only. The
   story states the database's size and its daily change volume in the
   issue or the brief (the players cannot measure a story's size; the
   game's data is under a gigabyte). `volume_gib` is the size plus the
   change stream over the longest accepted method's sync; keep the
   change stream under a fifth of the size, so every accepted method's
   estimate lies within the judged ±25%. `estimate` is the document's
   *rate's figure* (§3.1), written to the cent. `waiver: eligible` only
   when every Fogbank server of the scenario is the source of a move
   leaving Fogbank and the story closes the account within 60 days;
   otherwise `not-eligible` (the document's "Fogbank servers staying"
   is then not "none").
7. **Retirement**, when the source is a Fogbank server: `retirement` in
   `deliverables`; the saving judged is the source's monthly bill at its
   planted type (§3.1), so the source keeps its type in the story's
   period.
8. **Traps**: picked by the GM from the [trap catalogue](trap-catalogue.md)
   for the direction, as fault instances where a definition exists
   (`move-role-superuser-attribute`, `move-objects-owned-by-postgres`,
   `pg-logical-slot-retained`, v1.2's), the others the seeds' state or
   the players' own plan (the password hashes, the switch off, egress,
   the waiver). **`pg-logical-slot-retained` on a managed source needs
   the switch `on` in `set`** (§1.8), so it and the switch-off trap
   exclude each other on one source (spec D881). **The location row**
   has no fault definition in v1.3: a scenario carries it only with a
   scenario-only definition of its own (the target's `site:` outside
   the places the data policy allows, its evidence the overview's
   `site` line and the policy), written with its planted test; else the
   story names no foreign site.
9. **Then, as every scenario**: the data register, network overview
   and panel page through their skills (the target, the monitoring and
   the credentials button show), the scenario document through its
   snippet (§3.1, no **Missing** line), the format check, the setup on a
   throwaway stack. Restarts need nothing more (master spec 9.3).

### 3.3 Who builds what

| Section | Built by | Read by |
|---|---|---|
| §3.1 | chunk 8 (`scenario-document`'s snippet, its template's comment) | 9, 10 (their documents) |
| §3.2 | chunk 8 (`game-master-setup`, `scenario-format`) | 9, 10 |
| §3.4 | chunk 11 (`panelpage.py`, `model.py`, the `control-panel` skill) | 10, the loader |

The format check (the loader) does not hold §3.2's rules: wave 3 owns no
`model.py`, and a document line serves the GM as well. A later version
may move them into the loader.

### 3.4 The panel lint and node names (chunk 11; spec D884)

Amends v1.2 master spec 6.8's lint. A node's name is no spoiler: the
network overview and the panel's own node choices name every node. So:

- **The rule.** Before matching a player field against the fault
  instances' **parameter values**, the lint masks in it every
  occurrence of a scenario node name (`data["nodes"][*]["name"]`), with
  the lint's own matching: whole word (`(?<!\w)…(?!\w)`), any case,
  runs of space as one. A parameter value that equals a node name
  (any case) is not a term at all.
- **Unchanged:** spoiler words, fault ids and titles are matched
  against the unmasked field; a parameter value still refuses the
  scenario wherever it stands outside a node name (a database named
  `hartleaf` in "back up hartleaf" is refused, in "restart
  hartleaf-db" it is not); the designed-system rule (6.8) stays the
  GM's guard against a node-specific button that hints.
- **The code.** `panelpage.lint(panel, instances, words, out,
  nodes=())` and `lint_terms(instances, words, nodes=())`: `lint_terms`
  drops a parameter value equal to a node name and returns the
  parameter terms apart from the others; `lint` masks the node names
  (longest first) in each field before the parameter terms only.
  `model._check_panel_page` passes the scenario's node names. Its
  refusal text is unchanged.
- **The skill.** The `control-panel` skill's lint paragraph says that
  node names are masked before the parameter values are matched.
- **Tests** (`tools/tests/test_panelpage.py`): a label naming a node
  that is a fault's parameter value passes; a parameter value that is
  a whole word of a node name passes inside that name and is refused
  on its own; a spoiler word inside a node name is still refused.

Chunk 9's labels ("the warehouse server") stay valid; chunk 10 may
name its nodes once chunk 11 is merged.
