# Issue: with a test tail under 17 minutes, a fake game's early check falls after the hand-over and stays "due"

**ID:** `ISS-024_20261222_early_check_after_handover_short_test_tail`
**Ref:** `ISS-024`
**Date:** 2026-12-22
**Severity:** Medium
**Status:** Open
**Component:** `tools/gm/aging.py`
**Affects:** `fake_early_check_due`, the early check's host timer, `gmctl status`, every test run with `--test-tail-floor` under 17m (G5's play, `smoke-fake-aging.sh` with a short floor)
**Seen on:** armenelos; v1.4-w3 at 50d71c37; v1.4 G5 play of `fixture-plpgsql`, `--test-tail-floor 15m`
**Reported by:** found at v1.4 wave 3's G5 (the GM agent's report, relayed)

---

## Summary

A fake game's early check is due at the restart plus the history import's
12 minutes plus a 5-minute floor. With the hidden test option
`--test-tail-floor 15m`, the hand-over comes at the restart plus 15
minutes, so the early check is due two minutes after the hand-over. It is
then refused ("already handed over"), its systemd unit fails, and
`gmctl status` keeps showing it as "due". The game itself is fine (the
hand-over check passed), but the early check, a setup safeguard, never
runs, and the status misleads the GM.

---

## What happens

### Expected

The early check runs before the hand-over (it exists to catch a broken
setup early), or, when it can't fit, it is skipped and recorded as such;
`gmctl status` never shows a check as due that will never run.

### Observed

G5: restart 09:45Z, early check due 10:02:14Z, hand-over 10:00Z. The
check was refused as already handed over, its unit failed, and `gmctl
status` showed it "due" afterwards.

### How to reproduce

1. Set up a fake-aged game with `--test-tail-floor 15m` (e.g.
   `fixture-plpgsql`, as G5 did).
2. Let it hand over.
3. Read `gmctl status` and the early check's unit (`systemctl --user
   status` on its timer's service) after its due time.

---

## Cause

**Confirmed** (by reading): `tools/gm/aging.py:325`
`fake_early_check_due` returns `restart_at + HISTORY_AFTER (12 min) +
EARLY_FLOOR (5 min)` for any tail under `SHORT_TAIL` (2 h), with no cap at
the hand-over. A tail of at least 17 minutes is needed for the check to
come before the hand-over. Real games' tails are at least an hour, so only
the test option reaches it. Where the status's "due" comes from after a
refusal: a **Lead**, the timer record (`aging.py:452`) is not updated on
refusal.

---

## Spec and intent

- Specs and decisions: v1.4 build plan's G5 and chunk 8's record (the
  15m floor is the test harness's); the early check's timing is W2 item
  12 of the fake-aging capture (as `aging.py` cites it).
- Intent records: none recorded.
- Verdict: **code bug** in the test path (the status line), and a small
  spec gap: what a too-short test tail does to the early check is not
  written.

---

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | High in gate plays with the 15m floor; never in real games (tail ≥ 1 h) |
| Impact | Low: the hand-over check still runs; the early safeguard is lost and the status misleads |
| Detectability | Medium: a failed unit and a stale "due" line |
| Current mitigation | none; G5's GM noticed it |

---

## Recommended fix

**Short term:** gate plays use `--test-tail-floor 20m` (or the harness
refuses a floor under 17 minutes).

**Medium term:** cap the fake early check's due time at the hand-over
minus a margin, or skip it and record "skipped: tail too short" when it
can't fit; clear the status line on a refusal.

**Test:** a `test_aging` case for `fake_early_check_due` with a 15-minute
tail, asserting it falls before the hand-over or is marked skipped.

---

## Extra data

G5 record (driver's scratch, not kept): restart 09:45Z, hand-over check
10:00:14Z, early check due 10:02:14Z.

---

## References

- `tools/gm/aging.py:91`, `:99`, `:103`, `:325`
- `tools/gm/__init__.py:382` (`--test-tail-floor`)
- `tools/tests/smoke-fake-aging.sh`
- `specs/versions/v1.4/wave-log.md` (Wave 3, G5 play)

---

## Change log

- **2026-12-22**: filed.
- **2026-12-22**: the owner defers it to the next version (v1.4 wave 3 report).
