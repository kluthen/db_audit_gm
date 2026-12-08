#!/bin/sh
# Fake-aged deploy of a game with a managed server (v1.1 build plan, chunk
# 7; master spec 6.9, 7.2; spec D691, D694): on a throwaway copy of
# tools/tests/fixtures/fixture-fill renamed v11test-fill-managed (its
# bastion's SSH on 22624, never 2222; its web front on 8080), db made a
# managed-db server (std.l; pg_cron out of its seed and its data, the
# managed mode having no pg_cron), then
#   gmctl fit -> render --aging fake --handover H --test-tail-floor <cap>
#   -> deploy -> load-data -> inject -> fill -> clean-restart at the anchor
#   -> start-load -> at H: check --handover-check -> snapshot
#   -> status --set handed-over -> teardown;
# and reads:
#   - load-data: admin owns shop, holds shop, shop_app and shop_reports;
#   - the fill: its naptime a GM-marked line of db's include while it
#     runs (sampled), never shown in the state file's parameter set; the
#     fill and the clean-restart ok; no ALTER SYSTEM statement in db's
#     logs before the restart removes them, postgresql.auto.conf empty;
#   - after the hand-over: no GM-marked line in the include, the naptime
#     back at the set's (PostgreSQL's) value.
# Under 30 minutes with the deployment. Needs a swarm manager, the images
# of run-short-test.sh but pgbouncer's and the schedulers' as there, and
# the user's systemd manager. Run under the Docker lock:
#   flock /tmp/dbagm-docker.lock systemd-inhibit --what=sleep:idle:handle-lid-switch \
#       sh tools/tests/managed-fill-test.sh
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
GMCTL="python3 $REPO/tools/gmctl"
PG=stack
NAME=v11test-fill-managed
IMAGES="127.0.0.1:5000/dbagm/bastion:0.10.0 127.0.0.1:5000/dbagm/postgres:0.8.0"
IMAGES="$IMAGES 127.0.0.1:5000/dbagm/pgbouncer:0.1.2 127.0.0.1:5000/dbagm/scheduler:0.5.0"
IMAGES="$IMAGES 127.0.0.1:5000/dbagm/prometheus:0.2.3 127.0.0.1:5000/dbagm/postgres-exporter:0.2.2"
LABELS="com.docker.stack.namespace dbagm.game dbagm.snapshot"
KINDS="service network volume config secret"
SSH_PORT=22624
WEB_PORT=8080
INCLUDE=/etc/fogbank/params.conf
FILL_BUDGET=${FILL_BUDGET:-13}   # minutes the deploy, load-data and the fill need at least
started=$(date +%s)

