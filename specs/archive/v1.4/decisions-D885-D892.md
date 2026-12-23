> **Archived 2026-12-23.** v1.4 released on 2026-12-23 (`main` `30ba0add`, tag `v1.4`); entries D885 to D892 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`; links to the build plan archived in the same pass were repaired to its archived path (`archive/v1.4/`), still written from `specs/`.

- **D885 (2026-12-02, the owner, "have the spec writer consolidate these
  new versions"): v1.4 is consolidated** into its master spec, access
  model and trap catalogue, on branch `v1.4-spec`, awaiting approval;
  the research record closes. Now in: [versions/v1.4/](versions/v1.4/README.md).
- **D886 (2026-12-02, the owner, "i'll bow to your recomendations"):
  the players' tool is plpgsql_check 2.11.1, not preloaded;** no
  plprofiler or pldebugger (PL-Q4; O336). Read with the options model:
  in every image, inert until created. Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 7.1, 5.2, 18.
- **D887 (2026-12-02, the owner, as recommended): the module's code
  lives in the existing domains and purposes,** landing only with the
  option through `module_material:` (PL-Q5; O336). Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 6.2, 6.3.
- **D888 (2026-12-02, the owner, as recommended): v1.4 uses v1.2's
  control panel `run-job` for short tests, and leaves the version traps
  to upgrade missions;** it needs no v1.2 engine (PL-Q6; O336). Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 13.
- **D889 (2026-12-09, spec-writer, at `dev`'s merge into `v1.4-spec`,
  v1.3 built first by D851): v1.4 takes the `postgres` brick version
  after v1.3's 0.8.0 (0.9.0), adds to the managed mode's lists beside
  v1.3's without touching its log rules, and revises v1.3's access
  model;** the grounding re-read at `dev` `999183aa`. Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 7.1, 9, 16, 17;
  [v1.4 access model](versions/v1.4/access-model.md) header.
- **D890 (2026-12-09, spec-writer, same merge): v1.4 adds no move or
  move trap; a move of a database carrying the module meets v1.3's
  rows as they stand** (owners under `--no-owner`, event triggers,
  plpgsql_check as a preload library once allowlisted, triggers not
  firing for replicated rows, a move's restore as a restore drill).
  Replaces "v1.3 is unrelated". Now in: [v1.4 master spec](versions/v1.4/master-spec.md)
  13; [trap catalogue](versions/v1.4/trap-catalogue.md) intro, 5;
  [access model](versions/v1.4/access-model.md) 9.
- **D891 (2026-12-09, spec-writer, same merge): the game assistant in
  v1.4 reaches no database and its deny rules stay as they are;** it
  writes the SQL that reads the code and reads only what players show
  it, under its minimisation rules. The consolidation's "reads the code
  as the players do" contradicted its v0.7 stance (`psql` denied). Now
  in: [v1.4 master spec](versions/v1.4/master-spec.md) 3, 8.1, 12, 15,
  17 item 8; [access model](versions/v1.4/access-model.md) 1, 5, 9.
- **D892 (2026-12-09, spec-writer, after the independent review of
  v1.4's revision): a purpose's module material takes the purpose's
  per-part form,** `module_material: {plpgsql: {<part>: <file>}}`, SQL
  for a database part, module jobs for the runner, copied by the GM as
  the rest of its material; the database part's node's option governs.
  Purposes have no loader, so the domain form could not apply. Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 6.2, 6.3, 15, 16.
