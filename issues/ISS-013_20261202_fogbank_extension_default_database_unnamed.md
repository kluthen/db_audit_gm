# Issue: Fogbank's extension list says "the default database" without naming it

**ID:** `ISS-013_20261202_fogbank_extension_default_database_unnamed`
**Ref:** `ISS-013`
**Date:** 2026-12-02
**Severity:** Low
**Status:** Open
**Component:** `bricks/bastion/rootfs/usr/local/bin/fogbank`
**Affects:** `bricks/bastion/rootfs/usr/local/lib/gm/render-console` (the server page's extensions, the enable-extension form's placeholder); `tools/gm/provider.py` and `tools/gm/managed.py` (the state's `managed.extensions`); fault `managed-pending-reboot`
**Seen on:** v1.1 wave 4, G5's third attempt (`skerrow-ferries-cloud`, armenelos, 2026-12-02), `bastion` 0.9.0
**Reported by:** the player agent at G5 step B, in its notes on the game

---

## Summary

`fogbank show <server>` and the console's server page list an extension
enabled without a database as `(the default database)`, and the
enable-extension form's placeholder says the same. Neither names it
(`postgres`, the server's maintenance database). A player has to find it
with `\dx` in each database. In the example this is `f5`'s clue: the
extension sits in `postgres`, not in `ferries`.

---

## What happens

### Expected

A player reads which database an extension is in, as a cloud console
names it (master spec 7.5: enable extension `<name>` [`<database>`]).

### Observed

"`show` names 'the default database' without naming it" (the player's
note). The player found `postgres` with `\dx`.

### How to reproduce

1. Deploy `skerrow-ferries-cloud` (f5 planted: `pg_stat_statements`
   enabled with no database).
2. As `player`, `fogbank show bookings`, the Extensions table.
3. Read the DATABASE column: `(the default database)`.

---

## Cause

**Confirmed**: the state's extension entry has no `database` when none
was given, and the CLI and the console print a fixed phrase for it.

```
fogbank:246   [$_->{name}, $_->{database} // '(the default database)']
render-console:342   defined $_->{database} ? ... : 'the default database'
```

### Where this pattern exists today

The enable-extension form's placeholder (`render-console:416`).

---

## Spec and intent

- Specs and decisions: v1.1 master spec 7.5, 8.2, 8.4.
- Intent records: none recorded.
- Verdict: **spec gap** (7.5 does not say what is shown when no database
  is given). Not a v1.1 blocker (spec D765's triage: after v1.1).

---

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | High: every game with `managed-pending-reboot` planted this way |
| Impact | Low: a clue is vaguer than a cloud would make it; `\dx` finds it |
| Detectability | High: on screen |
| Current mitigation | `\dx` in each database |

---

## Recommended fix

**Short term:** none needed for v1.1.

**Medium term:** the provider records the database it created the
extension in (the server's default, `postgres`) in the state, and the
CLI and console print it, e.g. `postgres (the default)`.

**Long term:** as medium term.

**Test:** the bastion's stack test reading `fogbank show` for an
extension enabled with no database.

---

## Extra data

G5 step B, wave log `specs/versions/v1.1/wave-log.md`, "G5 step B".

---

## References

- `bricks/bastion/rootfs/usr/local/bin/fogbank` line 246
- `bricks/bastion/rootfs/usr/local/lib/gm/render-console` lines 342, 416
- v1.1 master spec 7.5; spec D765

---

## Change log

- **2026-12-02**: filed from G5's third attempt.
