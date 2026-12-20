#!/bin/sh
# Change check (v1.2 master spec 7.2; capture W3 §15.2): the applications
# reach the target. Run as root on the change's to.node (the default).
# Exit 0 when at least one application session is connected to it, 1 when
# none is, 2 on an error. An application session: a client backend over
# the network, not the GM check role's, whose application_name is set and
# is not a client tool's (a scheduler names its node there); a player's
# psql from the bastion does not count.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

out=$(pg -d postgres <<'SQL'
SELECT count(*), coalesce(string_agg(DISTINCT application_name || ' (' || datname || ')', ', '), '')
  FROM pg_stat_activity
 WHERE backend_type = 'client backend' AND client_addr IS NOT NULL
   AND usename IS DISTINCT FROM 'gm_check' AND pid <> pg_backend_pid()
   AND application_name <> ''
   AND application_name NOT IN ('psql', 'pg_dump', 'pg_dumpall', 'pg_restore', 'pg_basebackup',
                                'pgbench', 'pg_upgrade', 'pgAdmin', 'pg_amcheck', 'vacuumdb',
                                'reindexdb', 'pg_isready', 'pg_receivewal', 'pg_recvlogical')
   AND application_name NOT LIKE 'pgAdmin%' AND application_name NOT LIKE 'DBeaver%'
SQL
) || { echo "cannot read pg_stat_activity on ${CHANGE_TO_NODE:-this node}."; exit 2; }
count=${out%%|*}; list=${out#*|}
case $count in
    ''|*[!0-9]*) echo "unexpected answer from PostgreSQL: $out"; exit 2 ;;
esac
if [ "$count" -gt 0 ]; then
    echo "$count application session(s) on ${CHANGE_TO_NODE:-the target}: $list."
    exit 0
fi
echo "no application session on ${CHANGE_TO_NODE:-the target}."
exit 1
