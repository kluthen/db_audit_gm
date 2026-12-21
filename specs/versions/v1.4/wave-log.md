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
