# lib.sh: what the bricks' stack tests share (capture v1.4.1 W1 §1). POSIX
# sh, safe under `set -eu`; sourced by every bricks/*/tests/run-stack-test.sh:
#
#   . <repo>/tools/brick-test/lib.sh
#   kit_start <brick-dir>              then kit_image <id> or kit_reads <id>
#   kit_ready                          after the script's traps
#   pass, fail, check, info, applies   the checks
#   kit_end                            the last line; 0 or 1
#
# Inputs: GMTEST_ENGINE, the version of the brick under test (default: its
# default engine); GMTEST_PAIR, the second version of an in-place upgrade
# image; GMTEST_READS_ENGINE, the version of the database a tool is tried on.
# Every image comes from the brick.yaml files as the loader reads them.
# Exit 2: the test could not run. The counts are shell variables: never call
# a function of this file in `( )` or a pipe.

KIT_TAB=$(printf '\t')

# kit_resolve <brick-id> <engine-input-name> <engine> <pair>: sets KIT_R_*
kit_resolve() {
    kit_r=$(cd "$KIT_REPO" && python3 - "$@" <<'PY'
import shlex, sys
import yaml
from tools.gm import docker, fit, model

brick_id, engine_input, wanted, pair = sys.argv[1:5]
repo = model.REPO_ROOT
try:
    data = yaml.safe_load((repo / "bricks" / brick_id / "brick.yaml").read_text(encoding="utf-8"))
    version = str(data["version"])
except (OSError, yaml.YAMLError, KeyError, TypeError) as exc:
    sys.exit(f"bricks/{brick_id}/brick.yaml unreadable: {exc}")
# find_definition, never the raw engines: list: what it joins, the kit follows
brick, problem, missing = model.find_definition("brick", brick_id, version, repo, repo)
if brick is None:
    sys.exit(problem or "; ".join(str(m) for m in missing))
engines = list(model.brick_engines(brick.data)) or [brick.engine]
if wanted:
    if model.engine_id(wanted) not in engines:
        sys.exit(f"{engine_input} {wanted}: not an engine of the {brick_id} brick "
                 f"({', '.join(engines)})")
    brick.engine = model.engine_id(wanted)
if pair:
    pairs = [model.engine_id(e) for e in (brick.engine_entry or {}).get("pair_with") or []]
    if model.engine_id(pair) not in pairs:
        sys.exit(f"GMTEST_PAIR {pair}: not in engine {brick.engine}'s pairs "
                 f"({', '.join(pairs) or 'none'})")
    brick.pair = model.engine_id(pair)
try:
    image = model.image_key(brick)
    build = fit.build_command(docker.Docker(), image, brick, repo)
except model.GmError as exc:
    sys.exit(str(exc))
for name, value in (("VERSION", version), ("ENGINE", brick.engine), ("PAIR", brick.pair or ""),
                    ("IMAGE", image), ("BUILD", build)):
    print(f"KIT_R_{name}={shlex.quote(str(value))}")
PY
    ) || exit 2
    eval "$kit_r"
    KIT_NEEDS="$KIT_NEEDS$KIT_R_IMAGE$KIT_TAB$KIT_R_BUILD
"
}

