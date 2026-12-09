#!/bin/sh
# Change check, a provider-move's "Monitoring" out of managed (v1.3 master
# spec 9.2; capture W2 §2.10): a monitoring node watches the target when the
# `keep` constraint names monitoring. Run as root on the change's to.node
# (the default).
# CHANGE_CHECK_EXPECT, optional: {roles: [<role>...]}, the monitoring roles;
# by default the direct members of pg_monitor but gm_check. Exit 0 "not
# required" when CHANGE_KEEP does not name monitoring; else 0 when a network
# session (not the local socket) of one of the roles shows within 60 s
# (MOVE_MONITORING_SECONDS), 1 when none does, 2 on an error.
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
pg() {
    if [ -e "$CHECK_PSQL" ]; then
        "$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 "$@"
    else
        runuser -u postgres -- psql -XAtq -v ON_ERROR_STOP=1 "$@"
    fi
}

node=${CHANGE_TO_NODE:-$(hostname)}
within=${MOVE_MONITORING_SECONDS:-60}
expect=${CHANGE_CHECK_EXPECT:-'{}'}
spec=$(pg -d postgres -v keep="${CHANGE_KEEP:-[]}" -v expect="$expect" <<'SQL'
SELECT CASE WHEN jsonb_typeof(:'keep'::jsonb) <> 'array' THEN 'error'
            WHEN NOT (:'keep'::jsonb) ? 'monitoring' THEN 'no'
            WHEN jsonb_typeof(:'expect'::jsonb -> 'roles') = 'array'
                 AND jsonb_array_length(:'expect'::jsonb -> 'roles') > 0
            THEN 'yes|' || (SELECT string_agg(r, ' ') FROM jsonb_array_elements_text(:'expect'::jsonb -> 'roles') r)
            ELSE 'yes|' || coalesce((SELECT string_agg(m.rolname, ' ' ORDER BY m.rolname)
                                       FROM pg_auth_members a JOIN pg_roles m ON m.oid = a.member
                                      WHERE a.roleid = 'pg_monitor'::regrole AND m.rolname <> 'gm_check'), '')
       END
SQL
) || { echo "cannot read CHANGE_KEEP or the check's expect on $node."; exit 2; }
case $spec in
    no) echo "not required: the keep constraint names no monitoring."; exit 0 ;;
    error) echo "CHANGE_KEEP is not a JSON list."; exit 2 ;;
esac
roles=${spec#yes|}
if [ -z "$roles" ]; then
    echo "no monitoring session on $node within $within s (no role is a member of pg_monitor)."
    exit 1
fi
elapsed=0
while :; do
    seen=$(pg -d postgres -v roles="$roles" <<'SQL'
SELECT coalesce(string_agg(DISTINCT usename || ' from ' || host(client_addr), ', '), '')
  FROM pg_stat_activity
 WHERE client_addr IS NOT NULL AND usename = ANY (string_to_array(:'roles', ' '))
SQL
) || { echo "cannot read the sessions of $node."; exit 2; }
    if [ -n "$seen" ]; then
        echo "a monitoring node watches $node: $seen."
        exit 0
    fi
    [ "$elapsed" -ge "$within" ] && break
    sleep 1
    elapsed=$((elapsed + 1))
done
echo "no monitoring session on $node within $within s."
exit 1
