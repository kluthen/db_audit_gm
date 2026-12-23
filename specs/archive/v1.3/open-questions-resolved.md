> **Archived 2026-12-23.** v1.3 was released on 2026-12-20 (`main` `0d35d0df`, tag `v1.3`); the register's section on v1.3 (O380, closed), verbatim. Every question still open stays in the live register. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.3/`), still written from `specs/`.

## v1.3: provider moves

Raised when v1.3 was opened (D840); kept here as closed entries until
v1.3 is archived.

- **O380** (**closed**, D853: connections yes, commands on an open
  logical walsender no, mitigated and judged; raised 2026-12-08 from the
  owner's ruling on PM-Q5, D844) — Can a managed server's
  `pg_hba.conf` let a logical walsender in while keeping physical
  replication and base backups out, on the `postgres` brick's managed
  mode? A prototype on PostgreSQL 19 answers it before the master
  spec's approval. Refs:
  [v1.3 master spec](versions/v1.3/master-spec.md#64-the-physical-path-that-remains-detected-judged-not-blocked) 6.4.
