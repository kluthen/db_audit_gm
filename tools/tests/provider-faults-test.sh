#!/bin/sh
# Live checks of the two provider faults of chunk 9b (v1.1 build plan,
# chunk 9; master spec 10.5, 19; capture W3 §10.4, §10.5; spec D715, D716).
#
# On a throwaway copy of fixture-fogbank renamed v11test-provider-faults
# (its game id v11test-provider-faults-<6>, its bastion's SSH on 22625,
# never 2222; its web front on 8080, which the format requires), with the
# scheduler 0.4.0 server export of tools/tests/fixtures/fogbank-export
# (vm, std.s, no swap; its nightly job, at 02:00 scenario time, builds
# 384 MiB in memory) and the `aging:` a scheduler node requires, which this game never
# runs (no start-load: the program stays idle and runs no job of its own):
#   f2 capacity-undersized-server on export (runner export, expected types
#      std.m and mem.s), f3 cost-oversized-server on db (mem.m, target
#      mem.s);
# fit -> render --handover -> deploy -> load-data -> inject, then
#   - planted: f2 and f3 present;
#   - f3's resolution first, a GM-side resize of db to mem.s: f3 too soon,
#     `remaining=` to the hour's record, while no game hour at mem.s has
#     closed;
#   - f2: the job run once by hand through the GM's exec (master spec 19's
#     recorded test-harness step: the program's own repository, script
#     call and `run` lines, as the service account), killed out of memory
#     at std.s, no `phase=end`, the server's oom_kill up, its container
#     the same; f2 present; a GM-side resize of export to std.m; f2 too
#     soon (no completed run since the type changed); the job by hand
#     again, completed; f2 fixed; export's memory.swap.max 0 at both
#     types (master spec 6.3; spec D718);
#   - once the hour of db's resize has closed and its record is in the
#     usage file: f3 fixed;
# and, v1.4 (build plan chunk 6; master spec 11.2), f5 pg-definer-path-unpinned
# planted on db, the managed server, through the fixture's planted/merge.py
# (its overlay gives db the plpgsql option and the shop's database, the
# domain's schema and module file written into the copy's data/db.sql):
# present; ALTER FUNCTION ... SET search_path = '' (the application's call
# then fails as shop_app): still present; the path pinned with pg_temp last:
# fixed;
# then teardown, which leaves nothing labelled. f1 and f4 stay the
# fixture's own, never planted and never checked here.
#
# Under 30 minutes: it starts only between 35 and 48 minutes past an hour
# (UTC), so db's resize lands before the next whole hour and f3 reads
# fixed a minute after it. Needs: a swarm manager on the local engine;
# the images 127.0.0.1:5000/dbagm/postgres:0.9.0, bastion:0.11.0 and
# scheduler:0.6.0 built locally; the user's systemd manager. Run under the
# Docker lock:
#   flock /tmp/dbagm-docker.lock systemd-inhibit --what=sleep:idle:handle-lid-switch \
#       sh tools/tests/provider-faults-test.sh
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
GMCTL="python3 $REPO/tools/gmctl"
PG=stack
NAME=v11test-provider-faults
IMAGES="127.0.0.1:5000/dbagm/postgres:0.9.0 127.0.0.1:5000/dbagm/bastion:0.11.0"
IMAGES="$IMAGES 127.0.0.1:5000/dbagm/scheduler:0.6.0"
LABELS="com.docker.stack.namespace dbagm.game dbagm.snapshot"
KINDS="service network volume config secret"
SSH_PORT=22625
WEB_PORT=8080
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
for image in $IMAGES; do
    docker image inspect "$image" >/dev/null 2>&1 || { echo "image $image not built" >&2; exit 2; }
done
if ss -ltnH | awk '{print $4}' | grep -Eq ":($SSH_PORT|$WEB_PORT)\$"; then
    echo "host port $SSH_PORT or $WEB_PORT is in use (a live game?)" >&2; exit 2
fi
minute=$(( $(date -u +%s) / 60 % 60 ))
if [ "$minute" -lt 35 ] || [ "$minute" -gt 48 ]; then
    echo "it is $minute minutes past the hour: start between 35 and 48 minutes past an hour," \
         "so db's resize lands before the next whole hour" >&2
    exit 2
fi
HOUR_END=$(( ($(date -u +%s) / 3600 + 1) * 3600 ))

