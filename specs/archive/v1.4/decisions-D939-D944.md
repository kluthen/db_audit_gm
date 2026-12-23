> **Archived 2026-12-23.** v1.4 released on 2026-12-23 (`main` `30ba0add`, tag `v1.4`); entries D939 to D944 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`; links to the build plan archived in the same pass were repaired to its archived path (`archive/v1.4/`), still written from `specs/`.

- **D939 (2026-12-22, spec-writer for the wave driver, G5's gate fix):
  the definer fault's check and planting run unrecorded.** The check's
  attack, run as `shop_app`, stayed in `pg_stat_statements` after a fake
  game's reset, readable by the players; its planting now grants
  `gm_check` `SET` on the ten recording parameters, seen in
  `pg_parameter_acl`; revoked, the check exits 2. Now in:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §2.4.
- **D940 (2026-12-22, spec-writer for the wave driver, the architect's
  wave 3 gate review): the release play's tail floor is 20m, and the
  release gate names the open issues it tolerates.** At 15m the early
  check always falls after the hand-over (ISS-024). `module-faults-test.sh`
  joins both gates, and a query after the hand-over checks D939.
  ISS-024 to ISS-026 stay subject to the owner's confirmation. Now in:
  [v1.4 build plan](archive/v1.4/build-plan.md), "Release gate".
- **D941 (2026-12-22, spec-writer for the wave driver, the architect's
  wave 3 gate review): D917's exporter recipe ships untried in a game,
  and the release notes say so.** A probe would need an exporter,
  Prometheus and Grafana beside a fixture kept without monitoring; the
  first scenario to use the recipe checks it at its setup. Now in:
  [v1.4 build plan](archive/v1.4/build-plan.md), "Release gate" step 4,
  [v1.4 interfaces](versions/v1.4/interfaces.md) §3.2.
- **D942 (2026-12-23, the owner, on the release gate's security check):
  PgBouncer moves to 1.26.2 in v1.4, as brick `pgbouncer` 0.1.3.** A
  security release: 10 CVEs, 1.26.1 affected, two of them reachable from
  a game's network. Now in:
  [v1.4 build plan](archive/v1.4/build-plan.md), "Release gate" step 1.
- **D943 (2026-12-23, the owner, on the same check): D445 applies to
  v1.4's release rebuild; seven bricks take their next patch version.**
  At their v1.3 tags, a host holding those images would never get the
  Debian fixes, as deploy builds only missing images. Now in:
  [v1.4 build plan](archive/v1.4/build-plan.md), "Read first" (the
  versions) and "Release gate" step 1.
- **D944 (2026-12-23, the owner, on the same check): the check's other
  findings are accepted for v1.4, reviewed at the next brick rebuild or
  by 2027-02-01.** OpenSSL CVE-2026-120664; nginx CVE-2026-141128,
  -141132, -141133, -141135, -141138, -137663; curl's 13 records; Python
  CVE-2026-147483; eight Go findings in `grafana`, `prometheus`,
  `pgwatch`, `postgres-exporter`. No Debian fix, or low risk. Now in:
  `.tech`, [v1.4 build plan](archive/v1.4/build-plan.md), "Release gate".
