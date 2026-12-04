#!/bin/sh
# Change check of kilnworth-playhouse-standby (v1.2 master spec 7.2, 8.1;
# capture W3 §15.2): db-standby is a copy of db that follows it. Run as root
# on db-standby, the change's to.node (the default). Exit 0 when the node is
# in recovery, a copy of db (the same system identifier), its WAL receiver
# streaming through a slot with a primary_conninfo in its configuration
# (so that it follows db again after a restart), 1 otherwise, 2 on an error.
# The built standby carries db's gm_check, which check-psql uses here
# (capture §18.2) and, with --node db, on db.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql

me=$("$CHECK_PSQL" -d postgres -Atq -v ON_ERROR_STOP=1 <<'SQL' 2>/dev/null
SELECT pg_is_in_recovery(),
       (SELECT system_identifier FROM pg_control_system()),
       coalesce((SELECT status || ',' || coalesce(slot_name, '') FROM pg_stat_wal_receiver), ','),
       current_setting('primary_conninfo') <> ''
SQL
) || { echo "db-standby does not answer: no copy of db runs there."; exit 1; }
primary=$("$CHECK_PSQL" --node db -d postgres -Atq -v ON_ERROR_STOP=1 \
    -c 'SELECT system_identifier FROM pg_control_system()' 2>/dev/null) \
    || { echo "cannot read db's system identifier."; exit 2; }

IFS='|' read -r recovery sysid receiver conninfo <<EOF2
$me
EOF2
status=${receiver%%,*}; slot=${receiver#*,}
case $recovery in
    f) echo "db-standby is no standby: its server is not in recovery."; exit 1 ;;
    t) ;;
    *) echo "unexpected answer from PostgreSQL: $me"; exit 2 ;;
esac
if [ "$sysid" != "$primary" ]; then
    echo "db-standby is in recovery but is no copy of db (system identifier $sysid, db's $primary)."
    exit 1
fi
if [ "$status" != streaming ]; then
    echo "db-standby is a copy of db but does not stream from it (WAL receiver: ${status:-none})."
    exit 1
fi
if [ -z "$slot" ]; then
    echo "db-standby streams from db without a replication slot (primary_slot_name unset)."
    exit 1
fi
if [ "$conninfo" != t ]; then
    echo "db-standby streams, but no primary_conninfo is set in its configuration."
    exit 1
fi
echo "db-standby is a copy of db, streaming through slot $slot."
exit 0
