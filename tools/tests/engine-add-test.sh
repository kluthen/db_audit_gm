#!/bin/sh
# Trial of `gmctl engine add` (v1.4.1 build plan, chunk 6, gate G4; master
# spec 15 point 1 and definition of done items 4 and 5), on one brick and one
# version it does not have yet.
#
#   1. publishes main from this checkout's HEAD, in a clone of it, and clones
#      that main as a player would (the game's copy);
#   2. there, the refusals of item 5, each leaving nothing: a version outside
#      the recipe's range, a brick without a recipe, a failed build, a failed
#      test;
#   3. `gmctl engine add <brick> <version>`: one commit of one file, the
#      catalogue untouched;
#   4. a scenario pinned to the version loads, and is refused when the release
#      differs, when the version's test is missing or older than the brick,
#      and when its tool cannot read its database;
#   5. carries the commit onto a branch of dev (master spec 6.2), where
#      `gmctl catalogue --check` and, for a downloaded program, `go-sbom
#      check` fail; a second commit of the catalogue and the inventories
#      makes both pass (6.3).
# Nothing leaves the work folder but the image built, removed at the end.
# Nothing is pushed, and this repository is only read.
#
# Needs: a swarm manager with no game on it, the images the brick's test
# uses (the command builds the missing ones), network access to the
# publishers, `go` for go-sbom. Run it under the host lock and the sleep
# inhibitor.
# Usage: sh tools/tests/engine-add-test.sh <brick> <version> <version-outside-range> [work folder]
set -eu

[ "$#" -ge 3 ] || { echo "usage: engine-add-test.sh <brick> <version> <version-outside-range> [work folder]" >&2; exit 2; }
BRICK=$1
VERSION=$2
OUTSIDE=$3
SOURCE=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
WORK=${4:-$(mktemp -d "${TMPDIR:-/tmp}/v141test-engine-add.XXXXXX")}
mkdir -p "$WORK"
[ -z "$(ls -A "$WORK")" ] || { echo "$WORK is not empty" >&2; exit 2; }
DEV=$WORK/dev
GAME=$WORK/game
FILE=bricks/$BRICK/engines/$VERSION.yaml
export PYTHONDONTWRITEBYTECODE=1
failures=0
IMAGE=

cleanup() {
    if [ -n "$IMAGE" ]; then docker image rm "$IMAGE" >/dev/null 2>&1 || true; fi
}
trap cleanup EXIT
trap 'exit 130' INT TERM

pass() { echo "PASS  $1"; }
fail() { echo "FAIL  $1"; failures=$((failures + 1)); }
step() { echo; echo "=== $1"; }
game() { git -C "$GAME" "$@"; }
gmctl() { (cd "$GAME" && python3 tools/gmctl "$@"); }
identify() { git -C "$1" config user.name "Trial"; git -C "$1" config user.email "trial@example.invalid"; }

# succeeds <description> <command...>; fails <description> <command...>: the
# command's output shown either way.
succeeds() {
    said=$1; shift
    if out=$("$@" 2>&1); then pass "$said"; else fail "$said"; fi
    printf '%s\n' "$out" | sed 's/^/      /'
}
fails() {
    said=$1; shift
    if out=$("$@" 2>&1); then fail "$said"; else pass "$said"; fi
    printf '%s\n' "$out" | sed 's/^/      /'
}
# What a refusal or a failure must leave as it was: the commit, the branches,
# the files.
state() { game symbolic-ref HEAD; game for-each-ref refs/heads; game status --porcelain; }
nothing_left() {  # nothing_left <description> <command...>
    said=$1; shift
    before=$(state)
    fails "$said: refused" "$@"
    if [ "$(state)" = "$before" ] && [ ! -e "$GAME/$FILE" ]; then
        pass "$said: no file, no commit, no branch"
    else
        fail "$said: left something: $(state | tr '\n' ' ')"
    fi
}

step "the published copy, from $(git -C "$SOURCE" rev-parse --short HEAD)"
git clone -q "$SOURCE" "$DEV"
identify "$DEV"
git -C "$DEV" switch -q -C dev "$(git -C "$SOURCE" rev-parse HEAD)"
git -C "$DEV" branch -q -f main origin/main
(cd "$DEV" && python3 game-mode/publish.py --from dev | sed 's/^/      /')
git clone -q --branch main "$DEV" "$GAME"
identify "$GAME"
published=$(game rev-parse HEAD)

