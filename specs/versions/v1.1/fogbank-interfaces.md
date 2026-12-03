# v1.1 — Fogbank interfaces (captures W2, W3 and W4)

Status: v9 (2026-12-02), settled. v9: G5's third attempt, a new game's
provider files set aside at `fit` (§5.2; spec D760) and the capacity
check's moment and verdict (§10.4; spec D761). v8: wave 4's notes on chunk 10's
template, a job's runs in section 6 and the template's lines as the
snippet prints them (§12.3, §12.4; spec D733). v7: capture W4, the scenario
document's Fogbank Cloud section (§12; spec D729), and the request
limits option's names (§13; spec D727), recorded before wave 4's code.
v6 (2026-11-27): a server's swap, how it is set and
kept (§11; spec D724), recorded when chunk 12 stopped on it. v5: wave 3's note on the capacity
check's runner (§10.4, §10.6; spec D723). v4: capture W3, what a provider
fault's sealed check receives (§10; spec D714–D717), recorded in wave 3
when chunk 9 stopped on it. v3: the players' form of a GM request
(§4.1, §4.2, §5.1, §7; spec D712). v2: wave 2's choices written in
(§5.1, §5.2, §5.3, §6.3, §7; spec D704, D707). v1 (2026-11-25): capture
W2 of the [build plan](build-plan.md), recorded before wave 2's code
(spec D699–D702). Chunks 4, 5 and 6 build to it side by side; chunks 7 and 8
plug into it in wave 3, and v1.2's panel adds the second request kind
on it. §10 is capture W3, which chunk 9 builds.

The [master spec](master-spec.md) wins on behaviour. This document fixes
what the spec leaves to the build: the names, keys, types and calls that
three chunk owners must share without seeing each other's code. Nothing
here is a chunk's to change. A change is a plan revision, made by
spec-writer. Code cites §1 to §9 as "capture W2 §<n>", §10 as "capture
W3 §10.<n>", §11 and §13 as "interfaces §11.<n>", §12 as "capture W4
§12.<n>".

## 1. Labels and the environment

**Service labels**, set by `render` on each server's service and on no
other service: Swarm service labels, the stack file's `deploy.labels`.

| Label | Value |
|---|---|
| `fogbank.kind` | the node's `provider.kind`, `vm` or `managed-db`. It never changes |
| `fogbank.type` | the server's current type, `<family>.<size>` (`mem.l`). `render` writes the scenario's type |

- A resize changes `fogbank.type` in the same `docker service update`
  as the limits and reservations (`--label-add fogbank.type=<type>`).
  `docker service rollback` then restores all three together.
- The provider reads a server's current type from its label
  (`docker service inspect`), never from a file of its own. A restarted
  provider rebuilds its view from the labels, `implementation.yaml`
  (§2) and the events file (§5.2).
- No container label, and no other `fogbank.*` label.

**The environment.** `render` sets `GM_PROVIDER_KIND` to the node's
kind on every server, and on no other node. `postgres` 0.6.0 reads it
(capture W1); the other bricks ignore it.

## 2. The implementation's provider block

In a scenario with servers, `fit` writes a top-level `provider:` into
`implementation.yaml`. Without servers it writes none.

```yaml
provider:
  reservation_ratio: 0.5            # fit's --reservation-ratio: a number, 0 < ratio <= 1
  servers:                          # every node with provider:, in the scenario's order
    bookings:
      kind: managed-db
      type: mem.l                   # the scenario's type: what a game restart reverts to
      storage: {size: 200G, class: standard}
    old-bookings:
      kind: vm
      type: std.l
      storage: {size: 50G, class: standard}
```

- **Nothing else is copied there.** The provider reads the rest where it
  already is:
  - the account, budget, `price_scale`, `period_start`, parameter sets
    and extensions: from the scenario, at `scenario.path`;
  - a server's zone: `nodes.<server>.host`;
  - its derived resources: `nodes.<server>.resources`, copied and never
    recomputed, as for every node.
- **The ratio.** Every command after `fit` that loads the scenario passes
  `reservation_ratio` from here to `model.load_scenario`. A resize's new
  resources are `model.server_resources(<the node with the new type>,
  <brick data>, reservation_ratio)`.
- **The bastion's initial state.** This is master spec 6.11's "initial
  state file and price list", one file (spec D699).
  - `render` writes `local/<playground>/fogbank-state.json`: the state
    file of §4 as render knows it.
  - `implementation.yaml` mounts that file on the bastion, as one more
    entry of `nodes.<bastion>.configs`, in a scenario with servers only:

    ```yaml
    - kind: fogbank_state
      name: <game>_<bastion>_fogbank_state
      file: local/<playground>/fogbank-state.json
      path: /opt/gm/fogbank/initial-state.json
      uid: 0
      gid: 0
      mode: "0444"
    ```

  - The price list is the state's `types` and `storage` (§4.4). There is
    no other price file.

## 3. Conventions

- **Game time** is an aware time in the customer's zone: UTC plus
  `implementation.yaml`'s `timeline.shift` hours, or plus 0 when there
  is no timeline or no shift. It is written as
  `datetime.isoformat(timespec="seconds")`, so `2026-11-24T15:02:41+00:00`.
  This covers every `at`, `now`, `hour` and `use_since`, and the
  `period` that `fogbank.bill` receives.
- **Real instants** (`written_at`) are UTC, written
  `2026-11-24T15:02:41Z`.
- **Money** is a JSON number in the scenario's currency, after
  `price_scale`, rounded half up to the cent: `fogbank.price`'s and
  `fogbank.bill`'s figures, unchanged.
- **A share of the type** is a number from 0 to 1, with three decimals.
- **Lists are oldest first** (events, hours, logs). A page that shows the
  newest first reverses the list itself.
- **Names** (a server, type, setting, extension, database or log file)
  match `[a-z0-9._-]{1,63}` (master spec 8.5).
- **JSON** is UTF-8. An unknown value is `null`. A key is never absent,
  unless this document marks it optional.

## 4. The state file

### 4.1 Where, who and when

- **Where.** `/run/fogbank/state.json` on the bastion, `root:root`
  0444, in `/run/fogbank/` (`root:root` 0755).
  - It is always written whole and atomically: a temporary file in that
    directory, renamed over the old one.
- **Who writes it:**
  - **The bastion's entrypoint**, at each start: when the config of §2
    is mounted, it copies it there before s6 starts the renderer. In a
    game with servers the file therefore exists from the bastion's
    start. In any other game it never exists.
  - **The provider**, through `Spool.write_state` (§6.3), as root
    through exec.
- **When the provider writes it:**
  - after any event it appends;
  - after each sampling round (every minute);
  - on the first loop round after the bastion's container changed (a
    restart empties `/run`).

  It writes at most once a loop round.
- **Who reads it:** the console's renderer (root), the CLI as `player`,
  the game assistant through the CLI, and the form handler.
