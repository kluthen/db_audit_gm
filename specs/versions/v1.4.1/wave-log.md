# v1.4.1 — Wave log

The driver's execution record for [build-plan.md](build-plan.md).

## Wave 1 (chunks 1, 2, 3, 4) — started 2026-12-23

- **G1 cleared** 2026-12-23: v1.4 released (D945); `v1.4.1-spec` merged
  into `dev` (59ed2913); the architect's re-measure of `map.md` and
  `design.md` (ed65c8d9: every cut holds, cuts 4 and 5 with
  corrections); spec-writer's re-read, plan v2 7a3ee1bb (D948, O402
  raised) and v3 94e15247 (the architect's six corrections). G2 cleared
  2026-12-22 (D937).
- The owner, 2026-12-23: "ok let's go".
- Wave branch `v1.4.1-w1` cut from `dev` 94e15247, worktree
  `/home/bastien/work/db_audit_gm-wt/v1.4.1-w1`. κ = 2.
- No documentalist preflight (no intent record, plan's deltas).
- Capture W1 (`interfaces.md` §1–§3, for chunks 2, 3, 4): dispatched to
  `spec-writer` on the driver's behalf, as v1.3's and v1.4's were.
- Chunk 1 (probes, no capture) dispatched to a `chunk-builder` in
  parallel, branch `v1.4.1-c1-probes`.
- Open for the owner: O402 (G5 without fake aging; blocks only G5).
- **Capture W1** written: `interfaces.md` §1–§3, d5a43af4 (spec-writer),
  D949 (the kit asks the loader for every image; 36 names re-exported),
  D950 (a version's file joined into today's data shape; an unproven
  file is no fault of the brick; an upgrade image's tag names both
  releases), D951 (a game's record holds the exact release; an upgrade
  node names both, `release` and `pair_release`). Plan v4 in the same
  commit: chunks 2, 4, 12, 15 adjusted, nothing moved. No open question.
  **For the owner**: `pair_release` reads the approved spec's release
  key as applying to both versions of an upgrade node; cheap to rename
  until chunk 4 builds it.
- Chunk 2 dispatched (chunk-builder, branch `v1.4.1-c2-test-kit`),
  beside chunk 1 (κ = 2). Chunk 3 next, when a slot frees.
