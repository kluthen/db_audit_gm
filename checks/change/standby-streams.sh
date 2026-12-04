#!/bin/sh
# Change check (v1.2 master spec 7.2; capture W3 §15.2): the standby
# streams from the new primary. Run as root on the change's to.node (the
# default), the new primary. Exit 0 when at least one standby's physical
# walsender is streaming from it, 1 when none is, 2 on an error.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

# A physical walsender is connected to no database; a logical one is. A
# base backup or a WAL archiver's (pg_basebackup, pg_receivewal) is no
# standby.
out=$(pg -d postgres <<'SQL'
SELECT count(*) FILTER (WHERE r.state = 'streaming'),
       count(*),
       coalesce(string_agg(coalesce(nullif(r.application_name, ''), host(r.client_addr), '?')
                           || ' ' || r.state, ', ' ORDER BY r.application_name), '')
  FROM pg_stat_replication r JOIN pg_stat_activity a ON a.pid = r.pid
 WHERE a.datname IS NULL
   AND r.application_name NOT IN ('pg_basebackup', 'pg_receivewal')
SQL
) || { echo "cannot read pg_stat_replication on ${CHANGE_TO_NODE:-this node}."; exit 2; }
streaming=${out%%|*}; rest=${out#*|}; total=${rest%%|*}; list=${rest#*|}
case $streaming$total in
    *[!0-9]*|'') echo "unexpected answer from PostgreSQL: $out"; exit 2 ;;
esac
if [ "$streaming" -gt 0 ]; then
    echo "$streaming standby(s) streaming from ${CHANGE_TO_NODE:-the new primary}: $list."
    exit 0
fi
if [ "$total" -gt 0 ]; then
    echo "no standby streaming from ${CHANGE_TO_NODE:-the new primary}: $list."
else
    echo "no standby connected to ${CHANGE_TO_NODE:-the new primary}."
fi
exit 1
