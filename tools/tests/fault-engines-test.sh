#!/bin/sh
# The per-engine runner of the postgres faults (v1.2 build plan chunk 8;
# master spec 5.4, 15 item 3): every postgres fault that is not
# `injection.kind: provider` planted on a throwaway game pinned to one
# engine, its sealed check read. The provider faults are ranged ">=17" and
# keep v1.1's provider-faults-test.sh on 19 (spec D798).
#
# The faults are grouped into as few games as their needs allow, each game
# a copy of a scenario or fixture that already holds what its faults need
# (a standby, a vault, governance, the monitoring option, a scheduler):
#
#   group     source (planted overlays)                    faults
GROUPS_TABLE='
core      scenarios/bookshop-new-server                 -  pg-hba-trust-remote pg-memory-over-envelope pg-join-index-missing pg-role-superuser pg-table-autovacuum-off pg-abandoned-replication-slot
monitor   scenarios/fernway-clinics-monitoring          -  pg-stat-statements-not-preloaded
campaign  scenarios/tarnbeck-outdoor-campaign           -  purpose-etl-role-expired security-crontab-superuser purpose-day-boundary-wrong-zone governance-personal-copied purpose-heavy-job-on-database-node
reports   tools/tests/fixtures/fixture-reports          planted.py:purpose-herd-use-dropped,governance-statement-log-personal,pg-standby-apply-delay  purpose-herd-use-dropped governance-statement-log-personal pg-standby-apply-delay
archive   tools/tests/fixtures/fixture-archive          merge.py:pg-archive-command-silent,governance-register-flow-undeclared  pg-archive-command-silent
scope     tools/tests/fixtures/fixture-portal-scope     -  security-policy-ownership-end-dropped
lab       tools/tests/fixtures/fixture-lab              -  pg-monitoring-option-absent
legacy    scenarios/bookshop-new-server                 planted.py@tools/tests/legacy-faults:pg-public-schema-create,pg-password-md5  pg-public-schema-create pg-password-md5
move      tools/tests/fixtures/fixture-fogbank          merge.py:move-source,pg-logical-slot-retained,move-role-superuser-attribute,move-objects-owned-by-postgres  pg-logical-slot-retained move-role-superuser-attribute move-objects-owned-by-postgres
module    scenarios/tarnbeck-outdoor-campaign           merge.py@tools/tests/module-faults:pg-definer-path-unpinned,pg-etl-swallowed-exceptions  pg-definer-path-unpinned pg-etl-swallowed-exceptions
'
#
# For each group named (all by default), on a copy named
# v12test-faults-<engine>-<group> (its game id v12test-faults-<engine>-<group>-<6>;
# a fixture's copy fixture-v12test-faults-<engine>-<group>, keeping the
# fixture-* exemptions from the register and the overview, spec D434):
#   - the overlays planted: planted.py (tools/tests/planted.py, one overlay
#     after the other, from the source's planted/, or from the folder after
#     `@`: the legacy-only faults' overlays of bookshop-new-server, which
#     ships to players, are tools/tests/legacy-faults/) or merge.py, the
#     fixture's own planted/merge.py, or the one in the folder after `@`
#     (the module group's: tools/tests/module-faults/merge.py gives the
#     campaign's copy the plpgsql option and the module's material, then
#     plants);
#   - its id renamed, every postgres node of scenario.yaml pinned to the
#     engine (brick.engine) but a managed-db server, which runs the
#     provider's engine, its brick's default (v1.2 spec D798), each
#     designed_for host given a gigabyte more disk (fixture-reports' three
#     overlays at once need 8.01G of 8G);
#   - in each seed postgresql.conf of the copy, a setting the engine does
#     not know (its image's `postgres --describe-config`) commented out:
#     the sources are written for 19 (log_autoanalyze_min_duration, from
#     19), and the faults, not the host scenario's tuning, are under test;
#     and where a conf leaves password_encryption out, 19's default
#     (scram-sha-256) written in, 13's being md5 (the brick's engine knob),
#     which a pg_hba.conf scram-sha-256 line refuses; the lines are listed
#     in the log;
#   - `gmctl compose` rerun when it composes, and the generated_from
#     digests of its data register and network overview recomputed: a
#     harness step, the rename, the pin and the settings being nothing
#     either reads for the faults (their content is not regenerated);
#   - when the engine is in every listed fault's range (applies_to's
#     engines:, master spec 5.4): smoke-scenario.sh on the copy, its output
#     in <log dir>/<engine>-<group>.log: fit -> render -> deploy ->
#     load-data -> inject (-> start-load, the late faults planted at once)
#     -> check, every sealed check of the copy present (or too-soon for one
#     judging runs or triggers: no run in its window yet; or error for an
#     incident check before its incident: as smoke-scenario reads them)
#     -> validate -> teardown, nothing left (a WARN line when the
#     one step failing is smoke-scenario's "objects not belonging to the
#     game are unchanged": another project's objects on the shared engine);
#   - when the engine is outside every listed fault's range: `gmctl fit`
#     refuses the copy (the loader's range check, chunk 1), nothing deployed;
# then one line per listed fault: its instance and its reading.
#
# The move group (v1.3 build plan chunk 7; master spec 10): the move's
# faults on fixture-fogbank's archive, a Fogbank vm made the self-managed
# source of a move into db, the managed server (its own planted/merge.py:
# archive's data, then the overlays), and pg-logical-slot-retained on both
# (archive's seed wal_level = logical; db's parameter set seeding the
# replication switch on, with wal_level = logical in its seed until the
# provider writes it, capture W1 §1.8). db stays on its default engine.
#
# The module group (v1.4 build plan chunk 6; master spec 11.2): the module's
# two faults on a copy of tarnbeck-outdoor-campaign that chooses the plpgsql
# option on db and reporting, its own ten instances dropped, engine 19 only
# (on 13, fit refuses the copy: the option and the faults' range). The
# definer fault reads present; the swallowed exceptions' check judges a run
# of its job and reads too-soon until one has run (module-faults-test.sh
# brings the runs and the four states of each check).
#
# Under 30 minutes a run (spec D800): split by engine and by group, three
# runs an engine: core monitor campaign lab legacy move; archive scope;
# reports (its three overlays in one game, which passes on both engines). Measured
# (2026-12-03/04, smoke-scenario's time; vet-core's keys as PL/pgSQL):
#   engine 13: core 51 s, monitor 36 s, campaign 400 s, lab 22 s (run 511 s);
#              archive 447 s, scope 417 s (run 867 s); reports 1132 s
#   engine 19: core 25 s, monitor 33 s, campaign 287 s, lab 23 s;
#              archive 352 s, scope 320 s (run 673 s); reports 787 s;
#              move 30 s (2026-12-08, v1.3 chunk 7);
#              module 308 s (2026-12-21, v1.4 chunk 6; on 13, fit refuses it in 1 s)
# A run over 30 minutes is a failure to report, never a longer run.
# Needs what smoke-scenario.sh needs (a swarm manager on the local engine,
# the user's systemd manager, host ports 2222 and 8080 free), and the
# postgres images of the engine built (`127.0.0.1:5000/dbagm/postgres:0.9.0`
# for 19, `...:0.8.0-pg13` for 13; bricks/postgres/build.sh). Run it under
# the Docker lock and the sleep inhibitor:
#   flock /tmp/dbagm-docker.lock systemd-inhibit --what=sleep:idle:handle-lid-switch \
#       sh tools/tests/fault-engines-test.sh 13 [<group>...]
# Usage: sh tools/tests/fault-engines-test.sh <engine> [<group>...]
#        sh tools/tests/fault-engines-test.sh --list     (the table, no Docker)
# FAULT_ENGINES_LOGS=<dir> keeps the logs there (default: a new temporary
# directory, printed).
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
GMCTL="python3 $REPO/tools/gmctl"
started=$(date +%s)

