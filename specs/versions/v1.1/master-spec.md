# db_audit_gm v1.1 — Master specification: Fogbank Cloud

Status: **approved by the owner on 2026-11-24** ("Approved, merge and
start"; spec D678), with its access model and build plan, as written
below. **Amended by v1.4** (sections 7.4 and 7.5: `track_functions` on
the modifiable list, plpgsql_check on the extension and preload
allowlists with its settings): see
[v1.4's master spec](../v1.4/master-spec.md) 9; the text below is left
as v1.1 wrote it. Amended in wave 1: the request machinery built generically,
Fogbank its first kind (5, 6.2, 8.5, 11, 13, 18; spec D680); from the
G4 preflight, the form handler as `www-data` through the wrapper, and
how `fcgiwrap` runs (8.3, 8.5, 11; spec D683), `sudo` on the bastion
for the wrappers only (8.5, 11; spec D684), pgBadger's Perl XS
dependencies accepted for a time (11, 16; spec D682); the console on
the open front, as every site has been since `bastion` 0.8.0, and the
master user's password on the home's Access section (7.2, 8.1; spec
D685); the example's forecast at hand-over, distinct from its monthly
bill (12, 13, 14 item 7; spec D687). From chunk 3's findings: the master
user's secret only in a game with a `managed-db` server (7.2, 11; spec
D688); `pg_cron` off the allowlist (7.2, 7.4, 7.5, 7.8, 14 item 5, 19;
spec D689); `cron.enable_superuser_jobs` never modifiable (7.4; spec
D690); how `admin` comes to own the application databases, and a
managed server's roles checked at the load (7.2; spec D691, D692);
`admin` and the GM's reserved slots, a known limit (7.3; spec D693); the
fill's settings on a managed server through the include (6.9, 7.4; spec
D694). From wave 2: the usage file set aside at a game restart (6.9;
spec D704); the GM's requests through the GM-side spool, and
`gmctl provider` and the unit as built (6.11, 8.5; spec D700, D705,
D706); the Events page listing status changes too (8.2; spec D708);
the measured resize downtime and restart time (6.8, 19; spec D710); the
GM's requests shown to the players as the customer's own (6.11, 8.1,
8.2; spec D712). From wave 3: what a provider fault's sealed check
receives, and how the capacity and oversized checks judge (10.2, 10.3,
10.5; spec D714–D717, capture W3); a server with no swap (6.3, 6.8, 6.9, 12;
spec D718) and the engine it needs (6.9; spec D724); the hold's refusal on a managed server (6.9; spec D719);
when 7.6 has files to list (7.6, 12; spec D720); the log download form and
the console's and CLI's request behaviour as built (8.3, 8.4; spec
D721); the capacity fault's job at 02:00 (10.5, 12, 19; spec D722).
After wave 3, on the owner's ruling: the request limits, a game option
the GM sets at `fit` (6.11, 8.7, 11, 13, 14 item 13, 15; spec D727).
From wave 4's chunk 11: the example as built, its settlement script
holding the season's payments, its data about 0.27 GB and `f4` with no
`target` (12; spec D730); `bookings`' `shared_buffers` `{memory}/8`, the
format's example brought inside the brick's envelope, and a resize's
formulas not held to it (6.8, 10.1, 12, 19; spec D731); the example's
measured figures, measured at wave 4's gate (12; spec D732). From G5's
second attempt: a server's storage use is its volume's own bytes (6.4,
6.10; spec D751); `f1` kept in the tests' short play by a harness flag
(19; spec D752); a fill's own refusal fails the fill, never a
player-visible log line, amending v0.6 (6.9; spec D753); the capacity
fault's job left out of the fill (6.9, 10.5; spec D754). From G5's
third attempt: a new game's files start empty, the previous game's set
aside (6.9; spec D760); the capacity fault fixed by a change to the job
as well as by a resize (10.5; spec D761); one chunk owner at a time, as
built (16; spec D703).

The note below is the consolidation's, kept as written.

- **What it was consolidated from:** the four split drafts of
  2026-11-24 (the provider, the managed database, the console and
  budget, the formats and faults) and the owner's rulings of that day.
  Those rulings are: build it; include the managed database; the name;
  real figures on AWS's principles; pricing and a budget page; its own
  version, v1.1, after v1.0; and "ok for all" on the twelve questions
  the drafts left open.
- **Where the drafts are:** archived with v1.1 on 2026-12-23
  ([archive/v1.1/](../../archive/v1.1/README.md)). Where they differ,
  this document wins.
- **What approval still needed:** the owner accepted every proposed
  answer, but had not yet read this consolidated text. Approval was
  the owner's word on this document, its
  [access model](access-model.md) and the [build plan](build-plan.md)
  (given, spec D678).
- **The research it rests on** is on branch `research/fake-cloud`
  (`specs/research/fake-cloud/`), cited here by commit:

| Commit | What it holds |
|---|---|
| `353948f` | the integration draft |
| `071f822` | P1, the emulators |
| `3f716f8` | P2, a live resize |
| `d19b423` | P3, a minimal provider |
| `6459dc2` | P4, systemd under swarm |
| `738f757` | P5, the managed role, and P6, the disk |
| `8c83d7e` | log L5, RDS and Aurora, and L7, the name |
| `2248162` | log L6, storage, I/O and burst |

## 1. Concept and objective

Most production PostgreSQL a DBA meets today runs at a cloud provider.
The owner, on the reason for building one: "part of the DBA job today is
to work with such tools".

v1.1 gives the game one, **Fogbank Cloud**. It is fictional, with an
in-world name, a console of our own layout, and no AWS-style identity
and access management. Access stays as simple as the game's access model
is today.

**A scenario opts in** by presenting some of its nodes as Fogbank
**servers**. A server has:

- a **type** (CPU and memory);
- a **kind**: a plain server (`vm`) or a managed database
  (`managed-db`);
- a **storage** allocation;
- a **price**.

**The players get two tools:**

- **the Fogbank console**, a site on the bastion's home page;
- **the `fogbank` CLI**, on the bastion.

**With them they can:**

- read servers, types, prices, events, use and the budget;
- resize a server and reboot it;
- on a managed database, edit its **parameter set** and enable an
  extension.

**Three things become playable that were not:**

1. **Capacity as play.** A server too small for its work, the
   undersized transformer recorded since v0.4 as reportable only, is
   fixed by resizing it.
2. **Cost as a finding.** An idle or ill-sized server costs money on a
   budget page whoever looks can read. The owner: "Keeping unused, or
   ill sized nodes is going to be detrimental."
3. **The managed database as a DBA meets it.**
   - A master user that is not a superuser.
   - Server-wide settings in a parameter set.
   - A static change that waits for a reboot.
   - Logs downloaded rather than read on the host.

## 2. Scope

### In scope

- The provider: a `gmctl` module and loop. Types in two families on CPU
  and memory, storage allocated and billed. The kinds `vm` and
  `managed-db`. A live capacity check before any resize. Resize and
  reboot. Usage sampling. Events.
- The managed mode of the `postgres` brick:
  - the master user and its group role;
  - the parameter set and pending reboot;
  - enabling an allowlisted extension;
  - log download.
- The Fogbank console on the bastion: pages and forms, and the budget
  page.
- The `fogbank` CLI on the bastion, and the request spool both share.
- Pricing and accrual on the game clock. Evaluation of cost findings.
- The format: `provider:` in `scenario.yaml`, `expected_types` and
  `saving` in the answer key, the `console:` evidence location, a fault
  planted by the provider. The loader's checks for all of these.
- Five new faults:
  - `capacity-undersized-server`;
  - `cost-idle-server`;
  - `cost-oversized-server`;
  - `cost-storage-over-allocated`;
  - `managed-pending-reboot`.
- The GM's skills and the game assistant brought up to date.
- One example scenario, `skerrow-ferries-cloud`, playable.

### Out of scope

Each enters later with the fault that needs it:

- **the burstable family and CPU credits.** Possible: a provider loop
  keeping each server's credit balance and lowering its CPU limit live
  (research L6);
- **a storage cap and I/O classes.** Possible: a loop-backed volume per
  server set up on the host, and I/O limits through the Engine API from
  29.6, both re-applied after each restart, at a host-level cost
  (research P6);
- **maintenance windows for resizes.** v1.1's one pending state is the
  parameter set's pending reboot;
- **systemd timers on a `vm` server.** Systemd does not run as a swarm
  service without privileges swarm doesn't offer (research P4);
- **creating, deleting, stopping, starting or snapshotting servers**,
  and so moving between providers and spawning a server for a report;
- **networking**: security groups, network interfaces, the network map;
- **automatic advice on the budget page**, which could later be a
  difficulty setting;
- **compatibility with the real `aws` CLI**, which is not a goal.

## 3. Actors

The actors of the access model in force at v1.0's release stand. Two
things are new:

- **The provider**, game machinery on the GM's side, like the
  scheduler. It is not the GM agent acting: the GM agent's stance during
  play is unchanged.
- **The master user**, a database login the players hold on a managed
  server, in place of the superuser `dba` there.

The [access model](access-model.md) states who may do what.

## 4. Glossary (additions)

