# v1.1 — Fogbank Cloud

Status: **released 2026-12-07** with v1.2 ([release
notes](#release-notes)); working record archived in
[archive/v1.1/](../../archive/v1.1/README.md). Master spec, access model
and build plan approved on
2026-11-24 ("Approved, merge and start", D678), after the owner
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
(D732) and chunk 10's template lines ruled (D733); at its gate, G5's
attempts settled (D751–D755, D760–D765).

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
| [fogbank-cloud.md](../../archive/v1.1/fogbank-cloud.md), [fogbank-managed-db.md](../../archive/v1.1/fogbank-managed-db.md), [fogbank-console.md](../../archive/v1.1/fogbank-console.md), [fogbank-formats.md](../../archive/v1.1/fogbank-formats.md) | The four split drafts, written for v1.0 | consolidated; archived |
| [skerrow-ferries-cloud/](../../../scenarios/skerrow-ferries-cloud/scenario.yaml) | The example scenario: `scenario.yaml`, the answer key, the brief, the GM's notes, its files and README | moved to `scenarios/` and completed by build plan chunk 11; loaded by `test_repo_scenarios_load` from then on |

## Open

- Two open questions, carried past v1.1 and blocking nothing in it:
  [O335](../../open-questions.md), a managed server's knob envelope and
  its type (D731), and O355, the put-back reload and checks judging runs
  (D761). O330 closed by D694, O331 by D712. The points left to the build
  are in the master spec, section 19; every gate of the
  [build plan](build-plan.md#gates) is cleared.

## Release notes

**Released 2026-12-07** with v1.2: `main` 60bad1f8, published from
`dev` 5c698b7a, tagged `v1.1` (and `v1.2`), pushed on the owner's word.

**One release with v1.2** (spec D833). v1.1 and v1.2 ship together:
one `publish-main` from one release commit, and the one `main` commit
it makes tagged twice, `v1.1` and `v1.2`, each on its own. Their gate
was one joint release test (D823, D825, D832), run on `v1.2-rg`, cut
from `dev` `4feeb9a4`, on armenelos on 2026-12-05 and 06
([v1.2's build plan](../v1.2/build-plan.md#release-gate), release
gate). v1.1's own release gate was folded into it, and `v1.1-rg` was
never cut. [v1.2's notes](../v1.2/README.md#release-notes) hold the
steps the two versions share: the rebuild, the security check, the
checks and the fixes.

### What v1.1 delivers

- **Fogbank Cloud, a fictional cloud provider** (master spec 6). A
  scenario opts in with `provider:` and presents nodes as servers of
  kind `vm` or `managed-db`. Types come in two families, and storage is
  allocated and billed. The provider loop in `gmctl` runs a live
  capacity check before any resize, carries out resizes and reboots,
  samples usage and writes events.
- **The managed database** (7), on `postgres`' managed mode. Its master
  user is not a superuser. It has a parameter set with a pending
  reboot, allowlisted extensions (`pg_cron` off the list, D689) and log
  download. ALTER SYSTEM is refused to every role.
- **The console and the CLI** (8). The Fogbank console sits on the
  bastion's home page, with a budget page, beside the `fogbank` CLI.
  The request spool is their only write path. The request limits are a
  game option (D727).
- **Pricing and accrual** on the game clock, and cost findings
  evaluated (9).
- **The format** (10): `provider:` in `scenario.yaml`, and
  `expected_types` and `saving` in the answer key. A new evidence
  location, `console:`, and faults planted by the provider, with the
  loader's checks for all of these.
- **Five faults**: `capacity-undersized-server`, `cost-idle-server`,
  `cost-oversized-server`, `cost-storage-over-allocated`,
  `managed-pending-reboot`.
- **The example scenario** `skerrow-ferries-cloud`.
- **The GM's skills and the game assistant** brought up to date. In both
  dialects, the assistant runs the CLI's read verbs and is denied its
  write verbs.
- **The bricks as shipped**: `bastion` 0.10.0 (v1.1 built 0.9.0, and
  v1.2's panel shares its request front) and `postgres` 0.7.0 (v1.1's
  managed mode came in 0.6.0, and v1.2 adds the engines), both rebuilt
  at the release test.

### Release test results (v1.1's part)

1. **The definition of done, items 1 to 11 and 13, on the merged
   code: met.** The reviewer read every item against the code or a
   named run (OKAY). Step 2's runs, each under 30 minutes, were all
   green:
   - the provider's stack test 37/0, the requests' 28/0 and the managed
     mode's 61/0;
   - `provider-faults-test.sh` 28/0 (item 9);
   - every brick's stack test;
   - the regression smoke on `bookshop-new-server` 19/19 (item 11);
   - the unit suite.
2. **Game A, `skerrow-ferries-cloud`, fake-aged as at v1.1's G5:
   PASS.** It was meant to age for real beside game B, but both
   bastions need host port 8080 (ISS-014), so it was played on Sunday
   after B (D832's fallback).
   - The hand-over check read f1 to f5 present.
   - The player agent sent every request through the CLI, and the
     provider carried each one out: `download-log`, `enable-extension
     pg_stat_statements`, and `reboot bookings` (about 13 s).
   - The budget page showed its figures: a budget of 850 €, 186.91 €
     spent, a forecast of 1 033.45 €, "over".
   - The GM found all 3 issues acceptable and all 5 faults found. The
     sealed checks read f1 and f5 fixed and f2 to f4 present, judged on
     the report, and the validators were green. Feedback was given and
     teardown left nothing.
   - The play is valid: the player read no file of the repository or
     the GM's.
3. **One fix on `v1.2-rg`** (`73a7821d`): the budget page's Hours
   column printed raw floats (`134.556944444444`). `fogbank.bill()` now
   writes hours rounded to the cent, as it does money, and whole hours
   stay integers. No image rebuild was needed.
4. **Release notes** (item 12): these.
5. **`publish-main`**: one run for both versions, `main` 60bad1f8 from
   `dev` 5c698b7a, tags `v1.1` and `v1.2`, pushed on the owner's word
   (2026-12-07).

Details are in v1.2's
[wave log](../v1.2/wave-log.md#release-test-started-2026-12-05-0800-utc),
from "Release test started".

### Known limits

- **No player resized a server or changed a parameter in game A.**
  The players proposed both but sent neither. Both paths rest on step
  2's provider, request and managed stack tests (items 3 and 4). No
  request went through the console either; the CLI carried them all.
- **Two games can't share a host** (ISS-014, open): `gmctl fit` accepts
  two games whose bastions both need port 8080.
- **The bastion keeps no web access log**, so the GM can't tell which
  console pages the players opened (O377, later).
- **ISS-013** (open, low): the server page and `fogbank show` list an
  extension in "the default database" without naming it.
- **O335** (open, after v1.1): a managed server's knob envelope against
  a resize's formula values.
- **v1.0's gating list**, carried to v1.1's release gate by D674, did
  not run in this test. That list is the stance check-list, the two-host
  sessions, v0.4's rehearsal, the long-running tests and OpenCode's live
  rerun (O305). The junior week's questions (O306, O310 to O312) are
  still open. The test's one real aging was game B's 8 hours on 13
  (v1.2's notes). At release the owner had not ruled whether they move
  to a later gate or are dropped. *After the release, 2026-12-07:* the
  owner dropped them (D838). No later gate owes them, and the junior
  week's questions are closed.
- **Security**: [v1.2's notes](../v1.2/README.md#known-limits), which
  cover the release as a whole.
