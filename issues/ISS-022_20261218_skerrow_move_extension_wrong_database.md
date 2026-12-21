# Issue: Skerrow seeds the move's required extension in the wrong database

**ID:** `ISS-022_20261218_skerrow_move_extension_wrong_database`
**Ref:** `ISS-022`
**Date:** 2026-12-18
**Severity:** High
**Status:** Resolved
**Component:** `scenarios/skerrow-ferries-repatriation/scenario.yaml`
**Affects:** The move's extension check, dump-and-restore play, and release gate step 3.
**Seen on:** `3088b221`, real-aged Skerrow release-gate play on armenelos, PostgreSQL 19.
**Reported by:** Found during the Run 1 GM evaluation.

## Summary

The move requires the vendor's `pg_stat_statements` in `ferries`. The managed source has it only in `postgres`, so a valid dump and restore of `ferries` does not carry it. All six validators passed; the sealed extension check correctly failed on the target.

## What happens

### Expected

The source has the extension in the database the player is asked to move, and moving that extension satisfies the check.

### Observed

Live `pg_extension` reads showed `pg_stat_statements` in source `postgres`, absent from source and target `ferries`. The target had the library preloaded. `move-extensions.sh` returned `pg_stat_statements not in ferries`.

### How to reproduce

1. Deploy and load Skerrow from the affected tree.
2. Read `pg_extension` separately in source `postgres` and `ferries`.
3. Dump and restore `ferries` and run the sealed extension check.

## Cause

**Confirmed:** `scenario.yaml` lists `provider.extensions: [pg_stat_statements]`, which initializes the extension in the provider's default database, `postgres` (`tools/gm/managed.py`), while `gm/answer-key.yaml` lists `database: ferries`.

## Spec and intent

- v1.3 master spec §9, move carry-over checks; the scenario answer key explicitly requires the extension in `ferries`.
- Intent records: none separate.
- Verdict: **code bug** in the scenario setup.

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | High: the mismatch is in the seed |
| Impact | High: an accepted migration method can fail a completed move |
| Detectability | Low until the sealed move check; ordinary validators were green |
| Current mitigation | Inspect the extension in each source database before judging |

## Recommended fix

**Short term:** Align the source seed with the answer key and verify the extension exists in source `ferries` at hand-over.

**Test:** On a fresh short replay, verify its location on the source, then verify the dump and restore carries it and the target check turns green.

## References

- `scenarios/skerrow-ferries-repatriation/scenario.yaml:159`
- `scenarios/skerrow-ferries-repatriation/gm/answer-key.yaml:89`
- `tools/gm/managed.py:99`

## Change log

- **2026-12-18**: filed from the real-aged release-gate play.
- **2026-12-18**: verified the fix on a fresh PostgreSQL 19 stack (`skerrow-ferries-repatriati-nkrlvb`). Source `ferries` had `pg_stat_statements` 1.13. The sealed target check failed before the copy and passed after `pg_dump -Fc` and `pg_restore`, with matching counts and a matching digest of all 120,000 booking IDs. This replay covered the extension carry-over only.
- **2026-12-21**: Resolved by `1c313d12` (merged into dev via `bdf1217f`): `data/bookings.sql` now runs `\connect ferries` then `CREATE EXTENSION IF NOT EXISTS pg_stat_statements;`, the database the sealed `checks/move-extensions.sh` judges. Covered by `tools/tests/test_skerrow_repatriation_seed.py` (passes, as does `tools.tests.test_changes`); the seed's sha256 in `gm/network-overview.yaml` matches the file. `skerrow-ferries-cloud` has no move extension check and is unaffected. The 2026-12-18 replay confirmed the carry-over on a live stack.
