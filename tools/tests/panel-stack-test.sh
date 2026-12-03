#!/bin/sh
# Stack test of the control panel's loop (v1.2 build plan, chunk 5; master
# spec 6.4, 6.6, 6.7, 7.5; capture W2 §8 to §13 of
# specs/versions/v1.2/panel-interfaces.md).
#
# On a throwaway copy of fixture-panel renamed v12test-panel (its game id
# v12test-panel-<6>, its bastion's SSH published on 22626, never 2222; its
# web front on 8080, which the format requires, so host port 8080 must be
# free), with a scheduled handout at handover+1m and cutover-stop's
# valid_when check answering "not ready": fit -> render -> deploy (the
# panel's unit installed and running) -> load-data -> inject -> start-load;
# then, through `gm-panel-press` and the spool, against the running loop:
#   - before the hand-over, a press refused: the panel opens at the hand-over;
#   - the hand-over, recorded straight into state.yaml;
#   - `panel press cutover-freeze` over SSH: accepted, its actions run on the
#     scheduler node producer (`gm-scheduler-control status`: frozen, the
#     held job), its press log events;
#   - the same press again: refused, already pressed, logged;
#   - an early `panel press cutover-stop`: its press event carries the
#     valid_when check's exit 1 and reason, and its action still runs (the
#     node in maintenance, the outage's start marked);
#   - the scheduled handout delivered at its time in ~player, player's, in
#     the state's handouts;
#   - the press latency: ten presses of run-job (producer/sweep) through the
#     form, each timed from the POST to its page's first answer (the
#     acknowledgement), the median printed;
# then teardown, which leaves no unit and nothing labelled.
#
# Needs: a swarm manager on the local engine; the images
# 127.0.0.1:5000/dbagm/bastion:0.10.0, postgres:0.7.0 and scheduler:0.5.0
# built locally; the user's systemd manager; an OpenSSH client and curl.
# About ten minutes. Run under the Docker lock:
#   flock /tmp/dbagm-docker.lock systemd-inhibit --what=sleep:idle:handle-lid-switch \
#       sh tools/tests/panel-stack-test.sh
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
GMCTL="python3 $REPO/tools/gmctl"
PG=stack
NAME=v12test-panel
IMAGES="127.0.0.1:5000/dbagm/bastion:0.10.0 127.0.0.1:5000/dbagm/postgres:0.7.0 127.0.0.1:5000/dbagm/scheduler:0.5.0"
LABELS="com.docker.stack.namespace dbagm.game dbagm.snapshot"
KINDS="service network volume config secret"
SSH_PORT=22626
WEB_PORT=8080
URL=http://127.0.0.1:$WEB_PORT
PRESSES=10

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

tmp=$(mktemp -d "${TMPDIR:-/tmp}/gmctl-panel.XXXXXX")
SCN=$tmp/$NAME
LDIR=$SCN/local/$PG
GAME=
deployed=no

