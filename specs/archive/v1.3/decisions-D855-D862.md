> **Archived 2026-12-23.** v1.3 was released on 2026-12-20 (`main` `0d35d0df`, tag `v1.3`); entries D855 to D862 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.3/`), still written from `specs/`.

- **D855 (2026-12-08, the owner's top-level session under the owner's
  delegation, on the independent review's REJECT of the v1.3 master
  spec): four blocking points and five notes settled.** The managed
  `pg_hba.conf` rule refuses network `replication` lines only, the local
  `postgres` line kept for the snapshot; the out-of-bounds check counts
  only physical commands after the hand-over, by a role other than
  `postgres`, off the local socket, with `log_line_prefix` kept to a
  timestamp and `%u` by refusal; `log_min_messages` bounded at `log`
  and taken from `admin` while the switch is on, changing v1.1's
  envelope (`log`, the exact bound, amended from `error` the same day),
  a value above it found in force reported out of bounds; the assistant
  denied both password files. Notes: the staged
  password's storage the build's, under a constraint; the role set by a
  SCRAM verifier; the walsender's reach narrowed; Give the password
  valid when stopped; the switch's lines' placement the build's. Now in:
  [v1.3 master spec](versions/v1.3/master-spec.md) 6.2, 6.4, 6.6, 7, 9.2, 12–14, 18, 19;
  [access model](versions/v1.3/access-model.md) 5, 7, 8, 11, 12.
- **D856 (2026-12-08, the owner's top-level session as wave driver,
  under the owner's delegation "you're allowed to run the waves without
  interruption"; not the owner's own approval): v1.3's master spec,
  access model and trap catalogue approved as they stand at `516ccc2e`,**
  after the independent re-review's OKAY, with the five points v1.3's
  page put for approval: D853 and D855, the password drop, the example
  `skerrow-ferries-repatriation`, the names and figures chosen. The
  owner may revisit any of them. Now in:
  [v1.3 master spec](versions/v1.3/master-spec.md) status;
  [v1.3's page](versions/v1.3/README.md).
- **D857 (2026-12-08, the wave driver under the owner's delegation, on
  the re-review's three notes): a restart's loss of the walsender log
  before it is an accepted limit; the provider's default
  `log_line_prefix` sits in the parameter set's file, included last;
  the out-of-bounds check counts from the game's first hand-over.** Now
  in: [master spec](versions/v1.3/master-spec.md) 6.4;
  [access model](versions/v1.3/access-model.md) 11.
- **D858 (2026-12-08, the owner's top-level session as wave driver,
  under the owner's delegation "you're allowed to run the waves without
  interruption"; not the owner's own approval): v1.3's build plan v1
  approved as written,** with its three choices confirmed: chunk 7's
  proposed traps for the fixture, the pick left to the chunk owner; the
  example's `aging.minimum` at most 8 hours; no intent or data
  preflight. Clears G1. The owner may revisit it. Now in:
  [build plan](archive/v1.3/build-plan.md) gates.
- **D859 (2026-12-08, spec-writer for the wave driver, capture W1):
  what the spec left to the loader and the panel's template is fixed.**
  A `provider-move` carries a `direction`, its methods are the three
  named, `egress` and `retirement` only where the source is Fogbank's;
  `keep`'s words `backups` and `monitoring`; chunk 1 owns the
  replication settings' list, envelopes and log rules, which chunk 3
  calls; `cutover-password` sits after Stop, is refused in place, and a
  failed drop names its file in the history. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §1.1–§1.5;
  [build plan](archive/v1.3/build-plan.md) chunks 1, 3.
- **D860 (2026-12-08, spec-writer for the wave driver, capture W1): the
  staged password lives in the scheduler program's memory, and for a
  restart of the program in a root-only file on the node's `/run`, fed
  back on its standard input;** a repoint takes the password staged for
  the node, else the one last used there, else the current one. Chosen
  over the GM's side, which a press-to-repoint gap and a loop restart
  would have to bridge. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §1.6.
- **D861 (2026-12-08, spec-writer for the wave driver, capture W1):
  `postgres` 0.8.0's managed mode** sets `log_replication_commands` in
  the provider's trailer, opens `pg_hba.conf` with the provider's empty
  marked block, and revokes the slot functions by name at initdb; the
  provider's default prefix is the seeds' usual one with `%m`. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §1.3, §1.7.
- **D862 (2026-12-08, spec-writer for the wave driver, capture W2): a
  `managed-db` server's service renders `endpoint_mode: dnsrr`; the
  provider writes the destination's task address `/32`; players and
  subscriptions connect to `<server>`.** Through a VIP swarm shows every
  client on a host as the load balancer (measured), so master spec
  6.2's intent holds only without it. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.1.
