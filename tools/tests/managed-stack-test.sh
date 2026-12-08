#!/bin/sh
# Stack test of a managed server's actions (v1.1 build plan, chunk 7;
# master spec 7.2, 7.4, 7.5, 7.6; spec D689 to D692, D712; capture W2 §4,
# §7).
#
# On a throwaway copy of fixture-fogbank renamed v11test-managed (its game
# id v11test-managed-<6>, its bastion's SSH published on 22623, never 2222;
# its web front on 8080, which the format requires, so host port 8080 must
# be free), db (managed-db, mem.m) given a data file of its own (database
# appdb, owned by app_owner; role app_reader) and its log collector on:
# fit -> render -> deploy; then
#   - on a first game, load-data refused while db lacks admin (renamed
#     away), the node named, the game torn down (a setup failure's rule);
#     on a second, load-data: admin owns appdb, can GRANT app_owner TO
#     admin and SET ROLE to it;
#   - inject (stage injected): the provider plants f4's pending setting,
#     db pending reboot, until a reboot applies it;
#   - set-param: a dynamic change applies; a static one shows pending
#     reboot until a reboot; the GM's params with one setting gives
#     set-param's outcome; refusals (off the list, out of its envelope,
#     cron.enable_superuser_jobs, cron.*), the include unchanged;
#   - a resize mem.m -> mem.s recomputes the formula ({memory}/4); with a
#     fixed shared_buffers 256MB the same downsize is refused;
#   - enable-extension pgstattuple; pg_cron refused, as an extension and
#     as a preload;
#   - the logs: listed in the state file, one downloaded into
#     ~player/fogbank-logs/db/ on the bastion, owned by player;
# then teardown, which leaves no unit and nothing labelled.
#
# Needs: a swarm manager on the local engine; the images
# 127.0.0.1:5000/dbagm/postgres:0.8.0 and 127.0.0.1:5000/dbagm/bastion:0.10.0
# built locally; the user's systemd manager. About ten minutes. Run under
# the Docker lock:
#   flock /tmp/dbagm-docker.lock systemd-inhibit --what=sleep:idle:handle-lid-switch \
#       sh tools/tests/managed-stack-test.sh
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
GMCTL="python3 $REPO/tools/gmctl"
PG=stack
NAME=v11test-managed
IMAGES="127.0.0.1:5000/dbagm/postgres:0.8.0 127.0.0.1:5000/dbagm/bastion:0.10.0"
LABELS="com.docker.stack.namespace dbagm.game dbagm.snapshot"
KINDS="service network volume config secret"
SSH_PORT=22623
WEB_PORT=8080
INCLUDE=/etc/fogbank/params.conf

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
for image in $IMAGES; do
    docker image inspect "$image" >/dev/null 2>&1 \
        || { echo "image $image not built" >&2; exit 2; }
done
systemctl --user show --property=Version >/dev/null 2>&1 \
    || { echo "the user's systemd manager does not answer" >&2; exit 2; }
if ss -ltnH | awk '{print $4}' | grep -Eq ":($SSH_PORT|$WEB_PORT)\$"; then
    echo "host port $SSH_PORT or $WEB_PORT is in use (a live game?)" >&2; exit 2
fi
if docker stack ls --format '{{.Name}}' | grep -q "^$NAME-"; then
    echo "a stack $NAME-* is already deployed: tear it down first" >&2; exit 2
fi

tmp=$(mktemp -d "${TMPDIR:-/tmp}/gmctl-managed.XXXXXX")
SCN=$tmp/$NAME
LDIR=$SCN/local/$PG
GAME=
deployed=no