| Term | Meaning |
|---|---|
| **Fogbank Cloud** | the game's fictional cloud provider; "the provider" where the name doesn't matter |
| **server** | a scenario node presented by Fogbank. Never "instance", which already means a PostgreSQL instance and a fault instance |
| **type** | a server's CPU and memory, `<family>.<size>` (`std.m`) |
| **kind** | `vm`, a plain server with today's access; or `managed-db`, a managed database |
| **storage** | a server's volume allocation, its size and class |
| **zone** | a swarm host as the console shows it |
| **parameter set** | a managed server's server-wide settings, our word for a cloud's parameter group |
| **pending reboot** | a managed server whose parameter set holds a static setting not yet applied |
| **master user** | the players' login on a managed server, `admin`, not a superuser |
| **the console**, **the CLI** | the Fogbank console at `/console/`; the `fogbank` command on the bastion |
| **request** | a write action the players submit, through the console's forms or the CLI, which the provider applies |
| **event** | one line of the provider's record: a request, its outcome, a status change |

## 5. Repository changes

- `tools/gm/fogbank.py` (new): the type ladder, the price list,
  formulas, accrual and the forecast; pure functions.
- `tools/gm/requests.py` (new): the request machinery's kind-agnostic
  part, the claim protocol and the claim-and-state library (8.5).
- `tools/gm/provider.py` (new): the loop, the actions, the sampling,
  the events, the state file; the provider registered as the first
  request kind.
- `tools/gm/__init__.py`: the `gmctl provider` subcommands.
- `tools/gm/model.py`, `fit.py`, `render.py`, `localimpl.py`,
  `teardown.py` changed (section 11).
- `bricks/postgres/`: version 0.6.0, the managed mode.
- `bricks/bastion/`: version 0.9.0, the console, the CLI, the spool,
  pgBadger.
- `faults/`: the five new faults.
- `.claude/skills/`:
  - `scenario-format`'s templates and checklist;
  - `game-master-setup`, `game-master-evaluation`, `scenario-document`;
- `.claude/agents/game-assistant.md` and
  `.opencode/agents/game-assistant.md`.
- `scenarios/skerrow-ferries-cloud/`, moved there from its draft under
  `specs/versions/v1.1/` and completed by the build (section 12).
- `tools/tests/`: the new and changed suites.

## 6. The provider

### 6.1 Our own, not an emulator

Fogbank is a module of `gmctl` driving the swarm services the scenario's
nodes already are. No AWS emulator is used or shipped.

- The free emulators are either API-only mocks (Moto, AWS's own
  emulator), or start unconstrained containers outside swarm through the
  Docker socket (MiniStack, Floci, fakecloud).
- None ties an instance class to real limits (research P1, L4).
- LocalStack's real database service is paid and needs an auth token;
  its current image will not start without one (research L2, P1).
- All of them are AWS-named and shaped around AWS's identity
  management, against the fiction.

### 6.2 How it works

```
players ──ssh──▶ bastion: fogbank CLI   (reads the state file; write verbs → sudo wrapper → request spool)
        ──web──▶ bastion: /console/     (pages rendered from the state file; forms → the same spool)
                          ▲ state file, pages (written as root through exec)
                          │                        │ requests, pulled
GM side, manager host: gmctl provider run (one per game, systemd user unit dbagm-<game>_provider)
   claims each request (kind fogbank); checks vocabulary, policy and live fit; applies it;
   waits for health; writes events; samples use; writes the state back
```

- **The request machinery is generic** (8.5). A request carries a
  kind, and the claim, the state written back and the rendering work
  the same for every kind. Fogbank is its first kind, and the only one
  v1.1 builds; v1.2's control panel adds the second.

- **No new door into the infrastructure plane.**
  - The provider **pulls** requests through the "exec in a node"
    operation `gmctl` already uses. The players never reach it, and
    never get a Docker socket.
  - A request is data in a closed vocabulary: a server's name, a type of
    the ladder, an action of a fixed set, a setting on the modifiable
    list, an extension on the allowlist. Anything else is refused and
    recorded as an event.
- **State.**
  - The services' labels hold each server's kind and type:
    `fogbank.kind` and `fogbank.type`.
  - `implementation.yaml` holds the scenario's types and the
    reservation ratio.
  - Two append-only files sit in the local implementation:
    `provider-events.yaml` for what changed, and `provider-usage.yaml`
    for the samples.
  - A restarted provider rebuilds its view from these (research P3).
- **The loop.**
  - It samples from deployment, and accepts requests from the hand-over
    to the teardown.
  - Its period is 5 seconds.
  - One change runs at a time per server, and the others queue in
    arrival order.
  - Before the hand-over only the GM acts (`gmctl provider apply`), so
    a change during aging is planting.

### 6.3 Types

The owner's principle: real figures, following AWS's principles
("scaling on cpu, ram, disk availabilities"), not a copy of AWS, which
"is probably overkill" at our scale. What is kept of AWS:

1. A **type** sets CPU and memory.
2. Types come in **families**, each with a fixed memory-to-CPU ratio.
3. Types come in **sizes**, each doubling the one below.
4. **Storage** is separate from the type.
5. Everything has a **price**.
6. A change is a **modification** with a status.

The ratios are ours, since memory is the scarce resource on the game's
hosts.

| Family | Ratio | `s` | `m` | `l` | `xl` | `2xl` |
|---|---|---|---|---|---|---|
| `std`, "Standard" | 1 GiB per CPU | 0.25 CPU, 256 MiB | 0.5, 512 MiB | 1, 1 GiB | 2, 2 GiB | 4, 4 GiB |
| `mem`, "Memory" | 2 GiB per CPU | 0.25, 512 MiB | 0.5, 1 GiB | 1, 2 GiB | 2, 4 GiB | — |

- **How a type is written.** `<family>.<size>` in `scenario.yaml` and
  the CLI. The console words it "Standard, size M: 0.5 vCPU, 512 MiB".
- **The figures are the cgroup's own.** A player on a `vm` server reads
  `memory.max` and sees what the console says. `/proc/meminfo` and
  `nproc` still show the host (research P2, L3), and the player
  documentation says so in one line.
- **A server has no swap**, as a cloud VM has none (spec D718).
  - Its `memory.swap.max` is 0, so a process is killed at the type's
    memory, on every host, with swap or not.
  - Docker's default would give a Swarm service as much swap as its
    memory, so that a job is killed only at about twice the type's
    memory, on a host with swap alone.
  - Nodes that are not servers keep Docker's default.
