#!/bin/sh
# Stack test of the Fogbank provider (v1.1 build plan, chunk 5; master spec
# 6.8, 6.9, 6.11, 13; capture W2 §1, §4, §5).
#
# On a throwaway copy of fixture-fogbank renamed v11test-provider (its game
# id v11test-provider-<6>, its bastion's SSH published on 22622, never 2222;
# its web front stays on 8080, which the format requires of every game, so
# host port 8080 must be free): fit -> render -> deploy, which installs and
# starts the provider's user unit; then, through the running loop, GM-side
# requests:
#   - a resize (archive std.s -> std.m): the label, the service's limits and
#     the container's memory.max follow;
#   - an unfit resize (std.2xl, 4 CPUs on a host of 2): refused before
#     anything changes, "insufficient capacity in zone <host>";
#   - a reboot: a new container, the type kept;
#   - drift: a hand-made `docker update` reported by `gmctl provider status`;
#   - the clean-restart time (a measurement, master spec 19): archive at
#     mem.l with shared_buffers 1GB, about 800 MB written and left dirty,
#     rebooted; the time from `rebooting` to `available` in the events,
#     printed against the 120 s health timeout;
#   - a resize that fails its healthcheck (mem.l -> std.m with wal_buffers
#     1500MB, which PostgreSQL zeroes at its start: more than std.m's
#     512 MiB, with no swap (v1.1 master spec 6.3; spec D718, D724), within
#     mem.l's 2 GiB, so the new container is killed out of memory and never healthy
#     while the old type starts again): rolled back to mem.l after 120 s,
#     "failed: rolled back";
#   - the bastion's state file (/run/fogbank/state.json) written by the
#     provider, its servers' types and use; the events file's lines;
# then teardown, which leaves no unit and nothing labelled.
#
# Needs: a swarm manager on the local engine; the images
# 127.0.0.1:5000/dbagm/postgres:0.8.0 and 127.0.0.1:5000/dbagm/bastion:0.11.0
# built locally; the user's systemd manager (systemctl --user). Takes about
# ten minutes. Run under the Docker lock:
#   flock /tmp/dbagm-docker.lock systemd-inhibit --what=sleep:idle:handle-lid-switch \
#       sh tools/tests/provider-stack-test.sh
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
GMCTL="python3 $REPO/tools/gmctl"
PG=stack
NAME=v11test-provider
IMAGES="127.0.0.1:5000/dbagm/postgres:0.8.0 127.0.0.1:5000/dbagm/bastion:0.11.0"
LABELS="com.docker.stack.namespace dbagm.game dbagm.snapshot"
KINDS="service network volume config secret"
SSH_PORT=22622
WEB_PORT=8080      # the format's fixed web front port (model.WEB_FRONT_PORT)
HEALTH_TIMEOUT=120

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

tmp=$(mktemp -d "${TMPDIR:-/tmp}/gmctl-provider.XXXXXX")
SCN=$tmp/$NAME
LDIR=$SCN/local/$PG
GAME=
deployed=no

cleanup() {
    set +e
    if [ "$deployed" = yes ]; then
        info "cleanup: gmctl teardown"
        $GMCTL teardown "$SCN" --playground "$PG" --reason "provider stack test cleanup"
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
grep -q "^id: $NAME\$" "$SCN/scenario.yaml" && grep -q "default: $SSH_PORT}" "$SCN/scenario.yaml" \
    && grep -q "default: $WEB_PORT}" "$SCN/scenario.yaml" \
    || { echo "the fixture's copy was not renamed or its ports not moved" >&2; exit 1; }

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
service() { printf '%s_%s' "$GAME" "$1"; }
label() { docker service inspect --format '{{index .Spec.Labels "fogbank.type"}}' "$(service "$1")"; }
limit_memory() {
    docker service inspect --format '{{.Spec.TaskTemplate.Resources.Limits.MemoryBytes}}' \
        "$(service "$1")"
}
container() { docker ps -q --filter "label=com.docker.swarm.service.name=$(service "$1")"; }
on_node() {    # on_node <node> <user>: the script on stdin, run in the node
    $GMCTL exec "$SCN" --playground "$PG" --node "$1" --user "$2"
}
sql() {        # sql <node> <statement>: psql as postgres, the result unaligned
    printf '%s\n' "psql -XAtq -v ON_ERROR_STOP=1 -c \"$2\"" | on_node "$1" postgres
}
events() { cat "$LDIR/provider-events.yaml"; }
# The seconds between two of a server's status events in the events file,
# the last `from` and the `to` after it.
status_span() {  # status_span <server> <from> <to>
    python3 - "$LDIR/provider-events.yaml" "$1" "$2" "$3" <<'PY'
import datetime, json, sys
path, server, start, end = sys.argv[1:]
lines = [json.loads(l[2:]) for l in open(path) if l.startswith("- ")]
events = [e for e in lines if e["event"] == "status" and e["server"] == server]
began = [i for i, e in enumerate(events) if e["status"] == start][-1]
ended = next(e for e in events[began + 1:] if e["status"] == end)
t = lambda e: datetime.datetime.fromisoformat(e["at"])
print(int((t(ended) - t(events[began])).total_seconds()))
PY
}

# --- the game -------------------------------------------------------------
info "gmctl fit, render"
$GMCTL fit "$SCN" --playground "$PG" --cpu 2 --memory 4G --disk 20G
GAME=$(sed -n 's/^game_id: *//p' "$LDIR/implementation.yaml")
case $GAME in "$NAME"-*) ;; *) echo "game id $GAME is not $NAME-*" >&2; exit 1 ;; esac
info "game id $GAME"
UNIT="dbagm-${GAME}_provider.service"
$GMCTL render "$SCN" --playground "$PG"
[ -z "$(labelled)" ] || { echo "objects of game $GAME already exist" >&2; exit 1; }