cleanup() {
    set +e
    if [ "$deployed" = yes ]; then
        info "cleanup: gmctl teardown"
        $GMCTL teardown "$SCN" --playground "$PG" --reason "managed stack test cleanup"
        left=$(labelled)
        [ -z "$left" ] || echo "WARNING: objects of game $GAME left behind: $left"
    fi
    rm -rf "${tmp:?}"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

cp -R "$REPO/tools/tests/fixtures/fixture-fogbank" "$SCN"
sed -i "s/^id: fixture-fogbank\$/id: $NAME/; s/default: 2222}/default: $SSH_PORT}/" \
    "$SCN/scenario.yaml"
sed -i "s/^  id: fixture-fogbank\$/  id: $NAME/" "$SCN/gm/answer-key.yaml"
# db's data: its file and its database, after its seed files.
python3 - "$SCN/scenario.yaml" <<'PY'
import sys
path = sys.argv[1]
text = open(path).read()
anchor = "      pg_hba.conf: nodes/db/pg_hba.conf\n"
data = ("    data:\n      file: data/db.sql\n      databases:\n"
        "        - name: appdb\n          owner: app_owner\n          tables:\n"
        "            - name: items\n              description: a few rows.\n")
assert text.count(anchor) == 1
open(path, "w").write(text.replace(anchor, anchor + data))
PY
# db's logs, for the log actions (the fixture's seed leaves the collector off)
printf "logging_collector = on\nlog_directory = '/var/log/postgresql'\n%s\n" \
    "log_filename = 'postgresql-%Y-%m-%d_%H%M%S.log'" >> "$SCN/nodes/db/postgresql.conf"
mkdir -p "$SCN/data"
cat > "$SCN/data/db.sql" <<'SQL'
CREATE ROLE app_owner NOLOGIN;
CREATE ROLE app_reader NOLOGIN;
CREATE DATABASE appdb OWNER app_owner;
\connect appdb
SET ROLE app_owner;
CREATE TABLE items (id integer PRIMARY KEY, name text NOT NULL);
INSERT INTO items SELECT g, 'item ' || g FROM generate_series(1, 100) AS g;
GRANT SELECT ON items TO app_reader;
SQL
grep -q "^id: $NAME\$" "$SCN/scenario.yaml" && grep -q "default: $SSH_PORT}" "$SCN/scenario.yaml" \
    && grep -q '^      file: data/db.sql$' "$SCN/scenario.yaml" \
    || { echo "the fixture's copy was not renamed, its ports moved or its data added" >&2; exit 1; }

# The game's helpers --------------------------------------------------------
gm_request() {  # gm_request <verb> <JSON args>: a GM-side request; prints its outcome
    python3 - "$REPO" "$SCN" "$PG" "$1" "$2" <<'PY'
import json, sys
sys.path.insert(0, sys.argv[1])
from tools.gm import provider
ident, event = provider.request(sys.argv[2], sys.argv[3], sys.argv[4], json.loads(sys.argv[5]))
print(provider.outcome_text(event) if event else f"no outcome for {ident}")
PY
}
on_node() {    # on_node <node> <user>: the script on stdin, run in the node
    $GMCTL exec "$SCN" --playground "$PG" --node "$1" --user "$2"
}
sql() {        # sql <statement> [<database>]: psql on db as postgres, unaligned
    printf '%s\n' "psql -XAtq -v ON_ERROR_STOP=1 -d ${2:-postgres} -c \"$1\"" | on_node db postgres
}
include() { printf 'cat %s\n' "$INCLUDE" | on_node db root; }
include_sum() { printf 'md5sum < %s\n' "$INCLUDE" | on_node db root; }
db_status() {
    $GMCTL provider status "$SCN" --playground "$PG" | sed -n 's/^ *db (managed-db): //p'
}
wait_status() {  # wait_status <text>: until db's status line holds it (two minutes)
    i=0
    until db_status | grep -q "$1"; do
        i=$((i + 1)); [ "$i" -lt 60 ] || return 1; sleep 2
    done
}

# --- the game -------------------------------------------------------------
game_up() {    # fit, render, deploy; the provider's loop running
    info "gmctl fit, render"
    $GMCTL fit "$SCN" --playground "$PG" --cpu 2 --memory 4G --disk 20G >/dev/null || return 1
    GAME=$(sed -n 's/^game_id: *//p' "$LDIR/implementation.yaml")
    case $GAME in "$NAME"-*) ;; *) echo "game id $GAME is not $NAME-*" >&2; exit 1 ;; esac
    info "game id $GAME"
    $GMCTL render "$SCN" --playground "$PG" >/dev/null || return 1
    [ -z "$(labelled)" ] || { echo "objects of game $GAME already exist" >&2; exit 1; }
    info "gmctl deploy"
    deployed=yes
    $GMCTL deploy "$SCN" --playground "$PG" >/dev/null || return 1
    i=0
    until $GMCTL provider status "$SCN" --playground "$PG" | grep -q '^  provider: running'; do
        i=$((i + 1)); [ "$i" -lt 30 ] || return 1; sleep 2
    done
}

