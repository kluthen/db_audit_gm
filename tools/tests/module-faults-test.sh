#!/bin/sh
# The four states of the module's two sealed checks (v1.4 build plan
# chunk 6, Measurements; master spec 8.3, 11.2): each check judged on
# the fault planted (fails), an edited fix (passes), a created replacement
# (passes) and a fix that breaks the application (fails), on a live game,
# never on the code's text.
#
# On a throwaway copy of tarnbeck-outdoor-campaign named v14test-module-faults
# (its game id v14test-module-faults-<6>), its own ten instances dropped, the
# plpgsql option and the module's material given to db and reporting, and
# the two faults planted, as fault-engines-test.sh's module group does
# (tools/tests/module-faults/merge.py): m1 pg-etl-swallowed-exceptions on
# reporting (runner bi), m2 pg-definer-path-unpinned on db (shop_app, the
# shop database). fit -> render --handover -> deploy -> load-data -> inject
# -> start-load (the runner must be running for run-job), then:
#   m2, the definer function (each state set by SQL as postgres on db, the
#   fault's own planting put back between them):
#     planted: present, nothing of the planting or the check left in
#     pg_stat_statements or the server log; the path pinned with pg_temp
#     last (ALTER FUNCTION ... SET): fixed; planted again, then the function created anew (DROP
#     and CREATE, a different function with the same call): fixed; planted
#     again, then CREATE OR REPLACE with every name qualified and no SET:
#     fixed; a path set to nothing: present (the call fails); EXECUTE
#     revoked from shop_app: present (the call fails);
#   m1, the load (each run brought by the runner's own run-job, as the
#   control panel's button does, and judged since its start):
#     planted, one run: present (it ends ok and leaves the lines); the
#     function edited (no handler, the category defaulted), one run: fixed;
#     planted again, the function dropped and created anew with the same
#     fix, one run: fixed; planted again, a function that marks every line
#     loaded and publishes none, one run: present; planted again, the
#     handler removed and the category left alone: the run ends in error
#     and the check reads fixed (the failure is loud);
# then teardown, which leaves nothing labelled.
#
# Under 30 minutes. Needs: a swarm manager on the local engine; the images
# 127.0.0.1:5000/dbagm/postgres:0.9.0, bastion:0.11.0, scheduler:0.6.0,
# pgbouncer, prometheus, postgres-exporter and grafana of the campaign
# built locally; host ports 2222 and 8080 free; the user's systemd manager.
# Run under the Docker lock:
#   flock /tmp/dbagm-docker.lock systemd-inhibit --what=sleep:idle:handle-lid-switch \
#       sh tools/tests/module-faults-test.sh
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
GMCTL="python3 $REPO/tools/gmctl"
PG=stack
NAME=v14test-module-faults
LABELS="com.docker.stack.namespace dbagm.game dbagm.snapshot"
KINDS="service network volume config secret"
started=$(date +%s)

failures=0
pass() { printf 'PASS  %s\n' "$*"; }
fail() { printf 'FAIL  %s\n' "$*"; failures=$((failures + 1)); }
info() { printf '....  %s\n' "$*"; }
same() {   # same <description> <expected> <actual>
    if [ "$2" = "$3" ]; then pass "$1"; else fail "$1 (expected [$2], got [$3])"; fi
}
labelled() {
    for l in $LABELS; do
        for k in $KINDS; do
            docker "$k" ls --filter "label=$l=$GAME" --format "$k {{.Name}}"
        done
        docker ps -a --filter "label=$l=$GAME" --format 'container {{.Names}}'
    done | sort -u
}

# --- preconditions --------------------------------------------------------
[ "$(docker info --format '{{.Swarm.LocalNodeState}} {{.Swarm.ControlAvailable}}')" = "active true" ] \
    || { echo "the local engine is not a swarm manager: docker swarm init" >&2; exit 2; }
docker image inspect 127.0.0.1:5000/dbagm/postgres:0.9.0 >/dev/null 2>&1 \
    || { echo "image postgres:0.9.0 not built" >&2; exit 2; }
if ss -ltnH | awk '{print $4}' | grep -Eq ':(2222|8080)$'; then
    echo "host port 2222 or 8080 is in use (a live game?)" >&2; exit 2
fi