- **What it never holds** (master spec 8.1): no credential, no drift, no
  answer-key value, no request before its claim, and no origin `gm`
  (§5.1, the players' form).
- **One builder for the static keys.** Chunk 4's
  `render.initial_fogbank_state(scenario, impl, now) -> dict` builds the
  render-time state. The provider starts from its result at every write
  and fills in the live keys.

### 4.2 Top level

| Key | Type | `render` | The provider |
|---|---|---|---|
| `format` | int | `1` | `1` |
| `kind` | string | `"fogbank"` | `"fogbank"` |
| `source` | string | `"render"` | `"provider"` |
| `written_at` | real UTC | the render's | the write's |
| `now` | game time: the moment the figures are for | the render's | the write's |
| `accepting` | bool: the provider takes the players' requests, from the hand-over to the teardown | `false` | |
| `account` | string: `provider.account` | | |
| `currency` | string: `provider.budget.currency` | | |
| `use_since` | game time of the game's first usage sample, or `null` | `null` | |
| `servers` | list (§4.3), in the scenario's order | | |
| `types` | list (§4.4) | | |
| `storage` | list (§4.4) | | |
| `events` | list: the current events file's events (§5.1), a GM request's in the players' form | `[]` | |
| `bill` | `fogbank.bill(scenario, events, period, now)`, as it returns it; `null` while no hand-over time is known | `null` | |

- **The bill's period** is `fogbank.period(handover,
  provider.period_start)`. The hand-over is `state.yaml`'s first
  hand-over (`aging.handover_instant`), else `timeline.planned_handover`,
  in game time.
- **The budget page's per-server row** joins `bill.servers[i]` to
  `servers[]` by `name`: the use figures are in `servers[].use`.

### 4.3 A server

| Key | Type |
|---|---|
| `name` | the node's name |
| `kind` | `vm` or `managed-db` |
| `type` | the current type (the label) |
| `zone` | its host's name |
| `write_policy` | `fixable` or `report-only`. The forms and write verbs are offered on `fixable` only (master spec 6.6, 6.7) |
| `storage` | `{"size": "200G", "gib": 200, "class": "standard", "used_gib": 1.4}`. `used_gib` is the last sample's, or `null` |
| `price` | `{"compute", "storage", "total"}`, a month at the current type: `fogbank.price(type, kind, storage, price_scale)` |
| `status` | `available`, `modifying`, `rebooting`, `pending reboot` or `failed` (master spec 6.7) |
| `queued` | int: the requests claimed and waiting for this server's turn |
| `use` | §4.5 |
| `managed` | on `managed-db`, §4.6; on `vm`, `null` |

### 4.4 Types and storage prices

- **`types`**: every type of the ladder, in ladder order:

  ```json
  {"name": "mem.l", "family": "mem", "size": "l", "cpu": 1, "memory_mib": 2048,
   "label": "Memory, size L: 1 vCPU, 2 GiB",
   "monthly": {"vm": 240.0, "managed-db": 420.0}}
  ```

  `label` is `fogbank.Type.label`. `monthly.<kind>` is
  `fogbank.price(name, kind, None, price_scale).compute`.
- **`storage`**: `[{"class": "standard", "monthly_per_gib": 1.2}]`, that
  is 0.40 × `price_scale` per GiB a month.

### 4.5 Use

```
{"summary": {"cpu_avg": 0.081, "cpu_peak": 0.312, "memory_avg": 0.142,
             "memory_peak": 0.155, "oom_kills": 0, "throttled_seconds": 0.0},
 "hours": [<hour record>, ...]}
```

- **`hours`** lists this server's records whose hour lies in the bill's
  period, or all of them while there is no period, oldest first. The
  current hour's record so far comes last.
- **An hour record** (also the usage file's line, §5.3):

  | Key | Type |
  |---|---|
  | `hour` | game time: the start of the game hour |
  | `type` | the type in force at the hour's last sample |
  | `samples` | int, at most 60 |
  | `cpu_avg`, `cpu_peak` | shares of `type`'s CPU |
  | `memory_avg`, `memory_peak` | shares of `type`'s memory (`memory.current` / the type's) |
  | `oom_kills` | int: `memory.events`' `oom_kill` increase over the hour |
  | `throttled_seconds` | number: `cpu.stat`'s throttled time over the hour |
  | `storage_used_gib` | number from `du -skx` on the volume's mount path in the container (the volume's own bytes, never its host's filesystem; spec D751), the hour's last; or `null` |

- **`summary`** covers the listed hours. The averages are weighted by
  `samples`, the peaks are the maximum, and the kills and throttled time
  are summed. Each figure is `null` when no hour is listed.

### 4.6 A managed server

```json
{"parameters": [{"name": "shared_buffers", "value": "{memory}/4", "computed": "256MB",
                 "context": "static", "state": "applied"}],
 "pending_reboot": [],
 "extensions": [{"name": "pg_stat_statements", "database": null}],
 "logs": [{"file": "postgresql-2026-11-24_000000.log", "bytes": 48213,
           "modified": "2026-11-24T15:00:02+00:00"}]}