tmp=$(mktemp -d "${TMPDIR:-/tmp}/gmctl-provider-faults.XXXXXX")
SCN=$tmp/$NAME
LDIR=$SCN/local/$PG
GAME=
deployed=no
cleanup() {
    set +e
    if [ "$deployed" = yes ]; then
        info "cleanup: gmctl teardown"
        $GMCTL teardown "$SCN" --playground "$PG" --reason "provider faults test cleanup" >/dev/null
        left=$(labelled)
        [ -z "$left" ] || echo "WARNING: objects of game $GAME left behind: $left"
    fi
    rm -rf "${tmp:?}"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

# --- the copy: fixture-fogbank, export added, f2 and f3 swapped --------------
cp -R "$REPO/tools/tests/fixtures/fixture-fogbank" "$SCN"
python3 "$SCN/planted/merge.py" "$SCN" pg-definer-path-unpinned
rm -rf "${SCN:?}/planted"
mkdir -p "$SCN/data"
{
    cat "$REPO/domains/shop/data/schema.sql"
    printf '\\connect shop\n'
    cat "$REPO/domains/shop/data/plpgsql.sql"
} > "$SCN/data/db.sql"
mkdir -p "$SCN/nodes/export"
cp -R "$REPO/tools/tests/fixtures/fogbank-export/." "$SCN/nodes/export/"
rm -f "$SCN/nodes/export/node.yaml"
python3 - "$SCN" "$REPO/tools/tests/fixtures/fogbank-export/node.yaml" "$NAME" "$SSH_PORT" <<'PY'
import sys
from pathlib import Path
import yaml
sdir, node_file, name, port = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])
sc = yaml.safe_load((sdir / "scenario.yaml").read_text())
sc["id"] = name
sc["nodes"].append(yaml.safe_load(node_file.read_text()))
sc["aging"] = {"minimum": "8h", "handover_at": "14:00"}
sc["designed_for"]["placement"]["export"] = "host-1"
bastion = next(n for n in sc["nodes"] if n["name"] == "bastion")
for p in bastion["published_ports"]:
    if p["port"] == 22:
        p["default"] = port
swap = {"f2": ("capacity-undersized-server", "0.2.0", "export",
               {"type": "std.s", "runner": "export", "job": "nightly-export",
                "key": "export.nightly"}),
        "f3": ("cost-oversized-server", "0.1.0", "db", {"type": "mem.m", "target": "mem.s"})}
for inst in sc["fault_instances"]:
    if inst["id"] in swap:
        fid, version, node, params = swap[inst["id"]]
        inst.update(fault={"id": fid, "version": version}, node=node, parameters=params)
(sdir / "scenario.yaml").write_text(yaml.safe_dump(sc, sort_keys=False))
key = yaml.safe_load((sdir / "gm" / "answer-key.yaml").read_text())
key["scenario"]["id"] = name
for e in key["instances"]:
    if e["instance"] in swap:
        e["sealed_check"]["script"] = f"faults/{swap[e['instance']][0]}/checks/fixed.sh"
    if e["instance"] == "f2":
        e["what"] = "export's type, std.s, is too small for its nightly export."
        e["sealed_check"].update(judges="runs", threshold=0)
    if e["instance"] == "f3":
        e["acceptable"]["fix"] = "db resized to mem.s, its use under 90% of it."
(sdir / "gm" / "answer-key.yaml").write_text(yaml.safe_dump(key, sort_keys=False))
PY
grep -q "^id: $NAME\$" "$SCN/scenario.yaml" && grep -q "default: $SSH_PORT\$" "$SCN/scenario.yaml" \
    && grep -q 'name: export$' "$SCN/scenario.yaml" \
    || { echo "the fixture's copy was not renamed, its port moved or export added" >&2; exit 1; }