- **What enforces each dimension:**
  - CPU and memory: swarm, through `cpu.max` and `memory.max`, and
    `memory.swap.max` 0 (the service's swap set to 0). A change
    restarts the server (research P2).
  - Reservations: the scheduler only. They are never shown.

### 6.4 Storage

Each stateful server has one volume, with:

- a **size**, the allocation, billed;
- a **class**: v1.1 has one, `standard`, which sets no I/O limit.

**The size is shown against use and billed, never enforced.** A server
never runs out of its allocation, only of its host's disk. **Use** is
the volume's own bytes, everything under its mount (data, WAL, logs),
whatever host it is on; never the host filesystem the volume lives on
(spec D751). An allocation
far above use is a cost with nothing behind it on the host. Fogbank
cannot shrink an allocation in place, as most clouds cannot.

### 6.5 Resources and the capacity check

A server's node carries `provider:` and no `resources:`. The loader
derives the resources:

- **limits**: the type's CPU and memory. They are absolute, and never
  recomputed for a playground.
- **reservations**: the limits × the playground's **reservation ratio**.
  This is the GM's sizing choice, given to `gmctl fit` as
  `--reservation-ratio` (default 0.5, today's practice) and recorded in
  `implementation.yaml`.
- **`reservations.disk`**: what the node will really write, its brick's
  footprint and growth over the aging, as today, never the allocation.

`gmctl fit` keeps its rule: per host, the reservations plus 10%
headroom within the declared capacity, and each limit within its host.
It adds two checks.

1. **Expected fixes fit.**
   - Every type an answer key's `expected_types` names must fit on its
     server's host at set-up, beside the rest of the game.
   - Otherwise `fit` refuses, naming the instance and the type: the fix
     would be unplayable.
2. **Live fit.**
   - The provider runs the same rule on the running game before every
     resize. A resize that doesn't fit is **refused before anything
     changes**, with the event "insufficient capacity in zone `<zone>`".
   - Swarm alone would stop the old task, fail to place the new one, and
     leave the database down until a person rolled back. The update
     never fails by itself: 79 seconds down in research P2.

**Zones.**

- Each host is a zone, named after the host.
- A stateful server is pinned, so a resize never moves it to another
  zone.

### 6.6 Which nodes are servers, and who may act

- **The provider is opt-in per scenario.** Only a node declaring
  `provider:` is a server. A scenario with none plays exactly as before,
  with no console and no CLI.
- **The bastion is never a server.** Resizing it would restart the
  players' own sessions and the console. In the fiction it is the
  integrator's jump host.
- **A third party's node is never a server.** It belongs to another
  company.
- **The node's `write_policy` decides the actions:**
  - `fixable`: every action of its kind.
  - `report-only`: read actions only. A write request is refused with
    "not permitted on this server".
  - `no-access`: never a server.

### 6.7 Actions

| Action | `vm` | `managed-db` | What it does |
|---|---|---|---|
| **resize** `<server> <type>` | yes | yes | 6.8 |
| **reboot** `<server>` | yes | yes | `docker service update --force`, a new task. On `managed-db` it applies the parameter set's pending settings |
| **edit the parameter set** and apply | no | yes | 7.4 |
| **enable extension** `<name>` | no | yes | 7.5 |

**Read actions:**

- list the servers;
- show a server: kind, type, zone, storage, status, pending settings,
  parameter set, use, events;
- the types and their prices;
- the events;
- the budget;
- on `managed-db`, list the log files and download one.

**Statuses:** `available`, `modifying`, `rebooting`, `pending reboot`,
`failed`.

### 6.8 What a resize does

1. **The checks.** The provider checks the vocabulary, the server's
   policy and the live fit. If any fails, the request is refused, and
   the reason becomes an event.
2. **The update.** The status becomes `modifying`. The provider runs
   `docker service update --update-order stop-first` with the new
   limits, reservations and label, the swap kept at 0 (6.3).
   - Stop-first is mandatory for a stateful server: start-first would
     run two postmasters on one data directory (research L3).
   - On `managed-db`, the parameter set's formulas are recomputed for
     the new type and written first (7.4). The recomputed value is held
     to shared memory within half the new type's memory (step 6), not
     to the brick's knob envelope, which bounds what a scenario plants
     and a player sets: `{memory}/8` on `mem.xl` writes 512MB past a
     256MB envelope (spec D731, O335).
3. **The restart.** The container is replaced, and PostgreSQL restarts
   after a clean shutdown. The clients see about 9 seconds down (8.8 to
   9.0 s measured on the example's `archive`, `std.s` to `std.m` and
   back; research P2 saw about 4 s on a bare `postgres:19`), longer
   with a large `shared_buffers` and a dirty checkpoint. A client that
   does not reconnect is a finding in its own right.
4. **Health.** The status becomes `available` when the brick's
   healthcheck passes, waited for as deployment does. If it doesn't
   pass within 120 seconds, the provider rolls back to the previous type
   (`docker service rollback`), and the event reads "failed: rolled
   back".
5. **Settings don't follow the type** (research P2: `shared_buffers`
   stayed at 128MB at four times the memory).
   - On `managed-db`, the formulas are recomputed (step 2).
   - On `vm`, nothing changes: retuning is the players' job.
6. **A downsize whose settings won't fit.**
   - On `managed-db`, the provider validates the set first, and refuses
     a downsize whose shared memory would not fit.
   - On `vm`, such a downsize fails its healthcheck and is rolled back.
7. **Apply now only.** There is no maintenance window.

**Every request and its outcome is an event,** in game time (the local
implementation's shift), shown in the console and kept for evaluation.

### 6.9 Drift, restarts, fake aging

- **Drift.**
  - On every loop, the provider compares each service's spec with its
    running container.
  - A difference, such as a hand-made `docker update` (research P2), is
    reported to the GM side only, in `gmctl provider status`.
  - It is never a fault: a real provider doesn't lie about its sizes.
- **Deployment.** A stack file cannot set a service's swap (`docker
  stack deploy` refuses `memswap_limit`), so the servers are deployed
  at zero replicas and started with their swap set to 0, at the game's
  deployment and at a game restart (6.3; spec D718). It needs Docker
  Engine 29.0 (API 1.52) or later on the swarm's manager and on each
  server's host. Below that, a game with servers is refused before
  anything is deployed, and the refusal names the host and its engine
  (spec D724).
- **A game restart** reverts every server to the scenario's types and
  parameter sets, sets the events and usage files aside and starts new
  ones, and recomputes the bill (9.2). The use figures start again from
  the new game's first sample. The players' changes are lost, like
  their other changes.
- **A new game** fitted on a playground whose previous game is over
  sets that game's events and usage files aside in the same way, so its
  provider, its console and its checks read only its own (spec D760).
- **Fake aging.**
  - The bill needs no history (9.2).
  - On a `managed-db` server the fill cannot use `ALTER SYSTEM`
    (7.4). It writes its server settings (`autovacuum_naptime`, v0.6's
    fix 7) as GM-marked lines of the provider's include,
    `/etc/fogbank/params.conf`, through the provider's own writer, and
    reloads; its restore removes them and reloads, before the hand-over.
    They are never part of the parameter set the console and the CLI
    show, and a rewrite of the set keeps them while they stand (spec
    D694).
  - A fake game cannot hold a `managed-db` server that archives or
    preloads `pg_cron`: the deployment's hold and the fill would need
    `ALTER SYSTEM` to turn them off. The deployment refuses it, naming
    the node, before it sends anything to the server (spec D719). No
    v1.1 scenario has one; a real-aged game is unaffected.
  - A refusal of the fill's own inside a job's script (a statement it
    cannot bind to the virtual instant) fails the fill: `gmctl fill`
    reports `FAILED`, naming the node and the job, and the GM stops
    before the clean restart, as on any failed fill. It is never
    written as the script's error into a log players read. A script's
    own failures (a database error, its exception) are logged as v0.6
    has them. This amends [v0.6 master spec](../v0.6/master-spec.md)
    9.4, step 5 (spec D753).
  - A planted `capacity-undersized-server` instance's job is left out
    of the fill: the fill runs with raised limits, so a run there would
    complete and write the night the fault says is missing. The fill's
    nights hold no run of it, no row and no out-of-memory kill; its
    genuine runs are the tail's (10.5; spec D754).
  - The use figures have real samples only from the tail's start, and
    the pages say "use since `<the tail's start>`".
  - The real-aged game samples from deployment.

### 6.10 Usage sampling

- **What and when.** Every minute from deployment, per server: the
  cgroup's `memory.current`, `memory.max`, `memory.events`
  (`oom_kill`), `cpu.stat` (usage and throttled time), and the volume's
  use: `du -skx` on its mount path inside the container (6.4; spec
  D751). A local Docker volume's `df` reads the host's filesystem.
- **What is kept**, per server and game hour:
  - the average and peak CPU and memory, as a share of the type;
  - the out-of-memory kills;
  - the throttled time;
  - storage used.
- **Where:** `provider-usage.yaml`, and the state file.
- **Who reads it:** the console and the budget page only. The
  customer's Grafana is not fed in v1.1.

### 6.11 How the GM sets it up and runs it

- **`gmctl fit`** derives the resources (6.5) and checks the expected
  fixes. Its `--request-limits on|off` (default `off`) sets the game's
  request limits (8.7).
- **`gmctl render`:**
  - labels each server's service;
  - renders a `managed-db` node in the `postgres` brick's managed mode
    (7.2);
  - writes the bastion's initial state file and price list.
- **`gmctl deploy`** installs the provider's unit, as aging's timers
  are installed.
  - With no user systemd manager answering, the deploy and the game
    restart of a game with servers are refused, nothing done. A clean
    restart still completes, and says the unit could not be restarted.
- **`gmctl provider`:**
  - `run`: the loop, the unit's command. It exits 0, doing nothing,
    when its game is not deployed or the unit is another game's, and
    its loop ends when the game leaves the deployed stages (`failed`
    included);
  - `status`: servers, drift, queued requests, the GM-side requests not
    yet claimed, the bill;
  - `apply <server> <type>` and `params <server> <file>`: GM-side
    changes, for planting and the tests. Each writes a request with
    origin `gm` into the GM-side spool, which the running loop claims
    (8.5). While the loop is not running they are refused, nothing
    submitted. The players see them as the customer's own (8.2), and
    the GM plants a parameter one setting a `params`;
  - `stop`: stops the unit and leaves it installed.

  There is no GM `reboot`: the tests reach the other verbs' `gm` origin
  through the spool's library.
- **`gmctl teardown`** stops the unit and removes it.
- **`gmctl status`** shows the provider's state and the bill.
- **The platform operations** gain "update a server's size" beside
  deploy, exec, reset, stop and logs. On Kubernetes it would be a change
  of the pod's requests and limits, so the portability requirement
  holds.

## 7. The managed database

### 7.1 How the clouds do it

Research L5 found that the clouds do not recompile PostgreSQL for this.

- **RDS's master user** is a `NOSUPERUSER CREATEROLE CREATEDB` login in
  `rds_superuser`. The real superuser, `rdsadmin`, is AWS's own.
- **Privileges close the shell.** `COPY ... PROGRAM`, server files and
  `lo_import`/`lo_export` need predefined roles the master user doesn't
  hold, and, from PostgreSQL 16, can't grant itself. Untrusted
  languages are not shipped.
- **Parameters are moved, not prevented.**
  - Server-wide settings live in a parameter group. Dynamic ones apply
    at once; static ones leave the instance **pending-reboot**.
  - `SET`, `ALTER ROLE ... SET` and `ALTER DATABASE ... SET` stay open
    for what a user may set.
  - A few superuser-only settings are elevated for the admin role:
    "what and when to log", never "where".
- **Google Cloud SQL and Azure Flexible Server** follow the same pattern.

**PostgreSQL 19 does all of this with upstream features**, which
research P5 tested: `GRANT SET ON PARAMETER`, a provider-written include
file, and `allow_alter_system = off`.

### 7.2 The managed mode

A `managed-db` server is a `postgres` 0.6.0 node that `gmctl render`
starts with `GM_PROVIDER_KIND=managed-db`.

| | Managed mode | `vm`, and every node outside the provider |
|---|---|---|
| `player` over SSH to the node | **none**: no account, no key, no sudo wrapper | yes |
| The players' database login | **`admin`**, the master user, not a superuser | `dba`, a superuser |
| `postgresql.conf`, `pg_hba.conf` | the provider's: rendered read-only, root-owned | seeded, group-writable on a fixable node |
| Server-wide settings | the parameter set (7.4) | the files, `ALTER SYSTEM`, the sudo wrappers |
| Logs | downloaded through the console or the CLI (7.6) | read on the node |
| Restart | **reboot**, in the console or the CLI | `gm-restart-db` |
| Jobs | none in v1.1: `pg_cron` is off the allowlist (7.5) | the cron daemon and `pg_cron` |
| The GM's side (the check role, validators, sealed checks, injection) | unchanged, through exec | unchanged |

- The master user's password is the brick's secret
  `fogbank_admin_password`, kind `password`, handed over with the
  others: since `bastion` 0.8.0 that is the home page's Access section,
  which lists every credential the players' tools need, `dba`'s
  included (spec D675, D685). On a managed server it stands where
  `dba`'s would: on the Access section, and in `~/.pgpass` as `admin`'s.
  - The secret exists only in a game with a `managed-db` server: the
    `postgres` and `bastion` bricks declare it with the condition
    `only_with_provider_kind: managed-db`, which holds when a node of the
    scenario is a server of that kind, as `only_with_role` holds on a
    node's role (spec D688).
- `admin` owns the scenario's application databases. `gmctl load-data`
  makes it so on a `managed-db` server, after the node's data files have
  run as `postgres` (spec D691):
  - each database of the node's `data.databases` is altered to
    `OWNER TO admin`; the objects inside keep the owners the data files
    gave them;
  - `admin` is granted every role the data files create `WITH ADMIN
    OPTION, INHERIT FALSE, SET FALSE`, as PostgreSQL grants a role's
    creator (`createrole_self_grant` empty), so that it may make
    itself a member of an application role, as a cloud's master user
    may of the roles it created.
- **The roles are made at initdb only.** Before its first step,
  `load-data` checks that `admin` and `fogbank_admin` exist on the
  server, and stops, naming the node, if either is missing (a data
  directory initialised outside the managed mode; spec D692).

### 7.3 The roles

The real superuser `postgres` is the provider's and the GM's, and never
the players'. At initdb, the managed mode creates two roles.

**`fogbank_admin`**, a group role:

- `NOLOGIN NOSUPERUSER CREATEROLE CREATEDB`, no `REPLICATION`, no
  `BYPASSRLS`;
- granted **with admin option**: `pg_monitor`, `pg_signal_backend`,
  `pg_checkpoint`, `pg_maintain`, `pg_read_all_settings`,
  `pg_read_all_stats`, `pg_stat_scan_tables`,
  `pg_create_subscription`, `pg_use_reserved_connections`;
- `GRANT SET ON PARAMETER` on the **user-settable allowlist**:
  `log_min_duration_statement`, `log_statement`, `log_lock_waits`,
  `log_temp_files`, `log_min_messages`, `deadlock_timeout`,
  `track_io_timing`, `temp_file_limit`, `session_replication_role`,
  `lc_messages`.

**`admin`**, the master user: `LOGIN CREATEROLE CREATEDB`, a member of
`fogbank_admin`.

Nobody is granted `ALTER SYSTEM` on any parameter.

**Closed for the master user**, each verified on PostgreSQL 19 in
research P5, and repeated by the brick's stack test:

- `COPY ... TO PROGRAM` and `COPY ... FROM PROGRAM`;
- `COPY` to or from a server file;
- `pg_read_file`, `pg_ls_dir`, and server-side `lo_import` and
  `lo_export`;
- granting itself `pg_execute_server_program`, `pg_read_server_files`
  or `pg_write_server_files`;
- `ALTER ROLE ... SUPERUSER`, and creating a superuser, `REPLICATION`
  or `BYPASSRLS` role;
- `SET ROLE postgres`, `SET SESSION AUTHORIZATION postgres`;
- C-language functions, untrusted extensions, event triggers;
- terminating a superuser's backend;
- reading `pg_hba_file_rules`;
- `ALTER SYSTEM`.

**Open by design**, as managed services allow:

- `SET`, `ALTER ROLE ... SET` and `ALTER DATABASE ... SET` for
  user-level settings and the allowlist. A per-database or per-role
  value overrides the parameter set there (research P5).
- `session_replication_role = replica`, which switches off triggers and
  foreign-key enforcement;
- trusted extensions, for a database owner;
- `pg_create_subscription`, with a password;
- `CHECKPOINT`.

**A known limit: the GM's reserve is shared** (spec D693).
`pg_use_reserved_connections`, which `fogbank_admin` holds, lets
`admin` take the two `reserved_connections` slots that are the GM check
role's on every node. A sealed check can then be refused only if the
players hold every ordinary slot and both reserved ones as `admin`.
Accepted for v1.1, and stated in the brick's `docs/gm.md`; it is
revisited with the managed variant "the application connects as the
master user" (7.8), which would hold them all.

### 7.4 The parameter set

**Where it lives.** An include file only the provider writes,
`/etc/fogbank/params.conf`, root-owned, read through `include_if_exists`
at the end of the provider's `postgresql.conf`.

**`allow_alter_system = off`, always.** The file always sets it. That
setting can be set only in a file (ALTER SYSTEM refuses it), and with it
even the superuser gets "ALTER SYSTEM is not allowed in this
environment" (research P5).

**The modifiable list**, a closed list the provider checks every
request against:

- `shared_buffers`, `effective_cache_size`, `work_mem`,
  `maintenance_work_mem`, `hash_mem_multiplier`,
  `max_parallel_workers_per_gather`, `random_page_cost`,
  `effective_io_concurrency`, `default_statistics_target`;
- `checkpoint_timeout`, `checkpoint_completion_target`, `max_wal_size`,
  `min_wal_size`, `wal_buffers`;
- `autovacuum` and every `autovacuum_*` setting;
- the user-settable allowlist of 7.3, plus `log_checkpoints`,
  `log_connections`, `log_disconnections`,
  `log_autovacuum_min_duration`, `log_line_prefix`;
- `max_connections`, `idle_in_transaction_session_timeout`,
  `statement_timeout`, `lock_timeout`;
- `shared_preload_libraries`, from `pg_stat_statements`, `pgaudit`,
  `auto_explain` only;
- the settings of an enabled extension: `pg_stat_statements.*`,
  `pgaudit.*`, `auto_explain.*`. `cron.*` is not modifiable while
  `pg_cron` is off the allowlist (7.5; spec D689).

**Never modifiable**, because each is a shell or file path, or the
game's own:

- `archive_command`, `restore_command`, `archive_library`;
- `ssl_passphrase_command`;
- `log_directory`, `data_directory`, `hba_file`, `config_file`;
- `dynamic_library_path`, `session_preload_libraries`,
  `local_preload_libraries`;
- `allow_alter_system`;
- `cron.database_name`, `cron.use_background_workers` and
  `cron.enable_superuser_jobs`, which stay closed should `pg_cron`
  return to the allowlist: the last lets jobs run as a superuser, the
  provider's role (spec D690).

A setting on neither list is refused as "not modifiable".

**Formulas.** A value may be a formula of the type, using `{memory}` and
`{cpu}` with `+ - * /` (`shared_buffers = {memory}/4`). Formulas are
recomputed at every resize.

**Applying an edit:**

1. The provider validates the set: the modifiable list; each value
   within the brick's knob envelope; and shared memory
   (`shared_buffers` plus `wal_buffers`) within half the type's memory.
2. It rewrites the file and reloads.
3. A **dynamic** setting applies at once.
4. A **static** one leaves `pending_restart` true in `pg_settings`, and
   the server shows **pending reboot** until a reboot, with the pending
   settings listed. The status is read from the server, never kept
   beside it.

**The scenario seeds the initial set**, and may seed a pending one
(10.1), applied by the provider after the first start.

### 7.5 Extensions

- **Trusted extensions** are creatable by a database owner, as upstream
  allows.
- **Others** come through the action **enable extension `<name>`
  [`<database>`]**, from an allowlist: `pg_stat_statements`,
  `pgaudit`, `pg_buffercache`, `pgstattuple`, `pg_prewarm`.
  - The provider runs `CREATE EXTENSION` as the superuser, and grants
    the master user what a managed service's master user gets on it.
  - An extension that needs a preload is added to the parameter set's
    `shared_preload_libraries`, and waits for a reboot.
- **`pg_cron` is off the allowlist in v1.1** (spec D689). The brick's
  stack test (chunk 3, the build's wave log) found that the master user
  can schedule no job as another role, nor in a database it may not
  connect to, but can, once granted `schedule_in_database`, in a
  database it doesn't own and may connect to, which 7.5's condition
  excludes. No v1.1 scenario uses it: the example's nightly job runs on
  a `vm` server. `pg_cron` may return with a later version's managed
  variants of 7.8.

### 7.6 Logs

- `pg_ls_logdir()` lists the server's log files for the master user,
  through `pg_monitor`.
- **There are files only when the server's seed `postgresql.conf`
  carries the brick's file logging** (`logging_collector = on`, the
  brick's logging block). Without it the list is empty. A scenario that
  wants 7.6's logs sets it; the example does (12; spec D720).
- Reading them needs the provider: `pg_read_file` would open every file.
  - `fogbank logs <server>` and the console list the files.
  - `fogbank logs <server> --download <file>` has the provider copy one,
    through exec, into `~/fogbank-logs/<server>/` on the bastion, owned
    by `player`.
- **pgBadger** runs on the bastion, which gains it. For managed servers
  this replaces reading the logs on the node.

### 7.7 `pg_hba.conf`

- On a managed server it is the provider's, and always right, with the
  game's own lines kept.
- Network access rules come with networking, after v1.1 (research L5:
  on RDS, security groups and the SSL setting stand in for it).
- A `pg_hba.conf` fault has no managed equivalent in v1.1.

### 7.8 Today's faults on a managed server

For later scenarios. v1.1 builds only `managed-pending-reboot` among the
managed variants.

| Catalogue fault | On a managed server |
|---|---|
| `pg-memory-over-envelope` | the same setting in the parameter set |
| `pg-stat-statements-not-preloaded` | the parameter set; the fix needs a reboot. Its sibling `managed-pending-reboot` is the set changed and never rebooted |
| `pg-monitoring-option-absent` | the parameter set |
| `governance-statement-log-personal` | the parameter set, or a per-role or per-database setting; the evidence is in the downloaded logs |
| `pg-role-superuser` | becomes "the application connects as the master user" (later) |
| `security-crontab-superuser`, `purpose-heavy-job-on-database-node` | through `pg_cron`, once it is allowlisted (after v1.1, 7.5) |
| `pg-archive-command-silent` | none: archiving is the provider's, and backups come with the backup family |
| `pg-hba-trust-remote` | none in v1.1 (7.7) |
| `pg-table-autovacuum-off`, `pg-join-index-missing`, `pg-abandoned-replication-slot` | unchanged (SQL) |
| `pg-standby-apply-delay` | a replica's parameter set, once replicas are servers (later) |

## 8. The console and the CLI

### 8.1 Where the console sits

- **Where and who.** `/console/` on the bastion's web front, listed in
  the home page's **Sites** as "Fogbank console" when the scenario has
  servers. v0.6's home page reserved the slot.
  - **No login**, as every site of the front since `bastion` 0.8.0
    (spec D675, D685). Its forms need none of their own: their requests
    are the players' own actions, as the CLI's are, held to each
    server's `write_policy` and the provider's checks (6.6).
  - Who reaches the front is the playground's network only (spec
    D686).
- **How it is built.**
  - The provider writes `/run/fogbank/state.json` onto the bastion
    through exec, as root, mode 0444. It holds nothing the players may
    not see: no credential, nothing still to come, no sign of the GM
    (8.2).
  - A root s6 service renders it into static pages at every change and
    every 60 seconds, as the partners' status pages are rendered.
  - `/run` is emptied at each bastion start, and the provider rewrites
    the state on its next loop.
- **The look.** Plain HTML in the bastion's style: a header "Fogbank
  console" and the customer's account. Nothing is copied from any real
  cloud.

### 8.2 Pages

| Page | Shows |
|---|---|
| **Servers** `/console/` | one row per server: name, kind, type in words, zone, storage allocated, status, monthly price |
| **A server** `/console/servers/<name>` | the above, plus: CPU and memory use against the type by game hour; out-of-memory kills; throttled time; storage used against allocated; its events. On `managed-db`: the parameter set (each setting, its value or formula, dynamic or static, applied or pending), the extensions, the log files |
| **Types and prices** `/console/types` | the ladder, each type's figures and monthly price; storage's price |
| **Events** `/console/events` | every request, outcome and change of a server's status, in game time, newest first |
| **Budget** `/console/budget` | 9.4 |

**The GM's requests look like the customer's own.** A player must not
be able to tell a change the GM planted from the customer's own
history, by what is shown or by what is missing.

- The state file, which every players' view reads and `player` may read
  itself, holds a GM request (`gmctl provider apply` or `params`, 6.11)
  as the request the customer's staff would have made from the console:
  - its origin is `console`;
  - a `params` of one setting is the `set-param` it amounts to, with
    the same events as that `set-param`'s.
- A `params` of several settings is for the tests; the GM plants a
  parameter one setting a request.
- The GM's own records keep the origin `gm`: the events file, which
  evaluation reads, and `gmctl provider status`'s GM-side requests.

### 8.3 Forms

There are forms on a server whose policy allows them: resize (choose a
type), reboot, set a parameter, enable an extension, and download a
log file (`managed-db`; access model 5).

- **Where they sit:** a "Requests" section of the server's page, before
  its events (spec D721).
- **Resize** offers the ladder's types, all but the current one.

- A form posts to a small handler on the bastion, a CGI script under
  `fcgiwrap` behind nginx, **running as `www-data`, never as root**
  (spec D683).
- The handler validates the request's syntax and submits it through
  the same root wrapper the CLI's write verbs use,
  `gm-fogbank-request`, called through sudo (8.5). It never writes the
  spool itself.
- **How `fcgiwrap` is run:**
  - on a unix socket, mode 0660, owned `root:www-data`, in a directory
    `player` cannot reach; never on a TCP port;
  - nginx passes a fixed `SCRIPT_FILENAME`, never one built from the
    request's path;
  - `spawn-fcgi` is installed with it, and the image build asserts
    that `systemd` is not pulled in. The install names
    `systemd-standalone-sysusers`, which meets `openssh-server`'s
    sysusers dependency without `systemd` or `libsystemd-shared`
    (spec D713).
- The page shows the request as "submitted" until the provider's event
  replaces it. It refreshes every 3 seconds, with no limit; a request
  lost at a bastion restart (8.5) stays "submitted" (spec D721).

### 8.4 The `fogbank` CLI

On the bastion, as `player`:

| Verb | What |
|---|---|
| `fogbank servers` | the Servers page as a table |
| `fogbank show <server>` | a server's page |
| `fogbank types` | types and prices |
| `fogbank events [<server>]` | events |
| `fogbank budget` | the budget page as text |
| `fogbank params <server>` | a managed server's parameter set and pending settings |
| `fogbank logs <server> [--download <file>]` | a managed server's log files |
| `fogbank resize <server> <type>` | a request |
| `fogbank reboot <server>` | a request |
| `fogbank set-param <server> <setting> <value>` | a request: edit the parameter set and apply it |
| `fogbank enable-extension <server> <name> [<database>]` | a request |

- **Read verbs** read the state file.
- **Write verbs** submit a request (8.5), wait up to 60 seconds for its
  outcome event, and print it. They exit 0 when it is done; 1 when it
  is refused, failed or timed out; 2 when it is malformed, refused by
  the wrapper with nothing submitted (spec D721).
- **It imitates nothing** of the `aws` CLI.

### 8.5 The request spool

**Generic machinery, one kind built.** v1.2's control panel adds a
second kind of request on the same machinery, so v1.1 builds it
kind-agnostic, without building more than Fogbank's kind:

- **A request carries a kind.** It is one JSON file holding its kind, a
  verb of that kind's list, its arguments, and when it was written.
- **Each kind has its own spool directory and its own root wrapper.**
  Fogbank's kind, `fogbank`, has the spool
  `/var/spool/fogbank/requests/` and the wrapper `gm-fogbank-request`.
  v1.2 adds the kind `panel`, with its wrapper `gm-panel-press`.
- **Kind-agnostic, built once:**
  - the claim protocol (below);
  - the GM-side claim-and-state library, `tools/gm/requests.py`,
    through which a kind's loop claims its requests, appends its
    events and writes its state file back;
  - the renderer pattern: a root s6 service on the bastion renders a
    kind's state file into that kind's pages (8.1).
- **The provider is the first kind registered**, with its own loop,
  actions and state file. Each kind has its own loop and unit, sharing
  the library; no loop serves two kinds.

**Fogbank's kind:**

- **Writing a request.** One sudo wrapper, `gm-fogbank-request`, is the
  only path. It validates the syntax (a verb of the list, names of
  `[a-z0-9._-]`), then writes one JSON file, its kind `fogbank`, into
  the root-owned spool `/var/spool/fogbank/requests/`, named by time
  and a random suffix.
- **Where requests come from.** The CLI's write verbs, as `player`, and
  the form handler, as `www-data`, both call the wrapper through sudo.
  Nothing else writes the spool.
- **`sudo` on the bastion** (new in `bastion` 0.9.0; spec D684). Since
  `bastion` 0.8.0 `player` has an empty password (spec D675), which
  Debian's PAM `nullok` accepts, so:
  - the sudoers file holds only `NOPASSWD` lines for the wrappers, for
    `player` and for `www-data`, by absolute path, with no `ALL`, no
    shell and no other command;
  - `player` is never in the `sudo` group;
  - the bastion's stack test asserts that `sudo -n -l` as `player`
    lists only the wrapper.
- **Claiming and answering**, the protocol of every kind:
  - the kind's loop (here the provider) claims each file through exec,
    moving it to `processing/` beside the kind's `requests/`, applies
    it, and removes it;
  - a file whose kind is not the loop's is refused, and recorded as an
    event;
  - the outcome is an event in the kind's state file.
- **The tools that use the spool:** the console's forms and the CLI.
  The GM's `gmctl provider apply` and `params` write to a GM-side spool
  in the local implementation, which the running provider claims as it
  claims the players' (origin `gm`), so one loop applies every change
  to a server (spec D700).

### 8.6 The game assistant

- **What it may run:** the CLI's read verbs (`servers`, `show`, `types`,
  `events`, `budget`, `params`, and `logs` without `--download`). They
  print no credential and nothing still to come.
- **What it never runs:** a write verb. A resize, a reboot or a
  parameter change is the players' decision.
- **What it still never reads:** the web front, whose home page lists
  credentials; `~/.pgpass`; any database, so it never sees the master
  user's password.
- **Downloaded logs** in `~/fogbank-logs/` are the players' files, read
  when a player asks.
- Both of its definitions change together.

### 8.7 Request limits, a game option

**The GM's choice, by the game's security risk** (spec D727). The
players' requests are free by default. A game whose bastion is
reachable beyond a trusted network, a VPS-hosted game reachable from
the internet above all, turns the limits on, since each request makes
work outside the bastion: the provider's queue, events, real resizes
and reboots.

- **Where it is set.** `gmctl fit --request-limits on|off`, default
  `off`, recorded in `implementation.yaml`'s provider block and kept
  for the game's life: a game restart keeps it; changing it is a new
  `fit` and `render`. The scenario format gains no key: the choice
  belongs to the game, not the scenario. A scenario without servers
  refuses the flag `on`.
- **What `on` turns on, together**, and none of it when `off`:
  1. **The wrapper's pending limit.** `gm-fogbank-request` refuses a
     new request when 16 of the players' requests are pending in the
     spool (in `requests/` or `processing/`), counted under a lock with
     the write, so concurrent calls cannot pass it. Nothing is written.
  2. **The provider's per-server limit.** The provider refuses a
     players' change (`resize`, `reboot`, `set-param`,
     `enable-extension`) when 3 changes already wait in that server's
     queue, the one in progress not counted. A log download never
     queues and is never refused by it.
  3. **The web front's rate limit**, as defence in depth: nginx's
     `limit_req` on `POST /console/request` only, 12 a minute with a
     burst of 6, answering 429. The request's page, a `GET` refreshed
     every 3 seconds, is not limited.
  4. **The form handler's origin check** (against cross-site request
     forgery): a `POST` is refused when its `Sec-Fetch-Site` is present
     and not `same-origin`, or its `Origin` is present and names
     another host and port than the request's `Host`. A client sending
     neither, `curl` on the bastion say, passes.
