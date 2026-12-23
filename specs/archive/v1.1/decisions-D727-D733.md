> **Archived 2026-12-23.** v1.1 was released on 2026-12-07 with v1.2 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); entries D727 to D733 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.1/`), still written from `specs/`.

- **D727 (2026-11-28, the owner, "optional, the GM's choice by the
  game's security risk"; form by spec-writer under the owner's
  delegation): the request limits are one game option,** set at `fit`,
  `off` by default: the wrapper's pending limit (16), the provider's
  per-server limit (3), nginx's rate limit and the form's origin check,
  as security-advisor proposed at wave 3's gate. A game choice, not a
  scenario key: the risk is the host's, not the story's. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#87-request-limits-a-game-option)
  8.7, 14 item 13; [access model](versions/v1.1/access-model.md#7-denial-behaviour)
  7; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#13-the-request-limits-option) §13.
- **D728 (2026-12-02, spec-writer under the owner's delegation): chunk
  13 inserted into wave 4, first,** building D727 (13a the GM side, 13b
  the bastion); wave 4 runs 13, 10, 11. 13 shares no file with 10 or 11
  and depends on neither; 10 names the flag from interfaces §13, so no
  chain of three forms. Now in: [build plan](versions/v1.1/build-plan.md#chunk-13--the-request-limits-a-game-option)
  chunk 13, waves.
- **D729 (2026-12-02, spec-writer under the owner's delegation): capture
  W4, the scenario document's Fogbank Cloud section,** in section 3
  after the nodes; the bill priced by `fogbank.py`, never by hand; after
  the expected changes, a capacity instance priced at its first
  expected type (the example's 393 €). Now in: [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#12-the-scenario-documents-fogbank-cloud-section-capture-w4)
  §12; [build plan](versions/v1.1/build-plan.md) chunks 10, 11.
- **D730 (2026-12-02, spec-writer under the owner's delegation, chunk
  11's differences): the example as built stands.** The settlement
  script holds the season's payments to check the night's captures for
  duplicates (a night's are far below 256 MiB); killed at `std.s`,
  completes at `std.m`, so D718 holds. `bookings` about 0.27 GB; `f1`
  gains `runner`, `key`, `aging_minimum: 5h`; `f4` has no `target`, not
  a parameter of its fault. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#12-the-example-scenario)
  12; [build plan](versions/v1.1/build-plan.md) chunk 11.
- **D731 (2026-12-02, spec-writer under the owner's delegation, chunk
  11's differences): `bookings`' `shared_buffers` is `{memory}/8`,** as
  `{memory}/4` computes 512MB at `mem.l`, past the brick's 256MB
  envelope, which the loader refuses; 10.1's example brought inside it.
  A resize's recomputed formula is held to shared memory only, not the
  envelope, as built; whether that should change is O335, after v1.1.
  The bill (types and storage only) is unchanged. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#68-what-a-resize-does)
  6.8, 10.1, 12, 19.
- **D732 (2026-12-02, spec-writer under the owner's delegation, a plan
  gap): the example's measured figures are measured at wave 4's gate,
  before G5,** by a short real run as v0.6's run A (no aging run, under
  30 minutes): `calibrate.py`'s WAL marks and key lines, `settlement`
  resized to `std.m` so its job logs a line, `bookings`' rate scaled to
  the day's mean shape. Without them `fill` and `clean-restart` refuse.
  Now in: [build plan](versions/v1.1/build-plan.md#measurements-and-hand-checks)
  measurements, G5; [v1.1 master spec](versions/v1.1/master-spec.md#12-the-example-scenario) 12.
- **D733 (2026-12-02, spec-writer under the owner's delegation, chunk
  10's template): section 6's judges line names a job's runs as such,
  and the template's Fogbank lines are the snippet's output** (amounts
  `850.00 €`, no gloss in the text). Fixed at wave 4's gate. Now in:
  [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#12-the-scenario-documents-fogbank-cloud-section-capture-w4)
  §12.3, §12.4.