table() { printf '%s\n' "$GROUPS_TABLE" | awk 'NF >= 4'; }

if [ "${1:-}" = --list ]; then
    table
    exit 0
fi
[ $# -ge 1 ] || { echo "usage: sh $0 <engine> [<group>...] | --list" >&2; exit 2; }
ENGINE=$1; shift
case $ENGINE in
    ''|*[!0-9.]*) echo "not an engine id: $ENGINE" >&2; exit 2 ;;
esac
ALL=$(table | awk '{ print $1 }' | tr '\n' ' ')
SELECTED=${*:-$ALL}
for g in $SELECTED; do
    table | awk -v g="$g" '$1 == g { found = 1 } END { exit !found }' \
        || { echo "no group $g (groups: $ALL)" >&2; exit 2; }
done

LOGS=${FAULT_ENGINES_LOGS:-$(mktemp -d "${TMPDIR:-/tmp}/fault-engines.XXXXXX")}
mkdir -p "$LOGS"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/fault-engines-copies.XXXXXX")
trap 'rm -rf "${tmp:?}"' EXIT
trap 'exit 130' INT TERM

failures=0
passes=0
pass() { printf 'PASS  %s\n' "$*"; passes=$((passes + 1)); }
fail() { printf 'FAIL  %s\n' "$*"; failures=$((failures + 1)); }
info() { printf '....  %s\n' "$*"; }