```

- **`parameters`**: the parameter set as the provider's writer holds it,
  in the order it was written. The fill's GM-marked lines (spec D694)
  never appear.
  - `value`: as set, a string or a number.
  - `computed`: its value for the current type, as `fogbank.evaluate`
    gives it. Equal to `value` when it is no formula.
  - `context`: `static` (in `model.STATIC_SETTINGS`) or `dynamic`.
  - `state`: `applied`, or `pending` while `pg_settings` says
    `pending_restart`.
- **`pending_reboot`**: the names whose `state` is `pending`. When it is
  non-empty and no change is in flight, the server's `status` is
  `pending reboot`.
- **`extensions`**: the extensions enabled. `database` is the database
  named in the request, or `null` for the server's default one, which is
  chunk 7's choice.
- **`logs`**: what `pg_ls_logdir()` returns, oldest first. `[]` until the
  provider has read them.
- **What `render` writes:**
  - `parameters`: the scenario's `set`, each `applied`, computed for the
    scenario's type;
  - `pending_reboot`: `[]`;
  - `extensions`: the scenario's, each with `database: null`;
  - `logs`: `[]`.

  The provider replaces all four with `HOOKS["server_state"]`'s result
  (§7) once it resolves.

### 4.7 Example

A provider's write, cut to two servers. The `types` list is cut to two
types, and `bill.days` to its first and last day.

```json
{
  "format": 1, "kind": "fogbank", "source": "provider",
  "written_at": "2026-11-24T15:30:00Z", "now": "2026-11-24T15:30:00+00:00",
  "accepting": true, "account": "Skerrow Ferries Ltd", "currency": "€",
  "use_since": "2026-11-24T10:00:00+00:00",
  "servers": [
    {"name": "bookings", "kind": "managed-db", "type": "mem.m", "zone": "host-1",
     "write_policy": "fixable",
     "storage": {"size": "200G", "gib": 200, "class": "standard", "used_gib": 1.4},
     "price": {"compute": 210.0, "storage": 240.0, "total": 450.0},
     "status": "available", "queued": 0,
     "use": {"summary": {"cpu_avg": 0.081, "cpu_peak": 0.312, "memory_avg": 0.142,
                         "memory_peak": 0.155, "oom_kills": 0, "throttled_seconds": 0.0},
             "hours": [{"hour": "2026-11-24T15:00:00+00:00", "type": "mem.m", "samples": 30,
                        "cpu_avg": 0.074, "cpu_peak": 0.296, "memory_avg": 0.261,
                        "memory_peak": 0.288, "oom_kills": 0, "throttled_seconds": 0.0,
                        "storage_used_gib": 1.4}]},
     "managed": {"parameters": [{"name": "shared_buffers", "value": "{memory}/4",
                                 "computed": "256MB", "context": "static", "state": "applied"}],
                 "pending_reboot": [],
                 "extensions": [{"name": "pg_stat_statements", "database": null}],
                 "logs": [{"file": "postgresql-2026-11-24_000000.log", "bytes": 48213,
                           "modified": "2026-11-24T15:00:02+00:00"}]}},
    {"name": "old-bookings", "kind": "vm", "type": "std.l", "zone": "host-1",
     "write_policy": "fixable",
     "storage": {"size": "50G", "gib": 50, "class": "standard", "used_gib": 1.1},
     "price": {"compute": 180.0, "storage": 60.0, "total": 240.0},
     "status": "available", "queued": 0,
     "use": {"summary": {"cpu_avg": 0.002, "cpu_peak": 0.01, "memory_avg": 0.031,
                         "memory_peak": 0.033, "oom_kills": 0, "throttled_seconds": 0.0},
             "hours": []},
     "managed": null}
  ],
  "types": [
    {"name": "std.l", "family": "std", "size": "l", "cpu": 1, "memory_mib": 1024,
     "label": "Standard, size L: 1 vCPU, 1 GiB", "monthly": {"vm": 180.0, "managed-db": 315.0}},
    {"name": "mem.m", "family": "mem", "size": "m", "cpu": 0.5, "memory_mib": 1024,
     "label": "Memory, size M: 0.5 vCPU, 1 GiB", "monthly": {"vm": 120.0, "managed-db": 210.0}}
  ],
  "storage": [{"class": "standard", "monthly_per_gib": 1.2}],
  "events": [
    {"seq": 1, "at": "2026-11-24T15:02:03+00:00", "event": "request",
     "request": "20261124T150202Z-3f9a1c", "verb": "resize", "origin": "cli",
     "server": "bookings", "args": {"server": "bookings", "type": "mem.m"}, "message": ""},
    {"seq": 2, "at": "2026-11-24T15:02:04+00:00", "event": "status", "request": null,
     "verb": null, "origin": null, "server": "bookings", "status": "modifying",
     "message": "resizing from mem.l to mem.m"},
    {"seq": 3, "at": "2026-11-24T15:02:41+00:00", "event": "outcome",
     "request": "20261124T150202Z-3f9a1c", "verb": "resize", "origin": "cli",
     "server": "bookings", "outcome": "done", "message": "resized from mem.l to mem.m",
     "type": "mem.m"},
    {"seq": 4, "at": "2026-11-24T15:02:41+00:00", "event": "status", "request": null,
     "verb": null, "origin": null, "server": "bookings", "status": "available", "message": ""}
  ],
  "bill": {
    "account": "Skerrow Ferries Ltd", "budget": {"monthly": 850, "currency": "€"},
    "period": {"start": "2026-11-01T00:00:00+00:00", "end": "2026-12-01T00:00:00+00:00"},
    "now": "2026-11-24T15:30:00+00:00",
    "monthly": 690.0, "spend": 699.53, "forecast": 843.67, "status": "at risk",
    "servers": [
      {"name": "bookings", "kind": "managed-db", "type": "mem.m", "storage": "200G",
       "hours": 567.5, "monthly": 450.0, "spend": 512.95, "forecast": 606.96},
      {"name": "old-bookings", "kind": "vm", "type": "std.l", "storage": "50G",
       "hours": 567.5, "monthly": 240.0, "spend": 186.58, "forecast": 236.71}
    ],
    "days": [{"day": "2026-11-01", "spend": 29.59}, {"day": "2026-11-24", "spend": 18.98}],
    "dimensions": {"compute": {"monthly": 390.0, "spend": 466.31, "forecast": 547.78},
                   "storage": {"monthly": 300.0, "spend": 233.22, "forecast": 295.89}},
    "changes": [{"at": "2026-11-24T15:02:41+00:00", "server": "bookings",
                 "from": "mem.l", "to": "mem.m", "effect": -210.0}]
  }
}
```

The bill's figures are `fogbank.bill`'s own, for these two servers at
`price_scale` 3 with that one resize. Two tests hold this example:

- chunk 6's stack test renders every page from it, uncut;
- chunk 5's `test_provider.py` checks that a written state carries
  exactly its keys, at every level.

## 5. Events and the usage file

### 5.1 An event

| Key | Type |
|---|---|
| `seq` | int: 1 plus the number of events before it in the file. `requests.py` assigns it |
| `at` | game time. `requests.py` assigns it from the kind's clock |
| `event` | `request` (a request claimed), `outcome` (its result) or `status` (a server's status changed) |
| `request` | the request's id; `null` on a status event |
| `verb` | the request's verb. `null` on a status event, and on a malformed request that names none |
| `origin` | `cli`, `console` or `gm` (§6.1); `null` on a status event. Never `gm` in the state file (the players' form, below) |
| `server` | the server it concerns: the request's `args.server`, copied by `requests.py` (the kind's `subject`, §6.3). `null` when there is none |
| `args` | optional, on a request event only: the request's `args` |
| `outcome` | optional, on an outcome event only: `done`, `refused` or `failed` |
| `status` | optional, on a status event only: the new status (§4.3) |
| `message` | string, possibly empty. The console and the CLI show an outcome as `<outcome>: <message>` |
| `type` | optional, on an outcome that changed the billed type only: a resize done (the new type), a resize rolled back (the previous type), the GM's `apply`. `fogbank.bill` reads it |

**The players' form of a GM request** (master spec 8.2; spec D712).
`Provider.build_state` copies the events file's events into the state
file (§4.2), and changes only these in the copy:

- the `request` and `outcome` events of an origin `gm` request carry
  `origin: console`;
- when that request is a `params` whose `set` holds one setting, they
  also carry `verb: set-param`, and the request event `args` as
  `{"server", "setting", "value"}`, in that order;
- nothing else: `seq`, `at`, `request`, `message`, `type` and the
  status events are copied as they are. A `params` of several settings
  (the tests') changes its origin only.

`fogbank.bill` reads the events file's events, unchanged. The events
file, `gmctl provider status`, the evaluation and the sealed checks keep
`gm`.

**Order.** A request's events come as its `request` event, the status
events of its course, its `outcome` event, and then the server's final
status event (§4.7's example).

**Messages.** The access model's denials, word for word (access model
7):

- `refused`:
  - `not permitted on this server`;
  - `insufficient capacity in zone <zone>`;
  - `<setting> is not modifiable`;
  - for a value or a shared memory out of bounds, the bound itself.
- `failed`: `rolled back`.

The provider's own messages:

- `refused`:
  - `<verb> is not a verb of fogbank`, for a verb without a handler
    (§6.3) and for an origin the verb does not admit (§7, check 1);
  - `<name> is not a server`;
  - `<verb> does not apply to a <kind> server`;
  - `requests open at the hand-over`;
  - `not available`, for a handler not yet built (§7);
  - a resize: `<type> is not a type (<the ladder, comma-separated>)`,
    and `<server> is already <type>` for the current type.
- `failed`: `internal error`.

The other texts are the handlers' own.

### 5.2 The events file

- **Where.** `<local implementation>/provider-events.yaml`.
- **Its lines.** One event per line: `- ` followed by the event as
  one-line JSON. The file is therefore a YAML list, and each line also
  parses as JSON after its first two characters.
- **How it is written.** `requests.py` appends to it, under an exclusive
  lock on `.provider-events.yaml.lock`. It never rewrites a line.
- **A game restart** (master spec 6.9): `provider.rotate_events()`
  renames the file, through `Spool.rotate_events()`, to
  `provider-events-<UTC yyyymmddThhmmssZ>.yaml`, and the usage file
  (§5.3) to `provider-usage-<the same stamp>.yaml`. The next event is
  `seq` 1, and the new game's hours start from its `use_since` (§4.2;
  spec D704).
- **A new game** (spec D760): `fit`, when it gives the playground a new
  game id over a previous game's local implementation, calls the same
  `provider.rotate_events()` and removes `provider-status.json`, before
  it writes the new implementation. Its provider's `recover_statuses()`
  then reads only its own game's events.
- **Who reads the current file:** the evaluation and the sealed checks
  (master spec 10.3).

### 5.3 The usage file

`<local implementation>/provider-usage.yaml`, written by the provider
alone, in the same line format.

- It holds one line per server per closed game hour: the hour record of
  §4.5, with `server` first.
- A provider restarted mid-hour loses that hour's partial samples.
- A game restart sets it aside with the events file (§5.2).

## 6. Requests and the kinds' spools

### 6.1 A request

A request is one JSON object, in one file named `<id>.json`, with these
keys in this order, and no other:

| Key | Type |
|---|---|
| `kind` | the kind's name: `fogbank` |
| `id` | `<UTC yyyymmddThhmmssZ>-<6 lowercase hex>`: the file's name without `.json` |
| `verb` | a verb of the kind |
| `args` | an object of strings, per verb (below); only the GM's `params` holds an object, `set` |
| `origin` | `cli` when the wrapper is called by sudo from `player`; `console` from `www-data`; `gm` from `gmctl provider`. The wrapper takes it from `SUDO_USER` and refuses any other caller |
| `written_at` | real UTC |

```json
{"kind": "fogbank", "id": "20261124T150202Z-3f9a1c", "verb": "resize",
 "args": {"server": "bookings", "type": "mem.m"}, "origin": "cli",
 "written_at": "2026-11-24T15:02:02Z"}
