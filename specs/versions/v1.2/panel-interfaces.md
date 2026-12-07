# v1.2 — Interfaces (captures W1 to W4)

Status: v14 (2026-12-07, after the release): §15.3's window and
§15.4's `window_anchor` count a change's window from the planned
hand-over, the owner's ruling on O373 (spec D839); not yet built.
v13 (2026-12-05): §3.5's delays kept as built, the owner's
ruling on O372 (spec D834).
v12 (2026-12-05): wave 4's chunks as built: §3.5 states what
the `cutover` template's delays bound (spec D826; O372 then open); §18.1's
`brings` and §18.2's readings as chunk 18 built them, and a standby's
`max_*` settings (spec D828).
v11 (2026-12-04): chunk 18's peek recorded in §18, before
any code (spec D820, D821): the players' standby build, its marker
and its wrapper.
v10 (2026-12-04): capture W4 recorded in §17, at wave 4's
preflight, before any code (spec D815): the scenario document's
Changes and Control panel sections; §7 points to it.
v9 (2026-12-04): chunk 11's notes (spec D809–D812): §16.4's
tables and §15.2's `CHANGE_EXPECTED` carry each table's `key`;
the per-second count's bound stated both ways in §6.4 and §15.3; the
standard checks' limits a scenario designs around listed in §15.2.
v8 (2026-12-04): chunk 10 as built recorded in §14.4:
`gm-pg-upgrade`'s environment, ports, sockets and output, `discard`'s
exit 1, `pg_stat_statements` created on a temporary server (spec
D803, D804). v7 (2026-12-03): capture W3 recorded in §14 to §16, at wave
3's preflight, before any code (spec D795–D797; O366 open); §1.2,
§2.2 and §7 point to it. v6 (2026-12-03): chunk 5 as built recorded, no behaviour
changed: §9.1's stage-change write, §10.4's nodes and the partial
deploy's risk, §10.5's retries, §12.1's bastion refusal at the loader,
§13.2's key order. v5 (2026-12-03): §3.2's `holds` (spec D794). v4 (2026-12-03): capture W2 recorded in §8 to §13, at wave 2's
preflight, before any code (spec D789–D793; O364 open); §3.1 and §4
point to it, §4's `valid_when` as loaded amended (spec D791). v3
(2026-12-03): chunk 3's points settled in the code recorded
in §6 (spec D783–D788; O362, O363 open). v2 (2026-12-03): chunk 1's
points settled in the code recorded
(spec D779–D782; O359–O361 open). v1 (2026-12-03), settled: capture W1
of the [build plan](build-plan.md), recorded at wave 1's preflight,
before any code (spec D774–D778). Chunks 1, 2 and 3 build to it; chunks 4, 5,
6, 7, 8, 10 and 11 read it in later waves. Capture W4 is §17.

The [master spec](master-spec.md) and its companions win on behaviour.
This document fixes what they leave to the build: the names, keys,
types and commands that chunk owners share without seeing each other's
code. Nothing here is a chunk's to change. A change is a plan revision,
made by spec-writer. Code cites it as "capture W1 §<n>".

It was read against v1.1 as built (`dev` `52d5bdc`): `tools/gm/model.py`
(`Definition`, `find_definition`, `_check_node`, `_applies_to_brick`),
`localimpl.py` (`build_implementation`), `render.py` (`_check_fit`),
`fit.py` (`scenario_images`, `build_command`), `cleanrestart.py`,
`managed.py`, `snapshot.py` (`node_plan`), `bricks/postgres/` (its
`Dockerfile`, `brick.yaml`'s `volumes`) and `bricks/scheduler/` (the
program, `gm-reload-scheduler`, `docs/gm.md`'s log format).

## 1. The engine pin (chunk 1)

### 1.1 A brick's engines as loaded

- **An engine id is a string**, a dotted number (`"13"`, `"19"`). A pin
  or an entry written as a YAML number (`engine: 13`) is read as its
  string. Engines compare as version tuples (`"9.6" < "13"`).
- **A brick with `engines:`** has `technology.default_engine`, never
  `technology.version`, and exactly one entry with `status: current`,
  whose `engine` is the default. Master spec 5.2 lists an entry's
  fields; `source` has this form:

  ```yaml
  source:
    kind: pgdg                  # pgdg | pgdg-archive
    packages:                   # Dockerfile build argument -> package version
      PG_CRON_PACKAGE: "1.6.8-1.pgdg13+3"
      PG_AUDIT_PACKAGE: "19.0-1.pgdg13+1"
  ```

  A `packages` key is a build argument's name (`[A-Z][A-Z0-9_]*`, never
  `ENGINE` or `ENGINE_SOURCE`, §2.2). `build`, when present, is
  `{dockerfile: <path relative to the brick folder>}`.
- **An entry's other fields as checked** (spec D780): `minor` is a
  quoted release of its engine, `"<engine>.<n>"` (`"13.23"`); the
  `current` entry has `built: true`; `built` and `managed` are booleans;
  `knobs` is a map of setting to the fields that differ from the
  brick's knob (`{password_encryption: {default: md5}}`).
- **A brick without `engines:`** keeps `technology.version` and has
  one implicit engine: its id is `str(technology.version)`, its status
  `current`, built, with no suffix, no build arguments and no ranges.
  Every brick but `postgres` stays so in v1.2, and `postgres` itself
  until chunk 4 declares its engines, so wave 1 loads every scenario as
  before. The managed-mode check (5.2) applies only to a brick with
  `engines:`: a brick without them keeps v1.1's behaviour.

### 1.2 The node pin and the pair pin

```yaml
brick: {id: postgres, version: 0.7.0}                         # the default engine
brick: {id: postgres, version: 0.7.0, engine: "13"}           # an engine
brick: {id: postgres, version: 0.7.0, engine: "13", pair: "19"}  # a pair image
```

- `engine` is optional; the loader fills in the brick's default.
- `pair` is optional and names the pair's second engine. The loader
  refuses it unless both engines exist and `pair` is in `engine`'s
  `pair_with`. `engine` is the engine the node serves at the hand-over:
  fault and domain ranges, the managed check and the overview read it.
  The pair's volume and environment are capture W3's, §14 (chunk 10).
- A `retired` engine is refused in a pin.

**What the loader returns.** `Scenario.bricks[<node>]` stays one
`Definition` per node, built for that node, with two new fields and one
property:

| Name | Type | Meaning |
|---|---|---|
| `Definition.engine` | `str` or `None` | a brick's: the node's engine, the default filled in; a fault's: `None` |
| `Definition.pair` | `str` or `None` | the pair pin's second engine, else `None` |
| `Definition.engine_entry` | `dict` or `None` | the `engines:` entry of `engine`; `None` for a brick without `engines:` |

and `model.brick_pin(definition)` returns the pin as recorded:
`{"id": ..., "version": ..., "engine": ...}`, plus `"pair": ...` only
when set. `scenario.data`'s node mappings are left as written.

**Ranges** (a fault's `applies_to.bricks[].engines`, a domain's
`engines:`): a list of engine ids, or a string of comparisons joined by
commas, all of which must hold: `">=15"`, `"<15"`, `">=13,<17"`; the
operators `>=`, `>`, `<=`, `<`, `==`. Absent: every engine.
`model.engine_in_range(engine, spec)` is the one test, used by
`_applies_to_brick`, the domain check and the catalogue. The domain
check reads the `domains:` entries with `at:`, the domains loaded on a
node; the one-domain form `domain: <id>`, a design-time source the GM
copies, is not range-checked (spec D782).

### 1.3 The local implementation's record

`implementation.yaml`'s `nodes.<node>.brick` is `brick_pin()`'s value:
`{id, version, engine}`, `pair` when set. `render`'s fit check compares
the recorded pin with `brick_pin()`. A file written before v1.2 records
no `engine`: every reader takes the brick's default engine for it, the
fit check included.

## 2. Images and the major (chunk 2)

### 2.1 The image key

The tools find, build, record and deploy one image per pin. Its name,
`model.image_key(definition)`:

| Pin | Key |
|---|---|
| a brick without `engines:` | `brick.yaml`'s `image`, as today |
| the current engine | `image`, the bare tag: `127.0.0.1:5000/dbagm/postgres:0.7.0` |
| any other engine | `<repository>:<version>-<image_suffix>`: `…/postgres:0.7.0-pg13` |
| a pair | `<repository>:<version>-<image_suffix of engine>-<pair>`: `…/postgres:0.7.0-pg13-19` |

- `<repository>` is `image` up to its last `:`. The loader checks every
  brick's `image` tag equals its `version` (all of today's do), beside
  the registry prefix it checks now.
- `implementation.yaml`'s `nodes.<node>.image` is the key, and `fit`'s
  `scenario_images` groups nodes by it. Chunk 2 writes `image_key` in
  `model.py` and the record's `image` in `localimpl.py`, on chunk 1's
  pin (the chain 1 → 2).

### 2.2 The build command

For a pin whose brick has `engines:`, the build is

```
docker build -t <key> [-t <repository>:<version>-<image_suffix>] [-f <brick folder>/<build.dockerfile>]
             --build-arg ENGINE=<engine> --build-arg ENGINE_SOURCE=<source.kind>
             --build-arg <NAME>=<version> ...        (one per source.packages item, in key order)
             bricks/<id>
```

- The second `-t` is the current engine's only: its image keeps the
  bare tag and also carries its suffixed one (master spec 5.3). Nothing
  reads the suffixed tag of the current engine.
- A brick without `engines:` builds as today: `docker build -t <image>
  bricks/<id>`, no argument, so wave 1's `postgres` 0.6.0 image has the
  same layers as before.
- A pair's build arguments are capture W3's, §14.1 (chunk 10).

### 2.3 The major on the node

- **The Dockerfile** takes `ARG ENGINE` (its default the current
  engine) and `ARG ENGINE_SOURCE`, and sets **`ENV PG_MAJOR=${ENGINE}`**.
  Every script of the brick reads the major from `PG_MAJOR` (chunk 4).
  `PATH` names `/usr/lib/postgresql/${PG_MAJOR}/bin`.
- **The data directory stays `/var/lib/postgresql/<major>/data`**, as
  Debian lays it out; a 19 node is unchanged. `brick.yaml`'s volume
  path may hold the token `{engine}` (`postgres` 0.7.0:
  `path: /var/lib/postgresql/{engine}/data`). The loader replaces it
  with the node's engine in the node's `Definition.data`, so
  `localimpl`, `snapshot.node_plan` and every other reader of a node's
  volumes get the resolved path unchanged. Brick-level checks see the
  token.
- **The tools read the major from the pin, never from the image**:
  `cleanrestart.py`'s data path is the node's `pgdata` volume path
  from `implementation.yaml`, its `pg_ctl` and `managed.py`'s `PG_BIN`
  are `/usr/lib/postgresql/<engine>/bin`, `managed.py`'s `PG_DATA` the
  `pgdata` volume path. No literal major is left in `tools/gm/`.

## 3. The panel as loaded (chunk 1)

### 3.1 Where

`tools/gm/panelspec.py` holds the templates and the expansion, and is
the only code that reads `scenario.yaml`'s `panel:`. The loader checks
the panel through it; chunk 5's loop, chunk 6's initial state (through
`render`) and chunk 7's page generator read only its result:

- `panelspec.expand(scenario) -> dict | None`: the expanded panel
  below, `None` for a scenario without `panel:`;
