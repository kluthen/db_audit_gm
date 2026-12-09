# Issue: `old-node-no-writes` samples a fixed 15 s and reads "no writes" on a quiet source

**ID:** `ISS-017_20261209_old_node_no_writes_fixed_sample_misses_light_writes`
**Ref:** `ISS-017`
**Date:** 2026-12-09
**Severity:** Low
**Status:** Open
**Component:** `checks/change/old-node-no-writes.sh`
**Affects:** any change scenario whose source writes less often than every 15 s at hand-over (`skerrow-ferries-repatriation`: a booking every few minutes, a recount every five)
**Seen on:** armenelos; v1.3-w3, chunk 10's throwaway setup (`v13test-repat`), read 0 twice at hand-over where the answer key expects 1
**Reported by:** chunk 10's owner (coding-leader), v1.3 wave 3

---

## Summary

The check samples the old node's writes for `OLD_NODE_SAMPLE_SECONDS`
(15 s), which the answer key can't set. At a quiet hand-over the source
still takes writes (6 bookings in 30 minutes) but none fall in the window,
so the check reads "done" before the move. The GM notes of
`skerrow-ferries-repatriation` tell the GM to read it with `apps-on-target`
and the press log.

## Fix direction

Let a check entry's `expect:` (or `env:`) set the sample length, or have the
check read cumulative counters since the hand-over instead of sampling.