cleanup() {
    set +e
    if [ "$deployed" = yes ]; then
        info "cleanup: gmctl teardown"
        $GMCTL teardown "$SCN" --playground "$PG" --reason "panel stack test cleanup"
        left=$(labelled)
        [ -z "$left" ] || echo "WARNING: objects of game $GAME left behind: $left"
    fi
    rm -rf "${tmp:?}"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

cp -R "$REPO/tools/tests/fixtures/fixture-panel" "$SCN"
sed -i "s/^id: fixture-panel\$/id: $NAME/; s/default: 2222}/default: $SSH_PORT}/" \
    "$SCN/scenario.yaml"
sed -i "s/^  id: fixture-panel\$/  id: $NAME/" "$SCN/gm/answer-key.yaml"
grep -q "^id: $NAME\$" "$SCN/scenario.yaml" && grep -q "default: $SSH_PORT}" "$SCN/scenario.yaml" \
    || { echo "the fixture's copy was not renamed or its port moved" >&2; exit 1; }
# a scheduled handout one minute after the hand-over (W1 §5.1)
mkdir -p "$SCN/player/scheduled"
printf '# Revised mapping\n\nThe analysts revised the mapping.\n' > "$SCN/player/scheduled/mapping-v2.md"
cat >> "$SCN/scenario.yaml" <<'EOF'

scheduled:
  handouts:
    - id: mapping-v2
      at: handover+1m
      file: player/scheduled/mapping-v2.md
      name: mapping-v2.md
      announce: "The analysts sent a revised mapping: ~/mapping-v2.md"
EOF
# the producer's login roles, which the fixture (never deployed) leaves out
sed -i 's/^CREATE ROLE shop NOLOGIN;$/&\nCREATE ROLE shop_app LOGIN;\nCREATE ROLE shop_reports LOGIN;/' \
    "$SCN/data/db.sql"
printf 'GRANT SELECT, INSERT ON customers, orders TO shop_app, shop_reports;\n' >> "$SCN/data/db.sql"
grep -q '^CREATE ROLE shop_reports LOGIN;$' "$SCN/data/db.sql" \
    || { echo "the copy's db.sql did not get the producer's roles" >&2; exit 1; }
# cutover-stop's check answers "not yet": an early press (master spec 6.6)
printf '#!/bin/sh\necho "not ready: the target is $PANEL_FROM, pressed $PANEL_BUTTON"\nexit 1\n' \
    > "$SCN/gm/checks/ready.sh"

# The game's helpers --------------------------------------------------------
SSH_OPTS="-p $SSH_PORT -o UserKnownHostsFile=$tmp/known_hosts -o StrictHostKeyChecking=accept-new -o LogLevel=ERROR -o ConnectTimeout=10 -o BatchMode=yes -o PubkeyAuthentication=no -o IdentityAgent=none -o IdentitiesOnly=yes"
pb() {         # pb <command>: on the bastion as player, over SSH, as the players log in
    timeout 150 ssh $SSH_OPTS player@127.0.0.1 "$@" </dev/null
}
on_node() {    # on_node <node> <user>: the script on stdin, run in the node
    $GMCTL exec "$SCN" --playground "$PG" --node "$1" --user "$2"
}
state() { printf 'cat /run/panel/state.json\n' | on_node bastion root; }
control_status() { printf '/usr/local/sbin/gm-scheduler-control status\n' | on_node producer root; }
web() {        # web <curl options...>: status code; headers in $tmp/h, body in $tmp/b
    curl -s -m 10 -D "$tmp/h" -o "$tmp/b" -w '%{http_code}' "$@" 2>/dev/null
}
events() {     # events <request id> [<event>]: the press log's events of a request, one JSON per line
    python3 - "$LDIR/panel-events.yaml" "$@" <<'PY'
import json, sys
for line in open(sys.argv[1], encoding="utf-8"):
    e = json.loads(line[2:])
    if e.get("request") == sys.argv[2] and (len(sys.argv) < 4 or e["event"] == sys.argv[3]):
        print(json.dumps(e, sort_keys=True))
PY
}
last_id() {    # last_id <button>: the newest request id of a button in the press log
    python3 - "$LDIR/panel-events.yaml" "$1" <<'PY'
import json, sys
ids = [json.loads(l[2:])["request"] for l in open(sys.argv[1], encoding="utf-8")
       if json.loads(l[2:]).get("event") == "request" and json.loads(l[2:]).get("button") == sys.argv[2]]
print(ids[-1] if ids else "")
PY
}
completed() {  # completed <request id>: wait (2 min) for its complete event
    i=0
    until [ -n "$(events "$1" complete)" ]; do
        i=$((i + 1)); [ "$i" -lt 120 ] || return 1; sleep 1
    done
}
now_ms() { date +%s%3N; }

# --- the game -------------------------------------------------------------
info "gmctl fit, render"
$GMCTL fit "$SCN" --playground "$PG" --cpu 2 --memory 4G --disk 20G >/dev/null
GAME=$(sed -n 's/^game_id: *//p' "$LDIR/implementation.yaml")
case $GAME in "$NAME"-*) ;; *) echo "game id $GAME is not $NAME-*" >&2; exit 1 ;; esac
info "game id $GAME"
# the planned hand-over: a whole hour past the aging minimum (16h); the
# real one is recorded below, at once (start-load's test override)
HANDOVER=$(date -u -d "@$(( ($(date +%s) / 3600 + 17) * 3600 ))" +%Y-%m-%dT%H:00Z)
$GMCTL render "$SCN" --playground "$PG" --handover "$HANDOVER" >/dev/null
same "render: the panel's initial state written" yes \
    "$([ -s "$LDIR/panel-state.json" ] && grep -q '"source": "render"' "$LDIR/panel-state.json" && echo yes)"
[ -z "$(labelled)" ] || { echo "objects of game $GAME already exist" >&2; exit 1; }
info "gmctl deploy"
deployed=yes
$GMCTL deploy "$SCN" --playground "$PG" >/dev/null || { fail "deploy"; exit 1; }
same "deploy: the panel's unit installed and active" active \
    "$(systemctl --user is-active "dbagm-${GAME}_panel.service")"
i=0
until $GMCTL panel status "$SCN" --playground "$PG" | grep -q '^  loop: running'; do
    i=$((i + 1)); [ "$i" -lt 30 ] || { fail "the panel's loop never ran"; exit 1; }; sleep 2
