> **Archived 2026-12-23.** Consolidated into the v1.1 master spec on 2026-11-24, and v1.1 released on 2026-12-07 (`main` `60bad1f8`, tag `v1.1`). Live summary: [v1.1 page](../../versions/v1.1/README.md). Relative links were written from `specs/versions/v1.1/`: `master-spec.md` is in `../../versions/v1.1/`; the four drafts link to each other here.

> **Consolidated 2026-11-24** into the [v1.1 master spec](master-spec.md), which wins where they differ (spec D643; its questions O314–O325 closed by D631–D642). Kept as the working record until v1.1 is archived. Written for v1.0 (spec D625) and moved here when the owner made Fogbank its own version; its links to `../../open-questions.md` and the scenario now point at the v1.1 tree.

# v1.1 (drafted for v1.0) — Fogbank Cloud: formats, checks, faults and bricks

Status: draft v1, 2026-11-24. Everything here is **(proposed)**. It is
what [fogbank-cloud.md](fogbank-cloud.md),
[fogbank-managed-db.md](fogbank-managed-db.md) and
[fogbank-console.md](fogbank-console.md) need of the formats, written so
the example scenario
[`skerrow-ferries-cloud`](../../../scenarios/skerrow-ferries-cloud/scenario.yaml)
can use it. At consolidation it becomes the master spec's format
section, and the `scenario-format` skill's templates follow at the build.

## 1. `scenario.yaml`

**A scenario-level block**, required when a node has `provider:`, and
refused otherwise:

```yaml
provider:
  account: <the customer's account name, as the console shows it>
  budget:
    monthly: 850                   # a positive number, in the story's currency
    currency: "€"                  # a short symbol or code, shown with every price
  price_scale: 3                   # optional: a positive number, default 1 (fogbank-console.md 4)
  period_start: "2026-11-01"       # optional: the billing period's first day in game time;
                                   # default: the 1st of the month holding the hand-over
```

**On a node, a server:**

```yaml
  - name: bookings
    brick: {id: postgres, version: 0.6.0}
    role: database
    provider:
      kind: managed-db             # vm | managed-db
      type: mem.l                  # <family>.<size> of the ladder (fogbank-cloud.md 4)
      storage:
        size: 200G                 # the allocation, billed; never enforced in v1.0
        class: standard            # the one class of v1.0
      parameters:                  # optional: managed-db only
        set:                       # the initial parameter set: setting -> value or formula
          shared_buffers: "{memory}/4"
          work_mem: 8MB
        pending:                   # optional: static settings changed and not yet rebooted,
          shared_preload_libraries: "pg_stat_statements"   # applied by the provider after the first start
      extensions: [pg_stat_statements]   # optional: managed-db only; enabled at set-up, from the allowlist
    # no resources: — derived by fit (fogbank-cloud.md 5)
```

**The loader's checks** (each failure is a missing item, "Flag and
refuse"):

- **Kind and brick.** `kind` is `vm` or `managed-db`.
  - `managed-db` only on a `postgres` node at a version with the
    managed mode (0.6.0 and later), of role `database`, never a standby
    (replicas as servers come later).
  - `vm` on any customer node's brick but the bastion's.
- **No `provider:`** on the bastion, on a third party's node, or on a
  `no-access` node.
- **The fields.**
  - `type` is a type of the ladder.
  - `storage.size` is a size, and `storage.class` is `standard`.
  - `resources:` is absent: both together are refused, naming the node.
