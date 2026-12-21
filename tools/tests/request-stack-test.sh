#!/bin/sh
# Stack test of the players' request path (v1.1 build plan, chunk 8; master
# spec 8.2 to 8.5; spec D683, D684, D707, D712; capture W2 §4 to §6).
#
# On a throwaway copy of fixture-fogbank renamed v11test-request (its game
# id v11test-request-<6>, its bastion's SSH published on 22624, never 2222;
# its web front on 8080, which the format requires, so host port 8080 must
# be free), db's log collector on: fit -> render -> deploy -> load-data ->
# inject; then, before the hand-over, the GM's requests:
#   - `gmctl provider apply` (archive std.s -> std.m) and `gmctl provider
#     params` of one setting (db work_mem): in /run/fogbank/state.json,
#     `fogbank events` and the Events page as a `console` resize and
#     set-param, with no `gm` anywhere in them, while the events file
#     keeps `gm`;
#   - a player's request refused: requests open at the hand-over;
# then the hand-over, recorded straight into state.yaml (its check and
# snapshot are other tests' matter) and, as `player` over SSH and through
# the console's forms, against the running provider:
#   - `fogbank resize archive std.s`: submitted, then its outcome, exit 0;
#   - a form resize back to std.m: its page "submitted", then the outcome;
#     its Events row the same as the GM's apply's, the request id and time
#     aside;
#   - `fogbank reboot archive`; `fogbank set-param db work_mem 8MB`; a
#     refused one (fsync), exit 1; a form set-param and enable-extension;
#     `fogbank logs db --download <file>`: the file in ~/fogbank-logs/db/;
# then teardown, which leaves no unit and nothing labelled.
#
# Needs: a swarm manager on the local engine; the images
# 127.0.0.1:5000/dbagm/postgres:0.9.0 and 127.0.0.1:5000/dbagm/bastion:0.11.0
# built locally; the user's systemd manager; an OpenSSH client and curl.
# About ten minutes. Run under the Docker lock:
#   flock /tmp/dbagm-docker.lock systemd-inhibit --what=sleep:idle:handle-lid-switch \
#       sh tools/tests/request-stack-test.sh
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
GMCTL="python3 $REPO/tools/gmctl"
PG=stack
NAME=v11test-request
IMAGES="127.0.0.1:5000/dbagm/postgres:0.9.0 127.0.0.1:5000/dbagm/bastion:0.11.0"
LABELS="com.docker.stack.namespace dbagm.game dbagm.snapshot"
KINDS="service network volume config secret"
SSH_PORT=22624
WEB_PORT=8080
URL=http://127.0.0.1:$WEB_PORT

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

tmp=$(mktemp -d "${TMPDIR:-/tmp}/gmctl-request.XXXXXX")
SCN=$tmp/$NAME
LDIR=$SCN/local/$PG
GAME=
deployed=no