# prepare <copy dir> <engine> <name> <overlays> <source> <settings file>: the
# copy planted, renamed, pinned, its settings fitted, composed and
# re-digested (see the header).
prepare() {
    python3 -B - "$REPO" "$@" <<'EOF'
import re, subprocess, sys
from pathlib import Path
import yaml
repo, copy, engine, name, overlays = sys.argv[1], Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
source = Path(repo) / sys.argv[6]
known = {s.strip().lower() for s in Path(sys.argv[7]).read_text(encoding="utf-8").splitlines()
         if s.strip()}
sys.path.insert(0, repo)
from tools.gm import model

def dump(data, path):
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100),
                    encoding="utf-8")

if overlays != "-":
    tool, _, ids = overlays.partition(":")
    ids = ids.split(",")
    tool, at, base = tool.partition("@")
    base = Path(repo) / base if base else source / "planted"
    if tool == "planted.py":
        sys.path.insert(0, repo + "/tools/tests")
        import planted
        for fid in ids:
            planted.merge(copy, base / fid)
    elif tool == "merge.py":
        # the fixture's own planted/merge.py (already in the copy), or the one after `@`
        script = base / "merge.py" if at else copy / "planted" / "merge.py"
        subprocess.run([sys.executable, "-B", str(script), str(copy)] + ids, check=True)
    else:
        sys.exit(f"unknown overlay tool {tool}")
for leftover in list(copy.glob("run-*.sh")) + [copy / "planted", copy / "local"]:
    if leftover.is_dir():
        subprocess.run(["rm", "-rf", str(leftover)], check=True)
    elif leftover.exists():
        leftover.unlink()

sc = yaml.safe_load((copy / "scenario.yaml").read_text(encoding="utf-8"))
sc["id"] = name
# Every planted overlay at once outgrows a fixture's designed disk by a few
# MB (fixture-reports' three: 8.01G of 8G): a gigabyte more per host.
for host in sc["designed_for"]["hosts"]:
    host["disk"] = model.format_size(model.parse_size(host["disk"]) + 2**30)
pinned = []
for node in sc["nodes"]:
    managed = (node.get("provider") or {}).get("kind") == model.MANAGED_DB
    if node["brick"]["id"] == "postgres" and not managed:
        node["brick"]["engine"] = engine
        pinned.append(node["name"])
dump(sc, copy / "scenario.yaml")
setting = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=")
for conf in sorted(copy.rglob("postgresql.conf")):
    lines = conf.read_text(encoding="utf-8").splitlines(keepends=True)
    changed = False
    for i, line in enumerate(lines):
        m = setting.match(line)
        if m and m.group(1).lower() not in known:
            print(f"{conf.relative_to(copy)}: {m.group(1)} unknown to engine {engine}, "
                  "commented out", file=sys.stderr)
            lines[i] = f"#{line.rstrip(chr(10))}   # not on engine {engine} (fault-engines-test)\n"
            changed = True
    if not any((m := setting.match(line)) and m.group(1).lower() == "password_encryption"
               for line in lines):
        print(f"{conf.relative_to(copy)}: password_encryption = scram-sha-256 written in "
              "(19's default)", file=sys.stderr)
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += "\n"
        lines.append("password_encryption = scram-sha-256   # 19's default (fault-engines-test)\n")
        changed = True
    if changed:
        conf.write_text("".join(lines), encoding="utf-8")