done
pass "deployed, the panel's loop running"
same "the release folders mounted on producer, root-only" "400 root" \
    "$(printf 'stat -c "%%a %%U" /opt/gm/releases/v2/queries.yaml\n' | on_node producer root)"
set +e
$GMCTL load-data "$SCN" --playground "$PG" >/dev/null || { fail "load-data"; exit 1; }
$GMCTL inject "$SCN" --playground "$PG" >/dev/null || { fail "inject"; exit 1; }
$GMCTL start-load "$SCN" --playground "$PG" --test-aging-minimum 1m >/dev/null \
    || { fail "start-load"; exit 1; }
pass "load-data, inject, start-load"

# --- before the hand-over (spec D771) ---------------------------------------------
out=$(pb panel press run-job producer/sweep 2>&1); rc=$?
same "before the hand-over, a press: refused, exit 1" \
    "1 yes" "$rc $(printf '%s\n' "$out" | grep -q 'not available: the panel opens at the hand-over' && echo yes)"

# --- the hand-over ----------------------------------------------------------------
python3 - "$REPO" "$LDIR" <<'PY'
import datetime, pathlib, sys
sys.path.insert(0, sys.argv[1])
from tools.gm import localimpl
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
localimpl.update_state(pathlib.Path(sys.argv[2]), lambda st: localimpl.enter_stage(st, "handed-over", now))
PY
same "the hand-over recorded (stage handed-over)" handed-over \
    "$(sed -n 's/^stage: *//p' "$LDIR/state.yaml")"
t0=$(date +%s)
until state | grep -q '"accepting":true'; do
    [ $(( $(date +%s) - t0 )) -lt 60 ] || break; sleep 1
done
waited=$(( $(date +%s) - t0 ))
same "the state file opens within a round or two of the hand-over (15 s)" yes \
    "$([ "$waited" -le 15 ] && echo yes || echo "no, ${waited} s")"

# --- an action on the scheduler node ------------------------------------------------
info "panel press cutover-freeze (CLI, over SSH)"
out=$(pb panel press cutover-freeze 2>&1); rc=$?
info "$(printf '%s' "$out" | tr '\n' '|')"
same "cutover-freeze: accepted, exit 0" "0 yes" \
    "$rc $(printf '%s\n' "$out" | grep -q 'Freezing changes since\|Changes frozen since' && echo yes)"
FREEZE=$(last_id cutover-freeze)
completed "$FREEZE" || fail "cutover-freeze never completed"
same "cutover-freeze: its course in the press log" \
    "request outcome press action action action action state complete" \
    "$(events "$FREEZE" | python3 -c 'import json,sys; print(" ".join(json.loads(l)["event"] for l in sys.stdin))')"
same "cutover-freeze: both actions done on producer, then done" "freeze-releases:done:producer pause-jobs:done:producer|done" \
    "$(events "$FREEZE" action | python3 -c '
import json, sys
print(" ".join("%s:%s:%s" % (e["action"], e["status"], ",".join(e["nodes"])) for e in map(json.loads, sys.stdin) if e["status"] != "started"))')|$(events "$FREEZE" complete | python3 -c 'import json,sys; print(json.load(sys.stdin)["status"])')"
st=$(control_status)
same "producer: frozen, close-day held (gm-scheduler-control status)" "frozen yes|held-jobs close-day" \
    "$(printf '%s\n' "$st" | grep '^frozen ')|$(printf '%s\n' "$st" | grep '^held-jobs ')"

# --- a duplicate press ------------------------------------------------------------------
out=$(pb panel press cutover-freeze 2>&1); rc=$?
DUP=$(last_id cutover-freeze)
same "the same press again: refused, already pressed, exit 1" "1 yes" \
    "$rc $(printf '%s\n' "$out" | grep -q 'not available: already pressed' && echo yes)"
same "the duplicate logged refused with its reason" "refused|not available: already pressed" \
    "$(events "$DUP" outcome | python3 -c 'import json,sys; e=json.load(sys.stdin); print(e["outcome"] + "|" + e["message"])')"

# --- an early press, its valid_when ------------------------------------------------------
out=$(pb panel press cutover-stop 2>&1); rc=$?
STOP=$(last_id cutover-stop)
same "cutover-stop: accepted, exit 0" 0 "$rc"
completed "$STOP" || fail "cutover-stop never completed"
same "the early press logged with its valid_when (exit 1, its reason)" \
    '[{"check": "checks/ready.sh", "exit": 1, "on": "db", "reason": "not ready: the target is frozen, pressed cutover-stop"}]' \
    "$(events "$STOP" press | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["valid_when"], sort_keys=True))')"
