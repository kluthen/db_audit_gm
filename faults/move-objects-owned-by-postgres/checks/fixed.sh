#!/bin/sh
# Sealed check of move-objects-owned-by-postgres (v1.3 master spec 10). Run
# as root on the target, the node the instance's `target` names
# (sealed_check.on). Exit 0 once every table of $FAULT_TABLES and every
# function of $FAULT_FUNCTIONS exists in $FAULT_DATABASE there, owned by a
# role that is neither a superuser nor the master user admin; 1 while the
# database or one of them is missing (not restored yet) or one is owned by
# a superuser or admin; 2 on an error.
set -u
exists=$(/usr/local/lib/gm/check-psql -d postgres -Atq -v ON_ERROR_STOP=1 \
    -v db="$FAULT_DATABASE" <<'SQL'
SELECT count(*) FROM pg_database WHERE datname = :'db'
SQL
) || { echo "cannot read the databases of $FAULT_TARGET as the GM check role."; exit 2; }
if [ "$exists" = 0 ]; then
    echo "database $FAULT_DATABASE does not exist on $FAULT_TARGET: not restored yet."
    exit 1
fi
out=$(/usr/local/lib/gm/check-psql -d "$FAULT_DATABASE" -Atq -v ON_ERROR_STOP=1 \
    -v tables="$FAULT_TABLES" -v functions="${FAULT_FUNCTIONS:-}" <<'SQL'
WITH wanted AS (
    SELECT 'table ' || t AS what, o.rolname AS owner, o.rolsuper AS super
      FROM unnest(string_to_array(replace(:'tables', ' ', ''), ',')) AS t
      LEFT JOIN pg_class c ON c.oid = to_regclass(t)
      LEFT JOIN pg_roles o ON o.oid = c.relowner
     WHERE t <> ''
    UNION ALL
    SELECT 'function ' || f, o.rolname, o.rolsuper
      FROM unnest(string_to_array(replace(:'functions', ' ', ''), ',')) AS f
      LEFT JOIN pg_proc p ON p.proname = f AND pg_function_is_visible(p.oid)
      LEFT JOIN pg_roles o ON o.oid = p.proowner
     WHERE f <> ''
)
SELECT what || ' ' || CASE WHEN owner IS NULL THEN 'missing'
                           WHEN super OR owner = 'admin' THEN 'owned by ' || owner
                           ELSE 'ok ' || owner END
  FROM wanted ORDER BY what
SQL
) || { echo "cannot read the owners in $FAULT_DATABASE on $FAULT_TARGET as the GM check role."; exit 2; }
bad=$(printf '%s\n' "$out" | grep -v ' ok ' | sed 's/^/ /' | tr '\n' ';' | sed 's/;$//')
if [ -z "$out" ]; then
    echo "no table or function named: nothing to check."
    exit 2
elif [ -n "$bad" ]; then
    echo "on $FAULT_TARGET, in $FAULT_DATABASE:$bad."
    exit 1
fi
owners=$(printf '%s\n' "$out" | awk '{ print $NF }' | sort -u | tr '\n' ' ' | sed 's/ $//')
echo "on $FAULT_TARGET, $FAULT_TABLES${FAULT_FUNCTIONS:+ and $FAULT_FUNCTIONS} in $FAULT_DATABASE belong to $owners, neither a superuser nor admin."
exit 0