# --- load-data on a managed node without admin (spec D692) -------------------------
# A setup failure tears the game down (load-data's rule): a first game for
# this check, a second for the rest.
game_up && pass "first game: deployed, the provider running" || { fail "first game"; exit 1; }
set +e
info "load-data while db lacks admin"
sql 'ALTER ROLE admin RENAME TO admin_away' >/dev/null
out=$($GMCTL load-data "$SCN" --playground "$PG" 2>&1); rc=$?
printf '%s\n' "$out" | tail -3
same "load-data without admin: refused" yes "$([ "$rc" -ne 0 ] && echo yes)"
same "load-data without admin: the node named, before any data file" yes \
    "$(printf '%s' "$out" | grep -q 'before stage data-loaded: node db is a managed-db server without the role(s) admin' && echo yes)"
same "load-data without admin: the game torn down, nothing labelled" "" "$(labelled)"
deployed=no
$GMCTL teardown "$SCN" --playground "$PG" --reason "managed stack test, first game" >/dev/null 2>&1
set -e

game_up && pass "second game: deployed, the provider running" || { fail "second game"; exit 1; }
set +e
info "the include after deploy:"; include | sed 's/^/        /'
same "include: the set's formula at mem.m" 256MB "$(sql 'SHOW shared_buffers')"

# --- load-data (spec D691) ---------------------------------------------------------
info "load-data"
$GMCTL load-data "$SCN" --playground "$PG"; rc=$?
same "load-data: exit 0" 0 "$rc"
same "load-data: admin owns appdb" admin \
    "$(sql "SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = 'appdb'")"
same "load-data: the table keeps its owner" app_owner \
    "$(sql "SELECT tableowner FROM pg_tables WHERE tablename = 'items'" appdb)"
same "load-data: admin holds the data roles with admin option, inherit and set false" \
    "app_owner true false false|app_reader true false false" \
    "$(sql "SELECT string_agg(r.rolname || ' ' || m.admin_option || ' ' || m.inherit_option || ' ' \
|| m.set_option, '|' ORDER BY r.rolname) FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.roleid \
WHERE m.member = 'admin'::regrole AND r.rolname LIKE 'app_%'")"
same "admin: GRANT app_owner TO admin, then SET ROLE app_owner" "app_owner|100" \
    "$(sql "SET SESSION AUTHORIZATION admin; GRANT app_owner TO admin; SET ROLE app_owner; \
SELECT current_user || '|' || count(*) FROM items" appdb)"

# --- the pending setting planted at T0 (f4) ---------------------------------------------
info "inject (stage injected): the provider plants f4"
$GMCTL inject "$SCN" --playground "$PG"; rc=$?
same "inject: exit 0" 0 "$rc"
wait_status 'pending reboot'
same "initialize: db pending reboot" yes "$(db_status | grep -q 'pending reboot' && echo yes)"
same "initialize: the include holds f4's setting" yes \
    "$(include | grep -q "^shared_preload_libraries = 'pg_stat_statements'" && echo yes)"
same "initialize: not yet applied" yes \
    "$(sql "SELECT pending_restart FROM pg_settings WHERE name = 'shared_preload_libraries'" | grep -q t && echo yes)"
# clean-restart's statement reset with the library pending (managed-pending-reboot)
same "pending: the extension created, its library not loaded" "1|false" \
    "$(sql "SELECT count(*) || '|' || (current_setting('shared_preload_libraries') LIKE '%pg_stat_statements%') \
FROM pg_extension WHERE extname = 'pg_stat_statements'")"
reset_sql=$(cd "$REPO" && python3 -c 'from tools.gm import cleanrestart; print(cleanrestart.STATEMENTS_RESET_SQL)')
same "pending: clean-restart's statement reset passes" ok \
    "$(printf "psql -XAtq -v ON_ERROR_STOP=1 -d postgres <<'GM_RESET' && echo ok\n%s\nGM_RESET\n" "$reset_sql" \
        | on_node db postgres)"
same "reboot: done" "done: rebooted" "$(gm_request reboot '{"server": "db"}')"
wait_status available
same "reboot: db available" yes "$(db_status | grep -q 'available' && echo yes)"
same "reboot: f4's setting applied" pg_stat_statements "$(sql 'SHOW shared_preload_libraries')"

# --- the parameter set (master spec 7.4) ----------------------------------------------------
info "set-param: dynamic, static, refusals"
same "dynamic: done" "done: work_mem set to 8MB" \
    "$(gm_request set-param '{"server": "db", "setting": "work_mem", "value": "8MB"}')"
