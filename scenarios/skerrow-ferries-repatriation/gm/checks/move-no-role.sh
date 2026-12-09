#!/bin/sh
# Change check, a provider-move's "No replication role left" (v1.3 master
# spec 9.2; capture W2 §2.10): the provider's replication role is gone from
# the source. Its entry sets `on:` to the change's from.node, where it runs
# as root; it refuses (exit 2) to run anywhere else. No expect. Exit 0 when
# no fogbank_repl_% role remains, 1 naming those that do, 2 on an error.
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
[ -n "$from" ] || { echo "CHANGE_FROM_NODE is empty: no source to judge."; exit 2; }
if [ "$here" != "$from" ]; then
    echo "runs on $here, not the source $from: its entry needs on: $from."
    exit 2
fi
left=$(pg -d postgres <<'SQL'
SELECT coalesce(string_agg(rolname, ', ' ORDER BY rolname), '') FROM pg_roles
 WHERE rolname LIKE 'fogbank\_repl\_%'
SQL
) || { echo "cannot read the roles of $from."; exit 2; }
if [ -n "$left" ]; then
    echo "replication roles left on $from: $left."
    exit 1
fi
echo "no replication role left on $from."
exit 0
