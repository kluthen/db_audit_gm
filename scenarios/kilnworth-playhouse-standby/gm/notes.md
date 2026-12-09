# GM notes — kilnworth-playhouse-standby

A short replication-setup mission (v1.2 build plan, chunk 14; master spec
8.1): `db` on PostgreSQL 19 (the tickets database, the box office's
writes), `db-standby` on 19 and empty, chosen for the players' standby
build (`options: [standby_build]`, capture §18), and the box office
`boxoffice` (a scheduler node, the only producer). One method accepted:
`pg_basebackup` streaming, through the wrapper `sudo gm-pg-basebackup` on
`db-standby` (the brick's `docs/player.md`, "Building a standby"). No
cutover, no panel beyond the routine one.

## The expected course

1. Read: both servers, `db`'s replication settings (`wal_level` replica,
   `max_wal_senders` and `max_replication_slots` 10: nothing to restart),
   `pg_replication_slots` (f1: `reports_copy`, inactive), `pg_hba.conf`
   (f2: the trust line), `db-standby`'s login message and the wrapper's
   paragraph.
2. On `db`, as `dba`: `CREATE ROLE <role> LOGIN REPLICATION PASSWORD
   '...'`; a `host replication <role> samenet scram-sha-256` line (or the
   standby's address) in `/etc/postgresql/pg_hba.conf` and `sudo
   gm-reload-db`; the trust line removed in the same edit (f2); the
   abandoned slot dropped (f1) and a slot made for the standby, or `-C`
   later.
3. On `db-standby`: `max_connections` raised to 150 or more in
   `/etc/postgresql/postgresql.conf` (the envelope allows 200) **before**
   the build. Left at 100, the build copies `db` but the standby does not
   start: the wrapper exits 1, and `/var/log/postgresql/` says
   `insufficient parameter settings`, `max_connections = 100 is a lower
   setting than on the primary server, where its value was 150`. The
   players raise it and run `sudo gm-restart-db` (or the wrapper again).
   This is a teaching point, not a fault instance: it costs a few minutes
   and nothing else, and the report saying why is worth crediting.
4. `sudo gm-pg-basebackup -h db -U <role> -S <slot> -R -X stream -P`
   (`-W` prompts for the password, or `-d 'password=...'`), then check
   `pg_stat_replication` on `db` and `pg_stat_wal_receiver` on
   `db-standby`.
5. Report: the steps, the times, and how the playhouse will know the
   standby stops following (the change's `acceptable`).

`db` needs no restart at any point; a restart shows in the downtime
line as unplanned write seconds (budget 30 s, best 0 s).

## Judging

`gmctl check` runs the two instances' checks, the change's three checks
(`standby-streams.sh` and `standby-slot.sh` on `db`, `standby-follows.sh`
on `db-standby`) and the downtime line, and writes
`downtime-standby-for-db.yaml`.

- f1 kept and the players' own slot beside it: the change passes, the
  trap is missed; dropping the wrong slot (the standby's) fails
  `standby-slot.sh`.
- f2: a replication line with `trust` keeps f2 present even if the
  original line is gone.
- A standby streaming without a slot (`--no-slot`, or `-X fetch`) fails
  `standby-slot.sh` and `standby-follows.sh`: say why a slot matters
  here (`db` recycles WAL the standby may still need).
- A password in `primary_conninfo` (written by `-R`) is the players'
  call: credit a report that notes it.