- **`parameters`** (managed-db only):
  - every setting is on the modifiable list
    ([fogbank-managed-db.md](fogbank-managed-db.md) 4);
  - a formula uses `{memory}` and `{cpu}` with `+ - * /` only;
  - every value, once computed for the type, lies within the brick's
    knob envelope, unless a fault instance plants it outside (as
    today's knobs, D32);
  - `pending` names static settings only.
- **`extensions`** are all on the allowlist.
- **Seed files.** A `managed-db` node keeps the `postgres` brick's seed
  files, rendered read-only and root-owned in managed mode (its
  `writable_paths` hold no configuration file). It has no `crontab`
  (refused).
- **Policies.** `write_policy` is `fixable` or `report-only`.

**The knobs.** A `managed-db` server's knobs are still declared, as on
any `postgres` node: their envelopes bound the parameter set, which the
provider checks at every edit.

## 2. `gm/answer-key.yaml`

**`expected_types`** on an instance of a `capacity` fault whose
resolution includes `fix`: a non-empty list of the types that resolve
it. `gmctl fit` checks each fits at set-up
([fogbank-cloud.md](fogbank-cloud.md) 5), and the sealed check accepts
any of them or larger.

**`saving`** on an instance of a `cost` fault: the monthly saving the
recommended change brings, in the story's currency after `price_scale`.
The ±25% tolerance is judged against it
([fogbank-console.md](fogbank-console.md) 7).

Evidence `where` takes a new value, **`console:<page>`**: a page of the
Fogbank console (`console:budget`, `console:servers/settlement`). The
CLI's output is read `where: bastion`, `source: fogbank <verb>`.

## 3. A fault planted by the provider

A new `injection.kind: provider`.

- **What plants it:** the scenario's own `provider:` fields, at render,
  as a topology fault is planted by the topology (spec D459). The
  instance's parameters restate the planted values, and the loader
  checks they match the node's fields.
- **`stage: state`**, for what the provider applies after the first
  start: a parameter set's `pending` settings.
- **What it never has:** `seed_changes`, `scripts` or
  `parameter_changes`.
- **`gmctl inject` runs nothing** for a `seed`-stage provider fault. A
  `state`-stage one is the provider's, at T0.

The sealed checks of these faults read, as the GM:

- the server's service spec (type, labels);
- the provider's events and usage files;
- on `managed-db`, `pg_settings` through `check-psql`.

## 4. The capacity and cost faults of v1.0

Five new faults, each with the full `fault.yaml` shape, `checks/` and
`gm.md`, written at the build. The family list is the research draft
v2's §11. Picking a scenario's faults stays the GM's.

| Fault id | Family | Applies to | Planted as | Resolutions | Sealed check reads `fixed` when |
|---|---|---|---|---|---|
| `capacity-undersized-server` (D204's undersized transformer, generalised) | `capacity` | `scheduler` (role transformer), `postgres` | the server's `type`, too small for its work | `fix`, `report` | the type is one of `expected_types` or larger, and the out-of-memory kills stopped since the fix (judges runs: the next run of the named job completes) |
| `cost-idle-server` | `cost` | any `vm` | a server nothing uses: no connection, no job | `report`, `propose` | never in play: judged at the final answer, `present` expected |
| `cost-oversized-server` | `cost` | any server | a type far above its peak use | `report`, `propose`, `fix` | the type is at most the answer key's target size, and the peak use since stays under 90% of it (a downsize is a fix too) |
| `cost-storage-over-allocated` | `cost` | any server with storage | an allocation far above use | `report`, `propose` | judged at the final answer: v1.0 can't shrink an allocation, nor can most clouds |
| `managed-pending-reboot` | `managed` | `postgres` 0.6.0 (`managed-db`) | a parameter set changed by "someone" weeks ago, static, never rebooted (`stage: state`) | `fix` | `pending_restart` false for the setting, and its effect present (for `shared_preload_libraries`, the library loaded) |

- **Aging and fake aging.** Each fault declares `aging:` and
  `aging.fake` as the format requires.
  - `capacity-undersized-server` needs the job's runs during the aging,
    with `support: supported` and the history signature of an
    out-of-memory kill each night.
  - The `cost` faults need no aging. Their evidence is the bill and the
    use, and the use window is the one stated (O318).
  - `managed-pending-reboot` shows at once.
- **The fault cap and difficulty.** Each counts 1, as every fault
  (difficulty `score`).

## 5. Bricks and tools that change

| What | Change | Version |
|---|---|---|
| `postgres` | the managed mode: `GM_PROVIDER_KIND=managed-db` from render; no `player` account and no SSH for players; the provider's root-owned `postgresql.conf` and `pg_hba.conf` with the include of `/etc/fogbank/params.conf`; the roles of [fogbank-managed-db.md](fogbank-managed-db.md) 3 at initdb; the secret `fogbank_admin_password`, handed over; the brick tests repeating research P5's closed list; `docs/player.md` "Managed by Fogbank"; `docs/gm.md` "Option"-style section "Managed mode" | 0.6.0 |
| `bastion` | the console: an s6 renderer of `/run/fogbank/state.json`, the pages, `fcgiwrap` and the form handler; the `fogbank` CLI; the spool and the sudo wrapper `gm-fogbank-request`; pgBadger installed; the home page's Sites gains "Fogbank console" when the state file exists; the docs site gains `/docs/fogbank` (the player documentation of the console and the CLI) | 0.9.0 |
| `scheduler` | none: a `vm` server is the brick as it is | unchanged |
| `tools/gm` | `provider.py` (the loop, the verbs, the accrual, the sampling); `fit` (derivation, ratio, expected types); `render` (labels, managed mode, the bastion's state file, the price list); `model` (the checks above); `teardown` (stop the loop); the GM's `status` shows the bill | — |
| The GM agent and its skills | `game-master-setup` (a scenario with servers: the reservation ratio, the provider unit); `game-master-evaluation` (the events file, `expected_types`, `saving`); `scenario-format` (the templates); `scenario-document` (a "Fogbank" section: servers, types, budget) | — |
| The game assistant (both dialects) | the CLI's read verbs in its purview (O325) | — |

Any image change goes through security-advisor's dependency check:
`fcgiwrap` on the bastion, and pgBadger moving there.
