# v1.3 wave log

The execution record of [v1.3's build plan](build-plan.md), kept by the
wave driver (the owner's top-level session).

## Wave 1 started 2026-12-08

- **Authority:** the owner, 2026-12-08: "we have tokens available, you're allowed to run the waves without interruption." Under that delegation, the driver approved the master spec (D856) and the plan (D858, G1). Push, new security acceptances and the release stay with the owner (G5).
- **Branch:** `v1.3-w1`, cut from `dev` e1f73165, the merge of `v1.3-spec`.
- **Chunks:** 1, 2, 5, 7, in that order, κ = 1.
- **Preflight:** none; the repo has no intent record and no data register (plan, "Read first").
- **Capture W1:** `interfaces.md` §1, c6a16ff4, by spec-writer on the driver's behalf, with D859–D861. Plan v2 in the same commit.
- **Carried notes:**
  - chunk 7's managed slot test seeds the switch itself; rerun it at wave 2's gate;
  - chunk 1 updates the tests that compare whole change entries;
  - chunk 5's stack test creates `~/panel/app-passwords/` itself.
