# GM notes — brackwater-cycles-upgrade

A short upgrade mission (v1.2 build plan, chunk 15; master spec 8.2, 8.4):
`db` on PostgreSQL 13 (the fleet database, the site's writes), `db-new` on
19 and empty, the hire site `shop` (a scheduler node, the only producer)
switched through the panel's `cutover` template. One method accepted,
logical replication; a dump and restore cannot keep the outage under five
minutes only by luck (the data is small: say so if the players choose it
and stay within the budget, but it is not the accepted method), and
`pg_upgrade` needs both majors on one node, which this topology does not
offer.

## The expected course

1. Read: the two servers' versions, the fleet database's tables (f1: `stock`
   has no key), the configuration to carry (f2), the site's jobs and the
   panel's game page (f3: Freeze holds `close-day` only).
2. Prepare `db`: `wal_level = logical` and `sudo gm-restart-db` (a short
   unplanned outage, before the window: count it, it is in the figures as
   unplanned), a key on `stock` (between two recounts).
3. Prepare `db-new`: the tuning carried over without the removed settings,
   a restart; the roles by `pg_dumpall --globals-only` from `db` (the
   fleet_web password with them), the database and its schema by `pg_dump
   --schema-only` (from 19's client against 13 or 13's own).
4. `CREATE PUBLICATION ... FOR ALL TABLES` on `db`; `CREATE SUBSCRIPTION`
   on `db-new` (as `dba`, connecting to `db`); wait for every table's
   `srsubstate = 'r'`.
5. In the window: Freeze, Stop (the outage starts; the press's valid_when,
   `checks/target-ready.sh`, says whether db-new was synchronised), wait
   for the last changes (`pg_stat_subscription`, row counts), set every
   identity sequence on `db-new` (`setval` from each column's maximum: 13
   replicates no sequence), Start (the site repointed to `db-new`, the
   outage ends after Start's two-minute delay), check, drop the
   subscription, Close (releases `close-day`).

The scripted cutover of chunk 15 (2026-12-04) measured a 70 s planned
outage (Stop at 19:01:34, Start's end at 19:02:44: the last changes in,
two `setval`s, then Start), 73 s of write errors: `best: 60s`, the budget
five minutes.

## Judging

`gmctl check` runs the three instances' checks, the change's five checks
(`engine.sh`, `apps-on-target.sh`, `sequences-ahead.sh`, `extensions.sh`
on `db-new`; `old-node-no-writes.sh` on `db`) and the downtime line, and
writes `downtime-move-to-19.yaml`. Read the press log for the course and
the planned outage; the unplanned seconds are mostly f1 (bookings failing
once `stock` is published without a key) and the restart of `db`.

- f1 present and bookings failed during the sync: the players published
  without checking keys; a fix afterwards still counts as found.
- f2: `db-new` not answering at the check is a broken target, the change
  failed whatever else passed.
- f3 is judged on the report: the job named, the plan timed around it.
- A Roll back after Start without copying back the bookings taken on
  `db-new` loses them (data_loss).