# --- the game's helpers -----------------------------------------------------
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
status_of() {  # status_of <server>: its line of gmctl provider status
    $GMCTL provider status "$SCN" --playground "$PG" | sed -n "s/^ *$1 ([a-z-]*): //p"
}
wait_status() {  # wait_status <server> <text>: until its status line holds it (two minutes)
    i=0
    until status_of "$1" | grep -q "$2"; do
        i=$((i + 1)); [ "$i" -lt 60 ] || return 1; sleep 2
    done
}
check_line() {  # check_line <instance>: its gmctl check line
    $GMCTL check "$SCN" --playground "$PG" --instance "$1" 2>&1 | grep "^$1 " | tee -a "$tmp/checks.log"
}
verdict() {    # verdict <instance>: its check line's verdict
    check_line "$1" | sed -n "s/^$1 [^:]*: \([a-z-]*\) — .*/\1/p"
}
oom_kills() {  # export's cgroup oom_kill count
    printf 'awk %s /sys/fs/cgroup/memory.events\n' "'\$1 == \"oom_kill\" { print \$2 }'" \
        | on_node export root
}
export_container() {
    docker ps --filter "label=com.docker.swarm.service.name=${GAME}_export" --format '{{.ID}}'
}
# The job once by hand (master spec 19), as the program's service account:
# the repository and jobs.yaml as the program loads them, the run's `run`
# lines in its log as the program writes them, the script called through
# the program's own scripts.call. Its connections are not opened: the
# script never uses them. Exits as the run's process does (137 when the
# kernel kills it out of memory).
run_by_hand() {
    on_node export scheduler <<'SH'
python3 -I - <<'PY'
import time
from gm_scheduler import scripts
from gm_scheduler.jobs import load_jobs
from gm_scheduler.repository import load_repository
from gm_scheduler.runner import load_config
from gm_scheduler.textlog import format_line, script_line

cfg = load_config()
job = next(j for j in load_jobs(cfg["jobs"]) if j.name == "nightly-export")
entry = load_repository(cfg["repository"]).get(job.key)


def line(text):
    with open(cfg["log"], "a", encoding="utf-8") as f:
        f.write(text + "\n")


line(format_line(time.time(), "run", [("job", job.name), ("key", job.key), ("phase", "start")]))
started = time.monotonic()
outcome = scripts.call(entry.fn, {}, entry.options, lambda text: line(script_line(time.time(), job.name, text)))
ms = f"{(time.monotonic() - started) * 1000:.1f}"
if outcome.ok:
    line(format_line(time.time(), "run", [("job", job.name), ("key", job.key), ("phase", "end"),
                                          ("status", "ok"), ("rows", outcome.rows), ("ms", ms)]))
else:
    line(format_line(time.time(), "run", [("job", job.name), ("key", job.key), ("phase", "end"),
                                          ("status", "error"), (outcome.field, outcome.value), ("ms", ms)]))
    raise SystemExit(1)
PY
SH
}
run_lines() {  # the log's run lines of the job
    printf 'grep " run job=nightly-export " /var/log/scheduler/scheduler.log || true\n' | on_node export root
}

# --- the game ---------------------------------------------------------------
info "gmctl fit, render"
$GMCTL fit "$SCN" --playground "$PG" --cpu 2 --memory 4G --disk 20G >/dev/null
GAME=$(sed -n 's/^game_id: *//p' "$LDIR/implementation.yaml")
case $GAME in "$NAME"-*) ;; *) echo "game id $GAME is not $NAME-*" >&2; exit 1 ;; esac
info "game id $GAME"
HANDOVER=$(date -u -d "@$(( ($(date +%s) / 3600 + 10) * 3600 ))" +%Y-%m-%dT%H:00Z)
$GMCTL render "$SCN" --playground "$PG" --handover "$HANDOVER" >/dev/null
[ -z "$(labelled)" ] || { echo "objects of game $GAME already exist" >&2; exit 1; }
info "gmctl deploy"
deployed=yes
$GMCTL deploy "$SCN" --playground "$PG" >/dev/null
i=0
until $GMCTL provider status "$SCN" --playground "$PG" | grep -q '^  provider: running'; do
    i=$((i + 1)); [ "$i" -lt 30 ] || { fail "the provider is not running"; exit 1; }; sleep 2
done
pass "deployed, the provider running"
set +e
$GMCTL load-data "$SCN" --playground "$PG" >/dev/null; same "load-data" 0 "$?"
$GMCTL inject "$SCN" --playground "$PG" >/dev/null; same "inject" 0 "$?"

same "planted: f2 capacity-undersized-server present" present "$(verdict f2)"
same "planted: f3 cost-oversized-server present" present "$(verdict f3)"
same "planted: f5 pg-definer-path-unpinned present, on the managed server" present "$(verdict f5)"

# --- f5: a fix that breaks the call, then the fix -----------------------------
shop_sql() {   # shop_sql <statement>: as postgres on db, in the shop database
    printf 'runuser -u postgres -- psql -X -q -v ON_ERROR_STOP=1 -d shop -c "%s"\n' "$1" | on_node db root
}
shop_sql "ALTER FUNCTION public.order_customs_status(integer) SET search_path = ''"
same "f5: a path set to nothing breaks the call: still present" present "$(verdict f5)"
shop_sql "ALTER FUNCTION public.order_customs_status(integer) SET search_path = public, pg_temp"
same "f5: the path pinned with pg_temp last: fixed" fixed "$(verdict f5)"

# --- f3: db downsized to its target ------------------------------------------
info "f3's resolution: db resized to mem.s"
same "db's resize: done" "done: resized from mem.m to mem.s" \
    "$(gm_request resize '{"server": "db", "type": "mem.s"}')"
