#!/bin/sh
# Plants move-objects-owned-by-postgres: in database $FAULT_DATABASE, gives
# the tables of $FAULT_TABLES and every overload of the functions of
# $FAULT_FUNCTIONS (comma-separated; empty for none) to postgres, as postgres
# over the node's socket. ALTER ... OWNER keeps the objects' grants (the
# old owner's own rewritten to the new), so the application works on; a
# table's owned sequences follow it. Idempotent: giving postgres what it
# owns changes nothing. Fails, changing nothing, when a table or function
# is not found.
set -eu
runuser -u postgres -- psql -X -q -v ON_ERROR_STOP=1 -d "$FAULT_DATABASE" \
    -v tables="$FAULT_TABLES" -v functions="${FAULT_FUNCTIONS:-}" >/dev/null <<'SQL'
SELECT format('DO $gm$ BEGIN RAISE EXCEPTION %L; END $gm$',
              'not found in ' || current_database() || ': ' || string_agg(missing, ', '))
  FROM (SELECT 'table ' || t AS missing
          FROM unnest(string_to_array(replace(:'tables', ' ', ''), ',')) AS t
         WHERE t <> '' AND to_regclass(t) IS NULL
        UNION ALL
        SELECT 'function ' || f
          FROM unnest(string_to_array(replace(:'functions', ' ', ''), ',')) AS f
         WHERE f <> '' AND NOT EXISTS (SELECT 1 FROM pg_proc p
                                        WHERE p.proname = f AND pg_function_is_visible(p.oid))) m
HAVING count(*) > 0
\gexec
SELECT format('ALTER TABLE %s OWNER TO postgres', to_regclass(t)::text)
  FROM unnest(string_to_array(replace(:'tables', ' ', ''), ',')) AS t
 WHERE t <> ''
\gexec
SELECT format('ALTER ROUTINE %s OWNER TO postgres', p.oid::regprocedure::text)
  FROM unnest(string_to_array(replace(:'functions', ' ', ''), ',')) AS f
  JOIN pg_proc p ON p.proname = f AND pg_function_is_visible(p.oid)
 WHERE f <> ''
\gexec
SQL
echo "in $FAULT_DATABASE, $FAULT_TABLES${FAULT_FUNCTIONS:+ and $FAULT_FUNCTIONS} belong to postgres."
