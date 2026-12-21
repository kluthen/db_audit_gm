# v1.4 — Wave log

The driver's execution record for [build-plan.md](build-plan.md).

## Wave 1 (chunks 2, 1, 4) — started 2026-12-21

- **G1 cleared** 2026-12-21: the owner, "start working on v1.4".
  `v1.4-spec` merged into `dev` as 5620782d (`doc-ids compare`: 0
  collisions; `specs/decisions.md` conflict with D904 resolved by
  keeping both, v1.4's entries before D904).
- Wave branch `v1.4-w1` cut from `dev` 5620782d, worktree
  `/home/bastien/work/db_audit_gm-wt/v1.4-w1`. κ = 2.
- No documentalist preflight (no intent record, plan "Read first").
- Capture W1 (`interfaces.md` §1): dispatched to `spec-writer` on the
  driver's behalf, as v1.3's were.
- G3 (plpgsql_check 2.12.1 vs 2.11.1 pin at chunk 2's start):
  dispatched to `security-advisor`.
- **G3, chunk 2's part: CLEAR** (security-advisor, 2026-12-21). PGDG's
  trixie index carries `postgresql-19-plpgsql-check` 2.12.1-1.pgdg13+1
  (also 2.11.1-1.pgdg13+1, 2.10.16-1.pgdg13+2); no advisory on any
  source (NVD, CPE okbob:plpgsql_check, OSV, GitHub). Per the plan, chunk
  2 pins `2.12.1-1.pgdg13+1` in the Dockerfile; 2.11.1 stays the
  fallback. No other package pulled. G4 confirms it with `dpkg-query`
  on the 19 image and records it in `.tech`. `cve-watch query` can't vet
  PGDG packages (OSV 400): a tool gap, noted. G3's chunk-4 part stays
  open.
- **Capture W1** written: `interfaces.md` §1, c2cd0ec8 (spec-writer),
  with D905 (the option, loader engine table, module_material, the
  marked player page served from render) and D906 (exporter carrier
  `--extend.query-path`, `FUNCTION_STATS` default off; two Grafana
  panels). Plan v2 in the same commit: G3 done (chunk 4 adds no
  dependency), chunk 1 gains `render.py`, chunk 4 its query file and
  docs. **O383** for the owner before wave 3 (function panel copied into
  a module-less game stays empty; recommendation (a)).
