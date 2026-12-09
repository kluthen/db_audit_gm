# Issue: `old-node-no-writes` samples a fixed 15 s and reads "no writes" on a quiet source

**ID:** `ISS-017_20261209_old_node_no_writes_fixed_sample_misses_light_writes`
**Ref:** `ISS-017`
**Date:** 2026-12-09
**Severity:** Low
**Status:** Open
**Component:** `checks/change/old-node-no-writes.sh`
**Affects:** any change scenario whose source writes less often than every 15 s at hand-over (`skerrow-ferries-repatriation`: a booking every few minutes, a recount every five)
**Seen on:** armenelos; v1.3-w3, chunk 10's throwaway setup (`v13test-repat`), read 0 twice at hand-over where the answer key expects 1; v1.3-w3 G4 play 2 (`v13test-repat-twlm64`, at 64b0d4c5), passed after a logical move with reverse replication kept on the old node
**Reported by:** chunk 10's owner (coding-leader), v1.3 wave 3

---

## Summary

The check samples the old node's writes for `OLD_NODE_SAMPLE_SECONDS`
(15 s), which the answer key can't set. At a quiet hand-over the source
still takes writes (6 bookings in 30 minutes) but none fall in the window,
so the check reads "done" before the move. The GM notes of
`skerrow-ferries-repatriation` tell the GM to read it with `apps-on-target`
and the press log.

At G4 play 2 the players kept reverse replication (`bookings-home` back to
`bookings`) as their way back, so the old node took writes applied by the
subscription worker. The check counts every tuple write, so it cannot tell
those from the application's: it passed only because its 15 s sample was
quiet. With a busier way back it would read "writes" on a finished move;
with a quiet application it reads "no writes" on an unfinished one.

## Fix direction

Let a check entry's `expect:` (or `env:`) set the sample length, or have the
check read cumulative counters since the hand-over instead of sampling.

Count only writes by non-replication backends: for instance, sample
`pg_stat_activity` (or the statement statistics) filtered on the
application's role or `application_name`, or exclude the logical
replication apply worker (`backend_type = 'logical replication worker'`)
and its subscription's changes, so that a kept reverse replication is no
application write.

## Change log

- **2026-12-09**: reverse replication seen counted as writes at G4 play 2; fix direction added.