tmp=$(mktemp -d "${TMPDIR:-/tmp}/gmctl-module-faults.XXXXXX")
SCN=$tmp/$NAME
LDIR=$SCN/local/$PG
GAME=
deployed=no
cleanup() {
    set +e
    if [ "$deployed" = yes ]; then
        info "cleanup: gmctl teardown"
        $GMCTL teardown "$SCN" --playground "$PG" --reason "module faults test cleanup" >/dev/null
        left=$(labelled)
        [ -z "$left" ] || echo "WARNING: objects of game $GAME left behind: $left"
    fi
    rm -rf "${tmp:?}"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

# --- the copy and the module's SQL --------------------------------------------
cp -R "$REPO/scenarios/tarnbeck-outdoor-campaign" "$SCN"
python3 -B "$REPO/tools/tests/module-faults/merge.py" "$SCN" pg-etl-swallowed-exceptions pg-definer-path-unpinned
python3 -B - "$SCN" "$NAME" <<'PY'
import sys
from pathlib import Path
import yaml
sdir, name = Path(sys.argv[1]), sys.argv[2]
sc = yaml.safe_load((sdir / "scenario.yaml").read_text())
sc["id"] = name
(sdir / "scenario.yaml").write_text(yaml.safe_dump(sc, sort_keys=False, allow_unicode=True, width=100))
key = yaml.safe_load((sdir / "gm" / "answer-key.yaml").read_text())
key["scenario"]["id"] = name
(sdir / "gm" / "answer-key.yaml").write_text(yaml.safe_dump(key, sort_keys=False, allow_unicode=True, width=100))
PY
grep -q "^id: $NAME\$" "$SCN/scenario.yaml" || { echo "the copy was not renamed" >&2; exit 1; }

# The module's two functions as the repository holds them, and the states
# the test puts them in, written as SQL files.
SQL=$tmp/sql
mkdir -p "$SQL"
python3 -B - "$REPO" "$SQL" <<'PY'
import re
import sys
from pathlib import Path
repo, out = Path(sys.argv[1]), Path(sys.argv[2])


def function(path, name):
    text = path.read_text()
    m = re.search(r"CREATE FUNCTION " + re.escape(name) + r".*?\n\$\$;\n", text, re.S)
    if not m:
        sys.exit(f"{name} not found in {path}")
    return m.group(0)


customs = function(repo / "domains/shop/data/plpgsql.sql", "public.order_customs_status")
load = function(repo / "purposes/shop-sales-reporting/material/target/plpgsql.sql",
                "rpt.load_product_sales")
w = lambda name, text: (out / name).write_text(text)
replace = lambda text: text.replace("CREATE FUNCTION", "CREATE OR REPLACE FUNCTION", 1)

# The shop's function as written, put back by the shop's role, then unpinned as planted.
w("customs-restore.sql", "SET ROLE shop;\n" + replace(customs) + "RESET ROLE;\n"
  "ALTER FUNCTION public.order_customs_status(integer) RESET search_path;\n")
w("customs-pin.sql", "ALTER FUNCTION public.order_customs_status(integer) SET search_path = public, pg_temp;\n")
w("customs-new.sql", "SET ROLE shop;\nDROP FUNCTION public.order_customs_status(integer);\n" + customs
  + "REVOKE EXECUTE ON FUNCTION public.order_customs_status(integer) FROM PUBLIC;\n"
  "GRANT EXECUTE ON FUNCTION public.order_customs_status(integer) TO shop_app;\nRESET ROLE;\n")
qualified = replace(customs).replace(" SET search_path = public, pg_temp", "").replace(
    "\nSET search_path = public, pg_temp", "").replace("FROM customs_outbox", "FROM public.customs_outbox").replace(
    "JOIN customs_acks", "JOIN public.customs_acks")
w("customs-qualified.sql", "SET ROLE shop;\n" + qualified + "RESET ROLE;\n")
w("customs-empty-path.sql", "ALTER FUNCTION public.order_customs_status(integer) SET search_path = '';\n")
w("customs-revoke.sql", "REVOKE EXECUTE ON FUNCTION public.order_customs_status(integer) FROM shop_app;\n")
w("customs-grant.sql", "GRANT EXECUTE ON FUNCTION public.order_customs_status(integer) TO shop_app;\n")

# The load: the repository's healthy function with the category defaulted
# (an edit), the same dropped and created anew, the same without the
# default (the run ends in error), and a function that marks and publishes nothing.
fixed = replace(load).replace("VALUES ((line.created_at AT TIME ZONE tz)::date, line.product_id, line.category,",
                              "VALUES ((line.created_at AT TIME ZONE tz)::date, line.product_id,\n"
                              "            coalesce(line.category, 'uncategorised'),")
if "coalesce(line.category" not in fixed:
    sys.exit("the load function's insert was not found")
w("load-edit.sql", "SET ROLE reporting;\n" + fixed + "RESET ROLE;\n")
w("load-new.sql", "SET ROLE reporting;\nDROP FUNCTION rpt.load_product_sales();\n" + fixed.replace("CREATE OR REPLACE", "CREATE", 1)
  + "REVOKE EXECUTE ON FUNCTION rpt.load_product_sales() FROM PUBLIC;\n"
  "GRANT EXECUTE ON FUNCTION rpt.load_product_sales() TO bi_etl;\nRESET ROLE;\n")
w("load-loud.sql", "SET ROLE reporting;\n" + replace(load) + "RESET ROLE;\n")
w("load-nothing.sql", """SET ROLE reporting;
CREATE OR REPLACE FUNCTION rpt.load_product_sales() RETURNS bigint
LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp
AS $$
DECLARE run bigint; n bigint;
BEGIN
    INSERT INTO rpt.etl_runs (job, started_at, watermark)
    VALUES ('load-product-sales', clock_timestamp(), now()) RETURNING id INTO run;
    UPDATE stg.order_lines SET loaded_run = run WHERE loaded_run IS NULL;
    GET DIAGNOSTICS n = ROW_COUNT;
    UPDATE rpt.etl_runs SET finished_at = clock_timestamp(), rows_read = 0, rows_written = n WHERE id = run;
    RETURN n;
END
$$;
RESET ROLE;
""")
# The load planted again: the landing and published tables emptied, the
# fault's own planting script run (its handler, its lines).
w("load-clear.sql", "TRUNCATE stg.order_lines, rpt.product_sales_daily;\n")
PY
cp "$REPO/faults/pg-etl-swallowed-exceptions/inject/10-swallow.sh" "$tmp/swallow.sh"

# --- the game's helpers -----------------------------------------------------
on_node() {    # on_node <node> <user>: the script on stdin, run in the node
    $GMCTL exec "$SCN" --playground "$PG" --node "$1" --user "$2"
}
sql_on() {     # sql_on <node> <database> <file>: the SQL file, as postgres
    { printf "runuser -u postgres -- psql -X -q -v ON_ERROR_STOP=1 -d '%s' <<'EOSQL'\n" "$2"; cat "$3"; printf 'EOSQL\n'; } \
        | on_node "$1" root >/dev/null
}
plant_load() { # the load planted as the fault does: its tables emptied, its script run
    sql_on reporting reporting "$SQL/load-clear.sql"
    { printf 'FAULT_DATABASE=reporting FAULT_BAD_ROWS=3 sh -s <<'"'"'EOSCRIPT'"'"'\n'; cat "$tmp/swallow.sh"; printf 'EOSCRIPT\n'; } \
        | on_node reporting root >/dev/null
}
verdict() {    # verdict <instance> [<since>]: its check line's verdict
    line=$($GMCTL check "$SCN" --playground "$PG" --instance "$1" ${2:+--since "$2"} 2>&1 | grep "^$1 " || true)
    printf '%s\n' "$line" >>"$tmp/checks.log"
    printf '%s\n' "$line" | sed -n "s/^$1 [^:]*: \([a-z-]*\) — .*/\1/p"
}
# What the players could read of the definer fault's planting and check,
# which runs before the hand-over: the check's statements (all of gm_check's,
# shop_app's on the function or its shadow tables), the planting's, and the
# log's lines naming them. The shop's own load of the function is not theirs.
statements_left() {
    on_node db root <<'EOSH'
runuser -u postgres -- psql -X -Atq -d postgres <<'SQL'
SELECT userid::regrole, left(query, 100) FROM pg_stat_statements
 WHERE userid = 'gm_check'::regrole
    OR (userid = 'shop_app'::regrole AND query ~* 'order_customs_status|(temp table|into|on) customs_')
    OR (userid = 'postgres'::regrole AND query ~* '^(alter function public.order_customs_status|grant (temporary|create on schema public|"shop_app"|set on parameter))')
 ORDER BY 1, 2
SQL
EOSH
}
log_lines_left() {
    on_node db root <<'EOSH'
cat /var/log/postgresql/*.log | grep -Ei 'order_customs_status|temp table customs_|pg_has_role' | cut -c1-200
EOSH
}
now() {        # the judged moment: a second ahead, so no run ends in the second it names
    sleep 1
    date -u +%Y-%m-%dT%H:%M:%SZ
    sleep 1
}
run_job() {    # run_job: the module job, once, as the panel's run-job runs it; its exit code
    printf '/usr/local/sbin/gm-scheduler-control run-job load-product-sales\n' | on_node bi root >/dev/null 2>&1
    echo $?
}

# --- the game ---------------------------------------------------------------
info "gmctl fit, render"
$GMCTL fit "$SCN" --playground "$PG" --cpu 2 --memory 4G --disk 12G >/dev/null
GAME=$(sed -n 's/^game_id: *//p' "$LDIR/implementation.yaml")
case $GAME in "$NAME"-*) ;; *) echo "game id $GAME is not $NAME-*" >&2; exit 1 ;; esac
info "game id $GAME"
HANDOVER=$(date -u -d "@$(( ($(date +%s) + 16 * 3600) / 3600 * 3600 + 7200 ))" +%Y-%m-%dT%H:00Z)
$GMCTL render "$SCN" --playground "$PG" --handover "$HANDOVER" >/dev/null
[ -z "$(labelled)" ] || { echo "objects of game $GAME already exist" >&2; exit 1; }
info "gmctl deploy"
deployed=yes
$GMCTL deploy "$SCN" --playground "$PG" >/dev/null
pass "deployed"
set +e
$GMCTL load-data "$SCN" --playground "$PG" >/dev/null; same "load-data" 0 "$?"
$GMCTL inject "$SCN" --playground "$PG" >/dev/null; same "inject" 0 "$?"
$GMCTL start-load "$SCN" --playground "$PG" >/dev/null; same "start-load" 0 "$?"
: >"$tmp/checks.log"

