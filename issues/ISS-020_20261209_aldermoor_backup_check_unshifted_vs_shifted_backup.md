# Issue: aldermoor's health-node backup checks run in UTC while the base backups they check move with the customer's offset

**ID:** `ISS-020_20261209_aldermoor_backup_check_unshifted_vs_shifted_backup`
**Ref:** `ISS-020`
**Date:** 2026-12-09
**Severity:** Low
**Status:** Open
**Component:** `scenarios/aldermoor-centre` (health node crontab; postgres nodes' base-backup crontabs)
**Affects:** aldermoor-centre games with a negative `customer_utc_offset`
**Seen on:** reading only: v1.3-w3 wave gate, while regenerating the network overview under the narrowed job-label rule (4443f576); not seen in a game
**Reported by:** v1.3 wave 3 gate fix (coding-executor)

---

## Summary

Render moves a scheduler's jobs and a postgres node's crontab from the
customer's local time to UTC (`localimpl.rendered_seed_names`). Other nodes'
crontabs run as written, in UTC. On the health node, the check "is last
night's base backup in Cold Storage?" runs at 06:30 UTC, unmoved. The base
backups it checks run at 03:30–04:00 local time, and those are moved. At
UTC-5 the backups land at 08:30–09:00 UTC, after the check has run, so the
check would report a missing backup every day. That is a false fault the
answer key doesn't list.

## Fix direction

Write the health checks' times in local time and have render move them as
well, or set them late enough to clear any offset the scenario allows.
Check which offsets aldermoor's games actually use before choosing.