same "dynamic: applied" 8MB "$(sql 'SHOW work_mem')"
wait_status available   # the status as the loop's next round records it
same "dynamic: db available" yes "$(db_status | grep -q 'available' && echo yes)"
same "static: pending reboot" "done: max_connections set to 150, pending reboot" \
    "$(gm_request set-param '{"server": "db", "setting": "max_connections", "value": "150"}')"
same "static: not applied yet" 100 "$(sql 'SHOW max_connections')"
wait_status 'pending reboot'
same "static: db pending reboot" yes "$(db_status | grep -q 'pending reboot' && echo yes)"
same "static: reboot done" "done: rebooted" "$(gm_request reboot '{"server": "db"}')"
wait_status available
same "static: applied by the reboot" 150 "$(sql 'SHOW max_connections')"
same "static: db available" yes "$(db_status | grep -q 'available' && echo yes)"
same "params, one setting: set-param's outcome (spec D712)" "done: work_mem set to 16MB" \
    "$(gm_request params '{"server": "db", "set": {"work_mem": "16MB"}}')"
same "params: applied" 16MB "$(sql 'SHOW work_mem')"
before=$(include_sum)
out=$(gm_request set-param '{"server": "db", "setting": "fsync", "value": "off"}')
same "off the list: refused" "refused: fsync is not modifiable" "$out"
out=$(gm_request set-param '{"server": "db", "setting": "work_mem", "value": "1GB"}')
same "out of its envelope: refused" "refused: work_mem: from 1MB to 64MB" "$out"
out=$(gm_request set-param '{"server": "db", "setting": "cron.enable_superuser_jobs", "value": "on"}')
same "cron.enable_superuser_jobs: refused" "refused: cron.enable_superuser_jobs is not modifiable" "$out"
out=$(gm_request set-param '{"server": "db", "setting": "cron.max_running_jobs", "value": "5"}')
same "cron.*: refused" "refused: cron.max_running_jobs is not modifiable" "$out"
out=$(gm_request set-param '{"server": "db", "setting": "shared_preload_libraries", "value": "pg_stat_statements, pg_cron"}')
same "pg_cron as a preload: refused" yes "$(printf '%s' "$out" | grep -q '^refused: shared_preload_libraries: pg_cron is not one of' && echo yes)"
same "refusals: the include unchanged" "$before" "$(include_sum)"
same "refusals: work_mem unchanged" 16MB "$(sql 'SHOW work_mem')"

# --- a resize: the formulas, and a downsize that won't fit ---------------------------------
info "resize db mem.m -> mem.s, the formula recomputed"
same "downsize: done" "done: resized from mem.m to mem.s" \
    "$(gm_request resize '{"server": "db", "type": "mem.s"}')"
wait_status available
same "downsize: shared_buffers {memory}/4 at mem.s" 128MB "$(sql 'SHOW shared_buffers')"
same "upsize back: done" "done: resized from mem.s to mem.m" \
    "$(gm_request resize '{"server": "db", "type": "mem.m"}')"
wait_status available
same "upsize: shared_buffers back at 256MB" 256MB "$(sql 'SHOW shared_buffers')"
same "shared_buffers fixed at 256MB" "done: shared_buffers set to 256MB" \
    "$(gm_request set-param '{"server": "db", "setting": "shared_buffers", "value": "256MB"}')"
before=$(include_sum)
out=$(gm_request resize '{"server": "db", "type": "mem.s"}')
same "downsize that won't fit: refused" "refused: shared_buffers plus wal_buffers: at most 256MB at mem.s" "$out"
same "downsize refused: still mem.m" yes "$(db_status | grep -q '^mem.m' && echo yes)"
same "downsize refused: the include unchanged" "$before" "$(include_sum)"

# --- extensions (master spec 7.5) -------------------------------------------------------------
info "enable-extension"
same "pgstattuple: enabled" "done: pgstattuple enabled" \
    "$(gm_request enable-extension '{"server": "db", "extension": "pgstattuple"}')"
same "pgstattuple: in postgres" 1 "$(sql "SELECT count(*) FROM pg_extension WHERE extname = 'pgstattuple'")"
same "pgstattuple in appdb: enabled" "done: pgstattuple enabled in appdb" \
    "$(gm_request enable-extension '{"server": "db", "extension": "pgstattuple", "database": "appdb"}')"
