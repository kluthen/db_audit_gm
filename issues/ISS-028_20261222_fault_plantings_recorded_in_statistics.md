# Issue: most faults' planting scripts leave their statements in the statistics in games without a clean restart

**ID:** `ISS-028_20261222_fault_plantings_recorded_in_statistics`
**Ref:** `ISS-028`
**Date:** 2026-12-22
**Severity:** Medium
**Status:** Open
**Component:** `faults/*/inject/*.sh`
**Affects:** 12 planting scripts in 11 faults (incl. `pg-etl-swallowed-exceptions`); real-aged and static games (fake games are safe: `clean-restart` resets the statistics after planting)
**Seen on:** not seen yet (found by reading, during G5's gate fix cf0dc3f3)
**Reported by:** found while coding (senior-executor, v1.4 wave 3 gate fix)

---

## Summary

Planting runs as `postgres` and its statements (an `ALTER FUNCTION ...
RESET search_path`, a grant, a policy drop) stay in `pg_stat_statements`
and, where statements are logged, in the server log. In a fake game the
clean restart later wipes them; in a real-aged or static game they stay,
and a player reading the statistics sees the sabotage itself. Three
plantings (`pg-definer-path-unpinned`, `purpose-herd-use-dropped`,
`security-policy-ownership-end-dropped`) already open an unrecorded
session.

---

## What happens

### Expected

A planting leaves no statement readable by players, whatever the game's
aging mode.

### Observed

By reading: 12 planting scripts don't turn recording off.

### How to reproduce (guessed)

1. Set up a real-aged or static game with, e.g.,
   `pg-etl-swallowed-exceptions` on a server preloading
   `pg_stat_statements`.
2. After the hand-over, read `pg_stat_statements` for `postgres`'s
   statements.

---

## Cause

**Lead** (by reading): `grep -rL pg_stat_statements.track faults/*/inject/*.sh`.

---

## Spec and intent

- Specs and decisions: the GM's stance (no reveals); same gap as ISS-027.
- Intent records: none recorded.
- Verdict: **spec gap**, settled together with ISS-027.

---

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | Low: real-aged games are rare (aging is one-off) |
| Impact | High when met: the planting statement itself |
| Detectability | Low |
| Current mitigation | fake games' clean restart |

---

## Recommended fix

**Short term:** the planting convention (scenario-format skill) says a
planting session starts unrecorded, as the three faults do.

**Medium term:** apply it to the 12 scripts; or a shared planting helper
that opens an unrecorded session.

**Test:** `fault-engines-test.sh` asserts no planting statement in
`pg_stat_statements` after `inject`.

---

## References

- `faults/pg-definer-path-unpinned/inject/10-unpin.sh` (the form)
- ISS-027

---

## Change log

- **2026-12-22**: filed.
- **2026-12-22**: the owner leaves it for a later version (v1.4 wave 3 gate).
