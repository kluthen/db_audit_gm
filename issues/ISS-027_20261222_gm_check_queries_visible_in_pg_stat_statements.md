# Issue: the GM's database checks leave their queries in `pg_stat_statements`, pointing players at the faults

**ID:** `ISS-027_20261222_gm_check_queries_visible_in_pg_stat_statements`
**Ref:** `ISS-027`
**Date:** 2026-12-22
**Severity:** High
**Status:** Open
**Component:** `tools/gm/cleanrestart.py`
**Affects:** every fault's sealed check run through `check-psql` as `gm_check` (early check, hand-over check, `gmctl check`); `bricks/postgres` (`check-psql`, its entrypoint); every game whose server preloads `pg_stat_statements`
**Seen on:** v1.4-w3 at 50d71c37; v1.4 G5 play of `fixture-plpgsql` (f1's check `... FROM stg.order_lines WHERE loaded_run IS NULL ...` read in `pg_stat_statements` after the hand-over)
**Reported by:** found while fixing G5's hand-over leak (senior-executor, gate fix cf0dc3f3)

---

## Summary

In a fake game, `clean-restart` resets the statement statistics; the tail,
the early check and the hand-over check come after it. Every database
check runs as `gm_check`, and its queries stay in `pg_stat_statements`.
A player filtering on `gm_check` sees what each check looked at, which
points at the planted faults. Real-aged and static games show the same
rows. The worst case, a check that ran the attack under the app's role, is
fixed for `pg-definer-path-unpinned` (cf0dc3f3); the general trace is not.

---

## What happens

### Expected

Nothing the GM's checks run before or during play is readable by the
players as a hint. `bricks/postgres/docs/gm.md` ("Players see it") accepts
`gm_check` logins in the server log; nothing accepts its statements in the
statistics.

### Observed

After the hand-over, `pg_stat_statements` holds `gm_check`'s check
queries, dated after the reset.

### How to reproduce

1. Set up any fake-aged game with a database fault whose server preloads
   `pg_stat_statements` (e.g. `fixture-plpgsql`).
2. After the hand-over, as a player:
   `SELECT query FROM pg_stat_statements s JOIN pg_roles r ON r.oid = s.userid WHERE r.rolname = 'gm_check';`

---

## Cause

**Confirmed**: order in `tools/gm/cleanrestart.py` (reset at step 3) and
the checks after it; `check-psql` sessions are recorded like any other.

### Where this pattern exists today

Every fault with a `checks/*.sh` that queries a database. Two plantings
and now `pg-definer-path-unpinned` turn recording off; see ISS-028 for the
plantings.

---

## Spec and intent

- Specs and decisions: v0.3 master spec 8.4–8.5 (the check before the
  snapshot); `bricks/postgres/docs/gm.md` "Players see it"; v1.4
  `interfaces.md` §2.4.
- Intent records: none recorded.
- Verdict: **spec gap**: no line says whether checks may leave statements
  in the statistics; the owner settles it (the GM's stance is no reveals).

---

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | Medium: a DBA reading `pg_stat_statements` early is common; filtering on `gm_check` is a step further |
| Impact | High: a direct pointer at the faults |
| Detectability | Low: only a player notices |
| Current mitigation | none, beyond the definer fault's own fix |

---

## Recommended fix

**Short term (option a, untested):** after each early or hand-over check,
`gmctl` removes only `gm_check`'s rows with
`pg_stat_statements_reset(<gm_check oid>, 0, 0)` in an unrecorded
session; no image rebuild; the global reset time is left alone.

**Medium term (option b):** `ALTER ROLE gm_check SET
pg_stat_statements.track = 'none'` in the `postgres` brick's entrypoint,
and the engine-13 path in `check-psql`; images rebuilt, stack tests rerun.
Don't add `log_statement` to that role setting
(`governance-statement-log-personal`'s check would refuse to judge).

**Architect's note (v1.4 wave 3 review):** choose one central mechanism
and fold D939's per-fault grant (`pg-definer-path-unpinned`) into it; a
fault-by-fault copy of the parameter list does not scale. Option (b)'s
role setting should also cover sessions that then `SET ROLE`
(reasoning, untested).

**Test:** a stack test asserting no `gm_check` row in
`pg_stat_statements` after the hand-over check.

---

## References

- `tools/gm/cleanrestart.py:19`
- `bricks/postgres/docs/gm.md` ("Players see it")
- `faults/pg-definer-path-unpinned/checks/fixed.sh` (cf0dc3f3: the
  per-fault form)
- `specs/versions/v1.4/wave-log.md` (Wave 3, G5 and its gate fixes)

---

## Change log

- **2026-12-22**: filed.
- **2026-12-22**: the owner leaves it for a later version (v1.4 wave 3 gate).