cleanup() {
    set +e
    if [ "$deployed" = yes ]; then
        info "cleanup: gmctl teardown"
        $GMCTL teardown "$SCN" --playground "$PG" --reason "request stack test cleanup"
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
# db's logs, for the download (the fixture's seed leaves the collector off)
printf "logging_collector = on\nlog_directory = '/var/log/postgresql'\n%s\n" \
    "log_filename = 'postgresql-%Y-%m-%d_%H%M%S.log'" >> "$SCN/nodes/db/postgresql.conf"
grep -q "^id: $NAME\$" "$SCN/scenario.yaml" && grep -q "default: $SSH_PORT}" "$SCN/scenario.yaml" \
    || { echo "the fixture's copy was not renamed or its port moved" >&2; exit 1; }

# The game's helpers --------------------------------------------------------
SSH_OPTS="-p $SSH_PORT -o UserKnownHostsFile=$tmp/known_hosts -o StrictHostKeyChecking=accept-new -o LogLevel=ERROR -o ConnectTimeout=10 -o BatchMode=yes -o PubkeyAuthentication=no -o IdentityAgent=none -o IdentitiesOnly=yes"
pb() {         # pb <command>: on the bastion as player, over SSH, as the players log in
    timeout 150 ssh $SSH_OPTS player@127.0.0.1 "$@" </dev/null
}
on_node() {    # on_node <node> <user>: the script on stdin, run in the node
    $GMCTL exec "$SCN" --playground "$PG" --node "$1" --user "$2"
}
state() { printf 'cat /run/fogbank/state.json\n' | on_node bastion root; }
web() {        # web <curl options...>: status code; headers in $tmp/h, body in $tmp/b
    curl -s -m 10 -D "$tmp/h" -o "$tmp/b" -w '%{http_code}' "$@" 2>/dev/null
}
gm_ids() {     # gm_ids: the events file's request ids of origin gm, in order
    python3 - "$LDIR/provider-events.yaml" <<'PY'
import json, sys
for line in open(sys.argv[1], encoding="utf-8"):
    e = json.loads(line[2:])
    if e["event"] == "request" and e["origin"] == "gm":
        print(e["request"], e["verb"])
PY
}
row_what() {   # row_what <request id>: the Events page's What cell of its request row
    web "$URL/console/events" >/dev/null
    grep -F "<td>request</td><td><code>$1</code></td>" "$tmp/b" | grep -o '<td>[^<]*</td></tr>$' | head -n 1
}
form() {       # form <field=value...>: POST to /console/request; prints the request's page path
    set -- $(for f in "$@"; do printf -- '--data-urlencode %s ' "$f"; done)
    code=$(web -X POST "$@" "$URL/console/request")
    [ "$code" = 303 ] || { echo "form: $code $(grep -o '<p class="outcome">.*</p>' "$tmp/b")" >&2; return 1; }
    sed -n 's/^Location: *\([^[:space:]]*\).*/\1/ip' "$tmp/h"
}
page_outcome() {  # page_outcome <path>: the page's outcome line, once it is no longer "submitted" (3 min)
    i=0
    while [ "$i" -lt 90 ]; do
        web "$URL$1" >/dev/null
        o=$(sed -n 's/^<p class="outcome">\(.*\)<\/p>$/\1/p' "$tmp/b")
        [ "$o" != submitted ] && [ -n "$o" ] && { printf '%s' "$o"; return 0; }
        i=$((i + 1)); sleep 2
    done
    printf 'still: %s' "$o"
}

# --- the game -------------------------------------------------------------
info "gmctl fit, render"
$GMCTL fit "$SCN" --playground "$PG" --cpu 2 --memory 4G --disk 20G >/dev/null
GAME=$(sed -n 's/^game_id: *//p' "$LDIR/implementation.yaml")
case $GAME in "$NAME"-*) ;; *) echo "game id $GAME is not $NAME-*" >&2; exit 1 ;; esac
info "game id $GAME"
$GMCTL render "$SCN" --playground "$PG" >/dev/null
[ -z "$(labelled)" ] || { echo "objects of game $GAME already exist" >&2; exit 1; }
info "gmctl deploy"
deployed=yes
$GMCTL deploy "$SCN" --playground "$PG" >/dev/null || { fail "deploy"; exit 1; }
i=0
until $GMCTL provider status "$SCN" --playground "$PG" | grep -q '^  provider: running'; do
    i=$((i + 1)); [ "$i" -lt 30 ] || { fail "the provider's loop never ran"; exit 1; }; sleep 2
done
pass "deployed, the provider running"
set +e
$GMCTL load-data "$SCN" --playground "$PG" >/dev/null; same "load-data: exit 0" 0 "$?"
$GMCTL inject "$SCN" --playground "$PG" >/dev/null; same "inject: exit 0" 0 "$?"