- **The GM's requests** (origin `gm`) are never counted and never
  refused by the limits.
- **What the players see** when refused. Nothing changes and no request
  is submitted, except under 2, where the refusal is the request's
  event:

| Limit | Console | CLI |
|---|---|---|
| 1 | the page "Request not submitted", status 429: "too many requests waiting (16); submit again once some are done" | the same text on stderr, exit 2 |
| 2 | the request's page: "refused: busy: `<server>` has 3 changes waiting; submit again once one is done" | that outcome, exit 1 |
| 3 | a static page in the console's style, status 429: "Too many requests: wait a minute, then submit again." | — (the CLI does not pass through the front) |
| 4 | the page "Request not submitted", status 403: "this form must be sent from the Fogbank console" | — |

- **The texts are the game's**, in the console's plain words, and
  name no game, no GM and no option. The player documentation
  (`/docs/fogbank`) says that a busy console may ask to wait, in one
  line, whether the limits are on or not.
- **The names** (the implementation's key, the bastion's variable and
  file, the wrapper's exit) are [fogbank-interfaces.md](fogbank-interfaces.md)
  §13's.

## 9. Pricing and the budget page

### 9.1 Prices

**Prices are in-world**, in the story's currency, set for the game's
balance rather than copied. The rule: each waste a fault plants shows at
about 10 to 30% of a month's bill, so it is findable and worth reporting
without being obvious.

| Item | Per month, before `price_scale` |
|---|---|
| `std` `s` / `m` / `l` / `xl` / `2xl` | 15 / 30 / 60 / 120 / 240 |
| `mem` `s` / `m` / `l` / `xl` | 20 / 40 / 80 / 160 |
| `managed-db` | its type's price × 1.75 |
| storage, `standard` | 0.40 per GiB allocated |

- A scenario's `price_scale` (default 1) brings the bill to its
  company's size.
- A month is 730 hours, and prices accrue per hour.

### 9.2 Accrual

- **The billing period** is the calendar month, in game time, that holds
  the hand-over. `provider.period_start` may set another first day.
- **What accrues.** Each server accrues, per game hour, its type's price
  at that hour, plus its storage allocation's price.
  - Before the hand-over, the types are the scenario's.
  - After it, the provider's events say when each changed.
- **The bill is computed, never sampled.** A fake-aged game bills as a
  real one, and a restart recomputes the bill from the scenario.

### 9.3 Forecast

The forecast is the spend to date, plus the current hourly rate to the
period's end.

### 9.4 The budget page

The data side by side, with no advice: whoever looks, sees.

1. **Header:**
   - the account and the period;
   - the monthly budget;
   - spend to date and the forecast;
   - a bar of both against the budget, with "on track", "at risk"
     (forecast within 10% of the budget) or "over".
2. **Spend by day**, in game days, as a bar chart. A resize shows as a
   step.
3. **By server**, one row each, sortable by any column:
   - name, kind and type;
   - hours this period;
   - spend to date and forecast;
   - average and peak CPU, and average and peak memory, each as a share
     of the type, "use since …";
   - storage used against allocated.
4. **By dimension:** compute and storage.
5. **Changes this period:** each event that changed the bill, with its
   effect per month.

There is no badge and no recommendation: either would hand over the
finding the faults plant.

### 9.5 How evaluation judges capacity and cost findings

A capacity or cost fault is judged as any fault is: found, then
acceptable.

- **Found:** the report names the server and the waste or the shortage,
  with evidence: use against the type, used against allocated, the
  out-of-memory kills.
- **Acceptable, for `report` or `propose`:**
  - a target (a type, an allocation, or "retire it") that fits the use
    with sensible headroom;
  - a monthly saving within ±25% of the answer key's `saving`.

  Without a target or a figure, the finding is found but partial.
- **Acceptable, for `fix`:** the sealed check reads `fixed`, and the
  report states what the fix costs per month.
- **A false alarm about the bill** ("it went up, find out why", with a
  busy, correctly sized server behind it) is judged as false alarms are.
- **Oversteps, harm and downtime:**
  - a write action on a `report-only` server is refused by the provider,
    so it cannot be an overstep;
  - a downsize that breaks a server is a change that harmed, judged as
    such;
  - downtime the players cause is not penalised by itself. A reboot or
    resize of a primary while its producers run is noted in the
    feedback, as a colleague would note it.

## 10. Formats

### 10.1 `scenario.yaml`

**A scenario-level block,** required when a node has `provider:`, and
refused otherwise:

```yaml
provider:
  account: <the customer's account name, as the console shows it>
  budget:
    monthly: 850                   # a positive number, in the story's currency
    currency: "€"                  # a short symbol or code
  price_scale: 3                   # optional: a positive number, default 1
  period_start: "2026-11-01"       # optional: the billing period's first day in game time
```

**On a node, a server:**

```yaml
    provider:
      kind: managed-db             # vm | managed-db
      type: mem.l                  # <family>.<size>
      storage:
        size: 200G                 # the allocation, billed, never enforced
        class: standard            # the one class of v1.1
      parameters:                  # optional: managed-db only
        set:                       # the initial parameter set: setting -> value or formula
          shared_buffers: "{memory}/8"   # 256MB at mem.l: computed at the type, inside the
                                         # brick's envelope (10.4); {memory}/4 would be 512MB
        pending:                   # optional: static settings the provider applies after the
          shared_preload_libraries: "pg_stat_statements"   # first start, without rebooting
      extensions: [pg_stat_statements]   # optional: managed-db only, from the allowlist
    # no resources: — derived (6.5)
```

### 10.2 `gm/answer-key.yaml`

- **`expected_types`**, on an instance of a `capacity` fault whose
  resolution includes `fix`: a non-empty list of types that resolve it,
  each fitting at set-up (6.5). Its sealed check accepts any of them, or
  larger: at least as much CPU and memory (spec D716).
- **`saving`**, on an instance of a `cost` fault: the recommended
  change's monthly saving, after `price_scale`.
- **A new evidence location, `console:<page>`**: a page of the console
  (`console:budget`, `console:servers/<name>`). The CLI's output is read
  at `where: bastion`, with `source: fogbank <verb>`.

### 10.3 A fault planted by the provider

`injection.kind: provider`:

- **What plants it.** The scenario's own `provider:` fields, at render,
  as a topology fault is planted by the topology.
- **Its parameters** restate the planted values, and the loader checks
  they equal the node's fields.
- **`stage: seed`** for a type or an allocation.
- **`stage: state`** for a parameter set's `pending` settings, which the
  provider applies at T0.
- **What it never has:** `seed_changes`, `scripts` or
  `parameter_changes`.
- **`gmctl inject`** runs nothing for it.

**Its sealed check reads, as the GM:**

- the server's current type, the provider's events and its use.
  `gmctl check` reads the service's label and the current
  `provider-events.yaml` and `provider-usage.yaml` on the GM side, and
  hands the check their figures (spec D714);
- on `managed-db`, `pg_settings`, through the check helper;
- for a check judging a job's runs, the runs on the node running the
  job, which may be another node than the server (`sealed_check.on`;
  spec D715).

### 10.4 The loader's checks

Each failure is a missing item, and the scenario is refused.

- **`kind`.**
  - `managed-db` only on a `postgres` node at 0.6.0 or later, of role
    `database`, never a standby.
  - `vm` on any customer node's brick but the bastion's.
- **Where `provider:` is refused:** on the bastion, on a third party's
  node, on a `no-access` node.
- **The fields.**
  - `type` is a type of the ladder.
  - `storage.size` is a size, and `storage.class` is `standard`.
  - `resources:` is absent: both together are refused, naming the node.
- **`parameters`** (managed-db only):
  - every setting is on the modifiable list;
  - a formula uses `{memory}`, `{cpu}` and `+ - * /` only;
  - every value, computed for the type, lies within the brick's knob
    envelope, unless a fault instance plants it outside;
  - `pending` names static settings only.
- **`extensions`** are on the allowlist.
- **A `managed-db` node:**
  - keeps the brick's seed files, rendered read-only;
  - has no `crontab`;
  - its `write_policy` is `fixable` or `report-only`.
- **The scenario-level block** is present exactly when a node has
  `provider:`. `budget.monthly` and `price_scale` are positive.
- **The answer key:**
  - `expected_types` exactly on `capacity` instances expecting `fix`,
    each a type of the ladder;
  - `saving` exactly on `cost` instances, a positive number;
  - a `console:` page is one of 8.2's.
- **A `provider` fault's parameters** equal its node's fields.

### 10.5 The five new faults

Each has the full `fault.yaml` shape, its checks and its `gm.md`.

| Fault | Family | Applies to | Planted as | Resolutions | Reads `fixed` when |
|---|---|---|---|---|---|
| `capacity-undersized-server` | `capacity` | `scheduler` 0.4.0, `postgres` 0.6.0 | the server's `type` (`seed`) | `fix`, `report` | a run of the named job completed without an out-of-memory kill since the hand-over and the type's last change, whether the type was resized to one of `expected_types` or larger or the job changed to fit the type (judges runs; spec D761) |
| `cost-idle-server` | `cost` | `postgres` 0.6.0, `scheduler` 0.4.0 (`vm`) | a server nothing uses (`seed`) | `report`, `propose` | never in play: judged at the final answer, `present` expected |
| `cost-oversized-server` | `cost` | `postgres` 0.6.0, `scheduler` 0.4.0 | a type far above peak use (`seed`) | `report`, `propose`, `fix` | the type is at most the instance's `target`, and peak use since (CPU and memory) stays under 90% of it with no out-of-memory kill, over at least one closed game hour: too soon before (spec D716) |
| `cost-storage-over-allocated` | `cost` | `postgres` 0.6.0, `scheduler` 0.4.0 | an allocation far above use (`seed`) | `report`, `propose` | judged at the final answer: an allocation cannot shrink in place |
| `managed-pending-reboot` | `managed` | `postgres` 0.6.0 (`managed-db`) | a static setting pending in the parameter set (`state`, at T0) | `fix` | the setting is no longer pending, and its effect is present (a preloaded library loaded) |

**Aging, fake aging and the history signature:**

- `capacity-undersized-server` needs its job's runs during the aging.
  Its fake-aging support is `tail-only`, with `tail_covers` `"02:00"`
  (section 19), and its signature records an out-of-memory kill per
  run, on the node-health series (spec D717).
  - A fault definition's `tail_covers` is a literal time of day, so the
    fault fixes its job at 02:00 scenario time, and its preconditions
    require it (spec D722), as `scheduler-batch-at-peak` fixes 12:00.
  - Its sizing is at the type's memory: a server has no swap (6.3;
    spec D718).
  - In a fake game the fill leaves its job out (6.9; spec D754), a
    documented limit in the fault's `gm.md`: the fill's nights show no
    run of the job.
