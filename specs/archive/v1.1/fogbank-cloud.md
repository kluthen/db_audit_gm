> **Archived 2026-12-23.** Consolidated into the v1.1 master spec on 2026-11-24, and v1.1 released on 2026-12-07 (`main` `60bad1f8`, tag `v1.1`). Live summary: [v1.1 page](../../versions/v1.1/README.md). Relative links were written from `specs/versions/v1.1/`: `master-spec.md` is in `../../versions/v1.1/`; the four drafts link to each other here.

> **Consolidated 2026-11-24** into the [v1.1 master spec](master-spec.md), which wins where they differ (spec D643; its questions O314–O325 closed by D631–D642). Kept as the working record until v1.1 is archived. Written for v1.0 (spec D625) and moved here when the owner made Fogbank its own version; its links to `../../open-questions.md` and the scenario now point at the v1.1 tree.

# v1.1 (drafted for v1.0) — Fogbank Cloud: the provider

Status: draft v1, 2026-11-24.

**What is ruled:**

- Fogbank Cloud is built in v1.0, after the junior week (D625).
- The cut is the research's first cut plus the managed database (D626).
- Its name is Fogbank Cloud (D627).
- It uses real figures on AWS's principles (D628).
- It has pricing and a budget page (D629).

Everything else is **(proposed)**, with its question in
[open-questions.md](../../open-questions.md) (O314 to O325) for the
owner's batch.

**The split drafts:**

- this document: the provider, types and storage, fit, the actions, the
  GM's set-up;
- [fogbank-managed-db.md](fogbank-managed-db.md): the managed database;
- [fogbank-console.md](fogbank-console.md): the console, the CLI,
  pricing, the budget page, metrics, the assistant;
- [fogbank-formats.md](fogbank-formats.md): the formats, the loader's
  checks, the capacity and cost faults, the bricks that change.

The worked example is the scenario
[`skerrow-ferries-cloud`](../../../scenarios/skerrow-ferries-cloud/scenario.yaml).

**The research behind it** is on branch `research/fake-cloud`, under
`specs/research/fake-cloud/`, and is cited, never copied:

| Commit | What it holds |
|---|---|
| `353948f` | integration draft v2 |
| `071f822` | P1, emulators |
| `3f716f8` | P2, a live resize under swarm |
| `d19b423` | P3, a minimal provider |
| `6459dc2` | P4, systemd under swarm |
| `738f757` | P5 (managed role) and P6 (disk) |
| `8c83d7e` | log L5 (RDS/Aurora master user) and L7 (the name check) |
| `2248162` | log L6 (storage, I/O, burst) |
| `e7a4088` | the rulings recorded there |

Below they are written "research P2", "research L5" and so on.

## 1. Concept and objective

Most production PostgreSQL a DBA meets today runs at a cloud provider.
The owner: "part of the DBA job today is to work with such tools". v1.0
gives the game one, **Fogbank Cloud**: fictional, with our own layout
and no AWS-style IAM (D205).

A scenario that opts in presents some of its nodes as Fogbank
**servers**. Each server has:

- a **type** (CPU and memory);
- a **kind**: a plain server, or a managed database;
- a **storage** allocation;
- a **price**.

The players get the **Fogbank console** on the bastion's home page and
the **`fogbank` CLI** on the bastion. With them they can:

- read servers, types, events, metrics and the budget;
- resize a server and reboot it;
- on a managed database, edit its **parameter set** and enable
  extensions.

This makes three things playable that were not:

1. **Capacity as play.** The undersized transformer (D204), recorded
   since v0.4 as reportable only, becomes a fix.
2. **Cost as a finding.** An idle or ill-sized server costs money on a
   budget page whoever looks can read (D629).
3. **The managed database as a DBA meets it.** There is a master user
   that is not a superuser, server-wide settings live in a parameter
   set, a static change waits for a reboot, and logs are downloaded
   (D626).

**Scope in v1.0** (D626):

- the provider;
- the `std` and `mem` families;
- storage sized and billed, not capped;
- the kinds `vm` and `managed-db`;
- resize, reboot, parameter sets, pending reboot, enable extension, log
  download;
- the console with its budget page, and the CLI;
- pricing;
- the assistant's read verbs;
- the capacity and cost faults of
  [fogbank-formats.md](fogbank-formats.md) section 4;
- one example scenario.

**Out of v1.0** (proposed, O324):

- the `burst` family and CPU credits;
- a storage cap and I/O classes;
- maintenance windows for resizes;
- systemd timers;
- creating, deleting, stopping or snapshotting servers;
- networking: security groups, network interfaces, the network map
  (D482).

Each enters later with the fault that needs it (research L6, P6).

