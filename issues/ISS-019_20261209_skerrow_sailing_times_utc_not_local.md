# Issue: the skerrow scenarios' sailing times are built in UTC, not in the customer's time zone

**ID:** `ISS-019_20261209_skerrow_sailing_times_utc_not_local`
**Ref:** `ISS-019`
**Date:** 2026-12-09
**Severity:** Low
**Status:** Open
**Component:** `scenarios/skerrow-ferries-repatriation/data/bookings.sql`
**Affects:** `scenarios/skerrow-ferries-cloud/data/bookings.sql` (the same `INSERT INTO sailings`); both scenarios' `nodes/booking-app/queries.yaml` (`sailings.search`, `sailings.manifest`: day boundaries from `date_trunc('day', now())` in a UTC session)
**Seen on:** armenelos; v1.3-w3 G4 play 2 (`v13test-repat-twlm64`, at 64b0d4c5): sailings read 9 h off in the company's local time
**Reported by:** the GM of G4 play 2, v1.3 wave 3 gate

---

## Summary

Both data files place the eleven daily sailings at 06:30 to 19:00 **UTC**
(`date_trunc('day', :'load_epoch'::timestamptz - interval '300 days') +
interval '6 hours 30 minutes' + ...`), ignoring the psql variables
`customer_timezone` and `customer_utc_offset` that `load-data` passes. In a
game whose render shift is 9 h, the first sailing reads 15:30 local and the
evening ones leave after midnight, while the story and the booking app's
schedule are in local time.

## Fix direction

Change the data file and the booking app's queries together:

- `bookings.sql`: build each sailing on the company's local day and hours,
  as the tarnbeck and shop loads do (`domains/shop/data/load.sql`,
  `scenarios/tarnbeck-outdoor-campaign/data/db.sql`: `\if
  :{?customer_timezone}` guard, then the local day computed `AT TIME ZONE
  :'customer_timezone'` and turned back into a `timestamptz`).
- `queries.yaml`: the day boundaries of `sailings.search` and
  `sailings.manifest` taken on the local day (for instance
  `date_trunc('day', now() AT TIME ZONE '<zone>') AT TIME ZONE '<zone>'`,
  the zone filled at render as `{{customer_timezone}}` is in a scheduler's
  seed files), else the manifest and the search pick the wrong UTC day.
- Test on a live stack: the manifest at 05:30 local lists that local day's
  eleven sailings.

A first attempt changed `bookings.sql` alone (bda5f7a0) and was reverted
(472074ef) at the v1.3 wave 3 gate: the queries' UTC day boundaries then
split each local day, and there was no live stack to test a joint fix on.