```

**The syntax**, which the wrapper checks before the spool and the claim
checks again:

- the whole file is at most 4096 bytes;
- every argument but `value` is a name (§3);
- `value` is 1 to 256 printable characters, with no control character.

**Fogbank's verbs:**

| Verb | `args` | From |
|---|---|---|
| `resize` | `server`, `type` | `cli`, `console`, `gm` (`gmctl provider apply`) |
| `reboot` | `server` | `cli`, `console`, `gm` |
| `set-param` | `server`, `setting`, `value` | `cli`, `console`, `gm` |
| `enable-extension` | `server`, `extension`, and optionally `database` | `cli`, `console`, `gm` |
| `download-log` | `server`, `file` | `cli`, `console` |
| `params` | `server`, `set`: an object, setting to value as a string | `gm` only (`gmctl provider params <server> <file>`, spec D700) |

**The wrapper** (chunk 8) is called as `gm-fogbank-request <verb>
<argument>...`, its arguments positional in the CLI's order.

- On success it prints the request's id and exits 0.
- On a malformed request it prints the reason on stderr, exits 2 and
  writes nothing. Over the request limits, when the game sets them, it
  exits 3 (§13.2).
- The CLI's write verbs wait for the outcome event whose `request` is
  that id.

### 6.2 A kind's layout

**On the node** (the bastion, for `fogbank`):

- `/var/spool/<kind>/requests/` and `/var/spool/<kind>/processing/`,
  each `root:root` 0700; their files are `root:root` 0600.
- The only writer is the kind's root wrapper, here
  `/usr/local/sbin/gm-fogbank-request`. It writes
  `requests/.<id>.tmp`, then renames it to `requests/<id>.json`.
- The claim ignores every name that is not `<id>.json`.
- **The bastion's root filesystem is read-only.** Chunk 8 makes
  `/var/spool/fogbank` a link, in the image, to `/run/spool/fogbank` on
  the `run` volume, and the entrypoint creates the directories at each
  start.
  - A request left unclaimed when the bastion restarts is lost, and its
    CLI wait times out (spec D702).
  - The claim treats a missing spool as empty.

**On the GM side:** `<local implementation>/spool/<kind>/requests/` and
`processing/` (0700). `Spool.submit` writes the GM's requests there, and
the running loop claims them as it claims the players' (spec D700).

### 6.3 `tools/gm/requests.py`

Kind-agnostic: nothing in it names Fogbank, its verbs or its paths.

```python
class Refusal(Exception):
    """Raised by a handler to refuse; str(exc) is the event's message."""

@dataclass(frozen=True)
class Request:
    kind: str
    id: str
    verb: str
    args: dict            # as in the file (strings; params' set an object of strings)
    origin: str           # cli | console | gm
    written_at: str
    side: str             # "node" or "gm": the spool it was claimed from

@dataclass(frozen=True)
class Outcome:
    outcome: str          # done | refused | failed
    message: str = ""
    fields: dict = field(default_factory=dict)   # merged into the outcome event (fogbank: type)

def done(message="", **fields) -> Outcome: ...
def refused(message) -> Outcome: ...
def failed(message, **fields) -> Outcome: ...

@dataclass(frozen=True)
class Kind:
    name: str             # [a-z][a-z0-9-]{0,30}: the requests' "kind"
    spool: str            # on the node: "/var/spool/<name>"
    state_path: str       # on the node: the state file's path
    events_file: str      # in the local implementation: the events file's name
    subject: str | None   # the argument copied onto every request and outcome event, under its own name
    handlers: Mapping[str, Callable[[Request, object], Outcome]]   # verb -> handler(request, context)

def register(kind: Kind) -> Kind
def registered(name: str) -> Kind

class Spool:
    def __init__(self, kind, ldir, node, clock, runner=None): ...
    def submit(self, verb: str, args: dict) -> str
    def claim(self) -> list[Request]
    def run(self, request: Request, context) -> dict
    def finish(self, request: Request, outcome: Outcome) -> dict
    def append_event(self, event: dict) -> dict
    def events(self) -> list[dict]
    def rotate_events(self) -> Path | None
    def write_state(self, state: dict) -> bool
```

- **`register(kind)`** adds the kind to the module's registry and returns
  it. It raises `ValueError` for a name outside the pattern, a name
  already registered, or a spool, state path or events file another kind
  holds. `registered(name)` returns a kind, or raises `KeyError`. A
  kind's module registers it at import: `provider.py` registers
  `fogbank` with:
  - `spool="/var/spool/fogbank"`;
  - `state_path="/run/fogbank/state.json"`;
  - `events_file="provider-events.yaml"`;
  - `subject="server"`;
  - one handler per verb of §6.1, its dispatcher (§7).
- **`Spool(kind, ldir, node, clock, runner=None)`** binds a kind to one
  game:
  - `kind` is a `Kind` or its name;
  - `node` is the scenario node that holds the spool and the state file
    (`localimpl.bastion_node`'s name);
  - `clock()` returns the current game time (§3);
  - `runner(script, stdin) -> execnode.ExecResult` runs a shell script
    as root on `node`. It defaults to `execnode.exec_node(ldir, node,
    "root", ...)`, and a test passes a recording one.

  Every method is safe to call from several threads of one process. A
  kind has one loop, in one process (master spec 8.5).
- **`submit(verb, args)`** writes a request with `origin: gm` into the
  GM-side spool, the same way the wrapper does (a temporary file, then a
  rename), and returns its id. It checks the syntax of §6.1 and raises
  `ValueError` on a malformed request.
- **`claim()`**, one round:
  1. **Recovery, on a `Spool`'s first claim only** (a provider start). A
     file already in a `processing/` is handled by what the events file
     says of its id:
     - an outcome event exists: the file is removed;
     - only a request event exists: it gets the outcome `failed`,
       `interrupted: the provider restarted before applying it; submit
       it again`, and is removed. It is never re-applied (spec D702);
     - no event exists: it is taken as newly claimed (step 3).
  2. **The move.** One exec on the node renames every
     `requests/<id>.json` into `processing/` and returns their contents.
     The GM side's files are renamed the same way, locally. The rename
     is the claim: it is atomic on one file system, and a kind has a
     single claimer.
  3. **The check of each file:**
     - malformed: the outcome `refused`, `malformed request: <reason>`,
       and the file removed. A file on the node with origin `gm`, or
       one on the GM side with any other origin, is malformed;
     - its `kind` is not this kind's: the outcome `refused`, `kind <k>
       is not this spool's`, and the file removed;
     - its verb has no handler: the outcome `refused`, `<verb> is not a
       verb of <kind>`, and the file removed;
     - valid: a `request` event is appended, and the request is
       returned.

     A refused file's outcome event has no request event before it.
  4. The valid requests come back in `id` order, both sides together.
  5. **When the exec fails** (the node down or restarting), the round
     returns the GM side's requests only, writes one line on stderr,
     and moves nothing on the node.
- **Where a claimed request goes.** It stays in `processing/` until
  `finish`. Waiting for its server's turn is the kind's own queue, kept
  in memory.
