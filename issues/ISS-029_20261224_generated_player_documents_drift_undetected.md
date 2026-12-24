# Issue: generated player documents drift from their inputs and no check sees it

**ID:** `ISS-029_20261224_generated_player_documents_drift_undetected`
**Ref:** `ISS-029`
**Date:** 2026-12-24
**Severity:** Medium
**Status:** Open
**Component:** `tools/gm/model.py` (the scenario check: overview and document digests)
**Affects:** `scenarios/*/README.md`, `scenarios/*/gm/network-overview.yaml`, `scenarios/*/player/network-overview.md`, the fixtures' copies; skills `scenario-document`, `network-overview`; `scenarios/skerrow-ferries-repatriation`
**Seen on:** `dev` during v1.4.1 wave 2's gate (2026-12-24, branch `v1.4.1-w2`); armenelos
**Reported by:** found while coding (the wave 2 gate's render-and-compare sweep)

---

## Summary

The scenario documents and the network overviews are generated from the
authoritative files, never edited by hand. When a brick's version or
engine changes, a chunk recomputes their `generated_from` digests, and the
loader is satisfied; but nothing checks that the generated text itself
still says what the generator would say now. Version lines therefore went
stale for weeks in a player handout without any test failing.

---

## What happens

### Expected

A scenario document's node rows and an overview's Applications and System
lines read what their skills generate from the current inputs; a stale one
is refused like a stale digest.

### Observed

At v1.4.1 wave 2's gate a sweep found, all passing every test:
- eleven documents whose exporter rows lacked `, engine 0.21` (chunk 6's
  raise to 0.4.0);
- four overviews naming `postgres_exporter 0.21.1` where the skill gives
  the engine `0.21`;
- `aldermoor-centre`'s overview and two clinic fixtures saying scheduler
  `0.5.0` since the scheduler's 0.6.0 bump (v1.3), player-facing;
- `wrayholme-allotments-migration`'s node lines carrying an engine the
  template's node line lacks.

All were fixed before the merge (c54f9e39, d207cdbc, 64fd5f0d, fa406006,
d4ed5c37). Two lines of `skerrow-ferries-repatriation`'s overview were
left as they are: `booking-app` reads "the vendor's booking
application" (the skill would give `the scheduler (gm-scheduler) 0.6.0`,
showing players the game's own tool), and `bookings`' System line reads
"Fogbank's (a managed database: no shell)" (the skill would give
`Debian GNU/Linux 13`, from the brick's `base:`). Both look deliberate,
but the skill states no rule for them, so a regeneration would overwrite
them.

### How to reproduce

1. Raise a brick's version in `brick.yaml` and recompute the scenarios'
   `generated_from` digests, without regenerating the texts.
2. Run the unit suite and `gmctl check` on the scenarios.
3. Everything passes; the documents still name the old version.

---

## Cause

**Confirmed**: the loader checks the overview's digests, coverage, header
and **Your access**, not its Applications or System lines; nothing
compares a README's node rows with the inputs (`test_planted` only
compares a copied README with its source). Recomputing the digests clears
the staleness without the text being regenerated.

### Where this pattern exists today

Every generated handout under `scenarios/` and `tools/tests/fixtures/`
(the data registers' texts not checked in this sweep).

---

## Spec and intent

- Specs and decisions: v1.2 master spec 5.6 and v1.4.1 master spec
  "Words" (an overview shows the engine); the `network-overview` and
  `scenario-document` skills (generated, never edited by hand).
- Intent records: none recorded.
- Verdict: **code bug** for the missing check; **spec gap** for
  `skerrow-ferries-repatriation`'s two lines (the skill needs a rule for a
  vendor application played by the scheduler and for a managed database's
  System line; spec-writer settles it before a fix).

---

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | High: every version raise meets it |
| Impact | Medium: players read wrong versions in their handout; a GM may be misled |
| Detectability | Low: no test fails |
| Current mitigation | a render-and-compare sweep at wave gates (done once, v1.4.1 wave 2) |

---

## Recommended fix

**Short term:** a wave gate that raises a brick runs a render-and-compare
sweep of every document and overview.

**Medium term:** a unit test that renders each scenario's node rows and
overview version lines from the inputs and compares them with the files;
the two `skerrow` lines given a rule in the skill first.

**Long term:** the digest records the rendered text, so a digest
recomputed without regeneration fails.

**Test:** the unit test above, over `scenarios/*` and
`tools/tests/fixtures/*`.

---

## Extra data

Sweep at wave 2's gate: 50 documents, 271 node rows; after the fixes 0
differences, 49 scenarios load and 17 refused (unchanged from `dev`
052c5d01).

---

## References

- `tools/gm/model.py` (overview and document checks)
- `.claude/skills/network-overview/SKILL.md`, `.claude/skills/scenario-document/template.md`
- `specs/versions/v1.4.1/wave-log.md`, "Wave 2 gate"

---

## Change log

- **2026-12-24**: filed.
