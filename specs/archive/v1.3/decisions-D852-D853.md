> **Archived 2026-12-23.** v1.3 was released on 2026-12-20 (`main` `0d35d0df`, tag `v1.3`); entries D852 to D853 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.3/`), still written from `specs/`.

- **D852 (2026-12-08, the owner, PM-Q13 as recommended): server
  lifecycle is a later version of its own, not numbered,** with a report
  on a spawned instance and a managed major upgrade. Now in:
  [master spec](versions/v1.3/master-spec.md) 19.
- **D853 (2026-12-08, the owner's top-level session under the owner's
  delegation, on the PM-Q5 prototype): logical replication out stays, with seven
  mitigations:** `REPLICATION` only on a provider-made role; `pg_hba`
  pinning it to one database and the destination, physical `reject`;
  the SQL slot functions revoked, a drop-slot action; slot bounds;
  `log_replication_commands` on, a physical command out of bounds and
  checked at evaluation; the role revoked at the move's end; the
  residual `BASE_BACKUP` path a known limit, no `.tech` entry. Why: the
  prototype showed `pg_hba.conf` closes physical connections but not
  physical commands on an open logical walsender. Closes O380. Now in:
  [master spec](versions/v1.3/master-spec.md) 6.2–6.4;
  [access model](versions/v1.3/access-model.md) 11.
