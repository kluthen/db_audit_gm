#!/bin/sh
# Sealed check of upgrade-table-without-key: run as root on the source
# node. Exit 0 when FAULT_TABLE in FAULT_DATABASE has a replica identity
# logical replication can use (a primary key under the default, an index
# named as replica identity, or FULL), 1 when it has none, 2 on an error.
set -u
out=$(/usr/local/lib/gm/check-psql -d "$FAULT_DATABASE" -Atq -v ON_ERROR_STOP=1 <<SQL
SELECT c.relreplident::text || '|' || EXISTS (SELECT 1 FROM pg_index i WHERE i.indrelid = c.oid AND i.indisprimary)
  FROM pg_class c WHERE c.oid = to_regclass('public.$FAULT_TABLE')
SQL
) || { echo "cannot read table $FAULT_TABLE in $FAULT_DATABASE."; exit 2; }
case $out in
    '') echo "table $FAULT_TABLE is gone from $FAULT_DATABASE."; exit 1 ;;
    f\|*) echo "$FAULT_TABLE has REPLICA IDENTITY FULL."; exit 0 ;;
    i\|*) echo "$FAULT_TABLE has a replica identity index."; exit 0 ;;
    d\|true) echo "$FAULT_TABLE has a primary key, its replica identity."; exit 0 ;;
    *) echo "$FAULT_TABLE has no replica identity logical replication can use ($out)."; exit 1 ;;
esac