wait_status db available; same "db available at mem.s" 0 "$?"
same "db's resize before the hour's end" yes "$([ "$(date +%s)" -lt "$HOUR_END" ] && echo yes)"
line=$(check_line f3)
same "after the downsize: f3 too soon" too-soon \
    "$(printf '%s\n' "$line" | sed -n 's/^f3 [^:]*: \([a-z-]*\) — .*/\1/p')"
same "f3 too soon: the seconds to the hour's record" yes \
    "$(printf '%s\n' "$line" | grep -Eq ' [0-9]+ s of the window remain' && echo yes)"

# --- f2: the job by hand at std.s, the resize, the job by hand again ----------
before=$(oom_kills)
container=$(export_container)
limits=$(printf 'cat /sys/fs/cgroup/memory.max /sys/fs/cgroup/memory.swap.max\n' | on_node export root \
    | tr '\n' ' ')
same "export at std.s: memory.max 256 MiB, memory.swap.max 0" "268435456 0 " "$limits"
info "f2: the job by hand at std.s (oom_kill $before)"
run_by_hand >"$tmp/run1.out" 2>&1; rc=$?
same "the run at std.s killed out of memory (exit 137)" 137 "$rc"
[ "$rc" -eq 137 ] || sed 's/^/      /' "$tmp/run1.out"
same "export's oom_kill up" yes "$([ "$(oom_kills)" -gt "$before" ] && echo yes)"
same "export's container the same (only the run's process killed)" "$container" "$(export_container)"
run_lines >"$tmp/runs1"
same "the log: a start, no end" "1 0" \
    "$(grep -c 'phase=start' "$tmp/runs1") $(grep -c 'phase=end' "$tmp/runs1")"
same "after the killed run: f2 present" present "$(verdict f2)"
info "f2's resolution: export resized to std.m"
same "export's resize: done" "done: resized from std.s to std.m" \
    "$(gm_request resize '{"server": "export", "type": "std.m"}')"
wait_status export available; same "export available at std.m" 0 "$?"
i=0
until printf 'test -s /run/scheduler/loaded\n' | on_node export root 2>/dev/null; do
    i=$((i + 1)); [ "$i" -lt 60 ] || break; sleep 2
done
same "after the resize, before a run: f2 too soon" too-soon "$(verdict f2)"
limits=$(printf 'cat /sys/fs/cgroup/memory.max /sys/fs/cgroup/memory.swap.max\n' | on_node export root \
    | tr '\n' ' ')
same "export at std.m: memory.max 512 MiB, memory.swap.max 0" "536870912 0 " "$limits"
info "f2: the job by hand at std.m"
run_by_hand >"$tmp/run2.out" 2>&1; rc=$?
same "the run at std.m completed (exit 0)" 0 "$rc"
[ "$rc" -eq 0 ] || sed 's/^/      /' "$tmp/run2.out"
run_lines >"$tmp/runs2"
same "the log: a phase=end status=ok" 1 "$(grep -c 'phase=end status=ok' "$tmp/runs2")"
same "after the completed run: f2 fixed" fixed "$(verdict f2)"

# --- f3: once the hour of db's resize has closed -----------------------------
if [ "$(date +%s)" -lt "$HOUR_END" ]; then
    same "minutes later, the hour still open: f3 too soon" too-soon "$(verdict f3)"
fi
wait=$(( HOUR_END + 60 - $(date +%s) ))
[ "$wait" -le 0 ] || { info "f3: waiting $wait s for the hour's record"; sleep "$wait"; }
i=0
until [ "$(verdict f3)" != too-soon ] || [ "$i" -ge 12 ]; do i=$((i + 1)); sleep 10; done
same "an hour at mem.s closed: f3 fixed" fixed "$(verdict f3)"

info "check lines:"
sed 's/^/      /' "$tmp/checks.log"

# --- teardown -----------------------------------------------------------------
$GMCTL teardown "$SCN" --playground "$PG" --reason "provider faults test" >/dev/null
same "teardown: done" 0 "$?"
deployed=no
same "teardown: nothing labelled is left" "" "$(labelled)"
total=$(( $(date +%s) - started ))
[ "$total" -lt 1800 ] && pass "under 30 minutes ($total s)" || fail "over 30 minutes ($total s)"

if [ "$failures" -eq 0 ]; then
    echo "provider-faults-test: all checks passed (game $GAME)"
else
    echo "provider-faults-test: $failures check(s) failed (game $GAME)"
    exit 1
fi
