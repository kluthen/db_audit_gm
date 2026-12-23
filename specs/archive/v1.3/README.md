# v1.3 — archive

Status: archived 2026-12-23, on the owner's word ("archive older
versions"). v1.3, provider moves, was released on 2026-12-20: its
release gate passed, `main` `0d35d0df` was published from `dev`
`bd4abfe8`, tagged `v1.3` and pushed. Live summary: the
[v1.3 page](../../versions/v1.3/README.md) and its release notes, the
[v1.3 master spec](../../versions/v1.3/master-spec.md), its
[access model](../../versions/v1.3/access-model.md) and its
[trap catalogue](../../versions/v1.3/trap-catalogue.md).

## Archived files

Kept verbatim; never edited after this pass. The build plan keeps its
name and depth (`specs/versions/v1.3/` to `specs/archive/v1.3/`); its
links to the version's other documents, which stay in
`specs/versions/v1.3/`, no longer resolve from here, as its notice says.
The decision and question files' links were written from `specs/`;
those to the build plan were repaired to its archived path.

| File | Purpose |
|---|---|
| [build-plan.md](build-plan.md) | The v1.3 build plan, v6: eleven chunks in three waves, the gates, the release gate. Fully executed |
| [decisions-D840-D850.md](decisions-D840-D850.md) | The owner's rulings on the research (PM-Q1 to PM-Q11) |
| [decisions-D852-D853.md](decisions-D852-D853.md) | Server lifecycle left to a later version; logical replication out and its mitigations |
| [decisions-D855-D862.md](decisions-D855-D862.md) | The review settled, the approvals, capture W1, capture W2's addressing |
| [decisions-D870-D882.md](decisions-D870-D882.md) | Captures W2 and W3, the parallel chunks, the move's checks |
| [decisions-D884.md](decisions-D884.md) | The panel lint masks node names |
| [open-questions-resolved.md](open-questions-resolved.md) | The register's section on v1.3 (O380) |

The ranges leave out D851, the build order (live, below). D854, D863 to
D869 and D883 were reserved and never used.

## Where it now lives

Paths are relative to `specs/`. "MS" is `versions/v1.3/master-spec.md`,
"AM" `versions/v1.3/access-model.md`, "TC"
`versions/v1.3/trap-catalogue.md`, "IF" `versions/v1.3/interfaces.md`
and "BP" the build plan archived here, followed by their sections;
"v1.3's page" is `versions/v1.3/README.md`. "History" marks a process
ruling with no standing content, or a ruling a later one replaced.

