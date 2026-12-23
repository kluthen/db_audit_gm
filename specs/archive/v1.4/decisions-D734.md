> **Archived 2026-12-23.** v1.4 released on 2026-12-23 (`main` `30ba0add`, tag `v1.4`); entry D734 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`; links to the build plan archived in the same pass were repaired to its archived path (`archive/v1.4/`), still written from `specs/`.

- **D734 (2026-12-02, the owner, "add plsql capabilities (both in usage,
  and failure points)", relayed by the top-level session): v1.4 is
  PL/pgSQL,** read as PL/pgSQL plus the other server-side languages where
  they share failure points (plpython3u, plperl), Oracle-heritage code
  as a usage pattern. Proposed for v1.3, moved since v1.3 holds provider
  moves (D677). Now in: [versions/README.md](versions/README.md) (roadmap); [research/plpgsql/](research/plpgsql/README.md) (O336).
