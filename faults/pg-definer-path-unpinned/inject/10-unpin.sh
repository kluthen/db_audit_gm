#!/bin/sh
# Plants pg-definer-path-unpinned in database $FAULT_DATABASE (runs on the
# node as root, after the data load): the definer function loses its
# search_path setting ($FAULT_FUNCTION, with its argument types), PUBLIC
# holds CREATE on the public schema (its default before 15) and TEMPORARY on
# the database (still the default on every engine; the grant re-asserts it,
# in case the data file revoked it), both written here, and the
# GM's check role may SET ROLE to the application's role $FAULT_ROLE, with
# no privilege of its own gained (WITH INHERIT FALSE, SET TRUE: engine 16
# and later). gm-entrypoint keeps gm_check's grants at every start and
# revokes none, so the membership survives a restart. Idempotent. As
# postgres over the node's own socket, a superuser's, on a self-managed
# node and on a managed-db server alike; fails, PostgreSQL's error on
# stderr, when the function or a role is missing.
set -eu
DB=${FAULT_DATABASE:-shop}
FUNCTION=${FAULT_FUNCTION:-public.order_customs_status(integer)}
ROLE=${FAULT_ROLE:-shop_app}
case $DB$ROLE in *[!a-zA-Z0-9_]*|'') echo "FAULT_DATABASE and FAULT_ROLE must be plain names ($DB, $ROLE)" >&2; exit 1 ;; esac
case $FUNCTION in *[!a-zA-Z0-9_.,\ \(\)]*|'') echo "FAULT_FUNCTION is not a function with its argument types ($FUNCTION)" >&2; exit 1 ;; esac
runuser -u postgres -- psql -X -q -v ON_ERROR_STOP=1 -d "$DB" -v db="$DB" -v role="$ROLE" \
    -v function="$FUNCTION" >/dev/null <<'SQL'
ALTER FUNCTION :function RESET search_path;
GRANT CREATE ON SCHEMA public TO PUBLIC;
GRANT TEMPORARY ON DATABASE :"db" TO PUBLIC;
GRANT :"role" TO gm_check WITH INHERIT FALSE, SET TRUE;
SQL
echo "$FUNCTION of $DB has no pinned search_path, PUBLIC may create in public, and gm_check may SET ROLE $ROLE."
