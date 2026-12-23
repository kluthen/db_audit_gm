> **Archived 2026-12-23.** v1.1 was released on 2026-12-07 with v1.2 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); entries D760 to D765 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.1/`), still written from `specs/`.

- **D760 (2026-12-02, spec-writer under the owner's delegation, G5's
  third attempt): a new game's `fit` sets the previous game's provider
  files aside,** as a restart does: its provider took the torn-down
  game's "pending reboot" event and never wrote f5's own, its console
  showed the old rows. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging)
  6.9; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) §5.2.
- **D761 (2026-12-02, spec-writer under the owner's delegation, G5's
  third attempt): the capacity fault is fixed by a change to the job as
  well as by a resize,** judged by a completed run since the hand-over
  and the type's change, not raised to the runner's reload; a real DBA
  fixes the script, and the starter pack's put-back reload hid the run.
  Now in: [v1.1 master spec](versions/v1.1/master-spec.md#105-the-five-new-faults) 10.5; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) §10.4.
- **D762 (2026-12-02, spec-writer under the owner's delegation, G5's
  third attempt): the example's key follows what G5 read:** `f3`'s peak
  memory "at most 25% of `mem.l`" (20.0% read; the check's bar is 45%),
  `f1`'s log a start with no end then the scheduler's restart (a killed
  program writes nothing), its settlements read as `admin` through a
  role it administers. Now in: [build plan](versions/v1.1/build-plan.md#after-g5-the-gates-fixes) fix 3.
- **D763 (2026-12-02, spec-writer under the owner's delegation, G5's
  fix 7): the WAL padding's figures stand, no change.** `padded_bytes`
  is read after two `pg_switch_wal()`, so it runs up to two segments
  past the target (24 MB and 25 MB over, both nodes); `pg_wal` keeps
  recycled segments up to `max_wal_size`. v0.6's 98 to 100% was its
  games' reading, not a rule; the `pg-wal` tell reads the state's own
  figure. Now in: [build plan](versions/v1.1/build-plan.md#measurements-and-hand-checks) measurements.
- **D764 (2026-12-02, spec-writer under the owner's delegation, G5's
  third attempt): a finished change refreshes a managed server's
  parameter state in the same round,** not at the next minute's sample
  (`params` read "pending" after a done reboot), and the GM quotes only
  figures read at the evaluation. Now in: [build plan](versions/v1.1/build-plan.md#after-g5-the-gates-fixes) fixes 4, 5.
- **D765 (2026-12-02, spec-writer under the owner's delegation): G5 is
  cleared by its third attempt;** no fourth: the example played and
  evaluated as 14 item 10 asks, the harness's steps recorded; its fixes
  are checked by unit tests, `f1`'s on G5's own log. No change, with why:
  the 415 names the form's type; no shrink or retire request is 10.5's
  design; the `gm` paths are the game's open tooling; the hour buckets,
  the hand run before the hand-over and the busy hours past the session
  are the 25-minute harness tail's; teardown after feedback is already
  unconditional (the GM's brief named the gate). Now in: [build plan](versions/v1.1/build-plan.md#gates) G5.