key = yaml.safe_load((copy / "gm" / "answer-key.yaml").read_text(encoding="utf-8"))
key.setdefault("scenario", {})["id"] = name
dump(key, copy / "gm" / "answer-key.yaml")
if (copy / "composition.yaml").exists():
    subprocess.run([sys.executable, repo + "/tools/gmctl", "compose", str(copy)], check=True,
                   stdout=subprocess.DEVNULL)

for rel, inputs, digest in ((model.REGISTER_FILE, model.register_inputs, model.register_digest),
                            (model.OVERVIEW_FILE, model.overview_inputs,
                             lambda _rel, path: model.file_digest(path))):
    path = copy / rel
    if not path.exists():
        continue
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data.get("generated_from"), dict):
        continue
    data["generated_from"] = {r: digest(r, p) for r, p in inputs(sc, copy, repo).items()}
    dump(data, path)
print(" ".join(pinned))
EOF
}

# ranges <copy dir> <fault...>: "<fault> in|out <range>" per fault, the
# engine read from the copy's first postgres node.
ranges() {
    python3 -B - "$REPO" "$ENGINE" "$@" <<'EOF'
import sys
from pathlib import Path
import yaml
repo, engine, faults = sys.argv[1], sys.argv[2], sys.argv[3:]
sys.path.insert(0, repo)
from tools.gm import model
for fid in faults:
    data = yaml.safe_load((Path(repo) / "faults" / fid / "fault.yaml").read_text(encoding="utf-8"))
    spans = [b.get("engines") for b in data["applies_to"]["bricks"] if b.get("id") == "postgres"]
    inside = any(model.engine_in_range(engine, s) for s in spans)
    print(fid, "in" if inside else "out", ",".join(str(s) for s in spans if s is not None) or "every")
EOF
}

# readings <copy dir> <log> <fault...>: "<fault> <instance> <reading>" per
# fault, from the last gmctl check output in the log ("<instance>
# <fault>: <reading> — <why>").
readings() {
    python3 -B - "$@" <<'EOF'
import re, sys
from pathlib import Path
import yaml
copy, log, faults = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
sc = yaml.safe_load((copy / "scenario.yaml").read_text(encoding="utf-8"))
lines = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.exists() else []
for fid in faults:
    for inst in [f["id"] for f in sc["fault_instances"] if f["fault"]["id"] == fid] or ["-"]:
        pattern = re.compile(r"^%s %s: (\S+)" % (re.escape(inst), re.escape(fid)))
        got = [m.group(1) for m in map(pattern.match, lines) if m]
        print(fid, inst, got[-1] if got else "none")
EOF
}

# The engine's settings, from its image (the catalog's postgres brick at the
# version the sources pin).
IMAGE=$(python3 -B - "$REPO" "$ENGINE" <<'EOF'
import dataclasses, sys
sys.path.insert(0, sys.argv[1])
from tools.gm import model
brick, _, _ = model.find_definition("brick", "postgres", "0.9.0", sys.argv[1], sys.argv[1])
print(model.image_key(dataclasses.replace(brick, engine=sys.argv[2])))
EOF
)
docker image inspect "$IMAGE" >/dev/null 2>&1 || { echo "image $IMAGE not built" >&2; exit 2; }
docker run --rm --user postgres --entrypoint postgres "$IMAGE" --describe-config \
    | cut -f1 > "$tmp/settings"
