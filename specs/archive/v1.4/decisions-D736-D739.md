> **Archived 2026-12-23.** v1.4 released on 2026-12-23 (`main` `30ba0add`, tag `v1.4`); entries D736 to D739 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`; links to the build plan archived in the same pass were repaired to its archived path (`archive/v1.4/`), still written from `specs/`.

- **D736 (2026-12-02, the owner, "this is an optionnal module (at the
  discretion of both the GM and the initiator ...)"): PL/pgSQL is an
  optional module** of a game: present at the GM's discretion, or when
  the initiator's brief asks for that tech. Not every scenario's
  baseline; the code the domains carry today stays. A full scenario
  built around it comes in a later version, not v1.4. Now in:
  [research/plpgsql/usage-draft.md](research/plpgsql/usage-draft.md) 1, 4 (PL-Q9 open: the opt-in's form).
- **D737 (2026-12-02, the owner, "we will keep to trusted pl (pl pgsql,
  mostly)"): trusted languages only,** narrowing D734: no plpython3u or
  plperl(u) in the brick (PL-Q3 closed). Oracle heritage kept only in
  its trusted forms (package schemas, package variables); orafce and
  dblink later. Now in: [research/plpgsql/trap-catalogue.md](research/plpgsql/trap-catalogue.md) 5, 9; [versions/README.md](versions/README.md).
- **D738 (2026-12-02, the owner): the players may report the fault,
  edit an existing function or procedure, or create a new one** (PL-Q2
  closed, creation included). Sealed checks judge behaviour, never the
  code's text. Now in: [research/plpgsql/usage-draft.md](research/plpgsql/usage-draft.md) 5.
- **D739 (2026-12-02, the owner, "Keep the test short and to the
  point"): v1.4's tests use the short traps only** (aging class S);
  tail and real-load traps stay in the catalogue, untested in v1.4
  (PL-Q1 closed). Now in: [research/plpgsql/trap-catalogue.md](research/plpgsql/trap-catalogue.md) intro, 8.