failures=0
pass() { printf 'PASS  %s\n' "$*"; }
fail() { printf 'FAIL  %s\n' "$*"; failures=$((failures + 1)); }
info() { printf '....  %s\n' "$*"; }
same() {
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
    docker image inspect "$image" >/dev/null 2>&1 || { echo "image $image not built" >&2; exit 2; }
done
if ss -ltnH | awk '{print $4}' | grep -Eq ":($SSH_PORT|$WEB_PORT)\$"; then
    echo "host port $SSH_PORT or $WEB_PORT is in use (a live game?)" >&2; exit 2
fi

tmp=$(mktemp -d "${TMPDIR:-/tmp}/gmctl-managed-fill.XXXXXX")
SCN=$tmp/$NAME
LDIR=$SCN/local/$PG
GAME=
deployed=no
sampler=
cleanup() {
    set +e
    [ -z "$sampler" ] || kill "$sampler" 2>/dev/null
    if [ "$deployed" = yes ]; then
        info "cleanup: gmctl teardown"
        $GMCTL teardown "$SCN" --playground "$PG" --reason "managed fill test cleanup" >/dev/null
        left=$(labelled)
        [ -z "$left" ] || echo "WARNING: objects of game $GAME left behind: $left"
    fi
    rm -rf "${tmp:?}"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

FIX=$REPO/tools/tests/fixtures
cp -R "$FIX/fixture-fill" "$SCN"
rm -f "$SCN/run-short-test.sh" "$SCN/run-history-test.sh"
python3 - "$SCN" "$NAME" "$SSH_PORT" <<'PY'
import re, sys
scn, name, port = sys.argv[1:]
def edit(rel, pairs):
    path = f"{scn}/{rel}"
    text = open(path).read()
    for old, new in pairs:
        assert text.count(old) == 1, (rel, old)
        text = text.replace(old, new)
    open(path, "w").write(text)
provider = ("provider:\n  account: Tarnbeck Outdoor\n  budget:\n    monthly: 300\n"
            "    currency: \"€\"\n  price_scale: 1\n  period_start: \"2026-11-01\"\n\n")
db_resources = ("    resources:\n      limits:\n        cpu: 1\n        memory: 1G\n"
                "      reservations:\n        cpu: 0.5\n        memory: 512M\n"
                "        disk: 2.25G\n    published_ports: []\n    seed_files:\n"
                "      postgresql.conf: nodes/db/postgresql.conf\n")
db_provider = ("    provider:\n      kind: managed-db\n      type: std.l\n"
               "      storage:\n        size: 5G\n        class: standard\n"
               "      parameters:\n        set:\n          shared_buffers: \"{memory}/8\"\n"
               "          work_mem: 4MB\n      extensions: [pg_stat_statements]\n"
               "    published_ports: []\n    seed_files:\n"
               "      postgresql.conf: nodes/db/postgresql.conf\n")
edit("scenario.yaml", [("id: fixture-fill\n", f"id: {name}\n"),
                       ("{port: 22, default: 2222}", f"{{port: 22, default: {port}}}"),
                       ("\nnetworks:\n", "\n" + provider + "networks:\n"),
                       (db_resources, db_provider)])
edit("gm/answer-key.yaml", [("  id: fixture-fill\n", f"  id: {name}\n")])
edit("nodes/db/postgresql.conf", [
    ("shared_preload_libraries = 'pg_stat_statements,pg_cron'\n",
     "shared_preload_libraries = 'pg_stat_statements'\n"),
    ("cron.database_name = 'shop'\n", ""), ("cron.use_background_workers = on\n", ""),
    ("cron.log_run = on\n", "")])
path = f"{scn}/data/db.sql"
text = open(path).read()
cut = text.index("-- --- pg_cron")
open(path, "w").write(text[:cut])
PY
grep -q "^id: $NAME\$" "$SCN/scenario.yaml" && ! grep -v '^#' "$SCN/nodes/db/postgresql.conf" \
    | grep -qi 'cron' && ! grep -v '^--' "$SCN/data/db.sql" | grep -q 'pg_cron' \
    && grep -q 'kind: managed-db' "$SCN/scenario.yaml" \
    || { echo "the fixture's copy was not made managed" >&2; exit 1; }

ctr() { docker ps -q --filter "label=com.docker.swarm.service.name=${GAME}_$1" | head -n 1; }
dbsql() { docker exec -u postgres "$(ctr db)" psql -XAtq -d "$1" -c "$2"; }
include() { docker exec "$(ctr db)" cat "$INCLUDE"; }
gm_lines() { include | grep -c '  # gm: ' || true; }
stval() { python3 -c 'import sys, yaml
d = yaml.safe_load(open(sys.argv[1]))
for k in sys.argv[2].split("."):
    d = (d or {}).get(k) if isinstance(d, dict) else None
print("" if d is None else d)' "$LDIR/state.yaml" "$1"; }
state_set() {   # the state file's db parameter names, comma-joined
    docker exec "$(ctr bastion)" cat /run/fogbank/state.json | python3 -c '
import json, sys
s = json.load(sys.stdin)
db = next(v for v in s["servers"] if v["name"] == "db")
print(",".join(p["name"] for p in (db.get("managed") or {}).get("parameters") or []))'
}

# --- the timeline: H the next whole hour (render's rule), waited for here,
# the hand-over being part of the test: H from FILL_BUDGET + 2 to 25
# minutes ahead, the anchor two minutes before it, the tail capped to them
now=$(date +%s)
h=$(( (now + 3599) / 3600 * 3600 ))
ahead=$(( (h - now) / 60 ))
if [ "$ahead" -lt $(( FILL_BUDGET + 2 )) ] || [ "$ahead" -gt 25 ]; then
    echo "the next whole hour is $ahead minutes away: start between $(( 60 - 25 )) and" \
         "$(( 60 - FILL_BUDGET - 2 )) minutes past an hour" >&2
    exit 2
fi
anchor=$(( h - 120 ))
TAIL=2m
HANDOVER=$(date -u -d "@$h" +%Y-%m-%dT%H:%MZ)
ANCHOR=$(date -u -d "@$anchor" +%Y-%m-%dT%H:%M:%SZ)
info "hand-over $HANDOVER, tail $TAIL, anchor $ANCHOR"

# --- set-up -----------------------------------------------------------------
$GMCTL fit "$SCN" --playground "$PG" --cpu 2 --memory 4G --disk 10G >/dev/null \
    && pass "fit" || { fail "fit"; exit 1; }
GAME=$(sed -n 's/^game_id: *//p' "$LDIR/implementation.yaml")
case $GAME in "$NAME"-*) ;; *) echo "game id $GAME is not $NAME-*" >&2; exit 1 ;; esac
info "game id $GAME"
$GMCTL render "$SCN" --playground "$PG" --handover "$HANDOVER" --aging fake \
    --test-tail-floor "$TAIL" > "$tmp/render.out" || { fail "render --aging fake"; exit 1; }
pass "render --aging fake"
[ -z "${PREPARE_ONLY:-}" ] || exit 0     # the copy's fit and render only, no Docker object
[ -z "$(labelled)" ] || { echo "objects of game $GAME already exist" >&2; exit 1; }
deployed=yes
$GMCTL deploy "$SCN" --playground "$PG" >/dev/null || { fail "deploy"; exit 1; }
pass "deploy"
set +e
info "db's include after deploy:"; include | sed 's/^/        /'
$GMCTL load-data "$SCN" --playground "$PG" > "$tmp/load.out" || {
    fail "load-data"; cat "$tmp/load.out"; exit 1; }
pass "load-data"
grep 'admin owns' "$tmp/load.out"
same "load-data: admin owns shop" admin \
    "$(dbsql postgres "SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = 'shop'")"
same "load-data: admin holds the data roles" "shop,shop_app,shop_reports" \
    "$(dbsql postgres "SELECT string_agg(r.rolname, ',' ORDER BY r.rolname) FROM pg_auth_members m \
JOIN pg_roles r ON r.oid = m.roleid WHERE m.member = 'admin'::regrole AND m.admin_option \
AND r.rolname LIKE 'shop%'")"
$GMCTL inject "$SCN" --playground "$PG" >/dev/null || { fail "inject"; exit 1; }
pass "inject"
auto_before=$(docker exec "$(ctr db)" sh -c 'grep -v "^#" "$PGDATA/postgresql.auto.conf" 2>/dev/null' | wc -l)

# --- the fill, its include sampled every 5 s -----------------------------------
( while :; do
      n=$(gm_lines); nap=$(dbsql postgres 'SHOW autovacuum_naptime' 2>/dev/null)
      set_names=$(state_set 2>/dev/null)
      echo "$n $nap $set_names" >> "$tmp/samples"
      sleep 5
  done ) &
sampler=$!
t=$(date +%s)
if $GMCTL fill "$SCN" --playground "$PG" > "$tmp/fill.out" 2> "$tmp/fill.err"; then
    pass "fill ($(( $(date +%s) - t )) s)"
else
    fail "fill"; tail -n 30 "$tmp/fill.err"
fi
kill "$sampler"; sampler=
same "fill: outcome ok" ok "$(stval fill.outcome)"
same "fill: its naptime a GM-marked line while it ran" yes \
    "$(awk '$1 > 0' "$tmp/samples" | grep -q . && echo yes)"
info "samples with the line: $(awk '$1 > 0' "$tmp/samples" | sort | uniq -c | head -3)"
same "fill: the GM's line never in the state file's set" "" \
    "$(awk '$1 > 0 && $3 ~ /autovacuum_naptime/' "$tmp/samples")"
same "fill: the GM's lines removed at its end" 0 "$(gm_lines)"
same "no ALTER SYSTEM in db's logs" 0 \
    "$(docker exec "$(ctr db)" sh -c 'cat /var/log/postgresql/*.log 2>/dev/null' | grep -ci 'alter system' || true)"
same "postgresql.auto.conf: nothing added" "$auto_before" \
    "$(docker exec "$(ctr db)" sh -c 'grep -v "^#" "$PGDATA/postgresql.auto.conf" 2>/dev/null' | wc -l)"
same "allow_alter_system still off" off "$(dbsql postgres 'SHOW allow_alter_system')"

wait_s=$(( anchor - $(date +%s) + 1 ))
[ "$wait_s" -le 0 ] || { info "waiting $wait_s s for the anchor $ANCHOR"; sleep "$wait_s"; }
if $GMCTL clean-restart "$SCN" --playground "$PG" > "$tmp/restart.out" 2>&1; then
    pass "clean-restart"
else
    fail "clean-restart"; tail -n 30 "$tmp/restart.out"; exit 1
fi
same "clean-restart: outcome ok" ok "$(stval clean_restart.outcome)"
$GMCTL start-load "$SCN" --playground "$PG" > "$tmp/start.out" 2>&1 \
    && pass "start-load" || { fail "start-load"; cat "$tmp/start.out"; exit 1; }

# --- the hand-over ----------------------------------------------------------------
wait_s=$(( h - $(date +%s) + 60 ))     # the earliest hand-over: H and the restart's seconds
[ "$wait_s" -le 0 ] || { info "waiting $wait_s s for the hand-over $HANDOVER"; sleep "$wait_s"; }
$GMCTL check "$SCN" --playground "$PG" --handover-check > "$tmp/check.out" 2>&1
info "handover-check exit $?: $(tail -n 3 "$tmp/check.out" | tr '\n' ' ')"
$GMCTL snapshot "$SCN" --playground "$PG" > "$tmp/snap.out" 2>&1
info "snapshot exit $?: $(tail -n 2 "$tmp/snap.out" | tr '\n' ' ')"
if $GMCTL status "$SCN" --playground "$PG" --set handed-over > "$tmp/ho.out" 2>&1; then
    pass "status --set handed-over"
else
    fail "status --set handed-over"; cat "$tmp/ho.out"
fi
same "after the hand-over: stage handed-over" handed-over "$(stval stage)"
same "after the hand-over: no GM-marked line in db's include" 0 "$(gm_lines)"
same "after the hand-over: the naptime PostgreSQL's" 1min "$(dbsql postgres 'SHOW autovacuum_naptime')"
info "db's include after the hand-over:"; include | sed 's/^/        /'

# --- teardown -------------------------------------------------------------
if $GMCTL teardown "$SCN" --playground "$PG" --reason "managed fill test" >/dev/null; then
    deployed=no; pass "teardown"
else
    fail "teardown"
fi
same "teardown: nothing labelled with $GAME left" "" "$(labelled)"
total=$(( $(date +%s) - started ))
info "the test: $total s"
[ "$total" -lt 1800 ] && pass "under 30 minutes ($total s)" || fail "over 30 minutes ($total s)"
if [ "$failures" -eq 0 ]; then
    echo "managed-fill-test: all checks passed (game $GAME)"
else
    echo "managed-fill-test: $failures check(s) failed (game $GAME)"
    exit 1
fi