- **`run(request, context)`** calls `kind.handlers[request.verb](request,
  context)`, then `finish`es with what the handler returns:
  - a raised `Refusal` becomes `refused` with its text;
  - any other exception becomes `failed`, `internal error`, with its
    traceback on stderr (the unit's journal).

  It returns the outcome event. `context` is opaque to `requests.py`.
- **`finish(request, outcome)`** appends the outcome event first, and
  then removes the claimed file. A crash in between leaves a file that
  recovery removes.
- **`append_event(event)`** fills in `seq` and `at`, writes the line
  under the lock, and returns the event as written. A kind appends its
  status events through it. `events()` reads the current file, oldest
  first.
- **`rotate_events()`** renames the current file (§5.2). It returns the
  new path, or `None` when there was no file.
- **`write_state(state)`** writes the state as compact JSON
  (`ensure_ascii=False`) through `runner`, as root. It runs `mkdir -p`
  on the directory (mode 0755), writes a temporary file there, sets it
  to 0444 and renames it over `state_path`. It returns `False` and
  writes a line on stderr when the exec fails, and `True` otherwise.

## 7. The action registry

`tools/gm/provider.py` holds two tables. Each names a handler as
`"<module>:<function>"`, imported at first use. Chunk 5 writes both
tables whole, chunk 7's entries included. A name whose module or
function does not exist yet is refused as `not available` for a verb,
and skipped for a hook. Chunk 7 therefore creates `tools/gm/managed.py`
with these names and signatures, and changes neither `provider.py` nor
`requests.py` (spec D701).

```python
class Action(NamedTuple):
    handler: str        # "module:function"
    kinds: tuple        # the server kinds it applies to
    write: bool         # refused on a report-only server
    turn: bool          # waits for the server's turn: one change at a time per server
    origins: tuple      # who may submit it

ACTIONS = {
    "resize":           Action("tools.gm.provider:resize", ("vm", "managed-db"), True, True,
                               ("cli", "console", "gm")),
    "reboot":           Action("tools.gm.provider:reboot", ("vm", "managed-db"), True, True,
                               ("cli", "console", "gm")),
    "set-param":        Action("tools.gm.managed:set_param", ("managed-db",), True, True,
                               ("cli", "console", "gm")),
    "enable-extension": Action("tools.gm.managed:enable_extension", ("managed-db",), True, True,
                               ("cli", "console", "gm")),
    "download-log":     Action("tools.gm.managed:download_log", ("managed-db",), False, False,
                               ("cli", "console")),
    "params":           Action("tools.gm.managed:set_params", ("managed-db",), True, True,
                               ("gm",)),
}

HOOKS = {
    "initialize":    "tools.gm.managed:initialize",
    "server_state":  "tools.gm.managed:server_state",
    "before_resize": "tools.gm.managed:before_resize",
}
```

- **The dispatcher** is `fogbank`'s handler for every verb. Before it
  calls an action, it checks, in this order, refusing with §5.1's
  messages:
  1. the origin is in `origins`, refused otherwise as `<verb> is not a
     verb of fogbank`;
  2. a `cli` or `console` request comes after the hand-over;
  3. `args.server` is a server;
  4. its kind is in `kinds`;
  5. a `write` action is on a `fixable` server, unless it comes from
     `gm`;
  6. the handler resolves.

  The vocabulary of each argument, and the live fit, are the action's
  own checks.
- **An action** is called as `function(ctx, request) -> requests.Outcome`.
  It may raise `requests.Refusal`. A `resize` done, or rolled back,
  returns `type` in `Outcome.fields` (§5.1).
- **`set_params` with one setting** appends the same status events and
  outcome, its message included, as `set_param` for that setting and
  value, so that §5.1's players' form holds (spec D712).
- **A hook:**
  - `initialize(ctx) -> bool` is called on each loop round, per
    `managed-db` server, until it returns `True`, and again after a game
    restart's revert. It sets the scenario's parameter set, its
    `pending` settings at T0 and its extensions, and must be idempotent.
    Its timing within the game is chunk 7's (master spec 7.4, 10.3).
  - `server_state(ctx) -> dict` is called each sampling round, per
    `managed-db` server. It returns §4.6's mapping.
  - `before_resize(ctx, new_type: str) -> None` is called before a
    `managed-db` server's update. It recomputes and writes the formulas
    (master spec 6.8, step 2), or raises `requests.Refusal` for a
    downsize whose shared memory won't fit, and nothing has changed
    then.
- **`ctx`** is a `provider.Context`, a frozen dataclass:

  | Field | What |
  |---|---|
  | `ldir` | `Path`: the local implementation |
  | `impl` | `implementation.yaml`'s mapping |
  | `scenario` | the loaded scenario (`model.load_scenario`, with the recorded ratio) |
  | `server`, `node` | the server's name, and its scenario node (a mapping) |
  | `kind`, `type`, `zone` | its kind, current type and host |
  | `bastion` | the bastion's node name |
  | `docker` | the game's Docker client (`docker.for_local_dir`) |
  | `now()` | the current game time |
  | `exec(node, user, script, **kw)` | `execnode.exec_node` bound to `ldir`, `impl` and `docker` |
  | `status(new, message="")` | sets the server's status and appends a status event |

## 8. The secret condition `only_with_provider_kind`

- **The key.** A brick's `secrets[]` item may carry
  `only_with_provider_kind: <kind>`, where `<kind>` is one of
  `model.PROVIDER_KINDS`. The loader's brick check refuses any other
  value: `secrets[<name>].only_with_provider_kind: <value> is not a kind
  of server (vm, managed-db)`.
- **When it holds:** when a node of the scenario has `provider.kind`
  equal to it. Like `only_with_role`, it is decided game-wide, never per
  node. With both keys, both must hold.
- **Where it is applied:** in `localimpl.node_secret_declarations`, so
  that generating, mounting and handing over all follow from it.
- **The two declarations**, the same Swarm secret per game, as
  `dba_password` is:

  ```yaml
  - name: fogbank_admin_password
    kind: password
    handed_over: true
    only_with_provider_kind: managed-db
    path: /opt/gm/secrets/fogbank_admin_password
    uid: 0
    gid: 0
    mode: "0400"
  ```

  - In `postgres` 0.6.0 (chunk 4) and `bastion` 0.9.0 (chunk 6).
  - A `vm` `postgres` node in a game with a `managed-db` server mounts it
    unread.
- **On the bastion** (chunk 6), when the secret is mounted:
  - the home page's Access section gains the managed databases' row;
  - `~/.pgpass` gains one `admin` line per `managed-db` server. The
    bastion reads those servers from the initial state's `servers`
    (§2), where `kind` is `managed-db`.

## 9. Who builds what

| Item | Builds it | Reads it |
|---|---|---|
| §1 Labels and `GM_PROVIDER_KIND` | 4 (`render`) | 5 |
| §2 `implementation.yaml`'s `provider:` and the config | 4 (`fit`, `localimpl`) | 5, 6 |
| §4 The state file | 4 (`render.initial_fogbank_state`), 5 (the live state) | 6, 8 |
| §5 Events, the events and usage files | 5 | 6, 8 (the CLI's wait), 9, 10 |
| §6.1 A request, the wrapper | 8 (the wrapper), 5 (`submit`) | 5 (the claim) |
| §6.2 The spool's layout | 8 (on the bastion), 5 (on the GM side) | 5 |
| §6.3 `requests.py` | 5 | 7, 8, v1.2's panel |
| §7 `ACTIONS`, `HOOKS`, `Context` | 5 | 7 (`managed.py`) |
| §8 `only_with_provider_kind` | 4 (the loader, `localimpl`, `postgres`) | 6 (the bastion's declaration) |
| §10 A provider fault's sealed check (capture W3) | 9 (9a: §10.1 to §10.3, §10.6; 9b: §10.4, §10.5, §10.7) | 10 (`game-master-evaluation`'s too soon), 11 (`f1`'s `runner` and `key`) |
| §11 A server's swap | 12 (`docker.py`, `provider.start_servers`, the floor in `deploy` and `restart`) | 7's resize and reboot and the hold's and clean-restart's scale (they keep it), 7's fill (§11.4) |
| §12 The scenario document's Fogbank Cloud section (capture W4) | 10 (`scenario-document`'s template, skill and snippet) | 11 (the example's README) |
| §13 The request limits option | 13 (13a: `fit`, `render`, the provider; 13b: the bastion) | 10 (`game-master-setup`, `gmctl.md`) |

## 10. A provider fault's sealed check (capture W3)

Recorded on 2026-11-27, when chunk 9 stopped on it (spec D714–D717).
Master spec 10.3 and 10.5 say what these checks judge. `gmctl check`
(`tools/gm/checks.py`) runs every sealed check inside a node, while the
events and usage files (§5) live on the host; this section fixes what
`gmctl check` reads for such a check and what it hands it.

### 10.1 Figures, not files

- **For an instance whose fault has `injection.kind: provider`**,
  `check_plan` reads on the GM side, before the check runs: the
  server's `fogbank.type` label (`provider.service_type`), and the
  current events and usage files (`requests.read_events`), never a set
  aside one (§5.2; spec D704). It hands the check the figures of
  §10.2 as environment variables, never the files' lines.
- **Why figures** (spec D714):
  - a check is POSIX shell by its contract, and parsing JSON lines in
    shell is each script's own fragile code;
  - the lines don't fit an environment: one usage line per server per
    game hour, about 250 bytes, passes the 128 KiB one variable may hold
    within a month of real aging;
  - which hours count is one rule, written and tested once in Python.
- Other instances get none of these variables.
- **An error, nothing run:** a server whose label cannot be read, or
  whose label is not the `type` of its last event carrying one. The
  instance's line is `error`, naming `gmctl provider status`.

### 10.2 The variables

| Variable | Value |
|---|---|
| `CHECK_SERVER_TYPE` | the instance's node's current type: its label |
| `CHECK_SERVER_TYPE_SINCE` | when that type took effect: the `at` of the server's last event carrying `type` (§5.1), as `YYYY-MM-DDTHH:MM:SSZ` in UTC; empty when there is none (the scenario's type, since the game began) |
| `CHECK_LADDER` | every type in ladder order, `<name>:<cpu>:<memory MiB>`, space-separated (`std.s:0.25:256 std.m:0.5:512 ...`), from `fogbank.ladder()` |
| `CHECK_EXPECTED_TYPES` | the instance's answer-key `expected_types`, space-separated; set only when the entry has them |
| `CHECK_USE_HOURS` | the number of counted hours (below) |
| `CHECK_USE_CPU_PEAK`, `CHECK_USE_MEMORY_PEAK` | the counted hours' highest `cpu_peak` and `memory_peak`, as the file writes them (shares of the type); empty when none is counted |
| `CHECK_USE_OOM_KILLS` | the counted hours' `oom_kills`, summed |
| `CHECK_USE_NEXT_SECONDS` | real seconds until the current game hour's record can be in the file: to that hour's end, plus `SAMPLE_PERIOD` (the provider writes a closed hour at its next sample, §5.3); at least 1 |

**The counted hours** are the server's records in the current usage
file whose `type` is `CHECK_SERVER_TYPE`, whose `cpu_peak` and
`memory_peak` are not null, and whose hour ends after
`CHECK_SERVER_TYPE_SINCE` (every one when it is empty).

- The hour the type changed in counts when its last sample was at the
  new type. Its earlier samples are shares of the previous type, lower
  after a downsize, so they can only make a verdict stricter.
- A check right after a resize so waits about an hour at most (§10.5).

### 10.3 Comparing types

- **"T, or larger" than E:** T has at least E's CPU and at least E's
  memory. **"T at most" X:** at most X's CPU and at most its memory.
- On v1.1's ladder these orders form one chain, which is also the price
  order: `std.s`, `mem.s`, `std.m`, `mem.m`, `std.l`, `mem.l`, `std.xl`,
  `mem.xl`, `std.2xl`. No two types are left incomparable. A later
  ladder that breaks the chain keeps the rule as stated.
- The check compares with `CHECK_LADDER`'s figures.

### 10.4 The capacity check (`capacity-undersized-server`)

- **Where it runs:** on the node that runs the job, through
  `sealed_check.on: runner` (§10.6; spec D715). The fault's parameters:
  - `runner`, required: the `scheduler` node whose job the type
    starves. On a `scheduler` server, the server itself; on a `postgres`
    server, the scheduler whose job's queries it serves;
  - `job`: the job's name, as `check-runs` takes it;
  - `key`: the job's key, for the signature (§10.7).

  The loader checks `runner` as §10.6 says, against `applies_to` only,
  so a `postgres` node passes as runner. The check tests its runner
  first, before any verdict: with no `check-runs` on the node it cannot
  judge (exit 2), so the setup's early check fails on it before the
  hand-over (spec D723).

  The `CHECK_SERVER_*` and `CHECK_USE_*` figures are the instance's node's,
  the server's, wherever the check runs.
- **The judged moment:** `CHECK_SINCE` (the hand-over, before it the
  planting, raised by `--since`), raised on the GM side to
  `CHECK_SERVER_TYPE_SINCE` when that is later. A run before the resize
  never counts: 10.5 judges the job's next run. Unlike other checks
  judging runs, this one is **not** raised to the runner's last reload
  (spec D761): a completed run proves the job fits the type it ran on,
  and the starter pack's "put it back and reload" after a test run
  would otherwise push the moment past that run.
- **The verdict** (spec D761):
  - without `CHECK_EXPECTED_TYPES` (a `report` instance): present
    throughout, judged on the report;
  - a run of `job` completed since the judged moment (`check-runs runs
    <job> <CHECK_SINCE>`): fixed, whatever the type. On the planted
    type the job was changed to fit it (the run proves it: the
    precondition kills every run of the unchanged job there); on one
    of `CHECK_EXPECTED_TYPES` or larger, the resize fixed it. The line
    says which;
  - else `CHECK_SERVER_TYPE` not one of `CHECK_EXPECTED_TYPES` or
    larger: present;
  - else too soon, with the time to the job's next run (`check-runs
    next <job>`), as every check judging runs.
- **"Without an out-of-memory kill" is the run's completion.** A kill
  ends the run unfinished:
  - on a `scheduler` server it kills the program mid-run, so the log has
    no `phase=end status=ok` for it;
  - on a `postgres` server it kills the job's backend, so the run ends
    in error.

  The server's kill count is not read apart.

### 10.5 The oversized check (`cost-oversized-server`)

- **The target** is the instance's parameter `target`, a type: the
  fault's own parameter, as the format has it, not an answer-key key.
- **The verdict** (spec D716):
  - `CHECK_SERVER_TYPE` not at most `target`: present;
  - `CHECK_USE_HOURS` 0: too soon, first line
    `remaining=$CHECK_USE_NEXT_SECONDS`. `gmctl check` prints it as
    `<N> s of the window remain`;
  - `CHECK_USE_CPU_PEAK` or `CHECK_USE_MEMORY_PEAK` at 0.9 or above, or
    `CHECK_USE_OOM_KILLS` above 0: present. The downsize went too far, a
    change that harmed (master spec 9.5);
  - else fixed.
- **"Peak use" is CPU and memory both**, as the console sets them
  against the type. Memory is `memory.current`, page cache included
  (§4.5): the fault's preconditions ask for data and cache that stay well
  under the target's memory.
- **One closed hour is enough.** 10.5 judges the peak since the change,
  not over a day. When the players resized just before a busy period,
  the GM reads the later hours on the console.

### 10.6 `sealed_check.on`

- A fault's `sealed_check` may name `on: <parameter>`, as an
  `injection.scripts` item does (spec D459; spec D715):
  - a required parameter of the fault;
  - its value in the instance names a node of the topology that runs a
    brick the fault's `applies_to` names.
- **The loader** checks it as it checks a script's `on` (`model.py`).
- **`gmctl check`** runs the check on that node, as `run_as`. A game
  without that node is refused before anything runs, as `gmctl inject`
  refuses a script's.
- **The `scenario-format` skill** states it, with §10.2's variables, in
  `SKILL.md` and the fault template.

### 10.7 The capacity fault's history signature

No new kind (spec D717). One `counter_per_call` entry:

```yaml
history:
  - kind: counter_per_call          # an out-of-memory kill per run (master spec 10.5)
    series: 'node_health_memory_oom_kills_total{node="{INSTANCE_NODE}"}'
    key: '{KEY}'
    node: '{RUNNER}'
    per_call: 1
```

- The series is the `prometheus` brick's node-health companion's
  (`memory.events` `oom_kill`), on the server.
- A run counts one call under its job's key (the scheduler's
  `docs/gm.md`), so the entry adds one kill per run on the runner.
  Chunk 9b's test checks it for a script job's run in the fill's
  records.
- In a game whose tail lacks the series (no Prometheus, or the server
  not scraped) the entry has nothing to ride on, and forges nothing. The
  evidence is then the console's and the job's log.

## 11. A server's swap

Recorded on 2026-11-27, when chunk 12 stopped on it (spec D724). Master
spec 6.3 and 6.9 say a server has no swap and is started with it at
the deployment and at a game restart; this section fixes how the swap
is set, what keeps it, and the engine it needs. Probed on armenelos,
Docker Engine 29.10.0, API 1.57.

### 11.1 What sets it, what keeps it

- **The field** is Swarm's `Spec.TaskTemplate.Resources.SwapBytes`, the
  swap alone. At 0, the container has `memory.swap.max` 0 and its
  `HostConfig.MemorySwap` equals its `Memory`. Unset (null), Docker
  gives the container as much swap as memory.
- **No CLI call sets it on an existing service.** `docker service
  update` drops `--memory-swap` (and `--memory-swappiness`) in every
  form, with or without `--limit-memory`, at any replica count.
  `docker stack deploy` refuses `memswap_limit`. `docker service create
  --memory-swap 0` sets it, but the servers are the stack's services.
- **These keep it once set**, since they send the inspected spec back:
  `docker service update` (a resize's limits and label, a reboot's
  `--force`); `docker service rollback` after a resize (the previous
  spec has it); `docker service scale` (the hold's scale-up, a fake
  game's clean-restart). Probed: a resize, a rollback, a scale to 0 and
  back.
- **`docker stack deploy` of the game's stack clears it** (the stack
  file has none) and puts the servers back at zero replicas. Its two
  callers, the deployment and a game restart, start the servers again
  (§11.2).
- **Below API 1.52 the field is lost.** A call on a versioned path
  below 1.52 drops it (`/v1.47/services/<id>/update` answers 200 and
  leaves `SwapBytes` null). A CLI that negotiates below 1.52 would do
  the same on each call above. §11.3's floor covers the client too.

### 11.2 `docker.set_service_swap` and `provider.start_servers`

`set_service_swap(docker, service, swap, replicas)`, in
`tools/gm/docker.py`, is gmctl's one direct call to the Engine API. It
runs on the manager's `Docker` (a service is swarm-scoped):

1. it reads the service: `GET /services/<service>`;
2. it sets `Spec.TaskTemplate.Resources.SwapBytes` to `swap` and
   `Spec.Mode.Replicated.Replicas` to `replicas`, and changes nothing
   else;
3. it sends the update: `POST /services/<ID>/update?version=<Version.Index>`
   with that spec;
4. it reads the service again. If `SwapBytes` is not `swap`, it raises
   a `GmError` that names the service and the engine
   (`Docker.describe()`, its version). It retries nothing.

How it talks to the engine:

- **The transport** is `docker system dial-stdio`, run through
  `Docker.run` with bytes in and bytes out. This is the CLI's own
  transport, so `-H ssh://…`, a host's context and the unit tests' stub
  apply to it as to every other call. Each exchange is one HTTP/1.1
  request with `Connection: close`.
- **The answer** is parsed with `http.client`, chunked bodies included:
  the engine chunks any body over 2 KiB, a service's inspect included.
  A non-2xx answer raises a `DockerError` that carries the daemon's
  `message`.
- **The unversioned path** is used for the read and the write alike, so
  the spec is read and written in the daemon's own API version, in one
  shape. The function does not read the spec with `docker service
  inspect`, which reads at the CLI's negotiated version, possibly an
  older shape.
- **No `X-Registry-Auth` header** is sent: the images are the hosts'
  own (`--resolve-image never`), and the daemon's default
  `registryAuthFrom=spec` applies.

`provider.start_servers(docker, impl, held)` calls `set_service_swap(…, 0,
replicas)` for each server, with `replicas` 0 for a node in `held` and
1 for any other. `deploy.py` and `restart.py` call it right after their
`stack_deploy` and before the health wait. Every other change to a
service stays on the CLI.

### 11.3 The engine floor

- **API 1.52, Docker Engine 29.0.** It is the field's first API
  version: 29.10.0's CLI offers `service create --memory-swap` from
  API 1.52 (`DOCKER_API_VERSION=1.51` hides it).
- **When it is checked:** at the start of the deployment and of a game
  restart, before either changes anything, and only for a game with
  servers.
- **What is checked:**
  - on the manager, `docker version`'s `.Client.APIVersion` and
    `.Server.APIVersion`, because the update and §11.1's CLI calls go
    there;
  - on each server's host, `.Server.APIVersion`, because that engine
    creates the container from the spec and an older one would ignore
    the field and give swap.
- **Below the floor** the game is refused: "<host>: Docker Engine <v>
  (API <a>) cannot run a server without swap; a game with servers
  needs Docker Engine 29.0 (API 1.52) or later". A game without servers
  is not checked and deploys as before.
- §11.2's read-back is the backstop for an engine above the floor that
  still drops the field.

### 11.4 What the fill relies on

`fill.py`'s `Nodes.limits` reads the container's `HostConfig.Memory` and
`MemorySwap`. Its `set_limits` raises them for the fill (768 MiB,
`memory-swap` equal, so no swap) and then restores the saved pair with
a container `docker update`. The container is created by the engine
from the task's spec, whichever call set `SwapBytes`. With swap 0,
`MemorySwap` equals `Memory`, so the restore gives back
`memory.swap.max` 0. §11.2 changes nothing here, and `fill.py` is
unchanged.

## 12. The scenario document's Fogbank Cloud section (capture W4)

Recorded before wave 4's code (spec D729). Chunk 10 writes it into the
`scenario-document` skill's `template.md` and `SKILL.md`; chunk 11
generates the example's README with it. Master spec 11 and 12 win on
what it says; this fixes where and how.

### 12.1 Where it goes

- **A subsection `### Fogbank Cloud` of section 3, Topology**, right
  after the per-node subsections and before `### Flows`, inside `<!--
  if: the scenario has provider: -->`. A scenario without servers gets
  the document it got before, byte for byte. No section is renumbered.
- **From:** `scenario.yaml`'s top-level `provider:` and each node's
  `provider:`, `gm/answer-key.yaml`'s `expected_types` and `saving`,
  and the ladder and prices of `tools/gm/fogbank.py`. Nothing of a
  playground or a game: no zone, no ratio but fit's default, no date.

### 12.2 What it holds, in this order

1. **The account line:** `**Account**: <provider.account>; budget
   <budget.monthly> <currency> a month; price scale <price_scale>
   <"(the default)" when absent>; billing period <"the calendar month
   holding the hand-over" | "a month from day <d> of the month, from
   <period_start>">.`
2. **The servers table**, one row per node with `provider:`, in the
   scenario's node order, then one bold total row:

   | Server | Kind | Type | Storage | Compute | Storage price | Month | Policy | Instances |
   |---|---|---|---|---|---|---|---|---|

   - Type: `` `<type>` (<cpu> vCPU, <memory> MiB or GiB) ``, the
     console's figures (master spec 6.3).
   - Storage: `<size> <class>`, as written.
   - Compute, Storage price, Month: `fogbank.price(type, kind, storage,
     price_scale)`'s `compute`, `storage` and `total`, two decimals, the
     currency after the figure.
   - Instances: the fault instances on the node, `` `<id>` (`<fault>`) ``,
     comma-separated; "—" when none.
   - The total row: **Monthly bill at the planted types**, the sum of
     the Month column.
3. **The budget line**: the monthly bill against the budget, with the
   budget page's verdict applied to it (master spec 9.4): "over" above
   the budget, "at risk" within 10% under it, "on track" otherwise, and
   the difference.
4. **The forecast at hand-over** (master spec 9.2, 9.3; spec D687),
   with no change before the hand-over:
   - the hourly rate, the monthly bill / 730, to the cent;
   - the forecast for a period of 28, 29, 30 and 31 days, each the
     monthly bill × the period's hours / 730, to the cent, with its
     verdict: the period's length is the only thing the forecast depends
     on;
   - one line: the spend to date is the hourly rate × the hours from the
     period's start to the hand-over, and `gmctl provider status` gives
     both once the game is handed over.
5. **After the expected changes**: one row per instance with `saving`
   (minus it) or with `expected_types` (plus the first expected type's
   Month minus the planted type's, the server's kind and storage
   unchanged), in the order of `fault_instances`, then the bold result.
   The first of `expected_types` is the answer key's recommendation; a
   larger one is accepted too (spec D716), and only the first is
   priced here.
6. **Per `managed-db` server**, a block `#### Managed server
   `<name>``: the parameter set as a table (Setting, Value as written,
   At `<type>`, Status `applied` | `pending reboot`), `set` then
   `pending`; a formula's At column is `fogbank.evaluate(formula, type)`,
   a plain value repeats it; then `Extensions: <extensions,
   comma-separated>` or "none".

### 12.3 Elsewhere in the document

- **A server's node subsection** replaces its `Resources` table with
  one line: `Resources: derived from its type `<type>`: limits <cpu>
  CPU and <memory>; reservations the playground's reservation ratio of
  them (`fit --reservation-ratio`, default 0.5); disk reserved
  <reservations.disk> (the brick's footprint), never the allocation.`
  Its knobs table stays: the envelopes bound the parameter set.
- **Section 4's placement table**: a server's row shows its
  reservations at fit's default ratio, 0.5, with "(type × 0.5)" after
  the memory, and they count in the host's total row.
- **Section 6**, per instance: after **Why it matters**, `- **Expected
  types**: <expected_types, comma-separated, the first recommended>, or
  larger` when present; `- **Saving**: <saving> <currency> a month`
  when present. After the sealed check's line, `Run on `<node>` (its
  `<parameter>`).` when the fault's `sealed_check.on` names one
  (§10.6).
- **Section 6's judges line** names what is judged: `Judges the
  purpose's <judges>` for a purpose fault (its definition has
  `applies_to.purposes`), `Judges its job's <judges>` for any other,
  as `capacity-undersized-server`, which judges the runs of the job its
  instance names and has no purpose (spec D733).