[ -s "$tmp/settings" ] || { echo "no settings read from $IMAGE" >&2; exit 2; }
info "engine $ENGINE, groups: $SELECTED; logs in $LOGS"
table > "$tmp/table"
while read -r group src overlays faults <&3; do
    case " $SELECTED " in *" $group "*) ;; *) continue ;; esac
    name=v12test-faults-$(printf '%s' "$ENGINE" | tr . -)-$group
    case $src in */fixtures/*) name=fixture-$name ;; esac    # a fixture's exemptions (D434)
    copy=$tmp/$name
    log=$LOGS/$ENGINE-$group.log
    cp -R "$REPO/$src" "$copy"
    # shellcheck disable=SC2086
    set -- $faults
    rows=$(ranges "$@")
    ins=$(printf '%s\n' "$rows" | awk '$2 == "in"' | wc -l)
    if [ "$ins" -ne 0 ] && [ "$ins" -ne $# ]; then
        fail "$group: engine $ENGINE inside some of its faults' ranges only, a group to split: $(printf '%s' "$rows" | tr '\n' ';')"
        continue
    fi
    if ! pinned=$(prepare "$copy" "$ENGINE" "$name" "$overlays" "$src" "$tmp/settings" 2>"$log"); then
        fail "$group: the copy could not be prepared (see $log)"
        continue
    fi
    info "$group: $src, $# fault(s), postgres nodes pinned to $ENGINE: $pinned"
    t=$(date +%s)
    if [ "$ins" -eq 0 ]; then
        # Outside every range: the loader refuses the copy at fit.
        if $GMCTL fit "$copy" --playground "v12test-faults" --cpu 2 --memory 4G --disk 8G \
            >>"$log" 2>&1; then
            fail "$group: fit accepted engine $ENGINE, outside $(printf '%s' "$rows" | awk '{ print $1 " " $3 }' | tr '\n' ';')"
        else
            for f in "$@"; do
                if grep -q "outside fault $f's engines" "$log"; then
                    pass "$group: $f refused on engine $ENGINE by the loader (its range $(printf '%s\n' "$rows" | awk -v f="$f" '$1 == f { print $3 }'))"
                else
                    fail "$group: $f: fit failed without the range refusal (see $log)"
                fi
            done
        fi
        continue
    fi
    if sh "$HERE/smoke-scenario.sh" "$copy" >>"$log" 2>&1 </dev/null; then
        smoke=ok
    elif ! grep '^FAIL' "$log" | grep -qv '^FAIL  objects not belonging to the game are unchanged'; then
        # The one failure smoke-scenario's own host check: objects of other
        # projects created or removed on the shared engine during the run.
        smoke=ok
        printf 'WARN  %s: objects not belonging to the game changed during the run (another project on the engine); every other step passed\n' "$group"
    else
        smoke=failed
    fi
    info "$group: smoke-scenario $smoke in $(( $(date +%s) - t ))s: $(tail -n 1 "$log")"
    readings "$copy" "$log" "$@" > "$tmp/readings"
    while read -r f inst reading; do
        case $smoke:$reading in
            ok:present) pass "$group: $f ($inst) planted on engine $ENGINE, its check present" ;;
            ok:too-soon) pass "$group: $f ($inst) planted on engine $ENGINE, its check too-soon (judges runs or triggers, no run in its window yet, as smoke-scenario expects)" ;;
            ok:error) pass "$group: $f ($inst) planted on engine $ENGINE, its check error (an incident check before its incident, as smoke-scenario expects)" ;;
            *) fail "$group: $f ($inst) on engine $ENGINE: check $reading, smoke-scenario $smoke (see $log)" ;;
        esac
    done < "$tmp/readings"
    [ "$smoke" = ok ] || grep '^FAIL' "$log" | sed "s/^/      $group: /" | head -n 20
done 3<"$tmp/table" | tee "$tmp/out"
passes=$(grep -c '^PASS' "$tmp/out" || true)
failures=$(grep -c '^FAIL' "$tmp/out" || true)
elapsed=$(( $(date +%s) - started ))
if [ "$failures" -eq 0 ]; then
    echo "fault-engines $ENGINE: all $passes checks passed in ${elapsed}s (logs in $LOGS)"
else
    echo "fault-engines $ENGINE: $failures check(s) failed, $passes passed, in ${elapsed}s (logs in $LOGS)"
    exit 1
fi