same "pgstattuple: in appdb" 1 "$(sql "SELECT count(*) FROM pg_extension WHERE extname = 'pgstattuple'" appdb)"
out=$(gm_request enable-extension '{"server": "db", "extension": "pg_cron"}')
same "pg_cron: refused" yes "$(printf '%s' "$out" | grep -q '^refused: pg_cron is not on the allowlist' && echo yes)"
same "pg_cron: not created" 0 "$(sql "SELECT count(*) FROM pg_extension WHERE extname = 'pg_cron'")"
info "the include now:"; include | sed 's/^/        /'

# --- logs (master spec 7.6) -------------------------------------------------------------------
info "logs: the state file's list, a download"
logs=
for _ in 1 2 3 4 5 6 7 8 9 10 11 12; do
    logs=$(printf 'cat /run/fogbank/state.json\n' | on_node bastion root | python3 -c '
import json, sys
s = json.load(sys.stdin)
db = next(v for v in s["servers"] if v["name"] == "db")
print(" ".join(e["file"] for e in (db.get("managed") or {}).get("logs") or db.get("logs") or []))')
    [ -n "$logs" ] && break
    sleep 5
done
info "logs listed: $logs"
same "logs: listed in the state file" yes "$([ -n "$logs" ] && echo yes)"
file=${logs%% *}
out=$(python3 - "$REPO" "$SCN" "$PG" "$file" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from tools.gm import managed, provider, requests
p = provider.Provider(sys.argv[2], sys.argv[3])
request = requests.Request("fogbank", "live-download", "download-log",
                           {"server": "db", "file": sys.argv[4]}, "cli",
                           "2026-11-26T00:00:00Z", "node")
try:
    o = managed.download_log(p.context("db"), request)
    print(f"{o.outcome}: {o.message}")
except requests.Refusal as exc:
    print(f"refused: {exc}")
PY
)
info "download-log: $out"
same "download-log: done" yes "$(printf '%s' "$out" | grep -q "^done: downloaded to ~/fogbank-logs/db/$file" && echo yes)"
same "download-log: on the bastion, player's, 0644" "player player 644" \
    "$(printf 'stat -c "%%U %%G %%a" /home/player/fogbank-logs/db/%s\n' "$file" | on_node bastion root)"
same "download-log: its bytes, as many as the outcome says" \
    "$(printf '%s' "$out" | sed -n 's/.*(\([0-9]*\) bytes)$/\1/p')" \
    "$(printf 'wc -c < /home/player/fogbank-logs/db/%s\n' "$file" | on_node bastion root)"
same "download-log: its first line the server's" \
    "$(printf 'head -n 1 /var/log/postgresql/%s\n' "$file" | on_node db root)" \
    "$(printf 'head -n 1 /home/player/fogbank-logs/db/%s\n' "$file" | on_node bastion root)"
out=$(python3 - "$REPO" "$SCN" "$PG" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from tools.gm import managed, provider, requests
p = provider.Provider(sys.argv[2], sys.argv[3])
request = requests.Request("fogbank", "live-download", "download-log",
                           {"server": "db", "file": "../../../etc/passwd"}, "cli",
                           "2026-11-26T00:00:00Z", "node")
try:
    o = managed.download_log(p.context("db"), request)
    print(f"{o.outcome}: {o.message}")
except requests.Refusal as exc:
    print(f"refused: {exc}")
PY
)
same "download-log: a file off the list refused" "refused: ../../../etc/passwd is not a log file of db" "$out"

$GMCTL provider status "$SCN" --playground "$PG" | sed -n '/provider:/,$p'

# --- teardown ---------------------------------------------------------------------------
info "gmctl teardown"
if $GMCTL teardown "$SCN" --playground "$PG" --reason "managed stack test"; then
    deployed=no
    pass "teardown"
else
    fail "teardown"
fi
same "teardown: no unit of the game is left" "" \
    "$(systemctl --user list-unit-files --no-legend "dbagm-${GAME}_*"; \
       ls "${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user" | grep "^dbagm-${GAME}_")"
same "teardown: nothing labelled is left" "" "$(labelled)"

if [ "$failures" -eq 0 ]; then
    echo "managed-stack-test: all checks passed (game $GAME)"
else
    echo "managed-stack-test: $failures check(s) failed (game $GAME)"
    exit 1
fi
