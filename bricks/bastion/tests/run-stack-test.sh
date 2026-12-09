#!/bin/sh
# Stack test of the bastion brick (build plan v0.1, chunk 3, v0.2,
# chunk 7, v0.4, chunk 19a, and v0.5, chunk 17a, Done when; gate G11.2).
#
# Deploys the bastion, a PostgreSQL node and a stub web interface as a
# three-service Swarm stack (stack.test.yml), with the starter pack
# (tests/fixtures/starter, its optional data-policy.md included), the
# seed files, the stub and the secrets as external configs and secrets
# created here, then
# checks, from this host as a player would and from the GM side
# (docker exec):
#   - both containers become healthy;
#   - 0.8.0 (the owner's ruling of 2026-11-23): `player` logs in on the
#     published port with no password and no key, the client never asked
#     (BatchMode), and interactively with a terminal (ssh -tt: sshd's audit
#     record needs AUDIT_WRITE); root refused, keys not taken;
#   - the starter pack's four files are in the home, ~/report.md is writable;
#   - from the bastion, `ssh db` with the key (ServerAliveInterval 60) and
#     `psql -h db` as dba;
#   - the validator is green, and red when ~/.pgpass is broken;
#   - after the database node is replaced (new host key), `ssh db` works;
#   - after the bastion is replaced, its host key, the home and the
#     player's edits are kept, and the starter pack is not copied again;
#   - the web front (port GMTEST_BASTION_WEB_PORT): no login and no
#     challenge on any path (0.8.0), the page at / (README, story, issues,
#     data policy, in that
#     order, a README table as an HTML table, raw HTML omitted, the links
#     to the routes and nothing else; a player's edit of ~/story.md before
#     the bastion's replacement absent from it), /stub redirected, 404
#     elsewhere, and the stub reached under /stub/,
#     the path unchanged, no Authorization header upstream, the stub's own
#     challenge not passed on, 502 for a route whose upstream is down;
#   - read-only root, capabilities, `/run` volume, secrets unreadable;
#   - with the routes emptied (spec D224): the front up on port 8080, no
#     login, the page alone with no web-interface section or link (no
#     Grafana login on Access), the health check green, the data policy
#     still copied;
#   - v0.5 (master spec 7.3; spec D363, D365, D433): partners.md and
#     data-register.md copied and on the page ("Partners" then "Data
#     register" after the data policy), partners.md's
#     {{credential:demo_customer}} replaced by the mounted secret in the home
#     and on the page, the value accepted by the external lab's endpoint
#     (the stub, holding the same secret; with bash alone and with curl,
#     the players' HTTP client, run as player) and a wrong one refused; cold
#     storage's console route: GET /cold-storage/ and GET
#     /cold-storage/manifests (query kept) reach the stub as / and
#     /manifests with Host cold-storage, POST /cold-storage/shipments, any
#     other path or method under it and another partner's hostname 404;
#   - without a data policy, partners.md and data-register.md: no file, no
#     section, no link;
#   - partners.md naming a credential with no secret: the container refused;
#   - without a required starter file (issues.md): the container refused;
#   - the validator green in every state the bastion starts in;
#   - v0.6 (master spec 7.1 to 7.7, 12.1; capture W2 items 1 and 2): the
#     home at / (Sites: the routes, Reports; Documents: each starter file
#     present; Tools: each brick page), every link on it answering; the
#     documentation site /docs/<id> and /docs/bricks/<brick-id> rendered
#     from the starter pack as handed over (a player's edit of a home copy
#     changes no page), headings with GitHub's ids, links between starter
#     files rewritten to /docs/, every page open with no login; no page
#     for a brick not delivered; jq and tmux as
#     player, jq reading a Prometheus API answer (the stub's) through curl;
#     a pgBadger report made on db and copied into ~/reports/ in one hop,
#     listed and served with the sandbox header, a path outside the folder
#     and a symbolic link 404; with two routes and three documents, only
#     those on the home, no dead link; the footprint at rest;
#   - v0.7 (master spec 6.11): the bastion's brick page carries "The game
#     assistant", how to start it and how it reaches the bastion (0.8.0:
#     directly, `ssh -p <port> player@<address> '<read>'`);
#   - 0.8.0: the home's Access section first, with the SSH command shape,
#     the dba password, Grafana's login (user admin, the tools password)
#     while Grafana is routed, the partners' page while there is one; the
#     inline stylesheet's light and dark schemes.
#   - 0.9.0 (v1.1 master spec 7.2, 7.6, 8.1 to 8.4, 9.4; capture W2 §2,
#     §4, §5, §8): without the initial state and the master user's secret,
#     no state file, the console service down, no /console/, no Fogbank
#     on the home, ~/.pgpass the dba line alone, `fogbank` refused; then,
#     the initial state (tests/fixtures/fogbank-state.json, W2 §4.7's
#     example) and fogbank_admin_password (with `:`, `\`, `'` and `&`)
#     mounted: the state copied to /run/fogbank/state.json (root 0444),
#     every console page rendered from it (Servers, each server, Types and
#     prices, Events, Budget; root:www-data 0440), /console redirected, any
#     other path under it 404; Sites' "Fogbank console" and Tools'
#     /docs/fogbank; Access's managed databases row with admin's password;
#     ~/.pgpass's admin line for the managed-db server only, player 0600;
#     every read verb of `fogbank` over SSH as player, its errors' exit
#     codes, `logs --download` and the write verbs refused; a state the
#     provider rewrites re-rendered within seconds; after a restart, /run
#     holds the initial state again; pgBadger, as player, on a fixture log
#     (tests/fixtures/pgbadger-sample.log) into ~/reports/.
#   - 0.9.0, the request limits (v1.1 master spec 8.7; interfaces §13.2):
#     off, 17 pending requests written, a form with a foreign Origin posts,
#     no POST gets 429; with GM_REQUEST_LIMITS=on (docker service update),
#     the flag file, 20 concurrent requests of which 16 written and 4
#     refused with exit 3, the 17th refused (exit 3, nothing written), the
#     CLI's exit 2 and the form's 429 with the text, a foreign Origin,
#     `Origin: null` or a cross-site Sec-Fetch-Site 403 before any wrapper
#     runs, a burst of POSTs past 12 a minute plus 6 nginx's 429 page while
#     the request's page (GET) is never limited; any other value stops the
#     start; then off again.
#   - 0.10.0 (v1.2 master spec 6.6; access model 7; capture W2 §8.3 to
#     §8.5 and §9): in the games above, no panel: no /run/panel, no spool,
#     /panel/request 404, `panel` and the wrapper say the game has no
#     panel; sudo -n -l lists both wrappers in every game. Then a game with
#     a panel and no Fogbank server (tests/fixtures/panel-state.json, a
#     render's initial state, mounted in place of Fogbank's): the state
#     copied, the spool, fcgiwrap up for the panel alone; gm-panel-press's
#     refusals before the spool (an unknown button, a choice missing, extra
#     or off its list, a bad name, no sudo); presses from the CLI and the
#     form, each one file the claim's syntax takes, origin cli or console,
#     a choice as {month: <value>}; the CLI and the request's page waiting
#     for the press's history entry written by hand as the loop would
#     (running, done, refused); the form's refusals (another kind, a
#     malformed press shown with the wrapper's reason); `panel state` and
#     `panel history`; the request limits off and on for the panel alone
#     (16 pending, exit 3, the CLI's exit 2, 429, the origin check, nginx's
#     zone panel_request and its 429 page). Then the page /panel/ from the
#     initial state (every button greyed, the reason) and from a loop's
#     state written by hand (tests/fixtures/panel-state-loop.json: the
#     state and since when, a running action with its spinner, a busy
#     team's buttons greyed, a choice and a confirmation, the history), the
#     home's Sites entry and Tools' /docs/panel and /docs/panel-game (the
#     optional seed file panel.md, tests/fixtures/panel.md), a scheduled
#     handout announced at the home's top, and a route named panel refused;
#     before the panel, no Control panel on the home, /panel/ and
#     /docs/panel 404, the panel service down.
#   - 0.10.0, a schema mission's handouts (v1.2 master spec 8.3; W3 §16.2;
#     spec D806): in the games above, no mapping-v1.md, legacy-schema.sql
#     or target-schema.sql, no /docs/mapping-v1; with the panel, the three
#     optional seed files mounted (tests/fixtures/mapping-v1.md,
#     legacy-schema.sql, target-schema.sql) and the starter marker removed:
#     the three in the home, /docs/mapping-v1 rendered (its link to
#     mapping-v1.md rewritten) and linked under Documents after the issues,
#     no page for the .sql files.
#   - 0.11.0 (v1.3 master spec 6.5, 7, 8; capture W2 §2.9 of
#     specs/versions/v1.3/interfaces.md): ~/panel/, ~/panel/app-passwords/
#     and ~/fogbank/ made player 0700, their content kept by a new
#     container; the fixture's Replication block on bookings' page and in
#     `fogbank show`; data transfer out's rate in `fogbank types`, the
#     console's types and the budget's "By dimension"; the wrapper's three
#     new verbs (usage and names refused before the spool, a well-formed
#     request of each the claim's syntax takes); the CLI's
#     replication-role and drop-slot waiting for their outcome; the
#     console's three forms (drop-slot's list of the state's slots) and
#     one posted; /docs/fogbank's Replication and "Leaving Fogbank",
#     /docs/panel's password drop, /docs/bricks/bastion's out-of-bounds
#     rule.
# Everything it creates is removed on exit, volumes included.
#
# Needs: a swarm manager (docker swarm init), both images built locally:
#   docker build -t 127.0.0.1:5000/dbagm/bastion:0.11.0 bricks/bastion
#   docker build -t 127.0.0.1:5000/dbagm/postgres:0.8.0 bricks/postgres
# debian:13-slim (the stub's image), an OpenSSH client (8.4 or later) and
# curl on this host, and free TCP ports GMTEST_BASTION_PORT (default 22222)
# and GMTEST_BASTION_WEB_PORT (default 28080).
# Usage: sh bricks/bastion/tests/run-stack-test.sh
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
PG_FIXTURES=$HERE/../../postgres/tests/fixtures
STARTER=$HERE/fixtures/starter
STACK=gmtest-bastion
IMAGE=127.0.0.1:5000/dbagm/bastion:0.11.0
PG_IMAGE=127.0.0.1:5000/dbagm/postgres:0.8.0
BASTION=${STACK}_bastion
DB=${STACK}_db
NET=${STACK}_net
STUB=${STACK}_stub
STUB_IMAGE=debian:13-slim
PORT=${GMTEST_BASTION_PORT:-22222}
WPORT=${GMTEST_BASTION_WEB_PORT:-28080}
export GMTEST_BASTION_PORT=$PORT GMTEST_BASTION_WEB_PORT=$WPORT
LABEL=dbagm.test=chunk3-bastion
CONFIGS="starter_readme starter_story starter_issues starter_policy starter_partners starter_register starter_overview doc_bastion doc_postgres seed_postgresql_conf seed_pg_hba_conf envelopes stub_upstream fogbank_state panel_state starter_panel starter_mapping starter_legacy starter_target"
SECRETS="player_ssh_key player_ssh_pubkey dba_password tools_password monitoring_password http_demo_customer fogbank_admin_password"
FOGBANK_STATE=$HERE/fixtures/fogbank-state.json
PANEL_STATE=$HERE/fixtures/panel-state.json
PANEL_LOOP_STATE=$HERE/fixtures/panel-state-loop.json
VOLUMES="bastion_home bastion_hostkeys bastion_run db_pgdata db_pgconf db_home db_gmstate db_pglog db_run db_cronspool"

failures=0
pass() { printf 'PASS  %s\n' "$*"; }
fail() { printf 'FAIL  %s\n' "$*"; failures=$((failures + 1)); }
check() {  # check <description> <command...>: pass if the command succeeds
    d=$1; shift
    if "$@" >/dev/null 2>&1; then pass "$d"; else fail "$d"; fi
}
info() { printf '....  %s\n' "$*"; }

tmp=$(mktemp -d "${TMPDIR:-/tmp}/gmtest-bastion.XXXXXX")

cleanup() {
    set +e
    info "teardown"
    docker stack rm "$STACK" >/dev/null 2>&1
    i=0
    while [ "$i" -lt 60 ] && [ -n "$(docker ps -aq -f "label=com.docker.stack.namespace=$STACK")" ]; do
        sleep 1; i=$((i + 1))
    done
    i=0
    while [ "$i" -lt 30 ] && docker network inspect "$NET" >/dev/null 2>&1; do
        sleep 1; i=$((i + 1))
    done
    for v in $VOLUMES; do
        j=0
        while docker volume inspect "${STACK}_$v" >/dev/null 2>&1 && [ "$j" -lt 20 ]; do
            docker volume rm "${STACK}_$v" >/dev/null 2>&1 || sleep 1
            j=$((j + 1))
        done
    done
    for c in $CONFIGS; do docker config rm "${STACK}_$c" >/dev/null 2>&1; done
    for s in $SECRETS; do docker secret rm "${STACK}_$s" >/dev/null 2>&1; done
    rm -rf "${tmp:?}"
    left=$(docker ps -aq -f "label=com.docker.stack.namespace=$STACK")
    left="$left$(docker volume ls -q -f "name=${STACK}_")$(docker config ls -q -f "name=${STACK}_")$(docker secret ls -q -f "name=${STACK}_")"
    if [ -n "$left" ]; then
        echo "WARNING: teardown left objects behind: $left"
    else
        info "teardown complete: no container, volume, config or secret left"
    fi
}
trap cleanup EXIT
trap 'exit 130' INT TERM

for i in "$IMAGE" "$PG_IMAGE" "$STUB_IMAGE"; do
    docker image inspect "$i" >/dev/null 2>&1 || { echo "image $i not built" >&2; exit 2; }
done
# `base:` against the image's /etc/os-release (v0.6 capture W1 item 1)
if out=$(sh "$HERE/../../../tools/tests/check-base.sh" "$HERE/.." "$IMAGE"); then pass "$out"; else fail "$out"; fi
if [ -n "$(docker stack ls --format '{{.Name}}' | grep -x "$STACK" || true)" ]; then
    echo "stack $STACK already exists; remove it first" >&2
    exit 2
fi

# --- per-game material, as gmctl deploy would create it ---------------------
ssh-keygen -q -t ed25519 -N '' -C gmtest-player -f "$tmp/id"
# A password with the characters .pgpass, SQL and the home page must survive.
DBA_PASSWORD="T:$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')'q\\z"
printf '%s' "$DBA_PASSWORD" > "$tmp/dba_password"
# The tools password (Grafana's administrator's), shown on the home.
TOOLS_PASSWORD="t00ls:$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"
printf '%s' "$TOOLS_PASSWORD" > "$tmp/tools_password"
# The database node's monitoring role password (postgres 0.5.0); unused here.
printf 'mon%s' "$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')" > "$tmp/monitoring_password"
# The external lab's customer credential handed over (W4 item 1): 16
# characters of the players' alphabet, as gmctl deploy writes one.
DEMO_KEY=$(head -c 1024 /dev/urandom | LC_ALL=C tr -dc 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789' | cut -c1-16)
printf '%s' "$DEMO_KEY" > "$tmp/http_demo_customer"
[ "${#DEMO_KEY}" -eq 16 ] || { echo "could not make the credential" >&2; exit 2; }
sed "s/{{credential:demo_customer}}/$DEMO_KEY/" "$STARTER/partners.md" > "$tmp/partners.resolved"
# The managed servers' master user's password (0.9.0; master spec 7.2):
# the characters .pgpass escapes, a quote, and one the home must escape.
ADMIN_PASSWORD="F:$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')'a\\&b"
printf '%s' "$ADMIN_PASSWORD" > "$tmp/fogbank_admin_password"

docker config create -l "$LABEL" "${STACK}_starter_readme" "$STARTER/README.md" >/dev/null
docker config create -l "$LABEL" "${STACK}_starter_story" "$STARTER/story.md" >/dev/null
docker config create -l "$LABEL" "${STACK}_starter_issues" "$STARTER/issues.md" >/dev/null
docker config create -l "$LABEL" "${STACK}_starter_policy" "$STARTER/data-policy.md" >/dev/null
docker config create -l "$LABEL" "${STACK}_starter_partners" "$STARTER/partners.md" >/dev/null
docker config create -l "$LABEL" "${STACK}_starter_register" "$STARTER/data-register.md" >/dev/null
docker config create -l "$LABEL" "${STACK}_starter_overview" "$STARTER/network-overview.md" >/dev/null
docker config create -l "$LABEL" "${STACK}_doc_bastion" "$HERE/../docs/player.md" >/dev/null
docker config create -l "$LABEL" "${STACK}_doc_postgres" "$HERE/../../postgres/docs/player.md" >/dev/null
docker config create -l "$LABEL" "${STACK}_seed_postgresql_conf" "$PG_FIXTURES/postgresql.conf" >/dev/null
docker config create -l "$LABEL" "${STACK}_seed_pg_hba_conf" "$PG_FIXTURES/pg_hba.conf" >/dev/null
docker config create -l "$LABEL" "${STACK}_envelopes" "$PG_FIXTURES/envelopes.conf" >/dev/null
docker config create -l "$LABEL" "${STACK}_stub_upstream" "$HERE/fixtures/stub-upstream.pl" >/dev/null
docker config create -l "$LABEL" "${STACK}_fogbank_state" "$FOGBANK_STATE" >/dev/null
docker config create -l "$LABEL" "${STACK}_panel_state" "$PANEL_STATE" >/dev/null
docker config create -l "$LABEL" "${STACK}_starter_panel" "$HERE/fixtures/panel.md" >/dev/null
docker config create -l "$LABEL" "${STACK}_starter_mapping" "$HERE/fixtures/mapping-v1.md" >/dev/null
docker config create -l "$LABEL" "${STACK}_starter_legacy" "$HERE/fixtures/legacy-schema.sql" >/dev/null
docker config create -l "$LABEL" "${STACK}_starter_target" "$HERE/fixtures/target-schema.sql" >/dev/null

docker secret create -l "$LABEL" "${STACK}_player_ssh_key" "$tmp/id" >/dev/null
docker secret create -l "$LABEL" "${STACK}_player_ssh_pubkey" "$tmp/id.pub" >/dev/null
docker secret create -l "$LABEL" "${STACK}_dba_password" "$tmp/dba_password" >/dev/null
docker secret create -l "$LABEL" "${STACK}_tools_password" "$tmp/tools_password" >/dev/null
docker secret create -l "$LABEL" "${STACK}_monitoring_password" "$tmp/monitoring_password" >/dev/null
docker secret create -l "$LABEL" "${STACK}_http_demo_customer" "$tmp/http_demo_customer" >/dev/null
docker secret create -l "$LABEL" "${STACK}_fogbank_admin_password" "$tmp/fogbank_admin_password" >/dev/null

info "deploying stack $STACK (bastion published on ports $PORT and $WPORT)"
docker stack deploy --resolve-image never -c "$HERE/stack.test.yml" "$STACK" >/dev/null 2>&1

# From here on, every check records its own result; keep going on failure.
set +e

container() { docker ps -q -f "label=com.docker.swarm.service.name=$1" -f status=running | head -n 1; }
wait_healthy() {  # wait_healthy <service> [old-container-id]: prints the healthy container id
    i=0
    while [ "$i" -lt 180 ]; do
        c=$(container "$1")
        if [ -n "$c" ] && [ "$c" != "${2:-}" ] \
           && [ "$(docker inspect -f '{{.State.Health.Status}}' "$c" 2>/dev/null)" = healthy ]; then
            echo "$c"
            return 0
        fi
        sleep 2; i=$((i + 2))
    done
    return 1
}

for s in "$BASTION" "$DB"; do
    if c=$(wait_healthy "$s"); then
        pass "$s deployed and container healthy ($c)"
    else
        fail "$s did not become healthy"
        docker service ps --no-trunc "$s" || true
        docker service logs --tail 60 "$s" 2>&1 || true
        exit 1
    fi
done
B=$(container "$BASTION")
D=$(container "$DB")

# --- players' side: login with no password on the published port ------------------
# BatchMode: the client may never prompt; no key offered, no agent.
SSH_OPTS="-p $PORT -o UserKnownHostsFile=$tmp/known_hosts -o StrictHostKeyChecking=accept-new -o LogLevel=ERROR -o ConnectTimeout=10 -o BatchMode=yes -o PubkeyAuthentication=no -o IdentityAgent=none -o IdentitiesOnly=yes"
pb() {  # pb <command>: run <command> on the bastion as player, logged in with no password
    timeout 120 ssh $SSH_OPTS player@127.0.0.1 "$@" </dev/null
}
gm() { docker exec -i "$B" "$@"; }
hostkey() { ssh-keyscan -T 5 -t ed25519 -p "$PORT" 127.0.0.1 2>/dev/null | ssh-keygen -lf - 2>/dev/null | cut -d' ' -f2; }

u=$(pb id -un 2>&1)
[ "$u" = player ] && pass "login as player on port $PORT with no password and no key, never prompted (BatchMode)" \
    || fail "login with no password: $u"
w=$(timeout 30 ssh -v $SSH_OPTS player@127.0.0.1 true </dev/null 2>&1 | grep -i 'Authenticated to' || true)
case $w in *"using \"none\""*) pass "the client authenticated with OpenSSH's none method ($w)" ;;
    *) fail "authentication method: $w" ;; esac