step "item 5: what is refused, leaving nothing"
nothing_left "version $OUTSIDE, outside the recipe's range" gmctl engine add "$BRICK" "$OUTSIDE"
plain=$(cd "$GAME" && python3 -c '
from tools.gm import engines
print(next(b["id"] for b in engines.load_bricks(".") if engines.recipe(b) is None))')
nothing_left "brick $plain, without a recipe" gmctl engine add "$plain" 1.0
echo 'RUN false' >> "$GAME/bricks/$BRICK/Dockerfile"
game commit -q -am "trial: a build that fails"
nothing_left "a failed build" gmctl engine add "$BRICK" "$VERSION"
game reset -q --hard "$published"
printf '#!/bin/sh\necho "FAIL  trial"\necho "stack test: 1 passed, 1 failed, 0 not applicable"\nexit 1\n' \
    > "$GAME/bricks/$BRICK/tests/run-stack-test.sh"
game commit -q -am "trial: a test that fails"
nothing_left "a failed test" gmctl engine add "$BRICK" "$VERSION"
game reset -q --hard "$published"

step "one command: gmctl engine add $BRICK $VERSION"
catalogue=$(game rev-parse HEAD:bricks/CATALOGUE.md)
if (cd "$GAME" && python3 tools/gmctl engine add "$BRICK" "$VERSION") > "$WORK/add.log" 2>&1; then
    pass "the command added $VERSION"
else
    fail "the command failed"
    sed 's/^/      /' "$WORK/add.log"
    cp "$GAME"/local/engine-logs/*.log "$WORK/" 2>/dev/null || true
    echo; echo "trial: stopped, $failures failed; work folder $WORK"
    exit 1
fi
sed 's/^/      /' "$WORK/add.log"
IMAGE=$(cd "$GAME" && python3 -c '
import sys
from tools.gm import engines, model
brick, _ = model.find_brick(sys.argv[1], ".")
engines.choose_version(brick, sys.argv[2])
print(model.image_key(brick))' "$BRICK" "$VERSION")
added=$(game rev-parse HEAD)
files=$(game show --format= --name-only HEAD)
echo "      the commit's files: $files"
if [ "$(game rev-list --count "$published..HEAD")" = 1 ] && [ "$files" = "$FILE" ]; then
    pass "one commit of one file"
else
    fail "not one commit of one file"
fi
if [ "$(game rev-parse HEAD:bricks/CATALOGUE.md)" = "$catalogue" ] && [ -z "$(game status --porcelain)" ]; then
    pass "the copy's catalogue is untouched, its checkout clean"
else
    fail "the copy's catalogue or checkout changed: $(game status --porcelain | tr '\n' ' ')"
fi
sed 's/^/      /' "$GAME/$FILE"

step "a scenario pinned to $VERSION"
# load <case>: a copy of a scenario with no handout to make stale, its nodes of
# the brick pinned to the version, loaded on a copy of the game's tree; `case`
# alters one of the two. Prints what the loader misses.
load() {
    rm -rf "${WORK:?}/load"
    git clone -q "$GAME" "$WORK/load"
    (cd "$WORK/load" && python3 - "$BRICK" "$VERSION" "$1" <<'EOF'
import sys
from pathlib import Path
import yaml
from tools.gm import engines, model

brick, version, case = sys.argv[1:]
record = Path("bricks", brick, "engines", f"{version}.yaml")
entry = yaml.safe_load(record.read_text())
release = entry["minor"] if case != "release" else f"{version}.0"
for path in sorted(Path("scenarios").glob("*/scenario.yaml")):
    data = yaml.safe_load(path.read_text())
    nodes = [n for n in data["nodes"] if n["brick"]["id"] == brick]
    if nodes and not any((path.parent / "gm" / f).exists()
                         for f in ("network-overview.yaml", "data-register.yaml")):
        break
else:
    sys.exit(f"no scenario with a {brick} node and no generated handout")
for node in nodes:
    node["brick"].update(engine=version, release=release)
path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True))
if case == "untested":
    del entry["proven"]
elif case == "older":
    entry["proven"]["brick"] = "0.0.1"
elif case == "blind":
    entry["reads"] = {product: ">=99" for product in entry["reads"]}
record.write_text(yaml.safe_dump(entry, sort_keys=False))
scenario, missing = model.check_scenario(path.parent)
print(f"{path.parent.as_posix()}: {brick} {version}, release {release}: "
      + ("loads" if not missing else "refused"))
for item in missing:
    print(f"  {item}")
sys.exit(1 if missing else 0)
EOF
    )
}
succeeds "it loads, naming the release" load as-is
fails "refused: another release than the brick's" load release
fails "refused: the version's test missing" load untested
fails "refused: the version's test older than the brick" load older
if grep -q '^reads:' "$GAME/$FILE"; then
    fails "refused: its tool cannot read its database" load blind
fi
rm -rf "${WORK:?}/load"

step "the commit carried onto a branch of dev"
game fetch -q origin dev
game switch -q -c "add-$BRICK-$VERSION" origin/dev
base=$(game rev-parse HEAD)
succeeds "git cherry-pick applies" game cherry-pick "$added"
files=$(game show --format= --name-only HEAD)
echo "      the commit's files on dev: $files"
if [ "$files" = "$FILE" ]; then pass "a change of one file"; else fail "not a change of one file"; fi
sbom() { (cd "$GAME" && python3 tools/go-sbom "$@" "$BRICK"); }
fails "gmctl catalogue --check fails on the one-file commit" gmctl catalogue --check
if [ -d "$GAME/bricks/$BRICK/sbom" ]; then
    fails "go-sbom check fails on it, $VERSION having no inventory" sbom check
fi

step "completed in a second commit (master spec 6.3)"
succeeds "gmctl catalogue" gmctl catalogue
if [ -d "$GAME/bricks/$BRICK/sbom" ]; then
    succeeds "go-sbom generate" sbom generate
    game add -- "bricks/$BRICK/sbom"
fi
game add -- bricks/CATALOGUE.md
game commit -q -m "$BRICK $VERSION: the catalogue and the inventory"
files=$(game show --format= --name-only HEAD)
echo "      the second commit's files:"
printf '%s\n' "$files" | sed 's/^/        /'
if [ -z "$(printf '%s\n' "$files" | grep -v -x -e bricks/CATALOGUE.md -e "bricks/$BRICK/sbom/.*" || true)" ] \
   && [ -z "$(game status --porcelain)" ]; then
    pass "the second commit holds the catalogue and the inventory alone"
else
    fail "the second commit, or what it left: $(game status --porcelain | tr '\n' ' ')"
fi
succeeds "gmctl catalogue --check passes" gmctl catalogue --check
if [ -d "$GAME/bricks/$BRICK/sbom" ]; then succeeds "go-sbom check passes" sbom check; fi
game diff --stat "$base" HEAD | sed 's/^/      /'

echo
echo "trial: $failures failed; work folder $WORK (game/: the copy, dev/: its origin)"
[ "$failures" -eq 0 ]