- `panelspec.choice_values(choice, today, scenario=None) -> list[str]`:
  a choice's values, a computed one resolved against `today`, the
  customer's date (a `datetime.date`); the `jobs` and `jobs:<node>`
  tokens (§3.4) also need `scenario`, the loaded `Scenario` (spec
  D779). Who passes which date, and the scenario: capture W2, §12.1.

### 3.2 The expanded panel

```python
{
  "teams":  {"app": "Application team", ...},          # id -> in-world name, declared order
  "states": {"initial": "not-started" | None,
             "names": {"not-started": "Not started", ...}},  # every state, display names
  "buttons": [ <button>, ... ],   # the templates' (in `use:` order, each in its own order), then `buttons:`
}
```

A button, every field present, every default filled in:

| Key | Type | Default |
|---|---|---|
| `id` | `str` | (a template's: `<template>-<button>`, `cutover-stop`) |
| `team` | `str` | |
| `label`, `description` | `str`, the template's parameters substituted | |
| `choice` | `None` or `{"name": str, "label": str, "values": [str] or {"computed": str}}` | `None` |
| `valid_in` | `"any"` or `[state, ...]` | `"any"` |
| `moves_to` | `str` or `None` | `None` |
| `repeatable` | `bool` | `False` |
| `confirm` | `str` or `None` | `None` |
| `actions` | `[action, ...]`, §3.3 | |
| `delay` | `int`, seconds of game time | `0` |
| `ack` | `{"running": str, "done": str, "failed": str}` | panelspec's generic texts |
| `template` | `str` or `None` | `None` |
| `holds` | `[str]`, `<node>/<job>`, a player field (spec D794) | `[]`; the `cutover` Freeze button: its `held_jobs` |

- `delay` is written `<n>s` or `<n>m` in `scenario.yaml`.
- The `ack` texts keep `{time}` and `{<choice name>}` as placeholders,
  substituted at a press.
- A dropped template button (`override: {<button>: {drop: true}}`) is
  absent. An override replaces a field whole.

### 3.3 An action

Written as one string, `<action> <word>...`; expanded as

```python
{"action": "run-report", "args": ["reports/monthly-activity"],
 "options": {"period": "{month}", "on": "reports"}}
```

A word `<name>=<value>` is an option, any other an argument, in order.
A template's `<apps>` expands to one argument per node. `{<choice
name>}` stays a placeholder, substituted at a press. The loader checks
the action's name against the catalogue (master spec 6.4) and that its
arguments name existing nodes, `<node>/<job>`s, release folders
(§5.2) and states.

### 3.4 Computed choices

`{"computed": <token>}`, one of: `last-<n>-months` (`YYYY-MM`),
`last-<n>-weeks` (`YYYY-Www`), `last-<n>-years` (`YYYY`), `n` from 1
to 24, the newest first, the period containing `today` excluded;
`jobs` (every `<node>/<job>` of the scenario's scheduler nodes) and
`jobs:<node>` (one node's `<job>`s), in `jobs.yaml`'s order. The
routine panel (6.9) uses `jobs` and a period token.

### 3.5 The `cutover` template's expansion

| Button | `valid_in` | `moves_to` | `repeatable` | `confirm` | `delay` |
|---|---|---|---|---|---|
| `cutover-freeze` | `[not-started]` | `frozen` | false | none | 0 |
| `cutover-stop` | `[frozen]` | `stopped` | false | yes | 60 |
| `cutover-start` | `[stopped]` | `running-on-target` | false | yes | 120 |
| `cutover-rollback` | `[stopped, running-on-target]` | `frozen` | true | yes | 60 |
| `cutover-close` | `[frozen, running-on-target]` | `closed` | false | none | 0 |

States, initial `not-started`: `not-started` "Not started", `frozen`
"Frozen", `stopped` "Application stopped", `running-on-target`
"Running on `<target label>`", `closed` "Closed". The actions are master
spec 6.5's, with `apps`, `maintenance` (default `refuse`), `releases`
and `held_jobs` substituted; `deploy-release` and `repoint-apps` are
left out where 6.5 says "when there is one" and "when it is another
node". Roll back's `repeatable` follows
[control-panel-player.md](control-panel-player.md)'s "after a new
Stop"; Stop being once, it is reachable once.

**The expansion's conditions** (spec D781):

- Start and Roll back each drop their `deploy-release` when no release
  of theirs is given (`new` for Start, `legacy` for Roll back), and
  their `repoint-apps` when `source` and `target` are the same node
  ([control-panel-author.md](control-panel-author.md) 3: without
  releases, "Start and Roll back only repoint"); an in-place cutover
  without releases only lifts the maintenance. A `new` given without a
  `legacy` is O361 (open).
- Freeze's `pause-jobs` and Close's `resume-jobs` are left out when
  `held_jobs` is empty or absent.
- A state no remaining button names (in `valid_in` or `moves_to`) is
  removed, `not-started` kept. A blue/green declaration drops Stop,
  Start and Roll back and overrides Close to `valid_in: [frozen]`;
  `stopped` and `running-on-target` then go.
- `releases` values are a release name or its folder,
  `releases/<name>/`.

**What the delays bound** (spec D826; the defaults kept, D834). A delay is slept
after its button's last action (§10.3): it holds the button's
completion and its `moves_to`, never its actions.

- The outage the template imposes runs from Stop's `maintenance-on`, a
  few seconds after the press, to Start's or Roll back's
  `maintenance-off`.
- Its floor is Stop's delay, since Start and Roll back are valid only
  once Stop has moved to `stopped`, plus the time the players take to
  press Start and Start's actions before `maintenance-off`.
- Start's and Roll back's delays run after the maintenance is lifted:
  the application serves while their ack still reads in progress, and
  they hold only the team's next press.
- With the defaults, chunk 15 measured the maintenance on 3 s after
  Stop's press and a write outage of 73 s. A scenario's `best` through
  the template is therefore at least Stop's delay, and measured
  (`brackwater-cycles-upgrade`: 60 s). A scenario wanting a shorter
  floor overrides Stop's `delay`. The defaults stay as built (spec
  D834): master spec 8.2's "seconds" is the database's switch, and a
  mission's `best` through the template is measured with them.

**The player-visible texts** (O359, open): the button descriptions are
[control-panel-player.md](control-panel-player.md) Part 2's, with
`<target label>` and `<source label>` in Start's and Roll back's for
"the migrated database" and "the old database". The confirm texts of
Stop, Start and Roll back, every cutover `ack` text and the generic
`ack` (`In progress since {time}`, `Done at {time}`, `Failed at
{time}`) were written by chunk 1 (`panelspec.CUTOVER_BUTTONS`,
`GENERIC_ACK`); no document gave them. Start's `done`, `Running on
<target label> since {time}`, is master spec 6.5's example.

## 4. The answer key's `panel:` and `changes:` as loaded (chunk 1)

`Scenario.answer_key` keeps both as written, normalised, each only when
present: a key without `panel:` or `changes:` has no such key once
loaded (spec D779). Normalised:

```python
"panel": {"<button id>": {"valid_when": [{"script": "checks/feeder-fixed.sh", "on": "records"}, ...],
                                         # scripts under gm/ and the node each runs on (§11); [] when absent
                          "expected": {...} | None,                       # free map, the GM's
                          "judged": str | None}}