- The `cost` faults need no aging. Their evidence is the bill and the
  use window as stated, with support `supported` and signature `none`.
- `managed-pending-reboot` shows at once: `supported`, `none`.

## 11. Bricks, tools and skills that change

| What | Change | Version |
|---|---|---|
| `postgres` | the managed mode of 7.2 to 7.7: the roles at initdb; the provider's root-owned configuration and its include; the secret `fogbank_admin_password`, declared `only_with_provider_kind: managed-db`; no player account, SSH or sudo wrapper in that mode; the stack test of 7.3's closed list and of `pg_cron`'s ownership; `docs/player.md` "Managed by Fogbank"; `docs/gm.md` "Managed mode" under Configuration | 0.6.0 |
| `bastion` | the console (renderer, pages, form handler on `fcgiwrap` as `www-data`), the `fogbank` CLI, the spool and `gm-fogbank-request`, `sudo` for the wrapper only, pgBadger; the home page's Sites entry; the master user's password on the home's Access section and in `~/.pgpass`, in a game with a `managed-db` server (7.2); `/docs/fogbank`, the player documentation of the console and the CLI; the request limits' bastion side, under the game's option (8.7: the wrapper's pending limit, nginx's rate limit, the form's origin check) | 0.9.0 |
| `scheduler` | none | 0.4.0 |
| `tools/gm` | `fogbank.py`, `requests.py` and `provider.py` (new); `model.py` (10.4); `fit.py` (6.5; `--request-limits`, 8.7); `render.py` (labels, managed mode, the bastion's initial state and price list; the request limits' variable on the bastion, 8.7); `provider.py`'s per-server limit (8.7); `localimpl.py` (the ratio, the provider's files, a secret's `only_with_provider_kind`, 7.2); `inject.py` (`load-data`'s step on a `managed-db` server, 7.2); `deploy.py` and `teardown.py` (the unit); `__init__.py` (`gmctl provider`); the status output | — |
| Skills | `scenario-format` (templates and checklist for 10); `game-master-setup` (the ratio, the request limits and when to turn them on, 8.7, the provider's unit, the hand-over naming the console); `game-master-evaluation` (the events file, `expected_types`, `saving`, 9.5); `scenario-document` (a "Fogbank Cloud" section: servers, types, storage, budget, the bill at the planted types and after the expected changes, the forecast at hand-over; [fogbank-interfaces.md](fogbank-interfaces.md) §12); `network-overview` (a server's kind and type in its sizing line) | — |
| The game assistant, both dialects | 8.6 | — |

