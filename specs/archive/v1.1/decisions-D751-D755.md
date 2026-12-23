> **Archived 2026-12-23.** v1.1 was released on 2026-12-07 with v1.2 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); entries D751 to D755 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.1/`), still written from `specs/`.

- **D751 (2026-12-02, spec-writer under the owner's delegation, G5's
  second attempt): a server's storage use is its volume's own bytes,**
  `du -skx` on the volume's mount path in the container, never `df`,
  which reads the host's filesystem behind a local volume (80.2 GiB
  shown for `bookings`). Chunk 5's sampler, fixed at the gate. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#64-storage) 6.4, 6.10;
  [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) §4.5.
- **D752 (2026-12-02, spec-writer under the owner's delegation, G5's
  second attempt): `f1` stays in the short play** through `render`'s
  harness flag `--test-hand-run`: planted and checked, its `tail_covers`
  no longer sizing the tail, its job run once by hand in the tail.
  Leaving it out would leave G5 nothing on the fault. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md) 19;
  [build plan](versions/v1.1/build-plan.md#before-g5s-third-attempt-the-gates-fixes) gate fixes.
- **D753 (2026-12-02, spec-writer under the owner's delegation, G5's
  second attempt): a fill's own refusal inside a script fails the
  fill,** never a line in a log players read: an in-world wording would
  hide a night the fill never made. Amends v0.6 master spec 9.4 step 5;
  built GM-side now, the scheduler side at its next version (O354). Now
  in: [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging) 6.9.
- **D754 (2026-12-02, spec-writer under the owner's delegation, found
  settling D753): the capacity fault's job is left out of the fill,** as
  the fill's raised limits would let it complete and write the night
  `f1` says is missing; `settle.py`'s positional-parameter error had
  hidden it. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging)
  6.9, 10.5.
- **D755 (2026-12-02, spec-writer under the owner's delegation, G5's
  second attempt): `f3`'s and `f4`'s `shows` become bounds now,** peak
  memory under 20% of `mem.l` and under 1 GB used: a short tail reads a
  cold cache, and D751's reading adds WAL and logs. `f3` reads
  oversized either way (the check's bar is 90% of `mem.m`). Now in:
  [build plan](versions/v1.1/build-plan.md#before-g5s-third-attempt-the-gates-fixes) gate fixes.
