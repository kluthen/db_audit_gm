> **Archived 2026-12-23.** v1.4 released on 2026-12-23 (`main` `30ba0add`, tag `v1.4`); entries D900 to D903 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`; links to the build plan archived in the same pass were repaired to its archived path (`archive/v1.4/`), still written from `specs/`.

- **D900 (2026-12-09, the owner, "specs are approved"): v1.4 is
  approved,** its master spec, access model and trap catalogue,
  D885–D892 with them and master spec 18's three readings; the extra
  trap row offered with it (audit triggers on a logical-replication
  target's unpublished tables) is not taken. Read by the wave driver as
  settling O381 and O382 as recommended (D901, D902). Now in:
  [versions/v1.4/](versions/v1.4/README.md); [v1.4 master spec](versions/v1.4/master-spec.md) 18.
- **D901 (2026-12-09, the owner, with the approval, as recommended):
  the module's faults declare the existing `requires_option: plpgsql`;
  no `option_present` field** (supersedes that part of D758). Closes
  O381. Now in: [v1.4 master spec](versions/v1.4/master-spec.md) 5.2,
  11.2, 17 item 1, 18.
- **D902 (2026-12-09, the owner, with the approval, as recommended):
  plpgsql_check and the `plpgsql` option on engine 19 only;** the
  loader refuses the option on another engine, the 13 and 13-19 images
  carry no plpgsql_check. Closes O382. Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 5.2, 7.1, 17 items 1, 2, 18.
- **D903 (2026-12-09, the wave driver, from the security-advisor's
  preflight): plpgsql_check is pinned at 2.12.1 if the trixie index
  carries it when the build installs it, else at 2.11.1-1.pgdg13+1,**
  found clear with no new package; 2.12.1 (a crash fix) was in PGDG's
  pool, not the index. 7.1's "newer than 19.0-1" was wrong: 19.0-1
  meets the dependency. Now in: [v1.4 master spec](versions/v1.4/master-spec.md) 7.1, 14.
