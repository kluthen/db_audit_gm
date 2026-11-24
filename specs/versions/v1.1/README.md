# v1.1 — Fogbank Cloud

Status: **master spec, access model and build plan drafted on
2026-11-24, for the owner's approval.** The owner accepted every point
the drafts left open ("ok for all", D631–D642), but has not yet read
the consolidated documents. The build starts once v1.0 is released.
Nothing is built yet.

## Goal

A fictional cloud provider, **Fogbank Cloud**, that the players use as
a DBA uses one today. The owner: "part of the DBA job today is to work
with such tools".

- A scenario opts in by presenting some of its nodes as **servers**.
  Each has a type, a kind (a plain server, or a managed database), a
  storage allocation and a price.
- The players get the **Fogbank console** on the bastion's home page,
  with a **budget page**, and the **`fogbank` CLI**.
- They can resize and reboot servers, and on a managed database work
  through its master user, which is not a superuser, its **parameter
  set** and **pending reboot**.
- Capacity becomes play (the undersized server), cost becomes a finding
  (idle and ill-sized servers), and the managed database is met as on a
  real cloud.

**Its history:**

- placed in v1.0 on 2026-11-24 (D625), with the managed database
  (D626), the name (D627), real figures (D628), pricing (D629) and the
  defaults of the drafts (D631–D642);
- made its own version the same day (D643).

The research is on branch `research/fake-cloud`.

## Documents

| Document | Purpose | Status |
|---|---|---|
| [master-spec.md](master-spec.md) | The consolidated specification | draft, for the owner's approval |
| [access-model.md](access-model.md) | Who may do what with Fogbank: a delta on the access model in force at v1.0's release | draft, for the owner's approval |
| [build-plan.md](build-plan.md) | Chunks in waves, gates, the project's deltas | draft, for the owner's approval |
| [fogbank-cloud.md](fogbank-cloud.md), [fogbank-managed-db.md](fogbank-managed-db.md), [fogbank-console.md](fogbank-console.md), [fogbank-formats.md](fogbank-formats.md) | The four split drafts, written for v1.0 | consolidated; the working record until v1.1 is archived |
| [skerrow-ferries-cloud/](skerrow-ferries-cloud/scenario.yaml) | The example scenario's draft: `scenario.yaml`, the answer key, the brief, the GM's notes | a draft out of the loader's reach until build plan chunk 12 moves it to `scenarios/` |

## Open

- The owner's approval of the master spec, the access model and the
  build plan (build plan G1).
- The merge of `v1.1-fogbank-spec` into `dev`, after the approval (G2).
- Nothing else. The points left to the build are in the master spec,
  section 19.

## Release notes

Not yet released.
