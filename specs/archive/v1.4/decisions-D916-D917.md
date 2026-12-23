> **Archived 2026-12-23.** v1.4 released on 2026-12-23 (`main` `30ba0add`, tag `v1.4`); entries D916 to D917 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`; links to the build plan archived in the same pass were repaired to its archived path (`archive/v1.4/`), still written from `specs/`.

- **D916 (2026-12-22, spec-writer for the wave driver, capture W3):
  the GM's module steps, the scenario document's module line and the
  game assistant's texts are fixed.** The line names each module file
  and prints one not in place as missing, as no loader checks the GM's
  copy (D913); the assistant may draft database code, an exception to
  "you don't write scripts". Now in:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §3.1, §3.2, §3.4.
- **D917 (2026-12-22, spec-writer for the wave driver, capture W3):
  with `FUNCTION_STATS` on, the exporter names the database holding the
  customer's code; `fixture-plpgsql` carries no monitoring.** Function
  statistics are per database and every exporter reads `postgres` today,
  so panel 6 would stay empty for good; the fixture is kept minimal
  (master spec 17 item 7), on five nodes. Now in:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §3.2, §3.3.
