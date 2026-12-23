---
name: scenario-format
description: Use whenever a db_audit_gm scenario, brick, fault, purpose or domain definition is designed, generated, edited or checked for completeness — writing scenario.yaml, gm/answer-key.yaml, brick.yaml, fault.yaml, purpose.yaml or domain.yaml, laying out their folders, or deciding whether a scenario is complete enough to deploy. Start from the templates, fill every required item, flag every missing one; the GM refuses to deploy an incomplete scenario.
---

# Scenario format

Every scenario, brick, fault and, from v0.4, purpose and domain is written
to one shape. This skill holds that shape: its templates and the folder
layouts. This is its **v1.1
version**, expected to evolve as games are played; when a game shows the
format is missing something, change the template and this skill together.

Source of the shape: v0.1's master spec (`specs/versions/v0.1/master-spec.md`,
sections 6, 7, 8 and 8.1), v0.2's format changes
(`specs/versions/v0.2/master-spec.md`, section 6) and v0.3's
(`specs/versions/v0.3/master-spec.md`, section 6, with 7.1 for a
scheduler's files) and v0.4's (`specs/versions/v0.4/master-spec.md`,
section 6, with 7.1 and 7.2 for the transformer script and a database
node's crontab) and v0.5's (`specs/versions/v0.5/master-spec.md`,
section 6, its shapes in 6.8, with 7.1 and 7.2 for options, the standby,
the `api` brick and the HTTP driver, 8.4 and 8.5 for composed domains, 10
for third parties and 13.3 for the data register) and v0.6's
(`specs/versions/v0.6/master-spec.md`, section 6, its shapes in 6.9 and
the loader's checks in 6.10, with 7.6 for the partners' status pages and
9.5 for fake aging's support) and v1.1's
(`specs/versions/v1.1/master-spec.md`, section 10, with 6.5 and 6.6 for
Fogbank Cloud's servers and 7.4 and 7.5 for a managed database's parameter
set and extensions), with `specs/formats.md` (draft v35). The top-level keys of
`brick.yaml` are fixed (capture W1-A in `specs/versions/v0.1/wave-log.md`);
v0.2's keys are capture W1 in `specs/versions/v0.2/wave-log.md`, v0.3's
capture W1 in `specs/versions/v0.3/wave-log.md`, v0.4's capture W1 in
`specs/versions/v0.4/wave-log.md`, v0.5's capture W1 in
`specs/versions/v0.5/wave-log.md` (items 0 to 7), v0.6's capture W1 in
`specs/versions/v0.6/wave-log.md` (items 0, 1, 4, 5 and 6). In v0.6's
wave 1 every key v0.6 adds is optional in its template but `base:`; the
network overview's requirements are turned on with its checks. v1.1's
keys (the scenario's and a node's `provider:`, `expected_types`,
`saving`, `console:<page>`, `injection.kind: provider` and its stages) are
capture W1, chunk 1 of `specs/versions/v1.1/build-plan.md`.

## Templates

| Template | Becomes | Shape of |
|---|---|---|
| [templates/scenario.yaml](templates/scenario.yaml) | `scenarios/<id>/scenario.yaml` | the scenario manifest (authoritative) |
| [templates/answer-key.yaml](templates/answer-key.yaml) | `scenarios/<id>/gm/answer-key.yaml` | the answer key (authoritative, sealed) |
| [templates/brick.yaml](templates/brick.yaml) | `bricks/<id>/brick.yaml` | a brick definition |
| [templates/fault.yaml](templates/fault.yaml) | `faults/<id>/fault.yaml` | a fault definition |
| [templates/queries.yaml](templates/queries.yaml) | `scenarios/<id>/nodes/<node>/queries.yaml` | a scheduler node's query repository |
| [templates/schedule.yaml](templates/schedule.yaml) | `scenarios/<id>/nodes/<node>/schedule.yaml` | a scheduler node's schedule (scenario time) |
| [templates/jobs.yaml](templates/jobs.yaml) | `scenarios/<id>/nodes/<node>/jobs.yaml` | a scheduler node's fixed-time operations (scenario time) |
| [templates/purpose.yaml](templates/purpose.yaml) | `purposes/<id>/purpose.yaml` | a purpose definition (from v0.4) |
| [templates/domain.yaml](templates/domain.yaml) | `domains/<id>/domain.yaml` | a domain definition (from v0.4) |
| [templates/classification.yaml](templates/classification.yaml) | `domains/<id>/data/classification.yaml`, copied to `scenarios/<id>/data/classification.yaml` | a domain's column classification (from v0.4) |
| [templates/register.yaml](templates/register.yaml) | `domains/<id>/data/register.yaml` | a domain's register fragment, one entry per processing activity (from v0.5) |
| [templates/overview.yaml](templates/overview.yaml) | `domains/<id>/data/overview.yaml` | a domain's overview fragment: its login roles and its jobs, one line each (from v0.6) |
| [templates/variant.yaml](templates/variant.yaml) | `domains/<id>/variants/<variant>.yaml` | a variant's manifest (from v0.5) |
| [templates/keys.sql](templates/keys.sql) | `domains/<id>/data/keys.sql` | a core's key functions, `pg_temp.core_*`, or a part's, `pg_temp.<its prefix>_*` (from v0.5) |
| [templates/coherence.yaml](templates/coherence.yaml) | `domains/<id>/data/coherence.yaml` | a domain's coherence queries (from v0.5) |
| [templates/partner-data.sql](templates/partner-data.sql) | `domains/<id>/producers/partners/<prefix>/data.sql` | a partner's tables and planted state (from v0.5) |
| [templates/composition.yaml](templates/composition.yaml) | `scenarios/<id>/composition.yaml` | the composition record (from v0.5) |
| [templates/merge.yaml](templates/merge.yaml) | `scenarios/<id>/merge.yaml` | the merge's resolutions (from v0.5) |
| [templates/api.yaml](templates/api.yaml) | `scenarios/<id>/nodes/<node>/api.yaml`, and a domain's fragment `domains/<id>/producers/api/<node>/api.yaml` | an `api` node's endpoints and connections (from v0.5) |
| [templates/mapping.yaml](templates/mapping.yaml) | `scenarios/<id>/mapping/v<n>.yaml` | a schema mission's mapping source, one per version (from v1.2) |
| [templates/brick-gm.md](templates/brick-gm.md) | `bricks/<id>/docs/gm.md` | a brick's GM documentation (D56): the nine required sections |
| [templates/layouts.md](templates/layouts.md) | — | the scenario, brick, fault, purpose and domain folders, and the script contracts |

Markers used in every template:

- every key is **required** unless marked otherwise;
- `# optional in v0.1`: no use yet; left commented out, may be omitted;
- `# optional: <when>`: present only when `<when>` holds (a node holding
  data, a brick with companion material, a seed-file fault);
- an empty list or map is a valid value only where the comment says
  "may be `[]`" or "may be `{}`"; an absent required key is a missing item;
- `<placeholder>`: a value to write. A filled file keeps none.

## Writing one

1. **Start from the template.** Copy it to its place (see the layouts) and
   keep its key order and comments' meaning; drop the template comments
   you no longer need.
2. **Fill every required item.** When designing or generating, the GM
   fills the blanks the initiator left; record what came from the
   initiator in `brief.md` as given.
3. **Fill the folder**, not only the YAML: every file the layout requires
   (starter pack, the data policy with `governance:`, `gm/notes.md`, node
   seed files, data files, the classification with `governance:`,
   `inject/`, `checks/`, `material/`, docs; from v0.5 `composition.yaml`
   with `domains:`, `player/partners.md` with `third_parties:`, and the
   data register's two files, generated; from v1.2 `player/panel.md`
   with `panel:` (the `control-panel` skill), the files `scheduled:`
   delivers and its release folders, and in a schema mission the
   mapping sources `mapping/v<n>.yaml` with their handouts, written by
   `gmctl mapping render <scenario>`, and the change checks it copies
   from `checks/change/` into `gm/checks/`).
4. **Check completeness** against the checklists below, by reading. The
   scripts check too: whenever a `gmctl` command loads a scenario, it
   checks the scenario, and every brick and fault it uses, against these
   templates (`model.check_scenario`, `check_brick_dir`,
   `check_fault_dir`), and refuses an incomplete one with the list of its
   missing items (D40). Whether this skill must also run a check of its
   own is open (O20). Beyond that, machine checks are per brick (a
   brick's `companion/`), run by the GM before deploying a scenario that
   uses it.
5. **Flag every missing item** (next section). Do not guess a value to make
   an item disappear.
6. Generate `README.md` with the scenario-document skill once
   `scenario.yaml` and `gm/answer-key.yaml` are complete.

## Flag and refuse

A scenario is complete or it is not deployed.

- **Flag.** For every missing or unfilled item, name it: the file, the key
  path (`nodes[db].knobs[shared_buffers].envelope`) or the missing file
  (`player/story.md`), and what is missing. List them all, not just the
  first. A leftover `<placeholder>`, an absent required key, a missing
  required file and a failed consistency rule are all missing items.
- **Refuse.** The GM refuses to deploy an incomplete scenario: it does not
  generate a local implementation, render, or run `gmctl deploy`. It tells
  the initiator which items are missing, and either fills them (a scenario
  it designs) or asks for them. It deploys only once the list is empty.
- The same holds for a brick or fault the scenario references: an
  incomplete one makes the scenario incomplete.

## Completeness checklists

### Scenario (v0.1 master spec 6.2, v0.2 master spec 6.3, v0.3 master spec 6.1, 6.2, v0.4 master spec 6.1, 6.2, v0.5 master spec 6.2, 6.3, v0.6 master spec 6.1, 6.2)

- **Scenario information**: `id`, `version`, `title`, `date`, `origin`,
  `session_length_minutes` (at most 240), `brief` and `brief.md`.
- **Difficulty** (`difficulty`): its `score`, and optionally the `level`
  it targets (`easy`, `normal`, `hard`; master spec 15.1).
- **Aging** (`aging`), in a scenario with scheduler nodes only: its
  `minimum` and its `handover_at`.
- **Topology**: `networks` (one in v0.2); for every node: `name`, `brick`
  (id, pinned version), `role`, `stateful`, `networks`, `write_policy`
  (and `write_overrides` where a report-only node needs fixable paths),
  `parameters`, from v1.1 `provider:` on a Fogbank server (below, with
  the scenario's own `provider:` block), `resources` on every node but a
  server (limits and reservations, disk included, and
  what mounted companion material adds to the node), `published_ports`,
  `seed_files`, `knobs` (initial value and envelope for every knob the
  brick declares), and `data` (file and schema) for a node holding data;
  `crontab_roles` for a `postgres` node seeding `crontab` (from v0.4);
  `flows` (every flow between nodes). With a `prometheus` node, its
  `node_health` map. From v0.4 several `postgres` nodes, each an instance
  of its own with its own seed files and data file.
- **Purposes, domain and governance** (from v0.4, each only when the
  scenario has it): `purposes` (each `id` and its `parts`), `domain`, and
  `governance` (`policy`, `classification`, `classes` with each class's
  `locations`, and `readers` and `outbound` where they apply), with
  `player/data-policy.md` and `data/classification.yaml`.
- **Composed domains, third parties and the data register** (from v0.5,
  each only when the scenario has it): `domains` (each `id`, `at`, and
  the core's `variant`) with `composition.yaml` and, when two profiles
  collided, `merge.yaml`; `third_parties` (each `id`, `name`,
  `stands_for`, `role`, `nodes`, `hostname`, `player_doc`, and
  `credentials` for a partner whose customer credentials are handed
  over) with `player/partners.md`; `governance.register` with
  `player/data-register.md` and `gm/data-register.yaml` (required with
  `domains:`, a `fixture-` scenario exempt; both generated by the
  `data-register` skill, `generated_from:` current); on a node,
  `options` and `standby_of`.
- **A node's place in the network overview** (from v0.6, master spec
  6.1): `description:`, one line on what the node is for in the
  customer's words, on every customer node of a scenario with a network
  overview (every scenario listing `domains:`, a `fixture-` scenario and
  v0.4's shop exempt), optional elsewhere; `site:`, optional, where it
  stands when that matters; `users:`, optional, the people working on the
  node directly (each `who`, and on a database node `database` and
  `role`; `[]` for every clinic database today). With an overview, the
  bastion's seventh seed file `network-overview.md` maps
  `player/network-overview.md`, and `gm/network-overview.yaml` (the true
  overview) is generated beside the answer key; `scenario.yaml` holds no
  overview section.
- **Background**: `background`, and `player/story.md`.
- **Incidents, flaws and defects**: `fault_instances` (fault id and pinned
  version, `node`, `parameters`, `visibility`, and with scheduler nodes
  `plant_at` and `aging_minimum` where they differ from the defaults; from
  v0.6 `admitted:` on an instance whose incident a partner admits on its
  status page);
  `issues` (zero or more, each with `id`, `complaint`,
  `expected_resolution`, `covers`: fault instances and tooling
  expectations, or `[]` for a false alarm).
- **Answer key** (`gm/answer-key.yaml`), for every fault instance: `what`,
  `why`, `evidence` as `player` (each entry with `where`, `source`, `how`,
  `shows`), `acceptable` (diagnosis, and proposal, fix or improvement as
  they apply), `sealed_check` (with its `window` and `threshold` for a
  behavioural check, its `judges` and `threshold` for a check judging
  runs or triggers), `interactions`, `validators_left_red`, from v0.5
  `register_diff` on a register fault instance and `backlog` on a
  round-trip fault instance that leaves one, from v0.6 `overview_diff` on
  a network-overview fault instance, from v1.1 `expected_types` on a
  `capacity` fault instance expecting fix and `saving` on a `cost` fault
  instance;
  `tooling_expectations` (may be `[]`: each with `id`, `need`,
  `expected`, `acceptable`, optional `notes`); from v0.5 `false_alarms`
  when an issue covers nothing (each with `issue`, `why`, `evidence` as
  an instance's, `acceptable`); and `gm/notes.md`.
- **Host topology it was designed for**: `designed_for` (platform, hosts
  with CPU, memory, disk, placement of every node).
- **Starter pack** (`player/README.md`, `story.md`, `issues.md`, and
  from v0.4 `data-policy.md` with `governance:`, from v0.5 `partners.md`
  with `third_parties:` and `data-register.md` with
  `governance.register`, from v0.6 `network-overview.md` with a network
  overview), **node files**
  (`nodes/<node>/`), **restored-backup data** (`data/<node>.sql`).
- **Scenario document** (`README.md`), generated, opening with the "do not
  read" warning.

Consistency rules (a failure is a missing item). Those v0.3 adds (master
spec 6.1, 6.2, 7.3, 8; capture W1 items 0 to 4 and 8) are checked by the
loader too:

- **Scheduler nodes**: a node whose brick id is `scheduler` (capture W1
  item 0), role `producer` or `consumer`. Its seed files are under
  `nodes/<node>/`: `queries.yaml`, an optional `builders/` folder of
  files, `jobs.yaml` and `schedule.yaml`, in scenario time, written from
  the scheduler's templates (master spec 7.1); their rules are under
  "The scheduler's files" below.
- **Aging** (D157, D158): `aging:` is present exactly when the scenario
  has a scheduler node. `minimum` is a duration (`<integer><s|m|h|d>`)
  of at least `8h` and as long as the evidence needs (master spec 8.2);
  `handover_at` is a quoted `"HH:00"`, 24-hour, in scenario time. A
  scenario with no scheduler node does not age: it omits `aging:`, has no
  `plant_at` other than `T0`, no instance `aging_minimum` and no
  `{{customer_timezone}}`, and its fault definitions' aging minima are not
  counted (D160); its times stay UTC, as in v0.2.
- **Difficulty**: `score` equals the number of fault instances (each
  fault is worth 1; tooling expectations do not count), plus three per
  entry of the answer key's `changes:` (from v1.2, master spec 7.3);
  `level`, when given, is `easy`, `normal` or `hard`.
- **Planting moment** (`plant_at`): `T0` (the default: right after the
  data load, before the workload starts) or `handover-<N>h`, N a whole number
  of hours, at least 1, so never at or after hand-over. A moment other
  than `T0` only for a fault whose `injection.kind` is `state`
  (`seed-file` and `parameter` faults are planted at render), and N is at
  most `aging.minimum` and at least the instance's own aging minimum.
- **Instance aging minimum**: the instance's own minimum is its
  `aging_minimum` when set, at least its definition's `aging.minimum`,
  else the definition's. `aging.minimum` covers every instance: its
  planting offset (`aging.minimum` − N, or 0 at `T0`) plus its own
  minimum.
- **Write overrides** (`write_overrides`): on a `report-only` node only,
  non-empty, each entry one of its brick's `writable_paths` exactly as
  written there; the node's `write_policy` stays as written. A path is
  fixable on a node when the policy is `fixable`, or it equals an
  override, or it lies under an overridden directory.
- **A *fix* resolution's per-file policy**: an issue expecting `fix` of a
  `seed-file` fault needs every file its `seed_changes` edit to land (by
  the brick's `seed.paths`) on a fixable path of the target node; a
  `state` or `parameter` fault needs the node's policy to be `fixable`.
- **The customer's time zone**: the story and the starter pack (the
  bastion's seed files) write it as `{{customer_timezone}}`, which render
  fills from the shift (master spec 8.3), and never name a fixed zone;
  only a scenario with scheduler nodes has one.
- **Prometheus' retention**: the time bound of a `prometheus` node's seed
  (`storage.tsdb.retention.time`) covers `aging.minimum` plus four hours
  (four hours with no aging), unless a planted fault is about retention
  (`family: retention`); a size bound, when set, stays above the TSDB's
  measured growth over the same span, against the brick's footprint.
- **A `postgres` seed's `pg_hba.conf`** keeps, under its DO NOT TAMPER
  comment, right after `local all postgres peer`, the lines `local
  replication postgres peer` (the hand-over snapshot's `pg_basebackup`,
  master spec 7.3, D164) and `local all gm_check scram-sha-256` (the GM
  check role's access, so tightening the general `local` line keeps the
  sealed checks working, D171). An answer key citing the seed's line
  numbers counts them. On a `managed-db` server (v1.3 master spec 6.2)
  no `host`, `hostssl` or `hostnossl` line names `replication` in its
  database field (comma lists included): no physical replication reaches
  it over the network but through the provider's own `reject`; the
  local line above stays required.
- **Behavioural checks**: an answer-key instance has `window` (a
  duration) and `threshold` (a number) exactly when its fault's
  `sealed_check.behavioural` is true.

The rules from v0.2:

- every referenced brick and fault exists at the pinned version (the
  scenario's own `bricks/`, `faults/` first, then the catalog);
- a node's `role` is one of its brick's roles, its `write_policy` is one
  its brick supports (or `no-access`; from v0.5 only on a brick listing
  it, master spec 6.5), and every required brick parameter is set;
- `seed_files` covers exactly the brick's `seed.files`, and every file
  exists; a directory entry (`builders/`, `scripts/`) and, from v0.4, an
  entry of the brick's `seed.optional` (`postgres`' `crontab`) may be
  left out;
- each knob's envelope equals or tightens the brick's default envelope;
  the `initial` value matches the seed file (it may lie outside the
  envelope: the validator is then red from the start, and the answer key
  lists it under `validators_left_red` if the players cannot fix it);
- each fault instance's `node` runs a brick in the fault's `applies_to`;
  every required fault parameter is set; a state fault's script item
  `{script, on: <parameter>}` runs on the node that parameter's value
  names, a node of the topology whose brick (at its version) the fault's
  `applies_to` names (spec D459); from v1.2, the node's engine is inside
  that entry's `engines:` range, when it has one (master spec 5.4);
- **Engines** (v1.2 master spec 5.3; capture W1 §1.2): a node's brick pin
  is `{id, version}` plus an optional `engine`, one of the brick's
  engines (`engines:`), never a `retired` one, written as a quoted
  string (`"13"`; an unquoted `13` is read as `"13"`); absent, the node
  gets the brick's default engine, which the local implementation
  records. A brick without `engines:` has one implicit engine,
  `technology.version`; a pin naming another is refused. An optional
  `pair` (a pair image) names a second engine listed in the engine's
  `pair_with`; `engine` is the one served at the hand-over. A
  `managed-db` server's engine sets `managed: true`; a `domains:` entry
  places its domain only on nodes whose engine is inside the domain's
  `engines:` range;
- an instance is `known` exactly when an issue `covers` it; every `covers`
  id is a fault instance or a tooling expectation; an issue covering only
  expectations expects `report` or `propose`; expectation ids are unique
  across fault instance ids and expectation ids;
- **a false alarm** (from v0.5, master spec 17.2, spec D459): an issue
  with `covers: []`, an issue with no fault behind it, expects `report`
  and is listed once in the answer key's `false_alarms:` (its `issue`,
  `why` there is no fault, `evidence` as an instance's, `where` checked
  alike, and what is `acceptable`); a `false_alarms:` entry names an issue
  of `scenario.yaml` covering nothing. Any other `covers: []` is refused.
  A false alarm is no fault instance: it counts in no score
  (`difficulty.score`) and no fault cap, has no visibility and no sealed
  check, and is judged at the final answer;
- an issue's `expected_resolution` is one the covered faults list, under a
  write policy the target node has (for *fix*, the per-file policy above);
  from v1.2 an issue may expect `change` (master spec 7.1): an entry of
  the answer key's `changes:` names it, and the fault instances it
  covers, zero or more, are the traps the change meets, whatever
  resolutions they list; a plan-only change names an issue expecting
  `propose`. Neither is a false alarm when it covers nothing;
- `gm/answer-key.yaml` has exactly one entry per fault instance;
- every answer-key evidence `where` is `bastion` (a shell on the bastion,
  `psql` from there included), `node:<name>` (a node of the topology
  other than the bastion), `ui:<name>` (`<name>` a route of the bastion's
  `web_routes`), `report:<tool>` (a generated report, `<tool>`
  lowercase, such as `report:pgbadger`) or, from v1.1 in a scenario with
  servers, `console:<page>` (a page of the Fogbank console: `servers`,
  `servers/<server>`, `types`, `events`, `budget`; the `fogbank` CLI's
  output is read at `bastion`, `source: fogbank <verb>`); `source` names the file, view or
  output looked at (v0.1's free-text `where`, D101). The readings a fault
  definition cannot carry (through a web interface, or on a node other
  than its target, D167) live here; every reading dropped from a fault
  stays in the answer key of each scenario planting it;
- **the node-health map** (D97): whenever the topology has a `prometheus`
  node, its `node_health` parameter is set and lists every node of the
  topology by name, `prometheus`'s own included; each entry is `default`
  (that node's brick's `processes`) or a non-empty list of names from
  them. A missing map, or a node missing from it, is a missing item; a
  node left out exists only as a parameter fault planted through the map;
- **mounted material**: every node a mounting brick's map lists runs a
  brick that declares `receives` meeting the item's `requires` (the
  s6-overlay version begins with the required prefix; every required
  command is listed), checked against the mounting brick's pinned version;
- **web routes**: each route of the bastion's `web_routes` names a node
  whose brick provides a web interface on that port with `web_path:
  /<route>/`; every web interface of the topology has exactly one route;
  the bastion publishes `{port: 8080, default: 8080}` in every game,
  routes or none (v0.4 master spec 7.3, D224: the web front runs in every
  game; an empty map leaves it serving the starter-pack page alone);
- `player/issues.md` states the same issues as `issues`; nothing under
  `player/` names a hidden fault or an answer;
- `designed_for.placement` places every node, and the summed reservations
  fit the hosts.

The rules from v0.4 (v0.4 master spec 6.1, 6.2, 7.1, 7.2, 8.5, 8.7, 11,
13.4; capture W1 items 0 to 2, 7 and 8 of
`specs/versions/v0.4/wave-log.md`). The loader checks those master spec 14
gives it (the purposes' mapping, the domain, governance's references,
`crontab_roles`, `pg_cron`'s preload and database, a script key and a
job's `connections:`); the others are checked by reading:

- **Purposes** (`purposes:`): each `id` names `purposes/<id>/purpose.yaml`
  in the catalog (never the scenario's folder), once in the list; `parts`
  maps exactly the parts that purpose declares: `source` and `target`
  each a location `<node>/<database>` (a node of role `database` and a
  database its data file creates; the two may be equal), `runner` a node
  of role `transformer`, `consumer` of role `consumer`, `receiver` of role
  `producer`; from v0.5 each `source_<w>` a location as `source` is (never
  a standby) and each `runner_<w>` a node of role `transformer` (capture
  W4 item 0). For each job a runner part runs (its `part`), that part's
  node's `jobs.yaml` has an entry with that `name` and `key`, the key in
  its `queries.yaml`; a `pg_cron` job, run in a database part, is in no
  runner's `jobs.yaml` (refused there). The
  purpose's `material/` is copied in at design time, adapted to the
  scenario's names: each part's fragments into that node's
  `queries.yaml`, `scripts/`, `jobs.yaml` and `schedule.yaml`, a database
  part's `data.sql` into that node's data file. A fault instance whose
  fault lists `applies_to.purposes` needs each of those purposes in
  `purposes:` (by reading: the loader does not tie them).
- **Domain** (`domain:`): names `domains/<id>/domain.yaml` in the
  catalog; provenance only. The domain's files are copied in and adapted:
  `schema.sql` then `load.sql` make the data file of the node holding the
  business, its producer fragments the producer's files, its
  classification the scenario's `data/classification.yaml`. A static
  scenario has none.
- **Governance** (`governance:`): `policy` and `classification` name
  files of the scenario that exist, the classification being the
  domain's, copied in. Every class of `classes` is `personal`,
  `customer-linked` or `internal`; every class the classification uses
  other than `internal` has an entry, and a missing `internal` reads as
  `locations: any`. `locations` is a non-empty list of locations (as for
  purposes) or the word `any`; `any` takes neither `readers` nor
  `outbound`, any other value requires `readers` (may be `[]`). Every
  reader is a role a data file of the scenario creates, never one of the
  game's own (`dba`, `postgres`, `gm_check`, `monitoring`,
  `pgbouncer_lookup`), which every rule leaves out. Each `outbound` entry
  has a receiver label `to` (`[a-z][a-z0-9-]*`, once per class), the
  `outbox` it fills (`<node>/<database>/<table>`) and a non-empty
  `fields`. `separation: instance` when the policy demands an instance of
  its own, refused with `locations: any`: G1 then finds, on each node
  holding one of the class's locations, every database but `postgres` not
  among them (spec D253).
- **The data policy** (`player/data-policy.md`, with `governance:`): the
  GM writes it from `governance:`, in the story's voice (the company
  speaking to its staff): what the company holds, the classes in plain
  words, where each may live, who may read it, what may leave and to
  whom. It is **correct**: it states `governance:` faithfully, never a
  wrong or ambiguous rule (a policy carrying a fault is not allowed in
  v0.4). It may state rules no check verifies (encryption at rest,
  retention, purposes of processing), **unmarked**: it never says which
  of its rules are audited, and the answer key lists only the checked
  ones. It speaks of application and staff accounts: the game's own roles
  are outside it. It names no hidden fault. The bastion maps it:
  `data-policy.md: player/data-policy.md` in its `seed_files` (an
  optional seed file of `bastion` 0.4.0), exactly when the scenario has
  `governance:`.
- **The GM check role on every instance**: in a scenario with
  `governance:`, every `database` node's seed `pg_hba.conf` admits
  `gm_check` from the game network under its DO NOT TAMPER comment,
  `host all gm_check samenet scram-sha-256`, beside the three `local`
  lines above (the governance checks reach every instance over the
  network, as does a check comparing two instances).
- **Several `postgres` nodes**: each an instance of its own, with its own
  seed files, its own data file `data/<node>.sql` and `data` entry, and
  its own `knobs`.
- **The optional crontab** (`postgres` 0.4.0): a `postgres` node seeding
  `crontab` maps `crontab: nodes/<node>/crontab` and has
  `crontab_roles` (may be `[]`), which a node without a crontab may not
  have. The roles are unique, `[a-z_][a-z0-9_]{0,40}`, never reserved
  (as a schedule's roles), and created by the node's own data file;
  deployment mounts each one's `role_<role>_password`. The crontab is
  written in scenario time, its time fields in the subset render can
  shift, as [templates/layouts.md](templates/layouts.md) states with its
  baseline entry: `PGPASSFILE`, `psql -U <role>`, output appended to
  `/var/log/postgresql/cron/<job>.log`; no entry connects as `postgres` by
  peer (a superuser) unless that is a planted fault, and none holds a
  password. A fault editing `crontab` targets a node seeding it.
- **`pg_cron`**: on exactly when the node's seed `postgresql.conf`
  preloads it and its data file creates it. The seed's last uncommented
  `shared_preload_libraries` lists `pg_cron`, `cron.database_name` names
  a database that node's data file creates, `cron.use_background_workers
  = on` (a job runs as its role with no password and no `pg_hba.conf`
  line) and `cron.timezone = '{{customer_timezone}}'`; the data file
  creates the extension in that database as superuser (`CREATE EXTENSION
  [IF NOT EXISTS] pg_cron` at the start of a line) and schedules each job
  with `cron.schedule_in_database(..., username => <role>)`, in scenario
  time. A data file creating `pg_cron` on a node whose seed does not
  preload it is refused (a fault may still remove the preload). At most
  eight jobs run at once under the default `max_worker_processes`, which
  the seed raises if the scenario needs more. A job in a database a
  composed domain holds is the domain's `data/cron.sql`, never the data
  file's, which runs before that database and the job's role exist
  (`cron.schedule_in_database` refuses a missing database or role, and a
  role without `CONNECT`; spec D405): a composed domain shipping one sits
  on one node, whose seed preloads `pg_cron` and whose data file creates
  it (refused otherwise).
- **The customer's time zone in seed files**: from v0.4
  `{{customer_timezone}}` may also appear in a scheduler node's seed
  files and in a `postgres` node's seed `postgresql.conf`
  (`cron.timezone`), where render writes the bare zone (`Etc/GMT-2`),
  the starter pack keeping its text form; still only in a scenario with
  scheduler nodes. A data file reads the zone and its offset from the
  data load's two `psql` variables. Databases stay in UTC: never `ALTER
  DATABASE ... SET timezone`.
- **Where a job runs** (the placement guideline, v0.4 master spec 8.7,
  D207): a database node's cron, `pg_cron` or the daemon, runs only light,
  well-scheduled work (creating partitions, small cleanups, refreshing a
  small materialized view, calling a set-based procedure off-peak); heavy
  or row-by-row transformation goes to a transformer node sized for it;
  heavy work on the source instance is the worst placement. Where the
  computation runs matters more than where the scheduler lives. A
  scenario departs from this only to plant a fault, which its answer key
  names.
- **A second instance's monitoring** (v0.4 master spec 13.4): a second
  `postgres` instance is monitored by a `postgres-exporter` node of its
  own (about 42 MB reserved, its target scraped by the `prometheus`
  node), or left unscraped by design, which the answer key states as a
  tooling expectation naming the instance (judged in feedback, not a
  fault instance). Every `postgres` node keeps the `monitoring` role; from
  v0.5 the role exists only on a node choosing `options: [monitoring]`,
  which every node an exporter targets does.
- **Jobs the players may move**: the starter pack (`player/README.md`)
  names every job the players may edit (each `jobs.yaml` job on a node
  where `jobs.yaml` is fixable, by policy or override: its node and its
  name) and says that moving a job's time is how they verify a fix to
  it. It names no database-node job (`pg_cron`, crontab) unless the story
  does: a job nobody lists is a finding.
- **Checks judging runs or triggers**: an answer-key instance has
  `judges` exactly when its fault's `sealed_check.judges` is set, equal
  to it, with a `threshold` (a non-negative integer, the violations
  tolerated, 0 by default) and no `window`.

The rules from v0.5 (v0.5 master spec 6.2, 6.3, 6.8, 7.1, 8.4, 8.5, 10,
13.3; capture W1 items 0, 2, 6 and 7 of `specs/versions/v0.5/wave-log.md`;
`specs/formats.md` "Scenario" and "Composing domains"):

- **`domain:` or `domains:`, never both.** `domain: <id>` stays the
  one-domain form (v0.4's shop). `domains:` lists the domains the
  scenario is composed of, each `id` a domain of the catalog, once; every
  core a part `requires` is listed; `variant` is required on the core's
  entry and refused on a part's, and the core's variant names every part
  listed; `at` is a `node/database` (a `database` node and a database the
  scenario's data creates), or for a part declaring `databases` a map
  from each of them to a `node/database`; a `lands_with` part shares its
  core's `at`.
- **The composition record**: `composition.yaml` is required with
  `domains:` and refused without ([templates/composition.yaml](templates/composition.yaml));
  its `domains` equal `scenario.yaml`'s (id, variant, `at`). `merge.yaml`
  ([templates/merge.yaml](templates/merge.yaml)) holds the resolutions of
  the conflicts `gmctl compose` stopped on; a resolution meeting no
  conflict is refused as stale. A scheduler or `api` node's files are
  then `gmctl compose`'s output, from the domains' fragments, the
  variant's profile and the scenario's `compose/<node>/` (the purposes'
  material, each scheduler node's `intensity` and `timeline`), never
  edited by hand.
- **Third parties** (`third_parties:`): one entry per partner, with its
  `id`, in-world `name`, `stands_for`, `role` (`inbound`, `outbound`,
  `round-trip`), its shared `nodes` (may be `[]` for a party without a
  node), its `hostname` (`[a-z][a-z0-9-]*`, unique, never a node's name:
  its alias on the partners' `api` node) and its `player_doc`, an entry
  of `player/partners.md`. The bastion maps `partners.md:
  player/partners.md` (an optional seed file of `bastion` 0.5.0) exactly
  when the scenario has third parties with a `player_doc`. A third
  party's nodes have `write_policy: no-access` (no `player` account, no
  `sudo` wrappers, no route on the bastion but cold storage's console,
  not in the starter pack's nodes). **The partners' credentials handed
  over** (from `bastion` 0.5.0; access model 3 and 6; spec D365, D433):
  an entry's `credentials: [<name>, ...]`, the customer's own HTTP
  credentials with that partner, each named in `partners.md` as
  `{{credential:<name>}}`, which the bastion replaces by the per-game
  value (`http_<name>`, handed over, mounted on the bastion) in the
  home's copy and on the page; the loader refuses a placeholder no entry
  lists, a listed name `partners.md` does not use, one no endpoint
  answering under the entry's hostname accepts, `partners_backend`, and
  any node's `vault_credential` (cold storage's `cold_storage`). The loader refuses (v0.5 capture W2 item 1): an `id` or
  `hostname` `owners` (the owners' browsers' hostname, reserved); a
  listed node that is not a node or not `no-access`; more than one `api`
  or `postgres` node among the parties' nodes (every partner shares one
  of each); a third party's node or hostname in the bastion's
  `web_routes`, but cold storage's console: a route to the hostname its
  `coldstore_manifests` endpoint answers under, on port 8000
  (`cold-storage: cold-storage:8000`), which the front serves for `GET
  /` and `GET /manifests` alone (master spec 7.3, spec D363); a third
  party's node named in a bastion seed file (the starter pack); a fault
  instance on a third party's node with an expected *fix*; a role a third
  party's node connects as (its `api.yaml` or `schedule.yaml`) named by
  any other node's connection or `crontab_roles`; and on the partners'
  `postgres` node a `pg_hba.conf` line other than the GM's DO NOT TAMPER
  lines, a `reject`, or `host partners <the partners' roles> <address>
  scram-sha-256`, with `host all all all reject` last. On the partners'
  `api` node the endpoints' hosts are exactly the hostnames of the
  entries naming nodes, plus `owners`, never the node's own name; a
  hostname on an entry with `nodes: []` aliases nothing. A composed
  domain with a partner `data.sql` needs the partners' `postgres` node,
  unless `composition.yaml`'s `left_out:` names that partner's folder
  (then skipped when the scenario has none). **The owners alone** (spec
  D421): when no entry lists a scheduler or `api` node and a composed
  domain's `producers/partners/owners/` is not left out, the nodes named
  `partners-backend` (a `scheduler` node) and `partners-api` (an `api`
  node), each `no-access`, are the partners' shared nodes with no entry
  listing them (the entries list `[partners-db]`, the owners' `data.sql`
  needing it): `compose` puts the owners' route alone onto them, and the
  loader counts both among the third parties' nodes for every rule above
  (the bastion's routes and seed files, expected fixes, roles theirs
  alone, monitoring), `partners-api` answering under `owners` only.
  Either node missing, of another brick or not `no-access` is refused,
  naming it; any other partner folder composed then is refused as
  without the nodes. A purpose's `receiver` or `partner` still names a
  node an entry lists (the owners are no party).
- **Options** (`options:` on a node): a non-empty list of unique option
  names the node's brick declares (`[monitoring]` on `postgres` 0.5.0),
  off unless listed; `[]` is refused. Every node an exporter or another
  monitoring brick targets chooses `monitoring`: the targets are read from
  `postgres-exporter`'s `exporter.conf` (`DATA_SOURCE_URI`), `pgwatch`'s
  `sources.yaml` (each entry's `conn_str`, the URI form, only on an
  entry with `is_enabled: true`: pgwatch watches no other, an entry
  without the key included) and `health-check`'s `health.yaml`
  (`instances[].host`); a monitored standby's primary chooses it too; the
  gap is accepted only on the node of a fault instance whose fault plants
  it (`option_absent: monitoring`); a third party's node is never a
  target. A fault with `requires_option` targets a node choosing it, one
  with `option_absent` a node not choosing it, either an option the
  node's brick declares. `no-access` is accepted only on a brick listing
  it in `write_policies`.
- **The PL/pgSQL module** (v1.4 master spec 5, 6.2): a game carries it
  when a `postgres` node chooses `options: [plpgsql]` (beside any other
  option), on engine 19 only: the loader refuses the option on another
  engine and on a node pinning a `pair`; a `managed-db` server, engine
  19, may choose it. It brings the module material of the domains and
  purposes loaded on that node, the players' page's section on
  server-side code, and the precondition of the module's faults
  (`requires_option: plpgsql`). A node without it has none of the module
  material. The loader reads no copy the GM made, so these are checked
  by reading, both ways:
  - a copied domain's (`domain:`) `data/plpgsql.sql` is in the data file
    of the node holding the business, **right after the domain's
    `load.sql`** and before anything else, with no `\connect` of its
    own, exactly when that node chooses the option (a composed domain's
    is run by `load-data`: nothing to copy);
  - a purpose's database part's module `.sql` is in that part's node's
    data file, after the part's `data.sql`, its `\connect <database>`
    adapted with `data.sql`'s names; its runner part's `.yaml` is no
    seed file: its `jobs:` are in the runner's `jobs.yaml`, its
    `queries:` in its `queries.yaml` (composed: under
    `compose/<runner>/`), each `connection` one the runner's
    `schedule.yaml` has. Both exactly when the database part's node
    chooses the option;
  - two parts on one node share its data file, in this order: the
    domain's `schema.sql`, `load.sql`, `plpgsql.sql`, then each
    purpose's `data.sql` and `plpgsql.sql`;
  - the module jobs are among the starter pack's editable jobs where
    `jobs.yaml` is fixable, and, in a scenario played fake, have their
    key in the runner's `service-times.yaml`.
- **The exporter's database and function statistics** (v1.4 master spec
  10; every scenario with a `postgres-exporter` node, module or not):
  wherever the `grafana` node's `postgresql.json` has panels 6 and 7,
  every `postgres-exporter` Grafana draws has `FUNCTION_STATS=on` in its
  `exporter.conf`; a copy without the two panels leaves the key out.
  Function statistics are per database, so with the key on,
  `DATA_SOURCE_URI` names the database holding the customer's code (the
  one whose code runs most, of several), not `postgres`; that node's
  `pg_hba.conf` admits `monitoring` to it (`host <database> monitoring
  samenet scram-sha-256`, where a narrower line names `postgres`) and
  its data file creates `pg_stat_statements` in it, after the module
  file (the brick creates it in `postgres` only). A scenario keeping
  `postgres` accepts that panel 6 never shows the customer's functions,
  and `gm/notes.md` says so.
- **A standby** (`standby_of: <node>`): a `postgres` node whose primary is
  a `postgres` node that is no standby itself; the standby has no `data:`
  entry (cloned from its primary after the load) and its seed sets
  `hot_standby_feedback = on`; the primary's seed `pg_hba.conf` carries
  `host replication replicator samenet scram-sha-256` under its DO NOT
  TAMPER comment. The standby keeps the role `database`. A standby is no
  location: no `at:`, purpose part or governance location names it.
- **A vault** (`postgres`' parameters `vault_target` and
  `vault_credential`): checked as an `http` connection's target and
  credential are.
- **Created on a node** (`model.node_creates`, v0.5 capture W2 item 1):
  what a location, a crontab role or a governance reader may name is what
  the node's data file creates, plus each `at:` database a `domains:`
  entry places there and what its schema and load files create, plus, on
  the partners' `postgres` node, each composed domain's partner
  `data.sql` (a left-out partner's included), plus each `purposes:`
  entry's `ddl:` file whose part maps to that node (chunk 29b).
- **The data register** (`governance.register: player/data-register.md`):
  required of every scenario listing `domains:` (v0.4's released shop
  scenario is exempt until it is next revised; a test fixture, whose id
  starts `fixture-`, too, spec D434), allowed with `governance:` alone;
  one that has a register is checked in full, a fixture included. Its
  two files, `player/data-register.md` (the handout, mapped to the
  bastion's optional seed file `data-register.md`) and
  `gm/data-register.yaml` (the true register), are generated by the GM's
  [data-register](../data-register/SKILL.md) skill, never edited by
  hand, and regenerated rather than reconciled. The loader (capture W4
  item 1): recomputes every `generated_from:` digest (`sha256:<hex>` of
  each input's bytes: `scenario.yaml`, `composition.yaml`, the
  classification copy and the policy, the bastion's `partners.md` when
  mapped, `gm/answer-key.yaml`, and `catalog/domains/<id>/data/register.yaml`
  and `catalog/purposes/<id>/purpose.yaml` from the catalogue), every
  expected input listed and nothing else, refusing a stale register
  ("stale register: regenerate with the data-register skill", naming the
  file); checks the coverage (every `personal` and `customer-linked`
  column of the classification copy and the purposes' `classification:`
  in exactly one entry under its class; every fragment activity once,
  as an entry or an internal line; every `governance:` location in a
  `where` and every outbound flow's label as a `shared_with` `flow`;
  every `node/database` holding a classified table in a `where`; the
  index matching), a miss being a generation error; checks the handout
  exists and is mapped unless the answer key declares its absence (then
  neither); and each `register_diff:` item names an entry and one of its
  fields (`purpose`, `people`, `data`, `where`, `shared_with`,
  `kept_for`).
- **Answer key, from v0.5** (master spec 6.3): a register fault instance
  carries `register_diff:` (each item its `entry`, `field`, `true` value
  and `handed_out` value, or the one item `absent: true` for a register
  left out), its resolution *propose*, the corrected entry judged at the
  final answer; the key `true` is written bare (YAML reads it as the
  boolean) or quoted (`"true"`), never both in one item (spec D353);
  `register_diff:` is required on, and only on, the instance of a fault
  changing the bastion's `data-register.md`; a round-trip fault instance lists its `backlog:`, the
  requests it left stuck before the fix, a consequence the GM may credit
  the players for cleaning up, never a fault and never counted toward
  the fault cap; a fault on a component that is no layer of the players'
  (a ward display's firmware) states *report* as its resolution, judged
  at the final answer, never cleared during play; a sealed check may read
  a third party's side as evidence and judges the customer's side only,
  and no expected *fix* names a third party's node.

Consistency rules v0.6 adds (master spec 6.1, 6.2, 6.6, 6.9, 6.10, 7.6;
capture W1 items 4 and 5 of `specs/versions/v0.6/wave-log.md`), checked by
the loader too but the network overview's, which come with its checks:

- **The partners' page** (spec D486): each bastion maps `partners.md:
  player/partners.md` exactly when the scenario's `third_parties:` carry
  a `player_doc`. The loader refuses each direction and another path:
  "`nodes[<bastion>].seed_files.partners.md: missing: third parties carry
  a player_doc, but the bastion maps no partners.md`", "`the bastion maps
  partners.md, but no third party carries a player_doc`", "`<path>, not
  player/partners.md`".
- **An admitted incident** (`admitted:` on a fault instance, master spec
  7.6, spec D522): `by` names a `third_parties:` entry with a
  `player_doc` (the partner whose status page shows it); `title` and
  `text`, the partner's own words, non-empty; `from`, the incident's
  start, `T0` or `handover-<N>h` (hours only, as a planting moment is
  written), never before the instance's planting (`T0` lies
  `aging.minimum` before hand-over, at hand-over with no scheduler node);
  `until`, optional, after `from` and so before hand-over, absent while
  the incident is still ongoing at hand-over. Only a planted instance's
  incident shows; a fault on a partner without `admitted:` is one the
  partner does not admit. The UTC instants are render's.
- **Reserved routes**: a bastion's `web_routes` never names a route
  `docs`, `reports`, `status`, `console` or `panel` (the last two from
  v1.2), the web front's own paths (`model.RESERVED_WEB_ROUTES`).
- **A seed-file fault's declared lines** (`seed_changes[].lines`, spec
  D510, D521): for each fault instance whose definition's `seed_changes`
  item carries `lines:`, each line, its `{NAME}` placeholders replaced
  from the instance's parameters (else their defaults), is in the node's
  copy of the item's `file` (its `seed_files` entry; a folder entry, any
  file of the folder; `data`, the node's data file): a line of the copy,
  both stripped and their runs of blanks made one, equals it or
  continues it with a comment (`#` or `--` after a blank), anywhere in
  the file, so a comment above it or a moved line breaks nothing. The
  loader refuses a missing one, naming the instance, the line and the
  copy. A change without `lines:` stays the GM's to read: write the
  change into the copy and read it back against the `change:` and the
  `material:`.
- **Crontabs** (master spec 6.6): each entry of a crontab the GM writes
  has its description, one line in the customer's words, on the comment
  line directly above it, no blank line between; earlier comment lines
  are the file's own notes; an environment line (`PGPASSFILE=`) goes
  above the description, never between it and its entry. The overview's
  Background tasks read it.
- **The network overview** (master spec 6.2, 6.10, 8.4), checked once its
  checks are on: `gm/network-overview.yaml` generated with its digests
  current and covering every node, the handout present and mapped, no
  third party's node named, **Your access** and the header equal to the
  true overview's; `description:` on every customer node; `users:`
  shaped as above; `overview_diff:` on, and only on, a network-overview
  fault instance, a non-empty list of `{node, field, true, handed_out}`,
  one item per node and field changed, `field` one of `description`,
  `site`, `system`, `applications`, `sizing`, `databases`,
  `fed_and_used_by`, `uses`, `users`, `third_parties`, `tasks`,
  `backups`, or `entry` for a whole entry missing or invented (its `true`
  or `handed_out` then `absent`); never `access` nor the header, and no
  `{absent: true}` item: the page is never absent.
- **Fogbank Cloud's servers** (from v1.1, master spec 6.5, 6.6, 10.1,
  10.4; each failure a missing item, the scenario refused). A node is a
  server exactly when it declares `provider:` (`kind`, `type`,
  `storage.size` and `storage.class`; `parameters` and `extensions`
  optional, managed-db only). A scenario with none plays as before.
  - The scenario-level `provider:` (`account`, `budget.monthly` and
    `budget.currency`; `price_scale` and `period_start` optional) is
    present exactly when a node is a server; `budget.monthly` and
    `price_scale` are positive numbers, `period_start` a quoted
    `YYYY-MM-DD`.
  - `provider:` is refused on the bastion, on a third party's node and
    on a `no-access` node. `kind` is `vm` (any other customer node's
    brick) or `managed-db`: a `postgres` node at 0.6.0 or later, of role
    `database`, never a standby, `fixable` or `report-only`, keeping the
    brick's seed files (rendered read-only by the provider), with no
    `crontab` and no `write_overrides`.
  - `type` is a type of the ladder (`model.server_types()`, from
    `fogbank.ladder()`: `std.s` to `std.2xl`, `mem.s` to `mem.xl`);
    `storage.size` is a size, `storage.class` is `standard`.
  - **No `resources:`** on a server: both together are refused, naming
    the node; every other node keeps its `resources:` (refused when
    missing). The loader derives a server's: limits the type's CPU and
    memory, reservations the limits times the reservation ratio
    (`load_scenario(..., reservation_ratio=)`, `gmctl fit
    --reservation-ratio`, default 0.5), `reservations.disk` the brick's
    footprint (fit adds the growth over the aging), never the allocation.
  - A managed-db's `parameters` (`set`, may be `{}`; `pending`
    optional): every setting on the modifiable list of master spec 7.4
    (`model.modifiable_setting`; an extension's settings once it is
    listed in `extensions` or preloaded); `shared_preload_libraries` from
    `pg_stat_statements`, `pg_cron`, `pgaudit`, `auto_explain`, `plpgsql_check`; a formula
    uses `{memory}` (the type's memory in MB), `{cpu}`, numbers and `+ -
    * /` only, computed by `fogbank.evaluate`; every value, computed for
    the type, lies within the node's knob envelope unless a provider
    fault instance on the node plants that setting; `pending` names
    static settings only (`model.STATIC_SETTINGS`). Its `extensions` are
    on the allowlist (`pg_stat_statements`, `pg_cron`, `pgaudit`,
    `pg_buffercache`, `pgstattuple`, `pg_prewarm`, `plpgsql_check`).
  - **v1.3's replication settings and log rules** (master spec 6.1,
    6.4; capture W1 §1.2, §1.3), whatever the node's knobs:
    `fogbank.logical_replication` (the switch, static: `set` or
    `pending`) is `on` or `off`; `max_slot_wal_keep_size` (`set` only)
    a size with a unit (`kB`, `MB`, `GB`, `TB`) from `64MB` to the
    server's `storage.size`, never `-1`;
    `idle_replication_slot_timeout` (`set` only) a time with a unit
    (`s`, `min`, `h`, `d`) from `1h` to `7d`, on engine 18 or later
    (`model.replication_setting_problem`); a `log_line_prefix` keeps a
    timestamp (`%m` or `%t`) and the user (`%u`)
    (`model.log_prefix_problem`); and when the switch is on in `set` or
    `pending`, `log_min_messages` is at most `log`, in `set` and in the
    seed `postgresql.conf` alike (`model.log_min_messages_problem`).
  - A provider fault's instance (`injection.kind: provider`) is on a
    server, and its parameters restate the node's fields: `type` its
    `provider.type`, `size` its `provider.storage.size`, `kind` its
    `provider.kind`; `setting` and `value` an entry of
    `provider.parameters.pending` (stage `state`) or `.set` (stage
    `seed`). Other parameters (a target type, a job) are the fault's own.
  - The answer key: `expected_types` exactly on a `capacity` fault
    instance expecting fix (an issue covering it expects fix, or the
    fault lists fix and the node is fixable), a non-empty list of types
    of the ladder (gmctl fit checks each fits at set-up); `saving`
    exactly on a `cost` fault instance, a positive number, the monthly
    saving after `price_scale`; a `console:<page>` evidence location only
    in a scenario with servers, its page one of master spec 8.2's.
- **The control panel** (v1.2, optional; master spec 6.3 to 6.5, 6.9;
  capture W1 §3): `scenario.yaml`'s top-level `panel:` holds the
  customer's `teams` (id -> in-world name), optionally `states`
  (`initial` and the display `names`), templates under `use:` and the
  scenario's own `buttons:`; `tools/gm/panelspec.py` expands it, and is
  the only code reading it. The loader checks that:
  - every button's `team` is declared; ids are unique, a template's
    named `<template>-<button>` (`cutover-stop`);
  - every field is one of 6.3's (`label`, `description`, at most one
    `choice` (`name`, `label`, `values` a list or a computed token,
    `last-<n>-months`, `-weeks`, `-years` with n from 1 to 24, `jobs`,
    `jobs:<node>`), `valid_in`, `moves_to`, `repeatable`, `confirm`,
    `actions`, `delay` (`<n>s` or `<n>m`), `ack` (`running`, `done`,
    `failed`; `{time}` and `{<choice>}` the only placeholders));
  - every action is in the catalogue (6.4) and its arguments name
    existing scheduler nodes, `<node>/<job>`s of their `jobs.yaml` and
    release folders (`releases/<release>/<node>/`, each holding a
    `queries.yaml`); `{<choice>}` names the button's choice;
  - every state is declared, and reached from `initial` through the
    buttons' `valid_in` and `moves_to`; `initial` is set when there are
    states;
  - `cutover` (6.5): `team`, `apps` (scheduler nodes), `source` and
    `target` (`{node, label}`, the same node for an in-place upgrade),
    optional `maintenance` (`refuse`, `hold`), `releases` (`legacy`,
    `new`), `held_jobs`, `override` (per button, a field replaced whole
    or `{drop: true}`; the template's states no remaining button names
    go with it), and from v1.3 `credentials` (`true` or `false`, the
    default; master spec 7, capture W1 §1.4): `true` adds
    `cutover-password` after Stop, running `set-app-password <apps>
    <target>`, repeatable, valid in `not-started`, `frozen` and
    `stopped` as far as those remain reached, and is refused when the
    target is the source; `override.password` only with it. Without it
    the buttons are v1.2's exactly. Its descriptions are the player text
    of `control-panel-player.md` Part 2;
  - `set-app-password <apps> <node>` (v1.3) is checked as
    `repoint-apps`: at least one application, each a scheduler node
    with a database connection, the last argument a node of the
    topology, no option.
  The answer key's `panel:` is keyed by declared buttons only, each with
  optional `valid_when`, `expected` (a map) and `judged`. A `valid_when`
  check is a path under `gm/`, or `{script: <path under gm/>, on:
  <node>}`; a bare path runs on the `to.node` of the change whose
  `panel_path` holds the button, else on the scenario's only `postgres`
  node, and is refused with neither (capture W2 §11). The check runs as
  root on its node before the actions, 20 s, recorded, never blocking.
  A scenario with a panel maps its page, `panel.md: player/panel.md`, in
  the bastion's `seed_files`; the loader refuses it otherwise. The
  players' page and its spoiler lint are the `control-panel` skill's
  (6.8).
- **Changes** (v1.2, optional; master spec 7.1, 7.3; capture W1 §4): each
  entry of the answer key's `changes:` has a unique `id`, the `issue` it
  answers (expecting `change`, or `propose` for a plan-only change),
  `kind` (`pg-major-upgrade`, `schema-mapping`, `replication-setup`,
  `provider-move`),
  `from` and `to` (`{node, engine}`, the node's pinned engine or its
  pair; absent only on a plan-only change), non-empty
  `methods_accepted`, optional `constraints` (`window` in
  `handover+<N>m`, `downtime` with `budget`, `best` in seconds (or
  `<n>s`, `<n>m`) and its scheduler `producers`, `data_loss: none`,
  `keep`), `end_state` (sealed check entries, each `script` a file under
  `gm/`; empty only on a plan-only change), optional `panel_path`
  (declared buttons), `deliverables` (a non-empty subset of `plan`,
  `rollback`, `execution-report`, `open-questions`) and `acceptable` (as
  an instance's; `proposal` on a plan-only change). A `schema-mapping`
  change needs `mapping/v1.yaml`; the mapping sources are
  `mapping/v<n>.yaml`, numbered from 1 without a gap, each a map, from
  which the players' Markdown handouts are rendered (master spec 8.3).
  - **A `provider-move`** (v1.3 master spec 9.1, 12; capture W1 §1.1):
    with both ends present, each a `postgres` node, exactly one a
    `managed-db` server and the other self-managed (no `provider:`, or
    a `vm`), so the move goes `into` or `out` of managed (a plan-only
    move may omit both); each of `methods_accepted` one of
    `dump-restore`, `logical`, `blue-green`; optional `egress`, only on a
    move leaving Fogbank (from a Fogbank server to a node with no
    `provider:`), exactly `volume_gib` (a positive number), `estimate`
    (a number, 0 or more, after `price_scale`) and `waiver` (`eligible`
    or `not-eligible`); `retirement` among the `deliverables` only when
    `from.node` is a Fogbank server. On a move out of managed, `keep`'s
    entries `backups` and `monitoring` are the ones its check reads.
    Every change entry loads with `egress` and `direction` (`into`,
    `out`, or null but on a `provider-move` with both ends).
  - **A check entry's `expect:`** (v1.3, capture W2 §2.10, spec D876):
    optional on any change check, a mapping, the check's own
    expectation; the loader refuses one that is not a mapping and reads
    nothing else of it, and each `move-*.sh` script checks its own keys
    (exit 2 naming a missing one). The scenario document lists every
    `expect:` under the end-state table.
  - **A provider move is complete** (v1.3 master spec 9.4; capture W3
    §3.2, spec D880 to D882; the `game-master-setup` skill's "A provider
    move" gives the steps). The loader does not hold these rules; the
    scenario document's Changes section prints a **Missing for a move**
    line naming the missing `move-*.sh` checks, `keep` words and
    `cutover-password`, and a scenario ready to deploy prints none. Flag
    each one missing:
    - **the ends**: one `managed-db` server (engine 17 or later) and one
      self-managed `postgres` node, both in the topology, the target
      pre-provisioned (empty but for what the story puts there; a
      Fogbank target billed the whole period, its budget line checked);
    - **the end state**: `move-roles.sh` and `move-ownership.sh` in
      both directions; out of managed also `move-no-slot.sh`,
      `move-no-role.sh`, `move-within-bounds.sh` (each `on:` the source),
      `move-backups.sh` and `move-monitoring.sh`; `move-settings.sh`,
      `move-extensions.sh`, and `move-jobs-scheduler.sh` (into) or
      `move-jobs-cron.sh` (out) whenever the source has a tuned setting,
      an extension or a job to carry; each with its `expect:` from the
      story; a fault's planted slot the players may keep in
      `move-no-slot.sh`'s `expect.except`;
    - **out of managed**: `keep` naming `backups` and `monitoring`, and a
      monitoring node and the target's crontab to meet them; the
      `cutover` template with `credentials: true`, and a non-empty
      `panel_path` holding `cutover-password` before `cutover-start`;
      the applications' passwords on no handout;
    - **the switch**: not named (off) in the source's parameter set at
      the hand-over unless the story turned it on (then `on` in `set`,
      `log_min_messages` at `log` or below); never named on a managed
      target; `pg-logical-slot-retained` on a managed source needs it
      `on` in `set`, so that fault and the switch-off trap are never on
      one source;
    - **egress**, on a move leaving Fogbank: the story states the
      database's size and daily change volume; `volume_gib` the size
      plus the change stream over the longest accepted method's sync, the
      stream under a fifth of the size; `estimate` the document's rate's
      figure to the cent; `waiver: eligible` only when every Fogbank
      server is the source of a move leaving Fogbank and the story closes
      the account within 60 days;
    - **retirement**, on a Fogbank source: `retirement` in
      `deliverables`, the source keeping its planted type (the saving
      judged is its monthly bill at that type);
    - **the location row**: only with a scenario-only fault definition
      of its own and its planted test; else no foreign site in the story.
  - **The downtime's two optional keys** (capture W3 §15.3, spec D797,
    D812): `constraints.downtime.consumers`, a non-empty list of
    scheduler nodes whose reads are measured (absent: the read figure is
    not measured), and `degraded_p99_ms`, a positive number of
    milliseconds above which a minute of a producer's calls counts as
    degraded (absent: the degraded minutes are listed for the GM, not
    judged). The budget judges the write figure alone, the largest
    producer's.
  - **The standard change checks** (capture W3 §15.2, spec D812):
    `checks/change/` at the repository's root holds `engine.sh`,
    `rows-match.sh`, `sequences-ahead.sh`, `extensions.sh`,
    `standby-streams.sh`, `apps-on-target.sh` and
    `old-node-no-writes.sh`, reading the change's variables
    (`CHANGE_ID`, `CHANGE_KIND`, `CHANGE_FROM_NODE`,
    `CHANGE_FROM_ENGINE`, `CHANGE_TO_NODE`, `CHANGE_TO_ENGINE`,
    `CHANGE_EXPECTED`, `CHANGE_STOPPED_AT`); a scenario copies the ones
    it uses into its `gm/checks/`, as `end_state` paths are under `gm/`.
    The budget is no script. From v1.3 (capture W2 §2.10) it also holds
    the move's checks, each reading its entry's `expect:` and the move's
    variables (`CHANGE_DIRECTION`, `CHANGE_KEEP`, `CHANGE_CHECK_EXPECT`,
    `CHANGE_HANDOVER_AT`, `CHANGE_SWITCH_SPANS`, `CHANGE_SET_BREACHES`,
    `CHANGE_LOG_PREFIXES`): on `to.node`, `move-roles.sh` (`{roles,
    within}`), `move-ownership.sh` (`{databases, owners}`),
    `move-settings.sh` (`{settings}`), `move-extensions.sh`
    (`{extensions: [{name, database, or}]}`), `move-jobs-cron.sh`
    (`{jobs: [{runs}]}`), `move-backups.sh` and `move-monitoring.sh`
    (`{roles}`, optional; both "not required" when `keep` lacks the
    word); `move-jobs-scheduler.sh` `on:` a scheduler node (`{jobs:
    [{runs}]}`); `on:` the source, refusing anywhere else,
    `move-no-slot.sh` (`{except}`, optional), `move-no-role.sh` and
    `move-within-bounds.sh` (out of managed only; it reads stderr-format
    logs only, and a physical command's line no prefix in force can read
    is an error, never a pass). Their limits, which a scenario designs
    around (each script's header says more):
    - `old-node-no-writes.sh` runs only with `on: <the change's
      from.node>` in its `end_state` entry, and refuses anywhere else;
      it counts any write on the old node, a replication back into it
      (a rollback path) included: a scenario that keeps one writes its
      own check;
    - `rows-match.sh` orders each table's checksums by
      `CHANGE_EXPECTED`'s `key` (spec D809), the reference migration's;
    - `apps-on-target.sh` counts the network sessions, other than the
      check role's, whose `application_name` is set and is not a client
      tool's: the scenario's applications set one (a scheduler does);
    - `extensions.sh`, `sequences-ahead.sh` and `old-node-no-writes.sh`
      read every database taking connections on the node, and
      `rows-match.sh` the one holding every target table: a database the
      change leaves alone counts too.
  - **The mapping source** (capture W3 §16.1, spec D797), from
    [templates/mapping.yaml](templates/mapping.yaml): the players'
    columns of each row (`old_field`, `old_type`, `new_field`,
    `new_type`, `notes`) under `tables.<legacy table>.rows`, with the
    table's `new_table` (`<schema.table>`, or `null` when dropped), plus
    the GM-only keys, never rendered: `databases` (`{from, to}`, the
    legacy and target databases), a table's `key` (the checksums'
    order, default the target's primary key), a row's `sql` (its
    expression over the legacy row, default `<old_field>::<new_type>`)
    and `added_tables` (a target table with no legacy one, its `key` and
    rows, each with its `sql`). `gmctl mapping render <scenario>` writes
    each source's handout at design, v1 to `player/mapping-v1.md`, each
    later one to `player/scheduled/mapping-v<n>.md`, delivered by a
    scheduled handout; never edited by hand, each ends with its source's
    digest, and the loader refuses a stale one. A scenario with mapping
    sources maps `mapping-v1.md: player/mapping-v1.md` in its bastion's
    `seed_files` (spec D806); the schemas, `legacy-schema.sql:
    player/legacy-schema.sql` and `target-schema.sql:
    player/target-schema.sql`, are optional seed files of `bastion`
    0.10.0, in the players' home only.
- **Scheduled deliveries** (v1.2, optional; master spec 7.5; capture W1
  §5): `scheduled:` holds `handouts` (`id`, `at`, `file` in the scenario
  folder outside `gm/`, `name` delivered as `~player/<name>` and no
  other delivery's, `announce`) and `releases` (`id`, `at`, `apps`
  scheduler nodes, `release` with a folder per app); ids unique, `at`
  written `handover+<N>m` (spec D778) and within the session.

### The scheduler's files (v0.3 master spec 7.1, v0.4 master spec 7.1)

A scheduler node's `queries.yaml`, `builders/`, from v0.4 `scripts/`,
`schedule.yaml` and `jobs.yaml`, under `nodes/<node>/`, in scenario time.
Start from
[templates/queries.yaml](templates/queries.yaml),
[templates/schedule.yaml](templates/schedule.yaml) and
[templates/jobs.yaml](templates/jobs.yaml); the forms 7.1 leaves open are
capture W1's (item 7) and spec D168, those v0.4 adds capture W1's of
`specs/versions/v0.4/wave-log.md` (items 0 and 7) and spec D219, those
v0.5 adds (`scheduler` 0.3.0: the HTTP driver, the call, the weighted
`choice`) capture W1's of `specs/versions/v0.5/wave-log.md` (items 3 and
4). The loader checks, and a failure is a missing item:

- **Every key named exists**: each stream's `key`, each job's `key` and
  each timeline change's `set.key` is a key of the node's `queries.yaml`.
  A script key is named by a job only, never by a stream or a timeline
  change's `set.key` (a script runs only as a job).
- **The repository**: a key is `[a-z0-9][a-z0-9._-]*` and maps to one
  form: a query (`sql`, optional `params`, optional `transaction`), a pool
  (a non-empty list of queries, each with an optional positive `weight`),
  a sequence (`steps`, a non-empty list of `{sql, params}`, optional
  `transaction`), a builder (`builder: builders/<file>:<function>`,
  optional `options` map) or, from v0.4 (`scheduler` 0.2.0), a script
  (`script: scripts/<file>:<function>`, optional `options` map) or, from v0.5 (`scheduler` 0.3.0), a call
  (`call: "<METHOD> <path>"`, the method `GET`, `POST`, `PUT`, `PATCH` or
  `DELETE`, the path absolute, its `%(name)s` filled from `params`;
  optional `params`, those not in the path the JSON body's fields, the
  query string's for `GET` and `DELETE`; optional `builder` returning the
  JSON body, with `options`, `params` then holding only the path's names).
  A call key runs only on an `http` connection, a query, pool, sequence or
  builder key only on a SQL one; no pool, sequence or transaction of
  calls. Parameters come from generators, one key each:
  `{int: [lo, hi]}`, `{decimal: [lo, hi, places]}`, `{choice: [..]}`,
  from v0.5 the weighted `{choice: {v1: 3, v2: 1}}` (weights positive
  integers, relative; values scalars),
  `{sequence: [start, step]}`, `{now: utc}`. A `transaction` has an
  `isolation` (`read committed`, `repeatable read`, `serializable`) and an
  optional `hold` (a duration).
- **Builders**: the file is in the node's `builders/` seed folder (files
  only, named `[A-Za-z0-9_][A-Za-z0-9_.-]*`) and defines the function at
  its top level; the loader parses it, never runs it.
- **Transformer scripts** (v0.4 master spec 7.1): the file is in the
  node's `scripts/` seed folder, under the same naming, and defines the
  function at its top level; it is called as `<function>(conns, options,
  log)`, `conns` mapping each of its job's connection names to an open
  psycopg connection (autocommit off), commits what it means to commit
  and returns the number of rows it wrote; it imports only the standard
  library, psycopg 3 and PyYAML, and holds no password. A purpose's
  runner is a node of role `transformer`, sized for what its scripts move
  in one run.
- **Connections**: the driver is a known one (`sql/postgresql`, from
  v0.5 `http`). A `sql/postgresql` connection's target is
  `<node>:<port>/<database>` on a node of the topology; its role
  is an application role (`[a-z_][a-z0-9_]{0,40}`, never `postgres`,
  `dba`, `monitoring`, `gm_check`, `pgbouncer_lookup`, `replicator` or
  `pg_*`); its pool is `{size: N}` or `{per-call: true}`. An `http`
  connection (v0.5) has a target `<host>:<port>` (a node, or a third
  party's hostname or `owners`: an alias on the partners' `api` node;
  port 8000 on an `api` node or an alias), an optional `credential`
  (`[a-z][a-z0-9_]{0,62}`, never `public`, the game's secret
  `http_<credential>`; absent for a public endpoint), a
  `pool`, a positive integer (kept-alive connections), an optional
  `timeout` (`<n>s`, 1 to 60, default `10s`), and no `role` and no
  database. No password or credential value is ever written: render
  generates one secret per role and per credential. A script job's
  `connections:` may name an `http` connection, which its script gets as
  an HTTP client (`get`, `post`); a job's one `connection:` never names an
  `http` connection nor runs a call key, and a stream (with its timeline
  changes) runs a call key only on an `http` connection, any other key
  only on a SQL one.
- **Streams**: a `rate` `<number>/s|min|h`, `arrivals` `poisson` or
  `even`, an optional `shape` of the schedule, an optional `concurrency`;
  a stream is known by its initial key, unique on the node. From v0.4
  `streams` may be `[]`: a node with fixed-time operations only (a
  transformer).
- **Shapes cover the 24 hours**: `hours` maps quoted `"HH"` or `"HH-HH"`
  (never wrapping) to a multiplier at least 0, covering 00 to 23 exactly
  once; a weekly shape's `days` (`mon` to `sun`, alone or as ranges, never
  wrapping) cover the week exactly once, each with its `hours`.
- **Timeline changes**: `at` is `T0` or `handover-<N>h`, before hand-over
  and no further before it than `aging.minimum`; `stream` names a stream
  by its initial key; `set` changes its `key`, `rate` or `connection`.
- **Jobs**: a unique `name`, a `key`, exactly one of `connection` (a
  connection of the node's schedule; every key but a script's) and, from
  v0.4, `connections` (a script key's job: a non-empty map from the
  script's connection names, `[a-z][a-z0-9_]*`, `source` and `target` by
  convention, to connections of the schedule), and `at`, a quoted 5-field
  cron in the subset render can shift (minute any numeric form; hour `*`,
  or from v0.4 a comma list of `n`, `a-b` (never wrapping), `*/s` or
  `a-b/s` within 0-23; day of month and month `*`; day of week `*` or a
  number or list 0-6, only with a single-number hour). A purpose job's
  `cadence` and a seeded crontab's entries use the same subset. Never
  `timezone:`. A `timezone_offset: <N>`, a
  non-zero whole number of hours from the customer's zone, only on a node
  where a fault instance's seed change edits `jobs.yaml` (the
  wrong-time-zone fault, D168).
- No other key in `schedule.yaml`: the game's seed is render's.

### Brick (master spec 7)

Every key of [templates/brick.yaml](templates/brick.yaml) except the
commented-out ones; and the folder: `Dockerfile`, `validator/`,
`docs/player.md`, `docs/gm.md`, and `companion/` when `companion` is set.
The image name is registry-qualified; the brick names no Swarm-only
feature. In particular (v0.2 master spec 6.1, v0.3 master spec 6.4,
v0.4 master spec 6.4, v0.6 master spec 6.4):

- **Base** (`base:`, required from v0.6, master spec 6.4, 6.9; capture W1
  item 1): the image's operating system, a map of exactly `os` and
  `version`, both non-empty strings, `version` quoted (`{os: Debian
  GNU/Linux, version: "13"}`; an unquoted `13` is refused), as the image's
  `/etc/os-release` has `NAME` and `VERSION_ID`, which the brick's stack
  test checks with `tools/brick-test/check-base.sh`. The network overview's
  **System** reads `<os> <version>`.
- **Engines** (v1.2 master spec 5.2; capture W1 §1.1): a brick serving
  several majors declares `engines:`, one entry per engine (`engine`,
  `minor`, `status`, `upstream_eol`, `source` with its `kind` and its
  `packages` keyed by Dockerfile build argument, `image_suffix`,
  `built`, `knobs`, `settings_removed_after`, `pair_with`, `managed`,
  `notes`, and an optional `build: {dockerfile}`), and
  `technology.default_engine` instead of `technology.version`. Exactly
  one entry is `current`, built, and it is the default; the others are
  `supported`, `legacy` or `retired`. Engine ids are quoted dotted
  numbers, unique, as are the suffixes. A volume path may hold
  `{engine}`, replaced by the node's engine; such a volume also
  declares `pair_path` (capture W3 §14.2) when one of the brick's
  engines has a non-empty `pair_with`: a path without `{engine}`
  (`postgres` 0.7.0: `/var/lib/postgresql`) where a pair node mounts it
  instead, each engine's cluster in its `<engine>/data`. A brick without `engines:`
  keeps `technology.version`, its one implicit engine. One brick
  version covers all its engines: adding one bumps the brick.
- **Roles**: each one of the closed list `bastion`, `producer`, `queue`,
  `database`, `pooler` (PgBouncer), `transformer`, `consumer`,
  `monitoring`, `backup`, `api`. A scenario node's `role` is one of its brick's.
  `transformer` is, from v0.4, a `scheduler` 0.2.0 node running a
  purpose's jobs (v0.4 master spec 7.1); `api`, from v0.5, the `api`
  brick's role (spec D349).
- **Options** (`options:`, optional, from v0.5 master spec 6.5, 6.8): each
  option's `name`, what it `brings` (`secrets`, declared under `secrets:`
  where their path, owner and mode stay, mounted only on a node choosing
  it; `roles`, created at initdb only there) and its `docs`, a section
  `docs/gm.md#option-<name>`, the level-3 heading "Option `<name>`" under
  Configuration. `postgres` 0.5.0 declares one, `monitoring`; 0.7.0 adds
  `standby_build` beside it, the node the players may rebuild as a copy
  of another server through `gm-pg-basebackup` (brings nothing).
- **`no-access`** (v0.5 master spec 6.5, 10.2): listed in
  `write_policies` by every brick that may serve a third party (`api`,
  `scheduler`, `postgres`); its entrypoint then creates no `player`
  account and no `sudo` wrappers.
- **The `api` brick's seed files** (v0.5, capture W1 item 5): `api.yaml`
  ([templates/api.yaml](templates/api.yaml)) and the directory entries
  `routes/` and `db/`, mapped by `seed.paths`; `writable_paths`
  `/srv/api/db` and `/home/player`, the routes and `api.yaml` protected.
  A node's `api.yaml` holds the keys a fragment may hold, at least one
  endpoint, each served by `routes/<name>.py` and `db/<name>.py` of the
  node's seed folders; on a node in the players' scope its hosts are its
  own name only; its credentials are never `public`; its connections are
  checked as a schedule's (an `sql/postgresql` role never a reserved one).
- **Footprint**: the shape of a scenario node's `resources`, `limits`
  (`cpu`, `memory`) and `reservations` (`cpu`, `memory`, `disk`, at rest),
  the default the GM starts from when it sizes a scenario, plus
  `disk_growth_per_hour`: the volumes' growth per hour of aging and of
  game, as measured (a provisional estimate says so in a comment until it
  is measured), `0` when nothing grows, so `fit` scales the disk to the
  scenario's aging. It excludes any material other bricks mount into this
  one.
- **Writable paths** (`writable_paths`): the paths `player` may change on
  a fixable node, and the only paths a report-only node's
  `write_overrides` may name, each written exactly as there. A path is
  fixable on a node when the node's policy is `fixable`, or it equals an
  override, or it lies under an overridden directory. `/home/player`
  stays writable under every policy.
- **Seed paths** (`seed.paths`): every `seed.files` entry mapped to its
  live in-container path, so a *fix* resolution of a seed-file fault can
  be checked against the policy of the file it changes. An entry ending
  in `/` (`builders/`, `scripts/`) is a directory: optional in a
  scenario's `seed_files`, mapped to a folder of files there, and to a
  directory in `seed.paths`. `seed.modes` gives a seed file a config mode
  other than `"0444"` (the scheduler's `schedule.yaml`, `"0400"`).
- **Optional seed files** (`seed.optional`, from v0.4, capture W1 item
  4): the seed files a node may leave out of its `seed_files`, each a
  plain entry of `seed.files`, never one ending in `/` (a directory entry
  is optional already, and listing it is refused as redundant). A node's
  `seed_files` maps every entry of `seed.files` but the directory entries
  and those in `seed.optional`; render mounts only what it maps, and the
  brick tells an optional file left out by its absence under `seed.dir`.
  `postgres` 0.4.0's `crontab` is the first, the bastion's
  `data-policy.md` the second (v0.4 master spec 6.4).
- **Report tools** (`report_tools`, optional): the report generators
  players run on the node (`pgbadger` on `postgres`); a fault's evidence
  may name `report:<tool>` only for one of the target brick's.
- **Snapshot** (`snapshot:`, optional): per volume, how the hand-over
  snapshot copies it: `pg_basebackup` (the database's data, online; at
  most one per brick, which then ships `gm-snapshot-db`), `copy` (a plain
  copy while the node runs, for seeded, append-only or whole-file-rewritten
  files) or `stop` (a brief s6 stop of the brick's services, never a
  Swarm scale to zero). When present it names every volume but the one at
  `/run`, once; absent, every volume but `/run` is copied by `stop`. `/run`
  is never copied.
- **No fault list**: `brick.yaml` names no fault; which faults a brick
  hosts is stated only by each fault's `applies_to` (D59).
- **Interfaces**: `provides` and `consumes`, each entry with `name`,
  `protocol` and `port`. A provided interface with `web_path` is a web
  interface the bastion's web front publishes, at `/<route>/`, its fixed
  path.
- **Parameters**: a scalar unless `shape` says `node-map` (node name to
  `default` or a list of the node's brick's `processes`) or `web-routes`
  (route name to `"node:port"`).
- **Secrets**: each with its `kind`, `password` (with `handed_over: true`
  for one players type) or `key-pair` (with its `pair` and the `half`,
  `private` or `public`, mounted), and optionally `only_with_role`
  (generated and mounted only when a node of the topology has that role)
  and `only_with_provider_kind` (`vm` or `managed-db`: generated, mounted
  and handed over only when a node of the scenario is a Fogbank server
  of that kind; with both keys, both must hold; v1.1 capture W2 §8).
  A name two bricks declare is one secret and both declare it alike
  (`kind`, `handed_over`, `pair`, `half`).
- **Mounted companion material** (`companion.mounted`), for each item: its
  `files` (each `source` under `companion/`, an absolute `target` in the
  receiving node, a `mode` with no write bit: root-owned, read-only); the
  `parameter` listing the receiving nodes (a `node-map` parameter of this
  brick, set on its own node in the scenario); the `node_config` the
  renderer writes per node; the `footprint` it adds to each receiving
  node; what a receiving image must provide (`requires`: an s6-overlay
  version prefix and the commands used, by name).
- **Receiving bricks** (`receives`): an image that accepts mounted
  material declares the s6-overlay version its Dockerfile installs and
  the commands available, from the vocabulary in the template; its
  `docs/gm.md` says so under Connections. A topology is refused when a
  receiving node's brick does not meet the `requires` of the mounting
  brick's pinned version.

`docs/gm.md` (D56; `specs/formats.md`, "`docs/gm.md` must contain";
template [templates/brick-gm.md](templates/brick-gm.md)) has one level-2
heading per required section, with these exact names, in this order:
`## Purpose`, `## Placement`, `## Configuration`, `## Connections`,
`## Access`, `## Footprint`, `## Supported faults`, `## Checks`,
`## Known limits`. A brick may add its own sections, as subsections of a
required one or after `## Known limits`. A brick running scheduled jobs on
its own node (from v0.4, `postgres` 0.4.0: `pg_cron` and the cron daemon,
v0.4 master spec 7.2) gives each job kind a section of its own after
`## Known limits`, and `docs/player.md` one of the same name: what it is,
how a scenario turns it on, its cost, what players see and change, the
faults it allows. Refuse the brick, and so every scenario that uses it,
when:

- one of the nine headings is missing, renamed or out of order;
- one of them is empty (a section that does not apply says so in a
  sentence, with the reason);
- it disagrees with `brick.yaml`: a parameter, knob, interface or
  footprint figure that does not match the declaration, or one that
  `brick.yaml` lacks (footprint: limits and reservations, D84, and the
  growth per hour); the write policies (and, under report-only, what
  `write_overrides` may make fixable) belong under Access, and the
  snapshot methods, with the brief stop where the brick has one, in a
  level-3 `### Snapshot` under Footprint (capture W1 item 5);
- it disagrees with the faults' `applies_to` (D59, D62): a fault listed as
  supported whose `applies_to` does not name this brick and version, or a
  **catalog** fault whose `applies_to` does that is not listed (a fault
  in a scenario's own `faults/` is the scenario's and is not listed);
- it states placement or connections in a platform's own syntax rather
  than as requirements (one per node, on the same host as a given node,
  sharing a network with it).

### Fault (master spec 8)

Every key of [templates/fault.yaml](templates/fault.yaml), with
`seed_changes` for a seed-file fault, `scripts` for a state fault and
`parameter_changes` for a parameter fault (none of them for a topology
or a provider fault), and an `acceptance` entry for
each kind in `resolutions`; and the folder: `inject/` (when it has
material), `checks/fixed.sh`, `checks/probe.md`, `gm.md`. Scripts follow
the contracts in [templates/layouts.md](templates/layouts.md). In
particular (v0.2 master spec 6.4, v0.3 master spec 6.3 and 6.5, v0.4
master spec 6.3 and 6.5):

- **Engine range** (`applies_to.bricks[].engines`, optional, v1.2 master
  spec 5.4): a list of engines (`["13", "14"]`) or comparisons joined by
  commas (`">=15"`, `"<15"`, `">=13,<17"`; `>=`, `>`, `<=`, `<`,
  `==`); absent, every engine of those versions. A fault reading a
  newer engine's feature declares its range; a legacy-only fault
  `"<15"` and the like.
- **A required option** (`requires_option:`): the instance's node must
  choose it, or the loader refuses the instance. The PL/pgSQL module's
  faults declare `requires_option: plpgsql`, engines 19 and up
  (`applies_to.bricks[].engines: ">=19"`); no other field marks them.
  Their families are `security` and, for a purpose's load that loses
  lines, `data-integrity`.
- **Family** (`family`): free text. From v0.4 a purpose fault is
  `data-flow` (duplicates, dropped records) or `rules` (a wrong zone, a
  wrong segment), and a governance or credential fault is `security`,
  its id `governance-<what>` or `security-<what>`. From v1.1 a Fogbank
  fault is `capacity`, `cost` or `managed` (master spec 10.5).
- **A fault the provider plants** (`injection.kind: provider`, from v1.1
  master spec 10.3): planted at render by its server's `provider:`
  fields, as a topology fault is by the topology; `stage: seed` for a
  type or an allocation, `stage: state` for a parameter set's `pending`
  settings, which the provider applies at T0; no `seed_changes`,
  `scripts` or `parameter_changes`; `gmctl inject` runs nothing for it.
  Its parameters restate the planted values (`type`, `size`, `kind`,
  `setting` and `value`), which the loader checks against the node.
  Its sealed check never reads the provider's files: `gmctl check` reads
  the server's `fogbank.type` label and the current
  `provider-events.yaml` and `provider-usage.yaml` on the GM side and
  hands the check their figures (capture W3 §10.2, spec D714):
  `CHECK_SERVER_TYPE` (the label), `CHECK_SERVER_TYPE_SINCE` (the UTC
  instant of the server's last type change, empty for none),
  `CHECK_LADDER` (`<name>:<cpu>:<memory MiB>` per type, in ladder order),
  `CHECK_EXPECTED_TYPES` (the answer key's `expected_types`, when it has
  them), and over the counted hours (the server's closed hours at its
  current type ending after that change) `CHECK_USE_HOURS`,
  `CHECK_USE_CPU_PEAK`, `CHECK_USE_MEMORY_PEAK` (shares of the type,
  empty with no hour), `CHECK_USE_OOM_KILLS` and `CHECK_USE_NEXT_SECONDS`
  (seconds until the current hour's record lands). "T or larger" than E
  is at least E's CPU and memory, "at most" X at most X's both. A check
  judging runs has its `CHECK_SINCE` raised to the type's change. A
  label `gmctl check` cannot read, or one its last event contradicts, is
  the instance's error. On a managed-db the check reads `pg_settings`
  through the check helper.
- **A sealed check on another node** (`sealed_check: {"on": <parameter>}`,
  the key quoted, as YAML reads a bare `on` as `true`; from v1.1,
  capture W3 §10.6, spec D715): as a script item's `on`, a
  required parameter of the fault whose value in the instance names a
  node of the topology running a brick the fault's `applies_to` names;
  `gmctl check` runs the check there, as `run_as`, and refuses a game
  without that node before anything runs. A capacity check judging a
  job's runs uses it to run on the scheduler that runs the job, its
  `CHECK_SERVER_*` and `CHECK_USE_*` figures still the server's.
- **A network-overview fault** (family `documentation`, from v0.6 master
  spec 6.3): its id `docs-overview-<what>`, a `seed-file` fault on the
  bastion alone (`applies_to` names `bastion` only) whose `seed_changes`
  name `network-overview.md`, the handout, and nothing else; the
  network-overview skill writes the changed handout, the system is
  untouched, and each instance's answer-key entry carries
  `overview_diff:`. The loader refuses the family without the id, the id
  or such a change without the family, and any other change.
- **Fake aging** (`aging.fake`, from v0.6 master spec 6.3, 6.9, 9.5):
  absent, the fault is not assessed, and refused in a fake game.
  `support` (`supported`; `tail-only`, genuine only in the real tail after
  the restart; `real-only`, which fake aging cannot show) and `reason`
  (one sentence) required; `tail_minimum` (a duration) and `tail_covers`
  (quoted `"HH:MM"` scenario-time instants the tail must hold) only on a
  `tail-only` fault, which gives at least one of them or `plant_in:
  tail`; `plant_in` `any` (the default) or `tail`; `fill.emulate`, what
  the fill imitates (absent, nothing). `gm.md` gains a "Fake aging" note
  when the support is `tail-only` or `real-only`.
- **The history signature** (`history:`, from v0.6 master spec 6.3, 6.9,
  9.7; capture W1 item 4): mandatory unless the support is `real-only`
  (refused empty or missing on a `supported` or `tail-only` fault); a
  fault with no Prometheus trail says so with the one entry `- kind:
  none`. Each entry's `kind` and its fields: `counter_per_call` (`series`,
  `key`, `per_call` a number; `node`), `gauge_sawtooth` (`series`,
  `period` a duration, `amplitude` a number; `phase` a duration),
  `gauge_before` (`series`, `value`: what is added to the level drawn on
  the series until the planting, spec D585, so the series keeps its shape
  and steps down by `value` at the planting; a series the tail lacks, a
  dropped object's, reads `value` alone), `daily_spike` (`series`, `at`
  `"HH:MM"`, `duration`, `value`), `remove` (`series`), `queue` (`key`,
  exactly one of `service: {median, sigma}` and `lock: {median, sigma,
  blocks: [<key>...]}`; `node`); any entry may carry `suppressed_by:
  [<fault id>]`, dropping it while a hiding fault is selected. `{NAME}`
  placeholders (a parameter of the fault) and `{INSTANCE_NODE}` (the
  instance's node) go in strings only; every number is a number, and
  measured. No other field.
- **Declared lines** (`seed_changes[].lines`, from v0.6 master spec 6.3,
  6.9; spec D510, D521): optional, the literal lines the change puts in
  the scenario's copy, one string each, `{NAME}` naming a parameter of
  the fault; refused on `data-register.md` and `network-overview.md`,
  generated handouts whose changes the answer key's diffs carry. Give it
  whenever the change's text is the same in every copy
  (`pg-archive-command-silent`, `governance-statement-log-personal`,
  `pg-standby-apply-delay`, `grafana-alert-for-too-long`): the loader
  then finds each line in every scenario's copy. Without it the change
  stays the GM's to read.
- **Options** (from v0.5 master spec 6.4): `requires_option: <name>` when
  the fault needs its target node to choose that option (a lost
  `pg_monitor` grant on the `monitoring` role), `option_absent: <name>`
  when it plants the option's absence (a monitoring node scraping a node
  without it).
- **A topology fault** (`injection.kind: topology`, from v0.5, spec
  D459): planted at render by the scenario's topology itself, its
  instance's node not choosing the option; valid only with
  `option_absent`, `stage: seed` (or absent), and no `seed_changes`,
  `scripts` or `parameter_changes`. `gmctl inject` runs nothing for it
  and `gmctl inject --at` refuses it (planted at render).
- **A state script on another node** (from v0.5, spec D459): an item of
  `injection.scripts` is a bare path, run on the instance's node, or
  `{script: <path>, on: <parameter>}` (no other key), `<parameter>` a
  parameter the fault declares with `required: true`, whose value in the
  scenario's instance names the node the script runs on (a node of the
  topology whose brick `applies_to` names). `gmctl inject` and `gmctl
  inject --at` stream it there under the same contract (as `run_as`,
  with the instance's `FAULT_*` variables), in the fault's script order:
  a planted report rewritten on the database node while the instance's
  node is the runner that writes it.
- **A register fault** (v0.5 master spec 6.4): a `seed-file` change on the
  bastion, `seed_changes` naming `data-register.md`, its id
  `governance-register-*`, family `security`; the `data-register` skill
  writes the changed handout, and each instance's answer-key entry
  carries `register_diff:`.
- **A partner's misbehaviour** (`partner_behaviour:`, v0.5 master spec
  6.4, 10.1): an outage, slow answers, errors, a lost, late, duplicated or
  out-of-order callback, seen at the partner's interface, never a root
  cause inside it: the `partner` (a `third_parties` id), the `key`
  switching that partner's state on the shared nodes, how it is `placed`
  (`timeline`, a change at the planting moment, or `standing`, from T0)
  and its own `material` for the shared nodes, never the domain's. Every
  fix is on the customer's side.

- **Aging** (`aging:`): the technique, `real-time` (the only one in
  v0.3), and the minimum duration before the evidence shows under the
  load (`0m` when it shows at once), a duration `<integer><s|m|h|d>`. It
  is counted only in a scenario with scheduler nodes (master spec 8,
  D160). A fault whose evidence shows only at a time of day or at a job's
  runs (from v0.4 a purpose's job, a database node's `pg_cron` job or
  crontab entry too) counts its minimum from that job's first run after
  planting (spec D189); the scenario raises the instance's
  `aging_minimum` to cover it, and the fault's `gm.md` says so.
- **Evidence locations**: each entry's `where` is `node` (a shell on the
  fault's target node), `bastion` (a shell on the bastion, `psql` from
  there included) or `report:<tool>` (`<tool>` one of the target brick's
  `report_tools`), and its `source` names the file, view or output looked
  at (v0.2's free text). A fault never names `ui:<name>` nor
  `node:<name>`: a reading through a web interface, or on a node other
  than the target, is the scenario's, and its answer key carries it.
- **Sealed checks** exit 0 (fixed), 1 (present), 3 (too soon to tell, the
  remaining window on the first output line) or any other code (error).
  A check judging behaviour over a window sets
  `sealed_check.behavioural: true`; the answer key then gives each
  instance's `window` and `threshold`. A check that queries PostgreSQL
  connects as the GM check role `gm_check`, inside the GM's reserve,
  through `postgres`' root-only `check-psql` helper (master spec 6.5,
  capture W1 item 8); never as `dba` or an application role. From v0.4 a
  check comparing two instances reaches each as `gm_check`: from a
  scheduler node through `check-sql`, from a database node through
  `check-psql` with the other node's name.
- **Checks judging runs or triggers** (`sealed_check.judges`, from
  v0.4): `runs` or `triggers` for a check judging a purpose's runs or its
  triggers since the judged moment, or, from v1.1, the runs of the job
  its instance names when the fault is no purpose fault (as
  `capacity-undersized-server`; spec D733); absent, the check judges the
  live state, as in v0.3. Never together with `behavioural: true`. The check
  gets `CHECK_SINCE` (the judged moment, a UTC instant) and
  `CHECK_THRESHOLD`; each instance's answer-key entry then states the
  same `judges` and a `threshold`, and no `window`.
- **Purpose faults** (`applies_to.purposes`, from v0.4): a non-empty list
  of purpose ids the fault attaches to, beside `bricks:`. The fault also
  lists in `applies_to.bricks` the `scheduler` versions its runner needs,
  its sealed check running there, and its instance's node runs a brick of
  that list. A scenario planting it names each of those purposes in its
  `purposes:` (the loader does not check it). It is planted as any fault
  is: a `seed-file` change (a runner's `queries.yaml`, `scripts/` or
  `jobs.yaml`; a database node's data file, `postgresql.conf` or
  `crontab`), a `state` change during the aging, or a timeline change of
  a schedule for an outside party's behaviour, which the definition
  states and the scenario writes.
- **Host needs** (`needs_unshared_host`, from v0.4): `true` when the
  fault's node must never be placed on a shared host (the out-of-memory
  incident); a boolean, absent read as `false`. `gmctl fit` refuses a
  mapping that places such an instance's node on a host declared
  `shared`.
- **Faults in a scheduler's files** are `seed-file` faults whose
  `seed_changes` edit `queries.yaml`, `builders/`, `jobs.yaml` or
  `schedule.yaml`, from v0.4 `scripts/` too, at render. A fault editing a
  brick's optional seed file (`crontab`) targets a node seeding it.

- **`applies_to`** lists each brick's versions one by one, as exact
  strings (`["0.1.0", "0.1.1", "0.2.0"]`), never a range: a fault never
  claims a brick version nobody tried it on.
- **Parameter faults** (`injection.kind: parameter`, `stage: seed`): a
  change to a parameter of the target node, applied by the renderer when
  it writes the local implementation. Each `parameter_changes` entry names
  a parameter of the target node's brick and an `op`: `set` (with
  `value`), `remove-entry` (with `entry`, the map key) or
  `remove-from-entry` (with `entry` and `item`; a `default` entry is first
  expanded to the brick's `processes`). `{NAME}` in `entry`, `item` or
  `value` is replaced by the instance's fault parameter `NAME`.
- **Faults about mounted material** (a `parameter_changes` entry naming a
  `companion.mounted` item's `parameter`) target the node of the brick
  that ships the material, name only that brick in `applies_to`, and have
  a required parameter `node` naming the affected node. For the
  node-health script: the `prometheus` node, through its `node_health`
  map (a node left out, or a service left out of a node's entry).

### Purpose (v0.4 master spec 6.7, 8; v0.5 master spec 6.6, 12.1)

Every key of [templates/purpose.yaml](templates/purpose.yaml), and the
folder: `material/` (one folder per part receiving material, each file a
fragment named as the scenario's own), `checks/` (one script per
invariant), `gm.md`. Capture W1 item 5 of
`specs/versions/v0.4/wave-log.md` settles the keys and closed values;
v0.5's additions, from formats.md "Purpose definition", are the "From
v0.5" items below. In particular:

- **Identity**: `id` (the folder's name, `[a-z][a-z0-9-]*`), `title`,
  `domains` (non-empty, each an existing domain whose `purposes` lists
  this one), `kind` (`pulled`, `transformed-in-place`, `pushed`,
  `pushed-obligation`). No `version`.
- **Parts**: among `source`, `target`, `runner`, `consumer`, `receiver`,
  with `source`, `target` and `runner` always present (from v0.5 `runner`
  absent when every job is a `pg_cron` job, and refused then), each with
  one line saying what fills it. From v0.5 (chunk 32, capture W4 item 0),
  more database parts `source_<w>` and more runners `runner_<w>` (`<w>`
  `[a-z][a-z0-9]*`: `source_lab`, `runner_reports`), each checked as its
  base part and usable wherever the base is (a job's `part`, `source`,
  `target`, `roles[].part`, `trace[].part`, `data_moved.writes`, `ddl:`
  keys); any other name is refused.
- **Jobs**: each with its `name` and `key` (as the runner's `jobs.yaml`
  and `queries.yaml` will hold them), `part` (a declared runner, `runner`
  or `runner_<w>`; a `pg_cron` job names instead the declared database
  part it runs in, which its `ddl:` schedules, refused otherwise; only a
  `pg_cron` job runs in a database part), `source`
  and `target` (declared database parts), `method` (`sql`, `script`,
  `foreign-tables`, `procedure`, `pg_cron`, `cron-daemon`), what it
  `computes` in one sentence, its `cadence` in scenario time (the jobs'
  cron subset), and the customer role of each of its `connections`.
- **Trace**: each entry with its `kind` (`outbox-rows`,
  `published-results`, `run-ledger`, `definitions`), its declared `part`,
  and exactly one of `table` (with `run_column`, the column tying a row to
  its run) and `file` (an absolute path on that part's node).
- **Invariants**: each with its `id` (`[A-Z]{1,2}[0-9]+`, one or two
  capitals then digits: `R1`, `LO1`, `EX5`; once), a one-sentence
  `statement` against the source, its `check` (a file of `checks/`), its
  `parameters` (fault.yaml's shape, may be `{}`) and its `witness` (what
  must exist in the data for a run to be able to violate it).
- **Data moved**: one entry per job of the purpose: the classified
  columns of a class other than `internal` it `reads`
  (the scenario's classification key: `<database>.<table>.<column>`, or
  `<database>.<schema>.<table>.<column>` outside `public`, as an `ops`
  column `clinic.ops.notifications.payload`; may be `[]`) and where it
  `writes` (`<part>:<table>`).
- **Roles**: each customer role the purpose needs, the database `part`
  it lives in, and its grants (`reads`, `writes`, free text, each may be
  `[]`).
- **Material** is written for the first v0.4 scenario's names (nodes
  `db`, `reporting`, `bi`, `crm`, `consumer`, `gateway`; databases
  `shop`, `reporting`): a fragment holds only the entries it adds under
  the scenario file's top-level keys (`queries:`; `jobs:`; a schedule's
  `connections:`, `streams:`, `shapes:`, never `intensity` or
  `timeline`). Heavy or row-by-row work runs on the runner, never on a
  database node (the placement guideline above).

- **Module material** (`module_material:`, optional, v1.4 master spec
  6.2): `{plpgsql: {<part>: <file>}}`, each key a part `parts:` declares
  whose base is `source`, `target` or `runner` (`source_<w>` and
  `runner_<w>` included). A database part's file is a `.sql` (the
  domain file's checks: pinned `SECURITY DEFINER` paths, no role or
  database); a runner part's is a `.yaml` holding only `jobs:` and
  `queries:`, at least one of them. The GM copies both, no loader does
  (the purpose's `gm.md` says where; "Scenario" above), only when the
  database part's node chooses `plpgsql`. A module job is not listed in
  the purpose's `jobs:`, uses a connection the runner's schedule already
  has and moves no data `data_moved` does not cover.

From v0.5 (formats.md "Purpose definition", D286, D303, D307):

- **The round trip**: `kind: round-trip` and a `round_trips:` block,
  required there and refused elsewhere, one entry per exchange (an
  exchange both ways carries two): who `asks` (`customer` or `partner`),
  the `request` (its `job`, its `counterpart`, what it `sends`), the
  `correlation` key, the expected `answers` (each `form`, `when`,
  `carries`), the `timeout` (`after`, `then`: resend with the same key,
  escalate) and the `reactions`, named. `asks` is `customer` or
  `partner`; when the customer asks, `request.job` is a job of the
  purpose; `answers` is non-empty.
- **Two more parts**: `api`, a customer's `api` node the purpose calls or
  brings endpoints to; `partner`, a declared third party's node. A pushed
  obligation's `receiver` is a declared third party (checked in a
  scenario with `third_parties:` or `domains:`; v0.4's scenarios keep a
  `producer` node as receiver).
- **HTTP connections** in a job's `connections:`, named for the part they
  reach (`api`, `partner`, `receiver`: the scheduler's `http` driver), or
  `<part>_<w>` (`<w>` `[a-z][a-z0-9]*`), one per hostname of a part reached
  under several (`partner_central`, `partner_south`; D438), checked
  as its part: that part declared, each mapped to the credential it calls
  with or `public` for a public endpoint (D354); in a scenario, the value
  equals the `credential` of the runner's schedule connection the job's
  `connections:` names (`public` when it names none), and that connection
  is an `http` one. Any other name is a database connection.
- **Endpoint material**: `material/api/<node>/routes/` and `db/`, and
  optionally `api.yaml`, the endpoints a purpose brings to a customer's
  `api` node, as a domain's `producers/api/<node>/`; a receiver with no stream of its own keeps its
  stub in the purpose, a partner with streams of its own stays in its
  domain's `producers/partners/<partner>/`. Endpoint material needs an
  `api` part; each `routes/<name>.py` has its `db/<name>.py` and the
  reverse, `<name>` an endpoint name (`[a-z][a-z0-9_]*`). `api.yaml`, when
  present (the endpoints' `hosts` and `credentials`, the `connections`
  they read and write through: they have no other home), is checked as a
  domain's `producers/api/<node>/api.yaml` (keys `endpoints` and
  `connections` only), and its `endpoints` name exactly the endpoints of
  `routes/` (D438); the GM copies the folder into the scenario layer
  `compose/<node>/`. Nothing else sits in `material/api/<node>/`.
- **Periodic purposes**: a periodic job names its daily `feeder`, the
  witness within the aging; `history: material/history.sql` plants the
  past periods' outputs into the target before T0 (for a target
  belonging to no domain, `load-data` runs it after the sources' loads,
  as the superuser, through a temporary foreign server, every session
  unseen). No periodic report runs on demand. The feeder is another job
  of the purpose; a purpose with a job naming a feeder has `history`, a
  file under `material/`. From v0.5 chunk 29, `history` without a feeder
  is accepted (a past no periodic job extends: purposes 14 and 16, D366,
  D404), its `target` the partners' database allowed.
- **The target's DDL in a composed domain's database** (`ddl:`, chunk
  29b, capture W3 addendum item 6 (e)): a map from a database part the
  purpose declares (`source`, `source_<w>`, `target`) to a file of
  `material/` (`ddl: {target: material/target-ddl.sql}`): the purpose's
  roles, grants, policies and `ops` tables, and the schedule of the
  `pg_cron` jobs it runs in that part (`cron.schedule_in_database`;
  required of a part a `pg_cron` job names). Read from the catalogue at every
  load, as `history` is, never copied. In a scenario, each part named
  maps to a database a `domains:` entry's `at:` holds; one mapped to a
  database no domain holds (`office`, `partners`) is refused, its DDL
  staying in the node's data file (one place each, never both). load-data
  runs it after every domain's load and partner `data.sql`, before the
  derivations (step (2b)), the `purposes:` entries in list order and
  each entry's parts in its `parts:` order, as `postgres` connected to
  the mapped database, unseen, with the variables, no keys: never
  `CREATE DATABASE` nor `\connect` (refused, naming the line), the
  database named `:"DBNAME"`, roles at top level; a role two purposes
  create on one node is guarded (`DO ... IF NOT EXISTS`, its `CREATE
  ROLE` at the start of a line so `model.node_creates` counts it and the
  role gets its secret).
- **How an invariant is judged** (`judged:`): `runs`, `triggers`,
  `end-to-end` (on the trace after the fix; the backlog is the answer
  key's), `code` or `definition`; a round trip names exactly one
  `end-to-end` invariant: a round-trip purpose has as many `end-to-end`
  invariants as `round_trips:` entries.
- **Its own `classification:`**: a purpose whose target belongs to no
  domain, or which adds tables to a domain's database, classes their
  columns under `columns:`, keyed as a scenario's copy keys them
  (`<database>.<table>.<column>`).
- **The `ops` schema**: a purpose's own tables in a domain's database
  (ledgers, incidents, watermarks) live in schema `ops`, never in
  `public`; a target belonging to no domain keeps them in `public`. Every
  run writes one `ops.runs` row (or the target's `runs`) in the same
  transaction as its output. In a scenario, a `trace` table on a database
  part placed on a `domains:` entry's `at:` is in schema `ops`.
- **More parts of a kind** (from v0.5's build, D431): a purpose may
  declare more database parts `source_<w>` and more runners
  `runner_<w>` (`<w>` `[a-z][a-z0-9]*`), each checked as its base part (a
  `source_<w>` a location, never a standby; a `runner_<w>` a scheduler
  node of role `transformer`, its jobs in its own `jobs.yaml`) and usable
  wherever the base is (`jobs[].source` and `target`, `jobs[].part`,
  `roles[].part`, `trace[].part`, `data_moved.writes`, `ddl:` keys). A
  runner none of whose jobs the purpose runs needs no `jobs.yaml`; a job
  with no `part` is `runner`'s. A report job reading a standby keeps its
  part on the primary (a standby is no location), its scheduler
  connection targeting the standby.
- **A `pg_cron` job on a database part** (from v0.5's build, D431): a job
  of `method: pg_cron` names as its `part` the database part it runs in,
  is in no runner's `jobs.yaml` and is scheduled by that part's own
  `ddl:` file (`cron.schedule_in_database(…, current_database(), <role>)`,
  the node's seed preloading pg_cron with `cron.database_name` that
  database); its `key` is the pg_cron job name. The loader refuses a
  `pg_cron` job naming a runner, any other job naming a database part,
  a `pg_cron` job whose part has no `ddl:`, and a runner declared beside
  `pg_cron` jobs only (`parts.runner` is then left out).
- **Calendar-gated cadences** (from v0.5's build, D436): the scheduler's
  cron subset takes no day of month or month, and a day of week only
  with a single-number hour, a range written as a list (`0 16 * * 1,2,3,4,5`).
  So a monthly or yearly job runs daily at its hour (`0 3 * * *`) and
  acts only when the customer's local date, read from its source, is its
  day (the 1st; the 1st to the 5th; 15 January), writing neither output
  nor run row otherwise; a windowed job (08:00–19:00, Monday to
  Saturday) runs `*/15 * * * *` and returns at once outside its window.
  `computes:` and `gm.md` state the calendar.
- **The `ops` block** (from v0.5's build, W4): every `ddl:` file writing
  a domain database carries one text, between the lines `-- ops: begin`
  and `-- ops: end`, byte-identical across the purposes (a unit test
  compares them): the role `ops` (`NOLOGIN`) created guarded, the schema
  `ops` it owns, `PUBLIC` revoked, and as `ops` the tables
  `ops.runs (id, purpose, job, started_at, finished_at, rows_read,
  rows_written)`, `ops.incidents (id, purpose, job, kind, ref, opened_at,
  reason, run_id)` and `ops.watermarks (purpose, name, at, last_id,
  run_id)`, each `CREATE … IF NOT EXISTS`, so any subset of purposes
  loads alike. `ref` names an id, never a name; no unique constraint on
  incidents ("one incident each" is the jobs' care and the checks'
  judgement). Each purpose's DDL inserts its own watermarks at
  `:'load_epoch'` (`ON CONFLICT DO NOTHING`), grants each of its roles
  `USAGE` on `ops`, `SELECT, INSERT` on `ops.runs` and `ops.incidents`,
  `SELECT, INSERT, UPDATE` on `ops.watermarks`, and creates its own `ops`
  tables owned by `ops`, each with `run_id bigint NOT NULL REFERENCES
  ops.runs (id)`. A run writes its domain rows, then its `ops.runs` row
  with final counts, then the rows naming it; a job writing two
  databases writes a run row in each, with the same `job` and
  `started_at`. The purposes' login roles are created guarded at top
  level of their own line in the `DO` block, `CONNECT` granted by name;
  a purpose's DDL never creates nor alters a role a domain creates, only
  grants to it. `office`'s `office.sql` (the same text in every purpose
  using `office`) creates the database, `office`, `office_jobs` and
  `office_reader` and `runs` (the same columns, in `public`).
- **The checks** (from v0.5's build): as v0.4, on the runner node, the
  runs from `check-runs` and the databases through `check-sql` as
  `gm_check` (which prints a boolean as `True` or `False`); a check
  needing a partner's side runs on the partners' database node
  (`check-psql`, the customer's databases through `check-psql --node`),
  in shell with its verdict in SQL, since a `postgres` node has no
  Python. A check reading a table with row-level security first finds
  `gm_check_read` on it and no `RESTRICTIVE` policy for `public` or
  `gm_check`, else exits 2 (D432).

### Domain (v0.4 master spec 6.8, 11.3; v0.5 master spec 6.1, 8.2 to 8.6; v0.6 master spec 6.5)

Every key of [templates/domain.yaml](templates/domain.yaml), each path
naming a file of the domain folder that exists (`producers` a folder),
and `docs/gm.md`; the folder as [templates/layouts.md](templates/layouts.md)
lays it out. "A domain is done", at the end of this section (from v0.5's
domain procedure, section 3, and formats.md "A domain is done"), is the
definition of done; `model.check_domain_dir`
checks what a script can decide, reading every file refusing duplicate
keys. Capture W1 item 7 of `specs/versions/v0.5/wave-log.md` settles the
keys. In particular:

- `engines` (optional, v1.2 master spec 5.4, spec D772): the engines the
  domain loads on, as a fault's `applies_to.bricks[].engines`; absent,
  every engine. A schema using a newer feature (`shop` grants
  `MAINTAIN`, from 17) declares its range or is made engine-aware.
- **Module material** (`module_material:`, optional, v1.4 master spec
  6.2): `{plpgsql: data/plpgsql.sql}`, one `.sql` file of the folder,
  run only on a node choosing the option `plpgsql`, after the domain's
  schema, load and derivations. It has **two runners** (spec D913): in a
  composed scenario (`domains:`) `gmctl load-data` runs it; in a copied
  one (`domain:`) the GM copies it into the data file right after
  `load.sql` ("Scenario" above), and `load-data` does not run it. It has
  no `\connect`, creates no role or database (it grants to the schema's
  roles) and pins its `SECURITY DEFINER` paths. Refused on a domain with
  `databases:`.
- `id` (the folder's name), `title`; no `version`. `purposes`: the ids of
  the purposes that fit (may be `[]`; each id's form is checked, not that
  the purpose exists yet).
- **Core and part.** A core has no `requires` and may be taken alone. A
  part has `requires: [<core>]`, one item, a domain beside it that is no
  part itself (one level only); `lands_with`, `databases` and `derive`
  are a part's keys only. `lands_with` names its core. With `databases`
  (each `[a-z_][a-z0-9_]*`, once) `schema` and `load` are absent and
  `data/<database>/schema.sql` and `load.sql` exist for each; without,
  `schema` and `load` are required. `derive: {after: [...]}` names other
  domains of the catalogue and needs `data/derive.sql`, run only when
  the scenario's composition record sanctions it.
- `schema.sql` and `load.sql` follow the data load's contract
  ([templates/layouts.md](templates/layouts.md)): each `CREATE ROLE` (and,
  in the shop's v0.4 schema only, `CREATE DATABASE`) at the start of a
  line, unquoted; `load.sql` may read the `psql`
  variables `:'customer_timezone'`, `:customer_utc_offset` and (v0.5)
  `:'load_epoch'`, the run's start (UTC, to the minute), its one "now":
  a load computes a time from `:'load_epoch'::timestamptz`, never
  `now()`, so parts loaded minutes apart agree. Every `SECURITY DEFINER`
  function carries a fixed `search_path` (D323; checked at the domain's
  build): in the schema and load files, `data/derive.sql`, `data/keys.sql`
  and each partner `data.sql`, every `CREATE [OR REPLACE] FUNCTION|PROCEDURE`
  holding `SECURITY DEFINER` holds `SET search_path = <schemas>` (or
  `TO`) never naming `"$user"`; `FROM CURRENT` is no fixed path.
- **The database convention** (v0.5, W2 item 3): load-data creates each
  `at:` database absent from its node (owner `postgres`, `CONNECT`
  revoked from `PUBLIC`) and runs `schema.sql` then `load.sql` connected
  to it (`psql -d <db>`), as `postgres` (a contrib extension, `btree_gist`
  or `pgcrypto`, is a plain `CREATE EXTENSION` in the schema). So a
  domain's schema and load **never create a database nor `\connect`**
  (load-data refuses either, naming the line), create their roles at top
  level, and name their database `:"DBNAME"` (`GRANT CONNECT ON DATABASE
  :"DBNAME" TO vet_app`): a part lands in its core's database or its
  own, the name is the scenario's. The shop's v0.4 schema (`CREATE
  DATABASE shop`) stays as built for `domain: shop` only.
- **The core's key functions** ([templates/keys.sql](templates/keys.sql)),
  optional, `data/keys.sql` of a core (a fixed path, no `domain.yaml`
  key): `pg_temp.core_<name>(...)` functions, streamed by load-data
  ahead of the core's and each part's `load.sql`, each partner
  `data.sql` and each `derive.sql`, in the same session (never ahead of a
  schema or a history); called schema-qualified, they vanish with the
  session. `docs/gm.md`'s "Core keys" lists each.
- **A part's key functions** (v0.5 capture W3 item 0, chunk 29), optional,
  `data/keys.sql` of a part, on the core's conventions: every `CREATE` at
  the start of a line a `CREATE [OR REPLACE] FUNCTION
  pg_temp.<prefix>_<name>(`, one prefix throughout, its own (its table
  prefix, `lab_`, `portal_`): never `core_` nor a prefix of the core's
  `keys.sql` (`check_domain_dir` refuses either). load-data streams it
  after the core's, in the same session, ahead of that part's `load.sql`,
  its partners' `data.sql` and its `derive.sql`, never ahead of another
  domain's file, a schema, a `cron.sql` or a history. `docs/gm.md`'s "Part
  keys" lists each.
- **A domain's `pg_cron` jobs** (chunk 29, spec D405), optional,
  `data/cron.sql` (a fixed path, no `domain.yaml` key):
  `SELECT cron.schedule_in_database(...)` calls only, at least one
  (`check_domain_dir` refuses anything else). load-data runs it as
  `postgres` on the domain's one node, connected to that node's
  `cron.database_name` (its seed `postgresql.conf`; `postgres` unset),
  unseen, last of the domain's load (after its partners' `data.sql`), so
  the job's database and role exist and the role has `CONNECT` (granted
  by the schema). Its jobs survive load-data's later steps. The node
  preloads `pg_cron` and its data file creates it ("Scenario" above).
- **A partner's state** ([templates/partner-data.sql](templates/partner-data.sql)),
  optional: `producers/partners/<prefix>/data.sql`, beside the partner's
  fragments, run by load-data as `postgres` into the partners' database
  `partners` after its domain's load, folders in name order, the core's
  keys ahead: it creates the role `<prefix>` (`LOGIN`, no password), the
  schema `<prefix>` it owns, its tables and its planted state. A scenario
  composing it needs a `postgres` node its `third_parties:` entries list.
- **Coherence queries** ([templates/coherence.yaml](templates/coherence.yaml)),
  optional, `data/coherence.yaml`: a part's references to its core and
  the histories it shares, each check one SELECT of the offending rows,
  `reads` naming the composed domains or `partners` it reads through
  `gm_src_<name>`; the core carries none. A check whose `reads` names
  `partners` runs in the partners' database on the partners' node (spec
  D383: `partners-db` admits `gm_check` over its own socket only),
  `gm_src_partners` over that socket, its other reads over TCP as
  `gm_check`: **every table it reads goes through `gm_src_*`**, its own
  domain's too (name the domain in `reads`), and it takes **no
  `database:`** (refused on it, not required on a several-database
  part). Not checked by `check_domain_dir` in v0.5: load-data refuses a
  malformed file before any query runs.
- **Classification** ([templates/classification.yaml](templates/classification.yaml)):
  every column of every table under `columns:`, each `personal`,
  `customer-linked` or `internal`, `internal` ones listed too, keyed
  `<table>.<column>` (`<schema>.<table>.<column>` outside `public`,
  which is never written) **without the database**: a key whose first
  name is a database the schema files create or `databases` lists is
  refused. The scenario's copy adds each table's database
  (`<database>.<table>.<column>`, four names outside `public`). A part
  with several databases keeps its keys unique across the part.
- **The register fragment** ([templates/register.yaml](templates/register.yaml)),
  `register`, required of every domain: one entry per processing
  activity (its id, unique, the domain's prefix first; name; purpose;
  people, may be `[]`; tables; retention, a period and `erased` or
  `anonymised`, game values stated as such), and **every table of the
  schema files in exactly one activity** (D334), a partition (`CREATE
  TABLE ... PARTITION OF`) with its parent; a table listed that the
  schema does not create is refused.
- **The overview fragment** ([templates/overview.yaml](templates/overview.yaml)),
  `overview: data/overview.yaml` after `register` (from v0.6 master spec
  6.5, 6.9; capture W1 item 6), required of every domain once the
  network overview is checked, optional in v0.6's wave 1: `roles:`, every
  login role its schema files create (who uses it, what it reads, what it
  writes, one line each), and `jobs:`, every producer job and `pg_cron`
  job, with a one-line description; **every login role and every job
  described**, in the customer's words, no placeholder.
- **Service times** (from v0.6 master spec 6.5, 9.7; capture W1 item 9):
  the per-key service times of the fill's queue model live beside the
  query repository that defines the keys, measured: a scenario's
  `nodes/<node>/service-times.yaml` beside its `queries.yaml`, read by
  `gmctl fill`, never a seed file. A domain's, beside its fragment, waits
  for the clinic's fake aging.
- **The business's own rules**, when it has any: `policy`
  (`docs/policy.md`) and `governance` (`data/governance.yaml`, a
  `governance:` fragment), both or neither.
- **Producer material** (D344): `producers/` holds folders only, never a
  fragment at its root. `producers/<node>/`: the `queries.yaml`,
  `schedule.yaml` and `jobs.yaml` fragments for the scheduler node of
  that name, `builders/`, `scripts/`; `producers/api/<node>/`: an `api`
  node's `api.yaml` fragment ([templates/api.yaml](templates/api.yaml);
  `endpoints.<name>` with `hosts` and optional `credentials`,
  `connections.<name>`), `routes/`, `db/`;
  `producers/partners/<partner>/` (or `producers/public/<name>/` for a
  traffic source that is no business): the partner's back-end fragments
  and its `api.yaml`, `routes/`, `db/`, and in `partners/<partner>/`
  one `data.sql`, the partner's state planted in the partners' database
  (v0.5 capture W2 item 1); a `public/<name>/` folder holds none, the
  loader refusing it there and naming `partners/<prefix>/` as its home
  (spec D369). A partner folder's name is its prefix, `[a-z][a-z0-9]{0,15}`
  (its role, schema, keys `<prefix>.`, endpoints `<prefix>_`,
  connections `<prefix>-`; W2 item 0). `api`, `partners` and `public`
  are reserved, never a node's name. A fragment holds only the entries it
  adds, parses as the scenario file would, never carries `intensity`, a
  `timeline` or a planted fault; its rates are the variant's throughput
  at intensity 1.0; a part prefixes its keys, connections and shapes.
- **Variants** ([templates/variant.yaml](templates/variant.yaml)): at
  least one `variants/<variant>.yaml`. A core's names its `parts` (may be
  `[]`; each a domain requiring this core, with a manifest of the same
  name), sets the three `scale` axes (`population`, `history`,
  `throughput`, each a non-empty map of name to number or text), lists
  `purposes` among `domain.yaml`'s, and takes its `tags` from the
  vocabulary only (maturity `homebrewed`, `managed`, `industrial`, at most
  one; reach `local`, `regional`, `national`, `global`, at most one;
  traits `regulated`, `multi-site`, `24/7`, `seasonal`). A part's
  manifest takes its core variant's name, holds `scale` and `purposes`
  only, and its core's variant names it (D301).
  `variants/<variant>/producers/`, optional, is the variant's profile,
  overrides only, laid out as `producers/`.
- **GM notes** (`docs/gm.md`): the business, the data, the roles, the
  classification, the producer, the rules, the traps (each with its
  class), loading; a part's "Core keys used"; each producer's growth an
  hour at intensity 1.0 and each shipped type's retention on site.

**A domain is done** when its draft is approved and its folder passes
every item below. It is **proven** once a scenario has run with it.

- `domain.yaml` has every key, `id` its folder's name, each path a file
  that exists, `requires` when it is a part;
- `schema.sql` follows the data load's contract and runs into the
  `postgres` image, a part's after its core's; `load.sql` after it, with
  the shift variables at 0 and at a non-zero shift, its sizes within the
  disk and memory budget and its load time measured; from v0.5 both as
  `load-data` runs them, connected to their database, neither creating
  one;
- every role holds exactly the grants the draft lists (diffed);
- every column of every table is classed, `internal` included;
- the business's own rules, when it has any, are written;
- every table belongs to one activity of the register fragment (D334);
- the producer fragments parse as `queries.yaml`, `schedule.yaml` and
  `jobs.yaml` fragments, and every statement runs as its role;
- every purpose listed exists, or is named in the draft as to be
  drafted;
- every variant names parts that exist, sets the three scale axes, takes
  its tags from the vocabulary only, and lists purposes that fit;
- every `SECURITY DEFINER` function carries a fixed `search_path` (from
  v0.5, D323): in the schema and load files, `data/derive.sql`,
  `data/keys.sql` and each partner `data.sql`, a `SET search_path` never
  naming `"$user"` (`FROM CURRENT` is no fixed path);
- `docs/gm.md` has its sections: the business, the data, the roles, the
  classification, the producer, the rules, the traps, loading;
- the `scenario-format` skill finds nothing missing.

### Composition (v0.5 master spec 8.4, 8.5, 15)

A scenario composed of domains lists them in `domains:` and keeps its
composition beside `scenario.yaml`:

- **`domains:`** ([templates/scenario.yaml](templates/scenario.yaml)):
  each `id` a domain of the catalogue, once; a part only with its core,
  among its core variant's `parts`, with no `variant` of its own; the
  core's `variant` one of its manifests; `at:` a `database` node's
  `node/database`, or for a part with `databases` a map from each of
  them; a `lands_with` part at its core's `at:`. `domain:` or
  `domains:`, never both. `model.check_domains_entries` checks it.
- **`gmctl compose <dir> [--check]`** writes each target node's files
  under `nodes/<node>/` (a scheduler node's three files, `builders/`,
  `scripts/`; an `api` node's `api.yaml`, `routes/`, `db/`), merging, by
  unit (`connections.<name>`, `shapes.<name>`, `streams.<key>`,
  `intensity`, `timeline`, `queries.<key>`, `jobs.<name>`,
  `endpoints.<name>`, a file by name), the domain layer (each composed
  domain's `producers/<node>/` and `producers/api/<node>/`, every
  `producers/partners/<partner>/` onto the shared back end and `api` node
  the `third_parties:` entries list, or with none listing either a
  domain's `producers/partners/owners/` alone onto `partners-backend` and
  `partners-api`, "Third parties" above), the variant layer
  (`variants/<variant>/producers/`) and the scenario layer
  (`compose/<node>/`: the purposes' material the GM adds, each scheduler
  node's `intensity` and `timeline`). Identical units merge silently; a
  higher layer wins, reported as an override; two sources of one layer
  differing stop the merge, naming the unit and both sources, until
  [templates/merge.yaml](templates/merge.yaml) resolves it (`take` a
  source or write a `value`, with a reason); a resolution meeting no
  conflict is refused as stale. A producer folder `left_out:` names is
  merged from in neither layer and needs no node. Every output entry and
  file carries `# from <domain>@<variant>: <path>` (or `scenario`,
  `merge.yaml`) and
  `, over <source>` on an override. Never edit `nodes/<node>/` of a
  composed node by hand: change a layer and rerun; `--check` reports a
  file that would differ.
- **`composition.yaml`** ([templates/composition.yaml](templates/composition.yaml)),
  the composition record, required with `domains:` and refused without:
  its `domains` scenario.yaml's (id, variant, at, in order), with
  `lands_with` exactly for a domain declaring it; `keys` by listed
  parts; `scale` `{checked, note}`; `order` every domain once, a part
  after its core, a derivation's domain after its `after`; `derive` only
  for a domain declaring it, its `after` the declared one;
  `coherence` written at setup; optional `left_out` (chunk 29), a
  non-empty list of `{domain, producer, reason}`, each `producer` a folder
  under a composed domain's `producers/` (`pms`, `api/clinic-api`,
  `partners/xlab`), once, for a fixture's least environment (a game
  leaves nothing out). `model.check_composition` checks it on every load
  of a scenario listing `domains:`.
- **`gmctl load-data`** (v0.5, W2 item 3) reads the domains and the
  purposes' histories from the catalogue, never from the scenario
  folder, and loads, in this order: the nodes' data files (they create
  the databases no domain holds: `office`, `partners`); each domain in
  `order` (its databases, `schema.sql`, `load.sql`, a several-database
  part in `databases` order; then its partners' `data.sql`, a left-out
  partner's only when the scenario has a partners' database; then its
  `data/cron.sql`, in its node's `cron.database_name`); each `purposes:`
  entry's `ddl:` files (step (2b)); `gm_check`'s read policy
  `gm_check_read` (permissive, `SELECT`, every row, commented "the game
  master's read access: DO NOT TAMPER") on every table with row security
  of each database a `domains:` entry's `at:` holds (step (2c), spec
  D432), so the GM's reads see every row; the
  sanctioned derivations in `derive` order, each in its part's database;
  each `purposes:` entry's `history` in list order, in its `target`;
  then the coherence check. A derivation reads its `after` domains, a
  history its entry's other database parts (`gm_src_source`,
  `gm_src_source_<w>`), through
  foreign schemas `gm_src_*` created for the session and dropped after
  (one reading `partners` from another node is refused, spec D383),
  every such session unseen (no statement logging, `pg_stat_statements`
  or pgaudit, on either end). A failing check stops the setup as a
  design error, naming the domain, the check, its `what`, the row count
  and the first ten rows; the result is written to `composition.yaml`'s
  `coherence: {run_at, result}` (that key only) and each check's outcome
  to the game's `state.yaml`. Schemas `gm_src_*` and functions
  `pg_temp.core_*` are load-data's and the core's: never a domain's own.

## Versions and pins (v0.2 master spec 6.5, v0.3 master spec 6.6, v0.4 master spec 6.6)

- **Bricks.** Any change to a brick bumps its version, whatever part of
  its folder changes (image, `brick.yaml`, validator, documentation,
  companion material), even with a byte-identical image; only a change
  confined to the brick's tests (`tests/`) bumps nothing. A change made
  while the new version is unreleased folds into it. A brick version is
  released only when the release gate of the version that builds it
  passes; a build wave merging into `main` releases nothing (D100). New
  bricks start at 0.1.0.
- **One version per brick in the catalog.** The scripts refuse a pin that
  does not match the brick's `version`, so bumping a brick re-pins every
  scenario and fixture that uses it in the same change, adds the new
  version to the `applies_to` of every fault that still applies, and
  brings its `docs/gm.md` (image tag, Supported faults) to the new
  version.
- **Faults and scenarios never bump.** They keep their version whatever
  changes; git history is the record. A pin to a fault names the fault,
  not a state of it; nothing pins a scenario.
- **Purposes and domains** (from v0.4) carry no version and never bump:
  their material is copied into a scenario at design time, and nothing
  pins them.
- **Companion material** has no version of its own: it is versioned with
  the brick that ships it (the node-health script with `prometheus`).
