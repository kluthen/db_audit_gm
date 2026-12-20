#!/bin/sh
# Change check (v1.2 master spec 7.2; capture W3 §15.2): the old node takes
# no more writes. Its entry sets `on:` to the change's from.node, where it
# runs as root; it refuses (exit 2) to run anywhere else.
# - Another node: every database's tuple counters (pg_stat_user_tables'
#   inserts, updates and deletes), read twice $OLD_NODE_SAMPLE_SECONDS
#   (default 15 s, more than a server's statistics flush) apart. Exit 0
#   when they did not move, 1 when they did, with the application
#   sessions still connected. A replication into the old node (a rollback
#   path) moves them too: a scenario expecting one uses its own check.
# - The same node, another engine (a pair node upgraded in place, W3 §14):
#   exit 0 when no server of the old major runs (no process whose command
#   line starts with its binary, as the s6 service and pg_upgrade start
#   it), 1 when one does.
# - The same node and engine: nothing to judge, exit 2.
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
[ -n "$from" ] || { echo "CHANGE_FROM_NODE is empty: no old node to judge."; exit 2; }
if [ "$here" != "$from" ]; then
    echo "runs on $here, not the old node $from: its entry needs on: $from."
    exit 2
fi
if [ "$from" = "${CHANGE_TO_NODE:-}" ]; then
    if [ "${CHANGE_FROM_ENGINE:-}" = "${CHANGE_TO_ENGINE:-}" ]; then
        echo "the change keeps node $from and engine ${CHANGE_TO_ENGINE:-?}: no old node to judge."
        exit 2
    fi
    running=0
    for cmdline in /proc/[0-9]*/cmdline; do
        argv0=$(tr '\0' '\n' < "$cmdline" 2>/dev/null | head -n 1) || continue
        [ "$argv0" = "/usr/lib/postgresql/$CHANGE_FROM_ENGINE/bin/postgres" ] && running=$((running + 1))
    done
    if [ "$running" -gt 0 ]; then
        echo "a PostgreSQL $CHANGE_FROM_ENGINE server still runs on $from ($running process(es))."
        exit 1
    fi
    echo "no PostgreSQL $CHANGE_FROM_ENGINE server runs on $from: the old cluster takes no writes."
    exit 0
fi

dbs=$(pg -d postgres -c "SELECT datname FROM pg_database WHERE datallowconn AND NOT datistemplate AND datname <> 'gm_reference' ORDER BY 1") || {
    echo "cannot list the databases of $from."; exit 2; }
nl='
'
counters() {
    sum=0
    IFS=$nl
    for db in $dbs; do
        n=$(pg -d "$db" -c "SELECT coalesce(sum(n_tup_ins + n_tup_upd + n_tup_del), 0) FROM pg_stat_user_tables") || {
            unset IFS; return 1; }
        sum=$((sum + n))
    done
    unset IFS
    echo "$sum"
}
first=$(counters) || { echo "cannot read the tuple counters of $from."; exit 2; }
sleep "${OLD_NODE_SAMPLE_SECONDS:-15}"
second=$(counters) || { echo "cannot read the tuple counters of $from."; exit 2; }
if [ "$second" = "$first" ]; then
    echo "$from took no write in ${OLD_NODE_SAMPLE_SECONDS:-15} s (its tuple counters stayed at $first)."
    exit 0
fi
apps=$(pg -d postgres -c "SELECT coalesce(string_agg(DISTINCT coalesce(nullif(application_name, ''), host(client_addr), 'local') || ' (' || datname || ')', ', '), 'none') FROM pg_stat_activity WHERE backend_type = 'client backend' AND usename IS DISTINCT FROM 'gm_check' AND pid <> pg_backend_pid()") || apps=unknown
echo "$from still takes writes: $((second - first)) row change(s) in ${OLD_NODE_SAMPLE_SECONDS:-15} s; sessions: $apps."
exit 1
