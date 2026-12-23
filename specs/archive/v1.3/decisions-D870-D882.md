> **Archived 2026-12-23.** v1.3 was released on 2026-12-20 (`main` `0d35d0df`, tag `v1.3`); entries D870 to D882 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.3/`), still written from `specs/`.

- **D870 (2026-12-08, spec-writer for the wave driver, capture W2):
  wave 1's three departures the driver accepted are written into W1:**
  the `credentials` prefix `panel.use[cutover]`, the revocations in
  `postgres`, `template1` and `template0`, the slot fault without an
  `engines` range. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §1.4, §1.7, §1.8, §2.11.
- **D871 (2026-12-08, the owner: "you're allowed to work up to 3 chunk
  at a time"): κ = 3 for v1.3 from wave 2,** replacing D703's one at a
  time; Docker stays serialised by the lock. Wave 2 runs 3, then 4 and
  6; wave 3 runs 8, then 9 and 10. Now in:
  [build plan](archive/v1.3/build-plan.md) v3, waves and workflow deltas.
- **D872 (2026-12-08, spec-writer for the wave driver, capture W2): the
  switch's settings and the defaults (slot bounds, prefix) are the
  provider's own lines in the include, before the set's;** the switch is
  pending while they are; `admin`'s `SET` on `log_min_messages` is
  revoked and granted back in the edit that turns the switch, not at
  the reboot. Now in: [v1.3 interfaces](versions/v1.3/interfaces.md) §2.2, §2.3.
- **D873 (2026-12-08, spec-writer for the wave driver, capture W2):
  turning the switch off is refused while a replication role exists**
  ("replication roles exist on `<server>`: drop them first"), a refusal
  master spec 6.5 lacks: a role's walsender outlives the switch, and the
  log's bound with it. The owner may revisit it. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.2.
- **D874 (2026-12-08, spec-writer for the wave driver, capture W2): the
  requests' mechanics:** three more refusals (a role name over 63
  bytes, the destination the server itself, the destination not
  running); the block records each destination and is refreshed by a
  hook between changes; the credentials file is libpq keywords; a drop
  runs `DROP OWNED` and leaves the file. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.4–§2.6.
- **D875 (2026-12-08, spec-writer for the wave driver, capture W2): the
  state's `replication` block shows the switch, the bounds in force,
  roles and slots, never an address; the transfer-out rate is a
  top-level `transfer_out` key,** and `fogbank.bill` is unchanged:
  nothing is metered. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.7, §2.9.
- **D876 (2026-12-08, spec-writer for the wave driver, capture W2): a
  move check reads what the answer key lists from its own `end_state`
  entry's `expect:`,** with the direction, `keep`, the hand-over, the
  switch's spans and the prefixes as variables; eleven standard
  `move-*.sh` scripts; chunk 6 takes `model.py` for it. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.10.
- **D877 (2026-12-08, the owner, resuming after the pause: "limit
  number of parallel chunk to 2"): κ = 2 for v1.3 from now on, wave 2
  and wave 3,** superseding D871's κ = 3; Docker stays serialised by the
  lock. The run orders are unchanged: wave 2 runs 3, then 4 and 6; wave
  3 runs 8, then 9 and 10. Now in:
  [build plan](archive/v1.3/build-plan.md) v4, waves and workflow deltas.
- **D878 (2026-12-08, the wave driver under the owner's delegation,
  chunk 6, 85110f34): three readings of the move's checks.** Within
  bounds counts `BASE_BACKUP` and any `START_REPLICATION` or
  `CREATE_REPLICATION_SLOT` without `LOGICAL` (`pg_receivewal` names no
  `PHYSICAL`); move-ownership takes `public` left to `pg_database_owner`
  as owned, array and row types following their base object;
  move-within-bounds exits 2 on an unreadable physical-command line, a
  move into managed, or an empty `CHANGE_HANDOVER_AT`; two known limits
  noted. Now in: [v1.3 master spec](versions/v1.3/master-spec.md) 6.4, 9.2;
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.10.
- **D879 (2026-12-09, spec-writer for the wave driver, capture W3): the
  scenario document's `## Changes` shows a `provider-move`'s move
  fields** (direction and ends, the switch at hand-over, egress with the
  rate's figure and the servers staying, the retirement's saving), each
  check's `expect:`, and a **Missing** line for §3.2's rules; a
  scenario without a move keeps its document byte for byte. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §3.1.
- **D880 (2026-12-09, spec-writer for the wave driver, capture W3): the
  retirement's judged saving is the source's monthly bill at its
  planted type, computed by `fogbank.price`;** no answer-key key holds
  it, as wave 1 built none. The egress `estimate` is the volume times
  the listed rate, and the story keeps the change stream under a fifth
  of the size so every accepted method lies within ±25%. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §3.1, §3.2 steps 6, 7.
- **D881 (2026-12-09, spec-writer for the wave driver, capture W3):
  `pg-logical-slot-retained` and the switch-off trap exclude each other
  on one managed source,** since the planted slot needs the switch on in
  `set` (§1.8). Chunk 10 keeps the switch off (master spec 9.4's
  default, and the version's headline mechanic played in G4); its
  slot-left-behind trap is the players' own, judged by
  `move-no-slot.sh`. DoD item 9 is already met by chunk 7. The GM's
  pick: the owner may reverse it. Now in:
  [build plan](archive/v1.3/build-plan.md) v5, chunk 10;
  [v1.3 interfaces](versions/v1.3/interfaces.md) §3.2 step 8.
- **D882 (2026-12-09, spec-writer for the wave driver, capture W3): a
  move's preparation rules:** out of managed, `keep` names `backups` and
  `monitoring`, the end state carries the five out-of-managed checks,
  `cutover` takes `credentials: true` and the panel path
  `cutover-password`; into managed, `credentials` stays off unless the
  story rotates a password; the location row needs a scenario-only
  fault definition. Held by the skills and the document, not the
  loader. Now in: [v1.3 interfaces](versions/v1.3/interfaces.md) §3.2.
