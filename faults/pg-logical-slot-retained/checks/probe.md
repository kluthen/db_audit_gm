# Probe — pg-logical-slot-retained

Descriptive only. As `player`, with `psql` as `dba` on a self-managed
node, or from the bastion as `admin` on a managed server (`psql -h
{server} -U admin -d postgres`):

1. `psql -XAt -c "SELECT slot_name, slot_type, database, active FROM
   pg_replication_slots"` prints the slot, `logical`, its database and `f`.
2. `psql -XAt -c "SELECT count(*) FROM pg_stat_replication"` prints `0`
   (or, beside a subscriber of its own, no walsender whose slot is the
   planted one).
3. `psql -XAt -c "SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)
   FROM pg_replication_slots WHERE slot_name = '{slot-name}'"` grows after
   writes.

Expected: all three from the hand-over, with no load (the retained WAL
small but growing).
