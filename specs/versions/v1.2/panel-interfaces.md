# v1.2 — Interfaces (captures W1 and W2)

Status: v6 (2026-12-03): chunk 5 as built recorded, no behaviour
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
6, 7, 8, 10 and 11 read it in later waves. Captures W3 and W4 are added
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
