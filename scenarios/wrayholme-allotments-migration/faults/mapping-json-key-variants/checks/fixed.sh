#!/bin/sh
# Sealed check of mapping-json-key-variants: run as root on the legacy node,
# db, reading the target, db-new (this scenario's), over the game network as
# gm_check. Exit 0 when society.members on db-new holds as many phones as
# the legacy members have under any of the three keys (valid JSON rows), 1
# when it holds fewer (none loaded, or one spelling only), 2 on an error of
# the legacy side.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
FAULT_TARGET=db-new
want=$("$CHECK_PSQL" -d allotments -Atq -v ON_ERROR_STOP=1 <<'SQL'
SELECT count(*) FROM members
 WHERE pg_input_is_valid(extra_info, 'jsonb')
   AND coalesce(extra_info::jsonb ->> 'phone', extra_info::jsonb ->> 'Phone',
                extra_info::jsonb ->> 'phone_number') IS NOT NULL
SQL
) || { echo "cannot read the legacy members on db."; exit 2; }
have=$("$CHECK_PSQL" --node "$FAULT_TARGET" -d allotments -Atq -v ON_ERROR_STOP=1 \
       -c 'SELECT count(*) FROM society.members WHERE phone IS NOT NULL' 2>/dev/null) || {
    echo "society.members on $FAULT_TARGET cannot be read: no member migrated with a phone."; exit 1; }
if [ "$have" -ge "$want" ]; then
    echo "society.members holds $have phone(s), the legacy members $want under phone, Phone or phone_number."
    exit 0
fi
echo "society.members holds $have phone(s) of the legacy members' $want under phone, Phone or phone_number."
exit 1