same "its action ran anyway, the outage's start marked" "maintenance-on:done:start|done" \
    "$(events "$STOP" action | python3 -c '
import json, sys
print(" ".join("%s:%s:%s" % (e["action"], e["status"], e.get("outage")) for e in map(json.loads, sys.stdin) if e["status"] != "started"))')|$(events "$STOP" complete | python3 -c 'import json,sys; print(json.load(sys.stdin)["status"])')"
same "producer in maintenance (hold)" "maintenance hold" "$(control_status | grep '^maintenance ')"
state > "$tmp/state.json"
same "the state file: no valid_when, expected, action name or gm" yes \
    "$(! grep -q -e valid_when -e expected -e not.ready -e freeze-releases -e maintenance-on -e '"gm"' "$tmp/state.json" && echo yes)"

# --- the scheduled handout ----------------------------------------------------------------
i=0
until [ -n "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["handouts"] or "")' "$tmp/state.json")" ]; do
    i=$((i + 1)); [ "$i" -lt 60 ] || break; sleep 3
    state > "$tmp/state.json"
done
same "the handout announced in the state" "mapping-v2.md /home/player/mapping-v2.md" \
    "$(python3 -c 'import json,sys; h=json.load(open(sys.argv[1]))["handouts"]; print(" ".join([h[0]["name"], h[0]["path"]]) if h else "none")' "$tmp/state.json")"
same "the handout in ~player, player's, 0644" "644 player:player # Revised mapping" \
    "$(pb "stat -c '%a %U:%G' mapping-v2.md" 2>&1) $(pb head -n 1 mapping-v2.md 2>&1)"
same "the handout delivered at its time: hand-over + 1 min, within a round or two" yes \
    "$(python3 - "$REPO" "$LDIR" <<'PY'
import datetime, json, pathlib, sys
sys.path.insert(0, sys.argv[1])
from tools.gm import aging, localimpl
ldir = pathlib.Path(sys.argv[2])
handover = aging.handover_instant(localimpl.read_state(ldir))
event = next(json.loads(l[2:]) for l in open(ldir / "panel-events.yaml", encoding="utf-8")
             if json.loads(l[2:])["event"] == "handout")
late = (datetime.datetime.fromisoformat(event["at"]) - handover).total_seconds() - 60
print("yes" if 0 <= late <= 15 else f"no: {late:+.0f} s after its time ({event})")
PY
)"

# --- the press latency: ten presses through the form -----------------------------------------
info "the press latency: $PRESSES presses of run-job producer/sweep through the form"
: > "$tmp/latency"
n=0
while [ "$n" -lt "$PRESSES" ]; do
    t0=$(now_ms)
    code=$(web -X POST --data-urlencode kind=panel --data-urlencode verb=press \
        --data-urlencode button=run-job --data-urlencode choice=producer/sweep "$URL/panel/request")
    loc=$(sed -n 's/^Location: *\([^[:space:]]*\).*/\1/ip' "$tmp/h")
    [ "$code" = 303 ] || { fail "form press $n: $code"; break; }
    o=submitted
    while [ "$o" = submitted ] || [ -z "$o" ]; do
        web "$URL$loc" >/dev/null
        o=$(sed -n 's/^<p class="outcome">\(.*\)<\/p>$/\1/p' "$tmp/b")
        [ $(( $(now_ms) - t0 )) -lt 60000 ] || break
        [ "$o" = submitted ] && sleep 0.1
    done
    t1=$(now_ms)
    echo $((t1 - t0)) >> "$tmp/latency"
    info "press $n: $((t1 - t0)) ms: $o"
    completed "${loc##*id=}" || fail "press $n never completed"
    n=$((n + 1))
done
same "the latency presses: all accepted, then done" "$PRESSES" \
    "$(grep -c '"event": "complete".*"button": "run-job".*"status": "done"' "$LDIR/panel-events.yaml")"
MEDIAN=$(sort -n "$tmp/latency" | awk '{ v[NR] = $1 } END { if (NR % 2) print v[(NR + 1) / 2]; else print int((v[NR / 2] + v[NR / 2 + 1]) / 2) }')
info "press latency, form to acknowledgement: median $MEDIAN ms over $(wc -l < "$tmp/latency") presses ($(sort -n "$tmp/latency" | tr '\n' ' '))"
$GMCTL panel status "$SCN" --playground "$PG"

# --- teardown ---------------------------------------------------------------------------
info "gmctl teardown"
if $GMCTL teardown "$SCN" --playground "$PG" --reason "panel stack test"; then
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
    echo "panel-stack-test: all checks passed (game $GAME; press latency median $MEDIAN ms)"
else
    echo "panel-stack-test: $failures check(s) failed (game $GAME)"
    exit 1
fi