**Done** (proposed):

- the example scenario deploys, ages (real or fake) and plays through
  as `player`;
- each of its faults is planted, reads `present` at the hand-over, and
  reads `fixed` after its expected resolution;
- a resize, a reboot and a parameter-set change made from the console
  and from the CLI land as this document and the managed-database draft
  say;
- a resize that doesn't fit is refused before anything changes;
- the budget page's figures equal the accrual of section 8 to the cent;
- every shell and file path P5 closed is closed on the built `postgres`
  brick (research P5 table), and `pg_cron` is re-tested under the master
  user;
- a scenario without `provider:` plays exactly as in v0.7.

## 2. Our own provider, not an emulator

Fogbank is a module of `gmctl` (`tools/gm/provider.py`) driving the
swarm services the scenario's nodes already are. No AWS emulator is used
or shipped.

- **The free emulators** are either API-only mocks (Moto, AWS's own
  emulator) or start unconstrained containers outside swarm through the
  Docker socket (MiniStack, Floci, fakecloud). None ties an instance
  class to real limits (research P1, L4).
- **LocalStack's real RDS** is paid and needs an auth token. Its current
  image will not start without one (research L2, P1).
- **Every one of them is AWS-named and IAM-shaped**, against D205.

The ruling to build the first cut (D625) takes this choice with it.

## 3. The provider in one picture

```
players ──ssh──▶ bastion: fogbank CLI   (reads the state file; write verbs → sudo wrapper → request spool)
        ──web──▶ bastion: /console/     (pages rendered from the state file; forms → the same spool)
                          ▲ state file, pages (written as root, through exec)
                          │                        │ requests, pulled
GM side, manager host: gmctl provider run (one per game, systemd user unit dbagm-<game>_provider)
   claims each request, checks vocabulary, policy and live fit, applies it
   (docker service update, the parameter set, an extension), waits for health,
   writes events, samples use, writes the state back
```

- **No new door into the infrastructure plane.**
  - The players never reach the provider: it **pulls** their requests
    through the "exec in a node" verb the GM already uses
    ([platform.md](../../platform.md), "Hedges").
  - A request is data in a closed vocabulary: a server's name, a type
    of the ladder, an action of a fixed set, a parameter on the
    modifiable list. Anything else is refused and logged as an event.
  - The player side never gets the Docker socket.
- **The GM agent's stance is untouched** ([gm-stance.md](../../gm-stance.md),
  "Stop only"): the provider is game machinery, like the scheduler, not
  the GM acting on a request.
- **State:**
  - the services' labels hold the kind and the type;
  - `implementation.yaml` holds the scenario's types;
  - an append-only event file in the local implementation
    (`provider-events.yaml`) holds what changed;
  - a usage file (`provider-usage.yaml`) holds the samples (section 9).

  A restarted provider rebuilds its view from these (research P3).
- **The loop:**
  - It **samples** from deployment.
  - It **accepts the players' requests** from the hand-over. Before
    that, only the GM acts, so a GM-side change during aging is
    planting.
  - It ends at teardown.
  - Its period is a few seconds (proposed: 5 s).
  - One change runs at a time per server.

## 4. Types and storage

Owner (D628): real figures, following AWS's principles ("scaling on cpu,
ram, disk availabilities"), not a copy of AWS, which "is probably
overkill" at our scale. Kept:

1. A **type** sets CPU and memory.
2. Types come in **families**, each with a fixed memory-to-CPU ratio,
   and in **sizes**, each doubling the one below.
3. **Storage is separate** from the type, with its own size and billed
   on the allocation.
4. Everything has a **price**.
5. A change is a **modification** with a status.

The ratios are ours: memory is the scarce resource on the game's hosts.

| Family | Ratio | `s` | `m` | `l` | `xl` | `2xl` |
|---|---|---|---|---|---|---|
| `std`, "Standard" | 1 GiB per CPU | 0.25 CPU, 256 MiB | 0.5, 512 MiB | 1, 1 GiB | 2, 2 GiB | 4, 4 GiB |
| `mem`, "Memory" | 2 GiB per CPU | 0.25, 512 MiB | 0.5, 1 GiB | 1, 2 GiB | 2, 4 GiB | — |

- **A type is written `<family>.<size>`** in `scenario.yaml` and the
  CLI. The console words it "Standard, size M: 0.5 vCPU, 512 MiB"
  (proposed, O314).
- **The figures are the cgroup's own.** Players on a `vm` read
  `memory.max` and see what the console says. `/proc/meminfo` and
  `nproc` still show the host (research P2, L3), and the player
  documentation says so in one line.