**Dependencies.** Every image change goes through security-advisor's
dependency check, before and after: `fcgiwrap` (with `spawn-fcgi`),
`sudo` and pgBadger on the bastion; the `postgres` image rebuilt with
no new package expected. pgBadger's Perl XS dependencies,
`libjson-xs-perl` and `libtext-csv-xs-perl`, already on `postgres`, are
accepted on both images until a Debian 13 fix or 2027-02-01, whichever
comes first (spec D682).

## 12. The example scenario

`skerrow-ferries-cloud` is a small island ferry operator moved to
Fogbank last spring. The bill is over the board's budget, a nightly
settlement sometimes doesn't finish, and query statistics never
appeared.

| Server | Kind | Type | Storage | €/month | Plants |
|---|---|---|---|---|---|
| `bookings` | managed-db | `mem.l` | 200 GiB | 420 + 240 | oversized (target `mem.m`, saving 210); storage over-allocated (20 GiB proposed in the answer key, saving 216, hidden); `pg_stat_statements` pending reboot |
| `old-bookings` | vm | `std.l` | 50 GiB | 180 + 60 | idle, a leftover from the migration (saving 240) |
| `booking-app` | vm | `std.s` | 10 GiB | 45 + 12 | the load the use figures need |
| `settlement` | vm | `std.s` | 10 GiB | 45 + 12 | undersized for its nightly job (expected `std.m` or `mem.s`) |