kit_start() {  # kit_start <brick-dir>: the brick under test, the counts at 0
    KIT_DIR=$(cd "$1" && pwd) || exit 2
    KIT_REPO=$(cd "$KIT_DIR/../.." && pwd) || exit 2
    KIT_BRICK=${KIT_DIR##*/}
    KIT_PASSED=0
    KIT_FAILED=0
    KIT_NA=0
    KIT_BASE_PASSED=0
    KIT_NEEDS=
    KIT_READS_ENGINE=
    kit_resolve "$KIT_BRICK" GMTEST_ENGINE "${GMTEST_ENGINE:-}" "${GMTEST_PAIR:-}"
    KIT_VERSION=$KIT_R_VERSION
    KIT_ENGINE=$KIT_R_ENGINE
    KIT_PAIR=$KIT_R_PAIR
    GMTEST_IMAGE=$KIT_R_IMAGE
    export GMTEST_IMAGE
}

# kit_export <brick-id>: GMTEST_<ID>_IMAGE, the image just resolved
kit_export() {
    kit_name=GMTEST_$(printf '%s' "$1" | tr 'a-z-' 'A-Z_')_IMAGE
    eval "$kit_name=\$KIT_R_IMAGE"
    export "$kit_name"
}

kit_image() {  # kit_image <brick-id>: another brick's image, its default engine
    kit_resolve "$1" GMTEST_ENGINE "" ""
    kit_export "$1"
}

kit_reads() {  # kit_reads <brick-id>: the database the brick reads
    kit_resolve "$1" GMTEST_READS_ENGINE "${GMTEST_READS_ENGINE:-}" ""
    kit_export "$1"
    KIT_READS_ENGINE=$KIT_R_ENGINE
}

pass() { printf 'PASS  %s\n' "$*"; KIT_PASSED=$((KIT_PASSED + 1)); }
fail() { printf 'FAIL  %s\n' "$*"; KIT_FAILED=$((KIT_FAILED + 1)); }
check() {  # check <description> <command...>: pass if the command succeeds
    d=$1; shift
    if "$@" >/dev/null 2>&1; then pass "$d"; else fail "$d"; fi
}
info() { printf '....  %s\n' "$*"; }

# applies <range> <text> [<engine>]: 0 when the engine (default KIT_ENGINE; an
# empty one, a pair not asked for, is in no range) is in the range; else the
# N/A line, one more in its count, and 1.
applies() {
    kit_engine=${3-$KIT_ENGINE}
    kit_rc=0
    (cd "$KIT_REPO" && python3 - "$1" "$kit_engine" <<'PY'
import sys
from tools.gm import model

spec, engine = sys.argv[1:3]
problem = model.engine_range_problem(spec)
if problem is not None:
    print(f"applies: {problem}", file=sys.stderr)
    sys.exit(2)
sys.exit(0 if model.engine_in_range(engine, spec) else 3)
PY
    ) || kit_rc=$?
    case $kit_rc in
        0) return 0 ;;
        3) printf 'N/A   %s (engines %s; this is %s)\n' "$2" "$1" "${kit_engine:-none}"
           KIT_NA=$((KIT_NA + 1))
           return 1 ;;
        *) exit 2 ;;
    esac
}

# Every image resolved so far is on this engine, else exit 2 naming its build
# command; then `base:` against the image under test (v0.6 capture W1 item 1).
kit_ready() {
    while IFS=$KIT_TAB read -r kit_image_name kit_build; do
        [ -n "$kit_image_name" ] || continue
        docker image inspect "$kit_image_name" >/dev/null 2>&1 || {
            echo "image $kit_image_name is not built; build it: $kit_build" >&2
            exit 2
        }
    done <<EOF_NEEDS
$KIT_NEEDS
EOF_NEEDS
    if kit_out=$(sh "$KIT_REPO/tools/brick-test/check-base.sh" "$KIT_DIR" "$GMTEST_IMAGE"); then
        pass "$kit_out"
        KIT_BASE_PASSED=1
    else
        fail "$kit_out"
    fi
}

# The three counts; 0 with no failure and a pass beside the base check's, else 1.
kit_end() {
    if [ -n "${GMTEST_READS_ENGINE:-}" ] && [ -z "$KIT_READS_ENGINE" ]; then
        fail "GMTEST_READS_ENGINE=$GMTEST_READS_ENGINE was given, and this test reads no database"
    fi
    printf 'stack test: %s passed, %s failed, %s not applicable\n' \
        "$KIT_PASSED" "$KIT_FAILED" "$KIT_NA"
    kit_own=$((KIT_PASSED - KIT_BASE_PASSED))
    [ "$kit_own" -gt 0 ] || echo "stack test: no check of its own passed"
    [ "$KIT_FAILED" -eq 0 ] && [ "$kit_own" -gt 0 ]
}