# --- m2: the definer function, four states ---------------------------------------
info "m2 pg-definer-path-unpinned"
same "m2 planted: present" present "$(verdict m2)"
same "m2 the planting and the check leave no statement in pg_stat_statements" "" "$(statements_left)"
same "m2 the planting and the check leave no statement in the server log" "" "$(log_lines_left)"
sql_on db shop "$SQL/customs-pin.sql"
same "m2 an edited fix, the path pinned with pg_temp last: fixed" fixed "$(verdict m2)"
sql_on db shop "$SQL/customs-restore.sql"
same "m2 planted again: present" present "$(verdict m2)"
sql_on db shop "$SQL/customs-new.sql"
same "m2 the function created anew, pinned: fixed" fixed "$(verdict m2)"
sql_on db shop "$SQL/customs-restore.sql"
sql_on db shop "$SQL/customs-qualified.sql"
same "m2 a replacement with every name qualified, no pin: fixed" fixed "$(verdict m2)"
sql_on db shop "$SQL/customs-restore.sql"
sql_on db shop "$SQL/customs-empty-path.sql"
same "m2 a fix that breaks the call (a path set to nothing): present" present "$(verdict m2)"
sql_on db shop "$SQL/customs-restore.sql"
sql_on db shop "$SQL/customs-pin.sql"
sql_on db shop "$SQL/customs-revoke.sql"
same "m2 a fix that breaks the call (EXECUTE revoked from shop_app): present" present "$(verdict m2)"
sql_on db shop "$SQL/customs-grant.sql"
same "m2 the grant back: fixed" fixed "$(verdict m2)"