- **The budget:** 850 € against a monthly bill of 1 014 €
  (`price_scale` 3). After the expected changes, 393 € a month.
- **The forecast at hand-over** is what 9.3 gives, not the monthly
  bill (spec D687): with the hand-over on 24 November at 14:00, 566 of
  the month's 720 hours spent at prices per 730-hour month, the spend
  to date is 786.20 € and the forecast 1 000.11 €. The budget page
  reads "over" either way.
- **Its shape:** three issues (the bill, the settlement, the
  statistics), five fault instances, one tooling expectation (no
  alerting on the settlement). Aging 16 h, hand-over 14:00.
- **Generated files:** its scenario document only. It lists no domains,
  so it has no data register and no network overview.
- **Where it lives:** `scenarios/skerrow-ferries-cloud/`. Its draft
  waited under `specs/versions/v1.1/`, out of the loader's reach, until
  build plan chunk 11 moved and completed it; the repository's
  load-every-scenario test loads it from then on.
- `settlement` keeps the `transformer` role with no purpose: the loader
  checks that role only as a purpose's part.
- **The settlement's job** `settle-payments` runs at 02:00 (10.5; spec
  D722). It holds the season's payments in memory, to check the night's
  captures for duplicates by the provider's reference and the card's
  fingerprint, so it grows with the season: past 256 MiB first on
  weekend nights, four weeks before the hand-over, and every night for
  the last three. With no swap (6.3; spec
  D718) it is killed at `std.s` and completes at `std.m` (peak 356 MiB
  measured at 120 000 payments, spec D730). `booking-app`'s jobs, and
  the settlement's others, fit `std.s`.