# --- the GM's requests before the hand-over (spec D712) ----------------------------
info "gmctl provider apply archive std.m, provider params db work_mem 4MB"
out=$($GMCTL provider apply "$SCN" --playground "$PG" archive std.m); rc=$?
same "apply: done" "0 done: resized from std.s to std.m" "$rc ${out#*: }"
printf 'work_mem: 4MB\n' > "$tmp/params.yaml"
out=$($GMCTL provider params "$SCN" --playground "$PG" db "$tmp/params.yaml"); rc=$?
same "params of one setting: set-param's outcome" "0 done: work_mem set to 4MB" "$rc ${out#*: }"
gm_ids > "$tmp/gm-ids"
APPLY=$(awk '$2 == "resize" { id = $1 } END { print id }' "$tmp/gm-ids")
PARAMS=$(awk '$2 == "params" { id = $1 } END { print id }' "$tmp/gm-ids")
same "the events file keeps origin gm for both" yes "$([ -n "$APPLY" ] && [ -n "$PARAMS" ] && echo yes)"
i=0
until state | grep -qF "\"request\": \"$PARAMS\", \"verb\": \"set-param\""; do
    i=$((i + 1)); [ "$i" -lt 30 ] || break; sleep 2
done
state > "$tmp/state.json"
same "state.json: no gm anywhere, the apply and the params as console's resize and set-param" ok \
    "$(python3 - "$tmp/state.json" "$APPLY" "$PARAMS" <<'PY'
import json, sys
state = json.load(open(sys.argv[1], encoding="utf-8"))
def values(v):
    if isinstance(v, dict):
        for x in v.values():
            yield from values(x)
    elif isinstance(v, list):
        for x in v:
            yield from values(x)
    else:
        yield v
assert "gm" not in set(values(state)), "a gm value"
by = {}
for e in state["events"]:
    if e["request"] in sys.argv[2:]:
        by.setdefault(e["request"], []).append(e)
apply, params = by[sys.argv[2]], by[sys.argv[3]]
assert [(e["event"], e["verb"], e["origin"]) for e in apply] == \
    [("request", "resize", "console"), ("outcome", "resize", "console")], apply
assert apply[0]["args"] == {"server": "archive", "type": "std.m"}, apply
assert [(e["event"], e["verb"], e["origin"]) for e in params] == \
    [("request", "set-param", "console"), ("outcome", "set-param", "console")], params
assert list(params[0]["args"].items()) == [("server", "db"), ("setting", "work_mem"), ("value", "4MB")], params
print("ok")
PY
)"
out=$(pb fogbank events)
same "fogbank events: the apply as a console resize, no origin gm" yes \
    "$(printf '%s\n' "$out" | grep -F "$APPLY" | grep -qF 'resize type std.m (origin console)' \
       && printf '%s\n' "$out" | grep -F "$PARAMS" | grep -qF 'set-param setting work_mem value 4MB (origin console)' \
       && ! printf '%s\n' "$out" | grep -q 'origin gm' && echo yes)"
i=0
until web "$URL/console/events" >/dev/null && grep -qF "<code>$PARAMS</code>" "$tmp/b"; do
    i=$((i + 1)); [ "$i" -lt 30 ] || break; sleep 2
done
GM_ROW=$(row_what "$APPLY")
same "the Events page: the apply's row a console resize" '<td>resize type std.m (origin console)</td></tr>' "$GM_ROW"
same "the Events page: no gm" yes "$(! grep -q 'origin gm' "$tmp/b" && echo yes)"
out=$(pb fogbank reboot archive 2>&1); rc=$?
same "before the hand-over, a player's request: refused, exit 1" \
    "1 refused: requests open at the hand-over" "$rc $(printf '%s\n' "$out" | sed -n 2p)"

# --- the hand-over; the players' requests ------------------------------------------
python3 - "$REPO" "$LDIR" <<'PY'
import datetime, pathlib, sys
sys.path.insert(0, sys.argv[1])
from tools.gm import localimpl
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
localimpl.update_state(pathlib.Path(sys.argv[2]), lambda st: localimpl.enter_stage(st, "handed-over", now))
PY
same "the hand-over recorded (stage handed-over)" handed-over \
    "$(sed -n 's/^stage: *//p' "$LDIR/state.yaml")"
i=0
until state | grep -q '"accepting": true'; do
    i=$((i + 1)); [ "$i" -lt 30 ] || break; sleep 2
