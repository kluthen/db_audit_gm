> **Archived 2026-12-23.** v1.2 was released on 2026-12-07 with v1.1 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); the register's paragraph on O11 and v1.2's consolidation, its section of closed entries (O326 to O328) and the closed entries O354 and O373, each under its section's heading, which stays live with its open entries, verbatim. Every question still open stays in the live register. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`.

O11 (which engine versions first; how upgrade scenarios fit the budget)
was resolved on 2026-11-24 by D645 and D650, on branch `v1.2-spec`:
PostgreSQL 13 first, in v1.2, its footprint in the
[v1.2 master spec](versions/v1.2/master-spec.md) 5.5. D630 was reserved
on that branch and never used. O326–O328, raised when v1.2 was
consolidated, were closed the same day by D671–D673. MySQL is later,
version not set. v1.2's build plan comes after v1.0's release, and
v1.1 builds first. Provider moves are to be discussed at v1.3 (D677).
They stay below as closed entries until v1.2 is archived.

## v1.1: the build

- **O354** (**closed**, D773; after v1.1, raised 2026-12-02 from G5,
  D753; the proposed default taken, built in v1.2's chunk 3) — The
  scheduler's side of D753. Its `scripts.call` catches the fill's own
  `FillError` as the script's failure and logs it; v1.1 fails the fill
  GM-side from that log line, so the brick keeps 0.4.0. Default
  (proposed): at `scheduler`'s next version the fill re-raises its own
  refusal, so the line is never written. That version is v1.2's 0.5.0
  (chunk 3; its gate G6, for the owner). Refs:
  [v1.2 build plan](versions/v1.2/build-plan.md#gates) G6;
  [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging) 6.9.

## v1.1 + v1.2: the joint release test's findings

- **O373** (**closed**, D839: option (a), the window from the planned
  hand-over, else the first; raised 2026-12-06 from game B) — A
  change's window counts from the actual first hand-over (D778,
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#153-the-downtime-measure)
  §15.3, §15.4), as the panel does, but brackwater's player texts give
  it as clock times. Game B was handed over 1 min 47 s late, so an
  outage the players kept to the story's 14:30 read `in_window: false`
  (the GM did not penalise). Only `brackwater-cycles-upgrade` gives
  clock times. Options: (a) count the window from the planned
  hand-over (recommended by the release test); (b) no clock times in
  player texts; (c) a tolerance. Refs: wave log, "Release test step 4:
  game B played".

## v1.2: closed, kept until v1.2 is archived

Raised when v1.2 was consolidated (D656) and closed the same day; kept
here as closed entries, as v0.7 kept O299, until v1.2's archive.

- **O326** (closed by D671; placed by D677) — Provider moves in v1.2?
  Out until the fictional cloud exists. That condition is met by v1.1,
  Fogbank Cloud (branch `v1.1-fogbank-spec`), and the owner placed
  provider moves for discussion at v1.3. Refs:
  [versions/v1.2/README.md](versions/v1.2/README.md#questions-raised-and-closed-in-v12).
- **O327** (closed by D672) — MySQL in v1.2? A later version, not set;
  its migration-tool prototype may run earlier as research.
- **O328** (closed by D673) — When does v1.2's build start? After the
  master spec's approval and v1.0's release. v1.0 is released, and v1.1
  builds first. The plan waits for the owner's word on timing.