info "gmctl deploy"
deployed=yes
$GMCTL deploy "$SCN" --playground "$PG" || { fail "deploy"; exit 1; }
pass "deploy: stack deployed and healthy"

set +e
same "deploy: the provider's unit is active" active "$(systemctl --user is-active "$UNIT")"
same "deploy: and enabled" enabled "$(systemctl --user is-enabled "$UNIT")"
i=0
until $GMCTL provider status "$SCN" --playground "$PG" | grep -q '^  provider: running'; do
    i=$((i + 1)); [ "$i" -lt 30 ] || break; sleep 2
done
same "provider status: the loop is running" yes \
    "$($GMCTL provider status "$SCN" --playground "$PG" | grep -q '^  provider: running' && echo yes)"
same "labels: archive at the scenario's std.s" std.s "$(label archive)"
host=$(python3 -c 'import sys, yaml
print(yaml.safe_load(open(sys.argv[1]))["nodes"]["archive"]["host"])' "$LDIR/implementation.yaml")

# --- a resize ---------------------------------------------------------------
info "resize archive std.s -> std.m"
out=$($GMCTL provider apply "$SCN" --playground "$PG" archive std.m); rc=$?
printf '%s\n' "$out"
same "apply: exit 0" 0 "$rc"
same "apply: done" "done: resized from std.s to std.m" "${out#*: }"
same "resize: the label follows" std.m "$(label archive)"
same "resize: the service's memory limit" 536870912 "$(limit_memory archive)"
same "resize: the container's memory.max" 536870912 \
    "$(printf 'cat /sys/fs/cgroup/memory.max\n' | on_node archive root)"
same "resize: PostgreSQL is up" 1 "$(sql archive 'SELECT 1')"

# --- an unfit resize ------------------------------------------------------------
before=$(container archive)
out=$($GMCTL provider apply "$SCN" --playground "$PG" archive std.2xl); rc=$?
printf '%s\n' "$out"
same "unfit resize: exit 1" 1 "$rc"
same "unfit resize: refused" "refused: insufficient capacity in zone $host" "${out#*: }"
same "unfit resize: the label unchanged" std.m "$(label archive)"
same "unfit resize: the same container" "$before" "$(container archive)"

# --- a reboot -----------------------------------------------------------------
info "reboot archive"
before=$(container archive)
same "reboot: done" "done: rebooted" "$(gm_request reboot '{"server": "archive"}')"
same "reboot: a new container" yes "$([ "$(container archive)" != "$before" ] && echo yes)"
same "reboot: the type kept" std.m "$(label archive)"

# --- drift ----------------------------------------------------------------------
info "drift: docker update --memory 400m on archive's container"
docker update --memory 400m --memory-swap 400m "$(container archive)" >/dev/null
sleep 12
same "drift: reported by provider status" yes "$($GMCTL provider status "$SCN" \
    --playground "$PG" | grep -q 'archive (vm): std.m, available; drift: ' && echo yes)"

# --- the clean-restart time (master spec 19) -----------------------------------------
info "measurement: archive at mem.l, shared_buffers 1GB, about 800 MB dirty, rebooted"
same "resize to mem.l: done" "done: resized from std.m to mem.l" \
    "$(gm_request resize '{"server": "archive", "type": "mem.l"}')"
sql archive "ALTER SYSTEM SET shared_buffers = '1GB'" >/dev/null
sql archive "ALTER SYSTEM SET max_wal_size = '8GB'" >/dev/null
sql archive "ALTER SYSTEM SET checkpoint_timeout = '1h'" >/dev/null
same "reboot to apply them: done" "done: rebooted" "$(gm_request reboot '{"server": "archive"}')"
same "shared_buffers is 1GB" 1GB "$(sql archive 'SHOW shared_buffers')"
# INSERT, not CREATE TABLE AS, whose bulk-write ring would write the pages out
sql archive "CREATE TABLE dirty (id int, filler text)" >/dev/null
sql archive "INSERT INTO dirty SELECT g, repeat(md5(g::text), 12) \
FROM generate_series(1, 2000000) AS g" >/dev/null
dirty=$(sql archive "SELECT pg_size_pretty(count(*) * 8192) FROM pg_buffercache WHERE isdirty" \
    2>/dev/null || echo "unknown (no pg_buffercache)")
info "dirty buffers before the reboot: $dirty; table $(sql archive \
    "SELECT pg_size_pretty(pg_table_size('dirty'))")"
same "measured reboot: done" "done: rebooted" "$(gm_request reboot '{"server": "archive"}')"
seconds=$(status_span archive rebooting available)
info "MEASUREMENT: clean restart of archive at mem.l with shared_buffers 1GB and its table \
dirty: $seconds s from rebooting to available (health timeout $HEALTH_TIMEOUT s)"
same "measurement: within the health timeout" yes \
    "$([ "${seconds:-999}" -lt "$HEALTH_TIMEOUT" ] && echo yes)"
sql archive "DROP TABLE dirty" >/dev/null
sql archive "ALTER SYSTEM RESET shared_buffers" >/dev/null
sql archive "ALTER SYSTEM RESET max_wal_size" >/dev/null
sql archive "ALTER SYSTEM RESET checkpoint_timeout" >/dev/null

# --- a resize that fails its healthcheck -----------------------------------------------
info "rollback: wal_buffers 1500MB, then archive mem.l -> std.m (512 MiB)"
sql archive "ALTER SYSTEM SET wal_buffers = '1500MB'" >/dev/null
began=$(date +%s)
out=$(gm_request resize '{"server": "archive", "type": "std.m"}')
took=$(( $(date +%s) - began ))
same "failing resize: rolled back" "failed: rolled back" "$out"
same "failing resize: waited the health timeout first" yes \
    "$([ "$took" -ge "$HEALTH_TIMEOUT" ] && echo yes)"
same "failing resize: the label back at mem.l" mem.l "$(label archive)"
same "failing resize: the service's memory back at 2 GiB" 2147483648 "$(limit_memory archive)"
same "failing resize: PostgreSQL up again" 1 "$(sql archive 'SELECT 1')"
same "failing resize: the outcome event names the type in force" yes "$(events | \
    grep '"outcome": "failed", "message": "rolled back", "type": "mem.l"' >/dev/null && echo yes)"
sql archive "ALTER SYSTEM RESET wal_buffers" >/dev/null

# --- the state file and the events ---------------------------------------------------------
# Written once a round (5 s) after the events change: up to six rounds.
state_line() {
    printf '%s' "$state" | python3 -c '
import json, sys
s = json.load(sys.stdin)
print(s["source"], *[v["type"] for v in s["servers"]], s["servers"][1]["status"])'
}
for _ in 1 2 3 4 5 6; do
    state=$(printf 'cat /run/fogbank/state.json\n' | on_node bastion root)
    [ "$(state_line)" = "provider mem.m mem.l available" ] && break
    sleep 5
done
same "state file: written by the provider, archive at mem.l, db at mem.m" \
    "provider mem.m mem.l available" "$(state_line)"
same "state file: sampled (use and storage)" yes "$(printf '%s' "$state" | python3 -c '
import json, sys
s = json.load(sys.stdin)
ok = all(v["use"]["hours"] and v["storage"]["used_gib"] is not None for v in s["servers"])
print("yes" if ok and s["use_since"] else "no")')"
same "state file: root 0444" "root 444" \
    "$(printf 'stat -c "%%U %%a" /run/fogbank/state.json\n' | on_node bastion root)"
same "events: one JSON line each, seq from 1" yes "$(python3 - "$LDIR/provider-events.yaml" <<'PY'
import json, sys
lines = [l for l in open(sys.argv[1]).read().splitlines()]
events = [json.loads(l[2:]) for l in lines if l.startswith("- {")]
print("yes" if len(events) == len(lines) and [e["seq"] for e in events]
      == list(range(1, len(events) + 1)) else "no")
PY
)"
$GMCTL status "$SCN" --playground "$PG" | sed -n '/provider:/,$p'

# --- teardown ---------------------------------------------------------------------------
info "gmctl teardown"
if $GMCTL teardown "$SCN" --playground "$PG" --reason "provider stack test"; then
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
    echo "provider-stack-test: all checks passed (game $GAME)"
else
    echo "provider-stack-test: $failures check(s) failed (game $GAME)"
    exit 1
fi