done
info "fogbank resize archive std.s (CLI, over SSH)"
out=$(pb fogbank resize archive std.s 2>&1); rc=$?
info "$(printf '%s' "$out" | tr '\n' '|')"
same "CLI resize: submitted, then its outcome, exit 0" "0 yes|done: resized from std.m to std.s" \
    "$rc $(printf '%s\n' "$out" | sed -n 1p | grep -q '^submitted: request [0-9]\{8\}T[0-9]\{6\}Z-[0-9a-f]\{6\}$' && echo yes)|$(printf '%s\n' "$out" | sed -n 2p)"
info "form: resize archive std.m"
loc=$(form kind=fogbank verb=resize server=archive type=std.m)
FORM_ID=${loc##*id=}
same "form resize: done on its page" "done: resized from std.s to std.m" "$(page_outcome "$loc")"
same "form resize: its Events row the same as the GM's apply's" "$GM_ROW" "$(row_what "$FORM_ID")"
out=$(pb fogbank reboot archive 2>&1); rc=$?
same "CLI reboot: done" "0 done: rebooted" "$rc $(printf '%s\n' "$out" | sed -n 2p)"
out=$(pb fogbank set-param db work_mem 8MB 2>&1); rc=$?
same "CLI set-param: done" "0 done: work_mem set to 8MB" "$rc $(printf '%s\n' "$out" | sed -n 2p)"
out=$(pb fogbank set-param db fsync off 2>&1); rc=$?
same "CLI set-param refused: exit 1" "1 refused: fsync is not modifiable" "$rc $(printf '%s\n' "$out" | sed -n 2p)"
loc=$(form kind=fogbank verb=set-param server=db setting=work_mem value=16MB)
same "form set-param: done" "done: work_mem set to 16MB" "$(page_outcome "$loc")"
same "work_mem is 16MB on db" 16MB \
    "$(printf '%s\n' "psql -XAtq -c 'SHOW work_mem'" | on_node db postgres)"
loc=$(form kind=fogbank verb=set-param server=db setting=track_functions value=pl)
same "form set-param track_functions: done" "done: track_functions set to pl" "$(page_outcome "$loc")"
loc=$(form kind=fogbank verb=enable-extension server=db extension=pgstattuple database=)
# (db still pending the reboot f4 planted: managed.py says so)
same "form enable-extension: done" "done: pgstattuple enabled, pending reboot" "$(page_outcome "$loc")"
logs=
for _ in 1 2 3 4 5 6 7 8 9 10 11 12; do
    logs=$(state | python3 -c '
import json, sys
s = json.load(sys.stdin)
db = next(v for v in s["servers"] if v["name"] == "db")
print(" ".join(e["file"] for e in (db.get("managed") or {}).get("logs") or []))')
    [ -n "$logs" ] && break
    sleep 5
done
file=${logs%% *}
info "log files listed: $logs"
out=$(pb fogbank logs db --download "$file" 2>&1); rc=$?
same "CLI logs --download: done" "0 yes" \
    "$rc $(printf '%s\n' "$out" | sed -n 2p | grep -q "^done: downloaded to ~/fogbank-logs/db/$file" && echo yes)"
same "the log file in ~/fogbank-logs/db/, player's" "player" \
    "$(pb stat -c %U "fogbank-logs/db/$file" 2>&1)"
same "the spool empty, every request claimed" "" \
    "$(printf 'ls -A /var/spool/fogbank/requests /var/spool/fogbank/processing | grep -v -e "^/" -e "^$"\n' | on_node bastion root)"
state > "$tmp/state.json"
same "the state after the players' requests: still no gm" yes \
    "$(! grep -q '"gm"' "$tmp/state.json" && echo yes)"
$GMCTL provider status "$SCN" --playground "$PG" | sed -n '/provider:/,$p'

# --- teardown ---------------------------------------------------------------------------
info "gmctl teardown"
if $GMCTL teardown "$SCN" --playground "$PG" --reason "request stack test"; then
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
    echo "request-stack-test: all checks passed (game $GAME)"
else
    echo "request-stack-test: $failures check(s) failed (game $GAME)"
    exit 1
fi