# An interactive login (a terminal, as players open it): sshd writes an audit
# record for it, which needs AUDIT_WRITE; without it the session is cut at once.
w=$(printf 'tty; echo "interactive-$((40 + 2))"; exit\n' | timeout 30 ssh -tt $SSH_OPTS player@127.0.0.1 2>&1 | tr -d '\r')
# The terminal's echo of the input never holds interactive-42: only the shell's output does.
if printf '%s\n' "$w" | grep -q '/dev/pts/' && printf '%s\n' "$w" | grep -q 'interactive-42'; then
    pass "interactive login with a terminal (ssh -tt): a shell, its output on /dev/pts"
else
    fail "interactive login (ssh -tt): $w"
fi
w=$(timeout 30 ssh -tt $SSH_OPTS player@127.0.0.1 'tty; echo done' </dev/null 2>&1 | tr -d '\r')
printf '%s\n' "$w" | grep -q '^/dev/pts/' && printf '%s\n' "$w" | grep -qx done \
    && pass "a command with a terminal (ssh -tt <command>)" || fail "ssh -tt <command>: $w"
check "root login refused" sh -c "! timeout 30 ssh $SSH_OPTS root@127.0.0.1 true </dev/null"
# Keys are not taken (pubkeyauthentication no, below); an SSH client
# always tries `none` first, which now lets player in, so a key login
# cannot be told apart from outside.
check "no forwarding: ssh -R refused" sh -c "! timeout 30 ssh $SSH_OPTS -o ExitOnForwardFailure=yes -R 40999:127.0.0.1:9 player@127.0.0.1 true </dev/null"
eff=$(gm sshd -T -f /etc/ssh/sshd_config 2>/dev/null | grep -E '^(passwordauthentication|permitemptypasswords|pubkeyauthentication|permitrootlogin|allowtcpforwarding|persourcepenalties|allowusers) ' | sort | tr '\n' ';')
[ "$eff" = "allowtcpforwarding no;allowusers player;passwordauthentication yes;permitemptypasswords yes;permitrootlogin no;persourcepenalties no;pubkeyauthentication no;" ] \
    && pass "sshd effective settings ($eff)" || fail "sshd effective settings: $eff"
w=$(gm awk -F: '$2 == "" { print $1 }' /etc/shadow)
[ "$w" = player ] && pass "only player has an empty password in /etc/shadow" || fail "empty passwords in /etc/shadow: $w"

# --- home and starter pack ------------------------------------------------------
ok=1
for f in README.md story.md issues.md data-policy.md data-register.md network-overview.md; do
    [ "$(pb cat "$f" 2>&1)" = "$(cat "$STARTER/$f")" ] || ok=0
done
[ "$ok" = 1 ] && pass "starter pack copied into the home (README.md, story.md, issues.md, data-policy.md, data-register.md, network-overview.md)" \
    || fail "starter pack content"
w=$(pb cat partners.md 2>&1)
if [ "$w" = "$(cat "$tmp/partners.resolved")" ] && ! printf '%s' "$w" | grep -q '{{credential:'; then
    pass "~/partners.md copied with its placeholder replaced by the credential handed over"
else
    fail "~/partners.md: $w"
fi
# The value as the players read it, sent to the external lab's endpoint
# (the stub, holding the same secret) from the bastion, with bash alone.
order() {  # order <key>: the status line northfield-lab:9090 answers GET /orders with
    pb "exec 3<>/dev/tcp/northfield-lab/9090 && printf 'GET /orders HTTP/1.0\r\nHost: northfield-lab\r\nAuthorization: Bearer %s\r\n\r\n' '$1' >&3 && head -n 1 <&3 | tr -d '\r'" 2>&1
}
key=$(pb "sed -n 's/^- key: \`\(.*\)\`$/\1/p' partners.md" 2>&1)
i=0
while [ "$i" -lt 30 ] && ! order "$key" | grep -q '^HTTP/1.1 '; do sleep 2; i=$((i + 2)); done
w=$(order "$key")
[ "$key" = "$DEMO_KEY" ] && [ "$w" = "HTTP/1.1 200 OK" ] \
    && pass "the credential read in ~/partners.md is accepted by the partner's endpoint ($w)" \
    || fail "the credential at the partner: key '$key', $w"
w=$(order "wrong$key")
[ "$w" = "HTTP/1.1 401 Unauthorized" ] && pass "a wrong credential is refused by the partner's endpoint ($w)" \
    || fail "a wrong credential at the partner: $w"
# The players' HTTP client (access model 4; gate G11.2): curl, run as player.
w=$(pb "curl --version | head -n 1" 2>&1) || true
case $w in "curl "*) pass "curl runs as player on the bastion ($w)" ;; *) fail "curl --version as player: $w" ;; esac
w=$(pb "curl -s -m 10 -o /dev/null -w '%{http_code}' -H 'Authorization: Bearer $key' http://northfield-lab:9090/orders" 2>&1) || true
[ "$w" = 200 ] && pass "the credential accepted by the partner's endpoint through curl, as player ($w)" \
    || fail "curl to the partner with the credential: $w"
# The general-use tools (master spec 7.7; gate G6): jq and tmux, as player;
# jq reading Prometheus' API (the stub answers its form) through curl.
w=$(pb "jq --version" 2>&1)
case $w in jq-1.*) pass "jq runs as player ($w)" ;; *) fail "jq --version as player: $w" ;; esac
w=$(pb "curl -s -m 10 'http://stub:9090/api/v1/query?query=up' | jq -r '.data.result[0].value[1]'" 2>&1)
[ "$w" = 1 ] && pass "jq reads a Prometheus API answer through curl, as player ($w)" \
    || fail "curl | jq on the API: $w"
w=$(pb "tmux -V && tmux new-session -d -s gmtest 'sleep 60' && tmux has-session -t gmtest && tmux kill-server && echo ok" 2>&1)
case $w in "tmux "*ok) pass "tmux runs a session as player ($(printf '%s' "$w" | head -n 1))" ;;
    *) fail "tmux as player: $w" ;; esac
pb "echo 'audit notes' > ~/report.md" && pass "~/report.md is writable" || fail "~/report.md not writable"
m=$(gm stat -c '%a %U:%G' /home/player /home/player/.ssh /home/player/.ssh/id_ed25519 /home/player/.pgpass /home/player/.gm-starter-copied /etc/shadow /home/player/reports | tr '\n' ' ')
[ "$m" = "751 player:player 700 player:player 600 player:player 600 player:player 444 root:root 640 root:shadow 755 player:player " ] \
    && pass "ownership and modes set by the entrypoint ($m)" || fail "ownership and modes: $m"

# --- inner hop: SSH with the key, psql as dba ----------------------------------------
u=$(pb ssh db id -un 2>&1)
[ "$u" = player ] && pass "from the bastion: ssh db with the key, no host-key prompt" || fail "ssh db: $u"
w=$(pb "psql -h db -XAtc 'select current_user, current_setting(\$\$server_version_num\$\$)'" 2>&1)
case $w in "dba|19"*) pass "from the bastion: psql -h db as dba through ~/.pgpass ($w)" ;; *) fail "psql -h db: $w" ;; esac
check "no known_hosts entry kept for in-game names" sh -c "! docker exec $B test -e /home/player/.ssh/known_hosts"
w=$(pb ssh -G db 2>&1 | grep -i '^serveraliveinterval ' || true)
[ "$w" = "serveraliveinterval 60" ] && pass "inner hop keeps an idle flow alive ($w)" || fail "ssh -G db: '$w'"
dbip=$(pb getent hosts db 2>/dev/null | head -n 1 | cut -d" " -f1)
out=$(pb ssh -o BatchMode=yes "$dbip" true 2>&1)
case $out in *"Host key verification failed"*) pass "dotted names ($dbip) keep OpenSSH's host-key checks" ;;
    *) fail "dotted name $dbip: $out" ;; esac