| ID | Ruling | Now lives in |
|---|---|---|
| D840 | v1.3 is opened as provider moves, framing C: both directions executed | MS 1, 2 |
| D841 | A move is between self-managed PostgreSQL (no provider, or a `vm` server) and a Fogbank managed server, either way | MS 5.1 |
| D842 | The target is pre-provisioned by the scenario | MS 9.4 |
| D843 | The source is retired by a report with its saving | MS 9.1, 9.3 |
| D844 | Logical replication is opened out of a managed server | MS 6 |
| D845 | A panel action through which the application team takes a new password | MS 7 |
| D846 | Egress is a data-transfer-out rate on the price list and budget page, a planning figure, not metered | MS 8 |
| D847 | No migration tool beyond PostgreSQL's own | MS 2 |
| D848 | No endpoint or DNS alias | MS 2 |
| D849 | The location trap is a catalogue row | TC 3 |
| D850 | The example scenario is played out of managed, in skerrow-ferries-cloud's world; into managed is a short fixture | MS 11 |
| D852 | Server lifecycle is a later version of its own, not numbered | MS 19 |
| D853 | Logical replication out stays, with seven mitigations | MS 6.2–6.4; AM 11 |
| D855 | The review's four blocking points and five notes settled | MS 6.2, 6.4, 6.6, 7, 9.2, 12–14, 18, 19; AM 5, 7, 8, 11, 12 |
| D856 | v1.3's master spec, access model and trap catalogue approved under the owner's delegation | History (process): MS status; v1.3's page |
| D857 | The re-review's three notes | MS 6.4; AM 11 |
| D858 | v1.3's build plan approved under the owner's delegation | History (process): BP gates |
| D859 | What the spec left to the loader and the panel's template | IF §1.1–§1.5 |
| D860 | The staged password's storage | IF §1.6 |
| D861 | `postgres` 0.8.0's managed mode | IF §1.3, §1.7 |
| D862 | A `managed-db` server's service renders `endpoint_mode: dnsrr`; the provider writes the destination's task address `/32`; players and subscriptions connect to `<server>` | IF §2.1 |
| D870 | Wave 1's three departures written into W1 | IF §1.4, §1.7, §1.8, §2.11 |
| D871 | κ = 3 for v1.3 from wave 2 | History: superseded by D877 |
| D872 | The switch's settings and defaults the provider's own lines | IF §2.2, §2.3 |
| D873 | Turning the switch off is refused while a replication role exists | IF §2.2 |
| D874 | The requests' refusals, the refreshed block, the credentials file, the drop | IF §2.4–§2.6 |
| D875 | The state's `replication` block shows the switch, the bounds in force, roles and slots, never an address; the transfer-out rate is a top-level `transfer_out` key | IF §2.7, §2.9 |
| D876 | A move check reads its `expect:`; eleven `move-*.sh` scripts | IF §2.10 |
| D877 | κ = 2 for v1.3 from now on, wave 2 and wave 3 | History (process): BP waves and workflow deltas |
| D878 | Three readings of the move's checks | MS 6.4, 9.2; IF §2.10 |
| D879 | The scenario document's `## Changes` shows a `provider-move`'s move fields | IF §3.1 |
| D880 | The retirement's judged saving is the source's monthly bill at its planted type, computed by `fogbank.price` | IF §3.1, §3.2 steps 6, 7 |
| D881 | `pg-logical-slot-retained` and the switch-off trap exclude each other on one managed source | IF §3.2 step 8 |
| D882 | A move's preparation rules | IF §3.2 |
| D884 | The panel lint masks the scenario's node names in a player field before matching fault parameter values | IF §3.4 |

Resolved questions, each living where its deciding decision lives:

| Question | Resolved by |
|---|---|
| O380 | D853 |

## Left in place

| Document | Role | Referrers |
|---|---|---|
| `specs/versions/v1.3/README.md` | The version's page and release notes | both indexes |
| `specs/versions/v1.3/master-spec.md`, `access-model.md`, `trap-catalogue.md` | The contract for provider moves, and its companions | `specs/bricks-and-faults.md`, v1.4's and v1.5's documents, `fixture-move-in`, the register (O400) |
| `specs/versions/v1.3/interfaces.md` | The captures: names, keys and mechanics the code follows | `bricks/bastion/`, `bricks/scheduler/`, `tools/gm/panel.py`, a skill, `specs/formats.md` |
| `specs/versions/v1.3/wave-log.md` | Execution record, live as earlier versions' are | a calibration record in `tools/fake_aging/calibration/`, the page |
| `specs/research/provider-moves/` | The closed research record behind the version | the page, the indexes |

Links to the build plan in the documents left in place, and its path in
ISS-023 (closed), were repaired to the archived path.

## Carried forward

- **D851** (2026-12-08, the owner) stays live: the build order, v1.3,
  v1.4, then v1.5. v1.5 is not built, and reuses v1.3's logical-slot
  fault.
- **O400**, whether v1.5's capture may read a managed server through the
  replication role v1.3 opened (master spec 17), is in the
  [register](../../open-questions.md).
- **Server lifecycle** (D852), a later version of its own, not numbered:
  master spec 19.
- ISS-023 (downtime counting gaps after the play) was closed without a
  fix, on the owner's word; the example's GM notes keep a watch note.
