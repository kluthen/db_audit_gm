# v1.1 — Fogbank Cloud

Status: **master spec, access model and build plan approved on
2026-11-24** ("Approved, merge and start", D678), after the owner
accepted every point the drafts left open ("ok for all", D631–D642).
Wave 1 started the same day ([wave log](wave-log.md)). Amended in wave
1 under the owner's delegation (the documents' status notes): the
request machinery built generically for v1.2's panel (D680), the
exposure class (D681), G4's decisions (D682–D684), the console on the
open front (D685), the example's forecast at hand-over (D687); from
chunk 3's findings, the master user's secret (D688), `pg_cron` off the
allowlist (D689, D690), `load-data` on a managed server (D691, D692),
the shared reserve a known limit (D693), the fill on a managed server
(D694); capture W2, the interfaces wave 2 builds to, recorded on
2026-11-25 (D699–D702); capture W3, a provider fault's sealed check,
recorded in wave 3 on 2026-11-27 (D714–D717); wave 3's notes, a server
with no swap among them, chunk 12 inserted for it (D718–D723), and how
its swap is set (D724); after wave 3, the owner's rulings: `dev` pushed
too (D726), the request limits a game option (D727), built by chunk 13,
inserted into wave 4 (D728); capture W4, the scenario document's
Fogbank Cloud section (D729); in wave 4, chunk 11's differences settled
(D730, D731), the example's measured figures placed at wave 4's gate
(D732) and chunk 10's template lines ruled (D733); the build plan is at
v13.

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
| [master-spec.md](master-spec.md) | The consolidated specification | approved (D678), amended in waves 1 to 4 |
| [access-model.md](access-model.md) | Who may do what with Fogbank: a delta on the access model in force at v1.0's release | approved (D678), amended in wave 1 and after wave 3 (D727) |
| [build-plan.md](build-plan.md) | Chunks in waves, gates, the project's deltas | approved (D678); v16: its release gate folded into v1.2's joint release test (D823, D825); v17: that test approved, one release tagged `v1.1` and `v1.2` (D832, D833) |
| [wave-log.md](wave-log.md) | The build's execution record | the driver's |
| [fogbank-interfaces.md](fogbank-interfaces.md) | Capture W2: the labels, `implementation.yaml`'s provider block, the state file, events, requests and `requests.py`, the action registry, the secret's condition, which chunks 4 to 8 build to; capture W3 (§10): what a provider fault's sealed check receives, which chunk 9 builds to; §11, a server's swap; capture W4 (§12): the scenario document's Fogbank Cloud section, which chunks 10 and 11 build to; §13, the request limits' names, which chunk 13 builds | settled v8 (D699–D702, D704, D707, D712, D714–D717, D723, D724, D727, D729, D733) |
| [fogbank-cloud.md](fogbank-cloud.md), [fogbank-managed-db.md](fogbank-managed-db.md), [fogbank-console.md](fogbank-console.md), [fogbank-formats.md](fogbank-formats.md) | The four split drafts, written for v1.0 | consolidated; the working record until v1.1 is archived |
| [skerrow-ferries-cloud/](../../../scenarios/skerrow-ferries-cloud/scenario.yaml) | The example scenario: `scenario.yaml`, the answer key, the brief, the GM's notes, its files and README | moved to `scenarios/` and completed by build plan chunk 11; loaded by `test_repo_scenarios_load` from then on |

## Open

- One open question, carried past v1.1 and blocking nothing in it:
  [O335](../../open-questions.md), a managed server's knob envelope and
  its type (D731). O330 closed by D694, O331 by D712. The points left to the build
  are in the master spec, section 19; the gates still open are in the
  [build plan](build-plan.md#gates).

## Release notes

Not yet released.