"changes": [{
  "id": str, "issue": str,
  "kind": "pg-major-upgrade" | "schema-mapping" | "replication-setup",
  "from": {"node": str, "engine": str} | None,      # None only on a plan-only (`propose`) change
  "to":   {"node": str, "engine": str} | None,
  "methods_accepted": [str],
  "constraints": {
    "window": {"start": "handover+<N>m", "end": "handover+<N>m"} | None,
    "downtime": {"budget": int, "best": int, "producers": ["<node>", ...]} | None,  # seconds
    "data_loss": "none",
    "keep": [str]},
  "end_state": [<a sealed check entry, as an instance's>],
  "panel_path": [<button id>, ...],                  # [] when absent
  "deliverables": ["plan", "rollback", "execution-report", "open-questions"],  # a subset
  "acceptable": <as an instance's acceptable>}]
```

The loader checks that a change names an existing issue expecting
`change` or `propose`, existing nodes and their pinned engines, and
existing checks; that `panel` and `panel_path` name declared buttons;
and that every `valid_when` file exists under `gm/`. A `valid_when`
entry as written, its node and how it runs: capture W2, §11 (spec D791;
chunk 5 amends the loader, which chunk 1 built for paths alone).

As written (spec D780):

- `end_state[].script` and `valid_when` are paths under `gm/`.
- `downtime.budget` and `best` are seconds, written as an int or as
  `<n>s` or `<n>m`.
- `data_loss` defaults to `none`, its only value.
- A `schema-mapping` change needs `mapping/v1.yaml`. Mapping sources are
  `mapping/v<n>.yaml`, numbered from 1 with no gap.

An issue a change names (`change`, or a plan-only `propose`) covers
zero or more traps. As built, its covered instances are not checked
against their faults' resolution kinds, and an issue covering nothing
is not a false alarm (O360, open).

## 5. Scheduled handouts and releases (chunks 1, 3, 5)

### 5.1 In `scenario.yaml`, as loaded

```yaml
scheduled:
  handouts:
    - id: mapping-v2
      at: handover+40m                  # game time after the hand-over, minutes
      file: player/scheduled/mapping-v2.md   # in the scenario folder
      name: mapping-v2.md               # delivered as ~player/<name> on the bastion
      announce: "The analysts sent a revised mapping: ~/mapping-v2.md"
  releases:
    - id: orders-2-4
      at: handover+30m
      apps: [shop-orders]               # scheduler nodes
      release: v2-4                     # a release folder, §5.2
```

`Scenario.scheduled` (and `model.scheduled_deliveries(data)` on the raw
data) returns `scheduled` with both lists present (`[]` when absent)
and `at` as an int, minutes after the hand-over;
`scenario.data["scheduled"]` stays as written (spec D779). In-play
times are written `handover+<N>m`, as v0.3's timeline writes
`handover-<N>h` (spec D778).

A handout's `file` is in the scenario folder and not under `gm/`; its
`name` is unique among the scheduled handouts and is not a bastion
seed file's name; `at` falls inside the session (spec D780).

### 5.2 Release folders

- **In the scenario**: `releases/<release>/<node>/`, one folder per
  scheduler node the release covers, each a full repository
  (`queries.yaml` required, `builders/` and `scripts/` optional) and
  optionally a `jobs.yaml`. A release named in a panel action or a
  scheduled release must have a folder for each node it is applied to.
- **On the node**: `render` mounts each release's folder for that node
  read-only at `/opt/gm/releases/<release>/`, root-owned, unreadable by
  `player` (O358). The mount is chunk 5's; chunk 3's stack test mounts
  its own.

## 6. The scheduler's control commands (chunk 3)

### 6.1 The wrapper

`/usr/local/sbin/gm-scheduler-control <operation> [<argument>...]`,
root `0755`, in `scheduler` 0.5.0.

- **Caller**: root only, through the platform's exec verb (chunk 5's
  loop). It is in no sudoers file; `player` cannot run it.
- **Channel**: the wrapper talks to the running program over a Unix
  socket, `/run/scheduler/control.sock`, owned by `scheduler`, mode
  `0600`. Its path is derived from the status file's, so
  `scheduler.yaml`'s keys are unchanged.
- **Output**: on success one line on standard output, the `control`
  line it logged (§6.4) without its instant (`status`: its state lines,
  nothing logged); on refusal or error one line on standard error,
  `gm-scheduler-control: <reason>`.
- **Exits**:

  | Exit | Meaning |
  |---|---|
  | 0 | done, or already so (every operation is idempotent: a second `pause-streams` of a paused stream exits 0) |
  | 1 | refused by the node's state: the program not running, a job already running, a release refused by the reload's checks or frozen; or, for `run-job`, the run ended in error |
  | 2 | not root, a usage error, an unknown job, stream, connection, release or option |
  | 3 | the program did not confirm within 15 seconds: the outcome is unknown |

- **No restart**: no operation restarts the program or the node.
  `run-job` returns when its run ends (§6.2); every other operation
  within 15 seconds.

### 6.2 The operations

| Operation | Arguments | Does |
|---|---|---|
| `run-job` | `<job> [--on <connection>=<node>]... [<name>=<value>]...` | runs the job now, as its fixed-time run would; `--on` points a connection at another node, port and database kept, for this run only; `<name>=<value>` are merged into a builder or script key's `options` for this run (refused, exit 2, on a key without options). Neither a hold nor a maintenance stops it, nor its calls: a migration job runs inside a maintenance window. Waits for the run's end: exit 0 `status=ok`, 1 `status=error` |
| `pause-streams`, `resume-streams` | `[<stream>]...`, by initial key; none: every stream | a paused stream makes no call; its `key` lines go on with `calls=0` (idle minutes) |
| `hold-jobs`, `release-jobs` | `<job>...` | a held job's due runs are skipped (`skip ... reason=held`), never caught up at release (O356) |
| `freeze-releases`, `unfreeze-releases` | none | sets, clears the node's freeze |
| `deploy-release` | `<release> [--scheduled]` | replaces the repository with `/opt/gm/releases/<release>/`'s, and `jobs.yaml` when the release has one, restores owners and modes, and reloads with `gm-reload-scheduler`'s checks; on a refusal the previous files are put back (exit 1), the reload's problems on standard error. It writes as root through directory handles and never follows a symlink: a link planted in the repository is removed, not followed. The previous files are kept in memory only: a wrapper killed mid-deploy can leave the files on disk half-replaced, the program still running on the files it had loaded. `--scheduled` (a scheduled release) is refused, exit 1, while frozen; a press's deploy is not. A release the node does not have: exit 2 |
| `repoint` | `<connection> <node>` | the connection's target host becomes `<node>` in place, port and database kept; open sessions are closed after their call, new ones go to `<node>`. Saved in the live state and applied again at start; repointing at the schedule's own host for that connection ends it. Stated for SQL connections only: an HTTP connection keeps its original `Host` header |
| `maintenance-on` | `refuse` or `hold` `[timeout=<s>]` | `refuse`: every stream call fails at once; `hold`: every stream call waits, failing after `timeout` (default 30 s); scripts' own calls and runs on request go through (§6.4); due job runs are skipped (`reason=maintenance`, O357) |
| `maintenance-off` | none | calls go through again; held calls proceed, none lost |
| `status` | none | prints the live state, one `<name> <value>` line each (§6.3); exit 0; not logged, so chunk 5's loop may poll it |

### 6.3 The live state

Held jobs, paused streams, the maintenance and its mode, repointed
connections, the freeze and the deployed release (or none) are the
node's live state. The program keeps it in its state directory, in
`/var/lib/scheduler/control.json` (volume `schedstate`), so it survives a
`gm-reload-scheduler`, a deployed release's reload and a restart of the
program; a game's restart returns to the hand-over snapshot's. The
fill (fake aging) has no live state.

### 6.4 The log

- **Each operation but `status`** logs one line: `control
  op=<operation> status=done <arguments as fields> [message="..."]`, or
  `status=refused message="..."`. Readers that do not know `control`
  skip it.
- **A run on request** logs as a scheduled run, with `trigger=request`
  on its `run ... phase=start` and `phase=end` lines; `check-runs`
  counts it as a run.
- **Skips** gain the reasons `held` and `maintenance`.
- **A call refused by a maintenance** logs `error key=<k>
  sqlstate=- message="application in maintenance"`; a held call that
  times out, `message="application in maintenance (held <s>s)"`. Both
  count as errors on the minute lines. The maintenance gates stream
  calls only: a script's own calls and a run on request go through
  (O362 for a scheduled run already going at `maintenance-on`).
- **The per-second count**: every `summary` and `key` line ends with
  `error_seconds=N`, the seconds of that minute in which at least one
  call ended in error (0 to 60), written by the fill's minute lines as
  by the real mode's. It counts every second touched, partial seconds at
  both ends included, so an outage reads up to about 1.5 s above its
  length (measured: a 10.9 s maintenance read 12, a 50.7 s one 52), and
  it counts only seconds in which a call ended, so it also reads short:
  by about 2 s in a live game (a 65 s cutover read 63, a ~10.2 s stop
  read 9: the maintenance acts before its `done` mark), more for a
  producer calling less than once a second (spec D786, D810; O363).

### 6.5 The catalogue's actions on these operations

Chunk 5 builds this mapping; listed so the commands cover it:

| Action (master spec 6.4) | Operation on each node named |
|---|---|
| `run-job <node>/<job> [args]` | `run-job <job> [args]` |
| `run-report <node>/<report> period=<p> [on=<node>]` | `run-job <report> period=<p> [--on <its connection>=<node>]` |
| `pause-producer` / `resume-producer <node> [stream]` | `pause-streams` / `resume-streams [stream]` |
| `pause-jobs` / `resume-jobs <node>/<job>...` | `hold-jobs` / `release-jobs <job>...` |
| `freeze-releases` / `unfreeze-releases <apps>` | `freeze-releases` / `unfreeze-releases` |
| `deploy-release <apps> <release>` | `deploy-release <release>` |
| `repoint-apps <apps> <node>` | `repoint <connection> <node>`, per connection moved |
| `maintenance-on` / `maintenance-off <apps> [refuse\|hold]` | `maintenance-on refuse\|hold` / `maintenance-off` |

Which connections `repoint-apps` moves, and which connection `on=`
names: capture W2, §10.4. A periodic report's
script reads `options["period"]`; making the reports' scripts honour
it is the missions' (chunks 14 to 16).

## 7. Who builds what

| Section | Built by | Read by |
|---|---|---|
| §1 | chunk 1 | 2, 4, 5, 8, 9, 10, the overview skill (13) |
| §2.1, §2.2 | chunk 2 | 4, 10 |
| §2.3 | chunk 1 (the token), 2 (the tools), 4 (the brick) | 9, 10 |
| §3, §4 | chunk 1 | 5, 6 (through `render`), 7, 11, 13 |
| §5.1 | chunk 1 | 5 |
| §5.2 | chunk 1 (the check), 3 (the node), 5 (the mount) | 14 to 16 |
| §6 | chunk 3 | 5, 11 (the per-second count) |
| §8.1, §8.2, §9, §10 to §13 | chunk 5 | 6, 11, 13 |
| §8.3 to §8.5 | chunk 6 (the bastion), 5 (`fit`, `render`) | 5's stack test, 13 |
| §4's `valid_when` as amended (§11) | chunk 5 (the loader, after 7) | 11, 13 |
| §14 | chunk 10 | 13, the upgrade missions of later versions |
| §16 | chunk 12 (before 11) | 11, 13, 16 |
| §15 | chunk 11 | 13 (the evaluation), 15, 16 |
| §17 | chunk 13a | 14 to 16 (their READMEs) |

## 8. The `panel` kind and a press (chunks 5, 6)

**Capture W2 (wave 2), §8 to §13.** Recorded at wave 2's preflight, before any code, against v1.1 as built
(`dev` `7f42bd6c`): `tools/gm/requests.py` (the library, unchanged),
`provider.py` (the kind's registration, the loop, the unit, the state
file's writes, `rotate_events`), `render.py` (`initial_fogbank_state`,
`GM_REQUEST_LIMITS`), `localimpl.py` (`fogbank_state_configs`,
`request_limits`, `_derived_lengths`), `fit.py`, `checks.py`,
`execnode.py`; `bricks/bastion/` (`gm-entrypoint`,
`gm-fogbank-request`, `fogbank-form`, `fcgiwrap/run`,
`sudoers.d/gm-player`, `bin/fogbank`, `brick.yaml`'s seed); and
[v1.1's interfaces](../v1.1/fogbank-interfaces.md) §3 to §6 and §13.
Chunks 6 and 5 meet here, an in-wave chain of two (spec D790): 6 builds
the bastion's side to §8.3 to §9 and tests it with a state file written
by hand; 5 then builds the loop and runs its stack test on 6's bastion.

Conventions are v1.1's ([interfaces](../v1.1/fogbank-interfaces.md)
§3): game time is the customer's zone, `isoformat(timespec="seconds")`;
real instants are UTC `…Z`; lists are oldest first; a key is never
absent unless marked optional; an unknown value is `null`.

### 8.1 The kind

`tools/gm/panel.py` registers, at import, beside `provider.py`'s
`fogbank`:

```python
requests.Kind(name="panel", spool="/var/spool/panel", state_path="/run/panel/state.json",
              events_file="panel-events.yaml", subject="button",
              handlers={"press": <the press handler>})
```

`requests.py` is unchanged (build plan, Read first). Its `Spool` is
bound to the bastion node, the loop's game clock (§10.2) and the
bastion's exec. The GM-side spool exists in the library but the panel
never submits: no `gmctl panel press`, and the GM never presses
(master spec 6.10).

### 8.2 A press request

```json
{"kind": "panel", "id": "20261202T140201Z-0c41aa", "verb": "press",
 "args": {"button": "run-monthly-report", "choice": {"month": "2026-03"}},
 "origin": "console", "written_at": "2026-12-02T14:02:01Z"}
```

- **`args.button`**: the button's id, a name.
- **`args.choice`**: present only for a button with a choice, an object
  of one entry, the choice's name to the value chosen. The library
  checks an object argument's values as 1 to 256 printable characters,
  which a job (`shop-orders/nightly-export`) or a week (`2026-W10`)
  needs; a plain argument must be a name (spec D789).
- **`origin`**: `cli` (sudo from `player`) or `console` (sudo from
  `www-data`, the form handler). A `gm` request is refused by the
  handler, `not available: the GM does not press`, and never reaches
  the state file.

### 8.3 The wrapper `gm-panel-press` (chunk 6)

`/usr/local/sbin/gm-panel-press <button> [<choice value>]`, root
`0755`, in `bastion` 0.10.0, called through sudo alone.

- **Its caller** is taken from `SUDO_USER`: `player` gives `cli`,
  `www-data` gives `console`; any other caller is refused (exit 2).
- **It reads `/opt/gm/panel/initial-state.json`** (§12.1), never the
  live state: absent, or `"panel": false`, it prints `this game has no
  panel` and exits 2. It checks the button is one of `buttons[].id`,
  that a choice is given exactly when the button has one, and that it
  is one of `choice.values`; it builds `args.choice` with the choice's
  `name` from the same file.
- **It writes** `requests/.<id>.tmp` then renames it to
  `requests/<id>.json` in `/var/spool/panel/`, as
  `gm-fogbank-request` does ([v1.1](../v1.1/fogbank-interfaces.md)
  §6.2), the request in §8.2's key order.
- **Exits**: 0, the id printed; 1 broken (the spool missing, a write
  failed); 2 malformed (the reason on stderr, nothing written); 3 over
  the pending limit (§8.5).

### 8.4 The bastion's request front (chunk 6; spec D769)

- **A game with a panel**, on the bastion, is one whose
  `/opt/gm/panel/initial-state.json` exists with `"panel": true`. A
  file with `"panel": false` is a game with scheduled handouts and no
  buttons (§9.1): no Control panel, no `/panel/`, no spool, no CLI
  press.
- **The spool**: the image links `/var/spool/panel` to
  `/run/spool/panel`; the entrypoint makes `requests/` and
  `processing/` there, `root:root` 0700, at each start, in a game with
  a panel.
- **The state file**: the entrypoint copies the initial state to
  `/run/panel/state.json` (`root:root` 0444, in `/run/panel/`, 0755)
  whenever the initial state exists, before s6 starts the renderer.
- **sudo**: `/etc/sudoers.d/gm-player` gains `player ALL=(root)
  NOPASSWD: /usr/local/sbin/gm-panel-press` and the same line for
  `www-data`, in every game; the wrapper refuses where there is no
  panel.
- **The form handler stays `/usr/local/lib/gm/fogbank-form`** (its
  path and name kept: it is already kind-agnostic, a `%KINDS` entry per
  kind). Its `panel` entry: the wrapper above, the state file
  `/run/panel/state.json`, the verb `press` with the form fields
  `button` and `choice?` (the value alone). The posted `kind` must be
  the location's: `/console/request` takes `fogbank`, `/panel/request`
  takes `panel`; another is refused (400). Its request page, `GET
  /panel/request?kind=panel&id=<id>`, waits for the state's `history`
  entry whose `request` is the id (§9.2) and shows its `text`.
- **nginx**: `location = /panel/request` as `/console/request`, the
  same socket, `SCRIPT_NAME /panel/request`.
- **`fcgiwrap`** runs when Fogbank's initial state exists or the game
  has a panel.

### 8.5 The request limits (spec D770)

- **GM side** (chunk 5): `implementation.yaml` gains a top-level
  `request_limits: true | false`, written by `fit` in a game with
  Fogbank servers or a panel, always; the provider block no longer
  carries it. `localimpl.request_limits(impl)` reads the top-level key,
  else the provider block's (a game fitted by v1.1), else false. `fit
  --request-limits on` without servers and without a panel is refused:
  `--request-limits: this scenario has no Fogbank servers and no
  control panel`. `render` adds `GM_REQUEST_LIMITS=on` to the bastion
  as before.
- **Bastion side** (chunk 6): with `GM_REQUEST_LIMITS=on`, the
  entrypoint writes `request-limits` (`on`, `root:root` 0444) into
  `/run/fogbank/` when Fogbank's initial state exists and into
  `/run/panel/` in a game with a panel; it stops the start when there
  is neither. The wrapper and the form handler read the posted kind's
  file only.
  - `gm-panel-press`: the pending limit, 16 `<id>.json` files in
    `requests/` and `processing/`, under the same `flock`; its text
    `too many presses waiting (16); press again once some are done`,
    exit 3.
  - nginx: a zone of its own, `panel_request`, at Fogbank's rate (12 a
    minute, burst 6, `POST` only), 429 to
    `/panel/too-many-requests.html`.
  - The form handler's origin check covers `/panel/request`, its text
    `this form must be sent from the control panel`.
  - The loop has no queue limit: a busy team already refuses.

## 9. The state file

### 9.1 Where, who and when

- **Where**: `/run/panel/state.json` on the bastion, written whole
  through `Spool.write_state` (root, 0444, a temporary file renamed).
- **Exists** in a game with a panel or a scheduled handout (§12.1). A
  game with scheduled releases only has none; its loop claims nothing
  and writes no state.
- **Written by** the entrypoint (the initial state's copy) and the
  loop: after any event it appends, after a stage change (the
  hand-over, the final answer: without it the panel stayed closed
  after the hand-over until an event came), once the bastion's
  container changed (a restart empties `/run`), and at most once a
  round.
- **Read by** the renderer (root), the `panel` CLI as `player` (and
  the game assistant through it), the form handler, and the home's
  handout announcements.
- **Never holds** `valid_when`, `expected`, `judged`, an action's name
  or arguments, a `gm` origin, or the press log's
  `press`, `action`, `state` and `complete` events as such.

### 9.2 Keys

| Key | Type | `render` | The loop |
|---|---|---|---|
| `format` | int | `1` | `1` |
| `kind` | `"panel"` | | |
| `source` | `"render"` or `"loop"` | `"render"` | `"loop"` |
| `written_at` | real UTC | the render's | the write's |
| `now` | game time | the render's | the write's |
| `panel` | bool: the scenario declares a `panel:` | | |
| `accepting` | bool: presses are taken: the stage is `handed-over` | `false` | |
| `teams` | list of `{id, name, busy}`, declared order; `busy` true from a press's acceptance to its completion | every `busy` false | |
| `state` | `{id, name, since}`, or `null` for a panel without states; `since` game time, `null` before the hand-over | the initial state | |
| `buttons` | list, the expanded panel's order, of `{id, team, label, description, choice, confirm, repeatable, available, reason}` | | |
| `running` | list of `{request, button, team, text, since}`: the presses accepted and not complete, `text` the `running` ack | `[]` | |
| `history` | list (below), oldest first | `[]` | |
| `handouts` | list of `{name, path, announce, at}`: the scheduled handouts delivered, `path` `/home/player/<name>`, `at` game time | `[]` | |

- **A button's `choice`** is `null` or `{name, label, values}`, the
  values resolved (§12.1). `confirm` is the text or `null`.
  `available` and `reason` follow §9.3.
- **A history entry** is `{request, at, button, team, label, choice,
  origin, status, text, ended_at}`: one per press request of origin
  `cli` or `console`, at its claim (`at`). `choice` is the request's
  object or `null`; `status` is `refused`, `running`, `done` or
  `failed`; `text` the refusal's message, or the ack of the status,
  substituted; `ended_at` the completion's game time, else `null`. A
  file the claim refused as malformed has `button`, `team` and `label`
  `null` when unreadable. The library's restart text (`interrupted:
  the provider restarted …`) is shown as `interrupted before it was
  taken; press again`.
- **Ack placeholders** are substituted at the press: `{time}` the
  moment's game time as `HH:MM` (acceptance for `running`, completion
  for `done` and `failed`), `{<choice name>}` the value.

### 9.3 Availability and the refusal texts

A button is available when none of these holds, the first that holds
being its `reason`; a press of an unavailable button is refused with
`not available: <reason>`, the reason as the state would show it at
the claim:

| Order | Condition | Reason |
|---|---|---|
| 1 | the stage is before `handed-over` | `the panel opens at the hand-over` |
| 2 | the stage is `final-answer` or later | `the panel is closed` |
| 3 | its team has a press running | `<team name> is busy` |
| 4 | not repeatable and already accepted once, whatever its completion | `already pressed` |
| 5 | `valid_in` does not hold the current state | `not valid in the state "<state name>"` |

At the claim only, before those: an unknown button, `<button> is not a
button of this panel`; a choice missing, extra or outside the values,
`this button takes a choice`, `this button takes no choice`, `<value>
is not a choice of this button`. Presses are judged one at a time in
id order within a round, so of two presses of one button the first
wins and the second reads `busy` or `already pressed` (master spec
6.6: stale and duplicate presses). These texts are the build's
(spec D789); the master spec gives none.

### 9.4 Example

```json
{"format": 1, "kind": "panel", "source": "loop",
 "written_at": "2026-12-02T14:02:05Z", "now": "2026-12-02T14:02:05+00:00",
 "panel": true, "accepting": true,
 "teams": [{"id": "app", "name": "Application team", "busy": true},
           {"id": "reporting", "name": "Reporting team", "busy": false}],
 "state": {"id": "frozen", "name": "Frozen", "since": "2026-12-02T13:58:40+00:00"},
 "buttons": [
   {"id": "cutover-stop", "team": "app", "label": "Stop the application",
    "description": "…", "choice": null, "confirm": "…", "repeatable": false,
    "available": false, "reason": "Application team is busy"},
   {"id": "run-monthly-report", "team": "reporting", "label": "Run a monthly report now",
    "description": "…", "choice": {"name": "month", "label": "Month",
    "values": ["2026-11", "2026-10", "…"]}, "confirm": "…", "repeatable": true,
    "available": true, "reason": null}],
 "running": [{"request": "20261202T140201Z-0c41aa", "button": "cutover-stop",
              "team": "app", "text": "Stopping the application since 14:02",
              "since": "2026-12-02T14:02:03+00:00"}],
 "history": [{"request": "20261202T140201Z-0c41aa", "at": "2026-12-02T14:02:03+00:00",
              "button": "cutover-stop", "team": "app", "label": "Stop the application",
              "choice": null, "origin": "console", "status": "running",
              "text": "Stopping the application since 14:02", "ended_at": null}],
 "handouts": []}
```

## 10. The loop (chunk 5)

### 10.1 The unit and `gmctl panel`

- **`gmctl panel run <scenario> --playground <p>`** runs the loop; the
  unit `dbagm-<game>_panel.service` (`aging.unit_name(game_id,
  "panel")`) runs it, its text as the provider's unit's.
- **Installed** by `deploy`, enabled and started, in a game where
  `panel.needs_loop(scenario)`: a `panel:`, or a scheduled handout or
  release (spec D771). A game with none installs no unit.
- **Lifecycle**, as the provider's: `restart` rotates the press log
  and replaces the unit (a new game id); `clean-restart` restarts it;
  `teardown` removes it; `fit`, over a previous game's local
  implementation, rotates the press log and removes `panel-status.json`.
  `panel.rotate_events(ldir)` renames `panel-events.yaml` to
  `panel-events-<UTC yyyymmddThhmmssZ>.yaml` through
  `Spool.rotate_events`.
- **`panel-status.json`**, GM side, after each round: `{game_id, pid,
  at, accepting, state, busy: [team ids], running: [request ids]}`.
  `gmctl panel status` prints it with the log's last presses, the GM's
  view, and says when the loop ran no round within 60 s; `gmctl panel
  stop` stops the unit. Neither presses.

### 10.2 A round

Every 5 seconds (the provider's period; the plan's latency
measurement): the game gone ends the loop (`provider.game_gone`'s
test); the claim (both spools); each valid press judged (§9.3) and
either refused (`Spool.finish`, `refused`) or accepted (`Spool.finish`,
`done`, the `running` text) and handed to its team's worker; the
scheduled deliveries due (§10.5); the state written when due. The game
clock is `provider.game_now(impl)`; the stage is read from `state.yaml`
each round.

### 10.3 A press's course

One worker thread per team, one press at a time, after the acceptance:

1. the `valid_when` checks (§11), then the `press` event;
2. the actions in order (§10.4), each with its `action` events; a
   failed action ends the press, the later ones not run;
3. after the last action, the button's `delay` (seconds of game time,
   which runs at the real rate), slept from the last action's end;
4. on success, `moves_to`'s `state` event when the button has one;
5. the `complete` event, `done` or `failed`, with the ack's text.

The team is busy from the acceptance to the `complete` event. A
non-repeatable button is used by its accepted press, even a failed one.
Its state does not move on a failure (spec D793).

### 10.4 The actions on the nodes

Each action runs `gm-scheduler-control` (§6) as root through
`execnode.exec_node(…, "root", argv=(…))` on each node it names, in the
order written, every node even after one fails; the action is `done`
when every node exits 0, else `failed` with the first error line
(`<node>: <line>`; exit 3: `<node>: outcome unknown`). Exec timeouts:
`run-job` and `run-report` 1800 s, the rest 60 s. The nodes, the
`action` event's `nodes` (`panel.action_nodes`): the job's node for
`run-job` and `run-report` (never the `on=` node, an option), the apps
for `repoint-apps`, `deploy-release` and `maintenance-on`/`-off`, the
producer for `pause-producer`/`resume-producer`; deduplicated, in the
order written. §6.5's mapping, with:

- **`maintenance-on <apps> [refuse|hold]`**: `refuse` when absent;
  `hold` with the wrapper's default timeout.
- **`run-job <node>/<job> [<name>=<value>...]`**: the options in the
  order written, placeholders substituted.
- **`repoint-apps <apps> <node>`** moves, on each app, the
  **application's database connections**: every `sql/postgresql`
  connection of the node's `schedule.yaml` as seeded whose target host
  is the app's **database host**, the target host of the first SQL
  connection a stream names, else the first a job names (`connection:`,
  or a script job's `connections:` values, in order) in `jobs.yaml` as
  seeded. One `repoint <connection> <node>` each; pointing back at the
  database host ends the repoint (§6.2). HTTP connections never move.
  `panelspec.app_database(scenario, node) -> (host, [connection
  names])` computes it; the loader (chunk 5, in `panelspec`) refuses a
  `repoint-apps` app with none, and a `cutover` whose app's database
  host is not its `source.node` (spec D792).
- **`run-report <node>/<report> period=<p> [on=<node>]`**: `on=` points
  the job's `connection:`, or for a script job its `connections:`'s
  `source` entry; the loader refuses `on=` on a script job without
  `source`. The job is read from the `jobs.yaml` of the release the
  loop last deployed on that node (press or schedule, from the log),
  else as seeded.
  **Known risk** (chunk 5): a pressed `deploy-release` that fails on
  some apps and succeeds on others is logged as one `failed` action,
  so the rebuild at a start counts the release on none of them, and
  `run-report`'s `on=` may read the previous release's `jobs.yaml` on
  a node that has the new one. A failed deploy already ends the press;
  fixing it (per-node results in the log) is a plan revision.
- **Outage marks**: `maintenance-on`'s `done` event carries `outage:
  start`, `maintenance-off`'s `done` event `outage: end`; a `started`
  or `failed` event carries none (master spec 6.7: from completion to
  completion).

### 10.5 Scheduled handouts and releases

- **Due** at the first hand-over (`aging.handover_instant`) plus `at`
  minutes, as the game's four hours count; nothing before the
  hand-over. Each is done once per press log, so a game restart's new
  log delivers again, at once what has fallen due.
- **A handout** is written on the bastion as root, atomically, at
  `/home/player/<name>`, `player:player` 0644, over any file of that
  name; then its `handout` event and its entry in the state's
  `handouts`. A handout that fails to write is tried again each round
  until written; its `failed` event is logged once.
- **A release**, on each app in turn: `deploy-release <release>
  --scheduled`. A node whose `status` reads frozen gets a `release`
  event `held` and is tried again each round until unfrozen, then
  deployed (O364, the default built); `held` is logged once per node
  and release, and a deploy refused because the node is frozen (frozen
  between the read and the deploy) counts as `held`. A failed `status`
  read or any other refusal or error is `failed`, and not tried again.

### 10.6 A start after a stop

Besides the library's recovery of claimed requests (D702): a press
accepted and not complete whose actions have all ended without failure
resumes its delay and completes; any other (an action `started`
without its end, or actions left unrun) gets, for a started action, its
`action` event `failed`, `interrupted`, then `complete` `failed`, and
nothing is re-run. A press with no `press` event gets none.

## 11. `valid_when` checks (spec D791)

- **As written** in the answer key's `panel.<button>.valid_when`: a
  path under `gm/`, or `{script: <path>, on: <node>}`. A bare path runs
  on the `to.node` of the change whose `panel_path` holds the button,
  else on the scenario's only `postgres` node; otherwise the loader
  refuses it, naming the `{script, on}` form. Loaded as `[{script,
  on}]` (§4).
- **Where and as whom**: on its node, as root, the script fed to `sh
  -s` through `exec_node`, as a sealed check is; a database is reached
  as `gm_check` through the node's `check-psql`, which `--node` points
  at another database node. Environment: `PANEL_BUTTON`,
  `PANEL_CHOICE` (the value, or empty), `PANEL_FROM` (the state's id,
  or empty).
- **When**: in the team's worker after the acceptance, before the first
  action, one after another, each given 20 s.
- **Recorded** in the `press` event as `{check: <path>, on: <node>,
  exit: <int> | null, reason: <text>}`: `reason` the first line of
  standard output, else of standard error, at most 200 characters;
  `exit: null` with `timed out after 20 s` or the exec's error. Never
  shown, never blocking: whatever the exits, the actions run.

## 12. What `render` writes (chunk 5)

### 12.1 The initial state and the customer's date

- **`panel.initial_state(scenario, impl, now) -> dict`** builds §9.2's
  render-time state; the loop starts from it at every write and fills
  in the live keys, as the provider does from
  `initial_fogbank_state`.
- **Written** to `local/<playground>/panel-state.json` and mounted on
  the bastion as the config `<game_id>_<bastion>_panel_state` (kind
  `panel_state`) at `/opt/gm/panel/initial-state.json`, `root:root`
  0444, in a game with a `panel:` or a scheduled handout
  (`localimpl.panel_state_configs`, its name in `_derived_lengths`).
  `render` refuses either without a bastion node, and the loader
  already refuses a `panel:` without one (`scenario.yaml: panel: no
  bastion node`).
- **The customer's date** for `panelspec.choice_values` is
  `panel.choice_date(impl)`: the planned hand-over
  (`timeline.planned_handover`) in the game's zone, else the
  implementation's `created_at` in it. `render` (the initial state) and
  the loop (the claim's check) both pass `choice_date(impl)` and the
  loaded `Scenario` (render's, the loop's
  `localimpl.load_game_scenario`), so the wrapper's lists and the
  loop's agree for the whole game, a restart included (spec D789).

### 12.2 The release folders' mounts (§5.2)

Every regular file under a scenario's `releases/<release>/<node>/`, for
each scheduler node, is a config of that node: kind `release`, name
`<game_id>_<node>_rel-<the first 10 hex of sha256("<release>/<relative
path>")>`, file its scenario-relative path, path
`/opt/gm/releases/<release>/<relative path>`, `uid 0`, `gid 0`, mode
`0400`, as chunk 3's stack test mounts them. `_derived_lengths` counts
`_<node>_rel-<10 hex>`.

### 12.3 The game's page on the bastion (chunks 6, 7, 5)

`bastion` 0.10.0 adds an optional seed file `panel.md`, path
`/home/player/panel.md`, rendered at `/docs/panel-game` in a game with a
panel. A scenario with a `panel:` maps it in its bastion's
`seed_files` as `panel.md: player/panel.md`; the loader refuses a panel
without it. Chunk 7 generates the page; chunk 5, after 6 and 7, adds
the refusal and `fixture-panel`'s mapping.

## 13. The press log

### 13.1 Events and keys

`panel-events.yaml`, in the local implementation, written by
`requests.py` (spec D767): each line `- ` and one-line JSON, `seq` and
`at` filled in by the library, then `event`, `request`, and the kind's
subject `button`. The library's events carry `verb` (`press`) and
`origin`; the panel's own events do not.

| Event | Keys after `seq`, `at`, `event` | Written |
|---|---|---|
| `request` | `request`, `verb`, `origin`, `button`, `args`, `message` (`""`) | by the claim |
| `outcome` | `request`, `verb`, `origin`, `button`, `outcome` (`done` or `refused`; `failed` only for the library's restart text or an internal error), `message` (the `running` text, substituted, or the refusal's) | at the acceptance or the refusal |
| `press` | `request`, `button`, `team`, `from` (state id or `null`), `choice` (object or `null`), `valid_when` (§11) | after the checks |
| `action` | `request`, `button`, `action`, `nodes` (list), `status` (`started`, `done`, `failed`), `outage` (optional, §10.4), `message` (`""` unless failed) | at each action's start and end |
| `state` | `request`, `button`, `from`, `state` | at a completion that moves it |
| `complete` | `request`, `button`, `status` (`done` or `failed`), `message` (the ack, substituted) | last |
| `handout` | `request` (`null`), `scheduled` (its id), `name`, `status` (`delivered` or `failed`), `message` | §10.5 |
| `release` | `request` (`null`), `scheduled` (its id), `release`, `node`, `status` (`done`, `held`, `failed`), `message` | §10.5 |

The `complete` event is the build's addition to master spec 6.7's list
(spec D793): a stateless button's completion, and a failed one's, have
no other mark. A downtime reader takes the `outage` marks; the
evaluation joins a change's `panel_path` to the `press` events.

### 13.2 Example

The key names are exact; the ack texts are illustrative. Key order
carries no meaning: the log as built writes each event's keys in
`requests.py`'s order (`seq`, `at`, `event`, `request`, the subject
`button`, then `status` and `message`, then the kind's own keys such as
`action`, `nodes`, `outage`), not in the order shown here.

```yaml
- {"seq": 14, "at": "2026-12-02T14:02:03+00:00", "event": "request", "request": "20261202T140201Z-0c41aa", "verb": "press", "origin": "console", "button": "cutover-stop", "args": {"button": "cutover-stop"}, "message": ""}
- {"seq": 15, "at": "2026-12-02T14:02:03+00:00", "event": "outcome", "request": "20261202T140201Z-0c41aa", "verb": "press", "origin": "console", "button": "cutover-stop", "outcome": "done", "message": "Stopping the application since 14:02"}
- {"seq": 16, "at": "2026-12-02T14:02:04+00:00", "event": "press", "request": "20261202T140201Z-0c41aa", "button": "cutover-stop", "team": "app", "from": "frozen", "choice": null, "valid_when": [{"check": "checks/subscription-caught-up.sh", "on": "records-new", "exit": 0, "reason": "lag 0 bytes"}]}
- {"seq": 17, "at": "2026-12-02T14:02:04+00:00", "event": "action", "request": "20261202T140201Z-0c41aa", "button": "cutover-stop", "action": "maintenance-on", "nodes": ["shop-orders", "shop-web", "reports"], "status": "started", "message": ""}
- {"seq": 18, "at": "2026-12-02T14:02:05+00:00", "event": "action", "request": "20261202T140201Z-0c41aa", "button": "cutover-stop", "action": "maintenance-on", "nodes": ["shop-orders", "shop-web", "reports"], "status": "done", "outage": "start", "message": ""}
- {"seq": 19, "at": "2026-12-02T14:03:05+00:00", "event": "state", "request": "20261202T140201Z-0c41aa", "button": "cutover-stop", "from": "frozen", "state": "stopped"}
- {"seq": 20, "at": "2026-12-02T14:03:05+00:00", "event": "complete", "request": "20261202T140201Z-0c41aa", "button": "cutover-stop", "status": "done", "message": "Application stopped at 14:03"}
- {"seq": 31, "at": "2026-12-02T15:10:50+00:00", "event": "outcome", "request": "20261202T151049Z-7be210", "verb": "press", "origin": "cli", "button": "cutover-close", "outcome": "refused", "message": "not available: not valid in the state \"Application stopped\""}
```

## 14. The pair image (chunk 10)

**Capture W3 (wave 3), §14 to §16.** Recorded at wave 3's preflight,
before any code, against `dev` `4dc2d6e9` (wave 2 merged):
`bricks/postgres/` 0.7.0 (the `Dockerfile`, `brick.yaml`'s `engines:`
and `volumes`, `gm-entrypoint`, the s6 run script, `gm-snapshot-db`,
`check-psql`, `clone-standby`, the profile, `sudoers.d/gm-player`,
the health check), `tools/gm/model.py` (`_check_engine_pin`,
`image_key`, `image_build_args`, `_check_standbys`, the `changes:`
loader), `localimpl.py` (`pg_paths`), `snapshot.py`, `restart.py`
(`restore_args`), `fit.py` (`build_command`), `panel.py` and
`requests.py` (the press log), `checks.py`, the scheduler's log
(`bricks/scheduler/docs/gm.md`) and `tools/tests/fixtures/fixture-change/`.
W1 §1.2 and §2.2 point here for the pair's volume, environment and
build arguments (spec D795, D796).

### 14.1 The pin and the build

- **`pair_with`**: chunk 10 sets the 13 entry's `pair_with: ["19"]`;
  19's stays `[]`. A pair always upgrades from `engine` to `pair`.
- **Build arguments** (`model.image_build_args` for a pair): the
  engine's as W1 §2.2 (`ENGINE`, `ENGINE_SOURCE`, its packages in key
  order), then `PAIR=<pair>`, `PAIR_SOURCE=<the pair's source.kind>`,
  then each of the pair's `source.packages` as `PAIR_<NAME>`, in key
  order. The tag is W1 §2.1's key (`…/postgres:0.7.0-pg13-19`), alone;
  the engine's `build.dockerfile`, when set, serves the pair too. The
  loader refuses a `packages` key named `PAIR`, `PAIR_SOURCE` or
  starting `PAIR_`.
- **The Dockerfile**: `ARG PAIR=` (empty) and its `PAIR_*` arguments
  are declared after the engine's install, followed by one `RUN`
  installing the pair's server, client and extensions at their pins
  (no-op on a single-engine image), asserting both majors' servers
  present and no third. The engine's install layer is therefore shared
  by the engine's image and its pair; the layers after it rebuild per
  pin, as they already do per engine (wave 2's gate: four small
  layers, about 114 kB). `install -d` makes `/var/lib/postgresql/<m>/data`
  for both majors.
- **The image's environment**: `PG_MAJOR=<engine>` as today, and
  `PG_PAIR=<pair>` (empty on a single-engine image). `PATH` names the
  engine's binaries.

### 14.2 The volume

- `brick.yaml`'s `pgdata` gains **`pair_path: /var/lib/postgresql`**,
  no token. On a pair node the loader sets the volume's `path` to
  `pair_path` (W1 §2.3's `{engine}` resolution applies to the rest);
  `implementation.yaml` records it. The brick check requires
  `pair_path` on every `{engine}` volume of a brick one of whose
  engines has a non-empty `pair_with`.
- **Layout**: `/var/lib/postgresql` `postgres:postgres` 0755 (postgres's
  home); `13/data` and `19/data` `postgres:postgres` 0700, made by the
  entrypoint when absent. At the hand-over `<engine>/data` holds the
  cluster and `<pair>/data` is empty.
- **The tools' paths**: `localimpl.pg_paths` on a pair node (its pin
  has `pair`) returns `(/usr/lib/postgresql/<engine>/bin,
  <volume path>/<engine>/data)`. Before the hand-over the active cluster
  is always the engine's, so the fill, the clean restart and the
  managed check read the right one.
- **The configuration** stays one directory, `/etc/postgresql` (the
  `pgconf` volume), for both majors (spec D796): the server is started
  with it whichever cluster is active, and `gm-pg-upgrade` hands it to
  both servers `pg_upgrade` starts (how: chunk 10's, proved by its stack
  test). A setting 19 refuses is the players' to remove (the removed
  settings trap).
- **No pair node is a standby or has one** in v1.2 (spec D796): the
  loader refuses `standby_of` on a pair node and naming a pair node.

### 14.3 The active cluster

- **Where**: `/var/lib/gm-state/pg-active` (the root-owned `gmstate`
  volume), one line, the major; absent means the engine.
- **The entrypoint** reads it on a pair image, checks it is
  `PG_MAJOR` or `PG_PAIR`, and exports `PG_MAJOR=<active>` before
  `exec /init`, so s6-overlay's `/run/s6/container_environment/PG_MAJOR`
  names the active major and every script reading it (the s6 run
  script, the reload and restart wrappers, `check-psql`, the snapshot,
  the clone, the profile) follows it unchanged. A `docker exec`'s
  `PG_MAJOR` stays the image's: no script reads it.
- **The health check** needs no change: it asks the socket.
- **After the hand-over** the GM reads the active major from the node
  (`gmctl exec` on `pg-active`, or the server's `server_version_num`),
  never from the pin.

### 14.4 The wrappers

Both in every image, root-owned 0755, run by `player` through sudo
(`sudoers.d/gm-player` gains both, with arguments); on a single-engine
image both refuse, exit 2: `this node carries one engine (<m>)`.

| Command | Does | Exit |
|---|---|---|
| `gm-pg-switch` | prints `active=<m> engines=<engine>,<pair> service=up|down` | 0 |
| `gm-pg-switch off` | stops the service (`s6-svc -wD -d`, 60 s), the node serving nothing; not recorded, a container restart starts the active cluster | 0, 1 not stopped |
| `gm-pg-switch <m>` | `<m>` one of the two, its `data` initialised (`PG_VERSION`), else refused; stops the service, writes `pg-active` and the container environment's `PG_MAJOR`, starts the service and waits 60 s for `pg_isready` | 0 serving, 1 not serving (the server log names why), 2 refused |
| `gm-pg-upgrade initdb [options]` | as `postgres`, `/usr/lib/postgresql/<pair>/bin/initdb -D /var/lib/postgresql/<pair>/data [options]`; refused unless that directory is empty | initdb's, 2 refused |
| `gm-pg-upgrade pg_upgrade [options]` | as `postgres`, from `/var/lib/postgresql`, `pg_upgrade` of the pair with `-b`, `-B`, `-d`, `-D` fixed to the engine's and the pair's binaries and data, the shared configuration given to both; then copies the run's `pg_upgrade_output.d` to `/var/log/postgresql/pg_upgrade/<UTC yyyymmddThhmmssZ>/` (`postgres:pgconf`, readable by the players' group) and prints its path | pg_upgrade's, 2 refused |
| `gm-pg-upgrade discard` | empties `<pair>/data` while the active cluster is the engine's and the service is not running it; refused otherwise | 0, 1 not emptied, 2 refused |

- **Options** are allow-listed, the refusal naming the allowed ones and
  the fixed directories (access model 7). `initdb`: the cluster's shape
  only (checksums on or off, encoding, locale and its providers,
  authentication methods, the superuser's name, WAL segment size,
  group access, `--no-sync`); never a path (`-D`, `-X`, `-L`), `-c`
  or a password file. `pg_upgrade`: `--check`, `--link`, `--copy`,
  `--clone`, `--copy-file-range`, `--swap`, `--jobs`, `--verbose`,
  `--retain`; never `-b`, `-B`, `-d`, `-D`, `-o`, `-O`, `-p`, `-P`,
  `-s`, `-U`. `pg_upgrade` judges whether the servers are stopped.
- The players get no general `sudo -u postgres`.
- **As built (chunk 10; spec D804)**, what the players and the GM see:
  - both wrappers run as `postgres` with a clean environment
    (`env -i`), so `initdb` gets no `LANG`: its defaults are the C
    locale and, from 18, checksums on, while the engine's cluster is
    `UTF8`, `C.UTF-8`, no checksums. Matching it is the players' part
    (a trap, not a fault of the wrapper). `initdb`'s own
    `postgresql.conf` and `pg_hba.conf` are removed after it, as at
    the first start;
  - `pg_upgrade` runs from `/var/lib/postgresql` with `-o` and `-O`
    both `-c config_file=/etc/postgresql/postgresql.conf -c
    hba_file=/etc/postgresql/pg_hba.conf` (how §14.2's shared
    configuration reaches both servers), `-s /run/postgresql`, the old
    server's port 5432 when the engine is active and running (so
    `--check` works against the live server), 50432 otherwise, the new
    one's 50433;
  - it always passes `--retain` itself; after the run it copies
    `pg_upgrade_output.d` and the scripts the run wrote in
    `/var/lib/postgresql` (`update_extensions.sql`,
    `delete_old_cluster.sh`) to
    `/var/log/postgresql/pg_upgrade/<UTC yyyymmddThhmmssZ>/`
    (`postgres:pgconf` 2750, files group-readable), prints that path,
    then removes the output from the new cluster unless the players
    asked for `--retain`.
