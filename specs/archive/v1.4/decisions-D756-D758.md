> **Archived 2026-12-23.** v1.4 released on 2026-12-23 (`main` `30ba0add`, tag `v1.4`); entries D756 to D758 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`; links to the build plan archived in the same pass were repaired to its archived path (`archive/v1.4/`), still written from `specs/`.

- **D756 (2026-12-02, the owner, as recommended): Fogbank's managed
  lists gain `track_functions` and plpgsql_check** (allowlist and
  preload); event-trigger traps self-hosted only. An amendment of
  [v1.1 master spec](versions/v1.1/master-spec.md) 7.4, 7.5 by v1.4,
  not applied on v1.1's branches (PL-Q7; O336). Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 9.
- **D757 (2026-12-02, the owner, as recommended): an exporter query for
  function statistics and subtransaction waits, and a Grafana panel;**
  the seeds keep the defaults, so the panel stays empty until players
  turn statistics on (PL-Q8; O336). Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 10.
- **D758 (2026-12-02, the owner, as recommended): the opt-in is a
  `postgres` brick option, `options: [plpgsql]`;** the module's faults
  declare `option_present: plpgsql` (PL-Q9; O336 closed with D886–D888, D756, D757).
  Now in: [v1.4 master spec](versions/v1.4/master-spec.md) 5.2.
