#!/bin/sh
# Change check of kilnworth-playhouse-standby (v1.2 master spec 7.2, 8.1;
# capture W3 §15.2): the standby streams through a slot. Run as root on db,
# the primary (`on: db`). Exit 0 when a standby's physical walsender
# streams through an active physical slot, 1 when no standby streams or the
# one streaming holds no slot, 2 on an error.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

# As standby-streams.sh: a physical walsender is connected to no database,
# and a base backup's is no standby.
out=$(pg -d postgres <<'SQL'
SELECT count(*),
       count(*) FILTER (WHERE s.slot_name IS NOT NULL),
       coalesce(string_agg(s.slot_name, ', ' ORDER BY s.slot_name), '')
  FROM pg_stat_replication r
  JOIN pg_stat_activity a ON a.pid = r.pid
  LEFT JOIN pg_replication_slots s ON s.active_pid = r.pid AND s.slot_type = 'physical'
 WHERE a.datname IS NULL AND r.state = 'streaming'
   AND r.application_name NOT IN ('pg_basebackup', 'pg_receivewal')
SQL
) || { echo "cannot read pg_stat_replication and pg_replication_slots on db."; exit 2; }
streaming=${out%%|*}; rest=${out#*|}; slotted=${rest%%|*}; slots=${rest#*|}
case $streaming$slotted in
    *[!0-9]*|'') echo "unexpected answer from PostgreSQL: $out"; exit 2 ;;
esac
if [ "$slotted" -gt 0 ]; then
    echo "the standby streams through the physical slot $slots on db."
    exit 0
fi
if [ "$streaming" -gt 0 ]; then
    echo "a standby streams from db without a replication slot: db may recycle WAL it still needs."
else
    echo "no standby streams from db, so no slot is in use."
fi
exit 1
