# Provider moves: questions for the owner

Status: research, 2026-12-08. These are local IDs (PM-Q*), not
register IDs: no decision or open-question number is taken in `dev`'s
registers until the owner rules. R§ is
[research-draft.md](research-draft.md), O§
[objective-draft.md](objective-draft.md). Each question carries a
recommended answer `(proposed)`.

## The objective

- **PM-Q1 — Which framing is v1.3?** (O§2)
  Recommended: **C, both directions executed**, A's plan-only form
  included for free, none of D.
- **PM-Q2 — Which ends count as a provider move?** (R§1.1, O§4)
  Recommended: self-managed (no provider, or a Fogbank `vm` server)
  to a Fogbank managed server and back. Managed to managed, and a
  second provider, out.
- **PM-Q3 — Who provides the target?** (R§5 item 1, O§3)
  Recommended: **pre-provisioned by the scenario**, as in v1.2,
  possibly at the wrong size for the players to resize. No server
  creation; a "held" server started on order is the cheapest later
  form.
- **PM-Q4 — How is the source retired?** (R§6.2)
  Recommended: **by a report**, with its saving, as `cost-idle-server`
  is judged; no delete action.
- **PM-Q5 — Do we open logical replication out of a managed server?**
  (R§2.3, R§5 item 3)
  Recommended: **yes**, as RDS, Cloud SQL and Azure do: a static
  provider switch (`wal_level`, slots, senders; a reboot) and a
  provider action giving a role `REPLICATION`, the provider's
  `pg_hba.conf` keeping physical replication out. A prototype proves
  the `pg_hba.conf` split before the spec is approved; if it fails,
  out of managed is dump and restore only.
- **PM-Q6 — How do the applications get their passwords after a move
  out of managed?** (R§2.7, R§3.4)
  Recommended: **a new panel action** through which the application
  team takes a new password for a connection (`set-app-password`,
  name to settle); the players set it on the target and press. The
  applications' passwords are not handed to the players.
- **PM-Q7 — Egress: how far?** (R§2.8, R§5 item 5)
  Recommended: **a data-transfer-out rate on Fogbank's price list and
  budget page, a planning figure from the story's sizes, not metered.**
  Fogbank's documentation carries an exit waiver on the 2024 pattern
  (ask support first, move everything), which a plan can claim.
- **PM-Q8 — Any migration tool beyond PostgreSQL's own?** (R§2.4)
  Recommended: **no**. No DMS-like service and no pgcopydb on the
  bastion in v1.3: their lessons are the same holes logical
  replication has, and each new tool brings a `.tech` entry.
- **PM-Q9 — An endpoint or DNS alias to repoint?** (R§5 item 6)
  Recommended: **no**. `repoint-apps` and the players' pooler cover
  both cutover styles; a DNS cutover is later scenario content.
- **PM-Q10 — The location trap: machinery or a catalogue row?**
  (R§6.3)
  Recommended: **a catalogue row**: the target's zone named as outside
  the register's allowed locations, judged as a governance finding. No
  regions in the provider.

## Content and order

- **PM-Q11 — The example scenario: which direction is played?**
  (O§2 C)
  Recommended: **out of managed** played, a sequel to
  skerrow-ferries-cloud's world (the company leaving Fogbank, or moving
  one database back); **into managed** as a short test fixture.
- **PM-Q12 — Where does v1.3 sit against v1.4 and v1.5?** (R§7)
  Recommended: the number is a name, not a build order. Whichever of
  v1.3, v1.4 and v1.5 is approved first builds first; v1.3 and v1.4
  both add to the managed mode's lists and rebase cheaply. v1.3's
  "slot left behind" and v1.5's slot-retention trap share one fault
  definition, written by whichever builds first.
- **PM-Q13 — Server lifecycle as its own later version?** (O§2 D, O§3)
  Recommended: **yes**, not numbered now: player-created and deleted
  servers, snapshots, a report on a spawned instance (D665) and the
  managed major upgrade (v1.2 README, build note 7) together.
