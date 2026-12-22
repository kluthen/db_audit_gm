#!/bin/sh
# Plants pg-definer-path-unpinned in database $FAULT_DATABASE (runs on the
# node as root, after the data load): the definer function loses its
# search_path setting ($FAULT_FUNCTION, with its argument types), PUBLIC
# holds CREATE on the public schema (its default before 15) and TEMPORARY on
# the database (still the default on every engine; the grant re-asserts it,
# in case the data file revoked it), both written here, and the
# GM's check role may SET ROLE to the application's role $FAULT_ROLE, with
# no privilege of its own gained (WITH INHERIT FALSE, SET TRUE: engine 16
# and later), and set the parameters that record a session's statements
# and calls, which the sealed check turns off for its own sessions (its
# UNSEEN, the same list): it runs before the hand-over, and its attack
# would stay in pg_stat_statements as $FAULT_ROLE's. gm-entrypoint keeps
# gm_check's grants at every start and revokes none, so both survive a
# restart. This session is unseen too (statement logging, pgaudit and
# pg_stat_statements off, as load-data's sessions). Idempotent. As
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
SET log_statement = 'none';
SET log_min_duration_statement = -1;
SET log_min_error_statement = 'panic';
SET pgaudit.log = 'none';
SET pg_stat_statements.track = 'none';
ALTER FUNCTION :function RESET search_path;
GRANT CREATE ON SCHEMA public TO PUBLIC;
GRANT TEMPORARY ON DATABASE :"db" TO PUBLIC;
GRANT :"role" TO gm_check WITH INHERIT FALSE, SET TRUE;
GRANT SET ON PARAMETER pg_stat_statements.track, track_functions, track_counts,
    log_statement, log_min_duration_statement, log_min_error_statement, log_temp_files,
    pgaudit.log, auto_explain.log_min_duration, plpgsql_check.profiler TO gm_check;
SQL
echo "$FUNCTION of $DB has no pinned search_path, PUBLIC may create in public, and gm_check may SET ROLE $ROLE."