### 12.4 How the figures are computed

**Never by hand.** The skill gives one `python3` snippet, run from the
repository's root, that loads the two files and prints §12.2's figures
through `fogbank.price` and `fogbank.evaluate`; the generated document
copies its output. Rounding is §3's. On the example it prints 1 014.00
€ a month, "over" by 164.00 €, 1 000.11 € for a 30-day period, and
393.00 € after the expected changes (master spec 12).

**The snippet's output is the wording.** The template's lines for
§12.2 read as the snippet prints them, character for character: every
amount, the budget's included, with two decimals and the currency
after it (`850.00 €`), and no gloss in the text. The verdict's rule and
the sections it cites sit in the template's comments (spec D733).

## 13. The request limits option

The names behind master spec 8.7 (spec D727). Chunk 13 builds them;
chunk 10's `game-master-setup` and `gmctl.md` name the flag.

### 13.1 The GM side

- **`gmctl fit --request-limits on|off`**, default `off`. In a scenario
  with servers `fit` writes `request_limits: true | false` into
  `implementation.yaml`'s `provider:` (§2), always. `on` in a scenario
  without servers is refused: "--request-limits: this scenario has no
  Fogbank servers". A provider block without the key (a game fitted
  before chunk 13) reads `false`.
- **`render`** adds `GM_REQUEST_LIMITS=on` to the bastion's environment
  when `request_limits` is true, and nothing otherwise; no other node
  gets it.
