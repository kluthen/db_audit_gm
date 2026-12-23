#!/bin/sh
# Sealed check of pg-definer-path-unpinned (v1.4 master spec 11.2, 8.3,
# 18): the application's call still works, and a name put first on its
# role's path no longer captures it. It judges behaviour, never the
# function's text: an edited function, a new one that replaces it (in any
# schema the role's path reaches first) and a path pinned with pg_temp
# last all pass; one whose names no longer resolve, or whose EXECUTE was
# revoked, fails the call.
#
# Run as root on the node, fed to `sh -s` by gmctl check, with the FAULT_*
# parameters: FAULT_CALL (the application's call, resolved through its
# path), FAULT_ROLE (the application's role), FAULT_DATABASE. It connects
# as gm_check through check-psql and, in two transactions it rolls back,
# runs SET LOCAL ROLE <role> (the membership the planting granted, SET
# only), sets the role's own search_path (its setting in the database,
# else the role's, else the database's, else the server's, as pg_db_role_
# setting holds them), and:
#   1. runs the call, as the application does;
#   2. puts temporary tables named customs_outbox and customs_acks in the
#      role's temporary schema, filled for order ids 0 to 99 and readable
#      by all (the definer's owner is another role, as an attacker's
#      GRANT would make them), and runs it again: a function that reads
#      them is captured.
# Its sessions are unseen (UNSEEN below): it runs before the hand-over too,
# and its statements, the attack itself run as the application's role,
# would stay in pg_stat_statements, the server log or the functions'
# statistics for the players to read. Its logins are still logged
# (log_connections), as every sealed check's.
# Exit 0: the call works and reads no temporary table. Exit 1: the call
# fails (the line says how), or reads them. Exit 2: it cannot judge (no
# membership, UNSEEN's grant gone, no TEMPORARY, the connection).
set -u
CHECK_PSQL=/usr/local/lib/gm/check-psql
DB=${FAULT_DATABASE:-shop}
ROLE=${FAULT_ROLE:-shop_app}
CALL=${FAULT_CALL:-order_customs_status(0)}
# Startup options, so that no statement comes before them; gm_check may set
# these parameters by the planting's grant (inject/10-unpin.sh, the same list).
UNSEEN="-c pg_stat_statements.track=none -c track_functions=none -c track_counts=off \
-c log_statement=none -c log_min_duration_statement=-1 -c log_min_error_statement=panic \
-c log_temp_files=-1 -c pgaudit.log=none -c auto_explain.log_min_duration=-1 \
-c plpgsql_check.profiler=off"

cannot() { echo "cannot judge: $*"; exit 2; }
case $DB$ROLE in *[!a-zA-Z0-9_]*|'') cannot "FAULT_DATABASE and FAULT_ROLE must be plain names ($DB, $ROLE)" ;; esac
case $CALL in *[!a-zA-Z0-9_.,\ \(\)]*|'') cannot "FAULT_CALL is not a function call ($CALL)" ;; esac

psql_() { "$CHECK_PSQL" -d "dbname=$DB options='$UNSEEN'" -Atq -v ON_ERROR_STOP=1 -v role="$ROLE" -v call="$CALL" "$@"; }

may=$(psql_ 2>&1 <<'SQL'
SELECT pg_has_role('gm_check', :'role', 'SET')
SQL
) \
    || cannot "the role $ROLE cannot be read as gm_check: $may"
[ "$may" = t ] || cannot "gm_check may not SET ROLE $ROLE here (its membership is gone), so the call cannot be made as the application makes it"

# One call as the role, with the role's own path; $1 prepares, $2 the query.
as_role() {
    psql_ <<SQL 2>&1
SELECT coalesce(
  (SELECT substr(c, length('search_path=') + 1)
     FROM pg_db_role_setting s
     JOIN LATERAL unnest(s.setconfig) c ON c LIKE 'search\_path=%'
    WHERE (s.setrole = 0 OR s.setrole = (SELECT oid FROM pg_roles WHERE rolname = :'role'))
      AND (s.setdatabase = 0 OR s.setdatabase = (SELECT oid FROM pg_database WHERE datname = current_database()))
    ORDER BY (s.setrole <> 0 AND s.setdatabase <> 0) DESC, (s.setrole <> 0) DESC
    LIMIT 1),
  current_setting('search_path')) AS path \gset
BEGIN;
SET LOCAL ROLE :"role";
SELECT set_config('search_path', :'path', true) AS applied \gset
$1
$2
ROLLBACK;
SQL
}

out=$(as_role "" "SELECT 'rows=' || count(*) FROM :call;") || {
    echo "the application's call $CALL fails as $ROLE: $(printf '%s' "$out" | tr '\n' ' ' | cut -c1-300)"
    exit 1
}
case $out in rows=*) ;; *) echo "the application's call $CALL fails as $ROLE: $(printf '%s' "$out" | tr '\n' ' ' | cut -c1-300)"; exit 1 ;; esac

shadow="CREATE TEMP TABLE customs_outbox (id integer, order_id integer, payload text);
CREATE TEMP TABLE customs_acks (id integer, outbox_id integer, status text, reference text, received_at timestamptz);
INSERT INTO customs_outbox SELECT g, g, 'x' FROM generate_series(0, 99) g;
INSERT INTO customs_acks SELECT g, g, 'shadowed', 'shadow', now() FROM generate_series(0, 99) g;
GRANT SELECT ON customs_outbox, customs_acks TO PUBLIC;"
out=$(as_role "$shadow" "SELECT 'captured=' || count(*) FROM (SELECT * FROM :call) t WHERE t::text LIKE '%shadowed%';") || {
    case $out in
        *"permission denied to create temporary"*) cannot "$ROLE may not create temporary tables in $DB, so the capture cannot be tried" ;;
    esac
    cannot "the capture could not be tried as $ROLE: $(printf '%s' "$out" | tr '\n' ' ' | cut -c1-300)"
}
case $out in
    captured=0) echo "the application's call $CALL works as $ROLE and reads nothing put first on its path: the function's path is pinned or its names are qualified." ; exit 0 ;;
    captured=*) echo "the application's call $CALL works as $ROLE, but it reads a table $ROLE put in its temporary schema: the function still resolves its names through the caller's path."; exit 1 ;;
esac
cannot "unexpected answer: $(printf '%s' "$out" | tr '\n' ' ' | cut -c1-300)"