- **Extensions survive `pg_upgrade` and `pg_dump`** (spec D803): on
  every engine `gm-entrypoint` creates `pg_stat_statements` on a
  temporary socket-only server started for it alone, not in
  single-user mode (which gave the extension an OID below 16384 and no
  array type, so `pg_dump` skipped it while dumping its grants and
  `pg_upgrade --link` failed). Clusters created by an image before
  chunk 10's merge (`e97145c5`) keep the flaw; none is upgraded or
  dumped by a v1.2 mission.

### 14.5 The snapshot and the restore

- On a pair node `gm-snapshot-db`'s stream is **rooted at the volume**:
  the base backup under `./<engine>/data/` (the active cluster, which
  before the hand-over is always the engine's) and `./<pair>/data/`
  empty, `postgres` 0700; nothing else of the home. How it builds the
  stream is chunk 10's (a plain backup into a scratch directory on the
  volume, then one tar, is enough at these sizes).
- `snapshot.py` and `restart.py`'s `restore_args` are unchanged: the
  restore extracts the stream at the volume's root. The `gmstate` copy
  carries `pg-active`.

## 15. Change checks and the downtime (chunk 11)

### 15.1 What `gmctl check` runs

- After the fault instances' lines, each change of the answer key that
  is not plan-only runs its `end_state` entries in order, each as a
  sealed check (W1 §4: `script` under `gm/`, `at_handover`, `on`
  defaulting to the change's `to.node`, as root), one line each:
  `<change id> <script>: passed|failed|error — <first output line>`
  (exit 0 passed, 1 failed, anything else error). `--change <id>`
  (repeatable) runs those changes only; `--instance` and `--change`
  together run both selections.
- Then, for a change with `constraints.downtime`, one line:
  `<change id> downtime: within|over|unknown — write <N> s (budget
  <B> s, best <b> s), planned <P> s, unplanned <U> s`, and the figures
  file (§15.4). `unknown` when no producer's log could be read.
- `check`'s exit counts a `failed` or `over` as a `present`, an
  `error` or `unknown` as an error.

### 15.2 A change check's inputs

Every `end_state` script gets, besides the sealed checks' variables:

| Variable | Value |
|---|---|
| `CHANGE_ID`, `CHANGE_KIND` | the change's |
| `CHANGE_FROM_NODE`, `CHANGE_FROM_ENGINE`, `CHANGE_TO_NODE`, `CHANGE_TO_ENGINE` | the change's `from` and `to` |
| `CHANGE_EXPECTED` | a `schema-mapping` change: the expected figures' last run (§16.4), one-line JSON, `{"tables": [{"target", "rows", "key": ["<column>", ...], "checksums": {"<column>": "<md5>"}}]}`, `key` the columns the reference ordered its checksums by (spec D809); else empty |
| `CHANGE_STOPPED_AT` | the planned outage's start (§15.3) as `YYYY-MM-DDTHH:MM:SSZ`, else empty |

Figures, never the GM files' lines (v1.1's provider checks' rule). The
checksum a script computes on the target is §16.3's SQL.

- **The standard set**: `checks/change/` (new, at the repository's
  root) holds the typical checks of master spec 7.2 as scripts reading
  these variables (`engine.sh`, `rows-match.sh`, `sequences-ahead.sh`,
  `extensions.sh`, `standby-streams.sh`, `apps-on-target.sh`,
  `old-node-no-writes.sh`); a scenario copies the ones it uses into
  its `gm/checks/`, as the loader reads `end_state` paths under `gm/`.
  The budget is no script: §15.3 judges it.
- **Their limits**, which a scenario designs around (spec D812; each
  script's header says more):
  - `rows-match.sh` orders each table's checksums by
    `CHANGE_EXPECTED`'s `key` (spec D809);
  - `old-node-no-writes.sh` runs only with `on: <the change's
    from.node>` in its `end_state` entry, and refuses anywhere else;
  - it counts any write on the old node, a replication back into it
    (a rollback path) included: a scenario that keeps one writes its
    own check;
  - `apps-on-target.sh` counts the network sessions, other than the
    check role's, whose `application_name` is set and is not a client
    tool's: a scenario's applications set one (a scheduler does);
  - `extensions.sh`, `sequences-ahead.sh` and `old-node-no-writes.sh`
    read every database taking connections on the node, and
    `rows-match.sh` the one holding every target table: a database the
    change leaves alone counts too.

### 15.3 The downtime measure

Read on the GM side from each node of `constraints.downtime.producers`
(writes) and `consumers` (reads; optional, new, spec D797), their
`/var/log/scheduler/scheduler.log` through the exec path, and from the
press log `panel-events.yaml` (W2 §13), over **the window of play**:
from the first hand-over to the check.

- **Write unavailability** per producer: the sum of `error_seconds`
  over its `summary` lines in the window, plus 60 for each minute of
  the window with no `summary` (an outage minute); the headline figure
  is the largest producer's. Taken as is (spec D786, D810): whole
  seconds touched, from about 1.5 s above an outage's length to about
  2 s below it, and further below for a producer calling less than once
  a second (§6.4); the figures say so in `note` (O363 for a tolerance at
  the budget).
- **Read unavailability**: the same over `consumers`; absent, `null`.
- **Degraded time**: the minutes in which any of a producer's `key`
  lines has a p99 above `constraints.downtime.degraded_p99_ms` (optional, new, spec
  D797), counted per producer; absent, `null` and the minutes' p95 and
  p99 listed for the GM.
- **Failed calls and jobs**: the `errors` of the `summary` lines; the
  `run … phase=end status=error` lines of the producers and consumers.
- **Planned and unplanned**: the planned outage runs from the first
  `outage: start` mark to the next `outage: end` (W2 §10.4; absent
  end: to the check), each mark's `at` read as an instant. A minute
  overlapping it is planned; every other error second is unplanned. A
  minute is the finest grain: an unplanned error in a minute the
  planned outage touches counts as planned, and the figures say so.
- **The window** (changed by spec D839): the first and last minute
  with errors against `constraints.window`, its `handover+<N>m`
  offsets counted from the planned hand-over fixed at render
  (`timeline.planned_handover` in `implementation.yaml`), else, with
  none, from the first hand-over. Only the window moves: the window of
  play, the planned outage and §10.5's scheduled handouts and releases
  keep the first hand-over.
- **Judging** (master spec 7.4): `over` when the write figure exceeds
  `budget`, else `within`; lost writes are the change checks'.

### 15.4 The figures handed to the evaluation

`downtime-<change id>.yaml` in the local implementation, rewritten at
each `check`, read by `game-master-evaluation` (chunk 13):

```yaml
format: 1
change: <id>
computed_at: <UTC …Z>
window: {start: <UTC …Z>, end: <UTC …Z>}        # the first hand-over to the check
budget: <s>
best: <s>
verdict: within | over | unknown
write_seconds: <int> | null                    # the headline: the largest producer's
read_seconds: <int> | null
planned: {start: <UTC …Z> | null, end: <UTC …Z> | null, seconds: <int> | null}
unplanned_seconds: <int> | null
first_error: <UTC minute> | null
last_error: <UTC minute> | null
in_window: true | false | null                 # constraints.window, null without one
window_anchor: {at: <UTC …Z>, from: planned | handover} | null   # what the window counts from (§15.3, spec D839); null without one
nodes:
  - node: <name>
    role: producer | consumer
    error_seconds: <int>
    outage_minutes: [<UTC minute>, ...]
    error_minutes: [{minute, error_seconds, errors, p95_ms, p99_ms, planned}]
    failed_calls: <int>
    failed_jobs: [{job, at}]
    degraded_minutes: <int> | null
note: <the per-second count's limits, both ways, D786, D810>
```

## 16. The mapping and the expected figures (chunk 12)

### 16.1 The mapping source

`mapping/v<n>.yaml` (W1 §4), the players' columns plus GM-only keys
(spec D797), never rendered:

```yaml
databases: {from: <legacy database>, to: <target database>}   # GM-only
tables:
  <legacy table>:
    new_table: <schema.table> | null          # null: dropped
    key: [<new column>, ...]                  # GM-only: the checksums' order; default the target's primary key
    rows:
      - {old_field: <name> | null, old_type: <type> | null,
         new_field: <name> | null, new_type: <type> | null, notes: <text>,
         sql: <expression over the legacy row>}   # GM-only; default <old_field>::<new_type>
added_tables:
  <schema.table>:
    key: [...]
    rows: [{old_field: null, ..., sql: <expression>}]
```

### 16.2 The handout

- `gmctl mapping render <scenario>` writes each source's Markdown:
  v1 to `player/mapping-v1.md` (a bastion seed file, `mapping-v1.md`),
  each later one to `player/scheduled/mapping-v<n>.md` (a scheduled
  handout, W1 §5.1). One section per legacy table, `## <legacy> →
  <new table>` (`→ (dropped)`), then the added tables, `## (new) →
  <table>`; each a table: Old field, Old type, New field, New type,
  Notes, one row per mapping row, `—` for a null.
- Its last line: `<!-- mapping v<n> sha256:<hex of the source file's
  bytes> -->`. The loader refuses a scenario whose handout's digest is
  not its source's, naming `gmctl mapping render`.
- **The revision's summary**: `mapping.revision(a, b)` returns per
  table the rows added, removed and changed (a row's identity: its
  `new_field`, else its `old_field`) and the tables added and dropped;
  `gmctl mapping render` prints it; the scenario document shows it
  (capture W4).

### 16.3 The checksum

Per column, on a session with `TimeZone 'UTC'`, `DateStyle 'ISO,
YMD'`, `IntervalStyle 'postgres'`, `extra_float_digits 1`,
`bytea_output 'hex'`:

```sql
SELECT md5(coalesce(string_agg(coalesce(<column>::text, '\N'), E'\n'
                                ORDER BY <key columns>), ''))
FROM <table>;
```

The same text in `mapping.py` and in the shell of the standard
`rows-match.sh`.

### 16.4 The reference migration and its file

- `gmctl mapping reference <scenario> [--change <id>]`, at any deployed
  stage from the data load: on the change's `from.node`, as `postgres`
  through the exec path, a scratch database `gm_reference` (dropped
  after, failure included) holding the target's schema as `to.node`
  holds it, filled from the legacy database by the last mapping
  source's `sql` expressions, row by row: a row whose expression or
  insert fails is rejected with its SQLSTATE's message. At setup it
  runs before the snapshot; the measure is its time.
- **Rerun at the check** (O366's default): `gmctl check` runs it again
  on the legacy data as it stands, so the figures are those of the
  source when it stopped taking writes; the check uses the last run.
- **The file**, `reference-<change id>.yaml` in the local
  implementation:

```yaml
format: 1
change: <id>
mapping: v<n>
runs:                                  # oldest first
  - phase: setup | check
    at: <UTC …Z>
    seconds: <float>
    tables:
      - legacy: <table> | null         # null: an added table
        target: <schema.table>
        key: [<column>, ...]           # the checksums' order as resolved (spec D809)
        read: <int>
        written: <int>
        rejected: <int>
        checksums: {<column>: <md5>}
        rejects: [{key: {<legacy key column>: <value>}, column: <name> | null, reason: <text>}]
```

## 17. The scenario document's Changes and Control panel (chunk 13a)

**Capture W4 (wave 4).** Recorded at wave 4's preflight, before any
code, against `dev` `165ced75` (wave 3 merged):
`.claude/skills/scenario-document/` (`SKILL.md`, `template.md`),
`tools/gm/panelspec.py` (`expand`), `tools/gm/mapping.py`
(`load_sources`, `revision`, `revision_lines`), `tools/gm/model.py`
(`load_scenario`, `_check_difficulty`, `CHANGE_DIFFICULTY`, the
`changes:` loader), and fixture-panel's and fixture-change's folders.
Chunk 13a builds it into the skill; chunks 14 to 16 generate their
READMEs with it (spec D815).

### 17.1 Where, and when present

- Two unnumbered top-level sections, `## Changes` then `## Control
  panel`, after section 7 and before `## Fake aging`, which stays last.
  No numbered section is renumbered; no anchor of sections 1 to 7
  moves.
- `## Changes` is present when the answer key has `changes:`.
  `## Control panel` is present when `scenario.yaml` has `panel:` or
  `scheduled:` (the panel's loop delivers scheduled handouts and
  releases with or without buttons, spec D771). Otherwise each is
  absent, with no placeholder line: a scenario with neither gets the
  document it got before, apart from §17.4's lines.
- GM-side material, as the whole document. Player texts (labels,
  descriptions, confirmations, acknowledgements, announcements) are
  quoted beside the GM side; nothing here reaches the bastion.
- **Never expanded by hand.** The tables come from a snippet in
  `SKILL.md` (chunk 13a writes it, as v1.1's Fogbank snippet): the
  scenario loaded by `model.load_scenario`, the panel from
  `panelspec.expand`, the answer key's `panel:` and `changes:` as loaded
  (§4), `Scenario.scheduled` (§5.1), and the revisions from
  `mapping.load_sources`, `revision` and `revision_lines`, which write
  nothing. Computed choices print as their token, never resolved: the
  document holds no date of a game.

### 17.2 `## Changes`

Its first line: "What the players are asked to change (the answer
key's `changes:`). Judged at the final answer by `gmctl check`: one
line per end-state check, then the downtime line; the figures are the
local implementation's, never this document's."

One subsection per change, in the answer key's order:
`### Change `<id>`: `<kind>`, issue `<issue>``, then a table, Item and
Value, these rows in this order:

| Item | Value |
|---|---|
| From | `<from.node>`, engine <from.engine>; `—` on a plan-only change |
| To | `<to.node>`, engine <to.engine>; `—` on a plan-only change |
| Methods accepted | each as `<method>`, comma-separated |
| Window | `handover+<N>m` to `handover+<N>m`, or "none" |
| Downtime | "budget <B> s, best <b> s; writes on `<producer>`, ...; reads on `<consumer>`, ... or "reads not measured"; degraded above a p99 of <ms> ms, or "degraded time listed, not judged"", or "not measured" without `downtime` |
| Data loss | none |
| Keep | the items, joined with "; ", or "nothing named" |
| Deliverables | as written, comma-separated |
| Panel path | the buttons in order, each `` `<id>` `` linked to its subsection in "Control panel", joined with " → ", or "none: not through the panel" |
| Traps | the fault instances the issue covers, `` `<instance>` (`<fault.id>`) ``, or "none" |

Seconds as loaded (§4): a budget written `5m` reads 300 s.

- **A plan-only change** (`from` and `to` null; its issue expects
  `propose`): after the table, "Plan only: judged on the report alone;
  no end state is checked and no downtime measured." It has no
  end-state table.
- **The end state**: "End state, sealed change checks (§15.1), in
  order:", then one row per `end_state` entry:

  | Check | Runs on | At hand-over | Notes |
  |---|---|---|---|
  | `<script>` | `<on>`, or "`<to.node>` (the default)" | <exit> (0: fixed, 1: present, 3: too soon to tell) | <notes>, or — |

- **Acceptable answers**: as an instance's (section 6), each present
  item of `acceptable` on its own line.
- **A `schema-mapping` change** adds `#### Mapping`:
  - the sources, GM side: `mapping/v<n>.yaml`, each;
  - the handouts: `player/mapping-v1.md` (the bastion's seed file
    `mapping-v1.md`, also at `/docs/mapping-v1`), then each later one,
    `player/scheduled/mapping-v<n>.md`, with the scheduled handout
    delivering it (its `id` and `at`), or "not scheduled";
  - the databases: `<databases.from>` → `<databases.to>`, from the
    last source;
  - each revision, as `revision_lines` prints it (`mapping v<a> -> v<b>:
    ...`), verbatim in a code block;
  - the line "Reference migration: `gmctl mapping reference`, at setup
    before the snapshot and again at `gmctl check` (O366's default);
    its runs are in the local implementation's `reference-<id>.yaml`,
    never in this document."

### 17.3 `## Control panel`

Its first line, with `panel:`: "The players' control panel
(`scenario.yaml`'s `panel:`, expanded; the GM side from the answer
key's `panel:`). The players' page is `player/panel.md`, served at
`/docs/panel-game` and generated by the `control-panel` skill; the
generic page is served at `/docs/panel`." Without `panel:`: "No
buttons: the scenario declares no `panel:`. The panel's loop still
delivers the scheduled handouts and releases below." Then, with
`panel:`:

- `### Teams`: | Team | Name | Buttons |, one row per team in declared
  order, its buttons' ids.
- `### States`: "Initial: `<initial>`.", then | State | Name |, one row
  per state; without states, "None: every button is stateless."
- `### Buttons`: one row per expanded button, in expansion order
  (§3.2):

  | Button | Team | Label | From | Choice | Valid in | Moves to | Repeatable | Confirm | Delay |
  |---|---|---|---|---|---|---|---|---|---|
  | `<id>` | `<team>` | <label> | template `<template>`, or scenario | `<name>` (<label>): the values as written, or `computed: <token>`; — | `any`, or the states | `<state>`, or — (stateless) | yes \| no | yes \| no | <n> s, or 0 |

  then `#### Button `<id>``, one per button, in the same order:
  - **Description**: as expanded;
  - **Confirm**: its text, when it has one;
  - **Actions**, in order, one item each, rejoined from §3.3's form:
    `` `<action> <arg>... <option>=<value>...` ``, placeholders kept;
  - **Acknowledgements**: running, done and failed, as expanded;
  - **Holds**: each `<node>/<job>`, when not empty;
  - **GM side** (the answer key's `panel.<id>`): **Valid when**, each
    `` `<script>` on `<on>` ``, or "none"; **Expected**, the map in one
    line of YAML flow style, or "none"; **Judged**, its text, or "not
    judged". Without an entry: "GM side: none.";
  - **In a panel path**: "step <n> of change `<id>`'s panel path", when
    a change names it.
- `### Scheduled handouts and releases`, with or without `panel:`:

  | Id | Kind | At | What |
  |---|---|---|---|
  | `<id>` | handout | `handover+<N>m` | `<file>`, delivered as `~/<name>`; announced: "<announce>" |
  | `<id>` | release | `handover+<N>m` | `<release>` to `<app>`, ... (`releases/<release>/<node>/`) |

  Handouts first, then releases, each in `scheduled:`'s order; "None
  scheduled." without any. The line under it: "Due at the first
  hand-over plus `at` (§10.5); a release is held on a frozen node and
  deployed once it is unfrozen."

### 17.4 Elsewhere in the document

- **Section 1, Difficulty**: with changes, "score <score> (<n> fault
  instances, and <c> change(s) counting three each)" (master spec 7.3,
  `CHANGE_DIFFICULTY`).
- **Section 3, the Nodes table**: for a brick with `engines:`, the
  Brick column reads `` `<id>` <version>, engine <engine> `` (the engine
  as loaded, the default filled in: §1.2), and `engine <e>, pair <p>`
  for a pair pin; a brick without `engines:` as before.
- **Section 5, an issue a change names**: its Covers line ends with
  "; change `<id>` (see "Changes")".
- **Section 7**:
  - the starter pack names, when the bastion maps them, the game's
    panel page `player/panel.md`, the mapping v1
    `player/mapping-v1.md`, and the schemas `player/legacy-schema.sql`
    and `player/target-schema.sql`;
  - with `scheduled:` handouts, an item **Scheduled handouts**,
    delivered during play: each `<file>`;
  - with release folders, an item **Release folders**, mounted
    read-only on their nodes and unreadable by `player` (§5.2): each
    `releases/<release>/`;
  - the GM side adds the mapping sources, `mapping/v<n>.yaml`.
- **`SKILL.md`'s "Check by reading"** gains the v1.2 items: every
  change with its table, end state and, for a mapping, its revisions;
  every expanded button with its actions and GM side; every scheduled
  delivery; every node's engine; the difficulty's changes. Its
  "Generating it" step 2 names the snippet's sources (§17.1) as the
  v1.2 exception.

## 18. The players' standby build (chunk 18)

Recorded at chunk 18's peek, before any code (spec D821), after the
owner's ruling on O369 (spec D820). Chunk 14's scenario builds on it.

### 18.1 The marker

- `postgres` 0.7.0's `options:` gains **`standby_build`**, with
  `brings: {secrets: [], roles: []}` (the format's template requires
  both keys and the loader refuses `{}`; spec D828) and `docs:
  docs/gm.md#option-standby_build`. A node
  chooses it as any option (`options: [standby_build]`); render's
  `GM_OPTIONS` names it, unchanged; `gm-entrypoint`'s `OPTIONS_KNOWN`
  gains it, and it changes nothing at start.
- The loader adds no rule: its option checks stand. Where the wrapper
  refuses (18.2) is stated in `docs/gm.md`'s option section, for the
  GM's design.

### 18.2 The wrapper

- **`/usr/local/sbin/gm-pg-basebackup`**, root-owned `0755` like the
  pair's wrappers; in `brick.yaml`'s `protected_files` and
  `sudo_wrappers`; the sudoers line allows it with any arguments,
  checked by the wrapper (the seventh wrapper: the stack test's
  `sudo -l` expectation follows).
- Usage: `sudo gm-pg-basebackup [options]`.
- **It refuses** (exit 2, nothing stopped, the reason named) unless:
  `GM_OPTIONS` (the container's environment, as `PG_PAIR` is read)
  names `standby_build`; the image carries one engine (no `PG_PAIR`:
  a pair node's clusters are `gm-pg-switch`'s and `gm-pg-upgrade`'s);
  the node is no GM standby (`GM_STANDBY_OF` empty: that one is
  `clone-standby`'s). The managed mode has no `player` at all.
- **Options, allow-listed** (the refusal names the list and the fixed
  directory): `-h`/`--host`, `-p`/`--port`, `-U`/`--username`,
  `-d`/`--dbname` (a connection string whose keywords are among `host`,
  `hostaddr`, `port`, `user`, `password`, `application_name`,
  `sslmode`, `connect_timeout`; any other, `passfile`, `service` and
  the TLS file paths included, refused; a URI, `postgresql://…`, is
  refused, spec D828), `-w`/`--no-password`,
  `-W`/`--password`, `-S`/`--slot`, `-C`/`--create-slot`, `--no-slot`,
  `-R`/`--write-recovery-conf`, `-X`/`--wal-method` (`stream`, `fetch`,
  `none`), `-c`/`--checkpoint` (`fast`, `spread`), `-l`/`--label`,
  `-r`/`--max-rate`, `-s`/`--status-interval`, `-k`/`--no-verify-checksums`,
  `-P`/`--progress`, `-v`/`--verbose`. **Fixed**: `-D` the node's data
  directory (`/var/lib/postgresql/<PG_MAJOR>/data`) and `-F p`.
  Everything else is refused, `-D`, `-F`, `-T`, `--waldir`, `-t`,
  `-z`, `-Z`, `--incremental` and the manifest options among them.
  Short options are given one per argument: a bundle such as `-Pv` is
  refused, while a value attached to its option (`-Xstream`) is
  accepted (spec D828).
- **In order**: every argument checked (a refusal stops nothing);
  PostgreSQL stopped through s6 and waited for, bounded (the
  sessions on it end); the data directory emptied as `postgres`;
  `pg_basebackup -D <data> -F p <options>` as `postgres`, with a clean
  environment as `gm-pg-upgrade`'s `as_postgres`, the terminal kept so
  `-W` prompts; on its success, PostgreSQL started through s6 and
  waited for, bounded (60 s), the wrapper printing whether it is in
  recovery.
- **Exit**: 0 started; 1 not done: `pg_basebackup` failed (the node is
  left down with an empty or partial data directory, and running the
  wrapper again is the way back) or the server did not start (its log
  under `/var/log/postgresql` names why); 2 refused. When the server
  runs but still refuses connections after the 60 s, the wrapper exits
  0 and says so (spec D828). A standby whose `max_*` settings are below
  its primary's does not start (master spec 8.1): exit 1 after the
  wait, the log naming the setting.
- A password given with `-W` or in `-d` is written by `-R` into
  `postgresql.auto.conf`'s `primary_conninfo`, as `pg_basebackup` does:
  the players' choice, left to them and open to judgement.
- **The primary** gets nothing from this chunk: the players make the
  replication role, its `pg_hba.conf` line and the slot with `dba` and
  the writable `/etc/postgresql`.
- **Around it, unchanged**: the healthcheck stays healthy (PostgreSQL
  was ready once); at a later start `gm-entrypoint` sees
  `standby.signal` and leaves the roles to the primary, as for a GM
  standby; `gmctl restart` restores the hand-over copy, the node as it
  was before the players built it. The copied `gm_check` is the
  primary's: the chunk confirms `check-psql` works on the built
  standby, which chunk 14's checks may read.
- **No package**: `pg_basebackup` is the engine's client, in the image
  already (`clone-standby` runs it).

### 18.3 Documentation

- `docs/player.md`: the wrapper's row beside the pair's, and a short
  paragraph: on which node it works, what it stops and empties, the
  allowed options, that the primary's side is the players'.
- `docs/gm.md`: the option's section (`#option-standby_build`, with
  where the wrapper refuses) and the wrapper's entry beside the pair's.
- `scenario-format`'s `SKILL.md`: `standby_build` beside `monitoring`
  among `postgres`' options.
