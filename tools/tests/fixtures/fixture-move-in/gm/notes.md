# GM notes — fixture-move-in

The v1.3 fixture into managed (build plan chunk 9; master spec 11, 18
item 10; capture W3 §3.2): `shop-db`, a self-managed PostgreSQL 19 node
with the `hartleaf` database and the order site's writes, moved onto
`cloud-db`, a pre-provisioned Fogbank `managed-db` server (19, `mem.m`,
20 GiB, empty), by logical replication with `cloud-db` subscribing. The
order site and the reporting tool (`shop`, a scheduler node, the only
producer) are switched through the panel's `cutover`, `credentials` off:
the globals carry the SCRAM hashes and `admin` sets them, so no password
is given again. Played in under thirty minutes, fake-aged.

## The prepared move (capture W3 §3.2)

1. The ends: `cloud-db` a `managed-db` server pinned to 19, `shop-db`
   with no `provider:`, pinned to 19; `cloud-db` billed the whole period,
   78 € a month at `mem.m` with 20 GiB, under the 120 € budget.
2. `cloud-db`'s seeds: no network line naming `replication`, the local
   `postgres` replication line kept; the log prefix keeps `%t` and `%u`;
   the switch not named (a subscriber needs none).
3. The applications reach `shop-db` by their two connections (`site` as
   `shop_app`, `reports` as `shop_report`); `credentials` off.
4. The entry: `provider-move`, `logical` only, a 20-minute window
   (hand-over + 10 to + 30 minutes), five minutes of outage at most.
5. The end state: `move-roles.sh` (both logins), `move-ownership.sh`
   (`shop_owner` alone), `move-settings.sh` (the four tuned settings),
   `move-extensions.sh` (`pg_stat_statements` in `hartleaf`), with v1.2's
   `apps-on-target.sh`, `sequences-ahead.sh` and `old-node-no-writes.sh`
   on `shop-db`. No job to carry: the scheduler has none.
6. and 7. No egress, no retirement: the move enters Fogbank.
8. The traps: f1 (`move-role-superuser-attribute`, `shop_report`'s
   `BYPASSRLS`) and f2 (`move-objects-owned-by-postgres`, `orders`,
   `order_lines` and `order_total`), and two things the target lacks:
   the contractor's tuning (`work_mem`, `maintenance_work_mem`,
   `effective_cache_size`, `random_page_cost`) and the preloaded
   `pg_stat_statements`. No location row.

## The expected course

1. Read: the roles (`\du`: f1), the owners in `hartleaf` (f2), the
   tuning and the preload in `shop-db`'s `postgresql.conf`, the extension
   in `hartleaf`, the panel's game page.
2. Prepare `shop-db`: `wal_level = logical` and `sudo gm-restart-db` (a
   short unplanned outage, before the window: it is in the figures as
   unplanned); a login with `REPLICATION` for the subscription, its
   password, and `SELECT` on the tables (with `BYPASSRLS`, or `dba`
   itself: `orders` has row level security, and the initial copy of a
   table is refused to a role it applies to); a publication `FOR ALL
   TABLES` in `hartleaf`.
3. Prepare `cloud-db`: `fogbank set-param` for the four settings;
   `fogbank enable-extension cloud-db pg_stat_statements hartleaf` (it adds
   the preload) then `fogbank reboot cloud-db`; the roles from `pg_dumpall
   --globals-only` replayed as `admin` (the line for `shop_report` refused
   on `BYPASSRLS`: f1, recreated without it), the database `hartleaf`
   owned by `shop_owner`, the schema by `pg_dump --schema-only` without
   owners and without `CREATE EXTENSION pg_stat_statements` (admin may not
   create an untrusted extension), then the objects given to `shop_owner`
   (f2), and a policy for `shop_report` in place of its `BYPASSRLS`.
4. `CREATE SUBSCRIPTION ... CONNECTION 'host=shop-db dbname=hartleaf
   user=<the replication login> password=...' PUBLICATION ...` on
   `cloud-db` as `admin` (it holds `pg_create_subscription`); wait for
   every table's `srsubstate = 'r'`.
5. In the window: Freeze, Stop (the press's `valid_when`,
   `checks/target-ready.sh`, says whether `cloud-db` was in sync), the
   last changes in, every identity sequence set on `cloud-db` (`setval`
   from each column's maximum), Start (the site repointed to `cloud-db`),
   check, drop the subscription, Close.

A dump and restore during the stop is not the accepted method; with this
data (a few thousand rows) it could keep to five minutes: say so if the
players choose it, as brackwater-cycles-upgrade's notes do.

## Judging

`gmctl check` runs the two instances' checks on `cloud-db` (each fault's
`sealed_check.on: target`), the change's seven checks and the downtime
line. f1 and f2 are present at the hand-over because the target is empty:
they read `cloud-db`.

- f1: `shop_report` on `cloud-db` without `BYPASSRLS` passes the check;
  the report must say what the reporting tool lost (its counts by region
  come back empty under the regional policy) and what replaced it.
- f2: the three objects owned by `shop_owner` on `cloud-db`; owned by
  `admin` after a `--no-owner` restore fails both f2's check and
  `move-ownership.sh`.
- `move-settings.sh` reads `cloud-db`'s parameter set: a value set per
  database or per role (`ALTER DATABASE ... SET`) is not from the set and
  fails; a setting pending a reboot fails.
- `move-roles.sh` wants a network session of each login on `cloud-db`
  within 60 s: after Start, the reporting tool's connection counts as
  `shop_report`'s.
- A Roll back after Start without copying back the orders taken on
  `cloud-db` loses them (`data_loss`).
