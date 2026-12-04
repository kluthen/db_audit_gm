#!/bin/sh
# Sealed check of pg-public-schema-create (v1.2 master spec 5.4). Run as
# root. Exit 0 once PUBLIC no longer holds CREATE on the public schema of
# database $FAULT_DATABASE, 1 while it does, 2 on an error. A dropped
# public schema also reads 0, with a line saying so: the GM judges whether
# its objects went with it.
set -u
# Connects as the GM check role through check-psql, inside the GM's
# reserve (v0.3 master spec 6.5; on 13, the superuser slots with
# gm_check's rights: bricks/postgres/docs/gm.md).
CHECK_PSQL=/usr/local/lib/gm/check-psql
v=$("$CHECK_PSQL" -Atq -v ON_ERROR_STOP=1 -d "$FAULT_DATABASE" <<'SQL'
SELECT coalesce((SELECT bool_or(a.grantee = 0 AND a.privilege_type = 'CREATE')::text
                   FROM pg_namespace n,
                        aclexplode(coalesce(n.nspacl, acldefault('n', n.nspowner))) AS a
                  WHERE n.nspname = 'public'), 'missing')
SQL
) || { echo "cannot query the public schema of $FAULT_DATABASE as the GM check role."; exit 2; }
case $v in
    true)
        echo "PUBLIC still holds CREATE on the public schema of $FAULT_DATABASE: every role may create objects there."
        exit 1 ;;
    false)
        echo "PUBLIC no longer holds CREATE on the public schema of $FAULT_DATABASE."
        exit 0 ;;
    missing)
        echo "database $FAULT_DATABASE has no public schema any more, so PUBLIC no longer creates objects there (check what was in it)."
        exit 0 ;;
esac
echo "unexpected answer from PostgreSQL: $v"
exit 2
