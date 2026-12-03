# v1.2 — Interfaces (capture W1)

Status: v3 (2026-12-03): chunk 3's points settled in the code recorded
in §6 (spec D783–D788; O362, O363 open). v2 (2026-12-03): chunk 1's
points settled in the code recorded
(spec D779–D782; O359–O361 open). v1 (2026-12-03), settled: capture W1
of the [build plan](build-plan.md), recorded at wave 1's preflight,
before any code (spec D774–D778). Chunks 1, 2 and 3 build to it; chunks 4, 5,
6, 7, 8, 10 and 11 read it in later waves. Captures W2 to W4 are added
here when their waves start.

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
  The pair's volume and environment are capture W3's (chunk 10).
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
- A pair's build arguments are capture W3's (chunk 10).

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
  D779). Who passes which date, and the scenario, is capture W2's.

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
"panel": {"<button id>": {"valid_when": ["checks/feeder-fixed.sh", ...],  # paths under gm/, [] when absent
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
and that every `valid_when` file exists under `gm/`. Running a
`valid_when` check (on which node, as whom) is capture W2's.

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
  it counts only seconds in which a call ended: a producer calling less
  than once a second reads short (spec D786, O363).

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
names for a job with several, are capture W2's. A periodic report's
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
