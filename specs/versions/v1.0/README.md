# v1.0 — first release

Status: draft. No master spec, no build plan. Fogbank Cloud's split
drafts written on 2026-11-24 (D625–D629), awaiting the owner's batch
on O314–O325.

## Scope

The first release (D4) supports and runs a complex scenario:

```
producer -> database -> transformation -> database -> consumer
            + monitoring tools on the stack
            + the bastion
```

How the scenario format and brick model express this topology is in
[formats.md](../../formats.md) ("Expressing the v1.0 pipeline").

## How it is reached

The owner believes v0.2 to v0.5 "should be sufficient to achieve v1.0"
(D47); v0.6 has since been added (D71), and v0.7 (D549):

| Pipeline part | Arrives in |
|---|---|
| Bastion, one database, the GM stance, the formats | [v0.1](../v0.1/README.md) |
| Monitoring tools | [v0.2](../v0.2/README.md) |
| Producer, consumer | [v0.3](../v0.3/README.md) |
| Transformation, second database; the shop domain, data governance's first cut | [v0.4](../v0.4/README.md) |
| Domain definition, the veterinary clinic's domains, and the faults, topology, monitoring and brick options it needs (D233) | [v0.5](../v0.5/README.md) |
| The bastion as the players' main activity point; the game's home page (D233, D480) | [v0.6](../v0.6/README.md) |
| The game assistant, a player-side helper; the repository in game mode (D549) | [v0.7](../v0.7/README.md) |

Which technology fills each role is decided version by version (O11).

## Gaps between "v0.2–v0.6 is sufficient" and v1.0

Every part of the pipeline has a version. What has no version yet, and may
be needed for v1.0, is put to the owner:

- **Multi-host and the registry** (O46, resolved by D128; images copied
  between hosts, no registry, D149). v0.1 runs on one host and
  deferred both. A full pipeline with monitoring may not fit one laptop,
  and classroom swarms were a hosting target from the start. v0.3 brings
  multi-host (D128). Classroom swarms of student laptops get fake
  aging from v0.6: a quick game ages on the class's own hosts (D489,
  D493). The copy of aged volumes D125 waited for is no longer planned.
- **Generating scenarios** (O47). The GM designing a scenario from a
  partial or empty brief and filling the blanks is settled as a capability
  (D16), placed in v1.0 on 2026-10-31 (D248, closing O47); v0.5 prepares
  for it (domains, the clinic's topology).
- **Aging and the solvability probe** (O48). Both were deferred from v0.1;
  load (v0.3) and generated scenarios need them. Aging enters in v0.3, in
  real time (D114); v0.6 adds fake aging for quick games beside it
  (D489); the probe as a gate is still unplaced.
- **Backup tooling** (O49). Backup tools and the backup-tooling fault
  families (D17) are in no version, although backups were a founding
  example of the project and the v0.1 goal speaks of "investigating a
  backup".

## Fogbank Cloud

Moved into v1.0 on 2026-11-24 (D625), overriding D205's "after v1.0".
It is built after the junior week, which ends about 2026-11-28.

- **What it is:** a fictional cloud provider the players use as a DBA
  uses one today.
  - Servers with a type, a kind (plain server or managed database), a
    storage allocation and a price.
  - The Fogbank console on the home page, with a budget page, and the
    `fogbank` CLI.
  - Resize, reboot, a managed database's parameter set with pending
    reboot.
  - Capacity and cost faults.
  - The managed database is in the cut (D626). The name is the
    spec-writer's pick under the owner's leave (D627). The figures are
    real, on AWS's principles (D628). There is pricing and a budget
    page (D629).
- **The split drafts** (draft v1 each, not yet a master spec; the
  master spec takes them at v1.0's consolidation):
  - [fogbank-cloud.md](fogbank-cloud.md): the provider, types and
    storage, fit, the actions, the GM's set-up, the definition of done;
  - [fogbank-managed-db.md](fogbank-managed-db.md): the master user,
    the parameter set, extensions, logs, the fault mapping;
  - [fogbank-console.md](fogbank-console.md): the console, the CLI,
    prices and accrual, the budget page, evaluation, the assistant;
  - [fogbank-formats.md](fogbank-formats.md): `scenario.yaml` and
    answer-key fields, the loader's checks, the five new faults, the
    bricks and tools that change;
  - the access changes:
    [planes-and-access.md](../../planes-and-access.md#fogbank-cloud-v10-draft),
    "Fogbank Cloud (v1.0, draft)".
- **The example scenario:**
  [`skerrow-ferries-cloud`](../../../scenarios/skerrow-ferries-cloud/scenario.yaml).
  It cannot deploy until Fogbank is built. Until then it fails the
  repository's load-every-scenario test (`test_repo_scenarios_load`) by
  design, so the branch merges with the build, or the specs merge
  without it.
- **The research** is on branch `research/fake-cloud`, cited by commit
  from the drafts.
- **Open:** O314–O325, one batch for the owner. Then the build plan,
  after the owner approves the spec.

## Beyond v1.0

- The GM playing the customer during the game, and the GM giving hints
  (with node resets and extra time): both out of v1.0 scope (D48).
- Other databases and tools: TimescaleDB, columnar databases, MySQL and
  others (D47).
- What v0.5 moved later, "probably v1.0+" or with no version set (D233,
  D237): listed in the
  [roadmap](../README.md#deferred-from-v05-d233-d237).
- From v1.0 to v2, DBA work with bits of devops: a periodic report run
  on a spawned instance (D269), major-version upgrades, hotfixes, moving
  from one database provider to another, setting up replication (D272;
  [roadmap](../README.md#v10-to-v2-dba-work-with-bits-of-devops-d272)).

## Open for this version

- Fogbank Cloud: O314–O325 (above), then its build plan.
- A definition of done, once the gaps above are placed, and which of
  the items v0.5 moved "probably v1.0+" it takes, if any (D233). Whether its
  release gate has an aged run is decided when that gate is planned; it
  may not (D193; [roadmap](../README.md#release-gates)).
- Its gate runs the checks earlier versions left to v1.0 gating, once
  before the tag: v0.4's two-host runs, rehearsal and stance check-list
  (D311) and its long-running tests (D312;
  [roadmap](../README.md#v10-gating)). The junior week of 2026-11-23
  probably gates part of it (D621): [gating-junior-week.md](gating-junior-week.md),
  the coverage table and what stays for a separate session.
- O2 (scripts versus agent judgment for generated scenarios), O20 (the
  solvability probe as a gate), O29 (brief format), O30 (preparation time
  before a class), O32 (language of player-facing material), O38 (feedback
  file; scoring is post-v1.0, D120), O5 (a lighter record of intent).
