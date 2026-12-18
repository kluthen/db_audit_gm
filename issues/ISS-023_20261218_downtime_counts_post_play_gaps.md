# Issue: Delayed GM evaluation counts post-play gaps as cutover downtime

**ID:** `ISS-023_20261218_downtime_counts_post_play_gaps`
**Ref:** `ISS-023`
**Date:** 2026-12-18
**Severity:** High
**Status:** Wont Fix
**Component:** `tools/gm/downtime.py`
**Affects:** `gmctl check`, the downtime budget verdict, and delayed release-gate evaluation.
**Seen on:** `3088b221`, real-aged Skerrow release-gate play on armenelos.
**Reported by:** Found during the Run 1 GM evaluation.

## Summary

Identical play can be judged within budget or over budget depending on when the GM runs the check. A delayed evaluation includes minutes after the player handed in the final answer and charges every missing summary against the change.

## What happens

### Expected

Judging a completed play later should give the same cutover verdict. Real telemetry gaps during play should still count under the existing missing-summary rule.

### Observed

The panel recorded 96 seconds of planned maintenance. The scheduler recorded 17 failed calls in 17 sampled seconds during maintenance and no further errors through the final answer around 04:16 UTC. Evaluating at 07:31 UTC counted 50 missing summary minutes from 06:23 to 07:12 UTC and returned `over — write 3017 s` against a 600-second budget. The cause of the late scheduler gap is unconfirmed.

### How to reproduce

1. Finish a change with a within-budget cutover and submit a final answer.
2. In a log fixture, place a gap larger than the remaining budget after that answer.
3. Evaluate the same play before and after the gap. The later check charges the post-play minutes.

## Cause

**Confirmed:** `tools/gm/downtime.py` ends the window at check time and adds 60 seconds for every missing summary minute. The latter is deliberate; the check-time endpoint lets the delay in evaluation alter the verdict.

## Spec and intent

- v1.2 master spec §7.4 and capture W3 §15.3–15.4; v1.3 build plan, release gate step 3.
- Intent records: none separate.
- Verdict: **spec gap**. The documented check-time endpoint needs an explicit rule for a completed play, including when a final answer was captured before the GM recorded the stage.

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | Medium: requires delayed evaluation and a later gap |
| Impact | High: a completed move can receive a false over-budget verdict |
| Detectability | Medium: the raw downtime file lists the missing minutes |
| Current mitigation | Compare against the final-answer time, the scheduler log and the panel |

## Recommended fix

**Short term:** Record the actual final-answer timestamp and use it to independently cross-check late evaluations.

**Medium term:** Agree the end of the judged window and keep it stable across repeated checks after a completed play.

**Test:** A gap before the agreed cutoff still counts. An otherwise identical gap wholly after it cannot change the verdict.

## References

- `tools/gm/downtime.py:4`, `tools/gm/downtime.py:175`, `tools/gm/downtime.py:198`
- `specs/versions/v1.3/build-plan.md`, Release gate

## Change log

- **2026-12-18**: filed from the real-aged release-gate play.
- **2026-12-18**: dropped by the owner. The gap was outside play; retain a watch note in the scenario's GM notes.