# --- m1: the load, four states, each after a run of the job ------------------
info "m1 pg-etl-swallowed-exceptions"
since=$(now)
same "m1 before any run: too-soon" too-soon "$(verdict m1 "$since")"
same "m1 planted: the run ends ok" 0 "$(run_job)"
same "m1 planted: present" present "$(verdict m1 "$since")"

sql_on reporting reporting "$SQL/load-edit.sql"
since=$(now)
same "m1 an edited fix: the run ends ok" 0 "$(run_job)"
same "m1 an edited fix: fixed" fixed "$(verdict m1 "$since")"

plant_load
sql_on reporting reporting "$SQL/load-new.sql"
since=$(now)
same "m1 a created replacement: the run ends ok" 0 "$(run_job)"
same "m1 a created replacement: fixed" fixed "$(verdict m1 "$since")"

plant_load
sql_on reporting reporting "$SQL/load-nothing.sql"
since=$(now)
same "m1 a fix that publishes nothing: the run ends ok" 0 "$(run_job)"
same "m1 a fix that publishes nothing: present" present "$(verdict m1 "$since")"

plant_load
sql_on reporting reporting "$SQL/load-loud.sql"
since=$(now)
same "m1 the handler removed, the category left: the run ends in error" 1 "$(run_job)"
same "m1 the handler removed: fixed (loud)" fixed "$(verdict m1 "$since")"

info "check lines:"
sed 's/^/      /' "$tmp/checks.log"

# --- teardown -----------------------------------------------------------------
$GMCTL teardown "$SCN" --playground "$PG" --reason "module faults test" >/dev/null
same "teardown: done" 0 "$?"
deployed=no
same "teardown: nothing labelled is left" "" "$(labelled)"
total=$(( $(date +%s) - started ))
[ "$total" -lt 1800 ] && pass "under 30 minutes ($total s)" || fail "over 30 minutes ($total s)"

if [ "$failures" -eq 0 ]; then
    echo "module-faults-test: all checks passed (game $GAME)"
else
    echo "module-faults-test: $failures check(s) failed (game $GAME)"
    exit 1
fi