- **Storage** is one volume per stateful server: a **size** (the
  allocation) and a **class**. v1.0 has one class, `standard`, which
  sets no I/O limit.
  - In v1.0 the size is **shown against use and billed, not enforced**
    (O324). A server never runs out of its allocation, only of the
    host's disk.
  - Over-allocation is therefore a cost with nothing behind it on the
    host.
- **What enforces each dimension in v1.0:**
  - CPU and memory: swarm (`cpu.max`, `memory.max`); a change restarts
    the server (research P2).
  - Storage: billing only.
  - Reservations: the scheduler only; they are never shown.

  Later dimensions and what they would cost are in research L6 and P6:
  a loop-backed capped volume, I/O limits through the Engine API
  (29.6+), a credit loop.

## 5. Mapping onto `resources` and `fit`

**The scenario sets the type; the loader derives `resources`.** A
server's node carries `provider:` and no `resources:` (both is refused;
[fogbank-formats.md](fogbank-formats.md) 1). It derives:

- **limits**: the type's CPU and memory, absolute, never recomputed for
  a playground (D32 holds);
- **reservations**: the type's limits × the **playground's reservation
  ratio**, a GM sizing choice recorded in the local implementation
  (default 0.5, today's practice), written to `implementation.yaml` by
  `fit`;
- **`reservations.disk`**: what the node will really write, its brick's
  footprint and growth as today, **not the allocation** (storage is
  billed, not capped, in v1.0).

`gmctl fit` keeps its rule (per host: reservations plus 10% headroom
within the declared capacity; each limit within the host) and gains two
checks:

1. **Expected fixes fit.**
   - Every type the answer key expects players to resize to
     (`expected_types`, [fogbank-formats.md](fogbank-formats.md) 2)
     must fit on its server's host at set-up, beside the rest of the
     game.
   - Otherwise the fix is unplayable, and `fit` refuses, naming the
     instance and the type.
2. **Live fit**, the same rule run by the provider before any resize.
   - A resize that doesn't fit is **refused before anything changes**,
     with the event "insufficient capacity in zone `<zone>`".
   - The alternative, which research P2 measured: swarm stops the old
     task (stop-first), cannot place the new one, and leaves the
     database down until someone rolls back. The update never fails by
     itself.

**Zones** (proposed, O320): a host is a zone, named in the console after
the host. Stateful servers are pinned, so a resize never moves a server
to another zone. Moving between zones is a migration exercise (D272),
not v1.0's.

## 6. Actions and what they do

**Write actions, by kind:**

| Action | `vm` | `managed-db` | What it does |
|---|---|---|---|
| **resize** `<server> <type>` | yes | yes | live fit; then `docker service update --update-order stop-first` with the new limits, reservations and label; then a health wait |
| **reboot** `<server>` | yes | yes | `docker service update --force` (a new task); on `managed-db` it applies the parameter set's pending static settings |
| **parameter set** edit and apply | — | yes | [fogbank-managed-db.md](fogbank-managed-db.md) 4 |
| **enable extension** `<name>` | — | yes | [fogbank-managed-db.md](fogbank-managed-db.md) 5 |

**Read actions:** list servers; show a server (kind, type, storage, zone,
status, pending changes, parameter set, metrics, events); the types and
their prices; events; the budget; on `managed-db`, list and download
logs.

**A resize mid-game** (research P2, P3):

1. The request arrives, and the provider checks the vocabulary, the
   server's policy (section 7) and the live fit. If any fails, it is
   refused, with the reason as an event.
2. The status becomes `modifying`. The update is stop-first, mandatory
   for a stateful server: start-first would run two postmasters on one
   data directory (research L3).
3. The container is replaced and PostgreSQL restarts after a clean
   shutdown. On a small database the clients saw about **4 s** down
   (research P2); a large `shared_buffers` and a dirty checkpoint make
   it longer. A client that doesn't reconnect is a finding in its own
   right.
4. The status becomes `available` when the brick's healthcheck passes,
   as `deploy.wait_healthy` does. If it doesn't pass within a timeout
   (proposed: 120 s), the provider rolls back to the previous type, and
   the event reads "failed: rolled back".
5. **Engine settings do not follow the type** (research P2: still 128MB
   at four times the memory).
   - On `managed-db` the parameter set's **formulas** are recomputed
     for the new type before the restart
     ([fogbank-managed-db.md](fogbank-managed-db.md) 4).
   - On `vm` nothing changes: retuning is the players' job, and
     forgetting it is a fault.
6. A **downsize** whose fixed settings no longer fit the type is refused
   on `managed-db`, where the provider validates the set first. On
   `vm` it fails its healthcheck and is rolled back.

**Apply now only** (proposed, O321).

- v1.0 has no maintenance window for resizes.
- The one pending state is the parameter set's **pending reboot**
  (D626), shown until the server is rebooted.

**Every request and its outcome is an event**, in game time (the local
implementation's shift), shown in the console and kept for evaluation.

**Drift.** The provider compares each service's spec with its running
container on every loop. A difference, such as a hand-made
`docker update` (research P2), is reported to the GM side only, in
`gmctl provider status`. It is never a fault: a real provider doesn't
lie about its own sizes.

**Restarts.** A game restart reverts every server to the scenario's
types and parameter sets: the players' changes are lost, like their
other changes.

## 7. Which nodes are servers, and who may act

**Proposed (O320):**

- The provider is **opt-in per scenario**: only the nodes declaring
  `provider:` are servers, and a scenario with none plays as v0.7 does,
  with no console and no CLI.
- **The bastion is never a server.** Resizing it would restart the
  players' sessions and the console itself. In the fiction it is the
  integrator's jump host.
- **Third parties' nodes are never servers**: they belong to another
  company.
- **`write_policy` decides the actions:**
  - `fixable`: every action of its kind;
  - `report-only`: read actions only, and a write request is refused as
    "not permitted on this server";
  - `no-access`: never a server.

**Access** (D205, settled): the console sits behind the tools password
(stale since `bastion` 0.8.0: the front has no login, spec D685), the
CLI behind `player` on the bastion. There are no Fogbank accounts,
roles or policies. What changes for players, the GM and the assistant is
in [planes-and-access.md](../../planes-and-access.md), "Fogbank Cloud
(v1.0)".

## 8. Pricing and accrual

Owner (D629): "yes we do need pricing and a nice budget page. Keeping
unused, or ill sized nodes is going to be detrimental." The price list,
the accrual and the budget page are in
[fogbank-console.md](fogbank-console.md) 4 and 5. The rule that matters
here: **the bill is computed, never sampled**. It is the types and
allocations at each moment × game hours, so a fake-aged game bills as a
real one, with no forged history (research integration draft v2 §10).

## 9. Usage sampling

- **What and when:** the provider samples each server's cgroup every
  minute from deployment: `memory.current`, `memory.max`,
  `memory.events` (`oom_kill`), `cpu.stat` (usage and throttling).
- **What it keeps:** per server and game hour, the average and the peak
  of CPU and memory as a share of the type, the out-of-memory kills, the
  throttled time, and storage used (`du -skx` on the volume's mount
  path; spec D751).
- **Where:** in `provider-usage.yaml` and the state file.
- **What reads it:** the console's server pages and the budget page's
  use columns.
- **History in a fake-aged game** (proposed, O318). Only the tail is
  sampled for real, so the pages say "use since `<the tail's start>`".
  A forged summary from the fake-aging model is a later improvement.
- **Source** (proposed, O323): the provider's sampling only in v1.0.
  Adding the same figures to the node-health script, for the customer's
  Grafana on `vm` servers, is later.

## 10. How the GM sets it up and runs it

- **`scenario.yaml`**: `provider:` on each server, and a scenario-level
  `provider:` block (the account, the budget, `price_scale`)
  ([fogbank-formats.md](fogbank-formats.md) 1).
- **The answer key**: `expected_types` on a capacity fault's instance
  ([fogbank-formats.md](fogbank-formats.md) 2).
- **`gmctl fit`**: derives `resources` from types with the
  playground's reservation ratio (`--reservation-ratio`, default 0.5),
  and runs the expected-fixes check.
- **`gmctl render`**:
  - labels each server's service (`fogbank.kind`, `fogbank.type`);
  - renders a `managed-db` node in the `postgres` brick's managed mode
    ([fogbank-managed-db.md](fogbank-managed-db.md) 2);
  - gives the bastion the console's and the CLI's material: the initial
    state file and the price list.
- **`gmctl provider`** (new):
  - `run`: the loop, as a systemd user unit `dbagm-<game>_provider`,
    installed at deploy like aging's timers;
  - `status`: servers, drift, pending requests, the bill;
  - `apply <server> <type>` and `params <server> <file>`: GM-side
    changes, for planting and the tests;
  - `stop`.

  The teardown stops it.
- **The platform verbs** gain "update a server's size" beside deploy,
  exec, reset, stop and logs ([platform.md](../../platform.md),
  "Hedges"). On Kubernetes it is a change of the pod's requests and
  limits, so the portability hedge holds (D22).
- **The GM's evaluation** reads the event file (what the players
  changed, and when) and the services' specs. The capacity and cost
  faults' sealed checks read both
  ([fogbank-formats.md](fogbank-formats.md) 4).
