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
# Everything it creates is removed on exit, volumes included.
#
# Needs: a swarm manager (docker swarm init), both images built locally:
#   docker build -t 127.0.0.1:5000/dbagm/bastion:0.9.0 bricks/bastion
#   docker build -t 127.0.0.1:5000/dbagm/postgres:0.6.0 bricks/postgres
# debian:13-slim (the stub's image), an OpenSSH client (8.4 or later) and
# curl on this host, and free TCP ports GMTEST_BASTION_PORT (default 22222)
# and GMTEST_BASTION_WEB_PORT (default 28080).
# Usage: sh bricks/bastion/tests/run-stack-test.sh
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
PG_FIXTURES=$HERE/../../postgres/tests/fixtures
STARTER=$HERE/fixtures/starter
STACK=gmtest-bastion
IMAGE=127.0.0.1:5000/dbagm/bastion:0.9.0
PG_IMAGE=127.0.0.1:5000/dbagm/postgres:0.6.0
BASTION=${STACK}_bastion
DB=${STACK}_db
NET=${STACK}_net
STUB=${STACK}_stub
STUB_IMAGE=debian:13-slim
PORT=${GMTEST_BASTION_PORT:-22222}
WPORT=${GMTEST_BASTION_WEB_PORT:-28080}
export GMTEST_BASTION_PORT=$PORT GMTEST_BASTION_WEB_PORT=$WPORT
LABEL=dbagm.test=chunk3-bastion
CONFIGS="starter_readme starter_story starter_issues starter_policy starter_partners starter_register starter_overview doc_bastion doc_postgres seed_postgresql_conf seed_pg_hba_conf envelopes stub_upstream fogbank_state"
SECRETS="player_ssh_key player_ssh_pubkey dba_password tools_password monitoring_password http_demo_customer fogbank_admin_password"
FOGBANK_STATE=$HERE/fixtures/fogbank-state.json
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

# --- bastion replaced: host key, home and edits kept ------------------------------
fp=$(hostkey)
pb "echo 'my notes' >> README.md" || fail "player edits README.md"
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
check "no sudo on the bastion" sh -c "! docker exec $B sh -c 'command -v sudo'"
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
for f in data-policy.md partners.md data-register.md network-overview.md; do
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
for p in /docs/data-policy /docs/partners /docs/data-register /docs/network-overview; do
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
fb_page /console/servers/bookings "a managed-db server: its figures, use, hours, parameter set, extensions, log files, events" \
    '450.00 €: compute 210.00 €, storage 240.00 €' 'average 8.1%, peak 31.2%' '1.4 GiB of 200 GiB (0.7%)' \
    '<td>2026-11-24 15:00</td><td><code>mem.m</code></td><td class="num">30</td>' \
    '<td><code>shared_buffers</code></td><td><code>{memory}/4</code></td><td><code>256MB</code></td><td>static</td><td>applied</td>' \
    'pg_stat_statements' 'postgresql-2026-11-24_000000.log' 'done: resized from mem.l to mem.m'
fb_page /console/servers/old-bookings "a vm server: its figures and use, no managed part, no event" \
    '240.00 €: compute 180.00 €, storage 60.00 €' '1.1 GiB of 50 GiB (2.2%)' 'No event yet.'
check "/console/servers/old-bookings: no parameter set on a vm server" sh -c "! grep -q 'id=\"parameters\"' $tmp/b"
fb_page /console/types "Types and prices: the ladder, each kind's monthly price, storage's" \
    '<td><code>mem.m</code></td><td>Memory, size M: 0.5 vCPU, 1 GiB</td><td class="num">0.5</td><td class="num">1 GiB</td><td class="num">120.00 €</td><td class="num">210.00 €</td>' \
    '<td>standard</td><td class="num">1.20 €</td>'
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
    && pass "/docs/fogbank: the console's and the CLI's documentation" || fail "/docs/fogbank: $code"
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
    'postgresql-2026-11-24_000000.log' 'done: resized from mem.l to mem.m'
fb_cli show old-bookings -- 'Server old-bookings' '240.00 €: compute 180.00 €, storage 60.00 €'
fb_cli types -- 'Fogbank types and prices' '120.00 €            210.00 €' 'standard   1.20 €'
fb_cli events -- 'Fogbank events, newest first' 'modifying: resizing from mem.l to mem.m' \
    'resize type mem.m (origin cli)'
fb_cli events old-bookings -- 'Fogbank events of old-bookings, newest first' 'No event yet.'
fb_cli budget -- 'Fogbank budget — Skerrow Ferries Ltd' 'Spend to date   699.53 €' 'Forecast        843.67 €' \
    'Status          at risk' 'Compute    390.00 €  466.31 €  547.78 €' '-210.00 €'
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
fb_err 2 'fogbank: logs: unknown option --download' logs bookings --download postgresql-2026-11-24_000000.log
fb_err 2 "fogbank: unknown verb 'resize'" resize bookings mem.l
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