- **The provider** reads `request_limits` at its start. In `route`,
  after the prechecks, a request whose action takes a turn (§7's
  `turn`), from a players' origin, is refused when
  `queued(server) >= QUEUE_LIMIT` (3), with the outcome `refused`,
  message `busy: <server> has 3 changes waiting; submit again once one
  is done`, and never queued. `gm` requests and `download-log` are never
  refused by it.

### 13.2 The bastion side (`bastion` 0.9.0)

- **The entrypoint**, at each start: `GM_REQUEST_LIMITS` is `on` or
  absent, and any other value stops the start, as the other `GM_`
  variables do. When `on` it writes `/run/fogbank/request-limits`,
  `root:root` 0444, holding `on`, and the front's limit (below). The
  wrapper and the form handler read that file only, never the
  environment, which sudo and `fcgiwrap` do not pass.
- **nginx**, when `on`:

  ```nginx
  map $request_method $fogbank_request_limit { POST $binary_remote_addr; default ""; }
  limit_req_zone $fogbank_request_limit zone=fogbank_request:1m rate=12r/m;
  # in location = /console/request:
  limit_req zone=fogbank_request burst=6 nodelay;
  limit_req_status 429;
  error_page 429 /console/too-many-requests.html;   # internal; written at start
  ```

  An empty key is not limited, so the request's page (`GET`) never is.
  Behind Swarm's ingress every client may share one address, so the
  limit is in practice the game's whole front's: accepted, as defence in
  depth.
- **The wrapper**, when the file holds `on`: opens `requests/` and
  takes an exclusive `flock` on it, counts the `<id>.json` names in
  `requests/` and `processing/`, and at 16 or more (`PENDING_LIMIT`)
  prints `too many requests waiting (16); submit again once some are
  done` on stderr and **exits 3**, writing nothing; otherwise it writes
  as §6.2 says and releases the lock after the rename. Its exits are now
  0 submitted, 1 broken, 2 malformed, 3 over the limit.
- **The CLI**: a wrapper's exit 3 prints its text and exits 2 (master
  spec 8.4: refused by the wrapper, nothing submitted).
- **The form handler**, when the file holds `on`, first of all on a
  `POST`: refused with 403 and `this form must be sent from the Fogbank
  console` when `HTTP_SEC_FETCH_SITE` is present and not `same-origin`,
  or `HTTP_ORIGIN` is present and its authority (after `<scheme>://`) is
  not `HTTP_HOST`, case-insensitively (`Origin: null` is refused). A
  wrapper's exit 3 gives 429 and its text on the "Request not
  submitted" page.
