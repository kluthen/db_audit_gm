#!/bin/sh
# Change check (v1.2 master spec 7.2; capture W3 §15.2): the target runs
# the target engine. Run as root on the change's to.node (the default).
# Exit 0 when the server's major is $CHANGE_TO_ENGINE, 1 when it is
# another, 2 on an error. On a pair node the server answering is the
# active major, whichever cluster that is (W3 §14.3).
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

[ -n "${CHANGE_TO_ENGINE:-}" ] || { echo "CHANGE_TO_ENGINE is empty: no target engine to judge."; exit 2; }
n=$(pg -d postgres -c 'SHOW server_version_num') || {
    echo "cannot read the server's version on ${CHANGE_TO_NODE:-this node}."; exit 2; }
case $n in
    ''|*[!0-9]*) echo "unexpected answer from PostgreSQL: $n"; exit 2 ;;
esac
if [ "$n" -ge 100000 ]; then major=$((n / 10000)); else major="$((n / 10000)).$((n / 100 % 100))"; fi
if [ "$major" = "$CHANGE_TO_ENGINE" ]; then
    echo "${CHANGE_TO_NODE:-the node} runs PostgreSQL $major (server_version_num $n), the target engine."
    exit 0
fi
echo "${CHANGE_TO_NODE:-the node} runs PostgreSQL $major (server_version_num $n), not the target engine $CHANGE_TO_ENGINE."
exit 1
