#!/bin/sh
# Sealed check of pg-logical-slot-retained (v1.3 master spec 10). Run as
# root on the instance's node, self-managed or a managed-db server. Exit 0
# once the slot $FAULT_SLOT_NAME no longer exists, 1 while it does, 2 on
# an error. Reads pg_replication_slots as the GM check role, through
# check-psql, inside the GM's reserve.
set -u
n=$(/usr/local/lib/gm/check-psql -d postgres -Atq -v ON_ERROR_STOP=1 \
    -v slot="$FAULT_SLOT_NAME" <<'SQL'
SELECT count(*) || '|' || coalesce(bool_or(active)::text, '-') || '|' || coalesce(max(wal_status), '-')
  FROM pg_replication_slots WHERE slot_name = :'slot'
SQL
) || { echo "cannot query pg_replication_slots as the GM check role."; exit 2; }
case $n in
    0\|*)
        echo "replication slot $FAULT_SLOT_NAME has been dropped: no WAL is held back for it any more."
        exit 0 ;;
    1\|true\|*)
        echo "replication slot $FAULT_SLOT_NAME still exists, now in use by a consumer: it was not dropped."
        exit 1 ;;
    1\|false\|lost)
        echo "replication slot $FAULT_SLOT_NAME still exists, invalidated past the retention bound: it no longer holds WAL but was never dropped."
        exit 1 ;;
    1\|*)
        echo "replication slot $FAULT_SLOT_NAME still exists with nothing consuming it, holding back WAL."
        exit 1 ;;
esac
echo "unexpected answer from PostgreSQL: $n"
exit 2
