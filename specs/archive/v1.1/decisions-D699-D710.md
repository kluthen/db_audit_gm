> **Archived 2026-12-23.** v1.1 was released on 2026-12-07 with v1.2 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); entries D699 to D710 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.1/`), still written from `specs/`.

- **D699 (2026-11-25, spec-writer, capture W2, delegated as D688): the
  bastion's initial state is the state file itself,** rendered to
  `local/<playground>/fogbank-state.json`, mounted as a config at
  `/opt/gm/fogbank/initial-state.json` and copied into `/run/fogbank/`
  at each bastion start; the price list is its `types` and `storage`,
  no other file. Now in:
  [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) 2, 4.1.
- **D700 (2026-11-25, spec-writer, capture W2, delegated as D688): the
  GM's requests go through a GM-side spool** in the local
  implementation, claimed by the running provider as the players' are
  (`origin: gm`), so one loop applies every change to a server;
  `gmctl provider params` is the GM-only verb `params`, built by chunk
  5 through the registry to chunk 7's handler. Rejected: `gmctl
  provider apply` changing services itself, a second applier racing
  the loop. Now in:
  [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) 6.1, 6.2,
  7; [build plan](versions/v1.1/build-plan.md) chunk 5.
- **D701 (2026-11-25, spec-writer, capture W2, delegated as D688): the
  action registry is two tables, `ACTIONS` (verbs) and `HOOKS`
  (moments),** of `module:function` names imported at first use;
  chunk 5 writes chunk 7's entries ahead, refused as "not available"
  until `managed.py` exists, so chunk 7 changes no `provider.py`. Now
  in: [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) 7;
  [build plan](versions/v1.1/build-plan.md) chunks 5, 7.
- **D702 (2026-11-25, spec-writer, capture W2, delegated as D688): a
  request is never applied twice.** One claimed but left without an
  outcome by a provider stop fails as "interrupted" at the next start;
  one unclaimed when the bastion restarts is lost (its spool is on the
  `run` volume, the root filesystem being read-only). A resubmission
  costs less than a second reboot or resize. Now in:
  [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) 6.2, 6.3.
- **D703 (2026-11-25, the owner, during wave 2: "from now on, one chunk
  at a time"): κ = 1 for the rest of v1.1,** replacing κ = 2; a wave's
  chunks run one after another in the waves table's order, membership,
  edges and captures unchanged. Now in:
  [build plan](versions/v1.1/build-plan.md) v5, waves and workflow
  deltas.
- **D704 (2026-11-26, spec-writer, wave 2's notes, delegated as D688):
  a game restart sets the usage file aside with the events file,** same
  stamp, so the new game's use starts from its `use_since`, as its bill
  does; chunk 5 built it so. Now in: [master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging)
  6.9; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) 5.2,
  5.3; [build plan](versions/v1.1/build-plan.md) chunk 9.
- **D705 (2026-11-26, spec-writer, wave 2's notes, delegated as D688):
  `gmctl provider` as chunk 5 built it, on D700:** `apply` and `params`
  refused, nothing submitted, while the loop is down (never queued);
  `stop` leaves the unit installed; no GM `reboot`, intended (planting
  needs none; tests use the library). 8.5's wording corrected. Now in:
  [master spec](versions/v1.1/master-spec.md#611-how-the-gm-sets-it-up-and-runs-it) 6.11, 8.5.
- **D706 (2026-11-26, spec-writer, wave 2's notes, delegated as D688):
  the provider's unit as chunk 5 built it:** `run` exits 0 off a
  deployed game or on another game's unit, and ends when the stage
  leaves the deployed ones (`failed` included); with no user systemd
  manager, deploy and restart refused, clean-restart done with a note.
  Now in: [master spec](versions/v1.1/master-spec.md#611-how-the-gm-sets-it-up-and-runs-it) 6.11.
- **D707 (2026-11-26, spec-writer, wave 2's notes, delegated as D688):
  events and messages as chunk 5 built them:** the final status event
  after the outcome; an origin a verb does not admit refused as `<verb>
  is not a verb of fogbank`, the wrapper's text too; the resize's two
  messages; origin `gm` only on the GM side. Now in: [fogbank interfaces](versions/v1.1/fogbank-interfaces.md)
  5.1, 6.3, 7; [build plan](versions/v1.1/build-plan.md) chunk 8.
- **D708 (2026-11-26, spec-writer, wave 2's notes, delegated as D688):
  the console as chunk 6 built it:** the Events page and `fogbank
  events` list status changes too (W2 already put them in the events;
  a cloud's event log shows them); `/console/index` answering 200 with
  the Servers page is acceptable. Now in:
  [master spec](versions/v1.1/master-spec.md#82-pages) 8.2.
- **D709 (2026-11-26, spec-writer, wave 2's notes, delegated as D688):
  the bastion's `brick.yaml` gets no `report_tools`.** `report:<tool>`
  evidence is checked against the fault's target brick, and a managed
  server's is `postgres`, which lists `pgbadger`; that players run it
  on the bastion is the evidence's `how`. The format is unchanged.
- **D710 (2026-11-26, spec-writer, wave 2's gate, delegated as D688):
  the rollback timeout stays 120 s, and a resize's downtime is about 9
  s:** a clean restart at the example's size took 12 s; three resizes
  were down 8.83 to 9.03 s, not research P2's 4 s. Now in: [master spec](versions/v1.1/master-spec.md#68-what-a-resize-does)
  6.8, 19; [build plan](versions/v1.1/build-plan.md) measurements.
