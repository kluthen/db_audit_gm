#!/bin/sh
# Sealed check of mapping-orphan-rows: run as root on the legacy node, db,
# reading the target, db-new (this scenario's), over the game network as
# gm_check. Exit 0 when society.payments holds rows and its foreign key to
# society.tenancies is there and validated, 1 when no payment is loaded or
# the key is dropped or NOT VALID.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
FAULT_TARGET=db-new
out=$("$CHECK_PSQL" --node "$FAULT_TARGET" -d allotments -Atq -v ON_ERROR_STOP=1 2>/dev/null <<'SQL'
SELECT (SELECT count(*) FROM society.payments) || '|'
       || (SELECT count(*) FILTER (WHERE convalidated) || '|' || count(*) FROM pg_constraint
            WHERE conrelid = 'society.payments'::regclass AND contype = 'f'
              AND confrelid = 'society.tenancies'::regclass)
SQL
) || { echo "society.payments on $FAULT_TARGET cannot be read: no payment migrated."; exit 1; }
rows=${out%%|*} rest=${out#*|}
valid=${rest%%|*} keys=${rest#*|}
if [ "$rows" -eq 0 ]; then
    echo "no payment on $FAULT_TARGET yet (foreign key to tenancies: $valid validated of $keys)."; exit 1
fi
if [ "$valid" -eq 0 ]; then
    echo "$rows payment(s) on $FAULT_TARGET, the foreign key to tenancies $([ "$keys" -eq 0 ] && echo dropped || echo 'NOT VALID')."
    exit 1
fi
echo "$rows payment(s) on $FAULT_TARGET, the foreign key to tenancies validated."
exit 0