# --- validator ------------------------------------------------------------------
out=$(pb gm-validate 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "gm-validate green (exit 0: $out)" || fail "gm-validate: exit $rc: $out"
out=$(docker exec -u player "$B" /opt/gm/validator/validate.sh 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "GM run of the validator as player green (exit 0)" || fail "GM validator: exit $rc: $out"
out=$(docker exec "$B" /opt/gm/validator/validate.sh 2>&1); rc=$?
[ "$rc" -eq 2 ] && pass "validator run as root is an ERROR (exit 2)" || fail "validator as root: exit $rc: $out"
pb chmod 0644 .pgpass
out=$(pb gm-validate 2>&1); rc=$?
if [ "$rc" -eq 1 ] && printf '%s' "$out" | grep -q '^RED pgpass: '; then
    pass "gm-validate red on a loose ~/.pgpass (exit 1: $out)"
else
    fail "loose .pgpass: exit $rc: $out"
fi
pb chmod 0600 .pgpass
out=$(pb gm-validate 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "gm-validate green again after fixing" || fail "after fix: exit $rc: $out"

# --- database node replaced: new host key, ssh db still works ------------------------
fp_db=$(pb "ssh-keyscan -T 5 -t ed25519 db 2>/dev/null | ssh-keygen -lf - | cut -d' ' -f2" 2>/dev/null)
info "replacing the database node (docker service update --force)"
docker service update --force --detach "$DB" >/dev/null 2>&1
if D2=$(wait_healthy "$DB" "$D"); then
    pass "new database container healthy ($D2)"
else
    fail "new database container did not become healthy"
fi
fp_db2=$(pb "ssh-keyscan -T 5 -t ed25519 db 2>/dev/null | ssh-keygen -lf - | cut -d' ' -f2" 2>/dev/null)
[ -n "$fp_db" ] && [ -n "$fp_db2" ] && [ "$fp_db" != "$fp_db2" ] \
    && pass "the database node's host key changed ($fp_db -> $fp_db2)" || fail "db host key: '$fp_db' -> '$fp_db2'"
u=$(pb ssh db id -un 2>&1)
[ "$u" = player ] && pass "ssh db still works after the node replacement" || fail "ssh db after replacement: $u"

# ~/panel/, ~/panel/app-passwords/ and ~/fogbank/ (0.11.0; W2 §2.9).
m=$(gm stat -c '%a %U:%G' /home/player/panel /home/player/panel/app-passwords /home/player/fogbank | tr '\n' ' ')
[ "$m" = "700 player:player 700 player:player 700 player:player " ] \
    && pass "~/panel/, ~/panel/app-passwords/ and ~/fogbank/ made, player 0700 ($m)" \
    || fail "the players' panel and fogbank folders: $m"
# --- bastion replaced: host key, home and edits kept ------------------------------
fp=$(hostkey)
pb "echo 'my notes' >> README.md" || fail "player edits README.md"
pb "mkdir -p ~/panel/app-passwords/db-new && printf 'Choose-Your-Own-1\n' > ~/panel/app-passwords/db-new/app_rw \
    && chmod 600 ~/panel/app-passwords/db-new/app_rw && mkdir -p ~/fogbank/bookings && chmod 755 ~/fogbank" \
    || fail "player writes in ~/panel/app-passwords/ and ~/fogbank/"
pb "echo 'player edit of the story' >> story.md" || fail "player edits story.md"
info "replacing the bastion (docker service update --force)"
docker service update --force --detach "$BASTION" >/dev/null 2>&1
if B2=$(wait_healthy "$BASTION" "$B"); then
    pass "new bastion container healthy ($B2)"
    B=$B2
else
    fail "new bastion container did not become healthy"
fi
fp2=$(hostkey)
[ -n "$fp" ] && [ "$fp" = "$fp2" ] && pass "bastion host key kept across a new container ($fp)" || fail "bastion host key: '$fp' -> '$fp2'"
u=$(pb id -un 2>&1)
[ "$u" = player ] && pass "login with no password on the new bastion (known_hosts unchanged)" || fail "login after replacement: $u"
w=$(pb cat report.md 2>&1)
[ "$w" = "audit notes" ] && pass "~/report.md kept in a new container" || fail "report.md after replacement: $w"
w=$(pb tail -n 1 README.md 2>&1)
[ "$w" = "my notes" ] && pass "player's starter-pack edits kept (not copied again)" || fail "README.md after replacement: $w"
w=$(pb "cat ~/panel/app-passwords/db-new/app_rw; stat -c '%a' ~/fogbank; ls ~/fogbank" 2>&1 | tr '\n' ' ')
[ "$w" = "Choose-Your-Own-1 755 bookings " ] \
    && pass "~/panel/app-passwords/ and ~/fogbank/ kept as the players left them by a new container ($w)" \
    || fail "the players' folders after replacement: $w"
u=$(pb ssh db id -un 2>&1)
[ "$u" = player ] && pass "inner hop works from the new bastion" || fail "ssh db from new bastion: $u"
out=$(pb gm-validate 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "gm-validate green in the new container" || fail "validator in new container: exit $rc: $out"

# --- web front ---------------------------------------------------------------------
# The stub has no health check: wait until the front reaches it.
URL=http://127.0.0.1:$WPORT
web() {  # web <curl options...>: status code; headers in $tmp/h, body in $tmp/b
    curl -s -m 10 -D "$tmp/h" -o "$tmp/b" -w '%{http_code}' "$@" 2>/dev/null
}
sections() {  # sections <page>: its section ids, in order, space-separated
    grep -o '<section id="[a-z-]*">' "$1" | sed 's/^<section id="\(.*\)">$/\1/' | tr '\n' ' '
}
links() {  # links <page>: every href in it, in order, space-separated
    grep -o 'href="[^"]*"' "$1" | sed 's/^href="\(.*\)"$/\1/' | tr '\n' ' '
}
section() {  # section <page> <id>: that section's HTML
    sed -n "/<section id=\"$2\">/,/<\/section>/p" "$1"
}
homelinks() {  # homelinks <page>: the hrefs of the home outside its Access section
    sed "/<section id=\"access\">/,/<\/section>/d" "$1" > "$1.noaccess"
    links "$1.noaccess"
}
i=0
while [ "$i" -lt 60 ] && [ "$(web "$URL/stub/")" != 200 ]; do
    sleep 2; i=$((i + 2))
done
# No login on the front (0.8.0): no challenge on any path, the front's own
# answers included (the page, a path outside the routes, a route without
# its trailing slash).
bad=
for p in / /stub/ /nothing/ /stub /docs/readme /reports/; do
    code=$(web "$URL$p")
    case $code in 200|301|404) ;; *) bad="$bad $p:$code" ;; esac
    ! grep -qi '^WWW-Authenticate:' "$tmp/h" || bad="$bad $p:challenge"
done
[ -z "$bad" ] && pass "web front with no credentials: no 401 and no challenge (/, /stub/, /nothing/, /stub, /docs/readme, /reports/)" \
    || fail "web front with no credentials:$bad"
# Credentials a browser still sends change nothing, and never go upstream.
code=$(web -u "player:$TOOLS_PASSWORD" "$URL/stub/graph?g0.expr=up")
if [ "$code" = 200 ] && grep -qx 'GET /stub/graph?g0.expr=up HTTP/1.1' "$tmp/b"; then
    pass "the stub reached under /stub/, path and query unchanged, a browser's credentials ignored"
else
    fail "/stub/ with credentials: $code $(head -n 2 "$tmp/b")"
fi
check "no Authorization header reaches the upstream" sh -c "! grep -qi '^authorization:' $tmp/b"
code=$(web "$URL/stub/graph?g0.expr=up")
if [ "$code" = 200 ] && grep -qx 'GET /stub/graph?g0.expr=up HTTP/1.1' "$tmp/b"; then
    pass "with no credentials: the stub reached under /stub/, path and query unchanged"
else
    fail "with no credentials: $code $(head -n 2 "$tmp/b")"
fi
check "the upstream sees the front's Host (127.0.0.1:$WPORT)" grep -qix "host: 127.0.0.1:$WPORT" "$tmp/b"
check "the upstream sees X-Forwarded-Proto http" grep -qix 'x-forwarded-proto: http' "$tmp/b"
check "the upstream's own challenge is not passed on" sh -c "! grep -qi '^www-authenticate:' $tmp/h"
code=$(web "$URL/stub")
[ "$code" = 301 ] && grep -qi '^Location: /stub/' "$tmp/h" \
    && pass "/stub redirects to /stub/" || fail "/stub: $code $(grep -i '^location' "$tmp/h")"
code=$(web "$URL/")
[ "$code" = 200 ] && grep -qi '^Content-Type: text/html; charset=utf-8' "$tmp/h" \
    && pass "/ with no credentials: the page, HTML in UTF-8" \
    || fail "/: $code $(tr -d '\r' < "$tmp/h" | grep -i '^content-type')"
w=$(sections "$tmp/b")
[ "$w" = "access sites documents " ] && pass "the home: Access, then Sites, then Documents ($w)" || fail "the home's sections: $w"
# The Access section (the owner's ruling of 2026-11-23): every credential,
# with its value; the dba password as ~/.pgpass holds it (HTML-escaped).
dba_html=$(printf '%s' "$DBA_PASSWORD" | sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g' -e 's/"/\&quot;/g')
section "$tmp/b" access > "$tmp/access"
if grep -qF '<code>ssh -p &lt;port&gt; player@&lt;address&gt;</code>' "$tmp/access" \
   && grep -qF 'User <code>player</code>, no password' "$tmp/access" \
   && grep -qF "Role <code>dba</code>, password <code>$dba_html</code>" "$tmp/access" \
   && grep -qF '<code>~/.pgpass</code>' "$tmp/access" \
   && grep -qF "user <code>admin</code>, password <code>$TOOLS_PASSWORD</code>" "$tmp/access" \
   && grep -qF '<a href="/docs/partners">Partners</a>' "$tmp/access"; then
    pass "Access: the SSH command (player, no password), the dba password, Grafana's login (admin, the tools password), the partners' page"
else
    fail "Access: $(cat "$tmp/access")"
fi
w=$(links "$tmp/access")
[ "$w" = "/cold-storage/ /grafana/ /other/ /stub/ /docs/partners " ] \
    && pass "Access: each route and the partners' page linked ($w)" || fail "Access links: $w"
[ "$(grep -c 'No login' "$tmp/access")" = 4 ] \
    && pass "Access: the front and the routes without a login of their own say so (4)" \
    || fail "Access: 'No login' $(grep -c 'No login' "$tmp/access") times"
grep -q 'prefers-color-scheme: dark' "$tmp/b" && grep -q 'max-width: 58rem' "$tmp/b" && ! grep -qi -e '<link' -e '<script' -e 'url(' "$tmp/b" \
    && pass "the home's inline stylesheet: light and dark schemes, a max width, no external resource" \
    || fail "the home's stylesheet: $(sed -n '/<style>/,/<\/style>/p' "$tmp/b" | head -n 5)"
grep -q '<h1>Story (stack test)</h1>' "$tmp/b" \
    && grep -q "what Story (stack test) handed over at the mission's start" "$tmp/b" \
    && pass "the home's header names the customer from the story's heading" \
    || fail "the home's header: $(sed -n '/<header>/,/<\/header>/p' "$tmp/b")"
HOME_ALL="/cold-storage/ /grafana/ /other/ /stub/ /reports/ /docs/readme /docs/story /docs/issues /docs/data-policy /docs/partners /docs/data-register /docs/network-overview /docs/bricks/bastion /docs/bricks/postgres "
w=$(homelinks "$tmp/b")
[ "$w" = "$HOME_ALL" ] \
    && pass "the home's links: the routes, Reports, the seven documents, then Tools, nothing else ($w)" \
    || fail "the home's links: $w"
section "$tmp/b" documents | grep -q '<h3>Tools</h3>' && section "$tmp/b" documents \
    | grep -q '<a href="/docs/bricks/postgres">PostgreSQL node — player notes</a>' \
    && pass "Tools: each brick page by its heading" || fail "Tools: $(section "$tmp/b" documents)"
dead=
for p in $(links "$tmp/b"); do
    case $p in /docs/*|/reports/) ;; *) continue ;; esac
    code=$(web "$URL$p")
    [ "$code" = 200 ] || dead="$dead $p:$code"
done
[ -z "$dead" ] && pass "every page the home links answers 200, with no login" \
    || fail "dead links:$dead"
page() {  # page <path>: GET, no credentials; body in $tmp/b
    web "$URL$1"
}
code=$(page /docs/partners)
if [ "$code" = 200 ] && grep -q "<code>$DEMO_KEY</code>" "$tmp/b" && ! grep -q 'credential:' "$tmp/b" \
   && grep -q '<h2 id="northfield-veterinary-laboratories">' "$tmp/b"; then
    pass "/docs/partners: the credential handed over, no placeholder, its headings' ids"
else
    fail "/docs/partners: $code $(grep -e '<h' -e 'key' "$tmp/b")"
fi
grep -qi '^Content-Type: text/html; charset=utf-8' "$tmp/h" && grep -q '<a href="/">Home</a>' "$tmp/b" \
    && pass "a page under /docs/: HTML in UTF-8, a link home" || fail "/docs/partners headers: $(cat "$tmp/h")"
code=$(page /docs/network-overview)
if [ "$code" = 200 ] && grep -q '<a href="/docs/partners#northfield-veterinary-laboratories">' "$tmp/b" \
   && grep -q '<a href="#db">db</a>' "$tmp/b" && grep -q '<h3 id="db">db</h3>' "$tmp/b"; then
    pass "/docs/network-overview: its links to partners.md point to /docs/partners#<anchor>, its own anchors resolve"
else
    fail "/docs/network-overview: $code $(grep -e 'href' -e '<h' "$tmp/b")"
fi
code=$(page /docs/readme)
grep -q '<td>db</td>' "$tmp/b" && grep -q '<table>' "$tmp/b" \
    && pass "/docs/readme: the README's table rendered as an HTML table" || fail "README table: $code"
grep -q 'raw HTML omitted' "$tmp/b" && ! grep -qi '<script' "$tmp/b" \
    && pass "raw HTML not passed through (the README's <script> omitted)" || fail "raw HTML in /docs/readme"
page /docs/data-policy >/dev/null; grep -q '<h1 id="data-policy-stack-test">Data policy (stack test)</h1>' "$tmp/b" \
    && pass "/docs/data-policy rendered" || fail "/docs/data-policy: $(grep '<h1' "$tmp/b")"
page /docs/data-register >/dev/null; grep -q '>Data register (stack test)</h1>' "$tmp/b" \
    && pass "/docs/data-register rendered" || fail "/docs/data-register: $(grep '<h1' "$tmp/b")"
code=$(page /docs/story)
if pb grep -qx "'player edit of the story'" story.md && [ "$code" = 200 ] \
   && ! grep -q 'player edit of the story' "$tmp/b" && grep -q 'A fictional customer' "$tmp/b" \
   && page /docs/readme >/dev/null && ! grep -q 'my notes' "$tmp/b"; then
    pass "the pages show the starter pack as handed over: the player's ~/story.md and ~/README.md edits absent after a restart"
else
    fail "the pages and the player's edits: $code $(cat "$tmp/b")"
fi
code=$(page /docs/bricks/postgres)
[ "$code" = 200 ] && grep -q '>PostgreSQL node — player notes</h1>' "$tmp/b" \
    && pass "/docs/bricks/postgres: the brick's player documentation" || fail "/docs/bricks/postgres: $code"
code=$(page /docs/bricks/bastion)
if [ "$code" = 200 ] && grep -q '<h2 id="the-game-assistant">The game assistant</h2>' "$tmp/b" \
   && grep -q 'tools/play assistant' "$tmp/b" && grep -qF "ssh -p &lt;port&gt; player@&lt;address&gt; '&lt;read&gt;'" "$tmp/b"; then
    pass "/docs/bricks/bastion: \"The game assistant\", how to start it and how it reaches the bastion directly (0.8.0)"
else
    fail "/docs/bricks/bastion: $code $(grep -e '<h2' "$tmp/b")"
fi
grep -q '<h2 id="out-of-bounds">Out of bounds</h2>' "$tmp/b" \
    && grep -qF 'A physical replication command against a Fogbank managed' "$tmp/b" \
    && pass "/docs/bricks/bastion: \"Out of bounds\", the physical replication rule (0.11.0)" \
    || fail "/docs/bricks/bastion: no out-of-bounds rule"
bad=
for p in /docs/bricks/api /docs/bricks/scheduler /docs/nothing /docs/ /docs/readme.html /docs/bricks/; do
    code=$(page "$p")
    [ "$code" = 404 ] || bad="$bad $p:$code"
done
[ -z "$bad" ] && pass "no page for a brick not delivered, nor any other path under /docs/ (404)" \
    || fail "under /docs/, not 404:$bad"

# --- reports (master spec 7.5) ---------------------------------------------------
# A pgBadger report made on db and brought in one hop, then opened; the
# format and prefix given, the fresh log too short for pgBadger to guess them.
w=$(pb "ssh db \"pgbadger -q -f stderr --prefix '%t [%p]: user=%u,db=%d,app=%a,client=%h ' -o pgbadger.html /var/log/postgresql/postgresql-*.log\" && scp -q db:pgbadger.html ~/reports/ && ls ~/reports" 2>&1)
[ "$w" = pgbadger.html ] && pass "a pgBadger report made on db and copied into ~/reports/ in one hop" \
    || fail "pgBadger into ~/reports/: $w"
code=$(page /reports/)
[ "$code" = 200 ] && grep -q '<a href="pgbadger.html">pgbadger.html</a>' "$tmp/b" \
    && grep -qi '^Content-Security-Policy: sandbox allow-scripts' "$tmp/h" \
    && pass "/reports/: the listing, with the sandbox header" || fail "/reports/: $code $(cat "$tmp/h")"
code=$(page /reports/pgbadger.html)
if [ "$code" = 200 ] && grep -qi '^Content-Type: text/html' "$tmp/h" \
   && grep -qi '^Content-Security-Policy: sandbox allow-scripts' "$tmp/h" && grep -qi 'pgbadger' "$tmp/b"; then
    pass "/reports/pgbadger.html served as HTML with Content-Security-Policy: sandbox allow-scripts"
else
    fail "/reports/pgbadger.html: $code $(tr -d '\r' < "$tmp/h")"
fi
code=$(web "$URL/reports/pgbadger.html")
[ "$code" = 200 ] && pass "/reports/pgbadger.html with no credentials: 200" || fail "/reports/ with no credentials: $code"
code=$(page /reports)
[ "$code" = 301 ] && pass "/reports redirects to /reports/" || fail "/reports: $code"
pb "ln -s /etc/passwd ~/reports/passwd && ln -s / ~/reports/root && ln -s ~ ~/reports/home" >/dev/null 2>&1
bad=
for p in /reports/passwd /reports/root/etc/passwd /reports/home/report.md /reports/../report.md \
         /reports/%2e%2e/report.md /reports/nothing.html; do
    code=$(web --path-as-is "$URL$p")
    [ "$code" = 404 ] || bad="$bad $p:$code"
done
code=$(web -X POST -d x "$URL/reports/pgbadger.html")
[ "$code" = 404 ] || bad="$bad POST:$code"
[ -z "$bad" ] && pass "nothing outside ~/reports/ served: a link, a path out of it, a missing file, a POST, all 404" \
    || fail "outside ~/reports/:$bad"
pb "rm -f ~/reports/passwd ~/reports/root ~/reports/home" >/dev/null 2>&1
code=$(web "$URL/nothing/")
[ "$code" = 404 ] && grep -qx 'No web interface at this path; see /' "$tmp/b" \
    && pass "a path outside the routes: 404" || fail "/nothing/: $code $(head -n 2 "$tmp/b")"
code=$(web "$URL/nothing")
[ "$code" = 404 ] && pass "a path outside the routes, no trailing slash: 404" || fail "/nothing: $code"
code=$(web "$URL/other/")
[ "$code" = 502 ] && pass "a route whose upstream is down: 502" || fail "/other/: $code"
# Cold storage's console (master spec 7.3, spec D363; W4 item 1): GET / and
# GET /manifests only, under the partner's hostname.
code=$(web "$URL/cold-storage/")
if [ "$code" = 200 ] && grep -qx 'GET / HTTP/1.1' "$tmp/b" && grep -qix 'host: cold-storage' "$tmp/b" \
   && ! grep -qi '^authorization:' "$tmp/b"; then
    pass "console: GET /cold-storage/ reaches cold storage as GET / with Host cold-storage, no Authorization"
else
    fail "console GET /cold-storage/: $code $(head -n 3 "$tmp/b")"
fi
code=$(web "$URL/cold-storage/manifests?type=wal&from=2026-11-01")
if [ "$code" = 200 ] && grep -qx 'GET /manifests?type=wal&from=2026-11-01 HTTP/1.1' "$tmp/b" \
   && grep -qix 'host: cold-storage' "$tmp/b"; then
    pass "console: GET /cold-storage/manifests reaches /manifests, its query string kept"
else
    fail "console GET /cold-storage/manifests: $code $(head -n 2 "$tmp/b")"
fi
code=$(web "$URL/cold-storage")
[ "$code" = 301 ] && pass "console: /cold-storage redirects to /cold-storage/" || fail "/cold-storage: $code"
for req in "POST /cold-storage/shipments" "GET /cold-storage/shipments" "POST /cold-storage/manifests" \
           "PUT /cold-storage/" "DELETE /cold-storage/manifests" "GET /cold-storage/manifests/x" \
           "GET /northfield-lab/" "GET /northfield-lab/orders" "GET /partners-api/"; do
    code=$(web -X "${req%% *}" -d '{}' "$URL${req#* }")
    if [ "$code" = 404 ] && grep -qx 'No web interface at this path; see /' "$tmp/b"; then
        pass "console: $req refused (404, never forwarded)"
    else
        fail "console: $req: $code $(head -n 2 "$tmp/b")"
    fi
done
code=$(web "$URL/cold-storage/manifests")
[ "$code" = 200 ] && pass "console: with no credentials, 200" || fail "console with no credentials: $code"
code=$(web "$URL/stub/")
[ "$code" = 200 ] && pass "the other routes still answer" || fail "/stub/ after /other/: $code"
# No status file in this stack (no partner's status page): the s6 service
# status-pages stays down, /status/ answers 404 (master spec 7.6).
st=$(gm /command/s6-svstat -o up,wantedup /run/service/status-pages 2>&1)
code=$(web "$URL/status/northfield-lab/")
[ "$st" = "false false" ] && [ "$code" = 404 ] \
    && pass "without the status file: status-pages down ($st), /status/northfield-lab/ 404" \
    || fail "without the status file: status-pages $st, /status/: $code"
# No Fogbank server in this game yet (0.9.0): no initial state, no master
# user's secret; the bastion is 0.8.0's.
st=$(gm /command/s6-svstat -o up,wantedup /run/service/console 2>&1)
code=$(web "$URL/console/")
[ "$st" = "false false" ] && [ "$code" = 404 ] \
    && pass "without the initial state: console down ($st), /console/ 404" \
    || fail "without the initial state: console $st, /console/: $code"
check "without the initial state: no /run/fogbank" sh -c "! docker exec $B test -e /run/fogbank"
web "$URL/" >/dev/null
check "without the initial state: no Fogbank on the home" sh -c "! grep -qi -e fogbank -e '/console' $tmp/b"
pgpass_escape() { printf '%s' "$1" | sed 's/[\\:]/\\&/g'; }
printf '*:*:*:dba:%s\n' "$(pgpass_escape "$DBA_PASSWORD")" > "$tmp/pgpass.dba"
gm cat /home/player/.pgpass > "$tmp/pgpass"
cmp -s "$tmp/pgpass" "$tmp/pgpass.dba" && pass "without the master user's secret: ~/.pgpass holds dba's line alone" \
    || fail "without the master user's secret, ~/.pgpass: $(sed 's/:[^:]*$/:.../' "$tmp/pgpass")"
w=$(pb fogbank servers 2>&1); rc=$?
[ "$rc" = 1 ] && [ "$w" = "fogbank: no Fogbank state (/run/fogbank/state.json: No such file or directory)" ] \
    && pass "without the state file, fogbank servers exits 1 ($w)" || fail "fogbank without a state: exit $rc: $w"
# Nor the request path (0.9.0; master spec 8.3, 8.5): fcgiwrap down, no
# socket directory, no spool, /console/request 404; the wrapper finds no
# spool (exit 1).
st=$(gm /command/s6-svstat -o up,wantedup /run/service/fcgiwrap 2>&1)
code=$(web -X POST -d 'kind=fogbank&verb=reboot&server=db' "$URL/console/request")
[ "$st" = "false false" ] && [ "$code" = 404 ] && ! docker exec "$B" test -e /run/fcgiwrap \
    && ! docker exec "$B" test -e /run/spool \
    && pass "without the initial state: fcgiwrap down ($st), no /run/fcgiwrap or /run/spool, /console/request 404" \
    || fail "without the initial state: fcgiwrap $st, /console/request $code"
w=$(docker exec -u player "$B" sudo -n /usr/local/sbin/gm-fogbank-request reboot db 2>&1); rc=$?
[ "$rc" = 1 ] && [ "$w" = "no Fogbank request spool here (/var/spool/fogbank/requests)" ] \
    && pass "without the initial state: the wrapper finds no spool, exit 1" || fail "wrapper with no spool: exit $rc: $w"
# No control panel either (0.10.0; access model 7): no /run/panel, no
# spool, /panel/request 404, the CLI and the wrapper say so.
code=$(web -X POST -d 'kind=panel&verb=press&button=x' "$URL/panel/request")
c2=$(web "$URL/panel/"); c3=$(web "$URL/docs/panel")
st=$(gm /command/s6-svstat -o up,wantedup /run/service/panel 2>&1)
web "$URL/" >/dev/null
[ "$code" = 404 ] && [ "$c2" = 404 ] && [ "$c3" = 404 ] && [ "$st" = "false false" ] && ! docker exec "$B" test -e /run/panel \
    && ! grep -qi -e 'control panel' -e '/panel' -e 'announcements' "$tmp/b" \
    && pass "without a panel: the panel service down ($st), no /run/panel, /panel/, /panel/request and /docs/panel 404, nothing of it on the home" \
    || fail "without a panel: panel service $st, /panel/request $code, /panel/ $c2, /docs/panel $c3"
w=$(pb panel state 2>&1); rc=$?
[ "$rc" = 1 ] && [ "$w" = "panel: this game has no panel" ] \
    && pass "without a panel: panel state exits 1 ($w)" || fail "panel without a panel: exit $rc: $w"
w=$(docker exec -u player "$B" sudo -n /usr/local/sbin/gm-panel-press cutover-stop 2>&1); rc=$?
[ "$rc" = 2 ] && [ "$w" = "this game has no panel" ] \
    && pass "without a panel: gm-panel-press refuses, exit 2 ($w)" || fail "gm-panel-press without a panel: exit $rc: $w"
users=$(gm ps -o user= -C nginx | sort -u | tr '\n' ' ')
[ "$users" = "www-data " ] && pass "nginx runs as www-data" || fail "nginx users: $users"
m=$(gm stat -c '%a %U:%G' /run/web-front /run/web-front/nginx.conf /run/web-front/www/index.html | tr '\n' ' ')
[ "$m" = "750 root:www-data 444 root:root 440 root:www-data " ] \
    && pass "front's files ($m)" || fail "front's files: $m"
check "no password file and no auth_basic on the front" sh -c "! docker exec $B test -e /run/web-front/htpasswd && ! docker exec $B grep -q auth_basic /run/web-front/nginx.conf"
rss=$(gm ps -o rss= -C nginx | awk '{ s += $1 } END { print s }')
info "nginx resident memory: ${rss} KiB (master and worker)"
info "bastion container memory with the front: $(docker stats --no-stream --format '{{.MemUsage}}' "$B")"
gm /command/s6-svc -d /run/service/web-front
sleep 2
out=$(gm /usr/local/lib/gm/healthcheck 2>&1); rc=$?
[ "$rc" -ne 0 ] && [ "$out" = "web-front is not up" ] \
    && pass "health check fails while the front is down ($out)" || fail "health check, front down: exit $rc: $out"
gm /command/s6-svc -u /run/service/web-front
sleep 2
out=$(gm /usr/local/lib/gm/healthcheck 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "health check passes once the front is back" || fail "health check, front back: exit $rc: $out"

# --- hardening ---------------------------------------------------------------------
check "root filesystem is read-only" sh -c "[ \"\$(docker inspect -f '{{.HostConfig.ReadonlyRootfs}}' $B)\" = true ]"
check "root cannot write /usr/local/sbin" sh -c "! docker exec $B touch /usr/local/sbin/x"
check "player cannot write sshd_config" sh -c "! timeout 30 ssh $SSH_OPTS player@127.0.0.1 'echo x >> /etc/ssh/sshd_config' </dev/null"
for s in player_ssh_key dba_password tools_password http_demo_customer; do
    check "player cannot read the $s secret file" sh -c "! timeout 30 ssh $SSH_OPTS player@127.0.0.1 cat /opt/gm/secrets/$s </dev/null"
done
check "no player_password secret any more" sh -c "! docker exec $B test -e /opt/gm/secrets/player_password"
check "player cannot read /etc/shadow" sh -c "! timeout 30 ssh $SSH_OPTS player@127.0.0.1 cat /etc/shadow </dev/null"
check "sudo setuid root, for the request wrapper alone (0.9.0; checked with Fogbank below)" \
    docker exec "$B" sh -c 'test -u /usr/bin/sudo && test "$(stat -c %U /usr/bin/sudo)" = root'
caps=$(docker inspect -f '{{.HostConfig.CapDrop}} {{.HostConfig.CapAdd}}' "$B")
info "capabilities: $caps"
case $caps in "[ALL]"*) pass "cap_drop ALL" ;; *) fail "cap_drop: $caps" ;; esac
mnt=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/run"}}{{.Type}}{{end}}{{end}}' "$B")
[ "$mnt" = volume ] && pass "/run is a named volume (capture W1-E)" || fail "/run mount: $mnt"

# --- no route: the front serves the page alone (spec D224) -----------------------
# As a game without a web interface: GM_WEB_ROUTES empty, port 8080 still
# published and tools_password still mounted, as every game now has them.
# The GM side first removes ~/data-policy.md and the starter marker, so
# this start copies the data policy again, without a route.
info "emptying the routes (port 8080 and tools_password kept)"
gm rm -f /home/player/data-policy.md /home/player/.gm-starter-copied
docker service update --detach --env-add GM_WEB_ROUTES= "$BASTION" >/dev/null 2>&1
if B3=$(wait_healthy "$BASTION" "$B"); then
    pass "bastion without routes healthy ($B3)"
    B=$B3
else
    fail "bastion without routes did not become healthy"
fi
st=$(gm /command/s6-svstat -o up,wantedup /run/service/web-front 2>&1)
[ "$st" = "true true" ] && pass "web-front up without routes (s6-svstat: $st)" || fail "web-front status: $st"
n=$(gm awk '$2 ~ /:1F90$/ && $4 == "0A"' /proc/net/tcp /proc/net/tcp6 2>/dev/null | wc -l)
[ "$n" -ge 1 ] && pass "the front listens on port 8080 in the container" || fail "no listener on port 8080"
p=$(docker service inspect -f '{{range .Spec.EndpointSpec.Ports}}{{.TargetPort}}/{{.PublishMode}} {{end}}' "$BASTION")
q=$(docker inspect -f '{{range $p, $b := .NetworkSettings.Ports}}{{if $b}}{{$p}} {{end}}{{end}}' "$B")
[ "$p" = "22/host 8080/host " ] && [ "$q" = "22/tcp 8080/tcp " ] \
    && pass "ports 22 and 8080 published (service: $p; container: $q)" \
    || fail "published ports: service $p; container $q"
i=0
while [ "$i" -lt 30 ] && [ "$(web "$URL/")" != 200 ]; do
    sleep 1; i=$((i + 1))
done
code=$(web "$URL/")
if [ "$code" = 200 ] && ! grep -qi '^WWW-Authenticate:' "$tmp/h"; then
    pass "without routes, / with no credentials: 200, no challenge"
else
    fail "without routes, / with no credentials: $code"
fi
section "$tmp/b" access > "$tmp/access"
if grep -qF 'Role <code>dba</code>' "$tmp/access" && ! grep -qF "$TOOLS_PASSWORD" "$tmp/b" \
   && ! grep -q 'admin' "$tmp/access"; then
    pass "without routes, Access: the dba password, no Grafana login (Grafana not routed)"
else
    fail "without routes, Access: $(cat "$tmp/access")"
fi
w=$(homelinks "$tmp/b")
[ "$code" = 200 ] && [ "$w" = "/reports/ /docs/readme /docs/story /docs/issues /docs/data-policy /docs/partners /docs/data-register /docs/network-overview /docs/bricks/bastion /docs/bricks/postgres " ] \
    && pass "without routes, the home: Reports alone under Sites, the documents and the tools ($w)" \
    || fail "without routes, the home: $code, links $w"
code=$(web "$URL/stub/")
[ "$code" = 404 ] && pass "without routes, a former route's path: 404" || fail "/stub/ without routes: $code"
out=$(gm /usr/local/lib/gm/healthcheck 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "health check green without routes" || fail "health check without routes: exit $rc: $out"
[ "$(pb cat data-policy.md 2>&1)" = "$(cat "$STARTER/data-policy.md")" ] \
    && pass "the data policy copied again into the home, without routes" || fail "data-policy.md without routes"
w=$(pb tail -n 1 README.md 2>&1)
[ "$w" = "my notes" ] && pass "the copy left the player's own files as they were" || fail "README.md after the copy: $w"
u=$(pb id -un 2>&1)
[ "$u" = player ] && pass "SSH answers: password login as player" || fail "login without routes: $u"
rss=$(gm ps -o rss= -C nginx | awk '{ s += $1 } END { print s }')
info "at rest without routes: nginx resident memory ${rss} KiB (master and worker)"
info "at rest without routes: bastion container memory $(docker stats --no-stream --format '{{.MemUsage}}' "$B")"
out=$(pb gm-validate 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "gm-validate green without routes" || fail "validator without routes: exit $rc: $out"

# --- no data policy, partners or register: no file, no section, no link ---------
# As a scenario without governance: or partners (spec D221; v0.5 master
# spec 7.3): data-policy.md, partners.md and data-register.md not mapped, so
# not mounted, and no credential handed over. The GM side removes the home's
# copies and the marker first, so this start would copy them if they were
# there.
# Master spec 12.1: two web routes and three of the seven documents.
info "removing the data policy, partners.md, data-register.md and network-overview.md; two routes"
gm rm -f /home/player/data-policy.md /home/player/partners.md /home/player/data-register.md \
    /home/player/network-overview.md /home/player/.gm-starter-copied
docker service update --detach --config-rm "${STACK}_starter_policy" \
    --config-rm "${STACK}_starter_partners" --config-rm "${STACK}_starter_register" \
    --config-rm "${STACK}_starter_overview" --secret-rm "${STACK}_http_demo_customer" \
    --env-add "GM_WEB_ROUTES=other=stub:9091 stub=stub:9090" "$BASTION" >/dev/null 2>&1
if B4=$(wait_healthy "$BASTION" "$B"); then
    pass "bastion without a data policy, partners or register healthy ($B4)"
    B=$B4
else
    fail "bastion without a data policy, partners or register did not become healthy"
fi
for f in data-policy.md partners.md data-register.md network-overview.md \
         mapping-v1.md legacy-schema.sql target-schema.sql; do
    check "no $f in the starter pack" sh -c "! docker exec $B test -e /opt/gm/starter/$f"
    check "no ~/$f in the home" sh -c "! docker exec $B test -e /home/player/$f"
done
check "the starter marker written again" docker exec "$B" test -f /home/player/.gm-starter-copied
i=0
while [ "$i" -lt 60 ] && [ "$(web "$URL/stub/")" != 200 ]; do
    sleep 2; i=$((i + 2))
done
code=$(web "$URL/")
w=$(homelinks "$tmp/b")
[ "$code" = 200 ] && [ "$w" = "/other/ /stub/ /reports/ /docs/readme /docs/story /docs/issues /docs/bricks/bastion /docs/bricks/postgres " ] \
    && ! grep -qi -e 'data policy' -e 'partners' -e 'data register' -e 'network overview' "$tmp/b" \
    && pass "two routes and three documents: Sites the two routes and Reports, Documents the three, then Tools ($w)" \
    || fail "two routes and three documents, the home: $code, links $w"
dead=
for p in $w; do
    [ "$p" = /other/ ] && continue                 # its upstream is down by design: 502
    code=$(web "$URL$p")
    [ "$code" = 200 ] || dead="$dead $p:$code"
done
[ -z "$dead" ] && pass "no dead link on that home (each answers 200; /other/ is the down route)" \
    || fail "dead links:$dead"
bad=
for p in /docs/data-policy /docs/partners /docs/data-register /docs/network-overview \
         /docs/mapping-v1 /docs/legacy-schema /docs/target-schema; do
    code=$(web "$URL$p")
    [ "$code" = 404 ] || bad="$bad $p:$code"
done
[ -z "$bad" ] && pass "no page for an absent document (404)" || fail "absent documents' pages:$bad"
out=$(pb gm-validate 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "gm-validate green without a data policy" || fail "validator without a data policy: exit $rc: $out"

# --- Fogbank servers (0.9.0): the console and the CLI's read side -----------------
# As a game with Fogbank servers (master spec 8.1; capture W2 §2, §4.1,
# §8): render's initial state mounted, and fogbank_admin_password with a
# managed-db server among them. The fixture is W2 §4.7's example, a
# provider's write, uncut: every page is rendered from it.
info "mounting the Fogbank initial state and the master user's secret"
docker service update --detach \
    --config-add "source=${STACK}_fogbank_state,target=/opt/gm/fogbank/initial-state.json,uid=0,gid=0,mode=0444" \
    --secret-add "source=${STACK}_fogbank_admin_password,target=/opt/gm/secrets/fogbank_admin_password,uid=0,gid=0,mode=0400" \
    "$BASTION" >/dev/null 2>&1
if B5=$(wait_healthy "$BASTION" "$B"); then
    pass "bastion with Fogbank servers healthy ($B5)"
    B=$B5
else
    fail "bastion with Fogbank servers did not become healthy"
fi
m=$(gm stat -c '%a %U:%G' /run/fogbank /run/fogbank/state.json | tr '\n' ' ')
[ "$m" = "755 root:root 444 root:root " ] && gm cat /run/fogbank/state.json | cmp -s - "$FOGBANK_STATE" \
    && pass "the initial state copied whole to /run/fogbank/state.json ($m)" \
    || fail "the state file: $m"
check "player cannot write the state file" sh -c "! timeout 30 ssh $SSH_OPTS player@127.0.0.1 'echo {} > /run/fogbank/state.json' </dev/null"
check "player cannot read the master user's secret file" sh -c "! timeout 30 ssh $SSH_OPTS player@127.0.0.1 cat /opt/gm/secrets/fogbank_admin_password </dev/null"
i=0
while [ "$i" -lt 30 ] && [ "$(web "$URL/console/budget")" != 200 ]; do
    sleep 1; i=$((i + 1))
done
st=$(gm /command/s6-svstat -o up,wantedup /run/service/console 2>&1)
[ "$st" = "true true" ] && pass "the console service up (s6-svstat: $st)" || fail "console service: $st"
# Every page, from the fixture (master spec 8.2, 9.4).
fb_page() {  # fb_page <path> <description> <fixed string...>: 200, HTML in UTF-8, each string in it
    p=$1; d=$2; shift 2
    code=$(web "$URL$p")
    miss=
    for s in "$@"; do grep -qF -- "$s" "$tmp/b" || miss="$miss [$s]"; done
    if [ "$code" = 200 ] && [ -z "$miss" ] && grep -qi '^Content-Type: text/html; charset=utf-8' "$tmp/h" \
       && grep -qF '<h1>Fogbank console</h1>' "$tmp/b" && grep -qF 'Skerrow Ferries Ltd' "$tmp/b" \
       && grep -qF 'Figures for 2026-11-24 15:30, game time.' "$tmp/b"; then
        pass "$p: $d"
    else
        fail "$p: $code, missing:$miss"
    fi
}
fb_page /console/ "Servers: both servers, their kind, type, zone, storage, status, monthly price" \
    '<a href="/console/servers/bookings">bookings</a></td><td>managed-db</td><td>Memory, size M: 0.5 vCPU, 1 GiB <code>mem.m</code></td><td>host-1</td><td>200G standard</td><td>available</td><td class="num">450.00 €</td>' \
    '<a href="/console/servers/old-bookings">old-bookings</a></td><td>vm</td>' '240.00 €'
fb_page /console/servers/bookings "a managed-db server: its figures, use, hours, parameter set, extensions, log files, replication, events" \
    '450.00 €: compute 210.00 €, storage 240.00 €' 'average 8.1%, peak 31.2%' '1.4 GiB of 200 GiB (0.7%)' \
    '<td>2026-11-24 15:00</td><td><code>mem.m</code></td><td class="num">30</td>' \
    '<td><code>shared_buffers</code></td><td><code>{memory}/4</code></td><td><code>256MB</code></td><td>static</td><td>applied</td>' \
    'pg_stat_statements' 'postgresql-2026-11-24_000000.log' 'done: resized from mem.l to mem.m' \
    '<section id="replication">' '<p>Logical replication: <strong>on</strong></p>' \
    '<li><code>max_slot_wal_keep_size = 51200MB</code> (default)</li>' \
    '<li><code>idle_replication_slot_timeout = 2d</code> (set)</li>' \
    '<tr><td><code>fogbank_repl_appdb</code></td><td><code>appdb</code></td><td><code>bookings-own</code></td><td>yes</td></tr>' \
    '<tr><td><code>repat_sub</code></td><td>logical</td><td><code>appdb</code></td><td>yes</td><td class="num">1.5 MiB</td><td>reserved</td></tr>' \
    '<tr><td><code>old_sub</code></td><td>logical</td><td><code>appdb</code></td><td>no</td><td class="num">—</td><td>lost</td></tr>'
fb_page /console/servers/old-bookings "a vm server: its figures and use, no managed part, no event" \
    '240.00 €: compute 180.00 €, storage 60.00 €' '1.1 GiB of 50 GiB (2.2%)' 'No event yet.'
check "/console/servers/old-bookings: no parameter set, no replication on a vm server" \
    sh -c "! grep -q -e 'id=\"parameters\"' -e 'id=\"replication\"' $tmp/b"
fb_page /console/types "Types and prices: the ladder, each kind's monthly price, storage's, data transfer out's" \
    '<td><code>mem.m</code></td><td>Memory, size M: 0.5 vCPU, 1 GiB</td><td class="num">0.5</td><td class="num">1 GiB</td><td class="num">120.00 €</td><td class="num">210.00 €</td>' \
    '<td>standard</td><td class="num">1.20 €</td>' \
    'Data transfer out (leaving Fogbank): 0.24 € a GiB, not metered.'
fb_page /console/events "Events: every request, outcome and status, newest first" \
    'resize type mem.m (origin cli)' 'modifying: resizing from mem.l to mem.m' 'done: resized from mem.l to mem.m'
w=$(grep -o '<td>[a-z]*</td><td>[^<]*\(<code>[^<]*</code>\)\?</td><td>[a-z]' "$tmp/b" | sed 's/^<td>\([a-z]*\)<.*/\1/' | tr '\n' ' ')
[ "$w" = "status outcome status request " ] && pass "/console/events: newest first ($w)" || fail "/console/events order: $w"
fb_page /console/budget "Budget: header, bar, by day, by server (sortable), by dimension, changes" \
    '<tr><th>Monthly budget</th><td>850.00 €</td></tr>' '<tr><th>Spend to date</th><td>699.53 €</td></tr>' \
    '<tr><th>Forecast</th><td>843.67 €</td></tr>' '<strong>at risk</strong>' 'class="meter"' \
    '<td>2026-11-01</td>' '<td>2026-11-24</td>' '<table class="sortable">' \
    '<td class="num" data-sort="512.95">512.95 €</td><td class="num" data-sort="606.96">606.96 €</td>' \
    '<tr><td>Compute</td><td class="num">390.00 €</td><td class="num">466.31 €</td><td class="num">547.78 €</td></tr>' \
    '<tr><td>Data transfer out</td><td class="num">0.24 € a GiB</td><td class="num" colspan="2">none recorded this period</td></tr>' \
    '<td class="num">-210.00 €</td>'
grep -qi -e 'recommend' -e 'badge' "$tmp/b" && fail "/console/budget: advice on the page" \
    || pass "/console/budget: no badge, no recommendation"
code=$(web "$URL/console")
[ "$code" = 301 ] && grep -qi '^Location: /console/' "$tmp/h" && pass "/console redirects to /console/" \
    || fail "/console: $code $(grep -i '^location' "$tmp/h")"
bad=
for p in /console/servers/nothing /console/nothing /console/budget.html /console/servers/ \
         /console/servers/bookings.html; do
    code=$(web "$URL$p")
    [ "$code" = 404 ] || bad="$bad $p:$code"
done
code=$(web -X POST -d x "$URL/console/budget")
[ "$code" = 404 ] || [ "$code" = 405 ] || bad="$bad POST:$code"
[ -z "$bad" ] && pass "any other path under /console/ 404, a POST refused" || fail "under /console/:$bad"
m=$(gm stat -c '%a %U:%G' /run/web-front/www/console /run/web-front/www/console/servers \
    /run/web-front/www/console/index.html /run/web-front/www/console/servers/bookings.html | tr '\n' ' ')
[ "$m" = "750 root:www-data 750 root:www-data 440 root:www-data 440 root:www-data " ] \
    && pass "the console's files ($m)" || fail "the console's files: $m"
# The home: Sites' console first, Tools' /docs/fogbank last (master spec 8.1).
code=$(web "$URL/")
w=$(homelinks "$tmp/b")
[ "$code" = 200 ] && [ "$w" = "/console/ /other/ /stub/ /reports/ /docs/readme /docs/story /docs/issues /docs/bricks/bastion /docs/bricks/postgres /docs/fogbank " ] \
    && section "$tmp/b" sites | grep -qF '<a href="/console/">Fogbank console</a>' \
    && pass "the home: Fogbank console first under Sites, /docs/fogbank last under Tools ($w)" \
    || fail "the home with Fogbank: $code, links $w"
admin_html=$(printf '%s' "$ADMIN_PASSWORD" | sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g' -e 's/"/\&quot;/g')
section "$tmp/b" access > "$tmp/access"
if grep -qF 'The managed databases (Fogbank)' "$tmp/access" \
   && grep -qF '<code>psql -h bookings -U admin -d &lt;database&gt;</code>' "$tmp/access" \
   && ! grep -qF 'psql -h old-bookings' "$tmp/access" \
   && grep -qF "Role <code>admin</code>, the master user, password <code>$admin_html</code>" "$tmp/access" \
   && grep -qF "Role <code>dba</code>, password <code>$dba_html</code>" "$tmp/access"; then
    pass "Access: the managed databases' row, admin's password (HTML-escaped), bookings only; dba's kept"
else
    fail "Access with Fogbank: $(cat "$tmp/access")"
fi
code=$(web "$URL/docs/fogbank")
[ "$code" = 200 ] && grep -qF 'Fogbank Cloud' "$tmp/b" && grep -qF 'fogbank servers' "$tmp/b" \
    && grep -qF '<h2 id="replication">Replication</h2>' "$tmp/b" && grep -qF 'fogbank drop-slot' "$tmp/b" \
    && grep -qF '~/fogbank/&lt;server&gt;/replication-&lt;database&gt;' "$tmp/b" \
    && grep -qF '<h2 id="leaving-fogbank">Leaving Fogbank</h2>' "$tmp/b" && grep -qF 'The exit waiver' "$tmp/b" \
    && pass "/docs/fogbank: the console's and the CLI's documentation, Replication and Leaving Fogbank (0.11.0)" \
    || fail "/docs/fogbank: $code"
# ~/.pgpass: dba's line, then admin's for each managed-db server (W2 §8).
{ cat "$tmp/pgpass.dba"; printf 'bookings:*:*:admin:%s\n' "$(pgpass_escape "$ADMIN_PASSWORD")"; } > "$tmp/pgpass.admin"
gm cat /home/player/.pgpass > "$tmp/pgpass"
m=$(gm stat -c '%a %U:%G' /home/player/.pgpass)
cmp -s "$tmp/pgpass" "$tmp/pgpass.admin" && [ "$m" = "600 player:player" ] \
    && pass "~/.pgpass: dba's line, then bookings' admin line, escaped; none for the vm server ($m)" \
    || fail "~/.pgpass with Fogbank ($m): $(sed 's/:[^:]*$/:.../' "$tmp/pgpass")"
# The read verbs over SSH, as player (master spec 8.4).
fb_cli() {  # fb_cli <verb...> -- <fixed string...>: exit 0, each string in the output
    args=
    while [ "$1" != -- ]; do args="$args $1"; shift; done
    shift
    out=$(pb fogbank $args 2>&1); rc=$?
    miss=
    for s in "$@"; do printf '%s\n' "$out" | grep -qF -- "$s" || miss="$miss [$s]"; done
    if [ "$rc" = 0 ] && [ -z "$miss" ]; then
        pass "fogbank$args: $(printf '%s\n' "$out" | head -n 1)"
    else
        fail "fogbank$args: exit $rc, missing:$miss: $out"
    fi
}
fb_cli servers -- 'Fogbank servers — Skerrow Ferries Ltd' \
    'bookings      managed-db  mem.m (Memory, size M: 0.5 vCPU, 1 GiB)  host-1  200G standard  available  450.00 €' \
    'old-bookings  vm' 'Figures for 2026-11-24 15:30, game time.'
fb_cli show bookings -- 'Server bookings' 'Monthly price  450.00 €: compute 210.00 €, storage 240.00 €' \
    'average 8.1%, peak 31.2%' 'shared_buffers  {memory}/4' 'pg_stat_statements' \
    'postgresql-2026-11-24_000000.log' 'done: resized from mem.l to mem.m' \
    'Logical replication: on' '  max_slot_wal_keep_size = 51200MB (default)' \
    '  idle_replication_slot_timeout = 2d (set)' 'fogbank_repl_appdb  appdb     bookings-own  yes' \
    'repat_sub  logical  appdb     yes          1.5 MiB  reserved' \
    'old_sub    logical  appdb     no                 —  lost'
fb_cli show old-bookings -- 'Server old-bookings' '240.00 €: compute 180.00 €, storage 60.00 €'
fb_cli types -- 'Fogbank types and prices' '120.00 €            210.00 €' 'standard   1.20 €' \
    'Data transfer out (leaving Fogbank): 0.24 € a GiB, not metered.'
fb_cli events -- 'Fogbank events, newest first' 'modifying: resizing from mem.l to mem.m' \
    'resize type mem.m (origin cli)'
fb_cli events old-bookings -- 'Fogbank events of old-bookings, newest first' 'No event yet.'
fb_cli budget -- 'Fogbank budget — Skerrow Ferries Ltd' 'Spend to date   699.53 €' 'Forecast        843.67 €' \
    'Status          at risk' 'Compute                390.00 €                   466.31 €  547.78 €' \
    'Data transfer out  0.24 € a GiB  none recorded this period         —' '-210.00 €'
fb_cli params bookings -- 'Parameter set of bookings' 'shared_buffers  {memory}/4  256MB          static   applied' \
    'No setting pending a reboot.'
fb_cli logs bookings -- 'Log files of bookings, oldest first' 'postgresql-2026-11-24_000000.log  48213  2026-11-24 15:00'
fb_err() {  # fb_err <exit> <first line> <verb...>
    want=$1; line=$2; shift 2
    out=$(pb fogbank "$@" 2>&1); rc=$?
    [ "$rc" = "$want" ] && [ "$(printf '%s\n' "$out" | head -n 1)" = "$line" ] \
        && pass "fogbank $*: exit $rc ($line)" || fail "fogbank $*: exit $rc: $out"
}
fb_err 1 'fogbank: nothing is not a server' show nothing
fb_err 1 'fogbank: params does not apply to a vm server' params old-bookings
fb_err 2 'fogbank: logs: unknown option --tail' logs bookings --tail
fb_err 2 'fogbank: usage: logs <server> --download <file>' logs bookings --download
fb_err 2 "fogbank: unknown verb 'apply'" apply bookings mem.l

# --- the request path (0.9.0; master spec 8.3, 8.5; access model 8; spec
# D683, D684, D707, D713): sudo for the wrapper alone, the root-owned spool,
# the wrapper's refusals, the CLI's and the form's requests. No provider
# here: the requests stay in the spool, and their outcome is written into
# the state as the provider would.
WRAPPER=/usr/local/sbin/gm-fogbank-request
SPOOL=/run/spool/fogbank
spool_files() { gm sh -c "ls -A $SPOOL/requests $SPOOL/processing" | grep -v -e '^/' -e '^$' | tr '\n' ' '; }
# sudo (D684): player and www-data may run the wrapper, nothing else.
# 0.10.0 (spec D769): one line per wrapper and caller, in every game.
WRAPPERS="(root) NOPASSWD: $WRAPPER|(root) NOPASSWD: /usr/local/sbin/gm-panel-press|"
w=$(pb sudo -n -l 2>&1 | sed -n '/may run the following commands/,$p' | sed 1d | sed 's/^ *//' | tr '\n' '|')
[ "$w" = "$WRAPPERS" ] && pass "sudo -n -l as player: the two wrappers alone ($w)" \
    || fail "sudo -n -l as player: $(pb sudo -n -l 2>&1 | tr '\n' '|')"
w=$(gm sudo -l -U www-data 2>&1 | sed -n '/may run the following commands/,$p' | sed 1d | sed 's/^ *//' | tr '\n' '|')
[ "$w" = "$WRAPPERS" ] && pass "sudo -l -U www-data: the two wrappers alone" || fail "www-data's sudo: $w"
w="$(gm id -nG player)|$(gm id -nG www-data)|$(gm getent group sudo | cut -d: -f4)"
[ "$w" = "player|www-data|" ] && pass "player in group player alone, www-data in www-data alone, the group sudo has no member" \
    || fail "groups (player|www-data|sudo's members): $w"
bad=
for cmd in 'sudo -n id -u' 'sudo -n /bin/sh -c id' 'sudo -n -s id' 'sudo -n -i id' 'sudo -n -e /etc/hosts' \
           "sudo -n -u www-data $WRAPPER reboot bookings" 'sudo -n sudo -n id' "sudo -n -E $WRAPPER reboot bookings" \
           'sudo -n /usr/bin/perl -e 1' 'sudo -S id'; do
    out=$(printf '\n' | timeout 30 ssh $SSH_OPTS player@127.0.0.1 "$cmd" 2>&1); rc=$?
    { [ "$rc" -ne 0 ] && ! printf '%s\n' "$out" | grep -qx 0; } || bad="$bad [$cmd: $rc $out]"
done
[ -z "$bad" ] && [ -z "$(spool_files)" ] && pass "sudo as player refuses every other command, user and option (10 tried)" \
    || fail "sudo as player let through:$bad"
w=$(timeout 30 ssh $SSH_OPTS player@127.0.0.1 "sudo -n $WRAPPER" </dev/null 2>&1); rc=$?
[ "$rc" = 2 ] && pass "sudo $WRAPPER as player runs the wrapper itself ($w)" || fail "sudo wrapper: $rc $w"
m=$(gm stat -c '%a %U:%G' /etc/sudoers.d/gm-player /etc/sudoers.d $WRAPPER /run/spool $SPOOL $SPOOL/requests \
    $SPOOL/processing | tr '\n' ' ')
[ "$m" = "440 root:root 755 root:root 755 root:root 755 root:root 700 root:root 700 root:root 700 root:root " ] \
    && [ "$(gm readlink /var/spool/fogbank)" = "$SPOOL" ] \
    && pass "sudoers 0440, the wrapper 0755, the spool root's own 0700, /var/spool/fogbank -> $SPOOL ($m)" \
    || fail "sudoers, wrapper and spool: $m, link $(gm readlink /var/spool/fogbank)"
# No other path writes the spool: neither player nor www-data reaches it.
bad=
for u in player www-data; do
    for c in "ls $SPOOL" "ls /var/spool/fogbank/requests" "touch $SPOOL/requests/x.json" \
             "touch /var/spool/fogbank/requests/x.json" "mkdir $SPOOL/x"; do
        docker exec -u "$u" "$B" sh -c "$c" >/dev/null 2>&1 && bad="$bad [$u: $c]"
    done
done
[ -z "$bad" ] && [ -z "$(spool_files)" ] && pass "neither player nor www-data can read or write the spool" \
    || fail "the spool reached:$bad"
w=$(docker exec -u player "$B" $WRAPPER reboot bookings 2>&1); rc=$?
[ "$rc" = 2 ] && [ -z "$(spool_files)" ] && pass "the wrapper run without sudo refuses, exit 2 ($w)" \
    || fail "the wrapper without sudo: exit $rc: $w"
# The wrapper's refusals (W2 §6.1; D707): exit 2, one line of reason on
# stderr, nothing written.
asp() { docker exec -u player "$B" sudo -n $WRAPPER "$@"; }
wrap_err() {  # wrap_err <reason> <argument...>: as player, through sudo
    want=$1; shift
    out=$(asp "$@" 2>&1 >/dev/null); rc=$?
    if [ "$rc" = 2 ] && [ "$out" = "$want" ] && [ -z "$(asp "$@" 2>/dev/null)" ] && [ -z "$(spool_files)" ]; then
        pass "wrapper refuses before the spool: $want"
    else
        fail "wrapper $*: exit $rc, [$out], spool [$(spool_files)]"
    fi
}
wrap_err 'no verb: resize, reboot, set-param, enable-extension, download-log, replication-role, drop-replication-role, drop-slot'
wrap_err 'params is not a verb of fogbank' params bookings
wrap_err 'apply is not a verb of fogbank' apply bookings mem.l
wrap_err "'RESIZE' is not a verb of fogbank" RESIZE bookings mem.l
wrap_err 'usage: resize <server> <type>' resize bookings
wrap_err 'usage: resize <server> <type>' resize bookings mem.l std.l
wrap_err 'usage: reboot <server>' reboot
wrap_err 'usage: set-param <server> <setting> <value>' set-param bookings work_mem
wrap_err 'usage: enable-extension <server> <extension> [<database>]' enable-extension bookings a b c
wrap_err "server 'Bookings' is not a name ([a-z0-9._-], 1 to 63 characters)" resize Bookings mem.l
wrap_err "server '../etc' is not a name ([a-z0-9._-], 1 to 63 characters)" reboot ../etc
wrap_err "server '' is not a name ([a-z0-9._-], 1 to 63 characters)" reboot ''
wrap_err "server '-n -e /etc/shadow' is not a name ([a-z0-9._-], 1 to 63 characters)" reboot '-n -e /etc/shadow'
wrap_err "type 'mem.l;id' is not a name ([a-z0-9._-], 1 to 63 characters)" resize bookings 'mem.l;id'
wrap_err "file '../../etc/passwd' is not a name ([a-z0-9._-], 1 to 63 characters)" download-log bookings ../../etc/passwd
wrap_err "database '' is not a name ([a-z0-9._-], 1 to 63 characters)" enable-extension bookings pg_trgm ''
# 0.11.0's three verbs (W2 §2.9): their arguments, each a name.
wrap_err 'usage: replication-role <server> <database> <destination>' replication-role bookings appdb
wrap_err 'usage: replication-role <server> <database> <destination>' replication-role bookings appdb db-new x
wrap_err 'usage: drop-replication-role <server> <database>' drop-replication-role bookings
wrap_err 'usage: drop-slot <server> <slot>' drop-slot bookings
wrap_err 'usage: drop-slot <server> <slot>' drop-slot bookings a b
wrap_err "destination 'db-new;id' is not a name ([a-z0-9._-], 1 to 63 characters)" replication-role bookings appdb 'db-new;id'
wrap_err "database 'AppDB' is not a name ([a-z0-9._-], 1 to 63 characters)" drop-replication-role bookings AppDB
wrap_err "slot 'repat sub' is not a name ([a-z0-9._-], 1 to 63 characters)" drop-slot bookings 'repat sub'
long=$(printf 'a%.0s' $(seq 1 64))
wrap_err "server '$long...' is not a name ([a-z0-9._-], 1 to 63 characters)" reboot "${long}a"
wrap_err "value: 1 to 256 printable characters" set-param bookings work_mem ''
wrap_err "value: 1 to 256 printable characters" set-param bookings work_mem "$(printf '8MB\nlisten_addresses = x')"
wrap_err "value: 1 to 256 printable characters" set-param bookings work_mem "$(printf '8MB\t')"
wrap_err "value: 1 to 256 printable characters" set-param bookings work_mem "$(printf 'a\033[2J')"
wrap_err "value: 1 to 256 printable characters" set-param bookings work_mem "$(printf 'x%.0s' $(seq 1 257))"
# (over SSH: docker exec would turn the byte into U+FFFD)
out=$(timeout 30 ssh $SSH_OPTS player@127.0.0.1 "sudo -n $WRAPPER set-param bookings work_mem \"\$(printf '\\377')\"" \
    </dev/null 2>&1); rc=$?
[ "$rc" = 2 ] && [ "$out" = "an argument is not UTF-8 text" ] && [ -z "$(spool_files)" ] \
    && pass "wrapper refuses before the spool: an argument is not UTF-8 text" || fail "non-UTF-8 argument: $rc [$out]"
w=$(docker exec -u www-data "$B" sudo -n $WRAPPER resize bookings 'mem.l x' 2>&1); rc=$?
[ "$rc" = 2 ] && [ -z "$(spool_files)" ] && pass "the wrapper refuses www-data's malformed request too ($w)" \
    || fail "www-data malformed: exit $rc: $w"
# A well-formed request: one file, its id printed, kind fogbank, origin
# cli; the claim's own syntax check (tools/gm/requests.py) takes it.
REPO=$(cd "$HERE/../../.." && pwd)
claim_check() {  # claim_check <id>: the file's JSON on stdout, or nothing when the claim would refuse it
    gm cat "$SPOOL/requests/$1.json" | python3 -c '
import sys
sys.path.insert(0, sys.argv[1])
from tools.gm import requests
raw = sys.stdin.buffer.read()
data = requests.parse(raw, sys.argv[2])
print(list(data) == list(requests.KEYS) and raw.endswith(b"\n") and __import__("json").dumps(data, ensure_ascii=False))
' "$REPO" "$1" 2>&1
}
id=$(asp resize bookings mem.l); rc=$?
files=$(spool_files)
data=$(claim_check "$id")
m=$(gm stat -c '%a %U:%G' "$SPOOL/requests/$id.json" 2>&1)
printf '%s\n' "$data" | grep -qF '"kind": "fogbank"' && printf '%s\n' "$data" | grep -qF '"verb": "resize", "args": {"server": "bookings", "type": "mem.l"}, "origin": "cli"' \
    && [ "$rc" = 0 ] && [ "$files" = "$id.json " ] && [ "$m" = "600 root:root" ] \
    && pass "a well-formed request: one file $id.json, root 0600, kind fogbank, origin cli, the claim's syntax ($data)" \
    || fail "a well-formed request: exit $rc, files [$files], mode $m, $data"
gm rm -f "$SPOOL/requests/$id.json"
id=$(asp set-param bookings log_line_prefix '%m [%p] é ')
data=$(claim_check "$id")
printf '%s\n' "$data" | grep -qF '"args": {"server": "bookings", "setting": "log_line_prefix", "value": "%m [%p] é "}' \
    && pass "set-param: a value with spaces, brackets and UTF-8 kept as given" || fail "set-param's value: $data"
gm rm -f "$SPOOL/requests/$id.json"
id=$(asp enable-extension bookings pg_trgm appdb)
data=$(claim_check "$id")
printf '%s\n' "$data" | grep -qF '"verb": "enable-extension", "args": {"server": "bookings", "extension": "pg_trgm", "database": "appdb"}' \
    && pass "enable-extension with its database" || fail "enable-extension: $data"
gm rm -f "$SPOOL/requests/$id.json"
id=$(docker exec -u www-data "$B" sudo -n $WRAPPER download-log bookings postgresql-2026-11-24_000000.log)
data=$(claim_check "$id")
printf '%s\n' "$data" | grep -qF '"verb": "download-log", "args": {"server": "bookings", "file": "postgresql-2026-11-24_000000.log"}, "origin": "console"' \
    && pass "from www-data: origin console" || fail "www-data's request: $data"
gm rm -f "$SPOOL/requests/$id.json"
for req in 'replication-role bookings appdb bookings-own|"verb": "replication-role", "args": {"server": "bookings", "database": "appdb", "destination": "bookings-own"}' \
           'drop-replication-role bookings appdb|"verb": "drop-replication-role", "args": {"server": "bookings", "database": "appdb"}' \
           'drop-slot bookings old_sub|"verb": "drop-slot", "args": {"server": "bookings", "slot": "old_sub"}'; do
    id=$(asp ${req%%|*})
    data=$(claim_check "$id")
    printf '%s\n' "$data" | grep -qF "${req#*|}, \"origin\": \"cli\"" \
        && pass "${req%% *}: one file the claim's syntax takes (0.11.0)" || fail "${req%%|*}: $data"
    gm rm -f "$SPOOL/requests/$id.json"
done
# outcome_in_state <id> <verb> <server> <outcome> <message>: the request's
# request and outcome events appended to the state, as the provider writes it.
outcome_in_state() {
    gm sh -c "jq -c --arg id '$1' --arg verb '$2' --arg server '$3' --arg outcome '$4' --arg message '$5' '
        .events += [{seq: (.events | length + 1), at: \"2026-11-24T15:31:00+00:00\", event: \"request\",
                     request: \$id, verb: \$verb, origin: \"cli\", server: \$server, args: {server: \$server}, message: \"\"},
                    {seq: (.events | length + 2), at: \"2026-11-24T15:31:05+00:00\", event: \"outcome\",
                     request: \$id, verb: \$verb, origin: \"cli\", server: \$server, outcome: \$outcome, message: \$message}]
        ' /run/fogbank/state.json > /run/fogbank/.state.json.tmp && chmod 0444 /run/fogbank/.state.json.tmp \
        && mv -f /run/fogbank/.state.json.tmp /run/fogbank/state.json"
}
first_request() {  # first_request: the id of the spool's one request, within 20 s
    i=0
    while [ "$i" -lt 20 ]; do
        f=$(spool_files)
        case $f in *.json\ ) printf '%s' "${f%.json }"; return 0 ;; esac
        sleep 1; i=$((i + 1))
    done
    return 1
}
# The CLI's write verbs: usage and the wrapper's reason (exit 2), then a
# reboot: "submitted", and the outcome once the state holds it.
fb_err 2 'fogbank: usage: resize <server> <type>' resize bookings
fb_err 2 "fogbank: server 'Bookings' is not a name ([a-z0-9._-], 1 to 63 characters)" resize Bookings mem.l
fb_err 2 'fogbank: usage: set-param <server> <setting> <value>' set-param
pb fogbank reboot old-bookings > "$tmp/cli.out" 2>&1 &
cli=$!
if id=$(first_request); then
    sleep 2
    outcome_in_state "$id" reboot old-bookings done rebooted
fi
wait "$cli"; rc=$?
w=$(tr '\n' '|' < "$tmp/cli.out")
[ "$rc" = 0 ] && [ "$w" = "submitted: request $id|done: rebooted|" ] \
    && pass "fogbank reboot: submitted, then its outcome from the state, exit 0 ($w)" || fail "fogbank reboot: exit $rc: $w"
gm rm -f "$SPOOL/requests/$id.json"
pb fogbank set-param bookings fsync off > "$tmp/cli.out" 2>&1 &
cli=$!
if id=$(first_request); then
    outcome_in_state "$id" set-param bookings refused 'fsync is not modifiable'
fi
wait "$cli"; rc=$?
w=$(tr '\n' '|' < "$tmp/cli.out")
[ "$rc" = 1 ] && [ "$w" = "submitted: request $id|refused: fsync is not modifiable|" ] \
    && pass "fogbank set-param refused: its outcome, exit 1" || fail "fogbank set-param refused: exit $rc: $w"
gm rm -f "$SPOOL/requests/$id.json"
pb fogbank logs bookings --download postgresql-2026-11-24_000000.log > "$tmp/cli.out" 2>&1 &
cli=$!
id=$(first_request)
data=$(claim_check "$id")
kill "$cli" 2>/dev/null; wait "$cli" 2>/dev/null
printf '%s\n' "$data" | grep -qF '"verb": "download-log", "args": {"server": "bookings", "file": "postgresql-2026-11-24_000000.log"}, "origin": "cli"' \
    && pass "fogbank logs --download: the wrapper's download-log" || fail "logs --download: $data"
gm rm -f "$SPOOL/requests/$id.json"
# 0.11.0's write verbs (W2 §2.4, §2.9): submitted, then their outcome.
fb_err 2 'fogbank: usage: replication-role <server> <database> <destination>' replication-role bookings appdb
pb fogbank replication-role bookings appdb bookings-own > "$tmp/cli.out" 2>&1 &
cli=$!
if id=$(first_request); then
    data=$(claim_check "$id")
    outcome_in_state "$id" replication-role bookings done \
        'fogbank_repl_appdb created for bookings-own; its credentials are in ~/fogbank/bookings/replication-appdb'
fi
wait "$cli"; rc=$?
w=$(tr '\n' '|' < "$tmp/cli.out")
[ "$rc" = 0 ] && [ "$w" = "submitted: request $id|done: fogbank_repl_appdb created for bookings-own; its credentials are in ~/fogbank/bookings/replication-appdb|" ] \
    && printf '%s\n' "$data" | grep -qF '"verb": "replication-role", "args": {"server": "bookings", "database": "appdb", "destination": "bookings-own"}, "origin": "cli"' \
    && pass "fogbank replication-role: submitted, then its outcome, exit 0" || fail "fogbank replication-role: exit $rc: $w $data"
gm rm -f "$SPOOL/requests/$id.json"
pb fogbank drop-slot bookings repat_sub > "$tmp/cli.out" 2>&1 &
cli=$!
if id=$(first_request); then
    outcome_in_state "$id" drop-slot bookings refused 'repat_sub is active'
fi
wait "$cli"; rc=$?
w=$(tr '\n' '|' < "$tmp/cli.out")
[ "$rc" = 1 ] && [ "$w" = "submitted: request $id|refused: repat_sub is active|" ] \
    && pass "fogbank drop-slot refused: its outcome, exit 1" || fail "fogbank drop-slot refused: exit $rc: $w"
gm rm -f "$SPOOL/requests/$id.json"
pb fogbank drop-replication-role bookings appdb > "$tmp/cli.out" 2>&1 &
cli=$!
id=$(first_request)
data=$(claim_check "$id")
kill "$cli" 2>/dev/null; wait "$cli" 2>/dev/null
printf '%s\n' "$data" | grep -qF '"verb": "drop-replication-role", "args": {"server": "bookings", "database": "appdb"}, "origin": "cli"' \
    && pass "fogbank drop-replication-role: the wrapper's drop-replication-role" || fail "drop-replication-role: $data"
gm rm -f "$SPOOL/requests/$id.json"
# The form handler (master spec 8.3; D683, D713): fcgiwrap as www-data on
# its unix socket, nothing as root, no TCP port of its own.
st=$(gm /command/s6-svstat -o up,wantedup /run/service/fcgiwrap 2>&1)
users=$(gm ps -eo user:20=,comm= | awk '$2 ~ /^(fcgiwrap|spawn-fcgi|fogbank-form)$/ {print $1 " " $2}' | sort -u | tr '\n' '|')
[ "$st" = "true true" ] && [ "$users" = "www-data fcgiwrap|" ] \
    && pass "fcgiwrap up, as www-data only; no spawn-fcgi left, no handler as root ($users)" \
    || fail "fcgiwrap: $st, processes [$users]"
m=$(gm stat -c '%a %U:%G %F' /run/fcgiwrap /run/fcgiwrap/fcgiwrap.sock | tr '\n' '|')
[ "$m" = "750 root:www-data directory|660 root:www-data socket|" ] \
    && pass "the socket 0660 root:www-data in a root:www-data 0750 directory ($m)" || fail "fcgiwrap's socket: $m"
check "player cannot reach the socket" sh -c "! docker exec -u player $B sh -c 'ls /run/fcgiwrap || test -e /run/fcgiwrap/fcgiwrap.sock'"
# (Docker's embedded DNS, 127.0.0.11, listens in the container's namespace too.)
ports=$(gm sh -c "awk 'NR > 1 && \$4 == \"0A\" && \$2 !~ /^0B00007F:/ { split(\$2, a, \":\"); print a[2] }' /proc/net/tcp /proc/net/tcp6" \
    | sort -u | tr '\n' ' ')
[ "$ports" = "0016 1F90 " ] && pass "TCP listens on 22 and 8080 alone (hex $ports), no port for fcgiwrap" \
    || fail "TCP listening ports: $ports"
form() {  # form <curl options...>: a POST to /console/request
    web -X POST "$@" "$URL/console/request"
}
sudo_calls() { gm sh -c 'grep -c "COMMAND=" /run/gm/sudo.log || true'; }
before=$(sudo_calls)
code=$(form --data-urlencode kind=fogbank --data-urlencode verb=resize --data-urlencode server=old-bookings \
    --data-urlencode type=std.m)
loc=$(sed -n 's/^Location: *\([^[:space:]]*\).*/\1/ip' "$tmp/h")
id=${loc##*id=}
data=$(claim_check "$id")
[ "$code" = 303 ] && [ "$loc" = "/console/request?kind=fogbank&id=$id" ] && [ "$(spool_files)" = "$id.json " ] \
    && printf '%s\n' "$data" | grep -qF '"verb": "resize", "args": {"server": "old-bookings", "type": "std.m"}, "origin": "console"' \
    && [ "$(sudo_calls)" = $((before + 1)) ] \
    && pass "a form posts the same file: 303 to its page, origin console, through sudo ($data)" \
    || fail "the form: $code, Location [$loc], spool [$(spool_files)], $data"
code=$(web "$URL$loc")
grep -qF '<p class="outcome">submitted</p>' "$tmp/b" && grep -qi '^Refresh: 3' "$tmp/h" && [ "$code" = 200 ] \
    && grep -qF '<h1>Fogbank console</h1>' "$tmp/b" \
    && pass "the request's page: submitted, refreshed" || fail "the request's page: $code $(grep outcome "$tmp/b")"
outcome_in_state "$id" resize old-bookings done 'resized from std.l to std.m'
code=$(web "$URL$loc")
grep -qF '<p class="outcome">done: resized from std.l to std.m</p>' "$tmp/b" && ! grep -qi '^Refresh' "$tmp/h" \
    && grep -qF '<a href="/console/servers/old-bookings">Back to old-bookings</a>' "$tmp/b" \
    && pass "then its outcome event replaces submitted" || fail "the request's outcome page: $code $(grep outcome "$tmp/b")"
gm rm -f "$SPOOL/requests/$id.json"
form_err() {  # form_err <code> <reason> <curl options...>: refused before the spool, no sudo run
    want=$1; reason=$2; shift 2
    before=$(sudo_calls)
    code=$(form "$@")
    if [ "$code" = "$want" ] && grep -qF "<p class=\"outcome\">$reason</p>" "$tmp/b" && [ -z "$(spool_files)" ] \
       && [ "$(sudo_calls)" = "$before" ]; then
        pass "form refused ($code): $reason"
    else
        fail "form $*: $code, $(grep -o '<p class="outcome">.*</p>' "$tmp/b"), spool [$(spool_files)]"
    fi
}
form_err 400 'panel is not a kind of request here' -d 'kind=panel&verb=press&server=bookings'
form_err 400 'the form names no kind' -d 'verb=reboot&server=bookings'
form_err 400 'params is not a verb of fogbank' -d 'kind=fogbank&verb=params&server=bookings'
form_err 400 'server is not a name ([a-z0-9._-], 1 to 63 characters)' -d 'kind=fogbank&verb=reboot&server=..%2Fetc'
form_err 400 'type is not a name ([a-z0-9._-], 1 to 63 characters)' -d 'kind=fogbank&verb=resize&server=bookings&type=mem.l%20-n'
form_err 400 'resize needs its type' -d 'kind=fogbank&verb=resize&server=bookings'
form_err 400 'value: 1 to 256 printable characters' -d 'kind=fogbank&verb=set-param&server=bookings&setting=work_mem&value=8MB%0Afsync%3Doff'
form_err 400 'origin is not a field of reboot' -d 'kind=fogbank&verb=reboot&server=bookings&origin=gm'
form_err 400 'field server given twice' -d 'kind=fogbank&verb=reboot&server=bookings&server=old-bookings'
form_err 400 'a field is not UTF-8 text' -d 'kind=fogbank&verb=reboot&server=%FF'
form_err 415 'a form is application/x-www-form-urlencoded' -H 'Content-Type: application/json' -d '{"kind":"fogbank"}'
code=$(form -d "kind=fogbank&verb=reboot&server=bookings&x=$(printf 'a%.0s' $(seq 1 5000))")
[ "$code" = 413 ] && [ -z "$(spool_files)" ] && pass "a form over 4k: 413" || fail "a form over 4k: $code"
code=$(web -X PUT -d 'kind=fogbank' "$URL/console/request")
[ "$code" = 404 ] && pass "PUT /console/request: 404" || fail "PUT /console/request: $code"
code=$(web "$URL/console/request?kind=fogbank&id=../../etc/passwd")
[ "$code" = 404 ] && pass "a request's page for no id: 404" || fail "the page of a bad id: $code"
code=$(web "$URL/console/request/x")
[ "$code" = 404 ] && pass "/console/request/x: 404, no other script" || fail "/console/request/x: $code"
# The server page offers the forms on a fixable server (W2 §4.3).
web "$URL/console/servers/bookings" >/dev/null
w=$(grep -o '<input type="hidden" name="verb" value="[a-z-]*">' "$tmp/b" | sed 's/.*value="\(.*\)">/\1/' | tr '\n' ' ')
[ "$w" = "resize reboot set-param enable-extension download-log replication-role drop-replication-role drop-slot " ] \
    && grep -qF '<form class="request" method="post" action="/console/request">' "$tmp/b" \
    && grep -qF '<option value="std.l">std.l: Standard, size L: 1 vCPU, 1 GiB</option>' "$tmp/b" \
    && ! grep -qF '<option value="mem.m">' "$tmp/b" \
    && grep -qF '<label>Destination node <input name="destination" pattern="[a-z0-9._\-]{1,63}" maxlength="63" required></label>' "$tmp/b" \
    && grep -qF '<option value="repat_sub">repat_sub</option>' "$tmp/b" && grep -qF '<option value="old_sub">old_sub</option>' "$tmp/b" \
    && pass "bookings' page: the forms of a managed-db server ($w), its current type not offered, the slots listed" \
    || fail "bookings' forms: $w"
# A form of 0.11.0's (W2 §2.9): the same file as the CLI's, origin console.
code=$(form --data-urlencode kind=fogbank --data-urlencode verb=replication-role --data-urlencode server=bookings \
    --data-urlencode database=appdb --data-urlencode destination=bookings-own)
loc=$(sed -n 's/^Location: *\([^[:space:]]*\).*/\1/ip' "$tmp/h")
id=${loc##*id=}
data=$(claim_check "$id")
[ "$code" = 303 ] \
    && printf '%s\n' "$data" | grep -qF '"verb": "replication-role", "args": {"server": "bookings", "database": "appdb", "destination": "bookings-own"}, "origin": "console"' \
    && pass "the replication-role form posts its request, origin console" || fail "the replication-role form: $code, $data"
gm rm -f "$SPOOL/requests/$id.json"
form_err 400 'destination is not a name ([a-z0-9._-], 1 to 63 characters)' -d 'kind=fogbank&verb=replication-role&server=bookings&database=appdb&destination=..%2Fx'
form_err 400 'drop-slot needs its slot' -d 'kind=fogbank&verb=drop-slot&server=bookings'
web "$URL/console/servers/old-bookings" >/dev/null
w=$(grep -o '<input type="hidden" name="verb" value="[a-z-]*">' "$tmp/b" | sed 's/.*value="\(.*\)">/\1/' | tr '\n' ' ')
[ "$w" = "resize reboot " ] && pass "old-bookings' page: a vm server's forms ($w)" || fail "old-bookings' forms: $w"
# A state the provider rewrites (W2 §4.1: whole, through a rename), as root:
# the pages follow within seconds, a server's page gone with it.
gm sh -c "jq -c '.servers[0].status = \"rebooting\" | .servers |= .[:1]' /run/fogbank/state.json > /run/fogbank/.state.json.tmp \
    && chmod 0444 /run/fogbank/.state.json.tmp && mv -f /run/fogbank/.state.json.tmp /run/fogbank/state.json"
i=0
while [ "$i" -lt 15 ] && ! { web "$URL/console/" >/dev/null; grep -qF '<td>rebooting</td>' "$tmp/b"; }; do
    sleep 1; i=$((i + 1))
done
code=$(web "$URL/console/servers/old-bookings")
[ "$i" -lt 15 ] && [ "$code" = 404 ] \
    && pass "a rewritten state re-rendered within ${i} s: the new status, a server no longer listed gone (404)" \
    || fail "re-render: after ${i} s, /console/servers/old-bookings $code"
w=$(pb fogbank servers 2>&1 | grep -c rebooting)
[ "$w" = 1 ] && pass "fogbank servers reads the rewritten state" || fail "fogbank after the rewrite: $w"
# pgBadger on the bastion (master spec 7.6): on a log as a download leaves
# it (~/fogbank-logs/<server>/), its report into ~/reports/, as player.
timeout 60 ssh $SSH_OPTS player@127.0.0.1 \
    'mkdir -p ~/fogbank-logs/bookings && cat > ~/fogbank-logs/bookings/postgresql-2026-11-24_000000.log' \
    < "$HERE/fixtures/pgbadger-sample.log"
w=$(pb "pgbadger -q -f stderr --prefix '%t [%p]: user=%u,db=%d,app=%a,client=%h ' -o ~/reports/bookings.html ~/fogbank-logs/bookings/postgresql-2026-11-24_000000.log && ls ~/reports" 2>&1)
code=$(web "$URL/reports/bookings.html")
if printf '%s\n' "$w" | grep -qx bookings.html && [ "$code" = 200 ] && grep -qi 'pgbadger' "$tmp/b" \
   && grep -qi 'sailings' "$tmp/b"; then
    pass "pgBadger runs on the bastion as player: a fixture log's report in ~/reports/, served"
else
    fail "pgBadger on the bastion: $w; /reports/bookings.html $code"
fi
info "pgBadger: $(pb pgbadger --version 2>&1 | head -n 1)"
# A restart empties /run: the initial state again (W2 §4.1; spec D699).
info "restarting the bastion with Fogbank servers"
docker service update --force --detach "$BASTION" >/dev/null 2>&1
if B6=$(wait_healthy "$BASTION" "$B"); then
    pass "bastion restarted with Fogbank servers healthy ($B6)"
    B=$B6
else
    fail "bastion with Fogbank servers did not restart"
fi
i=0
while [ "$i" -lt 30 ] && [ "$(web "$URL/console/servers/old-bookings")" != 200 ]; do
    sleep 1; i=$((i + 1))
done
gm cat /run/fogbank/state.json | cmp -s - "$FOGBANK_STATE" && [ "$(web "$URL/console/servers/old-bookings")" = 200 ] \
    && web "$URL/console/" >/dev/null && ! grep -qF '<td>rebooting</td>' "$tmp/b" \
    && pass "after a restart: /run/fogbank/state.json the initial state again, every page back" \
    || fail "after a restart: the state or the pages not the initial state's"
out=$(pb gm-validate 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "gm-validate green with Fogbank servers" || fail "validator with Fogbank: exit $rc: $out"

# --- the request limits, a game option (0.9.0; master spec 8.7; interfaces
# §13.2): off, nothing limited; on, the wrapper's 16 pending, the CLI's
# exit 2, the form's 429 and origin check, nginx's limit on POST alone.
pending_count() { gm sh -c "ls -A $SPOOL/requests $SPOOL/processing" | grep -c '\.json$'; }
empty_spool() { gm sh -c "rm -f $SPOOL/requests/* $SPOOL/processing/*"; }
SAME="http://127.0.0.1:$WPORT"
LIMIT_TEXT='too many requests waiting (16); submit again once some are done'
FOREIGN_TEXT='this form must be sent from the Fogbank console'
NGINX_TEXT='Too many requests: wait a minute, then submit again.'
# Off (this container: no GM_REQUEST_LIMITS).
w=$(gm grep -c limit_req /run/web-front/nginx.conf || true)
! gm test -e /run/fogbank/request-limits && [ "$w" = 0 ] \
    && pass "limits off: no /run/fogbank/request-limits, no limit_req in nginx.conf" \
    || fail "limits off: the flag file or limit_req present ($w)"
empty_spool
bad=0
for n in $(seq 1 17); do asp reboot bookings >/dev/null 2>&1 || bad=$((bad + 1)); done
w=$(pending_count)
[ "$bad" = 0 ] && [ "$w" = 17 ] && pass "limits off: 17 pending requests written" \
    || fail "limits off: $bad refused, $w pending"
code=$(form -H 'Origin: http://elsewhere.example' -H 'Sec-Fetch-Site: cross-site' \
    -d 'kind=fogbank&verb=reboot&server=bookings')
w=$(pending_count)
[ "$code" = 303 ] && [ "$w" = 18 ] && pass "limits off: a form with a foreign Origin and Sec-Fetch-Site cross-site posts (303)" \
    || fail "limits off: the foreign form $code, $w pending"
empty_spool
codes=
for n in $(seq 1 25); do codes="$codes $(form -d 'kind=panel')"; done
case $codes in
    *429*) fail "limits off: a POST got 429 ($codes)" ;;
    *) pass "limits off: 25 POSTs at once, none 429" ;;
esac
# On: the variable as render passes it; the container restarted.
info "restarting the bastion with GM_REQUEST_LIMITS=on"
docker service update --detach --env-add GM_REQUEST_LIMITS=on "$BASTION" >/dev/null 2>&1
if B7=$(wait_healthy "$BASTION" "$B"); then
    pass "bastion with the request limits on healthy ($B7)"
    B=$B7
else
    fail "bastion with the request limits on not healthy"
fi
m=$(gm stat -c '%a %U:%G' /run/fogbank/request-limits 2>&1)
[ "$m" = "444 root:root" ] && [ "$(gm cat /run/fogbank/request-limits)" = on ] \
    && gm grep -q 'limit_req zone=fogbank_request burst=6 nodelay;' /run/web-front/nginx.conf \
    && gm grep -q 'limit_req_zone $fogbank_request_limit zone=fogbank_request:1m rate=12r/m;' /run/web-front/nginx.conf \
    && pass "limits on: /run/fogbank/request-limits root 0444 holding on, nginx's limit_req" \
    || fail "limits on: the flag file ($m) or nginx's limit missing"
# The wrapper: 20 at once from an empty spool, the count under the lock.
empty_spool
for n in $(seq 1 20); do
    (asp reboot bookings >/dev/null 2>"$tmp/race.$n"; echo $? > "$tmp/race.$n.rc") &
done
wait
ok=0; over=0
for n in $(seq 1 20); do
    case $(cat "$tmp/race.$n.rc") in
        0) ok=$((ok + 1)) ;;
        3) grep -qxF "$LIMIT_TEXT" "$tmp/race.$n" && over=$((over + 1)) ;;
    esac
done
w=$(pending_count)
[ "$ok" = 16 ] && [ "$over" = 4 ] && [ "$w" = 16 ] \
    && pass "limits on: 20 concurrent requests, 16 written, 4 refused with exit 3 (the count under the lock)" \
    || fail "limits on: concurrent: $ok written, $over over the limit, $w pending"
gm sh -c "for f in \$(ls $SPOOL/requests | head -n 8); do mv $SPOOL/requests/\$f $SPOOL/processing/; done"
out=$(asp reboot bookings 2>&1 >/dev/null); rc=$?
w=$(pending_count)
[ "$rc" = 3 ] && [ "$out" = "$LIMIT_TEXT" ] && [ "$w" = 16 ] \
    && pass "limits on: the 17th pending (8 in processing/) refused, exit 3, nothing written ($out)" \
    || fail "limits on: the 17th: exit $rc [$out], $w pending"
out=$(asp reboot nowhere/x 2>&1 >/dev/null); rc=$?
[ "$rc" = 2 ] && pass "limits on: a malformed request still exit 2" || fail "limits on: malformed: $rc $out"
out=$(timeout 30 ssh $SSH_OPTS player@127.0.0.1 fogbank reboot bookings </dev/null 2>&1); rc=$?
w=$(pending_count)
[ "$rc" = 2 ] && [ "$out" = "fogbank: $LIMIT_TEXT" ] && [ "$w" = 16 ] \
    && pass "limits on: fogbank reboot over the limit: the text, exit 2, nothing submitted" \
    || fail "limits on: fogbank over the limit: exit $rc [$out], $w pending"
code=$(form -H "Origin: $SAME" -H 'Sec-Fetch-Site: same-origin' -d 'kind=fogbank&verb=reboot&server=bookings')
w=$(pending_count)
[ "$code" = 429 ] && grep -qF "<p class=\"outcome\">$LIMIT_TEXT</p>" "$tmp/b" \
    && grep -qF '<h2>Request not submitted</h2>' "$tmp/b" && [ "$w" = 16 ] \
    && pass "limits on: the form over the limit: 429, Request not submitted, the text" \
    || fail "limits on: the form over the limit: $code, $(grep -o '<p class="outcome">.*</p>' "$tmp/b"), $w pending"
empty_spool
# The form handler's origin check: 403 before any wrapper runs.
for hdr in 'Origin: http://elsewhere.example' 'Origin: null' "Origin: http://127.0.0.1:$((WPORT + 1))" \
           'Sec-Fetch-Site: cross-site' 'Sec-Fetch-Site: same-site'; do
    form_err 403 "$FOREIGN_TEXT" -H "$hdr" -d 'kind=fogbank&verb=reboot&server=bookings'
done
code=$(form -H "Origin: HTTP://127.0.0.1:$WPORT" -H 'Sec-Fetch-Site: same-origin' \
    -d 'kind=fogbank&verb=reboot&server=bookings')
w=$(pending_count)
[ "$code" = 303 ] && [ "$w" = 1 ] && pass "limits on: a same-origin form posts (303)" \
    || fail "limits on: the same-origin form: $code, $w pending"
empty_spool
# nginx: a burst of POSTs past 12 a minute plus 6 gets 429 and the static
# page; the request's page (GET) never does.
sleep 30
codes=
for n in $(seq 1 25); do codes="$codes $(form -d 'kind=panel')"; done
n429=$(printf '%s\n' $codes | grep -c '^429$' || true)
form -d 'kind=panel' >/dev/null
if [ "$n429" -ge 10 ] && grep -qF "<p class=\"outcome\">$NGINX_TEXT</p>" "$tmp/b" \
   && grep -qF '<h1>Fogbank console</h1>' "$tmp/b" && [ -z "$(spool_files)" ]; then
    pass "limits on: a burst of 25 POSTs, $n429 refused by nginx with 429 and its page"
else
    fail "limits on: the burst: codes$codes; $(grep -o '<p class="outcome">.*</p>' "$tmp/b")"
fi
codes=
for n in $(seq 1 25); do codes="$codes $(web "$URL/console/request?kind=fogbank&id=20261124T150202Z-000000")"; done
case $codes in
    *429*) fail "limits on: a GET of the request's page got 429 ($codes)" ;;
    *) pass "limits on: 25 GETs of the request's page right after, none 429" ;;
esac
# Any other value stops the start; then off again, as before.
info "GM_REQUEST_LIMITS=yes"
docker service update --detach --env-add GM_REQUEST_LIMITS=yes "$BASTION" >/dev/null 2>&1
i=0; found=0
while [ "$i" -lt 90 ]; do
    if docker service logs "$BASTION" 2>&1 \
        | grep -qF "gm-entrypoint: fatal: GM_REQUEST_LIMITS: 'yes' is not on (or absent)"; then
        found=1; break
    fi
    sleep 3; i=$((i + 3))
done
[ "$found" = 1 ] && pass "GM_REQUEST_LIMITS=yes: the start refused" || fail "no refusal of GM_REQUEST_LIMITS=yes in the logs"
info "removing GM_REQUEST_LIMITS"
docker service update --detach --env-rm GM_REQUEST_LIMITS "$BASTION" >/dev/null 2>&1
if B8=$(wait_healthy "$BASTION" "$B"); then
    pass "bastion without the request limits healthy again ($B8)"
    B=$B8
else
    fail "bastion without the request limits not healthy again"
fi

# --- the control panel (0.10.0; v1.2 master spec 6.6; access model 7;
# capture W2 §8.3 to §8.5 and §9): a game with a panel and no Fogbank
# server, render's initial state mounted in place of Fogbank's. No loop
# here (chunk 5's): the presses stay in the spool, and the state is written
# by hand as the loop would write it (W2 §9.1: whole, through a rename).
# With it, a schema mission's three seed files (W3 §16.2), the starter
# marker removed so this start copies them.
info "a game with a control panel and no Fogbank server: the panel's initial state mounted"
gm rm -f /home/player/.gm-starter-copied
docker service update --detach --config-rm "${STACK}_fogbank_state" \
    --config-add "source=${STACK}_panel_state,target=/opt/gm/panel/initial-state.json,uid=0,gid=0,mode=0444" \
    --config-add "source=${STACK}_starter_panel,target=/opt/gm/starter/panel.md,uid=0,gid=0,mode=0444" \
    --config-add "source=${STACK}_starter_mapping,target=/opt/gm/starter/mapping-v1.md,uid=0,gid=0,mode=0444" \
    --config-add "source=${STACK}_starter_legacy,target=/opt/gm/starter/legacy-schema.sql,uid=0,gid=0,mode=0444" \
    --config-add "source=${STACK}_starter_target,target=/opt/gm/starter/target-schema.sql,uid=0,gid=0,mode=0444" \
    "$BASTION" >/dev/null 2>&1
if B9=$(wait_healthy "$BASTION" "$B"); then
    pass "bastion with a control panel healthy ($B9)"
    B=$B9
else
    fail "bastion with a control panel did not become healthy"
fi
WRAPPER=/usr/local/sbin/gm-panel-press
SPOOL=/run/spool/panel
m=$(gm stat -c '%a %U:%G' /run/panel /run/panel/state.json | tr '\n' ' ')
[ "$m" = "755 root:root 444 root:root " ] && gm cat /run/panel/state.json | cmp -s - "$PANEL_STATE" \
    && ! docker exec "$B" test -e /run/fogbank && ! docker exec "$B" test -e /run/spool/fogbank \
    && pass "the panel's initial state copied whole to /run/panel/state.json ($m); no Fogbank state or spool" \
    || fail "the panel's state file: $m"
check "player cannot write the panel's state file" sh -c "! timeout 30 ssh $SSH_OPTS player@127.0.0.1 'echo {} > /run/panel/state.json' </dev/null"
m=$(gm stat -c '%a %U:%G' $SPOOL $SPOOL/requests $SPOOL/processing | tr '\n' ' ')
[ "$m" = "700 root:root 700 root:root 700 root:root " ] && [ "$(gm readlink /var/spool/panel)" = "$SPOOL" ] \
    && [ -z "$(spool_files)" ] \
    && pass "the panel's spool root's own 0700, empty, /var/spool/panel -> $SPOOL ($m)" \
    || fail "the panel's spool: $m, link $(gm readlink /var/spool/panel)"
st=$(gm /command/s6-svstat -o up,wantedup /run/service/fcgiwrap 2>&1)
m=$(gm stat -c '%a %U:%G %F' /run/fcgiwrap/fcgiwrap.sock 2>&1)
[ "$st" = "true true" ] && [ "$m" = "660 root:www-data socket" ] \
    && pass "fcgiwrap up for the panel alone ($st), its socket $m" || fail "fcgiwrap with the panel: $st, $m"
w=$(pb sudo -n -l 2>&1 | sed -n '/may run the following commands/,$p' | sed 1d | sed 's/^ *//' | tr '\n' '|')
[ "$w" = "$WRAPPERS" ] && pass "sudo -n -l as player with a panel: the two wrappers ($w)" || fail "sudo -n -l with a panel: $w"
bad=
for u in player www-data; do
    for c in "ls $SPOOL" "ls /var/spool/panel/requests" "touch $SPOOL/requests/x.json" "mkdir $SPOOL/x"; do
        docker exec -u "$u" "$B" sh -c "$c" >/dev/null 2>&1 && bad="$bad [$u: $c]"
    done
done
[ -z "$bad" ] && pass "neither player nor www-data can read or write the panel's spool" || fail "the panel's spool reached:$bad"
w=$(docker exec -u player "$B" $WRAPPER cutover-stop 2>&1); rc=$?
[ "$rc" = 2 ] && [ -z "$(spool_files)" ] && pass "gm-panel-press run without sudo refuses, exit 2 ($w)" \
    || fail "gm-panel-press without sudo: exit $rc: $w"
# The wrapper's refusals (W2 §8.3, §9.3): exit 2, the reason, nothing written.
wrap_err 'usage: gm-panel-press <button> [<choice>]'
wrap_err 'usage: gm-panel-press <button> [<choice>]' run-monthly-report 2026-11 x
wrap_err 'nope is not a button of this panel' nope
wrap_err "button 'Cutover-Stop' is not a name ([a-z0-9._-], 1 to 63 characters)" Cutover-Stop
wrap_err "button '../etc' is not a name ([a-z0-9._-], 1 to 63 characters)" ../etc
wrap_err 'this button takes a choice' run-monthly-report
wrap_err 'this button takes no choice' cutover-stop now
wrap_err '2025-01 is not a choice of this button' run-monthly-report 2025-01
wrap_err 'choice: 1 to 256 printable characters' run-monthly-report "$(printf '2026-11\t')"
# Well-formed presses: one file each, the claim's syntax (requests.py).
id=$(asp run-monthly-report 2026-10); rc=$?
files=$(spool_files)
data=$(claim_check "$id")
m=$(gm stat -c '%a %U:%G' "$SPOOL/requests/$id.json" 2>&1)
printf '%s\n' "$data" | grep -qF '"kind": "panel"' \
    && printf '%s\n' "$data" | grep -qF '"verb": "press", "args": {"button": "run-monthly-report", "choice": {"month": "2026-10"}}, "origin": "cli"' \
    && [ "$rc" = 0 ] && [ "$files" = "$id.json " ] && [ "$m" = "600 root:root" ] \
    && pass "a press: one file $id.json, root 0600, kind panel, the choice as {month: 2026-10}, origin cli, the claim's syntax" \
    || fail "a press: exit $rc, files [$files], mode $m, $data"
gm rm -f "$SPOOL/requests/$id.json"
id=$(docker exec -u www-data "$B" sudo -n $WRAPPER cutover-stop)
data=$(claim_check "$id")
printf '%s\n' "$data" | grep -qF '"verb": "press", "args": {"button": "cutover-stop"}, "origin": "console"' \
    && pass "a press from www-data: no choice, origin console" || fail "www-data's press: $data"
gm rm -f "$SPOOL/requests/$id.json"
# panel_in_state <id> <button> <status> <text> [<choice value>]: the press's
# history entry appended, or its status and text replaced, as the loop
# writes them (W2 §9.2).
panel_in_state() {
    gm sh -c "jq -c --arg id '$1' --arg b '$2' --arg st '$3' --arg t '$4' --arg c '${5:-}' '
        (.buttons[] | select(.id == \$b)) as \$btn
        | if any(.history[]; .request == \$id)
          then .history |= map(if .request == \$id then .status = \$st | .text = \$t
                               | .ended_at = (if \$st == \"running\" then null else \"2026-12-02T14:05:00+00:00\" end)
                               else . end)
          else .history += [{request: \$id, at: \"2026-12-02T14:02:03+00:00\", button: \$b, team: \$btn.team,
                             label: \$btn.label, choice: (if \$c == \"\" then null else {(\$btn.choice.name): \$c} end),
                             origin: \"cli\", status: \$st, text: \$t,
                             ended_at: (if \$st == \"running\" then null else \"2026-12-02T14:02:03+00:00\" end)}]
          end
        ' /run/panel/state.json > /run/panel/.state.json.tmp && chmod 0444 /run/panel/.state.json.tmp \
        && mv -f /run/panel/.state.json.tmp /run/panel/state.json"
}
# The CLI's press (master spec 6.6): "pressed", then the history entry's
# text; exit 0 accepted, 1 refused, 2 malformed with nothing written.
pb panel press cutover-stop > "$tmp/cli.out" 2>&1 &
cli=$!
if id=$(first_request); then
    sleep 2
    panel_in_state "$id" cutover-stop running 'Stopping the application since 14:02'
fi
wait "$cli"; rc=$?
w=$(tr '\n' '|' < "$tmp/cli.out")
[ "$rc" = 0 ] && [ "$w" = "pressed: request $id|Stopping the application since 14:02|" ] \
    && pass "panel press: pressed, then its running text from the state, exit 0 ($w)" || fail "panel press: exit $rc: $w"
gm rm -f "$SPOOL/requests/$id.json"
pb panel press run-monthly-report 2026-11 > "$tmp/cli.out" 2>&1 &
cli=$!
if id=$(first_request); then
    data=$(claim_check "$id")
    panel_in_state "$id" run-monthly-report refused 'not available: the panel opens at the hand-over' 2026-11
fi
wait "$cli"; rc=$?
w=$(tr '\n' '|' < "$tmp/cli.out")
[ "$rc" = 1 ] && [ "$w" = "pressed: request $id|not available: the panel opens at the hand-over|" ] \
    && printf '%s\n' "$data" | grep -qF '"args": {"button": "run-monthly-report", "choice": {"month": "2026-11"}}, "origin": "cli"' \
    && pass "panel press with a choice, refused: its text, exit 1" || fail "panel press refused: exit $rc: $w; $data"
gm rm -f "$SPOOL/requests/$id.json"
pfail() {  # pfail <exit> <first line> <verb...>: the CLI's error, nothing in the spool
    want=$1; line=$2; shift 2
    out=$(pb panel "$@" 2>&1); rc=$?
    [ "$rc" = "$want" ] && [ "$(printf '%s\n' "$out" | head -n 1)" = "$line" ] && [ -z "$(spool_files)" ] \
        && pass "panel $*: exit $rc ($line)" || fail "panel $*: exit $rc: $out"
}
pfail 2 'panel: nope is not a button of this panel' press nope
pfail 2 'panel: this button takes a choice' press run-monthly-report
pfail 2 'panel: usage: press <button> [<choice>]' press
pfail 2 "panel: unknown verb 'stop'" stop
pfail 2 'panel: state takes no argument' state x
# The read verbs: the state, each button's availability, the history.
out=$(pb panel state 2>&1); rc=$?
miss=
for s in 'State: Not started' 'Presses are not taken now.' 'Application team' 'Reporting team' \
         'run-monthly-report takes a choice, month: 2026-11, 2026-10, 2026-09' 'Nothing running.' \
         "As of 2026-12-02 13:00, the customer's time."; do
    printf '%s\n' "$out" | grep -qF -- "$s" || miss="$miss [$s]"
done
printf '%s\n' "$out" | grep -Eq '^cutover-stop +Stop the application +no: the panel opens at the hand-over$' \
    || miss="$miss [cutover-stop's row]"
[ "$rc" = 0 ] && [ -z "$miss" ] && pass "panel state: the state, each button's availability and reason" \
    || fail "panel state: exit $rc, missing:$miss: $out"
out=$(pb panel history 2>&1); rc=$?
miss=
for s in 'Control panel: the presses, newest first' 'Stopping the application since 14:02'; do
    printf '%s\n' "$out" | grep -qF -- "$s" || miss="$miss [$s]"
done
first=$(printf '%s\n' "$out" | sed -n 4p)
[ "$rc" = 0 ] && [ -z "$miss" ] \
    && printf '%s\n' "$first" | grep -Eq '^2026-12-02 14:02 +run-monthly-report +Reporting team +2026-11 +the command +refused +not available: the panel opens at the hand-over +2026-12-02 14:02$' \
    && pass "panel history: the presses newest first, with their answers" || fail "panel history: exit $rc, missing:$miss: $out"
# The form (W2 §8.4): /panel/request, kind panel alone, the same handler.
form() {  # form <curl options...>: a POST to /panel/request
    web -X POST "$@" "$URL/panel/request"
}
before=$(sudo_calls)
code=$(form --data-urlencode kind=panel --data-urlencode verb=press --data-urlencode button=cutover-freeze)
loc=$(sed -n 's/^Location: *\([^[:space:]]*\).*/\1/ip' "$tmp/h")
id=${loc##*id=}
data=$(claim_check "$id")
[ "$code" = 303 ] && [ "$loc" = "/panel/request?kind=panel&id=$id" ] && [ "$(spool_files)" = "$id.json " ] \
    && printf '%s\n' "$data" | grep -qF '"verb": "press", "args": {"button": "cutover-freeze"}, "origin": "console"' \
    && [ "$(sudo_calls)" = $((before + 1)) ] \
    && pass "a form press: 303 to its page, origin console, through sudo ($data)" \
    || fail "the form press: $code, Location [$loc], spool [$(spool_files)], $data"
code=$(web "$URL$loc")
grep -qF '<p class="outcome">submitted</p>' "$tmp/b" && grep -qi '^Refresh: 3' "$tmp/h" && [ "$code" = 200 ] \
    && grep -qF '<h1>Control panel</h1>' "$tmp/b" \
    && pass "the press's page: submitted, refreshed" || fail "the press's page: $code $(grep outcome "$tmp/b")"
panel_in_state "$id" cutover-freeze running 'Freezing changes since 14:02'
code=$(web "$URL$loc")
grep -qF '<p class="outcome">Freezing changes since 14:02</p>' "$tmp/b" && grep -qi '^Refresh: 3' "$tmp/h" \
    && pass "then its running text, still refreshed" || fail "the press's running page: $code $(grep outcome "$tmp/b")"
panel_in_state "$id" cutover-freeze done 'Changes frozen at 14:03'
code=$(web "$URL$loc")
grep -qF '<p class="outcome">Changes frozen at 14:03</p>' "$tmp/b" && ! grep -qi '^Refresh' "$tmp/h" \
    && grep -qF '<a href="/panel/#button-cutover-freeze">Back to cutover-freeze</a>' "$tmp/b" \
    && pass "then its done text, no longer refreshed" || fail "the press's done page: $code $(grep outcome "$tmp/b")"
gm rm -f "$SPOOL/requests/$id.json"
code=$(form -d 'kind=panel&verb=press&button=run-monthly-report&choice=2026-09')
loc=$(sed -n 's/^Location: *\([^[:space:]]*\).*/\1/ip' "$tmp/h")
data=$(claim_check "${loc##*id=}")
[ "$code" = 303 ] && printf '%s\n' "$data" | grep -qF '"args": {"button": "run-monthly-report", "choice": {"month": "2026-09"}}, "origin": "console"' \
    && pass "a form press with its choice" || fail "a form press with a choice: $code $data"
gm rm -f "$SPOOL/requests/${loc##*id=}.json"
form_err 400 'fogbank is not a kind of request here' -d 'kind=fogbank&verb=reboot&server=bookings'
form_err 400 'press needs its button' -d 'kind=panel&verb=press'
form_err 400 'button is not a name ([a-z0-9._-], 1 to 63 characters)' -d 'kind=panel&verb=press&button=..%2Fetc'
form_err 400 'choice: 1 to 256 printable characters' -d 'kind=panel&verb=press&button=run-monthly-report&choice=a%0Ab'
form_err 400 'server is not a field of press' -d 'kind=panel&verb=press&button=cutover-stop&server=db'
form_err 400 'reboot is not a verb of panel' -d 'kind=panel&verb=reboot&button=cutover-stop'
# A malformed press reaches the wrapper (a name, a value) and is refused
# there, before the spool, its reason shown (access model 7).
for t in 'nope is not a button of this panel|button=nope' \
         '2025-01 is not a choice of this button|button=run-monthly-report&choice=2025-01' \
         'this button takes no choice|button=cutover-stop&choice=now'; do
    reason=${t%%|*}
    code=$(form -d "kind=panel&verb=press&${t#*|}")
    [ "$code" = 400 ] && grep -qF "<p class=\"outcome\">$reason</p>" "$tmp/b" && [ -z "$(spool_files)" ] \
        && pass "form press refused by the wrapper (400): $reason" \
        || fail "form ${t#*|}: $code, $(grep -o '<p class="outcome">.*</p>' "$tmp/b"), spool [$(spool_files)]"
done
code=$(web -X POST -d 'kind=fogbank&verb=reboot&server=bookings' "$URL/console/request")
c2=$(web "$URL/panel/request?kind=fogbank&id=20261202T140201Z-0c41aa")
[ "$code" = 404 ] && [ "$c2" = 404 ] && pass "no Fogbank here: /console/request 404, a fogbank request's page under /panel/ 404" \
    || fail "/console/request $code, /panel/request?kind=fogbank $c2"
# The request limits for the panel alone (W2 §8.5): off, then on.
empty_spool
bad=0
for n in $(seq 1 17); do asp cutover-stop >/dev/null 2>&1 || bad=$((bad + 1)); done
w=$(pending_count)
code=$(form -H 'Origin: http://elsewhere.example' -H 'Sec-Fetch-Site: cross-site' -d 'kind=panel&verb=press&button=cutover-stop')
[ "$bad" = 0 ] && [ "$w" = 17 ] && [ "$code" = 303 ] && ! gm test -e /run/panel/request-limits \
    && pass "panel limits off: 17 pending presses, a foreign form posts (303), no flag file" \
    || fail "panel limits off: $bad refused, $w pending, the foreign form $code"
empty_spool
info "restarting the bastion with a panel and GM_REQUEST_LIMITS=on"
docker service update --detach --env-add GM_REQUEST_LIMITS=on "$BASTION" >/dev/null 2>&1
if B10=$(wait_healthy "$BASTION" "$B"); then
    pass "bastion with a panel and the request limits on healthy ($B10)"
    B=$B10
else
    fail "bastion with a panel and the request limits on not healthy"
fi
m=$(gm stat -c '%a %U:%G' /run/panel/request-limits 2>&1)
zones=$(gm grep -o 'zone=[a-z_]*' /run/web-front/nginx.conf | sort -u | tr '\n' ' ')
[ "$m" = "444 root:root" ] && [ "$(gm cat /run/panel/request-limits)" = on ] && ! gm test -e /run/fogbank \
    && [ "$zones" = "zone=panel_request " ] \
    && pass "panel limits on: /run/panel/request-limits ($m), nginx's zone panel_request alone" \
    || fail "panel limits on: the flag $m, zones [$zones]"
PLIMIT_TEXT='too many presses waiting (16); press again once some are done'
empty_spool
for n in $(seq 1 20); do
    (asp cutover-stop >/dev/null 2>"$tmp/race.$n"; echo $? > "$tmp/race.$n.rc") &
done
wait
ok=0; over=0
for n in $(seq 1 20); do
    case $(cat "$tmp/race.$n.rc") in
        0) ok=$((ok + 1)) ;;
        3) grep -qxF "$PLIMIT_TEXT" "$tmp/race.$n" && over=$((over + 1)) ;;
    esac
done
w=$(pending_count)
out=$(asp cutover-stop 2>&1); rc=$?
[ "$ok" = 16 ] && [ "$over" = 4 ] && [ "$w" = 16 ] && [ "$rc" = 3 ] && [ "$out" = "$PLIMIT_TEXT" ] \
    && [ "$(pending_count)" = 16 ] \
    && pass "panel limits on: 20 concurrent presses, 16 written, 4 refused with exit 3; the 17th refused ($out)" \
    || fail "panel limits on: $ok written, $over over, $w pending, the 17th exit $rc: $out"
out=$(pb panel press cutover-stop 2>&1); rc=$?
[ "$rc" = 2 ] && [ "$out" = "panel: $PLIMIT_TEXT" ] && [ "$(pending_count)" = 16 ] \
    && pass "panel limits on: panel press over the limit, exit 2 ($out)" || fail "panel press over the limit: exit $rc: $out"
code=$(form -d 'kind=panel&verb=press&button=cutover-stop')
[ "$code" = 429 ] && grep -qF '<p class="outcome">too many presses waiting (16); press again once some are done</p>' "$tmp/b" \
    && pass "panel limits on: the form's 429 with the wrapper's text" || fail "panel limits on: the form $code"
empty_spool
before=$(sudo_calls)
for h in 'Origin: http://elsewhere.example' 'Origin: null' 'Sec-Fetch-Site: cross-site'; do
    code=$(form -H "$h" -d 'kind=panel&verb=press&button=cutover-stop')
    [ "$code" = 403 ] && grep -qF '<p class="outcome">this form must be sent from the control panel</p>' "$tmp/b" \
        && pass "panel limits on: $h refused, 403" || fail "panel limits on: $h: $code"
done
[ "$(sudo_calls)" = "$before" ] && [ -z "$(spool_files)" ] && pass "panel limits on: no wrapper run for a foreign form" \
    || fail "panel limits on: a foreign form ran the wrapper"
code=$(form -H "Origin: http://127.0.0.1:$WPORT" -H 'Sec-Fetch-Site: same-origin' -d 'kind=panel&verb=press&button=cutover-stop')
[ "$code" = 303 ] && [ "$(pending_count)" = 1 ] && pass "panel limits on: a same-origin press posts (303)" \
    || fail "panel limits on: a same-origin press $code"
empty_spool
sleep 30
codes=
for n in $(seq 1 25); do codes="$codes $(form -d 'kind=fogbank')"; done
n429=$(printf '%s\n' $codes | grep -c '^429$' || true)
form -d 'kind=fogbank' >/dev/null
if [ "$n429" -ge 10 ] && grep -qF '<p class="outcome">Too many presses: wait a minute, then press again.</p>' "$tmp/b" \
   && grep -qF '<h1>Control panel</h1>' "$tmp/b" && [ -z "$(spool_files)" ]; then
    pass "panel limits on: a burst of 25 POSTs, $n429 refused by nginx with 429 and the panel's page"
else
    fail "panel limits on: the burst: codes$codes; $(grep -o '<p class="outcome">.*</p>' "$tmp/b")"
fi
info "removing GM_REQUEST_LIMITS"
docker service update --detach --env-rm GM_REQUEST_LIMITS "$BASTION" >/dev/null 2>&1
if B11=$(wait_healthy "$BASTION" "$B"); then
    pass "bastion with a panel, without the request limits, healthy again ($B11)"
    B=$B11
else
    fail "bastion with a panel, without the request limits, not healthy again"
fi

# --- the control panel's page, the home and its documentation (0.10.0;
# v1.2 master spec 6.6, 6.8; access model 7; W2 §9, §12.3): rendered by the
# s6 service `panel` from the initial state, then from a loop's state
# written by hand (tests/fixtures/panel-state-loop.json, W2 §9.4's shape).
st=$(gm /command/s6-svstat -o up,wantedup /run/service/panel 2>&1)
i=0
while [ "$i" -lt 30 ] && [ "$(web "$URL/panel/")" != 200 ]; do
    sleep 1; i=$((i + 1))
done
m=$(gm stat -c '%a %U:%G' /run/web-front/www/panel /run/web-front/www/panel/index.html | tr '\n' ' ')
[ "$st" = "true true" ] && [ "$m" = "750 root:www-data 440 root:www-data " ] \
    && pass "the panel service up ($st), /panel/ written ($m)" || fail "the panel service: $st, $m"
code=$(web "$URL/panel/")
n=$(grep -c '<button type="button" disabled>' "$tmp/b")
miss=
for s in '<h1>Control panel</h1>' '<p class="state">Not started</p>' 'The panel takes no request now.' \
         '<section id="team-app" class="team">' '<h2>Application team</h2>' '<h2>Reporting team</h2>' \
         'Not available: the panel opens at the hand-over' '<h3>Stop the application</h3>' \
         'The application team stops the application: no more writes reach its database.' \
         '<a href="/docs/panel">How the panel works</a>' '<a href="/docs/panel-game">' \
         '<p>No request yet.</p>' "As of 2026-12-02 13:00, the customer's time."; do
    grep -qF -- "$s" "$tmp/b" || miss="$miss [$s]"
done
[ "$code" = 200 ] && [ "$n" = 3 ] && [ -z "$miss" ] && ! grep -q '<form' "$tmp/b" \
    && grep -qi '^Content-Type: text/html; charset=utf-8' "$tmp/h" \
    && pass "/panel/ from the initial state: two team cards, the three buttons greyed with the reason, no form" \
    || fail "/panel/ from the initial state: $code, $n greyed, missing:$miss"
c1=$(web "$URL/panel"); l1=$(sed -n 's/^Location: *\([^[:space:]]*\).*/\1/ip' "$tmp/h")
c2=$(web "$URL/panel/nothing")
[ "$c1" = 301 ] && [ "$l1" = /panel/ ] && [ "$c2" = 404 ] && pass "/panel redirected to /panel/, any other path under it 404" \
    || fail "/panel: $c1 $l1; /panel/nothing: $c2"
web "$URL/" >/dev/null
w=$(homelinks "$tmp/b")
section "$tmp/b" sites | grep -qF '<a href="/panel/">Control panel</a>' \
    && printf '%s\n' "$w" | grep -qF '/docs/panel /docs/panel-game' && ! grep -qF 'gm:announcements' "$tmp/b" \
    && ! grep -qF 'id="announcements"' "$tmp/b" \
    && pass "the home: Control panel under Sites, /docs/panel then /docs/panel-game under Tools, no announcement ($w)" \
    || fail "the home with a panel: $w"
c2=$(web "$URL/docs/panel-game")
grep -qF "control panel</h1>" "$tmp/b" && grep -qF 'Run a monthly report now' "$tmp/b"; w=$?
code=$(web "$URL/docs/panel")
[ "$code" = 200 ] && [ "$c2" = 200 ] && [ "$w" = 0 ] && grep -qF '<h1 id="the-control-panel">The control panel</h1>' "$tmp/b" \
    && grep -qF 'How buttons behave' "$tmp/b" && grep -qF 'What the panel does not do' "$tmp/b" \
    && grep -qF '<h2 id="leaving-a-password-for-a-team">Leaving a password for a team</h2>' "$tmp/b" \
    && grep -qF '~/panel/app-passwords/&lt;target&gt;/&lt;role&gt;' "$tmp/b" \
    && grep -qF 'is readable by others than player (chmod 600)' "$tmp/b" \
    && pass "/docs/panel (the generic page, the password drop of 0.11.0) and /docs/panel-game (the seed file) served" \
    || fail "/docs/panel $code, /docs/panel-game $c2"
# A schema mission's handouts (v1.2 master spec 8.3; W3 §16.2; spec D806).
ok=1
for f in mapping-v1.md legacy-schema.sql target-schema.sql; do
    [ "$(pb cat "$f" 2>&1)" = "$(cat "$HERE/fixtures/$f")" ] || ok=0
done
[ "$ok" = 1 ] && pass "mapping-v1.md, legacy-schema.sql and target-schema.sql copied into the home" \
    || fail "the schema mission's handouts in the home"
web "$URL/" >/dev/null
w=$(homelinks "$tmp/b")
section "$tmp/b" documents | grep -qF '<a href="/docs/mapping-v1">Mapping v1</a>' \
    && printf '%s\n' "$w" | grep -qF '/docs/issues /docs/mapping-v1 /docs/bricks/' \
    && ! printf '%s\n' "$w" | grep -q 'schema' \
    && pass "the home: Mapping v1 under Documents, after the issues, nothing for the .sql files ($w)" \
    || fail "the home with the schema handouts: $w"
code=$(web "$URL/docs/mapping-v1")
[ "$code" = 200 ] && grep -qF '<h1 id="mapping-v1">Mapping v1</h1>' "$tmp/b" \
    && grep -qF '<a href="/docs/mapping-v1">this page</a>' "$tmp/b" \
    && grep -qF '<td>placed_at</td>' "$tmp/b" \
    && pass "/docs/mapping-v1 rendered from the seed file, its table, its link to mapping-v1.md rewritten" \
    || fail "/docs/mapping-v1: $code $(grep -e '<h1' -e 'href' "$tmp/b" | head -5)"
bad=
for p in /docs/legacy-schema /docs/target-schema /docs/legacy-schema.sql /docs/target-schema.sql; do
    code=$(web "$URL$p")
    [ "$code" = 404 ] || bad="$bad $p:$code"
done
[ -z "$bad" ] && pass "no page for the .sql handouts (404)" || fail "the .sql handouts' pages:$bad"
# A loop's write (W2 §9.1: whole, through a rename): the page and the
# home follow within seconds.
docker exec -i "$B" sh -c 'cat > /run/panel/.state.json.tmp && chmod 0444 /run/panel/.state.json.tmp \
    && mv -f /run/panel/.state.json.tmp /run/panel/state.json' < "$PANEL_LOOP_STATE"
i=0
while [ "$i" -lt 15 ] && ! { web "$URL/panel/" >/dev/null; grep -qF 'Frozen, since 2026-12-02 13:58' "$tmp/b"; }; do
    sleep 1; i=$((i + 1))
done
miss=
for s in '<p class="state">Frozen, since 2026-12-02 13:58</p>' \
         '<p class="running"><span class="spinner" aria-hidden="true"></span>Stopping the application since 14:02 <span class="note">(started 14:02)</span></p>' \
         '<meta http-equiv="refresh" content="15">' \
         '<button type="button" disabled>Stop the application</button> <span class="reason">Not available: Application team is busy</span>' \
         '<p class="once">Asked once only.</p>' \
         '<form method="post" action="/panel/request">' '<input type="hidden" name="button" value="run-monthly-report">' \
         '<label>Month <select name="choice" required>' '<option value="2026-09">2026-09</option>' \
         '<details class="confirm">' '<p class="confirm">The report runs on the reporting server now. Run it?</p>' \
         '<button type="submit">Confirm: Run a monthly report now</button>' \
         '<td>2026-10</td><td>the page</td><td>failed</td><td>The report for 2026-10 failed at 14:01</td><td>2026-12-02 14:01</td>' \
         '<td>not available: already pressed</td>'; do
    grep -qF -- "$s" "$tmp/b" || miss="$miss [$s]"
done
rows=$(sed -n '/<section id="history">/,/<\/section>/p' "$tmp/b" | grep -c '^<tr><td>')
first=$(sed -n '/<section id="history">/,/<\/section>/p' "$tmp/b" | grep -m1 '^<tr><td>')
n=$(grep -c '<button type="button" disabled>' "$tmp/b")
[ "$i" -lt 15 ] && [ -z "$miss" ] && [ "$rows" = 4 ] && [ "$n" = 2 ] \
    && printf '%s\n' "$first" | grep -qF 'Stopping the application since 14:02' \
    && pass "a loop's state re-rendered within ${i} s: the state and since when, a running action with its spinner, a team's buttons greyed, a choice and a confirmation, the history newest first" \
    || fail "the loop's state on /panel/: after ${i} s, $rows history rows, $n greyed, missing:$miss"
web "$URL/" >/dev/null
s=$(sections "$tmp/b")
section "$tmp/b" announcements | grep -qF '<li><strong>2026-12-02 13:40</strong> The analysts sent a revised mapping: ~/mapping-v2.md</li>' \
    && [ "${s%% *}" = announcements ] \
    && pass "the home announces the scheduled handout delivered, at its top ($s)" || fail "the home's announcements: sections $s"
out=$(pb panel state 2>&1)
printf '%s\n' "$out" | grep -qF 'State: Frozen, since 2026-12-02 13:58' && printf '%s\n' "$out" | grep -qF 'Application team (busy)' \
    && printf '%s\n' "$out" | grep -Eq '^2026-12-02 14:02 +Application team +cutover-stop +Stopping the application since 14:02$' \
    && pass "panel state reads the loop's state: the state, the busy team, the running action" || fail "panel state: $out"
# `panel` is the front's own: a route of that name stops the start.
routes=$(docker service inspect -f '{{range .Spec.TaskTemplate.ContainerSpec.Env}}{{println .}}{{end}}' "$BASTION" \
    | sed -n 's/^GM_WEB_ROUTES=//p')
info "GM_WEB_ROUTES with a route named panel"
docker service update --detach --env-add 'GM_WEB_ROUTES=panel=stub:9090' "$BASTION" >/dev/null 2>&1
i=0; found=0
while [ "$i" -lt 90 ]; do
    if docker service logs "$BASTION" 2>&1 | grep -qF "gm-entrypoint: fatal: GM_WEB_ROUTES: /panel/ is the front's own"; then
        found=1; break
    fi
    sleep 3; i=$((i + 3))
done
[ "$found" = 1 ] && pass "a route named panel: the start refused" || fail "no refusal of a route named panel in the logs"
docker service update --detach --env-add "GM_WEB_ROUTES=$routes" "$BASTION" >/dev/null 2>&1
if B12=$(wait_healthy "$BASTION" "$B"); then
    pass "bastion with its routes back healthy ($B12)"
    B=$B12
else
    fail "bastion with its routes back not healthy"
fi

# --- partners.md naming a credential with no secret: the container is refused -----
info "partners.md back, its credential's secret not mounted"
docker service update --detach --config-add \
    "source=${STACK}_starter_partners,target=/opt/gm/starter/partners.md,uid=0,gid=0,mode=0444" \
    "$BASTION" >/dev/null 2>&1
i=0; found=0
while [ "$i" -lt 90 ]; do
    if docker service logs "$BASTION" 2>&1 \
        | grep -q 'gm-entrypoint: fatal: partners.md: {{credential:demo_customer}}: no secret /opt/gm/secrets/http_demo_customer'; then
        found=1; break
    fi
    sleep 3; i=$((i + 3))
done
[ "$found" = 1 ] && pass "a placeholder whose credential has no secret refused (demo_customer)" \
    || fail "no refusal of partners.md's credential without its secret in the logs"

# --- a required starter file missing: the container is refused --------------------
info "removing issues.md from the starter pack"
docker service update --detach --config-rm "${STACK}_starter_partners" \
    --config-rm "${STACK}_starter_issues" "$BASTION" >/dev/null 2>&1
i=0; found=0
while [ "$i" -lt 90 ]; do
    if docker service logs "$BASTION" 2>&1 \
        | grep -q 'gm-entrypoint: fatal: starter pack file /opt/gm/starter/issues.md is missing'; then
        found=1; break
    fi
    sleep 3; i=$((i + 3))
done
[ "$found" = 1 ] && pass "a missing required starter file refused (issues.md)" \
    || fail "no refusal of a missing issues.md in the logs"

echo
if [ "$failures" -eq 0 ]; then
    echo "stack test: all checks passed"
    exit 0
fi
echo "stack test: $failures check(s) failed"
docker service logs --tail 40 "$BASTION" 2>&1 || true
exit 1