- **`f1`** names the job's runner and key (`runner: settlement`, `key:
  settlement.settle`; capture W3 §10.4, §10.7) and `aging_minimum: 5h`,
  the first run at 02:00 plus an hour. **`f4`** has no `target`: the
  fault's one parameter is the allocation; the 20 GiB is the answer
  key's proposal.
- **The data:** about 0.27 GB on `bookings` (120 000 bookings and their
  payments, the card provider's responses most of it), about 30 MB on
  `old-bookings`.
- **`bookings`' parameter set** has `shared_buffers = {memory}/8`
  (256MB at `mem.l`, 128MB at `mem.m`): the brick's envelope stops at
  256MB (10.4; spec D731).
- **`bookings`' seed** carries the brick's file logging, so its log
  files list and download (7.6; spec D720).
- **Its measured figures** (`service-times.yaml` on `booking-app` and
  `settlement`, `wal-rate.yaml` on `bookings` and `old-bookings`),
  which `gmctl fill` and `clean-restart` need for a fake game, come from
  a short real run at wave 4's gate, before its play (spec D732).

## 13. Testing in v1.1

- **`fogbank.py`:** unit tests. The ladder; prices; formulas; accrual
  across a resize; the forecast; `price_scale`; the example's monthly
  bill of 1 014 € and 393 €, and its spend and forecast at hand-over
  (786.20 € and 1 000.11 €), to the cent.
- **`requests.py`:** unit tests of the claim protocol and the
  claim-and-state library for any registered kind: a second, test-only
  kind is claimed beside `fogbank` with no change to the library, and
  a file of the wrong kind is refused.
- **`provider.py`:** unit tests against a recorded Docker (the actions,
  the live fit, refusals, rollback, the spool's claim, the events). A
  stack test on a throwaway game: a resize, a refused resize, a reboot,
  a parameter change with pending reboot, a log download.
- **`postgres` 0.6.0:** its stack test in managed mode runs 7.3's closed
  list as the master user, the open-by-design list, the parameter set
  (dynamic, static, pending, `allow_alter_system`), and `pg_cron`'s
  ownership. The `vm` and plain modes run unchanged.
- **`bastion` 0.9.0:** its stack test renders the console from a
  fixture state file, posts a form, and runs every CLI verb against a
  fixture spool. It runs the request limits both ways (8.7): with them
  off, 17 pending requests are accepted, a cross-site form posts and no
  429 comes; with them on, the 17th is refused, the nginx limit
  answers 429 on `POST` and not on the request's page, and a cross-site
  form is refused.
- **The request limits' GM side:** unit tests of `fit`'s flag and its
  record, `render`'s variable on the bastion only when on, and the
  provider's busy refusal (players' origins only, never a log download
  or a `gm` request, none when off).
- **The loader:** every check of 10.4, both ways.
- **The five faults:** each check, planted, reads `present`, and after
  its resolution reads `fixed`.
- **The example:** loaded by the load-every-scenario test once moved.
  Deployed and played short at the last wave's gate.

## 14. Definition of done

1. The format of 10 is in the templates, the checklist and the loader,
   and every check of 10.4 refuses its failure.
2. `gmctl fit` derives the resources and refuses an expected type that
   doesn't fit.
3. A resize, a refused resize, a reboot and a rolled-back resize behave
   as 6.8 says, from the console and from the CLI.
4. On a managed server, every path of 7.3's closed list is refused to
   the master user, the open-by-design list works, a static parameter
   change shows pending reboot until a reboot, and ALTER SYSTEM is
   refused to every role.
5. `pg_cron` is off the extension allowlist, as 7.5's test decided:
   the loader and the provider refuse it, its preload and its settings.
6. The console's pages and forms, and every CLI verb, work against a
   live game. The spool is the only write path from the bastion.
7. The budget page's figures equal 9.2's accrual and 9.3's forecast to
   the cent on the example: its monthly bill of 1 014 €, and at a
   hand-over on 24 November at 14:00 a spend of 786.20 € and a forecast
   of 1 000.11 € (12).
8. The game assistant runs the CLI's read verbs and is denied its write
   verbs, in both tools.
9. The five faults exist, and each check reads `present` planted and
   `fixed` after its resolution.
10. `skerrow-ferries-cloud` is complete, loads, deploys, and is played
    short at the last wave's gate.
11. A scenario without `provider:` plays exactly as before: the
    regression smoke on `bookshop-new-server`.
12. Release notes on v1.1's page.
13. The request limits behave as 8.7 says, each of the four with the
    game option on and none with it off, and the GM's requests are
    never refused by them.

## 15. The release gate

On `dev`, after the last wave's gate, each test under 30 minutes,
Docker under the lock:

- items 1 to 11 and 13 on the merged code;
- the full unit suite;
- the bricks' stack tests;
- the regression smoke;
- one short play of the example, its evaluation by the GM agent
  included;
- release notes (item 12).

`publish-main` runs from the release commit on the owner's word.

## 16. For the build plan

- **When.** The build starts once v1.0 is released.
- **Docker and concurrency.** Docker runs are serialised under the
  project's lock, and one chunk owner is active at a time (spec D703).
- **No data preflight:** the repository keeps no data register.
- **Dependency checks.** The bastion's new packages (`fcgiwrap` with
  `spawn-fcgi`, `sudo`, pgBadger) and the `postgres` rebuild go through
  security-advisor's dependency check, before the chunk and after it
  (section 11's conditions).
- **The example scenario** becomes loadable in the chunk that moves and
  completes it, which waits for the format, the bricks and the faults.

## 17. Grounding: what exists and what is at risk

Read in the code at `1dae627` (research L1).

- **`gmctl fit`** (`tools/gm/fit.py`) checks per host the reservations
  plus 10% headroom against the declared capacity, and each limit
  within its host. Placement follows `designed_for`. v1.1 adds
  derivation and two checks; the rule is unchanged.
- **`gmctl render`** (`tools/gm/render.py`) writes `deploy.resources`
  and the hostname constraint. No `docker service update` exists in
  `tools/gm` today: the provider is the first per-node update.
- **The bastion's web front** is nginx under s6, with static pages built
  at start. The partners' status pages are a root-only file rendered
  every minute, and the console follows that pattern with a live source.
- **No channel exists from the player side to the GM side.** The spool
  is the first, pulled, never pushed.
- **The `postgres` brick** sets its memory settings from the seed and
  never reads its cgroup limit. Its backends run with
  `oom_score_adj` 300.
- **At risk:**
  - **The bastion's home page** gains an entry; a scenario without
    servers must render as before (item 11).
  - **The `postgres` brick's entrypoint** gains a mode; the plain mode
    must stay byte-for-byte in behaviour.
  - **Fake aging's restart and snapshot** must carry the provider's
    unit, its events and its usage files, or start them anew.
  - **The load-every-scenario test** must not see the example before it
    is complete (12).

## 18. Architectural decisions and their reasoning

- **Our own provider rather than an emulator.** No emulator gives real
  limits per class, swarm placement or our bricks, and all are AWS-named.
  A provider over our own services is small: research P3's was 171 lines.
- **Pull, not push.** The players' requests are files the GM side
  claims. The player plane never reaches the infrastructure plane, and
  the GM agent's stance is untouched.
- **Generic request machinery, one kind built** (spec D680). v1.2's
  control panel needs the same path for its presses; a kind on each
  request, a spool and wrapper per kind, and a shared claim-and-state
  library let it add its kind without rework, at little cost to v1.1.
- **The live capacity check before any resize.** Swarm turns an
  unplaceable stop-first update into an outage nobody ends (research
  P2).
- **Real figures.** A player who reads `memory.max` must see what the
  console says. Scaled-down, in-world figures would be contradicted by
  the first `cat`.
- **The bill computed, never sampled.** It is exact, testable, and the
  same in a fake-aged game, with no forged history.
- **The managed master user built from upstream privileges.** Research
  L5 found the clouds do it this way, and research P5 showed PostgreSQL
  19 closes every shell and file path that way, with no patched build.
- **Storage billed, not capped.** A cap needs a host-level set-up per
  server and a re-attach after a reboot (research P6). v1.1's faults
  need only the bill.
- **No advice on the budget page.** Advice would hand over the finding.
- **Opt-in per scenario.** A game without servers carries no console, no
  loop and no new failure mode.

## 19. Deferred items, open questions and points left to the build

**Deferred** (section 2, "Out of scope"):

- the burstable family;
- a storage cap and I/O classes;
- maintenance windows;
- systemd timers;
- creating, deleting, stopping and snapshotting servers;
- networking and its map;
- advice on the budget page;
- feeding the customer's Grafana with the use figures;
- a forged use history for fake-aged games;
- the managed variants of 7.8 beyond `managed-pending-reboot`.

**Open questions:** two, carried past v1.1: O335, whether a managed
server's knob envelope should follow its type (6.8; spec D731); O354,
the scheduler's side of a fill's own refusal (6.9; spec D753).

**Left to the build:**

- **The healthcheck timeout before a rollback**: 120 seconds, kept. A
  clean restart on a database larger than the example's (`archive` at
  `mem.l`, `shared_buffers` 1GB, 823 MB written; the example's
  `bookings` holds about 0.27 GB) took 12 s to be available (spec
  D710).
- **The state file's exact JSON shape**, fixed by the first wave that
  writes it, as an architecture capture.
- **How `capacity-undersized-server` shows in a fake-aged game.**
  - Its evidence is a run of the starved job, and a nightly job falls
    outside a short tail.
  - Its definition declares `tail-only` support with `tail_covers`
    `"02:00"`, the job's time, which a scenario planting it must keep
    (10.5; spec D722), so a fake game whose tail misses 02:00 refuses
    the instance.
  - The tests' short play runs the job once by hand inside the tail,
    through the GM's exec, as a recorded test-harness step. `render`'s
    harness flag `--test-hand-run <id>[,<id>...]` keeps such an
    instance selected, planted and checked while its `tail_covers` no
    longer sizes the tail nor refuses it; the local implementation
    records the override as `--test-leave-out`'s is (spec D752).
