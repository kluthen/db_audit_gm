#!/bin/sh
# Change check, a provider-move's "No slot left" (v1.3 master spec 9.2;
# capture W2 §2.10): no slot of the move remains on the source. Its entry
# sets `on:` to the change's from.node, where it runs as root; it refuses
# (exit 2) to run anywhere else.
# CHANGE_CHECK_EXPECT, optional: {except: [<slot>...]}, a fault's planted
# slot the move need not drop. Exit 0 when no slot but the temporary ones
# and `except` remains, 1 naming those that do, 2 on an error.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

from=${CHANGE_FROM_NODE:-} here=$(hostname)
expect=${CHANGE_CHECK_EXPECT:-'{}'}
[ -n "$from" ] || { echo "CHANGE_FROM_NODE is empty: no source to judge."; exit 2; }
if [ "$here" != "$from" ]; then
    echo "runs on $here, not the source $from: its entry needs on: $from."
    exit 2
fi
left=$(pg -d postgres -v expect="$expect" <<'SQL'
SELECT coalesce(string_agg(slot_name || ' (' || slot_type || ')', ', ' ORDER BY slot_name), '')
  FROM pg_replication_slots
 WHERE NOT temporary
   AND slot_name NOT IN (SELECT jsonb_array_elements_text(
           CASE WHEN jsonb_typeof(:'expect'::jsonb -> 'except') = 'array'
                THEN :'expect'::jsonb -> 'except' ELSE '[]' END))
SQL
) || { echo "cannot read the slots of $from."; exit 2; }
if [ -n "$left" ]; then
    echo "slots left on $from: $left."
    exit 1
fi
echo "no slot of the move left on $from."
exit 0
