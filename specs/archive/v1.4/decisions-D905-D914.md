> **Archived 2026-12-23.** v1.4 released on 2026-12-23 (`main` `30ba0add`, tag `v1.4`); entries D905 to D914 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`; links to the build plan archived in the same pass were repaired to its archived path (`archive/v1.4/`), still written from `specs/`.

- **D905 (2026-12-21, spec-writer for the wave driver, capture W1):
  what the spec left to the option, the loader and the player page is
  fixed.** `plpgsql` declared as `standby_build` is (brings nothing);
  its engine rule a loader table, not an option field (no format addition
  beyond `module_material:`); a domain's module file one `.sql`, refused
  with `databases:`, creating no role, run after the derivations and
  before the histories; module jobs only in the purpose's runner file;
  marked player-doc sections served from a rendered copy. Now in:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §1.1–§1.4.
- **D906 (2026-12-21, spec-writer for the wave driver, capture W1):
  the exporter's carrier is postgres_exporter's custom-query file,
  switched by `FUNCTION_STATS` (default off), drawn in two panels.**
  0.21.1 still lists `--extend.query-path` (deprecated), so no
  dependency is added and G3's chunk-4 part does not arise; two panels,
  as the series have three units. Now in:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §1.5.
- **D907 (2026-12-21, spec-writer for the wave driver, capture W2):
  the module material is fixed.** The shop: `updated_at` and status
  history triggers on orders; the fault's definer function a new
  customs-status wrapper for `shop_app`, not the portal's API (the
  fixture has no portal; the fill never runs it); the `monitoring`
  wrapper behind a psql `\if`. The purpose: `rpt.load_product_sales()`
  through a landing table on the target, job `load-product-sales`
  (`products.load`) at 02:15. Now in:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §2.1–§2.3.
- **D908 (2026-12-21, spec-writer for the wave driver, capture W2):
  the faults' mechanics.** A check calls as the application's role
  through a `SET`-only membership of `gm_check` that the fault's own
  state injection grants (`check_role_sql` runs on composed loads
  only); the swallowed exceptions' bad rows sit in the landing table (a
  fault plants on one node); overlays on `campaign` and
  `fixture-fogbank`. Now in:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §2.4.
- **D909 (2026-12-21, spec-writer for the wave driver, capture W2):
  enabling plpgsql_check on Fogbank does not preload it.** Its preload
  is a request of its own, pending reboot, as master spec 17 item 5
  reads two requests; no grant to `admin` is needed. Now in:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §2.5.
- **D910 (2026-12-21, the owner): the shop's audit triggers on orders
  only in v1.4.** No customers' audit trigger: its rows are
  customer-linked, so its table would either be a false register
  finding or be listed in every game. It comes with the first scenario
  that needs it, with its data-register entries. Closes O384 (a); G7
  done. Now in: [v1.4 master spec](versions/v1.4/master-spec.md) 6.3,
  [v1.4 interfaces](versions/v1.4/interfaces.md) §2.1.
- **D911 (2026-12-21, spec-writer for the wave driver, chunk 6 as
  built): the definer fault's planting also grants `TEMPORARY` on the
  database to `PUBLIC`.** It restates PostgreSQL's default on every
  engine, which the check's shadow tables need; the one trace is an
  explicit ACL in `\l`. A revoked `TEMPORARY` or membership is exit 2.
  Now in: [v1.4 interfaces](versions/v1.4/interfaces.md) §2.4.
- **D912 (2026-12-21, spec-writer for the wave driver, chunk 6 as
  built): the swallowed-exceptions fault names its target node and its
  runner's brick.** A `node` parameter (default `reporting`), since the
  check runs on the runner; `scheduler` 0.6.0 in `applies_to`, as the
  loader requires the check node's brick. Now in:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §2.4.
- **D913 (2026-12-21, spec-writer for the wave driver, wave 2's
  structural review): a domain's module file has two runners.**
  Composed (`domains:`): `load-data` runs it after the derivations;
  copied (`domain:`): the GM appends it after `load.sql`, only on a node
  choosing the option, as the shop is copied and `load-data` refuses
  it. Refines 6.2's text, reverses nothing. Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 6.2,
  [v1.4 build plan](archive/v1.4/build-plan.md) chunk 7.
- **D914 (2026-12-21, the owner): the exporter's function query is on
  wherever the function panel is seeded.** The setup skill turns
  `FUNCTION_STATS` on wherever the `grafana` companion's panels 6 and 7
  are seeded, module or not, so the panel never lies. Closes O383 (a).
  Now in: [v1.4 master spec](versions/v1.4/master-spec.md) 10,
  [v1.4 interfaces](versions/v1.4/interfaces.md) §1.5,
  [v1.4 build plan](archive/v1.4/build-plan.md) chunk 7.
