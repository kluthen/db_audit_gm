#!/bin/sh
# Stack test of the PostgreSQL brick (build plan v0.1 chunk 2, v0.2
# chunk 6, v0.3 chunk 4 and v0.4 chunk 4, Done when).
#
# Deploys the brick as a two-service Swarm stack (stack.test.yml): db, a
# node seeding neither pg_cron nor a crontab, as in 0.3.0, and db2, the
# node with jobs (pg_cron preloaded, a seed crontab, a crontab role). With the
# seed files, the envelope file and the secrets as external configs and
# secrets created here, then checks, from a client container on the
# stack's network and from the GM side (docker exec):
#   - the image serves PostgreSQL 19 and the container becomes healthy;
#     (v0.6 chunk 17a) one pgcluu_collectd pass against it, with no error;
#   - SSH as `player` works, and `player` may sudo exactly the 3 wrappers;
#   - edits to /etc/postgresql survive gm-restart-db and a new container;
#   - the seed marker (/var/lib/gm-state) is out of player's and postgres's reach;
#   - the validator exits 0 in-envelope and 1 out-of-envelope;
#   - read-only root, capabilities, peer access for postgres;
#   - v0.2: the file log on the log volume (UTC, readable by player, not
#     in the service logs), pgBadger run as player into its home,
#     pg_stat_statements preloaded, the monitoring role (pg_monitor, the
#     secret's password), the secret out of player's reach;
#   - v0.3: the GM's reserve (reserved_connections on the command line),
#     the check role gm_check connecting through check-psql with every
#     ordinary slot taken and reading pg_hba_file_rules, two such sessions
#     fitting and a third refused, the PgBouncer lookup role and
#     gm_pgbouncer.lookup, the roles re-applied at a new container's start;
#     the seeded files' owner and mode restored by gm-reload-db,
#     gm-restart-db and a new container after a player's `sed -i`, never
#     through a symlink; gm-snapshot-db's tar restored into a fresh
#     container of a second stack (gmtest-pgr), with its data, the slot
#     gone, and the slot gone after a failed snapshot;
#   - v0.4 (chunk 4a): on db, the service cron down and gm-crontab refusing
#     to install; on db2, the cron daemon up after postgres and stopped
#     before it, the seed crontab installed once into the spool (volume
#     cronspool) with cron's owner and modes, its entry connecting as the
#     customer role cron_app through the password file /run/gm-cron/pgpass
#     (postgres-only) and appending to its log under
#     /var/log/postgresql/cron/ (read by player), gm-crontab listing,
#     refusing what it must and replacing the crontab, the replacement
#     surviving a new container, an empty crontab leaving the daemon up;
#     pg_cron preloaded, a job scheduled with
#     cron.schedule_in_database(..., username => 'cron_app') running as that
#     role and filling cron.job_run_details. No job is run by hand: each
#     waits for its schedule;
#   - v0.4 (chunk 4b): on both nodes every child of the postmaster at
#     oom_score_adj +300 (PG_OOM_ADJUST_* from the run script), the
#     postmaster, s6, sshd and cron at 0; check-psql --node reaching the
#     other node's instance as gm_check over the game network, both ways,
#     db2 admitting only gm_check from it; the footprint at rest;
#   - v0.5 (chunk 3a): rec, a primary whose seed turns TLS and pgaudit on,
#     serving TLS with the game's certificate (made by gmctl deploy's own
#     generator; verify-full against it, its fingerprint on the wire) and
#     turning plain connections away; pgaudit writing its classes into the
#     file log; no password in that log (initdb's roles before pgaudit is
#     loaded, load-data's password session with pgaudit off, a canary
#     showing what it would log otherwise); db (the option) and rec with the
#     role monitoring, db2 (no option) without it or its secret; an unknown
#     option refused; pdb, a `no-access` node: no player account, group
#     membership, sudo rules, ~/.pgpass or SSH login, sshd and PostgreSQL
#     up, gmctl's exec as postgres working; the image's G5 conditions; the
#     footprint at rest;
#   - v0.5 (chunk 3b): standby, cloned from rec the way load-data does it
#     (inject's own SQL for the replication role and the wait), started
#     while rec is down (the clone waits for it, bounded), then a readable,
#     read-only standby streaming from its slot, seen in rec's
#     pg_stat_replication, its password never in primary_conninfo nor in a
#     log, still streaming in a new container; the hand-over snapshot on
#     both, its temporary slot gone; (chunk 28) clone-standby --restore
#     keeping a setting written into the standby's postgresql.auto.conf,
#     the standby streaming after it, the default mode keeping nothing,
#     an unknown argument a usage error; rec's archive_command posting a
#     switched segment to the vault stand-in with every header, a refusal
#     and a short receipt failing honestly (the segment kept, the reason
#     in the server log), then shipped on the retry; vault-post with no
#     vault and with a bad usage; the nightly base backup moved to the next
#     minute, posted once, whole.
#   - v1.1 (chunk 3): mdb, a node in the managed mode (GM_PROVIDER_KIND=
#     managed-db), written `fixable` and mounting the player's key and
#     dba_password: no player account, sudo rules, ~/.pgpass or SSH login;
#     no dba role; the roles fogbank_admin and admin as master spec 7.3
#     builds them; the provider's configuration root-owned, its trailer
#     (allow_alter_system = off, the include of /etc/fogbank/params.conf),
#     kept root-owned by gm-reload-db and gm-restart-db; a parameter set
#     written as the provider would, a dynamic setting applied on reload
#     and a static one pending until a restart; every path of 7.3's closed
#     list refused to admin and every path of its open list allowed;
#     ALTER SYSTEM refused to postgres too; the GM's side through exec; and
#     the pg_cron measurement of 7.5 (MEASURE lines, never a failure):
#     whether admin can schedule a job that runs as another role or in a
#     database it doesn't own, under pg_cron's own grants and under a
#     managed service's (EXECUTE on schedule_in_database and alter_job).
#   - v1.2 (chunk 4): run on each built engine (GMTEST_ENGINE), the same
#     checks on every engine, each written for the engine's own forms
#     where they differ (docs/gm.md, "Engines"); no literal major in the
#     scripts and the image's PG_MAJOR; on 13, the GM's reserve as the
#     superuser slots check-psql connects into (as postgres, role
#     gm_check), the read rights as grants, pgCluu absent, and no mdb
#     (the managed mode is 19's).
#   - v1.2 (chunk 10): on a single-engine image, gm-pg-switch and
#     gm-pg-upgrade refusing (exit 2, "this node carries one engine"). With
#     GMTEST_PAIR, the pair image (13 with 19 beside it, capture W3 §14):
#     every check above on the engine's cluster, the data volumes at their
#     pair_path, the hand-over snapshot rooted at the volume (the engine's
#     cluster under 13/data, 19/data empty) restoring to the engine's
#     cluster; then on db the players' upgrade through the wrappers: the
#     status, the layout, the refusals naming the fixed directories, initdb,
#     pg_upgrade --check on the live server, its output readable by player,
#     the switch off, pg_upgrade --link, the switch to 19 (the outage
#     measured, MEASURE lines), the node serving 19 with its data, the GM's
#     reserve and gm_check, discard refused, then still 19 in a new
#     container.
#   - v1.2 (chunk 18; capture §18.2): sudo -l lists the seven wrappers;
#     gm-pg-basebackup refusing (exit 2) with nothing stopped on db (no
#     option standby_build), on the GM's standby and on the pair image, and
#     on db2 (the option) for each refused option and connection keyword;
#     on a single-engine image, db2 rebuilt by player from db with
#     -X stream -C -S db2_c18 -R (the replication role made as dba, its
#     pg_hba.conf line by player), in recovery, streaming, the slot active
#     on db, healthy, check-psql working (MEASURE standby-build); a wrong
#     host leaving it down and empty, a rerun on the slot bringing it back.
#   - v1.3 (chunk 2; master spec 6.3, 6.4, 6.6; capture W1 §1.7): on mdb,
#     pg_hba.conf opening with the provider's block, empty, then the seed
#     verbatim; log_replication_commands on (off on db, whose files and
#     slot functions are unchanged); the SQL slot functions closed to admin
#     (no overload executable, each name matched, a call failing with
#     42501) in postgres, appdb and databases admin makes from template1
#     and template0, open to postgres; wal_level = logical from the
#     parameter set and a reboot; a replication role made by the test, its
#     three lines written into the block as the provider will: db
#     subscribing through them (initial copy and streaming), the role
#     refused for pg_basebackup, pg_receivewal, replication=true, another
#     database and another address (the client), and for the slot
#     functions; its BASE_BACKUP over its logical walsender in mdb's log
#     with time and user; the subscription's own commands logged; the
#     hand-over snapshot working, its BASE_BACKUP logged as postgres,
#     local; the block, the revocations and the subscription surviving
#     gm-restart-db and a new container; DROP SUBSCRIPTION dropping its
#     slot over the walsender.
# Everything it creates is removed on exit, volumes included.
#
# Needs: a swarm manager (docker swarm init), the engine's image built
# locally, with the command gmctl fit prints for its pin (fit.build_command):
#   19: docker build --pull --no-cache -t 127.0.0.1:5000/dbagm/postgres:0.9.0 \
#         -t 127.0.0.1:5000/dbagm/postgres:0.9.0-pg19 --build-arg ENGINE=19 \
#         --build-arg ENGINE_SOURCE=pgdg --build-arg PG_AUDIT_PACKAGE=... bricks/postgres
#   13: the same with the 13 entry's arguments, tagged 0.9.0-pg13
#   the pair: 13's arguments, then PAIR=19, PAIR_SOURCE and 19's packages as
#     PAIR_<NAME>, tagged 0.9.0-pg13-19 alone (capture W3 §14.1)
# Usage: [GMTEST_ENGINE=13 [GMTEST_PAIR=19]] sh bricks/postgres/tests/run-stack-test.sh
#   GMTEST_ENGINE=<major> the engine, the brick's default by default.
#   GMTEST_PAIR=<major> the pair image of the engine and that major (one of
#   the engine's pair_with).
#   GMTEST_STACK=<name> names the stack, gmtest-pg by default (the restore
#   stack is <name>r, the client container <name>-client).
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
STACK=${GMTEST_STACK:-gmtest-pg}
GMTEST_STACK=$STACK                 # read by stack.test.yml's external names
export GMTEST_STACK
REPO=$(cd "$HERE/../../.." && pwd)
# The engine and its image (capture W1 §2.1), as the loader reads brick.yaml.
eval "$(cd "$REPO" && python3 - "${GMTEST_ENGINE:-}" "${GMTEST_PAIR:-}" <<'PY'
import shlex, sys
import yaml
from tools.gm import model
folder = model.REPO_ROOT / "bricks" / "postgres"
data = yaml.safe_load((folder / "brick.yaml").read_text())
engine = model.engine_id(sys.argv[1]) if sys.argv[1] else model.default_engine(data)
entry = model.brick_engines(data).get(engine)
if entry is None:
    sys.exit(f"GMTEST_ENGINE {sys.argv[1]}: not an engine of the postgres brick")
pair = model.engine_id(sys.argv[2]) if sys.argv[2] else None
if sys.argv[2] and pair not in [model.engine_id(e) for e in entry.get("pair_with") or []]:
    sys.exit(f"GMTEST_PAIR {sys.argv[2]}: not in engine {engine}'s pair_with")
brick = model.Definition("brick", data["id"], str(data["version"]), folder, data, "catalog",
                         engine=engine, pair=pair)
pgdata = next(v for v in data["volumes"] if v["name"] == "pgdata")
target = pgdata["pair_path"] if pair else pgdata["path"].replace(model.ENGINE_TOKEN, engine)
print(f"ENGINE={shlex.quote(engine)}")
print(f"PAIR={shlex.quote(pair or '')}")
print(f"GMTEST_PGDATA_TARGET={shlex.quote(target)}")
print(f"IMAGE={shlex.quote(model.image_key(brick))}")
print(f"MANAGED={'yes' if entry.get('managed') is True else 'no'}")
packages = (entry.get("source") or {}).get("packages") or {}
for arg in ("PG_AUDIT_PACKAGE", "PG_CRON_PACKAGE", "PG_CLUU_PACKAGE", "PLPGSQL_CHECK_PACKAGE"):
    print(f"{arg}={shlex.quote(str(packages.get(arg, '')))}")
knob = ((entry.get("knobs") or {}).get("password_encryption") or {}).get("default", "scram-sha-256")
print(f"PW_DEFAULT={shlex.quote(str(knob))}")
PY
)" || { echo "cannot read the engine's image from brick.yaml" >&2; exit 2; }
GMTEST_IMAGE=$IMAGE
V11_REPLICAS=${V11_REPLICAS:-1}
[ "$MANAGED" = yes ] || V11_REPLICAS=0
export GMTEST_IMAGE GMTEST_PGDATA_TARGET V11_REPLICAS
PGDATA_PATH=/var/lib/postgresql/$ENGINE/data
info() { printf '....  %s\n' "$*"; }
info "engine $ENGINE${PAIR:+, pair $PAIR}, image $IMAGE, data volume at $GMTEST_PGDATA_TARGET${MANAGED:+, managed mode $MANAGED}"
SERVICE=${STACK}_db
NET=${STACK}_net
CLIENT=${STACK}-client
LABEL=dbagm.test=chunk2-postgres
SERVICE2=${STACK}_db2               # the node with jobs (chunk 4)
CONFIGS="seed_postgresql_conf seed_pg_hba_conf envelopes seed_postgresql_jobs_conf seed_pg_hba_jobs_conf seed_crontab seed_postgresql_v05_conf seed_pg_hba_v05_conf seed_pg_hba_partners_conf"
CONFIGS="$CONFIGS seed_postgresql_standby_conf seed_crontab_v05 vault_standin"
SECRETS="player_ssh_pubkey dba_password monitoring_password gm_check_password pgbouncer_lookup_password role_cron_app_password tls_certificate tls_key"
SECRETS="$SECRETS replication_password http_vault_rec fogbank_admin_password"
VOLUMES="pgdata pgconf home gmstate pglog run cronspool pgdata2 pgconf2 home2 gmstate2 pglog2 run2 cronspool2"
VOLUMES="$VOLUMES pgdata3 pgconf3 home3 gmstate3 pglog3 run3 cronspool3 pgdata4 pgconf4 home4 gmstate4 pglog4 run4 cronspool4"
VOLUMES="$VOLUMES pgdata5 pgconf5 home5 gmstate5 pglog5 run5 cronspool5"
VOLUMES="$VOLUMES pgdata6 pgconf6 home6 gmstate6 pglog6 run6 cronspool6"
SERVICE3=${STACK}_rec               # the v0.5 primary: TLS, pgaudit, the option (chunk 3a)
SERVICE4=${STACK}_pdb               # a no-access node (chunk 3a)
SERVICE5=${STACK}_standby           # rec's standby (chunk 3b)
VSERVICE=${STACK}_vault             # the vault's stand-in (chunk 3b)
SERVICE6=${STACK}_mdb               # the managed mode (v1.1 chunk 3)
RSTACK=${STACK}r                  # the snapshot restored (chunk 4b)
RSERVICE=${RSTACK}_db
SSH_OPTS="-i /root/id -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o BatchMode=yes -o LogLevel=ERROR -o ConnectTimeout=10"

failures=0
pass() { printf 'PASS  %s\n' "$*"; }
fail() { printf 'FAIL  %s\n' "$*"; failures=$((failures + 1)); }
check() {  # check <description> <command...>: pass if the command succeeds
    d=$1; shift
    if "$@" >/dev/null 2>&1; then pass "$d"; else fail "$d"; fi
}
info() { printf '....  %s\n' "$*"; }

tmp=$(mktemp -d "${TMPDIR:-/tmp}/gmtest-pg.XXXXXX")

cleanup() {
    set +e
    info "teardown"
    docker rm -f "$CLIENT" >/dev/null 2>&1
    for st in "$STACK" "$RSTACK"; do
        docker stack rm "$st" >/dev/null 2>&1
    done
    for st in "$STACK" "$RSTACK"; do
        i=0
        while [ "$i" -lt 60 ] && [ -n "$(docker ps -aq -f "label=com.docker.stack.namespace=$st")" ]; do
            sleep 1; i=$((i + 1))
        done
        i=0
        while [ "$i" -lt 30 ] && docker network inspect "${st}_net" >/dev/null 2>&1; do
            sleep 1; i=$((i + 1))
        done
        for v in $VOLUMES; do
            j=0
            while docker volume inspect "${st}_$v" >/dev/null 2>&1 && [ "$j" -lt 20 ]; do
                docker volume rm "${st}_$v" >/dev/null 2>&1 || sleep 1
                j=$((j + 1))
            done
        done
    done
    for c in $CONFIGS; do docker config rm "${STACK}_$c" >/dev/null 2>&1; done
    for s in $SECRETS; do docker secret rm "${STACK}_$s" >/dev/null 2>&1; done
    rm -rf "${tmp:?}"
    left=$(docker ps -aq -f "label=com.docker.stack.namespace=$STACK")$(docker ps -aq -f "label=com.docker.stack.namespace=$RSTACK")
    left="$left$(docker volume ls -q -f "name=${STACK}_")$(docker volume ls -q -f "name=${RSTACK}_")$(docker config ls -q -f "name=${STACK}_")$(docker secret ls -q -f "name=${STACK}_")"
    if [ -n "$left" ]; then
        echo "WARNING: teardown left objects behind: $left"
    else
        info "teardown complete: no container, volume, config or secret left"
    fi
}
trap cleanup EXIT
trap 'exit 130' INT TERM

docker image inspect "$IMAGE" >/dev/null 2>&1 || { echo "image $IMAGE not built" >&2; exit 2; }
# `base:` against the image's /etc/os-release (v0.6 capture W1 item 1)
if out=$(sh "$HERE/../../../tools/tests/check-base.sh" "$HERE/.." "$IMAGE"); then pass "$out"; else fail "$out"; fi
for st in "$STACK" "$RSTACK"; do
    if [ -n "$(docker stack ls --format '{{.Name}}' | grep -x "$st" || true)" ]; then
        echo "stack $st already exists; remove it first" >&2
        exit 2
    fi
done

# --- per-game material, as gmctl deploy would create it ---------------------
ssh-keygen -q -t ed25519 -N '' -C gmtest-player -f "$tmp/id"
# A password with the characters .pgpass and SQL must escape.
DBA_PASSWORD="T:$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')'q\\z"
printf '%s' "$DBA_PASSWORD" > "$tmp/dba_password"
MON_PASSWORD="M:$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')'q\\z"
printf '%s' "$MON_PASSWORD" > "$tmp/monitoring_password"
GMC_PASSWORD="G:$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')'q\\z"
printf '%s' "$GMC_PASSWORD" > "$tmp/gm_check_password"
LOOKUP_PASSWORD="L:$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')'q\\z"
printf '%s' "$LOOKUP_PASSWORD" > "$tmp/pgbouncer_lookup_password"
APP_PASSWORD="app-$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"
ROLE_PASSWORD="C:$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')'q\\z"   # crontab role cron_app
printf '%s' "$ROLE_PASSWORD" > "$tmp/role_cron_app_password"
# The game's TLS pair, made by gmctl deploy's own generator (v0.5 capture W1
# item 6): every postgres node's name and localhost.
(cd "$REPO" && python3 -c 'import sys; from pathlib import Path; from tools.gm import deploy
deploy.openssl_certificate(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:])' \
    "$tmp/tls.crt" "$tmp/tls.key" db db2 rec standby pdb mdb localhost) || { echo "no TLS pair" >&2; exit 2; }
# The standby's replication role and the vault's credential (chunk 3b): the
# first in secrets/ as gmctl deploy writes it, read by inject's own SQL.
mkdir -p "$tmp/secrets"
REPL_PASSWORD="R:$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')"
printf '%s' "$REPL_PASSWORD" > "$tmp/secrets/replication_password"
VAULT_CREDENTIAL="V$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n')"
printf '%s' "$VAULT_CREDENTIAL" > "$tmp/http_vault_rec"
chmod 0644 "$tmp/tls.crt"
# The managed mode's master user (v1.1 chunk 3), with the characters SQL
# and a password file must escape.
ADMIN_PASSWORD="A:$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')'q\\z"
printf '%s' "$ADMIN_PASSWORD" > "$tmp/fogbank_admin_password"

# The seeds as the engine reads them (v1.2 chunk 4): a fixture's setting the
# engine lacks (19's log_autoanalyze_min_duration on 13) commented out;
# where the engine's password_encryption defaults to md5 (13), SCRAM set, as
# the fixtures' pg_hba.conf lines expect. Unchanged on 19.
docker run --rm --user postgres --entrypoint "/usr/lib/postgresql/$ENGINE/bin/postgres" "$IMAGE" --describe-config \
    | cut -f1 > "$tmp/settings" || { echo "cannot list the engine's settings" >&2; exit 2; }
engine_seed() {  # engine_seed <fixture>: prints the path of the engine's copy
    out="$tmp/seed-$(basename "$1")"
    awk -v known="$tmp/settings" 'BEGIN { while ((getline s < known) > 0) k[tolower(s)] = 1 }
        /^[a-zA-Z_]+[ \t]*=/ { n = $0; sub(/[ \t]*=.*/, "", n)
            if (!(tolower(n) in k)) { print "# " $0 "   # not a setting of this engine (stack test)"; next } }
        { print }' "$1" > "$out"
    if [ "$PW_DEFAULT" != scram-sha-256 ]; then
        printf '%s\n' "password_encryption = scram-sha-256   # stack test: the engine's default is $PW_DEFAULT" >> "$out"
    fi
    echo "$out"
}
for f in postgresql.conf postgresql-jobs.conf postgresql-v05.conf postgresql-standby.conf; do
    engine_seed "$HERE/fixtures/$f" >/dev/null
done
w=$(grep -c "not a setting of this engine" "$tmp"/seed-postgresql*.conf | sed 's#.*/seed-##' | tr '\n' ' ')
info "seeds for engine $ENGINE: settings commented out per file: $w"
docker config create -l "$LABEL" "${STACK}_seed_postgresql_conf" "$tmp/seed-postgresql.conf" >/dev/null
docker config create -l "$LABEL" "${STACK}_seed_pg_hba_conf" "$HERE/fixtures/pg_hba.conf" >/dev/null
docker config create -l "$LABEL" "${STACK}_envelopes" "$HERE/fixtures/envelopes.conf" >/dev/null
docker config create -l "$LABEL" "${STACK}_seed_postgresql_jobs_conf" "$tmp/seed-postgresql-jobs.conf" >/dev/null
docker config create -l "$LABEL" "${STACK}_seed_pg_hba_jobs_conf" "$HERE/fixtures/pg_hba-jobs.conf" >/dev/null
docker config create -l "$LABEL" "${STACK}_seed_crontab" "$HERE/fixtures/crontab" >/dev/null
docker config create -l "$LABEL" "${STACK}_seed_postgresql_v05_conf" "$tmp/seed-postgresql-v05.conf" >/dev/null
docker config create -l "$LABEL" "${STACK}_seed_pg_hba_v05_conf" "$HERE/fixtures/pg_hba-v05.conf" >/dev/null
docker config create -l "$LABEL" "${STACK}_seed_pg_hba_partners_conf" "$HERE/fixtures/pg_hba-partners.conf" >/dev/null
docker secret create -l "$LABEL" "${STACK}_tls_certificate" "$tmp/tls.crt" >/dev/null
docker secret create -l "$LABEL" "${STACK}_tls_key" "$tmp/tls.key" >/dev/null
docker config create -l "$LABEL" "${STACK}_seed_postgresql_standby_conf" "$tmp/seed-postgresql-standby.conf" >/dev/null
docker config create -l "$LABEL" "${STACK}_seed_crontab_v05" "$HERE/fixtures/crontab-v05" >/dev/null
docker config create -l "$LABEL" "${STACK}_vault_standin" "$HERE/fixtures/vault-standin.pl" >/dev/null
docker secret create -l "$LABEL" "${STACK}_replication_password" "$tmp/secrets/replication_password" >/dev/null
docker secret create -l "$LABEL" "${STACK}_http_vault_rec" "$tmp/http_vault_rec" >/dev/null
docker secret create -l "$LABEL" "${STACK}_player_ssh_pubkey" "$tmp/id.pub" >/dev/null
docker secret create -l "$LABEL" "${STACK}_dba_password" "$tmp/dba_password" >/dev/null
docker secret create -l "$LABEL" "${STACK}_monitoring_password" "$tmp/monitoring_password" >/dev/null
docker secret create -l "$LABEL" "${STACK}_gm_check_password" "$tmp/gm_check_password" >/dev/null
docker secret create -l "$LABEL" "${STACK}_pgbouncer_lookup_password" "$tmp/pgbouncer_lookup_password" >/dev/null
docker secret create -l "$LABEL" "${STACK}_role_cron_app_password" "$tmp/role_cron_app_password" >/dev/null
docker secret create -l "$LABEL" "${STACK}_fogbank_admin_password" "$tmp/fogbank_admin_password" >/dev/null

info "deploying stack $STACK"
docker stack deploy --resolve-image never -c "$HERE/stack.test.yml" "$STACK" >/dev/null 2>&1

# From here on, every check records its own result; keep going on failure.
set +e

db_container() { docker ps -q -f "label=com.docker.swarm.service.name=${1:-$SERVICE}" -f status=running | head -n 1; }
wait_healthy() {  # wait_healthy [old-container-id [service]]: prints the healthy container id
    i=0
    while [ "$i" -lt 180 ]; do
        c=$(db_container "${2:-}")
        if [ -n "$c" ] && [ "$c" != "${1:-}" ] \
           && [ "$(docker inspect -f '{{.State.Health.Status}}' "$c" 2>/dev/null)" = healthy ]; then
            echo "$c"
            return 0
        fi
        sleep 2; i=$((i + 2))
    done
    return 1
}

if C=$(wait_healthy); then
    pass "service deployed and container healthy ($C)"
else
    fail "container did not become healthy"
    docker service ps --no-trunc "$SERVICE" || true
    docker service logs --tail 60 "$SERVICE" 2>&1 || true
    exit 1
fi
if J=$(wait_healthy "" "$SERVICE2"); then
    pass "the node with jobs, db2, deployed and healthy ($J)"
else
    fail "db2 did not become healthy"
    docker service ps --no-trunc "$SERVICE2" || true
    docker service logs --tail 60 "$SERVICE2" 2>&1 || true
    exit 1
fi
V11_SERVICES=$SERVICE6
[ "$MANAGED" = yes ] || V11_SERVICES=
for svc in "$SERVICE3" "$SERVICE4" "$SERVICE5" $V11_SERVICES; do
    if c=$(wait_healthy "" "$svc"); then
        pass "v0.5: $svc deployed and healthy ($c)"
    else
        fail "$svc did not become healthy"
        docker service ps --no-trunc "$svc" || true
        docker service logs --tail 60 "$svc" 2>&1 || true
        exit 1
    fi
done
REC=$(db_container "$SERVICE3")
PDB=$(db_container "$SERVICE4")
SB=$(db_container "$SERVICE5")
MDB=
[ "$MANAGED" = yes ] && MDB=$(db_container "$SERVICE6")
i=0
while [ "$i" -lt 60 ] && [ -z "$(db_container "$VSERVICE")" ]; do sleep 2; i=$((i + 2)); done
VAULT=$(db_container "$VSERVICE")
[ -n "$VAULT" ] && pass "the vault's stand-in runs ($VAULT)" || { fail "the vault's stand-in did not start"; exit 1; }
# What a data file and load-data would do on db2 (chunk 7's in a game): the
# crontab role with its secret's password, the tables its jobs write, the
# extension pg_cron and a job scheduled for the role. Done now, so that the
# seeded crontab entry and the pg_cron job run on their own schedules while
# the db checks below go on; read back in the v0.4 section.
printf '%s\n' \
    "create role cron_app login password :'pw';" \
    "create table cron_daemon_runs (job text, who text default current_user, at timestamptz default now());" \
    "grant insert on cron_daemon_runs to cron_app;" \
    "create extension pg_cron;" \
    "create table pg_cron_runs (who text default current_user, at timestamptz default now());" \
    "grant insert on pg_cron_runs to cron_app;" \
    "select cron.schedule_in_database('stack-test', '5 seconds', 'insert into pg_cron_runs default values', 'postgres', username => 'cron_app');" \
    | docker exec -i -u postgres "$J" psql -X -q -At -v ON_ERROR_STOP=1 -v pw="$ROLE_PASSWORD" -d postgres >/dev/null 2>"$tmp/db2-setup.err" \
    && pass "db2: role cron_app, its tables, pg_cron and a job for cron_app created as postgres" \
    || fail "db2 setup: $(cat "$tmp/db2-setup.err")"

# --- client on the stack network ---------------------------------------------
docker run -d --name "$CLIENT" --network "$NET" -v "$tmp:/k:ro" \
    --entrypoint /bin/sh "$IMAGE" -c 'cp /k/id /root/id && chmod 600 /root/id && exec sleep 3600' >/dev/null
sleep 2
pssh() { docker exec -i "$CLIENT" timeout 120 ssh $SSH_OPTS player@db "$@"; }
gm() { docker exec -i "$C" "$@"; }
gm_pg() { docker exec -i -u postgres "$C" "$@"; }

# --- PostgreSQL served -------------------------------------------------------
v=$(docker exec -e PGPASSWORD="$DBA_PASSWORD" "$CLIENT" psql -h db -U dba -d postgres -XAtc 'show server_version' 2>&1 || true)
case $v in "$ENGINE".*) pass "serves PostgreSQL $ENGINE over TCP as dba (server_version $v)" ;; *) fail "TCP psql as dba: $v" ;; esac
w=$(docker image inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$IMAGE" | grep '^PG_MAJOR=')
[ "$w" = "PG_MAJOR=$ENGINE" ] && pass "the image's environment names its engine ($w)" || fail "the image's PG_MAJOR: $w"
w=$(gm cat /run/s6/container_environment/PG_MAJOR 2>&1)
[ "$w" = "$ENGINE" ] && pass "s6-overlay keeps PG_MAJOR $w for the scripts after the entrypoint" || fail "s6's PG_MAJOR: $w"
w=$(docker image inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$IMAGE" | grep '^PG_PAIR=')
[ "$w" = "PG_PAIR=$PAIR" ] && pass "the image's PG_PAIR names its pair, if any ($w)" || fail "the image's PG_PAIR: $w"
w=$(gm ls /usr/lib/postgresql | tr '\n' ' ')
[ "$w" = "$(printf '%s\n' "$ENGINE" $PAIR | sort -n | tr '\n' ' ')" ] && pass "the image's majors: $w" || fail "the image's majors: $w"
w=$(gm grep -lE '(/|-)1[0-9]([^0-9.]|$)|PostgreSQL 1[0-9]' /usr/local/sbin/gm-entrypoint /usr/local/sbin/gm-reload-db \
    /usr/local/sbin/gm-restart-db /usr/local/sbin/gm-snapshot-db /usr/local/sbin/gm-validate /usr/local/sbin/gm-crontab \
    /usr/local/sbin/gm-pg-switch /usr/local/sbin/gm-pg-upgrade /usr/local/sbin/gm-pg-basebackup \
    /usr/local/lib/gm/clone-standby /usr/local/lib/gm/check-psql /usr/local/lib/gm/healthcheck \
    /etc/s6-overlay/s6-rc.d/postgres/run /etc/profile.d/gm-postgres.sh /opt/gm/validator/validate.sh 2>&1)
[ -z "$w" ] && pass "no literal major in the brick's scripts" || fail "a literal major in: $w"
w=$(pssh "sh -lc 'command -v pg_ctl'; grep -c 'PostgreSQL $ENGINE database node' /etc/motd" 2>&1 | tr '\n' ' ')
[ "$w" = "/usr/lib/postgresql/$ENGINE/bin/pg_ctl 1 " ] && pass "player's PATH and motd name the engine ($w)" || fail "player's PATH and motd: $w"
check "GM: postgres peer over the local socket" sh -c "[ \"\$(docker exec -u postgres $C psql -XAtc 'select current_user')\" = postgres ]"

# --- SSH and sudo ------------------------------------------------------------
u=$(pssh id -un 2>&1 || true)
[ "$u" = player ] && pass "SSH as player with the secret's key" || fail "SSH as player: $u"
check "SSH as root refused" sh -c "! docker exec $CLIENT ssh $SSH_OPTS root@db true"
w=$(pssh "psql -XAtc 'select current_user'" 2>&1 || true)
[ "$w" = dba ] && pass "player's psql connects as dba through ~/.pgpass" || fail "player psql: $w"

allowed=$(pssh sudo -n -l 2>&1 | sed -n '/may run the following commands/,$p' | sed 1d | tr -s ' \t' ' ' | sed 's/^ //')
expected='(root) NOPASSWD: /usr/local/sbin/gm-reload-db "", /usr/local/sbin/gm-restart-db "", /usr/local/sbin/gm-validate "", /usr/local/sbin/gm-crontab, /usr/local/sbin/gm-pg-switch, /usr/local/sbin/gm-pg-upgrade, /usr/local/sbin/gm-pg-basebackup'
[ "$allowed" = "$expected" ] && pass "sudo -l lists exactly the seven wrappers, three with no arguments, gm-crontab, gm-pg-switch, gm-pg-upgrade and gm-pg-basebackup with their own checks" \
    || fail "sudo -l: got [$allowed]"
if [ -z "$PAIR" ]; then
    # v1.2 (chunk 10): the pair's wrappers refuse on a single-engine image
    for cmd in "gm-pg-switch" "gm-pg-switch $ENGINE" "gm-pg-upgrade initdb" "gm-pg-upgrade pg_upgrade --check" "gm-pg-upgrade discard"; do
        out=$(pssh "sudo -n $cmd" 2>&1); rc=$?
        [ "$rc" -eq 2 ] && [ "$out" = "${cmd%% *}: this node carries one engine ($ENGINE)" ] \
            && pass "sudo $cmd refused on a single-engine image (exit 2: $out)" || fail "sudo $cmd on one engine: exit $rc: $out"
    done
fi
check "sudo refuses /bin/sh" sh -c "! docker exec $CLIENT ssh $SSH_OPTS player@db sudo -n /bin/sh -c true"
check "sudo refuses /usr/bin/id" sh -c "! docker exec $CLIENT ssh $SSH_OPTS player@db sudo -n /usr/bin/id"
check "sudo refuses a wrapper with arguments" sh -c "! docker exec $CLIENT ssh $SSH_OPTS player@db sudo -n /usr/local/sbin/gm-validate /etc/passwd"
check "sudo refuses -u postgres" sh -c "! docker exec $CLIENT ssh $SSH_OPTS player@db sudo -n -u postgres /usr/local/sbin/gm-validate"
check "sudo refuses -s" sh -c "! docker exec $CLIENT ssh $SSH_OPTS player@db sudo -n -s"

# --- validator: in envelope ---------------------------------------------------
out=$(pssh sudo -n gm-validate 2>&1); rc=$?
[ "$rc" -eq 0 ] && [ "$out" = "${out#*sudo:}" ] && pass "gm-validate green on the seed, no sudo warning (exit 0: $out)" \
    || fail "gm-validate on seed: exit $rc: $out"
check "sudo logs to /run/gm/sudo.log" docker exec "$C" grep -q 'COMMAND=/usr/local/sbin/gm-validate' /run/gm/sudo.log
m=$(gm stat -c '%a %U:%G' /etc/postgresql /etc/postgresql/postgresql.conf /var/lib/gm-state /var/lib/gm-state/.gm-seeded /home/player /home/player/.pgpass /run/postgresql | tr '\n' ' ')
[ "$m" = "2775 postgres:pgconf 664 postgres:pgconf 755 root:root 444 root:root 750 player:player 600 player:player 2775 postgres:postgres " ] \
    && pass "ownership and modes set by the entrypoint ($m)" || fail "ownership and modes: $m"
out=$(gm_pg /opt/gm/validator/validate.sh 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "GM run of the validator as postgres green (exit 0)" || fail "GM validator: exit $rc: $out"

# --- seed marker out of the players' reach (release gate RG-1) ----------------
MARKER=/var/lib/gm-state/.gm-seeded
denied() {  # denied <description> <remote command>: pass if player's command fails
    d=$1; shift
    if pssh "$@" >/dev/null 2>&1; then fail "$d"; else pass "$d"; fi
}
marker0=$(gm cat "$MARKER")
check "no marker in the group-writable /etc/postgresql" gm test ! -e /etc/postgresql/.gm-seeded
denied "player cannot remove the marker" rm -f "$MARKER"
denied "player cannot rename the marker" mv -f "$MARKER" "$MARKER.x"
denied "player cannot move the marker to /etc/postgresql" mv -f "$MARKER" /etc/postgresql/x
denied "player cannot overwrite the marker" "echo x > $MARKER"
denied "player cannot create a file next to the marker" touch /var/lib/gm-state/x
denied "dba's COPY TO PROGRAM (as postgres) cannot remove the marker" \
    "psql -X -v ON_ERROR_STOP=1 -c \"copy (select 1) to program 'rm -f $MARKER'\""
check "postgres cannot remove the marker" sh -c "! docker exec -u postgres $C rm -f $MARKER"
[ "$(gm cat "$MARKER")" = "$marker0" ] && pass "marker unchanged after the attempts" || fail "marker changed or gone"

# --- v0.2: file log on the log volume (master spec 7.5) ------------------------
LOGDIR=/var/log/postgresql
mnt=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/var/log/postgresql"}}{{.Type}} {{.Name}}{{end}}{{end}}' "$C")
[ "$mnt" = "volume ${STACK}_pglog" ] && pass "$LOGDIR is the volume pglog" || fail "$LOGDIR mount: $mnt"
w=$(pssh "psql -XAtc \"select current_setting('logging_collector') || ' ' || current_setting('log_directory') || ' ' || current_setting('log_timezone') || ' ' || current_setting('log_rotation_size') || ' ' || current_setting('log_rotation_age')\"" 2>&1 || true)
[ "$w" = "on $LOGDIR UTC 10MB 0" ] && pass "logging collector on, log_directory, log_timezone UTC, rotated by size ($w)" \
    || fail "logging settings: $w"
LOGFILE=$(gm sh -c "ls -1 $LOGDIR/postgresql-*.log | head -n 1")
first=$(gm head -n 1 "$LOGFILE" 2>&1)
if printf '%s' "$first" | grep -Eq '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} UTC \[[0-9]+\]: user=[^,]*,db=[^,]*,app=[^,]*,client=[^ ]* '; then
    pass "log file $LOGFILE written in UTC with the pgBadger prefix ($first)"
else
    fail "log file ${LOGFILE:-none}: first line [$first]"
fi
m=$(gm stat -c '%a %U:%G' "$LOGDIR" "$LOGFILE" | tr '\n' ' ')
[ "$m" = "2750 postgres:pgconf 640 postgres:pgconf " ] && pass "log directory and file modes ($m)" || fail "log modes: $m"
w=$(pssh "grep -c 'connection authorized: user=dba' $LOGFILE" 2>&1 || true)
case $w in ''|0|*[!0-9]*) fail "player reads the log file: $w" ;; *) pass "player reads the log file ($w dba connections logged)" ;; esac
denied "player cannot write the log file" "echo x >> $LOGFILE"
denied "player cannot create a file in the log directory" touch "$LOGDIR/x"
n=$(docker service logs --raw "$SERVICE" 2>&1 | grep -c 'connection authorized')
[ "$n" = 0 ] && pass "the server log has left the service logs (no connection line in them)" \
    || fail "service logs still carry $n connection lines"

# --- v0.2: pgBadger run by player, report in its home --------------------------
pssh "psql -XAtc 'select pg_sleep(0.2) as gm_stack_test_slow'" >/dev/null 2>&1
sleep 1
out=$(pssh "pgbadger -q -o ~/pgbadger.html $LOGDIR/postgresql-*.log" 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "pgbadger runs as player, no sudo (exit 0)" || fail "pgbadger: exit $rc: $out"
m=$(gm stat -c '%U %s' /home/player/pgbadger.html 2>&1)
case $m in "player "[1-9]*) pass "HTML report in player's home ($m bytes)" ;; *) fail "report: $m" ;; esac
check "the report holds the slow query (prefix parsed)" gm grep -q gm_stack_test_slow /home/player/pgbadger.html
check "the report is HTML" gm grep -qi '<html' /home/player/pgbadger.html

# --- v0.6: one pgCluu collection against PostgreSQL 19 (chunk 17a, G9.2) ---------
# pgCluu 5.0's notes stop at 18: one short pgcluu_collectd pass as player,
# then its report, with no error in either log. An engine without it (13:
# it collects from 17 only, v1.2 master spec 5.5): absent.
if [ -z "$PG_CLUU_PACKAGE" ]; then
w=$(pssh 'command -v pgcluu pgcluu_collectd; dpkg-query -W -f "\${Status}" pgcluu 2>/dev/null; echo end' 2>&1)
[ "$w" = end ] && pass "pgCluu absent on engine $ENGINE (no pgcluu, pgcluu_collectd or package)" || fail "pgCluu on engine $ENGINE: $w"
else
w=$(pssh 'rm -rf ~/pgcluu-st ~/pgcluu-rp; mkdir ~/pgcluu-st ~/pgcluu-rp
pgcluu_collectd -h 127.0.0.1 -U dba -d postgres --disable-sar --disable-pidstat -i 2 -E 6 -f ~/pgcluu-st/collectd.pid ~/pgcluu-st > ~/pgcluu-st.log 2>&1; a=$?
pgcluu --disable-sar -o ~/pgcluu-rp ~/pgcluu-st > ~/pgcluu-rp.log 2>&1; b=$?
e=$(cat ~/pgcluu-st.log ~/pgcluu-rp.log | grep -ciE "error|fatal|syntax")
echo "$a $b $e $(ls ~/pgcluu-st | grep -c "\.csv$") $(test -s ~/pgcluu-rp/index.html && echo report)"' 2>&1)
case $w in "0 0 0 "[1-9]*" report") pass "pgcluu_collectd and pgcluu run against PostgreSQL 19 with no error (rc, rc, errors, csv files: $w)" ;;
    *) fail "pgCluu against 19: $w: $(pssh 'cat ~/pgcluu-st.log ~/pgcluu-rp.log' 2>&1 | head -c 2000)" ;; esac
pssh 'rm -rf ~/pgcluu-st ~/pgcluu-rp ~/pgcluu-st.log ~/pgcluu-rp.log' >/dev/null 2>&1
fi
w=$(docker exec -u postgres "$C" psql -XAtc "select boot_val || ' ' || setting from pg_settings where name = 'password_encryption'" 2>&1)
case $w in "$PW_DEFAULT "*) pass "the engine's password_encryption default is $PW_DEFAULT (boot value, setting: $w)" ;;
    *) fail "password_encryption's default: $w (brick.yaml: $PW_DEFAULT)" ;; esac

# --- v0.2: pg_stat_statements ----------------------------------------------------
w=$(pssh "psql -XAtc 'show shared_preload_libraries'" 2>&1 || true)
[ "$w" = pg_stat_statements ] && pass "pg_stat_statements preloaded by the seed" || fail "shared_preload_libraries: $w"
w=$(pssh "psql -XAtc \"select count(*) > 0 from pg_stat_statements where query like '%gm_stack_test_slow%'\"" 2>&1 || true)
[ "$w" = t ] && pass "pg_stat_statements queryable, holds the slow query" || fail "pg_stat_statements: $w"

# --- v0.2: the monitoring role and its secret ----------------------------------
mon_psql() { docker exec -e PGPASSWORD="$1" "$CLIENT" psql -h db -U monitoring -d postgres -XAtc "$2"; }
w=$(mon_psql "$MON_PASSWORD" "select pg_has_role(current_user, 'pg_monitor', 'member') || ' ' || (select rolsuper from pg_roles where rolname = current_user)" 2>&1 || true)
[ "$w" = "true false" ] && pass "monitoring logs in over TCP with the secret's password, holds pg_monitor, not superuser" \
    || fail "monitoring role: $w"
w=$(mon_psql "$MON_PASSWORD" "select count(*) > 0 from pg_stat_statements" 2>&1 || true)
[ "$w" = t ] && pass "monitoring reads pg_stat_statements" || fail "monitoring on pg_stat_statements: $w"
check "monitoring refused with another password" sh -c "! docker exec -e PGPASSWORD=wrong $CLIENT psql -h db -U monitoring -d postgres -XAtc 'select 1'"
m=$(gm stat -c '%a %u:%g' /opt/gm/secrets/monitoring_password)
[ "$m" = "440 0:102" ] && pass "monitoring_password mounted root:postgres 0440" || fail "secret mode: $m"
check "postgres reads the monitoring_password secret" docker exec -u postgres "$C" test -r /opt/gm/secrets/monitoring_password
check "player cannot read the monitoring_password secret file" sh -c "! docker exec $CLIENT ssh $SSH_OPTS player@db cat /opt/gm/secrets/monitoring_password"

# --- v0.3: the GM's reserve and the check role (chunk 4a) ------------------------
gm_psql() { docker exec -i "$C" /usr/local/lib/gm/check-psql "$@"; }
pg_q() { docker exec -u postgres "$C" psql -XAtc "$1"; }
app_psql() { docker exec -e PGPASSWORD="$APP_PASSWORD" "$CLIENT" psql -h db -U app -d postgres -XAtc "$1"; }
# The GM's reserve by engine (v1.2 master spec 5.5; docs/gm.md, "Engines"):
# from 16, reserved_connections 2 on the command line for gm_check's
# pg_use_reserved_connections, five ordinary slots; below, the superuser
# slots check-psql connects into as postgres (role gm_check), the players'
# superuser_reserved_connections (the default 3: the seed sets none) never
# below 2, seven ordinary slots.
if [ "$ENGINE" -ge 16 ]; then
    RESERVE_SETTING=reserved_connections
    ORDINARY=5
    GMC_EXPECT=pg_monitor,pg_read_all_data,pg_use_reserved_connections
    GMC_ROLES="select string_agg(g.rolname, ',' order by g.rolname) from pg_auth_members m join pg_roles g on g.oid = m.roleid join pg_roles r on r.oid = m.member where r.rolname = 'gm_check' and m.inherit_option"
    w=$(pg_q "select setting || ' ' || source from pg_settings where name = 'reserved_connections'" 2>&1)
    [ "$w" = "2 command line" ] && pass "reserved_connections 2, set on the server's command line ($w)" \
        || fail "reserved_connections: $w"
else
    RESERVE_SETTING=superuser_reserved_connections
    ORDINARY=7
    GMC_EXPECT=pg_monitor
    [ "$ENGINE" -ge 14 ] && GMC_EXPECT=pg_monitor,pg_read_all_data
    GMC_ROLES="select string_agg(g.rolname, ',' order by g.rolname) from pg_auth_members m join pg_roles g on g.oid = m.roleid join pg_roles r on r.oid = m.member where r.rolname = 'gm_check' and r.rolinherit"
    w=$(pg_q "select setting || ' ' || source from pg_settings where name = 'superuser_reserved_connections'" 2>&1)
    [ "$w" = "3 default" ] && pass "engine $ENGINE: superuser_reserved_connections 3, the default, above the GM's floor of 2 ($w)" \
        || fail "superuser_reserved_connections: $w"
    w=$(pg_q "select count(*) from pg_settings where name = 'reserved_connections'" 2>&1)
    [ "$w" = 0 ] && pass "engine $ENGINE has no reserved_connections: the run script passes none" || fail "reserved_connections on $ENGINE: $w"
fi
w=$(pg_q "select current_setting('max_connections') || ' ' || current_setting('superuser_reserved_connections')" 2>&1)
[ "$w" = "10 3" ] && pass "max_connections 10 (the envelope's minimum), superuser_reserved_connections 3: $ORDINARY ordinary slots" \
    || fail "connection settings: $w"
m=$(gm stat -c '%a %U:%G' /usr/local/lib/gm/check-psql /opt/gm/secrets/gm_check_password | tr '\n' ' ')
[ "$m" = "700 root:root 400 root:root " ] && pass "check-psql and gm_check_password root only ($m)" \
    || fail "check-psql and secret modes: $m"
denied "player cannot run check-psql" /usr/local/lib/gm/check-psql -d postgres -c "'select 1'"
denied "player cannot read the gm_check_password secret file" cat /opt/gm/secrets/gm_check_password
check "postgres cannot run check-psql" sh -c "! docker exec -u postgres $C /usr/local/lib/gm/check-psql -d postgres -c 'select 1'"
w=$(pg_q "select rolcanlogin || ' ' || rolsuper || ' ' || rolcreatedb || ' ' || rolcreaterole || ' ' || rolreplication || ' ' || rolbypassrls from pg_roles where rolname = 'gm_check'" 2>&1)
[ "$w" = "true false false false false false" ] && pass "gm_check: LOGIN, not superuser, no CREATEDB, CREATEROLE, REPLICATION, BYPASSRLS" \
    || fail "gm_check attributes: $w"
w=$(pg_q "$GMC_ROLES" 2>&1)
[ "$w" = "$GMC_EXPECT" ] && pass "gm_check inherits $GMC_EXPECT" \
    || fail "gm_check memberships: $w (expected $GMC_EXPECT)"
w=$(gm_psql -d postgres -Atq -v ON_ERROR_STOP=1 <<'SQL' 2>&1
select current_user || ' ' || has_table_privilege('pg_catalog.pg_hba_file_rules', 'select')
       || ' ' || has_function_privilege('pg_catalog.pg_hba_file_rules()', 'execute');
SQL
)
[ "$w" = "gm_check true true" ] && pass "check-psql connects as gm_check; SELECT on pg_hba_file_rules, EXECUTE on its function" \
    || fail "check-psql as gm_check: $w"
gm_psql -d postgres -Atq -v ON_ERROR_STOP=1 >/dev/null 2>&1 <<'SQL'
select no_such_column;
SQL
rc=$?
[ "$rc" -eq 3 ] && pass "check-psql passes psql's status through (script error under ON_ERROR_STOP: 3)" \
    || fail "check-psql status on a script error: $rc"
w=$(gm sh -c 'ls /run/gm | grep -c "^check-psql" || true')
[ "$w" = 0 ] && pass "check-psql leaves no password file in /run/gm" || fail "password files left: $w"

# gm_check's read rights (pg_read_all_data from 14; below, check-psql's
# grants): a table nobody granted it, in a database of its own.
pssh "psql -Xq -v ON_ERROR_STOP=1 -c 'create database readtest' -d postgres && psql -Xq -v ON_ERROR_STOP=1 -d readtest -c 'create schema hidden; create table hidden.t (i int); insert into hidden.t values (7); create sequence hidden.s; revoke all on schema hidden from public'" >/dev/null 2>&1 \
    || fail "dba creates readtest's hidden.t"
w=$(gm_psql -d readtest -XAtc "select current_user || ' ' || (select i from hidden.t) || ' ' || (select last_value from hidden.s)" 2>&1)
[ "$w" = "gm_check 7 1" ] && pass "gm_check reads a table and a sequence nobody granted it, in another database ($w)" \
    || fail "gm_check's read rights: $w"
w=$(docker exec -u postgres "$C" psql -d readtest -XAtc "select count(*) from pg_class c, aclexplode(c.relacl) a where c.relname in ('t', 's') and a.grantee = 'gm_check'::regrole and a.privilege_type = 'SELECT'" 2>&1)
if [ "$ENGINE" -ge 14 ]; then
    [ "$w" = 0 ] && pass "engine $ENGINE: through pg_read_all_data, no grant ($w)" || fail "grants to gm_check on $ENGINE: $w"
else
    [ "$w" = 2 ] && pass "engine $ENGINE: through check-psql's grants, SELECT on both ($w)" || fail "grants to gm_check on $ENGINE: $w"
    n=$(gm sh -c 'grep -lE "GRANT (USAGE|SELECT).*gm_check" /var/log/postgresql/*.log | wc -l' 2>&1)
    [ "$n" = 0 ] && pass "check-psql's grants leave no statement in the file log" || fail "grants in the log: $n file(s)"
fi
pssh "psql -Xq -d postgres -c 'drop database readtest'" >/dev/null 2>&1

info "taking every ordinary slot with the role app"
pssh "psql -Xqc \"create role app login password '$APP_PASSWORD'\"" >/dev/null 2>&1 || fail "create role app"
docker exec -d -e PGPASSWORD="$APP_PASSWORD" -e N="$ORDINARY" "$CLIENT" sh -c \
    'i=0; while [ "$i" -lt "$N" ]; do psql -h db -U app -d postgres -Xqc "select pg_sleep(120)" >/dev/null 2>&1 & i=$((i + 1)); done; wait'
n=0; i=0
while [ "$i" -lt 30 ]; do
    n=$(pg_q "select count(*) from pg_stat_activity where usename = 'app'" 2>/dev/null)
    [ "$n" = "$ORDINARY" ] && break
    sleep 1; i=$((i + 1))
done
[ "$n" = "$ORDINARY" ] && pass "$ORDINARY sessions of app hold the $ORDINARY ordinary slots" || fail "app sessions: $n"
w=$(app_psql 'select 1' 2>&1)
case $ENGINE:$w in
    *:*'reserved for roles with privileges of the "pg_use_reserved_connections" role'*)
        pass "one more app connection is refused: the rest is reserved" ;;
    13:*'reserved for non-replication superuser connections'*)
        pass "one more app connection is refused: the rest is the superusers', the GM's reserve" ;;
    *) fail "one more app connection: $w" ;;
esac
w=$(gm_psql -d postgres -Atq -v ON_ERROR_STOP=1 <<'SQL' 2>&1
select count(*) from pg_hba_file_rules
 where type = 'local' and 'gm_check' = any(user_name) and auth_method = 'scram-sha-256' and error is null;
SQL
)
[ "$w" = 1 ] && pass "with every ordinary slot taken, gm_check connects through check-psql and reads pg_hba_file_rules (its line found)" \
    || fail "gm_check with the slots taken: $w"
docker exec -d "$C" /usr/local/lib/gm/check-psql -d postgres -Xqc 'select pg_sleep(60)'
docker exec -d "$C" /usr/local/lib/gm/check-psql -d postgres -Xqc 'select pg_sleep(60)'
# The GM's sessions: gm_check's from 16; below, postgres's with
# application_name gm_check (check-psql's role=gm_check).
GM_SESSIONS="usename = 'gm_check'"
[ "$ENGINE" -ge 16 ] || GM_SESSIONS="usename = 'postgres' and application_name = 'gm_check'"
n=0; i=0
while [ "$i" -lt 20 ]; do
    n=$(pg_q "select count(*) from pg_stat_activity where $GM_SESSIONS" 2>/dev/null)
    [ "$n" = 2 ] && break
    sleep 1; i=$((i + 1))
done
[ "$n" = 2 ] && pass "two GM check sessions at once in the reserve, the ordinary slots taken" || fail "GM check sessions held: $n"
w=$(gm_psql -d postgres -XAtc 'select 1' 2>&1)
case $ENGINE:$w in
    13:1) pass "a third GM check session fits: below 16 the reserve is the three superuser slots" ;;
    13:*) fail "third GM check session: $w" ;;
    *'reserved for roles with the SUPERUSER attribute'*) pass "a third gm_check session is refused: the reserve is two" ;;
    *) fail "third gm_check session: $w" ;;
esac
w=$(pssh "psql -XAtc 'select current_user'" 2>&1 || true)
[ "$w" = dba ] && pass "dba (superuser) still connects, in the superuser slots" || fail "dba with the reserve taken: $w"
pg_q "select count(pg_terminate_backend(pid)) from pg_stat_activity where usename = 'app' or ($GM_SESSIONS)" >/dev/null 2>&1
sleep 2
w=$(gm sh -c 'ls /run/gm | grep -c "^check-psql" || true')
[ "$w" = 0 ] && pass "check-psql removed its password files when its sessions were ended" || fail "password files left: $w"

# --- v0.3: the PgBouncer lookup role (chunk 4a) ----------------------------------
lookup_psql() { docker exec -e PGPASSWORD="$1" "$CLIENT" psql -h db -U pgbouncer_lookup -d postgres -XAtc "$2"; }
w=$(pg_q "select rolcanlogin || ' ' || rolsuper || ' ' || rolinherit || ' ' || (select count(*) from pg_auth_members where member = r.oid) from pg_roles r where rolname = 'pgbouncer_lookup'" 2>&1)
[ "$w" = "true false false 0" ] && pass "pgbouncer_lookup: LOGIN, not superuser, no membership" || fail "pgbouncer_lookup: $w"
w=$(pg_q "select p.prosecdef || ' ' || pg_get_userbyid(p.proowner) || ' ' || array_to_string(p.proconfig, ';') || ' ' || has_function_privilege('monitoring', p.oid, 'execute') || ' ' || has_function_privilege('pgbouncer_lookup', p.oid, 'execute') || ' ' || has_schema_privilege('monitoring', 'gm_pgbouncer', 'usage') from pg_proc p where p.oid = 'gm_pgbouncer.lookup(text)'::regprocedure" 2>&1)
[ "$w" = "true postgres search_path=pg_catalog, pg_temp false true false" ] \
    && pass "gm_pgbouncer.lookup: SECURITY DEFINER, owned by postgres, fixed search_path, EXECUTE for pgbouncer_lookup only" \
    || fail "lookup function: $w"
w=$(lookup_psql "$LOOKUP_PASSWORD" "select usename || ' ' || left(passwd, 14) from gm_pgbouncer.lookup('dba')" 2>&1)
[ "$w" = 'dba SCRAM-SHA-256$' ] && pass "pgbouncer_lookup logs in with its secret; lookup returns the superuser dba's SCRAM verifier" \
    || fail "lookup of dba: $w"
w=$(lookup_psql "$LOOKUP_PASSWORD" "select usename from gm_pgbouncer.lookup('app')" 2>&1)
[ "$w" = app ] && pass "lookup returns an ordinary login role (app)" || fail "lookup of app: $w"
pg_q "alter role app valid until '2000-01-01'" >/dev/null 2>&1
w=$(lookup_psql "$LOOKUP_PASSWORD" "select count(*) from gm_pgbouncer.lookup('app')" 2>&1)
[ "$w" = 0 ] && pass "lookup leaves out a role whose password has expired" || fail "lookup of an expired role: $w"
pg_q "alter role app valid until 'infinity'" >/dev/null 2>&1
w=$(lookup_psql "$LOOKUP_PASSWORD" "select count(*) from gm_pgbouncer.lookup('no_such_role')" 2>&1)
[ "$w" = 0 ] && pass "lookup of an unknown role returns no row" || fail "lookup of an unknown role: $w"
w=$(lookup_psql "$LOOKUP_PASSWORD" "select count(*) from pg_authid" 2>&1)
case $w in *"permission denied"*) pass "pgbouncer_lookup cannot read pg_authid itself" ;; *) fail "pgbouncer_lookup on pg_authid: $w" ;; esac
w=$(mon_psql "$MON_PASSWORD" "select * from gm_pgbouncer.lookup('dba')" 2>&1)
case $w in *"permission denied"*) pass "another role (monitoring) cannot call the lookup" ;; *) fail "monitoring calling lookup: $w" ;; esac
denied "player cannot read the pgbouncer_lookup_password secret file" cat /opt/gm/secrets/pgbouncer_lookup_password
# Read back after the restart path below: ALTER SYSTEM cannot lower the reserve.
pssh "psql -Xqc 'alter system set $RESERVE_SETTING = 0'" >/dev/null 2>&1 || fail "alter system $RESERVE_SETTING"

# --- reload path: out-of-envelope sighup knob ------------------------------------
pssh "echo 'work_mem = 128MB   # stack test' >> /etc/postgresql/postgresql.conf" \
    && pass "player edits /etc/postgresql/postgresql.conf" || fail "player cannot edit postgresql.conf"
out=$(pssh sudo -n gm-reload-db 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "gm-reload-db (exit 0)" || fail "gm-reload-db: exit $rc: $out"
w=$(pssh "psql -XAtc 'show work_mem'" 2>&1 || true)
[ "$w" = 128MB ] && pass "reload applied work_mem = 128MB" || fail "work_mem after reload: $w"
out=$(pssh sudo -n gm-validate 2>&1); rc=$?
if [ "$rc" -eq 1 ] && printf '%s' "$out" | grep -q '^RED work_mem: in effect 128MB; pending 128MB'; then
    pass "gm-validate red on an out-of-envelope value (exit 1: $out)"
else
    fail "gm-validate out of envelope: exit $rc: $out"
fi

# --- restart path: postmaster knob, pending then in effect ----------------------
pssh "sed -i -e 's/^work_mem = 128MB.*/work_mem = 8MB   # stack test edit/' -e 's/^max_connections = .*/max_connections = 300/' /etc/postgresql/postgresql.conf" \
    || fail "sed -i as player"
CONF=/etc/postgresql/postgresql.conf
HBA=/etc/postgresql/pg_hba.conf
owner() { gm stat -c '%U:%G %a' "$@" | tr '\n' ' '; }
m=$(owner "$CONF")
[ "$m" = "player:pgconf 664 " ] && pass "sed -i by player leaves postgresql.conf owned by player ($m)" || fail "after sed -i: $m"
pssh sudo -n gm-reload-db >/dev/null 2>&1 || true
m=$(owner "$CONF")
[ "$m" = "postgres:pgconf 664 " ] && pass "gm-reload-db gives postgresql.conf its seeded owner and mode back ($m)" \
    || fail "owner after gm-reload-db: $m"
# A symlink in place of a seeded file: root's chown and chmod never follow it.
s0=$(gm stat -c '%a %U:%G' /run/gm/sudo.log)
pssh "cp $HBA ~/hba.keep && ln -sf /run/gm/sudo.log $HBA" || fail "player replaces pg_hba.conf with a symlink"
pssh sudo -n gm-reload-db >/dev/null 2>&1 || true
s1=$(gm stat -c '%a %U:%G' /run/gm/sudo.log)
[ "$s1" = "$s0" ] && [ "$(gm stat -c %F "$HBA")" = "symbolic link" ] \
    && pass "gm-reload-db does not follow a symlinked seeded file (its target stays $s1)" \
    || fail "symlinked seeded file: target $s0 -> $s1"
pssh "rm -f $HBA && cp ~/hba.keep $HBA && rm -f ~/hba.keep" || fail "player puts pg_hba.conf back"
pssh sudo -n gm-reload-db >/dev/null 2>&1 || true
m=$(owner "$HBA")
[ "$m" = "postgres:pgconf 664 " ] && pass "a seeded file a player recreated gets its seeded owner back ($m)" \
    || fail "pg_hba.conf owner after recreation and reload: $m"
out=$(pssh sudo -n gm-validate 2>&1); rc=$?
if [ "$rc" -eq 1 ] && printf '%s' "$out" | grep -q '^RED max_connections: pending 300 (/etc/postgresql/postgresql.conf:' \
   && ! printf '%s' "$out" | grep -q 'in effect'; then
    pass "validator flags a pending value before restart ($out)"
else
    fail "pending check: exit $rc: $out"
fi
s6pid=$(gm /command/s6-svstat -o pid /run/service/postgres)
out=$(pssh sudo -n gm-restart-db 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "gm-restart-db (exit 0: $out)" || fail "gm-restart-db: exit $rc: $out"
[ "$(gm /command/s6-svstat -o pid /run/service/postgres)" != "$s6pid" ] && [ "$(db_container)" = "$C" ] \
    && pass "postgres restarted under s6, same container" || fail "restart did not go through s6 in place"
w=$(pssh "psql -XAtc 'show max_connections'" 2>&1 || true)
[ "$w" = 300 ] && pass "edit kept and applied across gm-restart-db (max_connections 300)" || fail "max_connections after restart: $w"
out=$(pssh sudo -n gm-validate 2>&1); rc=$?
if [ "$rc" -eq 1 ] && printf '%s' "$out" | grep -q '^RED max_connections: in effect 300; pending 300'; then
    pass "validator red on the in-effect value (exit 1)"
else
    fail "in-effect check: exit $rc: $out"
fi
w=$(pg_q "select setting || ' ' || source from pg_settings where name = '$RESERVE_SETTING'" 2>&1)
[ "$w" = "2 command line" ] && pass "after a restart, ALTER SYSTEM $RESERVE_SETTING = 0 has not lowered the reserve below 2 ($w)" \
    || fail "$RESERVE_SETTING after ALTER SYSTEM and a restart: $w"
pssh "psql -Xqc 'alter system reset $RESERVE_SETTING'" >/dev/null 2>&1

# --- gm-restart-db refuses a configuration that does not load ---------------------
pssh "echo 'shared_buffers = banana' >> /etc/postgresql/postgresql.conf"
out=$(pssh sudo -n gm-restart-db 2>&1); rc=$?
if [ "$rc" -eq 1 ] && printf '%s' "$out" | grep -q 'NOT restarted' && gm pg_isready -q -h /run/postgresql; then
    pass "gm-restart-db refuses a broken postgresql.conf, server left running"
else
    fail "broken config restart: exit $rc: $out"
fi
# No room left beside the reserves: 5 from 16 (3 + 2); below, 3 (the
# superuser slots are the GM's reserve).
if [ "$ENGINE" -ge 16 ]; then
    small=5; refusal='max_connections (5) must be more than superuser_reserved_connections (3) plus'
else
    small=3; refusal="max_connections (3) must be more than superuser_reserved_connections (3, the GM's reserve at least 2)"
fi
pssh "sed -i -e '/^shared_buffers = banana/d' -e 's/^max_connections = .*/max_connections = $small/' /etc/postgresql/postgresql.conf"
out=$(pssh sudo -n gm-restart-db 2>&1); rc=$?
if [ "$rc" -eq 1 ] && printf '%s' "$out" | grep -qF "$refusal" \
   && gm pg_isready -q -h /run/postgresql; then
    pass "gm-restart-db refuses max_connections $small (no room left beside the reserves), server left running"
else
    fail "max_connections $small restart: exit $rc: $out"
fi
pssh "sed -i -e 's/^max_connections = .*/max_connections = 50/' /etc/postgresql/postgresql.conf"
m=$(owner "$CONF")
[ "$m" = "player:pgconf 664 " ] || fail "precondition, postgresql.conf owned by player before gm-restart-db: $m"
pssh sudo -n gm-restart-db >/dev/null 2>&1 || fail "restart back to the in-envelope configuration"
m=$(owner "$CONF")
[ "$m" = "postgres:pgconf 664 " ] && pass "gm-restart-db gives postgresql.conf its seeded owner and mode back ($m)" \
    || fail "owner after gm-restart-db: $m"
out=$(pssh sudo -n gm-validate 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "validator green again after fixing (exit 0)" || fail "after fix: exit $rc: $out"

# --- GM line removed: red --------------------------------------------------------
pssh "sed -i 's/^local   all       postgres              peer/# removed by test/' /etc/postgresql/pg_hba.conf"
pssh sudo -n gm-reload-db >/dev/null 2>&1 || true
out=$(gm_pg /opt/gm/validator/validate.sh 2>&1); rc=$?
if [ "$rc" -eq 1 ] && printf '%s' "$out" | grep -q "^RED pg_hba: the GM's line"; then
    pass "validator flags the missing GM pg_hba line"
else
    fail "missing GM line: exit $rc: $out"
fi
pssh "sed -i 's/^# removed by test/local   all       postgres              peer/' /etc/postgresql/pg_hba.conf"
pssh sudo -n gm-reload-db >/dev/null 2>&1 || true

# --- persistence across a new container ---------------------------------------------
pssh "psql -Xqc 'create table stack_test(i int); insert into stack_test values (42)'" || fail "create table"
# dba breaks the GM's roles; a new container's start puts them back.
pssh "psql -Xqc \"alter role gm_check nologin password 'x'; revoke pg_monitor from gm_check; alter role pgbouncer_lookup password 'y'\"" >/dev/null 2>&1 \
    || fail "dba alters the GM's roles"
w=$(gm_psql -d postgres -XAtc 'select 1' 2>&1)
case $w in *'password authentication failed for user "gm_check"'*|*"not permitted to log in"*) w=locked-out ;; esac
v=$(pg_q "$GMC_ROLES" 2>&1)
if [ "$ENGINE" -ge 16 ]; then
    [ "$w" = locked-out ] && [ "$v" = "pg_read_all_data,pg_use_reserved_connections" ] \
        && pass "dba locked gm_check out (NOLOGIN, another password) and took pg_monitor away" || fail "dba's changes to gm_check: [$w] [$v]"
else
    # Below 16 the local checks log in as postgres (role gm_check): neither
    # gm_check's LOGIN nor its password is needed by them.
    [ "$w" = 1 ] && [ "$v" = "$(printf '%s' "$GMC_EXPECT" | sed 's/^pg_monitor,\{0,1\}//')" ] \
        && pass "dba made gm_check NOLOGIN and took pg_monitor away; the local checks still run (role gm_check)" || fail "dba's changes to gm_check: [$w] [$v]"
fi
pssh "echo 'audit notes' > ~/report.md" && pass "player's home is writable (~/report.md)" || fail "home not writable"
pssh "sed -i 's/^port = 5432$/port = 5432/' $CONF" || fail "sed -i before the new container"
m=$(owner "$CONF")
[ "$m" = "player:pgconf 664 " ] || fail "precondition, postgresql.conf owned by player before the new container: $m"
info "forcing a new container (docker service update --force)"
docker service update --force --detach "$SERVICE" >/dev/null 2>&1
if C2=$(wait_healthy "$C"); then
    pass "new container healthy ($C2)"
    C=$C2
else
    fail "new container did not become healthy"
fi
w=$(pssh "grep -c '^work_mem = 8MB   # stack test edit' /etc/postgresql/postgresql.conf" 2>&1 || true)
[ "$w" = 1 ] && pass "/etc/postgresql edits kept in a new container (not re-seeded)" || fail "edits after new container: $w"
m=$(owner "$CONF" /etc/postgresql)
[ "$m" = "postgres:pgconf 664 postgres:pgconf 2775 " ] && pass "a new container's start gives the seeded files their owner and mode back ($m)" \
    || fail "owner after a new container: $m"
[ "$(gm cat "$MARKER")" = "$marker0" ] && pass "seed marker kept in a new container (volume gmstate)" || fail "marker after new container"
w=$(pssh "psql -XAtc 'select i from stack_test'" 2>&1 || true)
[ "$w" = 42 ] && pass "data kept in a new container" || fail "data after new container: $w"
w=$(pssh cat report.md 2>&1 || true)
[ "$w" = "audit notes" ] && pass "player's home kept in a new container" || fail "home after new container: $w"
out=$(pssh sudo -n gm-validate 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "validator green in the new container" || fail "validator in new container: exit $rc: $out"
check "log file kept in a new container (volume pglog)" gm test -s "$LOGFILE"
w=$(mon_psql "$MON_PASSWORD" "select 1" 2>&1 || true)
[ "$w" = 1 ] && pass "monitoring role kept in a new container" || fail "monitoring after new container: $w"
check "the new container's start updated the GM's roles" sh -c "docker logs $C 2>&1 | grep -q 'GM roles up to date: gm_check pgbouncer_lookup'"
w=$(gm_psql -d postgres -XAtc 'select current_user' 2>&1)
[ "$w" = gm_check ] && pass "gm_check logs in again in the new container (LOGIN and password restored)" || fail "gm_check after new container: $w"
w=$(pg_q "$GMC_ROLES" 2>&1)
[ "$w" = "$GMC_EXPECT" ] && pass "gm_check's memberships restored in the new container" \
    || fail "gm_check memberships after new container: $w"
w=$(lookup_psql "$LOOKUP_PASSWORD" "select usename from gm_pgbouncer.lookup('dba')" 2>&1)
[ "$w" = dba ] && pass "pgbouncer_lookup's password restored in the new container" || fail "lookup after new container: $w"

# --- v0.3: the hand-over snapshot of pgdata (chunk 4b) ------------------------------
m=$(gm stat -c '%a %U:%G' /usr/local/sbin/gm-snapshot-db)
[ "$m" = "700 root:root" ] && pass "gm-snapshot-db root only ($m)" || fail "gm-snapshot-db mode: $m"
denied "player cannot run gm-snapshot-db" /usr/local/sbin/gm-snapshot-db
denied "player cannot sudo gm-snapshot-db" sudo -n /usr/local/sbin/gm-snapshot-db
pssh "psql -Xqc 'create table snap_test(i int); insert into snap_test values (7)'" || fail "create snap_test"
docker exec "$C" /usr/local/sbin/gm-snapshot-db > "$tmp/pgdata.tar" 2> "$tmp/snapshot.err"; rc=$?
[ "$rc" -eq 0 ] && pass "gm-snapshot-db exit 0, $(wc -c < "$tmp/pgdata.tar") bytes on standard output" \
    || fail "gm-snapshot-db: exit $rc: $(cat "$tmp/snapshot.err")"
grep -q 'temporary replication slot gm_snapshot reserving WAL from ' "$tmp/snapshot.err" \
    && pass "the snapshot reserved WAL with a temporary slot ($(grep -o 'from .*' "$tmp/snapshot.err"))" \
    || fail "no slot line: $(cat "$tmp/snapshot.err")"
list=$(tar -tf "$tmp/pgdata.tar" 2>&1)
SNAP=                               # the cluster's directory in the tar: its root, or on
[ -z "$PAIR" ] || SNAP="./$ENGINE/data/"   # the pair image ./<engine>/data/ (W3 §14.5)
if printf '%s\n' "$list" | grep -qx "${SNAP}PG_VERSION" && printf '%s\n' "$list" | grep -qx "${SNAP}backup_label" \
   && printf '%s\n' "$list" | grep -Eq "^${SNAP}pg_wal/[0-9A-F]{24}\$" && ! printf '%s\n' "$list" | grep -q '^\.\./\|^/'; then
    pass "the tar is rooted at the ${PAIR:+volume, the }data directory${PAIR:+ ${SNAP}} and holds backup_label and its WAL ($(printf '%s\n' "$list" | grep -Ec "^${SNAP}pg_wal/[0-9A-F]{24}\$") segment(s))"
else
    fail "tar contents: $(printf '%s\n' "$list" | head -n 5)"
fi
if [ -n "$PAIR" ]; then
    w=$(printf '%s\n' "$list" | grep -v -e '^\./$' -e "^\./$ENGINE/" -e "^\./$PAIR/data/\$" -e "^\./$PAIR/\$" | head -n 3)
    v=$(tar -tvf "$tmp/pgdata.tar" --numeric-owner 2>&1 | awk -v p="./$PAIR/data/" '$NF == p { print $1, $2 }')
    [ -z "$w" ] && [ "$v" = "drwx------ 100/102" ] \
        && pass "the pair's tar holds nothing but ./$ENGINE/ and ./$PAIR/data/, empty, postgres 0700 ($v)" \
        || fail "the pair's tar: other entries [$w], ./$PAIR/data/ [$v]"
    w=$(gm sh -c 'ls -A /var/lib/postgresql | grep -c "^\.gm-snapshot" || true')
    [ "$w" = 0 ] && pass "gm-snapshot-db leaves no scratch directory on the volume" || fail "scratch directories left: $w"
fi
w=$(pg_q "select count(*) from pg_replication_slots" 2>&1)
[ "$w" = 0 ] && pass "no replication slot left after the snapshot" || fail "slots after the snapshot: $w"
out=$(docker exec "$C" sh -c '{ /usr/local/sbin/gm-snapshot-db; echo "status=$?" >&2; } | head -c 65536 >/dev/null' 2>&1)
st=$(printf '%s\n' "$out" | grep -o '^status=[0-9]*$')
case $st in
    status=0|'') fail "a snapshot cut short did not fail: $out" ;;
    *) pass "a snapshot whose reader stops early fails ($st: $(printf '%s\n' "$out" | grep 'gm-snapshot-db: pg_basebackup' | head -n 1))" ;;
esac
i=0
while [ "$i" -lt 10 ] && [ "$(pg_q "select count(*) from pg_replication_slots" 2>/dev/null)" != 0 ]; do sleep 1; i=$((i + 1)); done
w=$(pg_q "select count(*) from pg_replication_slots" 2>&1)
[ "$w" = 0 ] && pass "the slot is dropped after a failed snapshot too" || fail "slots after a failed snapshot: $w"
w=$(gm sh -c 'ls /run/gm | grep -c "^snapshot-db" || true')
[ "$w" = 0 ] && pass "gm-snapshot-db leaves nothing in /run/gm" || fail "work directories left: $w"
# SIGKILL of the helper mid-backup (its reader stalled, so the backup is in
# flight): the holding session sees its FIFO close and the slot goes.
docker exec -d "$C" sh -c '/usr/local/sbin/gm-snapshot-db 2>/dev/null | { sleep 15; cat >/dev/null; }'
n=0; i=0
while [ "$i" -lt 20 ]; do
    n=$(pg_q "select count(*) from pg_replication_slots where slot_name = 'gm_snapshot' and temporary" 2>/dev/null)
    [ "$n" = 1 ] && break
    sleep 1; i=$((i + 1))
done
[ "$n" = 1 ] && pass "the temporary slot gm_snapshot exists while a backup runs" || fail "slot during a backup: $n"
gm pkill -KILL -f '^/bin/sh /usr/local/sbin/gm-snapshot-db' || fail "kill -9 of gm-snapshot-db"
i=0
while [ "$i" -lt 10 ] && [ "$(pg_q "select count(*) from pg_replication_slots" 2>/dev/null)" != 0 ]; do sleep 1; i=$((i + 1)); done
w=$(pg_q "select count(*) from pg_replication_slots" 2>&1)
[ "$w" = 0 ] && pass "the slot is dropped when gm-snapshot-db is killed with SIGKILL (in ${i}s)" || fail "slots after a SIGKILL: $w"
i=0
while [ "$i" -lt 40 ] && gm pgrep -f pg_basebackup >/dev/null 2>&1; do sleep 1; i=$((i + 1)); done
gm sh -c 'rm -rf /run/gm/snapshot-db.* /var/lib/postgresql/.gm-snapshot.*'    # a SIGKILL leaves its work directory

info "restoring the snapshot into a fresh container (stack $RSTACK)"
for v in pgconf home gmstate pglog cronspool; do
    case $v in
        pgconf) path=/etc/postgresql ;; home) path=/home/player ;;
        gmstate) path=/var/lib/gm-state ;; pglog) path=/var/log/postgresql ;;
        cronspool) path=/var/spool/cron/crontabs ;;
    esac
    docker exec "$C" tar --create --file=- --numeric-owner --directory="$path" . > "$tmp/$v.tar"; rc=$?
    [ "$rc" -le 1 ] || fail "copy of $v: exit $rc"
done
for v in pgdata pgconf home gmstate pglog cronspool; do
    docker volume create --label "$LABEL" "${RSTACK}_$v" >/dev/null
    docker run --rm -i --network none -v "${RSTACK}_$v:/v" --entrypoint tar "$IMAGE" \
        --extract --file=- --numeric-owner --same-permissions --directory=/v < "$tmp/$v.tar" \
        || fail "extract $v into ${RSTACK}_$v"
done
DB2_REPLICAS=0 V05_REPLICAS=0 V11_REPLICAS=0 docker stack deploy --resolve-image never -c "$HERE/stack.test.yml" "$RSTACK" >/dev/null 2>&1
if R=$(wait_healthy "" "$RSERVICE"); then
    pass "a fresh container on the restored volumes is healthy ($R)"
    rq() { docker exec -u postgres "$R" psql -XAtc "$1"; }
    w=$(rq "select i from snap_test" 2>&1)
    [ "$w" = 7 ] && pass "the restored cluster holds the data written before the snapshot" || fail "restored data: $w"
    w=$(rq "select count(*) from pg_replication_slots" 2>&1)
    [ "$w" = 0 ] && pass "the restored cluster has no replication slot" || fail "restored slots: $w"
    check "the restored cluster finished its recovery (no backup_label left)" docker exec "$R" test ! -e $PGDATA_PATH/backup_label
    w=$(docker exec -i "$R" /usr/local/lib/gm/check-psql -d postgres -XAtc 'select current_user' 2>&1)
    [ "$w" = gm_check ] && pass "gm_check connects through check-psql in the restored cluster" || fail "gm_check restored: $w"
    w=$(docker exec "$R" grep -c '^work_mem = 8MB   # stack test edit' /etc/postgresql/postgresql.conf 2>&1)
    [ "$w" = 1 ] && pass "the restored configuration is the copied one, not re-seeded" || fail "restored configuration: $w"
    if [ -n "$PAIR" ]; then
        w=$(rq "select current_setting('server_version_num')::int / 10000" 2>&1)
        v=$(docker exec "$R" sh -c "stat -c '%a %U:%G' /var/lib/postgresql /var/lib/postgresql/$ENGINE/data /var/lib/postgresql/$PAIR/data | tr '\n' ' '; ls -A /var/lib/postgresql/$PAIR/data | wc -l" 2>&1)
        [ "$w" = "$ENGINE" ] && [ "$v" = "755 postgres:postgres 700 postgres:postgres 700 postgres:postgres 0" ] \
            && pass "the pair's snapshot restores to the engine's cluster: PostgreSQL $w, $PAIR/data empty ($v)" \
            || fail "the pair's restore: [$w] [$v]"
    fi
else
    fail "a fresh container on the restored volumes did not become healthy"
    docker service logs --tail 40 "$RSERVICE" 2>&1 || true
fi
docker stack rm "$RSTACK" >/dev/null 2>&1

# --- v0.4: the cron daemon on a node seeding no crontab (chunk 4a) --------------------
SPOOL=/var/spool/cron/crontabs
w=$(gm /command/s6-svstat -o up,wantedup /run/service/cron 2>&1)
[ "$w" = "false false" ] && pass "db, seeding no crontab: the service cron is down and not wanted up ($w)" \
    || fail "service cron on db: $w"
check "db: no cron process" sh -c "! docker exec $C pgrep -x cron"
n=$(docker logs "$C" 2>&1 | grep -c 'cron: this node seeds no crontab; the cron daemon does not run')
[ "$n" = 1 ] && pass "db: the service said once why it does not run (not restarted)" || fail "db: cron's line $n times"
mnt=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/var/spool/cron/crontabs"}}{{.Type}} {{.Name}}{{end}}{{end}}' "$C")
[ "$mnt" = "volume ${STACK}_cronspool" ] && pass "$SPOOL is the volume cronspool" || fail "$SPOOL mount: $mnt"
m=$(gm stat -c '%a %U:%G' "$SPOOL" "$LOGDIR/cron" | tr '\n' ' ')
[ "$m" = "1730 root:crontab 2750 postgres:pgconf " ] && pass "db: the spool and the cron log directory as set at start ($m)" \
    || fail "db: spool and cron log modes: $m"
check "db: no crontab installed" gm test ! -e "$SPOOL/postgres"
check "db: no password file (no crontab role)" gm test ! -e /run/gm-cron
w=$(pssh sudo -n gm-crontab -l 2>&1); rc=$?
[ "$rc" -eq 1 ] && [ "$w" = "no crontab for postgres" ] && pass "db: gm-crontab -l lists nothing (exit 1: $w)" \
    || fail "db: gm-crontab -l: exit $rc: $w"
pssh "printf '* * * * * true\\n' > ~/x.cron" || fail "db: player writes ~/x.cron"
w=$(pssh sudo -n gm-crontab x.cron 2>&1); rc=$?
case $rc:$w in
    1:*"runs no cron daemon"*) pass "db: gm-crontab refuses to install a crontab nothing would run (exit 1)" ;;
    *) fail "db: gm-crontab <file>: exit $rc: $w" ;;
esac
check "db: still no crontab" gm test ! -e "$SPOOL/postgres"
w=$(gm_pg psql -XAtc "select count(*) from pg_stat_activity where backend_type = 'pg_cron launcher'" 2>&1)
[ "$w" = 0 ] && pass "db: no pg_cron launcher (the seed does not preload it)" || fail "db: pg_cron launcher: $w"

# --- v0.4: the node with jobs, db2 (chunk 4a) --------------------------------------------
pssh2() { docker exec -i "$CLIENT" timeout 120 ssh $SSH_OPTS player@db2 "$@"; }
j() { docker exec -i "$J" "$@"; }
jsql() { docker exec -u postgres "$J" psql -XAtc "$1"; }
denied2() {  # denied2 <description> <remote command>: pass if player's command fails on db2
    d=$1; shift
    if pssh2 "$@" >/dev/null 2>&1; then fail "$d"; else pass "$d"; fi
}
# wait_rows <seconds> <query>: wait for the query (as postgres on db2) to count more than 0
wait_rows() {
    i=0
    while [ "$i" -lt "$1" ]; do
        n=$(jsql "$2" 2>/dev/null)
        case $n in ''|0|*[!0-9]*) ;; *) echo "$n"; return 0 ;; esac
        sleep 3; i=$((i + 3))
    done
    echo "${n:-none}"
    return 1
}
w=$(j /command/s6-svstat -o up,wantedup /run/service/cron 2>&1)
[ "$w" = "true true" ] && pass "db2, seeding a crontab: the service cron is up ($w)" || fail "service cron on db2: $w"
# -o, the daemon: each minute's job runs in a forked child also named cron
cpid=$(j pgrep -o -x cron 2>&1)
w=$(j ps -o user=,args= -p "$cpid" 2>&1 | tr -s ' ')
[ "$w" = "root /usr/sbin/cron -f" ] && pass "db2: the daemon runs as root, in the foreground ($w)" || fail "db2: cron process: [$cpid] $w"
w=$(j /command/s6-rc-db -l /run/s6-rc dependencies cron 2>&1 | sort | tr '\n' ' ')
case " $w" in *" postgres "*) pass "db2: the service cron depends on postgres: started after it, stopped before it ($w)" ;;
    *) fail "db2: cron's dependencies: $w" ;; esac
mnt=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/var/spool/cron/crontabs"}}{{.Type}} {{.Name}}{{end}}{{end}}' "$J")
[ "$mnt" = "volume ${STACK}_cronspool2" ] && pass "db2: $SPOOL is its volume cronspool" || fail "db2: $SPOOL mount: $mnt"
m=$(j stat -c '%a %U:%G' "$SPOOL" "$SPOOL/postgres" /run/gm-cron /run/gm-cron/pgpass "$LOGDIR/cron" | tr '\n' ' ')
[ "$m" = "1730 root:crontab 600 postgres:crontab 700 postgres:postgres 600 postgres:postgres 2750 postgres:pgconf " ] \
    && pass "db2: spool, crontab, password file and cron log directory owners and modes ($m)" || fail "db2: modes: $m"
check "db2: the crontab is the seed's, below crontab's header" j sh -c "tail -n +4 $SPOOL/postgres | cmp -s - /opt/gm/seed/crontab"
check "db2: the start-up logged the seeding" sh -c "docker logs $J 2>&1 | grep -q \"seeded postgres's crontab $SPOOL/postgres from /opt/gm/seed/crontab\""
exp="*:*:*:cron_app:$(printf '%s' "$ROLE_PASSWORD" | sed 's/[\\:]/\\&/g')"
[ "$(j cat /run/gm-cron/pgpass)" = "$exp" ] && pass "db2: the password file holds one line for cron_app, : and \\ escaped" \
    || fail "db2: password file content"
check "db2: postgres reads the password file" docker exec -u postgres "$J" test -r /run/gm-cron/pgpass
denied2 "db2: player cannot read the password file" cat /run/gm-cron/pgpass
denied2 "db2: player cannot read the role's secret" cat /opt/gm/secrets/role_cron_app_password
denied2 "db2: player cannot read the crontab in the spool" cat "$SPOOL/postgres"
denied2 "db2: player cannot write the spool" touch "$SPOOL/x"

info "waiting for the seeded crontab entry's run (every minute)"
n=$(wait_rows 100 "select count(*) from cron_daemon_runs where job = 'seeded' and who = 'cron_app'")
[ $? -eq 0 ] && pass "db2: the seeded entry ran, connecting as the customer role cron_app through PGPASSFILE ($n runs)" \
    || fail "db2: no run of the seeded entry as cron_app ($n)"
CRONLOG=$LOGDIR/cron/stack-test.log
m=$(j stat -c '%a %U:%G' "$CRONLOG" 2>&1)
[ "$m" = "644 postgres:pgconf" ] && pass "db2: the entry appends to its log $CRONLOG, 0644, group pgconf ($m)" || fail "db2: job log: $m"
w=$(pssh2 "grep -c '^INSERT 0 1' $CRONLOG" 2>&1)
case $w in ''|0|*[!0-9]*) fail "db2: player reads the job's log: $w" ;; *) pass "db2: player reads the job's log ($w INSERT lines)" ;; esac
denied2 "db2: player cannot write the job's log" "echo x >> $CRONLOG"
denied2 "db2: player cannot create a file in the cron log directory" touch "$LOGDIR/cron/x"

w=$(jsql 'show shared_preload_libraries' 2>&1)
[ "$w" = "pg_stat_statements,pg_cron" ] && pass "db2: pg_cron preloaded by the seed ($w)" || fail "db2: shared_preload_libraries: $w"
w=$(jsql "select extversion from pg_extension where extname = 'pg_cron'" 2>&1)
[ "$w" = 1.6 ] && pass "db2: the extension pg_cron $w in cron.database_name (postgres)" || fail "db2: pg_cron extension: $w"
w=$(jsql "select count(*) from pg_stat_activity where backend_type = 'pg_cron launcher'" 2>&1)
[ "$w" = 1 ] && pass "db2: one pg_cron launcher" || fail "db2: pg_cron launcher: $w"
n=$(wait_rows 60 "select count(*) from cron.job_run_details d join cron.job j using (jobid) where j.jobname = 'stack-test' and j.username = 'cron_app' and d.username = 'cron_app' and d.status = 'succeeded'")
[ $? -eq 0 ] && pass "db2: the pg_cron job scheduled with username => 'cron_app' fills cron.job_run_details ($n succeeded runs)" \
    || fail "db2: pg_cron job runs: $n"
w=$(jsql "select count(*) || ' ' || count(*) filter (where who <> 'cron_app') from pg_cron_runs" 2>&1)
case $w in "0 "*|*" "[1-9]*|'') fail "db2: pg_cron job's rows: $w" ;; *) pass "db2: the pg_cron job runs as cron_app (rows, none by another role: $w)" ;; esac

# gm-crontab on the node with jobs.
w=$(pssh2 sudo -n gm-crontab -l 2>&1); rc=$?
[ "$rc" -eq 0 ] && [ "$w" = "$(cat "$HERE/fixtures/crontab")" ] && pass "db2: sudo gm-crontab -l lists the seeded crontab" \
    || fail "db2: gm-crontab -l: exit $rc: $w"
for a in "" "-l extra" "-e" "-r" "-u player -l" "-"; do
    out=$(pssh2 sudo -n gm-crontab $a 2>&1); rc=$?
    case $rc:$out in 2:*"usage: sudo gm-crontab -l | sudo gm-crontab <file>"*) pass "db2: gm-crontab refuses [$a] (exit 2)" ;;
        *) fail "db2: gm-crontab [$a]: exit $rc: $out" ;; esac
done
out=$(pssh2 sudo -n gm-crontab /opt/gm/secrets/dba_password 2>&1); rc=$?
case $rc:$out in
    1:*"cannot read /opt/gm/secrets/dba_password as player"*)
        if printf '%s' "$out" | grep -qF "$DBA_PASSWORD"; then fail "db2: gm-crontab showed a root-only file"
        else pass "db2: gm-crontab reads its file as player: a root-only file is refused, nothing of it shown (exit 1)"; fi ;;
    *) fail "db2: gm-crontab on a root-only file: exit $rc: $out" ;;
esac
pssh2 "printf 'not a crontab line\\n' > ~/bad.cron" || fail "db2: player writes ~/bad.cron"
out=$(pssh2 sudo -n gm-crontab bad.cron 2>&1); rc=$?
case $rc:$out in 1:*"crontab refused bad.cron; the crontab is unchanged"*) pass "db2: gm-crontab refuses a file crontab rejects (exit 1)" ;;
    *) fail "db2: gm-crontab on a bad file: exit $rc: $out" ;; esac
check "db2: the crontab is still the seed's after the refusals" j sh -c "tail -n +4 $SPOOL/postgres | cmp -s - /opt/gm/seed/crontab"
cat > "$tmp/new.cron" <<'CRON'
# replaced by the stack test, through sudo gm-crontab
PGPASSFILE=/run/gm-cron/pgpass
* * * * * psql -X -w -h /run/postgresql -U cron_app -d postgres -c "insert into cron_daemon_runs (job) values ('replaced')" >> /var/log/postgresql/cron/replaced.log 2>&1
CRON
docker exec -i -u player "$J" sh -c 'cat > /home/player/new.cron' < "$tmp/new.cron" || fail "db2: player writes ~/new.cron"
out=$(pssh2 sudo -n gm-crontab new.cron 2>&1); rc=$?
[ "$rc" -eq 0 ] && pass "db2: sudo gm-crontab new.cron installs a replacement (exit 0: $out)" || fail "db2: gm-crontab new.cron: exit $rc: $out"
w=$(pssh2 sudo -n gm-crontab -l 2>&1)
[ "$w" = "$(cat "$tmp/new.cron")" ] && pass "db2: gm-crontab -l lists the replacement" || fail "db2: crontab after the replacement: $w"
m=$(j stat -c '%a %U:%G' "$SPOOL/postgres")
[ "$m" = "600 postgres:crontab" ] && pass "db2: the replacement is postgres's, 0600, in the spool ($m)" || fail "db2: replacement's mode: $m"
check "sudo logs gm-crontab to /run/gm/sudo.log" docker exec "$J" grep -q 'COMMAND=/usr/local/sbin/gm-crontab new.cron' /run/gm/sudo.log
w=$(j sh -c 'ls /run/gm | grep -c "^gm-crontab" || true')
[ "$w" = 0 ] && pass "gm-crontab leaves no work file in /run/gm" || fail "gm-crontab work files left: $w"
info "waiting for the replacement's run"
n=$(wait_rows 100 "select count(*) from cron_daemon_runs where job = 'replaced' and who = 'cron_app'")
[ $? -eq 0 ] && pass "db2: cron runs the replacement within the minute or so, as cron_app ($n runs)" || fail "db2: replacement not run ($n)"

# Shutdown order: s6-rc stops cron before postgres, as the container's stop does.
j /command/s6-rc -d change postgres >/dev/null 2>&1 || fail "db2: s6-rc -d change postgres"
c_dn=$(j /command/s6-svstat -o up,updownsince /run/service/cron 2>&1)
p_dn=$(j /command/s6-svstat -o up,updownsince /run/service/postgres 2>&1)
case $c_dn:$p_dn in
    false\ *:false\ *)
        if [ "$(printf '%s\n%s\n' "${c_dn#* }" "${p_dn#* }" | sort | head -n 1)" = "${c_dn#* }" ]; then
            pass "db2: bringing postgres down stops cron first ($c_dn, then postgres $p_dn)"
        else
            fail "db2: postgres went down before cron ($c_dn, $p_dn)"
        fi ;;
    *) fail "db2: down states: cron $c_dn, postgres $p_dn" ;;
esac
j /command/s6-rc -u change user >/dev/null 2>&1 || fail "db2: s6-rc -u change user"
i=0
while [ "$i" -lt 30 ] && ! j pg_isready -q -h /run/postgresql; do sleep 1; i=$((i + 1)); done
w=$(j /command/s6-svstat -o up /run/service/cron)$(j /command/s6-svstat -o up /run/service/postgres)
[ "$w" = truetrue ] && pass "db2: both back up" || fail "db2: after s6-rc -u: $w"

# The first container's start-up log, read before the forced update removes the
# container: `docker service logs` only shows the tasks' containers still there.
DB2_FIRST_LOG=$(docker service logs "$SERVICE2" 2>&1 || true)
info "forcing a new container for db2"
docker service update --force --detach "$SERVICE2" >/dev/null 2>&1
if J2=$(wait_healthy "$J" "$SERVICE2"); then
    pass "db2: new container healthy ($J2)"
    J=$J2
else
    fail "db2: new container did not become healthy"
fi
tnew=$(jsql "select pg_postmaster_start_time()")
w=$(pssh2 sudo -n gm-crontab -l 2>&1)
[ "$w" = "$(cat "$tmp/new.cron")" ] && pass "db2: the player's replacement survives a new container (not re-seeded)" \
    || fail "db2: crontab after a new container: $w"
m=$(j stat -c '%a %U:%G' "$SPOOL" "$SPOOL/postgres" /run/gm-cron/pgpass | tr '\n' ' ')
[ "$m" = "1730 root:crontab 600 postgres:crontab 600 postgres:postgres " ] \
    && pass "db2: spool, crontab and a rewritten password file in the new container ($m)" || fail "db2: modes after a new container: $m"
w=$(j /command/s6-svstat -o up /run/service/cron 2>&1)
[ "$w" = true ] && pass "db2: cron up in the new container" || fail "db2: cron in the new container: $w"
n=$(wait_rows 100 "select count(*) from cron_daemon_runs where job = 'replaced' and at > '$tnew'")
[ $? -eq 0 ] && pass "db2: the replacement runs in the new container ($n runs since)" || fail "db2: no run in the new container ($n)"
: | docker exec -i -u player "$J" sh -c 'cat > /home/player/empty.cron'
out=$(pssh2 sudo -n gm-crontab empty.cron 2>&1); rc=$?
[ "$rc" -eq 0 ] || fail "db2: gm-crontab empty.cron: exit $rc: $out"
j /command/s6-svc -r /run/service/cron
sleep 3
w=$(j /command/s6-svstat -o up,wantedup /run/service/cron 2>&1)
[ "$w" = "true true" ] && j pgrep -x cron >/dev/null \
    && pass "db2: an empty player crontab leaves the daemon running, across a restart of the service ($w)" \
    || fail "db2: cron with an empty crontab: $w"

# --- v0.4: the out-of-memory victim (chunk 4b) -------------------------------------------
for node in db db2; do
    if [ "$node" = db ]; then n_c=$C; else n_c=$J; fi
    w=$(docker exec -u postgres "$n_c" psql -XAtc "select trim(pg_read_file('/proc/self/oom_score_adj'))" 2>&1)
    [ "$w" = 300 ] && pass "$node: a backend runs at oom_score_adj +300 (read from the backend itself)" || fail "$node: backend's oom_score_adj: $w"
    ppid=$(docker exec "$n_c" head -n 1 $PGDATA_PATH/postmaster.pid 2>&1)
    # /proc/<pid>/environ is its owner's: read as postgres (root has no CAP_SYS_PTRACE)
    w=$(docker exec -u postgres "$n_c" sh -c "tr '\\0' '\\n' < /proc/$ppid/environ | grep '^PG_OOM_ADJUST_' | sort | tr '\\n' ' '" 2>&1)
    [ "$w" = "PG_OOM_ADJUST_FILE=/proc/self/oom_score_adj PG_OOM_ADJUST_VALUE=300 " ] \
        && pass "$node: the run script gives the postmaster PG_OOM_ADJUST_FILE and PG_OOM_ADJUST_VALUE=300" \
        || fail "$node: the postmaster's environment: $w"
    # A short-lived child can exit between pgrep and the read: a child gone
    # before its read is skipped; none read at all still fails (empty list).
    w=$(docker exec "$n_c" sh -c "for p in \$(pgrep -P $ppid); do cat /proc/\$p/oom_score_adj 2>/dev/null; done | sort -u | tr '\\n' ' '" 2>&1)
    [ "$w" = "300 " ] && pass "$node: every child of the postmaster at +300 (backends and background processes)" \
        || fail "$node: the postmaster's children: $w"
    # Same race (an sshd session or a cron job's fork): a process gone before
    # its read is skipped; the postmaster, s6 and sshd must still be listed.
    w=$(docker exec "$n_c" sh -c "adj() { v=\$(cat /proc/\$2/oom_score_adj 2>/dev/null) && printf '%s=%s ' \$1 \"\$v\"; }
        adj postmaster $ppid
        for p in \$(pgrep -x 's6-svscan|s6-supervise'); do adj s6 \$p; done
        for p in \$(pgrep -x sshd); do adj sshd \$p; done
        for p in \$(pgrep -x cron); do adj cron \$p; done" 2>&1)
    case " $w" in
        *=[!0]*|*=0[0-9]*) fail "$node: a process outside PostgreSQL's children not at 0: $w" ;;
        *" postmaster=0 "*" s6=0 "*" sshd=0 "*) pass "$node: the postmaster, s6, sshd and cron (where it runs) at 0 ($w)" ;;
        *) fail "$node: oom_score_adj outside PostgreSQL's children: $w" ;;
    esac
done
case $(j sh -c 'for p in $(pgrep -x cron); do cat /proc/$p/oom_score_adj 2>/dev/null; done | sort -u') in
    0) pass "db2: the cron daemon at 0" ;; *) fail "db2: cron's oom_score_adj" ;;
esac

# --- v0.4: check-psql reaching another database node (chunk 4b) ---------------------------
OTHER="select current_user || ' ' || (inet_client_addr() is not null) || ' ' || coalesce(current_setting('cron.database_name', true), '-')"
w=$(gm_psql --node db2 -d postgres -XAtc "$OTHER" 2>&1)
[ "$w" = "gm_check true postgres" ] && pass "check-psql --node db2 from db: gm_check over the game network, on db2's instance ($w)" \
    || fail "check-psql --node db2: $w"
w=$(docker exec -i "$J" /usr/local/lib/gm/check-psql --node db -d postgres -XAtc "$OTHER" 2>&1)
[ "$w" = "gm_check true -" ] && pass "check-psql --node db from db2: gm_check on db's instance ($w)" || fail "check-psql --node db: $w"
w=$(gm_psql --node db2 -d postgres -Atq -v ON_ERROR_STOP=1 <<'SQL' 2>&1
select count(*) from pg_hba_file_rules where type = 'host' and 'gm_check' = any(user_name) and address = 'samenet';
SQL
)
[ "$w" = 1 ] && pass "check-psql --node db2 reads db2's pg_hba_file_rules (its samenet line for gm_check)" || fail "db2's gm_check line: $w"
w=$(docker exec -e PGPASSWORD="$DBA_PASSWORD" "$CLIENT" psql -h db2 -U dba -d postgres -XAtc 'select 1' 2>&1)
case $w in *"no pg_hba.conf entry"*) pass "db2 admits only gm_check from the network: dba refused there" ;; *) fail "dba over TCP on db2: $w" ;; esac
gm_psql --node db2 -d postgres -Atq -v ON_ERROR_STOP=1 >/dev/null 2>&1 <<'SQL'
select no_such_column;
SQL
rc=$?
[ "$rc" -eq 3 ] && pass "check-psql --node passes psql's status through (3)" || fail "check-psql --node status on a script error: $rc"
for a in "--node" "--node Db2" "--node db2;x" "--node -h"; do
    out=$(gm_psql $a -d postgres -XAtc 'select 1' 2>&1); rc=$?
    case $rc:$out in 2:check-psql:*) pass "check-psql refuses [$a] (exit 2: $out)" ;; *) fail "check-psql [$a]: exit $rc: $out" ;; esac
done
t0=$(date +%s)
out=$(gm_psql --node no-such-node -d postgres -XAtc 'select 1' 2>&1); rc=$?
t1=$(date +%s)
[ "$rc" -eq 2 ] && [ $((t1 - t0)) -le 15 ] && pass "check-psql --node on an unknown node: exit 2 within $((t1 - t0)) s" \
    || fail "check-psql --node no-such-node: exit $rc after $((t1 - t0)) s: $out"
w=$(gm sh -c 'ls /run/gm | grep -c "^check-psql" || true')
[ "$w" = 0 ] && pass "check-psql --node leaves no password file in /run/gm" || fail "password files left: $w"

# --- v0.5: the image's G5 conditions (chunk 3a) -------------------------------------------
w=$(gm sh -c "dpkg-query -W -f '\${Version}' postgresql-$ENGINE-pgaudit; echo \" \$(test -f /usr/lib/postgresql/$ENGINE/lib/pgaudit.so && echo so)\"" 2>&1)
[ "$w" = "$PG_AUDIT_PACKAGE so" ] && pass "pgaudit pinned exactly, its library in place ($w)" || fail "pgaudit package: $w"
# plpgsql_check (v1.4 chunk 2; master spec 7.1, 7.2, 5.2, D902): in engine 19's
# image at its pin, in no other (13, the pair); inert until created by dba, then
# reporting a planted error; the option plpgsql changing nothing at start; the
# seeds' defaults of 7.2 as upstream's.
if [ -n "$PLPGSQL_CHECK_PACKAGE" ]; then
w=$(gm sh -c "dpkg-query -W -f '\${Version}' postgresql-$ENGINE-plpgsql-check; echo \" \$(test -f /usr/lib/postgresql/$ENGINE/lib/plpgsql_check.so && echo so)\"" 2>&1)
[ "$w" = "$PLPGSQL_CHECK_PACKAGE so" ] && pass "plpgsql_check pinned exactly, its library in place ($w)" || fail "plpgsql_check package: $w"
dba_sql() { docker exec -e PGPASSWORD="$DBA_PASSWORD" "$CLIENT" psql -h db -U dba -d postgres -X -q -At -v ON_ERROR_STOP=1 -c "$1"; }
w=$(dba_sql "select count(*) from pg_extension where extname = 'plpgsql_check'" 2>&1)
[ "$w" = 0 ] && pass "plpgsql_check inert: created in no database at start" || fail "plpgsql_check at start: $w"
w=$(dba_sql "select count(*) from pg_available_extensions where name = 'plpgsql_check'" 2>&1)
[ "$w" = 1 ] && pass "plpgsql_check available to CREATE EXTENSION" || fail "plpgsql_check available: $w"
w=$(dba_sql "create extension plpgsql_check; select extname from pg_extension where extname = 'plpgsql_check'" 2>&1)
[ "$w" = plpgsql_check ] && pass "dba creates plpgsql_check" || fail "CREATE EXTENSION plpgsql_check as dba: $w"
dba_sql "create function gm_pc_bad() returns int language plpgsql as \$\$ begin return (select no_such_column from pg_class limit 1); end \$\$; create function gm_pc_good() returns int language plpgsql as \$\$ begin return 1; end \$\$" >/dev/null 2>&1
w=$(dba_sql "select count(*) from plpgsql_check_function('gm_pc_bad()') as r where r::text like '%no_such_column%'" 2>&1)
[ "$w" -ge 1 ] 2>/dev/null && pass "plpgsql_check_function reports the planted error (a missing column)" || fail "plpgsql_check_function on the planted error: $w"
w=$(dba_sql "select count(*) from plpgsql_check_function('gm_pc_good()')" 2>&1)
[ "$w" = 0 ] && pass "plpgsql_check_function reports nothing on a clean function" || fail "plpgsql_check_function on a clean function: $w"
dba_sql "drop function gm_pc_bad(); drop function gm_pc_good(); drop extension plpgsql_check" >/dev/null 2>&1
w=$(dba_sql "select count(*) from pg_extension where extname = 'plpgsql_check'" 2>&1)
[ "$w" = 0 ] && pass "the test's plpgsql_check and functions removed again" || fail "plpgsql_check left behind: $w"
else
w=$(gm sh -c "dpkg-query -W -f '\${Status}' postgresql-$ENGINE-plpgsql-check 2>/dev/null; ls /usr/lib/postgresql/*/lib/plpgsql_check.so /usr/share/postgresql/*/extension/plpgsql_check* 2>/dev/null; echo end" 2>&1)
[ "$w" = end ] && pass "plpgsql_check absent from the engine $ENGINE image${PAIR:+ and its $PAIR pair} (no package, library or extension file)" \
    || fail "plpgsql_check on engine $ENGINE: $w"
fi
# the seeds' defaults, master spec 7.2, on a fresh node
# (plpgsql.variable_conflict exists in a session once PL/pgSQL has loaded: a DO first)
w=$(docker exec -e PGPASSWORD="$DBA_PASSWORD" "$CLIENT" psql -h db -U dba -d postgres -X -q -At -F ' ' -c 'do $$ begin null; end $$' -c "select name, setting from pg_settings where name in ('track_functions', 'pg_stat_statements.track', 'plpgsql.variable_conflict', 'check_function_bodies') order by name" 2>&1 | tr '\n' ';')
[ "$w" = "check_function_bodies on;pg_stat_statements.track top;plpgsql.variable_conflict error;track_functions none;" ] \
    && pass "master spec 7.2's defaults on a fresh node ($w)" || fail "7.2 defaults: $w"
w=$(docker exec -e PGPASSWORD="$DBA_PASSWORD" "$CLIENT" psql -h db -U dba -d postgres -X -q -At -c "select current_setting('shared_preload_libraries') ~ 'auto_explain' or exists (select 1 from pg_settings where name like 'auto_explain.%')" 2>&1)
[ "$w" = f ] && pass "auto_explain not loaded (7.2)" || fail "auto_explain loaded: $w"
w=$(docker exec "$C" sh -c 'echo "$GM_OPTIONS"; pgrep -c -x postgres | grep -qv "^0$" && echo up' 2>&1 | tr '\n' ' ')
[ "$w" = "monitoring plpgsql up " ] && pass "db chooses the option plpgsql beside monitoring and starts (nothing done at start)" || fail "db with option plpgsql: $w"
w=$(gm sh -c 'dpkg --compare-versions "$(dpkg-query -W -f "\${Version}" libssl3t64)" ge 3.5.7-1~deb13u3 && dpkg-query -W -f "\${Version}" libssl3t64' 2>&1)
[ -n "$w" ] && pass "libssl3t64 at or above the floor 3.5.7-1~deb13u3 ($w)" || fail "libssl3t64 floor"
check "ssl-cert's snakeoil key and certificate deleted" gm sh -c 'test ! -e /etc/ssl/private/ssl-cert-snakeoil.key && test ! -e /etc/ssl/certs/ssl-cert-snakeoil.pem'

# --- v0.5: TLS turned on by rec's seed (chunk 3a) --------------------------------------------
rec() { docker exec -i "$REC" "$@"; }
rec_pg() { docker exec -i -u postgres "$REC" psql -X -q -At -v ON_ERROR_STOP=1 -d postgres "$@"; }
rec_tls() {  # rec_tls <password> <user> <sql>: over TLS, the game's certificate verified
    docker exec -e PGPASSWORD="$1" "$CLIENT" psql "host=rec user=$2 dbname=postgres sslmode=verify-full sslrootcert=/k/tls.crt" -XAtc "$3"
}
w=$(rec_tls "$DBA_PASSWORD" dba "select ssl || ' ' || version from pg_stat_ssl where pid = pg_backend_pid()" 2>&1)
case $w in "true TLSv1."*) pass "rec serves TLS, verify-full against the game's certificate for host rec ($w)" ;; *) fail "TLS to rec: $w" ;; esac
served=$(docker exec "$CLIENT" sh -c 'openssl s_client -starttls postgres -connect rec:5432 </dev/null 2>/dev/null | openssl x509 -noout -fingerprint -sha256' 2>&1)
made=$(openssl x509 -in "$tmp/tls.crt" -noout -fingerprint -sha256 2>&1)
[ -n "$made" ] && [ "$served" = "$made" ] && pass "the certificate rec serves is the game's secret ($made)" || fail "served [$served], made [$made]"
w=$(docker exec -e PGPASSWORD="$DBA_PASSWORD" "$CLIENT" psql "host=rec user=dba dbname=postgres sslmode=disable" -XAtc 'select 1' 2>&1)
case $w in *"rejects connection"*|*"no encryption"*) pass "rec turns a plain connection away (hostssl only)" ;; *) fail "plain connection to rec: $w" ;; esac
w=$(rec stat -c '%a %u:%g' /opt/gm/secrets/tls.key /opt/gm/secrets/tls.crt | tr '\n' ' ')
[ "$w" = "440 0:102 444 0:0 " ] && pass "the key root:postgres 0440, the certificate root 0444" || fail "TLS secret modes: $w"
w=$(gm_pg psql -XAtc 'show ssl' 2>&1)
[ "$w" = off ] && pass "db: TLS available, off where the seed does not turn it on" || fail "db's ssl: $w"
w=$(docker exec -e PGPASSWORD="$DBA_PASSWORD" "$CLIENT" psql "host=db user=dba dbname=postgres sslmode=require" -XAtc 'select 1' 2>&1)
case $w in *"does not support SSL"*) pass "db refuses sslmode=require (server does not support SSL)" ;; *) fail "TLS to db: $w" ;; esac

# --- v0.5: pgaudit turned on by rec's seed (chunk 3a) ----------------------------------------
w=$(rec_pg -c 'show shared_preload_libraries' 2>&1)
[ "$w" = "pg_stat_statements,pgaudit" ] && pass "rec preloads pgaudit ($w)" || fail "rec's preload: $w"
w=$(rec_pg -c 'show pgaudit.log' 2>&1)
[ "$w" = "ddl, role, write" ] && pass "pgaudit's classes from the seed ($w)" || fail "pgaudit.log: $w"
rec_tls "$DBA_PASSWORD" dba "create table audit_probe (i int); insert into audit_probe values (1); create role audit_probe_role nologin; select 1" >/dev/null 2>&1 \
    || fail "audited statements as dba"
rec_log() { rec sh -c 'cat /var/log/postgresql/*.log'; }
sleep 1
for class in "DDL,CREATE TABLE" "WRITE,INSERT" "ROLE,CREATE ROLE"; do
    n=$(rec_log | grep -c "AUDIT: SESSION,[0-9]*,[0-9]*,$class,")
    [ "$n" -ge 1 ] && pass "pgaudit writes its class $class into the file log ($n line(s))" || fail "no AUDIT line for $class"
done
w=$(docker exec "$CLIENT" ssh $SSH_OPTS player@rec "grep -h 'AUDIT: SESSION' /var/log/postgresql/*.log | grep -c 'DDL,CREATE TABLE'" 2>&1)
[ "$w" -ge 1 ] 2>/dev/null && pass "player reads pgaudit's lines in the file log" || fail "player reading the audit lines: $w"

# --- v0.5: no password in the log pgaudit writes (G5) ----------------------------------------
# load-data's own session (inject.password_sql: statement logging and pgaudit
# off, a SCRAM verifier) setting a role's password from its secret.
mkdir -p "$tmp/secrets"
AUDIT_APP_PASSWORD="A:$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')"
printf '%s' "$AUDIT_APP_PASSWORD" > "$tmp/secrets/role_audit_app_password"
rec_pg -c 'create role audit_app login' >/dev/null 2>&1 || fail "create audit_app"
(cd "$REPO" && python3 -c 'import sys; from pathlib import Path; from tools.gm import inject
sys.stdout.write(inject.password_sql(Path(sys.argv[1]), [("audit_app", "role_audit_app_password")]))' "$tmp") \
    | docker exec -i -u postgres "$REC" psql -X -q -v ON_ERROR_STOP=1 -d postgres >/dev/null 2>"$tmp/audit-app.err" \
    && pass "load-data's password session runs on rec" || fail "load-data's password session: $(cat "$tmp/audit-app.err")"
w=$(rec_tls "$AUDIT_APP_PASSWORD" audit_app "select current_user" 2>&1)
[ "$w" = audit_app ] && pass "audit_app logs in with its secret's password" || fail "audit_app: $w"
# pgaudit 19.0, as 18.0, redacts a password in its own lines (<REDACTED>); PostgreSQL's
# statement logging does not, which is what the guard turns off: a canary
# shows both.
CANARY="canary-$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"
rec_pg -c "alter role audit_probe_role password '$CANARY'" >/dev/null 2>&1
sleep 1
n=$(rec_log | grep -c "$CANARY")
w=$(rec_log | grep -c 'AUDIT: SESSION,[0-9]*,[0-9]*,ROLE,ALTER ROLE,,,alter role audit_probe_role password <REDACTED>')
[ "$n" = 0 ] && [ "$w" -ge 1 ] && pass "pgaudit's role class logs a password's statement redacted (<REDACTED>)" \
    || fail "pgaudit and a password: canary in $n line(s), redacted lines $w"
CANARY2="canary-$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"
rec_pg -c "set log_statement = 'ddl'" -c "alter role audit_probe_role password '$CANARY2'" >/dev/null 2>&1
sleep 1
n=$(rec_log | grep -c "$CANARY2")
[ "$n" -ge 1 ] && pass "control: PostgreSQL's statement logging, which the guard turns off, logs a password in clear ($n line(s))" \
    || fail "control: the statement-logging canary is not in the log ($n)"
for v in DBA_PASSWORD MON_PASSWORD GMC_PASSWORD AUDIT_APP_PASSWORD; do
    eval "pw=\$$v"
    n=$(docker exec -e PW="$pw" "$REC" sh -c 'grep -rlF -e "$PW" /var/log/postgresql | wc -l' 2>&1)
    [ "$n" = 0 ] && pass "rec's log holds no $v" || fail "rec's log holds $v ($n file(s))"
done
n=$(rec_log | grep -c 'SCRAM-SHA-256\$')
[ "$n" = 0 ] && pass "rec's log holds no SCRAM verifier (load-data's session unaudited)" || fail "verifiers in the log: $n"

# --- v0.5: the option monitoring (chunk 3a) ------------------------------------------------
w=$(rec_tls "$MON_PASSWORD" monitoring "select pg_has_role(current_user, 'pg_monitor', 'member')" 2>&1)
[ "$w" = t ] && pass "rec (option on): monitoring logs in over TLS with its secret, holds pg_monitor" || fail "rec's monitoring: $w"
w=$(docker exec -u postgres "$J" psql -XAtc "select count(*) from pg_roles where rolname = 'monitoring'" 2>&1)
[ "$w" = 0 ] && pass "db2 (no option monitoring): no role monitoring" || fail "db2's monitoring role: $w"
check "db2 (no option monitoring): no monitoring_password mounted" docker exec "$J" test ! -e /opt/gm/secrets/monitoring_password
w=$(printf '%s\n' "$DB2_FIRST_LOG" | grep -c 'roles dba (option monitoring off)')
[ "$w" -ge 1 ] && pass "db2's start-up log: roles dba (option monitoring off)" || fail "db2's initdb line: $w"
w=$(docker run --rm --read-only --tmpfs /run --network none -e GM_OPTIONS="monitoring pgcluu" "$IMAGE" 2>&1); rc=$?
case $rc:$w in 1:*"GM_OPTIONS names pgcluu, not an option of this brick"*) pass "an unknown option fails the container (exit 1)" ;; *) fail "unknown option: exit $rc: $w" ;; esac

# --- v0.5: a no-access node, pdb (chunk 3a) -------------------------------------------------
p_() { docker exec "$PDB" "$@"; }
check "pdb: no player account (getent passwd)" sh -c "! docker exec $PDB getent passwd player"
check "pdb: no player group" sh -c "! docker exec $PDB getent group player"
w=$(p_ getent group pgconf 2>&1)
case $w in pgconf:x:*:) pass "pdb: pgconf has no member ($w)" ;; *) fail "pdb's pgconf: $w" ;; esac
check "pdb: no sudo rules for player (/etc/sudoers.d/gm-player absent)" sh -c "! docker exec $PDB test -e /etc/sudoers.d/gm-player"
w=$(p_ sudo -l -U player 2>&1)
case $w in *"unknown user"*) pass "pdb: sudo knows no player ($w)" ;; *) fail "pdb's sudo: $w" ;; esac
w=$(docker exec "$CLIENT" ssh $SSH_OPTS player@pdb true 2>&1); rc=$?
[ "$rc" -ne 0 ] && pass "pdb: SSH as player refused with the player's key (exit $rc)" || fail "pdb: SSH as player worked"
check "pdb: no ~/.pgpass written" sh -c "! docker exec $PDB test -e /home/player/.pgpass"
w=$(p_ sh -c '/command/s6-svstat -o up /run/service/sshd; /command/s6-svstat -o up /run/service/postgres' | tr '\n' ' ')
[ "$w" = "true true " ] && pass "pdb: sshd and PostgreSQL up" || fail "pdb's services: $w"
w=$(docker exec -u postgres "$PDB" psql -XAtc 'select current_user' 2>&1)
[ "$w" = postgres ] && pass "pdb: gmctl's exec as postgres works (the daemon resolves the name)" || fail "pdb: exec as postgres: $w"
w=$(docker exec -e PGPASSWORD="$DBA_PASSWORD" "$CLIENT" psql -h pdb -U dba -d postgres -XAtc 'select 1' 2>&1)
case $w in *"rejects connection"*) pass "pdb: dba from the network rejected by its own pg_hba.conf" ;; *) fail "dba over TCP on pdb: $w" ;; esac
w=$(docker service logs "$SERVICE4" 2>&1 | grep -c 'write policy no-access: no player account')
[ "$w" -ge 1 ] && pass "pdb's start-up log names its write policy" || fail "pdb's log line: $w"
check "db (fixable) keeps its player account" docker exec "$C" getent passwd player

if [ "$MANAGED" != yes ]; then
    info "engine $ENGINE has no managed mode (brick.yaml): mdb not deployed, its checks not run"
    check "the entrypoint refuses the managed mode on engine $ENGINE" sh -c \
        "docker run --rm --read-only --tmpfs /run --network none -e GM_PROVIDER_KIND=managed-db $IMAGE 2>&1 | grep -q 'the managed mode needs major 17 or later; this image is $ENGINE'"
else
# --- v1.1: the managed mode, mdb (chunk 3) ----------------------------------------------------
# mdb is written `fixable` and mounts the player's key and dba_password, as
# render mounts every postgres node's secrets today: the managed mode must
# ignore all three (master spec 7.2).
m_() { docker exec -i "$MDB" "$@"; }
m_pg() { docker exec -i -u postgres "$MDB" psql -X -q -At -v ON_ERROR_STOP=1 "$@"; }
# admin_sql <database> <sql>...: as the master user over the game network,
# from the client, each statement its own -c in one session; output and
# errors on stdout, psql's exit status.
admin_sql() {
    a_db=$1; shift
    a_n=$#
    for a_s in "$@"; do set -- "$@" -c "$a_s"; done
    shift "$a_n"
    docker exec -i -e PGPASSWORD="$ADMIN_PASSWORD" "$CLIENT" \
        psql -h mdb -U admin -d "$a_db" -X -q -At -v ON_ERROR_STOP=1 "$@" 2>&1
}
# refused <label> <pattern> <database> <sql>...: passes when admin's last
# statement fails with <pattern> in its message.
refused() {
    a_what=$1; a_pat=$2; shift 2
    a_out=$(admin_sql "$@"); a_rc=$?
    case $a_rc:$a_out in
        0:*) fail "$a_what: allowed to admin (${a_out:-no output})" ;;
        *"$a_pat"*) pass "$a_what: refused to admin ($(printf '%s\n' "$a_out" | grep -m 1 'ERROR' | sed 's/^.*ERROR: *//'))" ;;
        *) fail "$a_what: refused for another reason: $a_out" ;;
    esac
}
# allowed <label> <database> <sql>...: passes when every statement works.
allowed() {
    a_what=$1; shift
    a_out=$(admin_sql "$@"); a_rc=$?
    [ "$a_rc" = 0 ] && pass "$a_what: allowed to admin${a_out:+ ($(printf '%s' "$a_out" | tr '\n' ' '))}" \
        || fail "$a_what: $a_out"
}

# Accounts, SSH, sudo: none for the players.
check "mdb: no player account (getent passwd)" sh -c "! docker exec $MDB getent passwd player"
w=$(m_ getent group pgconf 2>&1)
case $w in pgconf:x:*:) pass "mdb: pgconf has no member ($w)" ;; *) fail "mdb's pgconf: $w" ;; esac
check "mdb: no sudo rules for player (/etc/sudoers.d/gm-player absent)" sh -c "! docker exec $MDB test -e /etc/sudoers.d/gm-player"
w=$(docker exec "$CLIENT" ssh $SSH_OPTS player@mdb true 2>&1); rc=$?
[ "$rc" -ne 0 ] && pass "mdb: SSH as player refused with the player's key (exit $rc)" || fail "mdb: SSH as player worked"
check "mdb: no ~/.pgpass written" sh -c "! docker exec $MDB test -e /home/player/.pgpass"
w=$(docker service logs "$SERVICE6" 2>&1 | grep -c 'managed mode (managed-db): no player account')
[ "$w" -ge 1 ] && pass "mdb's start-up log names the managed mode" || fail "mdb's log line: $w"
check "mdb: the managed mode's marker for the wrappers (/run/gm/managed-db)" docker exec "$MDB" test -e /run/gm/managed-db
check "db (not managed) has no such marker" sh -c "! docker exec $C test -e /run/gm/managed-db"

# The roles (master spec 7.3).
w=$(m_pg -d postgres -c "select count(*) from pg_roles where rolname = 'dba'" 2>&1)
[ "$w" = 0 ] && pass "mdb: no dba role (its secret mounted, unread)" || fail "mdb: dba roles: $w"
w=$(docker exec -e PGPASSWORD="$DBA_PASSWORD" "$CLIENT" psql -h mdb -U dba -d postgres -XAtc 'select 1' 2>&1)
case $w in *"password authentication failed"*) pass "mdb: dba cannot log in" ;; *) fail "dba on mdb: $w" ;; esac
w=$(m_pg -d postgres -c "select string_agg(rolname, ',' order by rolname) from pg_roles where rolsuper" 2>&1)
[ "$w" = postgres ] && pass "mdb: postgres is the only superuser" || fail "mdb's superusers: $w"
w=$(m_pg -d postgres -c "select string_agg(concat_ws(' ', rolname, rolsuper, rolcreaterole, rolcreatedb, rolcanlogin, rolreplication, rolbypassrls), '; ' order by rolname) from pg_roles where rolname in ('fogbank_admin', 'admin')" 2>&1)
[ "$w" = "admin f t t t f f; fogbank_admin f t t f f f" ] \
    && pass "mdb: admin LOGIN CREATEROLE CREATEDB, fogbank_admin NOLOGIN CREATEROLE CREATEDB, neither superuser, replication nor bypassrls" \
    || fail "mdb's roles: $w"
w=$(m_pg -d postgres -c "select pg_has_role('admin', 'fogbank_admin', 'MEMBER')" 2>&1)
[ "$w" = t ] && pass "mdb: admin is a member of fogbank_admin" || fail "admin in fogbank_admin: $w"
w=$(m_pg -d postgres -c "select string_agg(r.rolname, ',' order by r.rolname) from pg_auth_members m join pg_roles r on r.oid = m.roleid where m.member = 'fogbank_admin'::regrole and m.admin_option" 2>&1)
[ "$w" = "pg_checkpoint,pg_create_subscription,pg_maintain,pg_monitor,pg_read_all_settings,pg_read_all_stats,pg_signal_backend,pg_stat_scan_tables,pg_use_reserved_connections" ] \
    && pass "mdb: fogbank_admin holds the nine predefined roles with admin option" || fail "fogbank_admin's roles: $w"
ALLOWLIST="'log_min_duration_statement','log_statement','log_lock_waits','log_temp_files','log_min_messages','deadlock_timeout','track_io_timing','temp_file_limit','session_replication_role','lc_messages'"
w=$(m_pg -d postgres -c "select count(*) from unnest(array[$ALLOWLIST]) p where has_parameter_privilege('fogbank_admin', p, 'SET')" 2>&1)
[ "$w" = 10 ] && pass "mdb: fogbank_admin may SET the ten parameters of the allowlist" || fail "SET on the allowlist: $w"
# The superuser's own entry (the ACL's default, SET and ALTER SYSTEM) aside.
w=$(m_pg -d postgres -c "select count(*) from pg_parameter_acl, aclexplode(paracl) a join pg_roles r on r.oid = a.grantee where a.privilege_type = 'ALTER SYSTEM' and not r.rolsuper" 2>&1)
[ "$w" = 0 ] && pass "mdb: nobody is granted ALTER SYSTEM on any parameter" || fail "ALTER SYSTEM grants: $w"

# The provider's configuration (master spec 7.2, 7.4, 7.7).
w=$(m_ stat -c '%a %U:%G' /etc/postgresql /etc/postgresql/postgresql.conf /etc/postgresql/pg_hba.conf 2>&1 | tr '\n' ' ')
[ "$w" = "755 root:root 644 root:root 644 root:root " ] \
    && pass "mdb: /etc/postgresql and its files root-owned, read-only for postgres ($w)" || fail "mdb's configuration modes: $w"
w=$(m_ sh -c "grep -v '^[[:space:]]*\(#.*\)\{0,1\}\$' /etc/postgresql/postgresql.conf | tail -n 3" 2>&1 | tr '\n' '|')
[ "$w" = "allow_alter_system = off|log_replication_commands = on|include_if_exists = '/etc/fogbank/params.conf'|" ] \
    && pass "mdb: postgresql.conf ends with allow_alter_system = off, log_replication_commands = on (0.8.0) and the include of the parameter set" || fail "mdb's trailer: $w"
w=$(m_ sh -c 'readlink /etc/fogbank; stat -c "%a %U:%G" /var/lib/gm-state/fogbank /etc/fogbank/params.conf; grep -c "^allow_alter_system = off$" /etc/fogbank/params.conf' 2>&1 | tr '\n' ' ')
[ "$w" = "/var/lib/gm-state/fogbank 755 root:root 644 root:root 1 " ] \
    && pass "mdb: /etc/fogbank/params.conf on gmstate, root-owned, setting allow_alter_system = off ($w)" || fail "mdb's parameter set: $w"
check "mdb: postgres cannot write postgresql.conf" sh -c "! docker exec -u postgres $MDB sh -c 'echo x >> /etc/postgresql/postgresql.conf'"
check "mdb: postgres cannot write the parameter set" sh -c "! docker exec -u postgres $MDB sh -c 'echo x >> /etc/fogbank/params.conf'"
w=$(m_pg -d postgres -c "show allow_alter_system" 2>&1)
[ "$w" = off ] && pass "mdb: allow_alter_system is off" || fail "allow_alter_system: $w"
w=$(m_pg -d postgres -c "select count(*) from pg_file_settings where sourcefile = '/etc/fogbank/params.conf' and applied" 2>&1)
[ "$w" -ge 1 ] 2>/dev/null && pass "mdb: the parameter set is read ($w setting(s) from /etc/fogbank/params.conf)" || fail "params.conf in pg_file_settings: $w"
check "db (not managed) keeps its configuration postgres:pgconf 0664" sh -c "[ \"\$(docker exec $C stat -c '%a %U:%G' /etc/postgresql/postgresql.conf)\" = '664 postgres:pgconf' ]"

# The GM's side is unchanged (exec): the check role through check-psql.
w=$(m_ /usr/local/lib/gm/check-psql -d postgres -XAtc 'select current_user' 2>&1)
[ "$w" = gm_check ] && pass "mdb: the GM's check role through check-psql" || fail "check-psql on mdb: $w"

# What a load would do (a later chunk's): an application database the master
# user owns, another role, and a database it may not even connect to.
printf '%s\n' \
    "create database appdb owner admin;" \
    "create role app_other login password 'other';" \
    "create database otherdb;" \
    "revoke connect on database otherdb from public;" \
    | m_pg -d postgres >/dev/null 2>"$tmp/mdb-setup.err" \
    && pass "mdb: appdb owned by admin, the role app_other, otherdb closed to PUBLIC, created as postgres" \
    || fail "mdb setup: $(cat "$tmp/mdb-setup.err")"
w=$(admin_sql appdb "select current_user, session_user")
[ "$w" = "admin|admin" ] && pass "mdb: admin logs in over the network with fogbank_admin_password" || fail "admin's login: $w"

# 7.3's closed list, path by path.
refused "closed: COPY ... TO PROGRAM" "permission denied to COPY to or from an external program" appdb \
    "copy (select 1) to program 'id'"
refused "closed: COPY ... FROM PROGRAM" "permission denied to COPY to or from an external program" appdb \
    "create temp table ct (t text)" "copy ct from program 'id'"
refused "closed: COPY to a server file" "permission denied to COPY to a file" appdb \
    "copy (select 1) to '/tmp/v11-copy'"
refused "closed: COPY from a server file" "permission denied to COPY from a file" appdb \
    "create temp table ct (t text)" "copy ct from '/etc/hostname'"
refused "closed: pg_read_file" "permission denied for function pg_read_file" appdb \
    "select pg_read_file('/etc/hostname')"
refused "closed: pg_ls_dir" "permission denied for function pg_ls_dir" appdb \
    "select pg_ls_dir('.')"
refused "closed: server-side lo_import" "permission denied for function lo_import" appdb \
    "select lo_import('/etc/hostname')"
refused "closed: server-side lo_export" "permission denied for function lo_export" appdb \
    "select lo_export(lo_create(0), '/tmp/v11-lo')"
for r in pg_execute_server_program pg_read_server_files pg_write_server_files; do
    refused "closed: granting itself $r" "permission denied to grant role" appdb "grant $r to admin"
done
refused "closed: ALTER ROLE ... SUPERUSER" "permission denied to alter role" appdb "alter role admin superuser"
for a in superuser replication bypassrls; do
    refused "closed: creating a role with $a" "permission denied to create role" appdb "create role v11_$a $a"
done
refused "closed: SET ROLE postgres" "permission denied to set role" appdb "set role postgres"
refused "closed: SET SESSION AUTHORIZATION postgres" "permission denied to set session authorization" appdb \
    "set session authorization postgres"
refused "closed: a C-language function" "permission denied for language c" appdb \
    "create function v11_c() returns void as '\$libdir/pg_stat_statements', 'pg_stat_statements_reset' language c"
refused "closed: an untrusted extension (file_fdw)" "permission denied to create extension" appdb \
    "create extension file_fdw"
refused "closed: an event trigger" "permission denied to create event trigger" appdb \
    "create function v11_et() returns event_trigger language plpgsql as \$\$begin end\$\$" \
    "create event trigger v11_et on ddl_command_start execute function v11_et()"
docker exec -d -u postgres -e PGAPPNAME=v11-superuser "$MDB" psql -X -d postgres -c 'select pg_sleep(120)'
k=0
while [ "$k" -lt 20 ] && [ "$(m_pg -d postgres -c "select count(*) from pg_stat_activity where application_name = 'v11-superuser'")" != 1 ]; do
    sleep 1; k=$((k + 1))
done
refused "closed: terminating a superuser's backend" "permission denied to terminate process" appdb \
    "select pg_terminate_backend(pid) from pg_stat_activity where application_name = 'v11-superuser'"
m_pg -d postgres -c "select pg_terminate_backend(pid) from pg_stat_activity where application_name = 'v11-superuser'" >/dev/null 2>&1
refused "closed: reading pg_hba_file_rules" "permission denied for view pg_hba_file_rules" appdb \
    "select count(*) from pg_hba_file_rules"
w=$(admin_sql appdb "alter system set work_mem = '8MB'"); rc=$?
case $rc:$w in
    0:*) fail "closed: ALTER SYSTEM: allowed to admin" ;;
    *"ALTER SYSTEM is not allowed in this environment"*|*"permission denied to set parameter"*)
        pass "closed: ALTER SYSTEM: refused to admin ($(printf '%s\n' "$w" | grep -m 1 ERROR | sed 's/^.*ERROR: *//'))" ;;
    *) fail "closed: ALTER SYSTEM refused for another reason: $w" ;;
esac
w=$(m_pg -d postgres -c "alter system set work_mem = '8MB'" 2>&1); rc=$?
case $rc:$w in
    0:*) fail "ALTER SYSTEM: allowed to postgres" ;;
    *"ALTER SYSTEM is not allowed in this environment"*) pass "ALTER SYSTEM refused to postgres too (not allowed in this environment)" ;;
    *) fail "ALTER SYSTEM as postgres: $w" ;;
esac

# 7.3's open list, path by path.
allowed "open: SET a user-level setting" appdb "set work_mem = '32MB'" "show work_mem"
allowed "open: SET each of the ten parameters of the allowlist" appdb \
    "select count(*) from unnest(array[$ALLOWLIST]) p where set_config(p, current_setting(p), false) is not null"
allowed "open: ALTER ROLE ... SET, a user-level setting" appdb \
    "alter role admin in database appdb set work_mem = '16MB'" "alter role admin in database appdb reset work_mem"
allowed "open: ALTER ROLE ... SET, the allowlist" appdb \
    "alter role admin set log_statement = 'ddl'" "alter role admin reset log_statement"
allowed "open: ALTER DATABASE ... SET, the allowlist" appdb \
    "alter database appdb set log_min_duration_statement = 250"
w=$(admin_sql appdb "show log_min_duration_statement")
[ "$w" = 250ms ] && pass "open: the per-database value applies in a new session there, over the configuration's ($w)" \
    || fail "per-database value: $w"
admin_sql appdb "alter database appdb reset log_min_duration_statement" >/dev/null
refused "control: a superuser-only setting off the allowlist" "permission denied to set parameter" appdb \
    "set log_min_error_statement = panic"
allowed "open: session_replication_role = replica switches off foreign keys" appdb \
    "create table srr_p (id int primary key)" "create table srr_c (pid int references srr_p)" \
    "set session_replication_role = replica" "insert into srr_c values (42)" "select count(*) from srr_c"
allowed "open: a trusted extension (pgcrypto) for the database's owner" appdb \
    "create extension pgcrypto" "select extname from pg_extension where extname = 'pgcrypto'"
allowed "open: CREATE SUBSCRIPTION, with a password" appdb \
    "create subscription v11_sub connection 'host=db dbname=postgres user=nobody password=x' publication p with (connect = false)" \
    "alter subscription v11_sub set (slot_name = none)" "drop subscription v11_sub"
refused "control: a subscription without a password" "password is required" appdb \
    "create subscription v11_sub2 connection 'host=db dbname=postgres user=nobody' publication p with (connect = false)"
allowed "open: CHECKPOINT" appdb "checkpoint"
w=$(admin_sql appdb "select count(*) > 0 from pg_ls_logdir()")
[ "$w" = t ] && pass "7.6: pg_ls_logdir() lists the server's log files for admin" || fail "pg_ls_logdir as admin: $w"

# The parameter set, written as the provider would (chunk 7 applies it for
# real): a dynamic setting applied on reload, a static one pending until a
# restart; gm-reload-db and gm-restart-db keep the files root-owned. Every
# library the modifiable list allows is preloaded, so that the comparison
# below sees their settings.
printf '%s\n' '# Fogbank Cloud: the parameter set (written by the stack test, as the provider would)' \
    'allow_alter_system = off' "work_mem = '12MB'" \
    "shared_preload_libraries = 'pg_stat_statements,pg_cron,pgaudit,auto_explain'" "cron.database_name = 'postgres'" \
    | m_ sh -c 'cat > /etc/fogbank/params.conf'
m_ /usr/local/sbin/gm-reload-db >/dev/null 2>&1
w=$(m_pg -d postgres -c "show work_mem" 2>&1)
[ "$w" = 12MB ] && pass "mdb: a dynamic setting of the parameter set applies on reload (work_mem $w)" || fail "work_mem after reload: $w"
w=$(m_pg -d postgres -c "select pending_restart from pg_settings where name = 'shared_preload_libraries'" 2>&1)
[ "$w" = t ] && pass "mdb: a static setting of the parameter set waits for a restart (pending_restart)" || fail "pending_restart: $w"
w=$(m_ /usr/local/sbin/gm-restart-db 2>&1); rc=$?
[ "$rc" = 0 ] && pass "mdb: gm-restart-db, through exec ($w)" || fail "gm-restart-db on mdb: $w"
w=$(m_pg -d postgres -c "select current_setting('shared_preload_libraries') || ' ' || (select pending_restart from pg_settings where name = 'shared_preload_libraries')" 2>&1)
[ "$w" = "pg_stat_statements,pg_cron,pgaudit,auto_explain false" ] && pass "mdb: after the restart, the four libraries preloaded, nothing pending ($w)" || fail "after the restart: $w"
# tools/gm/model.py's STATIC_SETTINGS (v1.1 chunk 1's reading of the
# modifiable list's postmaster-context settings) against this server's
# pg_settings: recorded, never a failure (the list is chunk 1's).
lists=$(cd "$REPO" && python3 -c 'from tools.gm import model as m
print(",".join(m.STATIC_SETTINGS)); print(",".join(m.MODIFIABLE_SETTINGS))
print(",".join(tuple(m.MODIFIABLE_PREFIXES) + tuple(m.EXTENSION_SETTINGS))); print(",".join(m.NEVER_MODIFIABLE))' 2>&1)
if [ "$(printf '%s\n' "$lists" | wc -l)" = 4 ]; then
    set -- "$(printf '%s\n' "$lists" | sed -n 1p)" "$(printf '%s\n' "$lists" | sed -n 2p)" \
        "$(printf '%s\n' "$lists" | sed -n 3p)" "$(printf '%s\n' "$lists" | sed -n 4p)"
    w=$(m_pg -d postgres -v st="$1" -v mods="$2" -v pre="$3" -v never="$4" <<'SQL' 2>&1
with st as (select unnest(string_to_array(:'st', ',')) as name),
modifiable as (
    select s.name, s.context from pg_settings s
     where (s.name = any (string_to_array(:'mods', ','))
            or exists (select from unnest(string_to_array(:'pre', ',')) p where left(s.name, length(p)) = p))
       and s.name <> all (string_to_array(:'never', ',')))
select 'static but not postmaster: ' || coalesce((select string_agg(st.name || ' (' || coalesce(s.context, 'unknown') || ')', ', ' order by st.name)
                                             from st left join pg_settings s using (name)
                                            where s.context is distinct from 'postmaster'), 'none')
union all
select 'postmaster but not static: ' || coalesce((select string_agg(m.name, ', ' order by m.name) from modifiable m
                                            where m.context = 'postmaster' and m.name not in (select name from st)), 'none')
union all
select 'modifiable settings seen: ' || (select count(*) from modifiable)::text;
SQL
)
    set --
    printf '%s\n' "$w" | sed 's/^/MEASURE  STATIC_SETTINGS /'
    pass "tools/gm/model.py's STATIC_SETTINGS compared with mdb's pg_settings (MEASURE lines above)"
else
    fail "reading tools/gm/model.py's lists: $lists"
fi
w=$(m_ stat -c '%a %U:%G' /etc/postgresql/postgresql.conf /etc/postgresql/pg_hba.conf /etc/fogbank/params.conf 2>&1 | tr '\n' ' ')
[ "$w" = "644 root:root 644 root:root 644 root:root " ] \
    && pass "mdb: gm-reload-db and gm-restart-db keep the provider's files root-owned ($w)" || fail "mdb's modes after the wrappers: $w"

# The pg_cron measurement (master spec 7.5): can the master user schedule a
# job that runs as another role, or in a database it doesn't own? Recorded,
# never a failure; chunk 7 takes the result. pg_cron's own install revokes
# schedule_in_database and alter_job from PUBLIC; measured first with
# pg_cron's grants (and USAGE on its schema), then with a managed service's
# (EXECUTE on both to fogbank_admin).
cron_as_role= cron_in_db=
measure() {  # measure <case> <kind: role|db|-> <database> <sql>...
    a_case=$1; a_kind=$2; shift 2
    a_out=$(admin_sql "$@"); a_rc=$?
    if [ "$a_rc" = 0 ]; then
        a_res=allowed
        case $a_kind in role) cron_as_role="$cron_as_role $a_case" ;; db) cron_in_db="$cron_in_db $a_case" ;; esac
    else
        a_res=refused
    fi
    printf 'MEASURE  pg_cron %s: %s (%s)\n' "$a_case" "$a_res" "$(printf '%s\n' "$a_out" | grep -m 1 . | sed 's/^.*ERROR: *//')"
}
printf '%s\n' "create extension pg_cron;" "grant usage on schema cron to fogbank_admin;" \
    | m_pg -d postgres >/dev/null 2>"$tmp/cron.err" \
    && pass "mdb: pg_cron created in cron.database_name (postgres), USAGE on its schema to fogbank_admin" \
    || fail "pg_cron on mdb: $(cat "$tmp/cron.err")"
info "pg_cron measurement, profile A: pg_cron's own grants"
measure "A1 cron.schedule as itself, in cron.database_name (postgres, not its own)" db postgres \
    "select cron.schedule('a1-self', '0 0 1 1 *', 'select 1')"
measure "A2 cron.schedule_in_database, its own database appdb" - postgres \
    "select cron.schedule_in_database('a2-own', '0 0 1 1 *', 'select 1', 'appdb')"
measure "A3 cron.schedule_in_database as postgres" role postgres \
    "select cron.schedule_in_database('a3-as-postgres', '0 0 1 1 *', 'select 1', 'appdb', 'postgres')"
measure "A4 cron.schedule_in_database in postgres" db postgres \
    "select cron.schedule_in_database('a4-in-postgres', '0 0 1 1 *', 'select 1', 'postgres')"
measure "A5 cron.alter_job of its own job to run as postgres" role postgres \
    "select cron.alter_job(job_id => (select jobid from cron.job where jobname = 'a1-self'), username => 'postgres')"
measure "A6 UPDATE cron.job to run as postgres" role postgres \
    "update cron.job set username = 'postgres' where jobname = 'a1-self'"
measure "A7 INSERT INTO cron.job a job running as postgres" role postgres \
    "insert into cron.job (schedule, command, nodename, nodeport, database, username) values ('0 0 1 1 *', 'select 1', 'localhost', 5432, 'appdb', 'postgres')"
m_pg -d postgres -c "grant execute on function cron.schedule_in_database(text,text,text,text,text,boolean), cron.alter_job(bigint,text,text,text,text,boolean) to fogbank_admin" >/dev/null 2>&1 \
    || fail "granting schedule_in_database and alter_job to fogbank_admin"
info "pg_cron measurement, profile B: a managed service's grants (EXECUTE on schedule_in_database and alter_job)"
w=$(admin_sql postgres "select cron.schedule_in_database('b1-own', '0 0 1 1 *', 'select 1', 'appdb')"); rc=$?
[ "$rc" = 0 ] && pass "pg_cron baseline: admin schedules a job as itself in its own database appdb (job $w)" \
    || fail "pg_cron baseline refused: $w"
measure "B2 schedule_in_database as postgres" role postgres \
    "select cron.schedule_in_database('b2-as-postgres', '0 0 1 1 *', 'select 1', 'appdb', 'postgres')"
measure "B3 schedule_in_database as app_other (a role it is not a member of)" role postgres \
    "select cron.schedule_in_database('b3-as-other', '0 0 1 1 *', 'select 1', 'appdb', 'app_other')"
measure "B4 schedule_in_database in postgres (not its own, CONNECT through PUBLIC)" db postgres \
    "select cron.schedule_in_database('b4-in-postgres', '0 0 1 1 *', 'select 1', 'postgres')"
measure "B5 schedule_in_database in otherdb (not its own, no CONNECT)" db postgres \
    "select cron.schedule_in_database('b5-in-otherdb', '0 0 1 1 *', 'select 1', 'otherdb')"
measure "B6 alter_job of its own job to run as postgres" role postgres \
    "select cron.alter_job(job_id => (select jobid from cron.job where jobname = 'b1-own'), username => 'postgres')"
measure "B7 alter_job of its own job into postgres" db postgres \
    "select cron.alter_job(job_id => (select jobid from cron.job where jobname = 'b1-own'), database => 'postgres')"
measure "B8 alter_job of its own job into otherdb" db postgres \
    "select cron.alter_job(job_id => (select jobid from cron.job where jobname = 'b1-own'), database => 'otherdb')"
info "pg_cron's jobs, as postgres sees them: $(m_pg -d postgres -c "select string_agg(concat_ws(' ', jobname, database, username), '; ' order by jobid) from cron.job" 2>&1)"
if [ -z "$cron_as_role$cron_in_db" ]; then
    echo "MEASURE  pg_cron verdict: the master user can schedule no job as another role nor in a database it doesn't own: allowlisted (master spec 7.5)"
else
    echo "MEASURE  pg_cron verdict: the master user can schedule a job${cron_as_role:+ as another role (${cron_as_role# })}${cron_as_role:+${cron_in_db:+ and}}${cron_in_db:+ in a database it doesn't own (${cron_in_db# })}: not allowlisted as 7.5 reads (master spec 7.5)"
fi
pass "the pg_cron measurement is recorded (MEASURE lines above)"

# --- v1.3: the managed mode's way out, mdb (chunk 2) -------------------------------------------
# postgres 0.8.0 (v1.3 master spec 6.3, 6.4, 6.6; capture W1 §1.7): every
# walsender command logged, the SQL slot functions closed, the provider's
# block at the top of pg_hba.conf. A replication role made by the test,
# with its three lines written into the block as the provider will (chunk
# 3), subscribes from db and is refused every physical path but the one
# PostgreSQL cannot close, BASE_BACKUP over its logical walsender, which the
# log records. Then the hand-over snapshot, a restart and a new container.
HBA_BEGIN="# --- Fogbank Cloud: the provider's replication lines, DO NOT TAMPER (begin) ---"
HBA_END="# --- Fogbank Cloud: the provider's replication lines (end) ---"
SLOT_NAMES="'pg_create_physical_replication_slot','pg_create_logical_replication_slot','pg_copy_physical_replication_slot','pg_copy_logical_replication_slot','pg_drop_replication_slot','pg_replication_slot_advance'"
w=$(m_ head -n 2 /etc/postgresql/pg_hba.conf 2>&1)
[ "$w" = "$HBA_BEGIN
$HBA_END" ] && pass "c2: mdb's pg_hba.conf opens with the provider's block, empty" || fail "c2: mdb's pg_hba.conf head: $w"
check "c2: mdb's pg_hba.conf continues with the seed verbatim (its local replication line for postgres included)" \
    docker exec "$MDB" sh -c 'tail -n +3 /etc/postgresql/pg_hba.conf | cmp -s - /opt/gm/seed/pg_hba.conf && grep -q "^local[[:space:]]*replication[[:space:]]*postgres[[:space:]]*peer" /etc/postgresql/pg_hba.conf'
w=$(m_pg -d postgres -c "show log_replication_commands" 2>&1)
[ "$w" = on ] && pass "c2: mdb logs every walsender command (log_replication_commands $w)" || fail "c2: log_replication_commands on mdb: $w"
w=$(docker exec -u postgres "$C" psql -X -q -At -d postgres -c "show log_replication_commands" 2>&1)
[ "$w" = off ] && pass "c2: db (not managed) unchanged: log_replication_commands $w" || fail "c2: log_replication_commands on db: $w"
check "c2: db (not managed) unchanged: no provider's block, its pg_hba.conf the seed's" \
    docker exec "$C" sh -c '! grep -q "Fogbank Cloud" /etc/postgresql/pg_hba.conf'
w=$(docker exec -u postgres "$C" psql -X -q -At -d postgres -c "select count(*) from pg_proc where pronamespace = 'pg_catalog'::regnamespace and (proname = any (array[$SLOT_NAMES]) or proname like 'pg\\_logical\\_slot\\_%') and proacl is not null" 2>&1)
[ "$w" = 0 ] && pass "c2: db (not managed) unchanged: the slot functions keep their default privileges" || fail "c2: slot functions' ACLs on db: $w"
w=$(docker service logs "$SERVICE6" 2>&1 | grep -c 'the SQL slot functions revoked from PUBLIC in template1, template0 and postgres')
[ "$w" -ge 1 ] && pass "c2: mdb's start-up log names the revocations" || fail "c2: mdb's revocation log line: $w"

# The SQL slot functions (master spec 6.3): every name matched, none
# executable by admin, in postgres, in appdb (made from template1 by
# postgres), and in databases admin creates from template1 and template0.
slot_acl_sql="select string_agg(n || '=' || c, ' ' order by n) || ' executable:' || sum(x) from (
  select n, count(p.oid) as c, count(p.oid) filter (where has_function_privilege('admin', p.oid, 'EXECUTE')) as x
    from unnest(array[$SLOT_NAMES, 'pg_logical_slot_%']) n
    left join pg_proc p on p.pronamespace = 'pg_catalog'::regnamespace
         and (p.proname = n or (n = 'pg_logical_slot_%' and p.proname like 'pg\\_logical\\_slot\\_%'))
   group by n) s"
admin_sql postgres "create database c2_from_t1" "create database c2_from_t0 template template0" >/dev/null 2>&1 \
    && pass "c2: admin creates databases from template1 and template0" || fail "c2: admin's databases"
for d in postgres appdb c2_from_t1 c2_from_t0; do
    w=$(m_pg -d "$d" -c "$slot_acl_sql" 2>&1)
    case $w in
        *=0*|'') fail "c2: $d: a slot function name matches nothing: $w" ;;
        *" executable:0") pass "c2: $d: every slot function closed to admin ($w)" ;;
        *) fail "c2: $d: slot functions executable by admin: $w" ;;
    esac
done
# called: <label> <database> <sql>: admin's call fails with SQLSTATE 42501.
called() {
    a_out=$(admin_sql "$2" '\set VERBOSITY sqlstate' "$3"); a_rc=$?
    case $a_rc:$a_out in
        0:*) fail "c2: $1: allowed to admin ($a_out)" ;;
        *"ERROR:  42501"*) pass "c2: $1: refused to admin (42501)" ;;
        *) fail "c2: $1: refused for another reason: $a_out" ;;
    esac
}
called "pg_create_physical_replication_slot" appdb "select pg_create_physical_replication_slot('c2_phys')"
called "pg_create_logical_replication_slot" appdb "select pg_create_logical_replication_slot('c2_log', 'pgoutput')"
called "pg_drop_replication_slot" appdb "select pg_drop_replication_slot('c2_any')"
called "pg_replication_slot_advance" appdb "select pg_replication_slot_advance('c2_any', '0/0')"
called "pg_copy_physical_replication_slot" appdb "select pg_copy_physical_replication_slot('c2_any', 'c2_copy')"
called "pg_logical_slot_peek_changes" appdb "select pg_logical_slot_peek_changes('c2_any', null, null)"
called "pg_logical_slot_get_changes, in a database admin made from template0" c2_from_t0 "select pg_logical_slot_get_changes('c2_any', null, null)"
w=$(m_pg -d postgres -c "select slot_name from pg_create_physical_replication_slot('c2_by_postgres')" -c "select pg_drop_replication_slot('c2_by_postgres')" 2>&1 | head -n 1)
[ "$w" = c2_by_postgres ] && pass "c2: postgres, a superuser, keeps the slot functions" || fail "c2: slot functions as postgres: $w"

# The switch's wal_level, as the provider will write it (chunk 3): in the
# parameter set, applied by a reboot.
m_ sh -c 'printf "%s\n" "wal_level = logical" >> /etc/fogbank/params.conf'
w=$(m_ /usr/local/sbin/gm-restart-db 2>&1); rc=$?
[ "$rc" = 0 ] || fail "c2: gm-restart-db for wal_level: $w"
w=$(m_pg -d postgres -c "show wal_level" 2>&1)
[ "$w" = logical ] && pass "c2: mdb restarted with wal_level = logical from the parameter set" || fail "c2: wal_level on mdb: $w"

# The replication role and its three lines, as the provider will make them
# (master spec 6.2; chunk 3): db, the destination, by its address on the
# stack's network. The role connects to mdb's task (tasks.mdb), never to
# the service's virtual address: through it, swarm may hand mdb the
# connection from the network's load-balancer address instead of the
# client's (seen on the first run, 2026-12-08), which the /32 line rejects.
REPL_ROLE=fogbank_repl_appdb
REPL_PW="P$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')"
DB_ADDR=$(docker inspect -f "{{(index .NetworkSettings.Networks \"$NET\").IPAddress}}" "$C" 2>/dev/null)
CLIENT_ADDR=$(docker inspect -f "{{(index .NetworkSettings.Networks \"$NET\").IPAddress}}" "$CLIENT" 2>/dev/null)
case $DB_ADDR in
    *.*.*.*) info "c2: db's address on $NET: $DB_ADDR (the client's: $CLIENT_ADDR)" ;;
    *) fail "c2: db's address on $NET: $DB_ADDR" ;;
esac
m_pg -d postgres -c "create role $REPL_ROLE login replication password '$REPL_PW'" >/dev/null 2>"$tmp/c2-role.err" \
    || fail "c2: the replication role: $(cat "$tmp/c2-role.err")"
m_ cat /etc/postgresql/pg_hba.conf > "$tmp/c2-hba" 2>/dev/null
awk -v b="$HBA_BEGIN" -v e="$HBA_END" \
    -v l="host replication $REPL_ROLE all reject\nhost appdb $REPL_ROLE $DB_ADDR/32 scram-sha-256\nhost all $REPL_ROLE all reject" '
    s == 1 { if ($0 == e) { print l; print; s = 2 } ; next }
    s == 0 && $0 == b { print; s = 1; next }
    { print }' "$tmp/c2-hba" > "$tmp/c2-hba.new"
docker exec -i "$MDB" sh -c 'cat > /etc/postgresql/pg_hba.conf' < "$tmp/c2-hba.new"
w=$(m_ /usr/local/sbin/gm-reload-db 2>&1); rc=$?
[ "$rc" = 0 ] && pass "c2: the role's three lines written into the block, as root through exec, and reloaded" || fail "c2: gm-reload-db after the block: $w"
w=$(m_pg -d postgres -c "select string_agg(line_number || ':' || type || ' ' || array_to_string(database, ',') || ' ' || array_to_string(user_name, ',') || ' ' || coalesce(address, '-') || ' ' || auth_method, '; ' order by rule_number) from pg_hba_file_rules where rule_number <= 3" 2>&1)
[ "$w" = "2:host replication $REPL_ROLE all reject; 3:host appdb $REPL_ROLE $DB_ADDR scram-sha-256; 4:host all $REPL_ROLE all reject" ] \
    && pass "c2: the block's three lines are the first rules ($w)" || fail "c2: pg_hba_file_rules: $w"
w=$(m_ stat -c '%a %U:%G' /etc/postgresql/pg_hba.conf 2>&1)
[ "$w" = "644 root:root" ] && pass "c2: pg_hba.conf still root:root 0644 after gm-reload-db" || fail "c2: pg_hba.conf's mode: $w"

# What the players then do (master spec 6.2): admin grants the role SELECT
# and publishes; the destination subscribes with the role's credentials.
admin_sql appdb "create table c2_pub (id int primary key, v text)" \
    "insert into c2_pub select g, 'row ' || g from generate_series(1, 3) g" \
    "grant select on c2_pub to $REPL_ROLE" "create publication c2_pub for table c2_pub" >"$tmp/c2-pub.out" 2>&1 \
    && pass "c2: admin grants the role SELECT and creates the publication" || fail "c2: publication: $(cat "$tmp/c2-pub.out")"
d_pg() { docker exec -i -u postgres "$C" psql -X -q -At -v ON_ERROR_STOP=1 "$@"; }
d_pg -d postgres -c "create database c2dest" >/dev/null 2>&1
d_pg -d c2dest -c "create table c2_pub (id int primary key, v text)" \
    -c "create subscription c2_sub connection 'host=tasks.mdb dbname=appdb user=$REPL_ROLE password=$REPL_PW' publication c2_pub" >"$tmp/c2-sub.out" 2>&1 \
    || fail "c2: the subscription on db: $(cat "$tmp/c2-sub.out")"
# rows_on_db <n>: waits up to 60 s for db's copy to hold n rows.
rows_on_db() {
    k=0
    while [ "$k" -lt 60 ]; do
        r=$(d_pg -d c2dest -c "select count(*) from c2_pub" 2>&1)
        [ "$r" = "$1" ] && return 0
        sleep 1; k=$((k + 1))
    done
    return 1
}
rows_on_db 3 && pass "c2: db subscribes from mdb as $REPL_ROLE through the block's lines (3 rows copied)" \
    || fail "c2: the subscription's initial copy: $r rows"
admin_sql appdb "insert into c2_pub values (4, 'streamed')" >/dev/null
rows_on_db 4 && pass "c2: a row inserted on mdb streams to db" || fail "c2: streaming: $r rows"

# Every other path of the role is refused (master spec 6.4): physical
# replication from the destination, another database, another address.
r_db() { docker exec -u postgres -e PGPASSWORD="$REPL_PW" "$C" "$@" 2>&1; }
r_client() { docker exec -e PGPASSWORD="$REPL_PW" "$CLIENT" "$@" 2>&1; }
# hba_refused <label> <pattern> <output>
hba_refused() {
    case $3 in
        *"$2"*) pass "c2: $1: refused ($(printf '%s\n' "$3" | grep -m 1 -o 'pg_hba.conf rejects.*'))" ;;
        *) fail "c2: $1: $3" ;;
    esac
}
hba_refused "pg_basebackup as the role, from db" "pg_hba.conf rejects replication connection" \
    "$(r_db pg_basebackup -h tasks.mdb -U "$REPL_ROLE" -D /run/tmp/c2-bb -X none -c fast -w)"
r_db mkdir -p /run/tmp/c2-rw >/dev/null
hba_refused "pg_receivewal as the role, from db" "pg_hba.conf rejects replication connection" \
    "$(r_db timeout 20 pg_receivewal -h tasks.mdb -U "$REPL_ROLE" -D /run/tmp/c2-rw -w)"
hba_refused "replication=true as the role, from db" "pg_hba.conf rejects replication connection" \
    "$(r_db psql "host=tasks.mdb user=$REPL_ROLE dbname=appdb replication=true" -XAtc IDENTIFY_SYSTEM)"
hba_refused "another database (postgres) as the role, from db" "pg_hba.conf rejects connection for host \"$DB_ADDR\", user \"$REPL_ROLE\", database \"postgres\"" \
    "$(r_db psql "host=tasks.mdb user=$REPL_ROLE dbname=postgres" -XAtc 'select 1')"
hba_refused "another database's walsender (postgres) as the role, from db" "pg_hba.conf rejects connection for host \"$DB_ADDR\", user \"$REPL_ROLE\", database \"postgres\"" \
    "$(r_db psql "host=tasks.mdb user=$REPL_ROLE dbname=postgres replication=database" -XAtc IDENTIFY_SYSTEM)"
hba_refused "another address (the client) as the role" "pg_hba.conf rejects connection for host \"$CLIENT_ADDR\", user \"$REPL_ROLE\", database \"appdb\"" \
    "$(r_client psql "host=tasks.mdb user=$REPL_ROLE dbname=appdb" -XAtc 'select 1')"
hba_refused "another address's walsender (the client) as the role" "pg_hba.conf rejects connection for host \"$CLIENT_ADDR\", user \"$REPL_ROLE\", database \"appdb\"" \
    "$(r_client psql "host=tasks.mdb user=$REPL_ROLE dbname=appdb replication=database" -XAtc IDENTIFY_SYSTEM)"
w=$(r_db psql "host=tasks.mdb user=$REPL_ROLE dbname=appdb" -XAt -c '\set VERBOSITY sqlstate' -c "select pg_create_logical_replication_slot('c2_role', 'pgoutput')")
case $w in *"ERROR:  42501"*) pass "c2: pg_create_logical_replication_slot refused to the role too (42501)" ;; *) fail "c2: the slot function as the role: $w" ;; esac
w=$(r_db psql "host=tasks.mdb user=$REPL_ROLE dbname=appdb" -XAtc 'select count(*) from pg_class' 2>&1)
case $w in [0-9]*) pass "c2: the role's own SQL connection to appdb from db works ($w relations)" ;; *) fail "c2: the role's SQL connection: $w" ;; esac

# What PostgreSQL cannot close (master spec 6.4): BASE_BACKUP over the
# role's logical walsender streams; the log says who and when.
since=$(date -u '+%Y-%m-%d %H:%M:%S')
r_db sh -c "timeout 120 psql 'host=tasks.mdb user=$REPL_ROLE dbname=appdb replication=database' -XAt -c \"BASE_BACKUP (CHECKPOINT 'fast', WAL false)\" > /dev/null 2>&1" >/dev/null
sleep 2
w=$(m_ sh -c 'cat /var/log/postgresql/postgresql-*.log' 2>/dev/null \
    | grep -E "^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} UTC \[[0-9]+\]: user=$REPL_ROLE,db=appdb,.*client=$DB_ADDR.*LOG:  received replication command: BASE_BACKUP" | tail -n 1)
case $w in
    "") fail "c2: the role's BASE_BACKUP over its logical walsender is not in mdb's log" ;;
    *) when=$(printf '%s' "$w" | cut -c1-19)
       if [ "$(printf '%s\n%s\n' "$since" "$when" | sort | head -n 1)" = "$since" ]; then
           pass "c2: the role's BASE_BACKUP over its logical walsender is in mdb's log, with its time and user: $w"
       else
           fail "c2: the logged BASE_BACKUP ($when) predates the test's ($since)"
       fi ;;
esac
w=$(m_ sh -c 'cat /var/log/postgresql/postgresql-*.log' 2>/dev/null \
    | grep -c "user=$REPL_ROLE,db=appdb,.*LOG:  received replication command: CREATE_REPLICATION_SLOT \"c2_sub\" LOGICAL")
[ "$w" -ge 1 ] && pass "c2: the subscription's own walsender commands are logged too (CREATE_REPLICATION_SLOT c2_sub)" \
    || fail "c2: the subscription's CREATE_REPLICATION_SLOT in the log: $w"

# The hand-over snapshot (pg_basebackup as postgres over the local socket,
# the seed's line kept below the block): it works, and its BASE_BACKUP is
# logged as postgres, local.
m_ /usr/local/sbin/gm-snapshot-db > "$tmp/c2-mdb.tar" 2> "$tmp/c2-snapshot.err"; rc=$?
if [ "$rc" -eq 0 ] && tar -tf "$tmp/c2-mdb.tar" 2>/dev/null | grep -qx '\(\./\)\{0,1\}global/pg_control'; then
    pass "c2: gm-snapshot-db on mdb, exit 0, $(wc -c < "$tmp/c2-mdb.tar") bytes, pg_control in the stream"
else
    fail "c2: gm-snapshot-db on mdb: exit $rc: $(cat "$tmp/c2-snapshot.err")"
fi
rm -f "$tmp/c2-mdb.tar"
w=$(m_ sh -c 'cat /var/log/postgresql/postgresql-*.log' 2>/dev/null \
    | grep -c 'user=postgres,.*client=\[local\].*LOG:  received replication command: BASE_BACKUP')
[ "$w" -ge 1 ] && pass "c2: the snapshot's BASE_BACKUP is logged as postgres over the local socket" || fail "c2: the snapshot's BASE_BACKUP in the log: $w"
w=$(m_pg -d postgres -c "select count(*) from pg_replication_slots where slot_name = 'gm_snapshot'" 2>&1)
[ "$w" = 0 ] && pass "c2: the snapshot's temporary slot is gone" || fail "c2: gm_snapshot slot: $w"

# A restart, then a new container: the block keeps its lines, the
# functions stay closed, the subscription resumes.
block_lines() { m_ sed -n "/^# --- Fogbank Cloud: the provider's replication lines, DO NOT TAMPER (begin) ---\$/,/^# --- Fogbank Cloud: the provider's replication lines (end) ---\$/p" /etc/postgresql/pg_hba.conf 2>&1 | wc -l; }
w=$(m_ /usr/local/sbin/gm-restart-db 2>&1); rc=$?
[ "$rc" = 0 ] && pass "c2: gm-restart-db on mdb with the block's lines" || fail "c2: gm-restart-db: $w"
[ "$(block_lines)" = 5 ] && pass "c2: the block keeps its three lines after gm-restart-db" || fail "c2: the block after gm-restart-db: $(block_lines) lines"
admin_sql appdb "insert into c2_pub values (5, 'after the restart')" >/dev/null
rows_on_db 5 && pass "c2: the subscription resumes after mdb's restart" || fail "c2: after the restart: $r rows"
info "c2: forcing a new mdb container (docker service update --force)"
docker service update --force --detach "$SERVICE6" >/dev/null 2>&1
if MDB=$(wait_healthy "$MDB" "$SERVICE6"); then
    pass "c2: a new mdb container is healthy ($MDB)"
    [ "$(block_lines)" = 5 ] && pass "c2: the block keeps its three lines in a new container" || fail "c2: the block in a new container: $(block_lines) lines"
    w=$(m_pg -d appdb -c "$slot_acl_sql" 2>&1)
    case $w in *" executable:0") pass "c2: the slot functions stay closed in a new container ($w)" ;; *) fail "c2: the slot functions in a new container: $w" ;; esac
    w=$(m_pg -d postgres -c "show log_replication_commands" 2>&1)
    [ "$w" = on ] && pass "c2: log_replication_commands still on in a new container" || fail "c2: log_replication_commands in a new container: $w"
    admin_sql appdb "insert into c2_pub values (6, 'in a new container')" >/dev/null
    rows_on_db 6 && pass "c2: the subscription resumes from a new mdb container" || fail "c2: after a new container: $r rows"
else
    fail "c2: the new mdb container did not become healthy"
fi
# DROP SUBSCRIPTION drops its slot over the role's walsender (allowed).
d_pg -d c2dest -c "drop subscription c2_sub" >"$tmp/c2-drop.out" 2>&1 || fail "c2: drop subscription: $(cat "$tmp/c2-drop.out")"
w=$(m_pg -d postgres -c "select count(*) from pg_replication_slots where slot_name = 'c2_sub'" 2>&1)
[ "$w" = 0 ] && pass "c2: DROP SUBSCRIPTION dropped its slot on mdb over the walsender" || fail "c2: c2_sub slot left: $w"
fi

# --- v0.5: the standby, cloned as load-data does (chunk 3b) ------------------------------
sb() { docker exec -i "$SB" "$@"; }
sb_pg() { docker exec -i -u postgres "$SB" psql -X -q -At -v ON_ERROR_STOP=1 -d postgres "$@"; }
py_sql() {  # py_sql <expression>: SQL from tools/gm/inject.py, as load-data writes it
    (cd "$REPO" && python3 -c 'import sys; from pathlib import Path; from tools.gm import inject
tmp = Path(sys.argv[1]); sys.stdout.write(eval(sys.argv[2]))' "$tmp" "$1")
}
w=$(sb_pg -c 'select pg_is_in_recovery()' 2>&1)
[ "$w" = f ] && pass "standby before its clone: a cluster of its own, not in recovery" || fail "standby before the clone: $w"
check "every postgres node's replication secret: rec and pdb mount it" sh -c "docker exec $REC test -s /opt/gm/secrets/replication_password && docker exec $PDB test -s /opt/gm/secrets/replication_password"
m=$(sb stat -c '%a %U:%G' /run/gm-replication/pgpass 2>&1)
[ "$m" = "600 postgres:postgres" ] && pass "standby: the replication password file /run/gm-replication/pgpass, postgres 0600" || fail "standby's pgpass: $m"
rec_pg -c 'create table repl_probe (i int); insert into repl_probe values (1)' >/dev/null 2>&1 || fail "repl_probe on rec"
py_sql 'inject.replication_sql(tmp, "standby")' | docker exec -i -u postgres "$REC" psql -X -q -v ON_ERROR_STOP=1 -d postgres >/dev/null 2>"$tmp/repl.err" \
    && pass "rec: the replication role set by load-data's SQL (inject.replication_sql)" || fail "replication role: $(cat "$tmp/repl.err")"
w=$(rec_pg -c "select rolreplication || ' ' || rolcanlogin || ' ' || rolsuper from pg_roles where rolname = 'replicator'" 2>&1)
[ "$w" = "true true false" ] && pass "replicator: LOGIN REPLICATION, not superuser" || fail "replicator: $w"
# The start-up race (spec D305): the clone starts while its primary is down
# and waits for it, bounded; rec comes back a few seconds later.
docker service scale -d "$SERVICE3=0" >/dev/null 2>&1
i=0
while [ "$i" -lt 60 ] && [ -n "$(db_container "$SERVICE3")" ]; do sleep 1; i=$((i + 1)); done
[ -z "$(db_container "$SERVICE3")" ] && pass "rec scaled to 0 before the clone starts" || fail "rec still running"
( docker exec "$SB" /usr/local/lib/gm/clone-standby > "$tmp/clone.out" 2> "$tmp/clone.err"; echo $? > "$tmp/clone.rc" ) &
clone_pid=$!
sleep 8
docker service scale -d "$SERVICE3=1" >/dev/null 2>&1
REC=$(wait_healthy "" "$SERVICE3") || fail "rec did not come back"
i=0
while [ "$i" -lt 300 ] && [ ! -s "$tmp/clone.rc" ]; do sleep 2; i=$((i + 2)); done
wait "$clone_pid" 2>/dev/null
rc=$(cat "$tmp/clone.rc" 2>/dev/null)
[ "$rc" = 0 ] && pass "clone-standby exit 0 ($(tr '\n' ';' < "$tmp/clone.out"))" || fail "clone-standby: exit $rc: $(cat "$tmp/clone.err")"
w=$(sed -n 's/.*primary rec answers (after \([0-9]*\)s).*/\1/p' "$tmp/clone.out")
[ -n "$w" ] && [ "$w" -ge 4 ] && pass "the clone waited for its primary, bounded (${w}s)" || fail "the clone's wait: [$w]"
w=$(py_sql 'inject.streaming_sql("standby", 60)' | docker exec -i -u postgres "$REC" psql -X -q -A -t -v ON_ERROR_STOP=1 -d postgres 2>&1 | tail -n 1)
case $w in *'"state" : "streaming"'*) pass "rec: load-data's wait sees the slot standby's sender streaming ($w)" ;; *) fail "streaming wait: $w" ;; esac
w=$(rec_pg -c "select r.application_name || ' ' || r.state || ' ' || s.slot_name || ' ' || s.active from pg_stat_replication r join pg_replication_slots s on s.active_pid = r.pid" 2>&1)
[ "$w" = "standby streaming standby true" ] && pass "rec's pg_stat_replication: standby streaming from its slot standby ($w)" || fail "pg_stat_replication: $w"
w=$(sb_pg -c "select pg_is_in_recovery() || ' ' || current_setting('hot_standby') || ' ' || current_setting('hot_standby_feedback')" 2>&1)
[ "$w" = "true on on" ] && pass "standby in recovery, hot_standby and hot_standby_feedback on" || fail "standby settings: $w"
rec_pg -c 'insert into repl_probe values (2)' >/dev/null 2>&1
i=0
while [ "$i" -lt 30 ] && [ "$(sb_pg -c 'select count(*) from repl_probe' 2>/dev/null)" != 2 ]; do sleep 1; i=$((i + 1)); done
w=$(docker exec -e PGPASSWORD="$DBA_PASSWORD" "$CLIENT" psql "host=standby user=dba dbname=postgres sslmode=verify-full sslrootcert=/k/tls.crt" -XAtc 'select count(*) from repl_probe' 2>&1)
[ "$w" = 2 ] && pass "standby answers a read-only query as dba over TLS, a row written after the clone included" || fail "read on the standby: $w"
w=$(sb_pg -c 'insert into repl_probe values (3)' 2>&1)
case $w in *"read-only transaction"*) pass "standby refuses a write (read-only)" ;; *) fail "write on the standby: $w" ;; esac
w=$(sb grep -E '^primary_(conninfo|slot_name)' $PGDATA_PATH/postgresql.auto.conf 2>&1)
case $w in
    *password=*) fail "primary_conninfo holds a password" ;;
    *"passfile=''/run/gm-replication/pgpass''"*"primary_slot_name = 'standby'"*) pass "primary_conninfo names the password file, no password; primary_slot_name standby" ;;
    *) fail "the standby's postgresql.auto.conf: $w" ;;
esac
w=$(sb sh -c "test -e $PGDATA_PATH/standby.signal && echo yes" 2>&1)
[ "$w" = yes ] && pass "standby.signal written by the clone" || fail "no standby.signal"
w=$(sb_pg -c "select count(*) from pg_roles where rolname in ('dba', 'monitoring', 'gm_check', 'replicator')" 2>&1)
[ "$w" = 4 ] && pass "standby holds the primary's roles (dba, monitoring, gm_check, replicator)" || fail "the standby's roles: $w"
w=$(docker exec -i "$SB" /usr/local/lib/gm/check-psql -d postgres -XAtc 'select current_user' 2>&1)
[ "$w" = gm_check ] && pass "standby: gm_check through check-psql (the primary's role and password)" || fail "check-psql on the standby: $w"
m=$(sb stat -c '%a %U:%G' /usr/local/lib/gm/clone-standby)
[ "$m" = "700 root:root" ] && pass "clone-standby root only ($m)" || fail "clone-standby mode: $m"
info "the standby replaced by a new container"
docker service update --force -d "$SERVICE5" >/dev/null 2>&1
SB2=$(wait_healthy "$SB" "$SERVICE5") && SB=$SB2 && pass "standby healthy in a new container ($SB)" || fail "standby not back"
i=0
while [ "$i" -lt 60 ] && [ "$(rec_pg -c "select state from pg_stat_replication where application_name = 'standby'" 2>/dev/null)" != streaming ]; do sleep 1; i=$((i + 1)); done
w=$(rec_pg -c "select state from pg_stat_replication where application_name = 'standby'" 2>&1)
[ "$w" = streaming ] && pass "the new standby container streams again (its password file rewritten at start)" || fail "after the replacement: $w"
w=$(docker service logs "$SERVICE5" 2>&1 | grep -c "standby of rec (standby.signal): the GM's roles come from the primary")
[ "$w" -ge 1 ] && pass "the standby's start skips the single-user roles step" || fail "standby start-up line: $w"
# The hand-over snapshot with a standby: its temporary slot goes, the
# standby's stays (both nodes snapshot their pgdata).
docker exec "$REC" /usr/local/sbin/gm-snapshot-db > "$tmp/rec-pgdata.tar" 2> "$tmp/rec-snapshot.err"; rc=$?
[ "$rc" -eq 0 ] && pass "rec: gm-snapshot-db with a standby attached, exit 0" || fail "rec's snapshot: exit $rc: $(cat "$tmp/rec-snapshot.err")"
w=$(rec_pg -c "select string_agg(slot_name, ',' order by slot_name) from pg_replication_slots" 2>&1)
[ "$w" = standby ] && pass "rec: after the snapshot, only the standby's slot (gm_snapshot removed)" || fail "rec's slots after the snapshot: $w"
docker exec "$SB" /usr/local/sbin/gm-snapshot-db > "$tmp/sb-pgdata.tar" 2> "$tmp/sb-snapshot.err"; rc=$?
[ "$rc" -eq 0 ] && pass "standby: gm-snapshot-db exit 0 ($(wc -c < "$tmp/sb-pgdata.tar") bytes)" || fail "the standby's snapshot: exit $rc: $(cat "$tmp/sb-snapshot.err")"
w=$(sb_pg -c "select count(*) from pg_replication_slots" 2>&1)
[ "$w" = 0 ] && pass "standby: no slot left after its snapshot" || fail "the standby's slots: $w"
for node in REC SB; do
    eval "cid=\$$node"
    n=$(docker exec -e PW="$REPL_PASSWORD" "$cid" sh -c 'grep -rlF -e "$PW" /var/log/postgresql | wc -l' 2>&1)
    [ "$n" = 0 ] && pass "$node's log holds no replication password" || fail "$node's log holds the replication password ($n file(s))"
done

# --- v0.5: clone-standby's restore mode (chunk 28; capture W2-g item 3) ------------------
# As a restart from the hand-over snapshot finds it: the standby's restored
# data directory holding its own settings, no slot of its name on its
# primary. Each clone below runs with its postgres stopped and the slot gone.
AUTO=$PGDATA_PATH/postgresql.auto.conf
reclone() {  # reclone [--restore]: rc in $tmp/reclone.rc, output in $tmp/reclone.{out,err}
    docker exec "$SB" sh -c '/command/s6-svc -d /run/service/postgres && /command/s6-svwait -d -t 120000 /run/service/postgres' >/dev/null 2>&1
    k=0
    while [ "$k" -lt 30 ] && [ "$(rec_pg -c "select count(*) from pg_replication_slots where slot_name = 'standby' and active" 2>/dev/null)" != 0 ]; do sleep 1; k=$((k + 1)); done
    rec_pg -c "select pg_drop_replication_slot('standby')" >/dev/null 2>&1
    docker exec "$SB" /usr/local/lib/gm/clone-standby "$@" > "$tmp/reclone.out" 2> "$tmp/reclone.err"
    echo $? > "$tmp/reclone.rc"
}
sb_streams() {  # sb_streams <row value>: rec's sender streaming and the row read on the standby
    k=0
    while [ "$k" -lt 60 ] && [ "$(rec_pg -c "select state from pg_stat_replication where application_name = 'standby'" 2>/dev/null)" != streaming ]; do sleep 1; k=$((k + 1)); done
    rec_pg -c "insert into repl_probe values ($1)" >/dev/null 2>&1
    k=0
    while [ "$k" -lt 30 ] && [ "$(sb_pg -c "select count(*) from repl_probe where i = $1" 2>/dev/null)" != 1 ]; do sleep 1; k=$((k + 1)); done
    printf '%s %s' "$(rec_pg -c "select r.state || '/' || s.slot_name || '/' || s.active from pg_stat_replication r join pg_replication_slots s on s.active_pid = r.pid where r.application_name = 'standby'" 2>&1)" \
        "$(sb_pg -c "select count(*) from repl_probe where i = $1" 2>&1)"
}
w=$(docker exec "$SB" /usr/local/lib/gm/clone-standby --bogus 2>&1; echo "rc=$?")
case $w in *"usage: clone-standby [--restore]"*"rc=2") pass "clone-standby: an unknown argument a usage error (exit 2)" ;; *) fail "clone-standby --bogus: $w" ;; esac
docker exec -u postgres "$SB" sh -c "printf '%s\n' \"statement_timeout = '7min'\" >> $AUTO" \
    && pass "a setting written into the standby's postgresql.auto.conf (statement_timeout = '7min')" || fail "writing into the standby's postgresql.auto.conf"
reclone --restore
rc=$(cat "$tmp/reclone.rc")
[ "$rc" = 0 ] && pass "clone-standby --restore exit 0 ($(tr '\n' ';' < "$tmp/reclone.out"))" || fail "clone-standby --restore: exit $rc: $(cat "$tmp/reclone.err")"
w=$(grep -c "saved\|put back" "$tmp/reclone.out")
[ "$w" = 2 ] && pass "the restore mode saved the standby's postgresql.auto.conf and put it back" || fail "restore mode's lines: $(cat "$tmp/reclone.out")"
w=$(sb_pg -c 'show statement_timeout' 2>&1)
[ "$w" = 7min ] && pass "the setting kept across the clone (statement_timeout $w)" || fail "statement_timeout after --restore: $w"
m=$(sb stat -c '%a %U:%G' "$AUTO" 2>&1)
[ "$m" = "600 postgres:postgres" ] && pass "postgresql.auto.conf put back postgres 0600" || fail "postgresql.auto.conf: $m"
w=$(sb grep -E '^primary_(conninfo|slot_name)' "$AUTO" 2>&1)
case $w in
    *password=*) fail "primary_conninfo holds a password after --restore" ;;
    *"passfile=''/run/gm-replication/pgpass''"*"primary_slot_name = 'standby'"*) pass "after --restore, primary_conninfo names the password file, primary_slot_name standby" ;;
    *) fail "the standby's postgresql.auto.conf after --restore: $w" ;;
esac
w=$(sb_streams 4)
[ "$w" = "streaming/standby/true 1" ] && pass "after --restore: rec's sender streaming from the slot standby, a row written on rec read on the standby ($w)" || fail "after --restore: $w"
w=$(sb_pg -c 'select pg_is_in_recovery()' 2>&1)
[ "$w" = t ] && pass "after --restore: the standby in recovery" || fail "after --restore, in recovery: $w"
info "clone-standby's default mode, unchanged"
reclone
rc=$(cat "$tmp/reclone.rc")
[ "$rc" = 0 ] && pass "clone-standby (no argument) exit 0" || fail "clone-standby: exit $rc: $(cat "$tmp/reclone.err")"
w=$(sb_pg -c 'show statement_timeout' 2>&1)
w2=$(sb grep -c statement_timeout "$AUTO" 2>&1)
[ "$w" = 0 ] && [ "$w2" = 0 ] && pass "the default mode keeps nothing of the standby's own postgresql.auto.conf (statement_timeout $w)" || fail "default mode: statement_timeout $w, $w2 line(s)"
case $(cat "$tmp/reclone.out") in *"saved"*|*"put back"*) fail "the default mode saved or put back a file" ;; *) pass "the default mode saves nothing" ;; esac
w=$(sb_streams 5)
[ "$w" = "streaming/standby/true 1" ] && pass "after the default clone: streaming, a row read on the standby ($w)" || fail "after the default clone: $w"

# --- v0.5: WAL archiving to the vault (chunk 3b) ------------------------------------------
vault() { docker exec -i "$VAULT" "$@"; }
shipment() {  # shipment <id> <status>: the stand-in's record of that answer, as key=value
    vault cat /srv/vault/shipments.ndjson 2>/dev/null | python3 -c 'import json, sys
for line in sys.stdin:
    r = json.loads(line)
    if r.get("id") == sys.argv[1] and str(r.get("status")) == sys.argv[2]:
        print(" ".join(f"{k}={r[k]}" for k in sorted(r)))' "$1" "$2"
}
archiver() { rec_pg -c "select coalesce(last_archived_wal, '-') || ' ' || failed_count || ' ' || coalesce(last_failed_wal, '-') from pg_stat_archiver"; }
w=$(rec_pg -c "select current_setting('archive_mode') || '|' || current_setting('archive_command') || '|' || current_setting('archive_timeout')" 2>&1)
[ "$w" = "on|vault-post wal %f %p|1h" ] && pass "rec's archiving from the seed ($w)" || fail "archiving settings: $w"
w=$(rec sh -c 'stat -c "%a %U" /run/gm-vault/target /run/gm-vault/credential; cat /run/gm-vault/target' | tr '\n' ' ')
[ "$w" = "600 postgres 600 postgres vault:8080 " ] && pass "rec: vault-post's target and credential under /run/gm-vault, postgres 0600" || fail "/run/gm-vault: $w"
check "player cannot read the vault's credential" sh -c "! docker exec $CLIENT ssh $SSH_OPTS player@rec cat /run/gm-vault/credential"
switch_wal() { rec_pg -c "insert into repl_probe select g from generate_series(1, 1000) g; select pg_walfile_name(pg_switch_wal())" 2>/dev/null | tail -n 1; }
wait_archived() {  # wait_archived <segment> <seconds>
    k=0
    while [ "$k" -lt "$2" ]; do
        case $(archiver 2>/dev/null) in "$1 "*) return 0 ;; esac
        sleep 2; k=$((k + 2))
    done
    return 1
}
SEG=$(switch_wal)
wait_archived "$SEG" 90 && pass "a switched segment archived ($SEG; pg_stat_archiver: $(archiver))" || fail "segment $SEG not archived: $(archiver)"
w=$(shipment "$SEG" 201)
today=$(date -u +%Y-%m-%d)
case " $w " in
    *" credential_ok=True from=$today id=$SEG method=POST name=$SEG path=/shipments received=16777216 rows=1 source=rec status=201 to=$today type=wal "*)
        pass "the vault received it whole: POST /shipments, its headers, the credential ($w)" ;;
    *) fail "the vault's record of $SEG: [$w]" ;;
esac
vault sh -c 'echo refuse > /srv/vault/mode'
before=$(archiver | cut -d' ' -f2)
SEG2=$(switch_wal)
k=0
while [ "$k" -lt 60 ]; do
    set -- $(archiver 2>/dev/null)
    [ "${2:-0}" -gt "$before" ] && [ "${3:-}" = "$SEG2" ] && break
    sleep 2; k=$((k + 2))
done
w=$(archiver)
case $w in "$SEG "*" $SEG2") pass "a refusal fails honestly: $SEG2 not archived, failed_count up ($w)" ;; *) fail "after a refusal: $w" ;; esac
check "the refused segment is kept (archive_status/$SEG2.ready)" docker exec "$REC" test -e "$PGDATA_PATH/pg_wal/archive_status/$SEG2.ready"
n=$(rec_log | grep -c "vault-post: wal $SEG2: the vault at vault:8080 refused it: 503")
[ "$n" -ge 1 ] && pass "vault-post's reason in the server log ($n line(s): refused it: 503)" || fail "no refusal line in the log"
vault sh -c 'echo short > /srv/vault/mode'
k=0
while [ "$k" -lt 120 ] && [ "$(rec_log | grep -c "vault-post: wal $SEG2: the vault received 16777215 of 16777216 bytes")" = 0 ]; do sleep 2; k=$((k + 2)); done
n=$(rec_log | grep -c "vault-post: wal $SEG2: the vault received 16777215 of 16777216 bytes")
[ "$n" -ge 1 ] && pass "a receipt short of the bytes sent fails too (the reason in the log)" || fail "no short-receipt line"
case $(archiver) in "$SEG "*) pass "still not archived after the short receipt" ;; *) fail "archived on a short receipt: $(archiver)" ;; esac
vault sh -c 'echo accept > /srv/vault/mode'
wait_archived "$SEG2" 150 && pass "the archiver retries and ships $SEG2 once the vault accepts ($(archiver))" || fail "$SEG2 not shipped on the retry: $(archiver)"
w=$(docker exec -u postgres "$J" sh -c 'vault-post wal x /etc/hostname; echo "rc=$?"' 2>&1 | tr '\n' ' ')
# docker exec relays stdout and stderr apart: the message and "rc=" come in
# either order
case $w in *"no vault configured"*"rc=1 "*|*"rc=1 "*"no vault configured"*) pass "vault-post with no vault: exit 1, no vault configured" ;; *) fail "vault-post on db2: $w" ;; esac
w=$(docker exec -u postgres "$REC" sh -c 'vault-post nightly x; echo "rc=$?"' 2>&1 | tr '\n' ' ')
case $w in *"rc=2 "*) pass "vault-post refuses a bad usage (exit 2)" ;; *) fail "vault-post usage: $w" ;; esac
m=$(rec stat -c '%a %U:%G' /usr/local/bin/vault-post)
[ "$m" = "755 root:root" ] && pass "vault-post root-owned 0755, on PATH ($m)" || fail "vault-post mode: $m"

# --- v0.5: the nightly base backup, moved to the next minute (chunk 3b) ----------------------
now=$(date -u +%s)
[ $((now % 60)) -gt 30 ] && now=$((now + 60))
at=$((now + 60))
M=$(date -u -d "@$at" +%-M); H=$(date -u -d "@$at" +%-H)
sed "s/^30 3 \* \* \* /$M $H * * * /" "$HERE/fixtures/crontab-v05" | docker exec -i "$REC" crontab -u postgres - \
    && pass "rec: the base-backup job moved to $H:$(printf %02d "$M") UTC" || fail "moving the base-backup job"
NAME="rec-$(date -u -d "@$at" +%Y%m%dT%H%MZ)"
k=0
while [ "$k" -lt 240 ] && [ -z "$(shipment "$NAME" 201)" ]; do sleep 3; k=$((k + 3)); done
w=$(shipment "$NAME" 201)
case " $w " in
    *" credential_ok=True "*" name=$NAME "*" rows=1 source=rec status=201 "*" type=basebackup "*) pass "the base backup posted as type basebackup ($w)" ;;
    *) fail "no base backup shipment $NAME: [$w]" ;;
esac
size=$(printf '%s\n' "$w" | sed -n 's/.* received=\([0-9]*\) .*/\1/p')
[ "${size:-0}" -gt 1000000 ] && pass "posted whole: $size bytes" || fail "base backup size: $size"
w=$(rec grep -c "vault-post: basebackup $NAME shipped" /var/log/postgresql/cron/basebackup.log 2>&1)
[ "$w" = 1 ] && pass "the job's log (cron/basebackup.log) records the receipt" || fail "basebackup.log: $w"
while [ "$(date -u +%s)" -lt $((at + 75)) ]; do sleep 5; done
n=$(vault cat /srv/vault/shipments.ndjson | grep -c '"type":"basebackup"')
[ "$n" = 1 ] && pass "posted once: one base backup in the vault after its minute" || fail "base backups in the vault: $n"

# --- v0.4: footprint at rest of the jobs (chunk 4b) ----------------------------------------
cpid=$(j pgrep -o -x cron)
lpid=$(jsql "select pid from pg_stat_activity where backend_type = 'pg_cron launcher'")
info "db2 at rest: cron RSS $(j ps -o rss= -p "$cpid" | tr -d ' ')K, pg_cron launcher RSS $(j ps -o rss= -p "$lpid" | tr -d ' ')K"

# --- hardening ---------------------------------------------------------------------
check "root filesystem is read-only" sh -c "[ \"\$(docker inspect -f '{{.HostConfig.ReadonlyRootfs}}' $C)\" = true ]"
check "root cannot write /usr/local/sbin" sh -c "! docker exec $C touch /usr/local/sbin/x"
check "player cannot write the validator" sh -c "! docker exec $CLIENT ssh $SSH_OPTS player@db 'echo x >> /opt/gm/validator/validate.sh'"
check "player cannot write the envelope file" sh -c "! docker exec $CLIENT ssh $SSH_OPTS player@db 'echo x >> /opt/gm/protected/envelopes.conf'"
check "player cannot read the dba_password secret file" sh -c "! docker exec $CLIENT ssh $SSH_OPTS player@db cat /opt/gm/secrets/dba_password"
caps=$(docker inspect -f '{{.HostConfig.CapDrop}} {{.HostConfig.CapAdd}}' "$C")
info "capabilities: $caps"
case $caps in "[ALL]"*) pass "cap_drop ALL" ;; *) fail "cap_drop: $caps" ;; esac
mnt=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/run"}}{{.Type}}{{end}}{{end}}' "$C")
[ "$mnt" = volume ] && pass "/run is a named volume (fallback a)" || fail "/run mount: $mnt"
info "footprint at rest: db $(docker stats --no-stream --format '{{.MemUsage}}, CPU {{.CPUPerc}}' "$C"); db2 (cron, pg_cron) $(docker stats --no-stream --format '{{.MemUsage}}, CPU {{.CPUPerc}}' "$J")"
info "footprint at rest (v0.5): rec (TLS, pgaudit, the option) $(docker stats --no-stream --format '{{.MemUsage}}, CPU {{.CPUPerc}}' "$REC"); pdb (no-access) $(docker stats --no-stream --format '{{.MemUsage}}, CPU {{.CPUPerc}}' "$PDB"); standby $(docker stats --no-stream --format '{{.MemUsage}}, CPU {{.CPUPerc}}' "$SB"); rec's pgdata $(rec du -sh $PGDATA_PATH | cut -f1) (pg_wal $(rec du -sh $PGDATA_PATH/pg_wal | cut -f1)), its log $(rec du -sh /var/log/postgresql | cut -f1); standby's pgdata $(sb du -sh $PGDATA_PATH | cut -f1)"
[ -n "$MDB" ] && info "footprint at rest (v1.1): mdb (the managed mode, pg_cron preloaded) $(docker stats --no-stream --format '{{.MemUsage}}, CPU {{.CPUPerc}}' "$MDB")"

# --- v1.2: the players' standby build, gm-pg-basebackup (chunk 18) -----------------
# capture §18.2: refusals stop nothing; on a single-engine image, db2 (the option
# standby_build) rebuilt by player from db, a streaming standby with its slot.
pid_of() { docker exec "$1" head -n 1 "$PGDATA_PATH/postmaster.pid" 2>/dev/null; }
bb() {  # bb <host> <arguments>: player's sudo gm-pg-basebackup there; $out, $rc
    out=$(docker exec -i "$CLIENT" timeout 300 ssh $SSH_OPTS "player@$1" "sudo -n gm-pg-basebackup $2" 2>&1); rc=$?
}
bb_refused() {  # bb_refused <description> <host> <container> <arguments> <fragment>
    before=$(pid_of "$3")
    bb "$2" "$4"
    after=$(pid_of "$3")
    case $rc:$out in
        2:*"$5"*)
            if [ -n "$before" ] && [ "$before" = "$after" ] && docker exec "$3" pg_isready -q -h /run/postgresql -p 5432; then
                pass "$1: exit 2, nothing stopped ($(printf '%s' "$out" | cut -c1-110))"
            else
                fail "$1: refused, but the server changed (postmaster $before, then $after)"
            fi ;;
        *) fail "$1: exit $rc: $out" ;;
    esac
}
m=$(gm stat -c '%a %U:%G' /usr/local/sbin/gm-pg-basebackup 2>&1)
[ "$m" = "755 root:root" ] && pass "gm-pg-basebackup root-owned, read-only ($m)" || fail "gm-pg-basebackup's mode: $m"
bb_refused "db, without the option standby_build" db "$C" "-h db2 -X stream -R" \
    "not one the scenario marks for a standby build (option standby_build)"
if [ -n "$PAIR" ]; then
    bb_refused "db2 on the pair image" db2 "$J" "-h db -X stream -R" "carries two engines ($PAIR beside its engine)"
    bb_refused "the GM's standby on the pair image" standby "$SB" "-h rec -X stream -R" "carries two engines"
else
    bb_refused "the GM's standby (GM_STANDBY_OF)" standby "$SB" "-h rec -X stream -R" "the game master's standby of rec"
    for a in "-D /tmp/x" "-F t" "-T /a=/b" "--waldir=/tmp/w" "-t server:/tmp/b" "-z" "-Z 5" "--incremental=/tmp/m" \
             "--no-manifest" "--manifest-checksums=none" "--manifest-force-encode" "-Pv" "-X tar" "-c slow" "-r 5G" "-h"; do
        bb_refused "db2: $a refused" db2 "$J" "-h db $a" "-D $PGDATA_PATH -F p. Allowed options:"
    done
    for kw in passfile=/tmp/p service=x sslrootcert=/tmp/r sslcert=/tmp/c sslkey=/tmp/k sslcrl=/tmp/l \
              dbname=postgres options=-cfsync=off krbsrvname=x; do
        bb_refused "db2: -d with $kw refused" db2 "$J" "-d 'host=db $kw'" "the keyword ${kw%%=*} is not allowed"
    done
    bb_refused "db2: -d with a URI refused" db2 "$J" "-d 'postgresql://db/postgres?passfile=/tmp/p'" "a URI is not allowed"
    # The primary's side, the players': a replication role made as dba, its
    # pg_hba.conf line in the writable /etc/postgresql, a reload.
    REPL18_PW="R18$(head -c 8 /dev/urandom | od -An -tx1 | tr -d ' \n')"
    w=$(pssh "psql -X -q -v ON_ERROR_STOP=1 -c \"create role repl18 login replication password '$REPL18_PW'\" && printf 'host replication repl18 all scram-sha-256\n' >> /etc/postgresql/pg_hba.conf && sudo -n gm-reload-db" 2>&1) \
        && pass "db: the replication role repl18 made as dba, its pg_hba.conf line, a reload" || fail "db's replication role: $w"
    pg_q 'create table c18_probe (i int); insert into c18_probe values (1)' >/dev/null 2>&1 || fail "c18_probe on db"
    # A standby's max_* settings at least its primary's, or recovery stops at
    # start (the wrapper's exit 1): the players' part, done as player on db2.
    w=$(pg_q "select string_agg(name || ' = ' || setting, E'\n' order by name) from pg_settings where name in ('max_connections', 'max_worker_processes', 'max_wal_senders', 'max_prepared_transactions', 'max_locks_per_transaction')" 2>&1)
    printf '# stack test (chunk 18): as on db, the primary\n%s\n' "$w" | pssh2 "cat >> /etc/postgresql/postgresql.conf" \
        && pass "player: db2's max_* settings set to db's ($(printf '%s' "$w" | tr '\n' ';'))" || fail "db2's settings: $w"
    J0=$J
    jpid=$(pid_of "$J")
    CONN18="-d 'host=db user=repl18 password=$REPL18_PW application_name=db2'"
    t0=$(date +%s)
    bb db2 "$CONN18 -X stream -C -S db2_c18 -R -c fast -w"
    info "MEASURE standby-build ${ENGINE}: $(( $(date +%s) - t0 ))s from the wrapper's start to the standby answering"
    case $rc:$out in
        0:*"started from the copy, in recovery (a standby)"*) pass "player: sudo gm-pg-basebackup -X stream -C -S db2_c18 -R, exit 0, in recovery" ;;
        *) fail "the standby build: exit $rc: $out" ;;
    esac
    [ "$(pid_of "$J")" != "$jpid" ] && [ "$(db_container "$SERVICE2")" = "$J0" ] \
        && pass "db2: a new postmaster in the same container" || fail "db2 after the build: postmaster $(pid_of "$J"), container $(db_container "$SERVICE2")"
    stream18() {  # db's sender to db2 from the slot db2_c18, and a row read on db2
        k=0
        while [ "$k" -lt 60 ] && [ "$(pg_q "select count(*) from pg_stat_replication r join pg_replication_slots s on s.active_pid = r.pid where s.slot_name = 'db2_c18' and r.state = 'streaming'" 2>/dev/null)" != 1 ]; do sleep 1; k=$((k + 1)); done
        pg_q "insert into c18_probe values ($1)" >/dev/null 2>&1
        k=0
        while [ "$k" -lt 30 ] && [ "$(jsql "select count(*) from c18_probe where i = $1" 2>/dev/null)" != 1 ]; do sleep 1; k=$((k + 1)); done
        printf '%s %s %s' "$(pg_q "select r.application_name || '/' || r.state || '/' || s.slot_name || '/' || s.active from pg_stat_replication r join pg_replication_slots s on s.active_pid = r.pid where s.slot_name = 'db2_c18'" 2>&1)" \
            "$(jsql "select pg_is_in_recovery()" 2>&1)" "$(jsql "select count(*) from c18_probe where i = $1" 2>&1)"
    }
    w=$(stream18 2)
    [ "$w" = "db2/streaming/db2_c18/true t 1" ] && pass "db2 in recovery, db's sender streaming from the active slot db2_c18, a row written on db read on db2 ($w)" \
        || fail "db2 streaming: $w"
    w=$(j sh -c "test -e $PGDATA_PATH/standby.signal && grep -c '^primary_conninfo' $PGDATA_PATH/postgresql.auto.conf; stat -c '%a %U' $PGDATA_PATH" 2>&1 | tr '\n' ' ')
    [ "$w" = "1 700 postgres " ] && pass "db2: standby.signal and primary_conninfo written by -R, the data directory postgres 0700" || fail "db2's data directory: $w"
    w=$(docker exec -i "$J" /usr/local/lib/gm/check-psql -d postgres -XAtc 'select current_user' 2>&1)
    [ "$w" = gm_check ] && pass "db2, the built standby: gm_check through check-psql (db's role)" || fail "check-psql on the built standby: $w"
    w=$(docker inspect -f '{{.State.Health.Status}}' "$J" 2>&1)
    [ "$w" = healthy ] && pass "db2 healthy after the build" || fail "db2's health after the build: $w"
    # A failed copy leaves the node down; a good rerun brings it back.
    bb db2 "-h nosuchhost -U repl18 -w -X stream -S db2_c18 -R"
    w=$(j sh -c "ls -A $PGDATA_PATH | wc -l" 2>&1)
    case $rc:$out in
        1:*"pg_basebackup failed"*"left down"*)
            if ! docker exec "$J" pg_isready -q -h /run/postgresql -p 5432 && [ "$w" = 0 ]; then
                pass "a wrong host: exit 1, db2 left down with an empty data directory"
            else
                fail "a wrong host: db2 not down and empty ($w entries)"
            fi ;;
        *) fail "a wrong host: exit $rc: $out" ;;
    esac
    w=$(docker inspect -f '{{.State.Health.Status}}' "$J" 2>&1)
    [ "$w" = healthy ] && [ "$(db_container "$SERVICE2")" = "$J0" ] && pass "db2 down: the container stays, healthy (PostgreSQL was ready once)" || fail "db2 down: health $w"
    bb db2 "$CONN18 -X stream -S db2_c18 -R"
    case $rc:$out in
        0:*"in recovery (a standby)"*) pass "the rerun on the existing slot: exit 0, in recovery" ;;
        *) fail "the rerun: exit $rc: $out" ;;
    esac
    w=$(stream18 3)
    [ "$w" = "db2/streaming/db2_c18/true t 1" ] && pass "after the rerun: streaming from db2_c18 again, a new row read on db2 ($w)" || fail "after the rerun: $w"
    w=$(docker exec -i "$J" /usr/local/lib/gm/check-psql -d postgres -XAtc 'select current_user' 2>&1)
    [ "$w" = gm_check ] && pass "after the rerun: check-psql works on db2" || fail "check-psql after the rerun: $w"
fi

# --- v1.2: the pair image, the players' upgrade in place (chunk 10) ----------------
if [ -n "$PAIR" ]; then
    info "the pair image: upgrading db from $ENGINE to $PAIR through the wrappers"
    up() {  # up <command>: player's sudo; output in $out, status in $rc
        out=$(pssh "sudo -n $1" 2>&1); rc=$?
    }
    up gm-pg-switch
    [ "$rc" -eq 0 ] && [ "$out" = "active=$ENGINE engines=$ENGINE,$PAIR service=up" ] \
        && pass "gm-pg-switch: $out" || fail "gm-pg-switch status: exit $rc: $out"
    w=$(gm sh -c "stat -c '%a %U:%G' /var/lib/postgresql /var/lib/postgresql/$ENGINE/data /var/lib/postgresql/$PAIR/data | tr '\n' ' '; ls -A /var/lib/postgresql/$PAIR/data | wc -l; test -e /var/lib/gm-state/pg-active && echo pg-active" 2>&1)
    [ "$w" = "755 postgres:postgres 700 postgres:postgres 700 postgres:postgres 0" ] \
        && pass "the volume's layout at hand-over: home, $ENGINE/data, $PAIR/data empty, no pg-active ($w)" || fail "the pair's layout: $w"
    # Outside the pair's directories, refused with their names (access model 7)
    for cmd in "gm-pg-upgrade initdb -D /tmp/x" "gm-pg-upgrade initdb -X /tmp/w" "gm-pg-upgrade initdb -c fsync=off" \
               "gm-pg-upgrade pg_upgrade -d /tmp/x" "gm-pg-upgrade pg_upgrade -o -cfoo=1" "gm-pg-upgrade pg_upgrade --socketdir=/tmp" \
               "gm-pg-upgrade rm -rf /" "gm-pg-switch /tmp" "gm-pg-switch 15"; do
        up "$cmd"
        case $rc:$out in
            2:*"/var/lib/postgresql/$ENGINE/data"*"/var/lib/postgresql/$PAIR/data"*|2:"gm-pg-switch: "*"not one of this node's engines: off, $ENGINE or $PAIR")
                pass "sudo $cmd refused, naming the allowed (exit 2)" ;;
            *) fail "sudo $cmd: exit $rc: $out" ;;
        esac
    done
    up "gm-pg-switch $PAIR"
    [ "$rc" -eq 2 ] && pass "gm-pg-switch $PAIR refused while $PAIR/data holds no cluster ($out)" || fail "switch to an empty cluster: exit $rc: $out"
    check "the players have no sudo -u postgres" sh -c "! docker exec $CLIENT ssh $SSH_OPTS player@db sudo -n -u postgres /usr/local/sbin/gm-pg-upgrade discard"
    # The checksum trap: 19's initdb turns checksums on, 13's cluster has none
    up "gm-pg-upgrade initdb"
    [ "$rc" -eq 0 ] && pass "gm-pg-upgrade initdb with initdb's defaults (exit 0)" || fail "initdb: exit $rc: $out"
    up "gm-pg-upgrade initdb"
    [ "$rc" -eq 2 ] && pass "a second initdb refused: $PAIR/data is not empty" || fail "second initdb: exit $rc: $out"
    up "gm-pg-upgrade pg_upgrade --check"
    case $rc:$out in
        1:*checksum*|1:*encoding*|1:*locale*)
            pass "pg_upgrade --check fails on the new cluster's shape (exit 1: $(printf '%s\n' "$out" | grep -i -m 1 -e checksum -e encoding -e locale))" ;;
        *) fail "pg_upgrade --check with checksums on: exit $rc: $(printf '%s' "$out" | tail -n 5)" ;;
    esac
    up "gm-pg-upgrade discard"
    w=$(gm sh -c "ls -A /var/lib/postgresql/$PAIR/data | wc -l" 2>&1)
    [ "$rc" -eq 0 ] && [ "$w" = 0 ] && pass "gm-pg-upgrade discard empties $PAIR/data ($out)" || fail "discard: exit $rc: $out [$w]"
    up "gm-pg-upgrade initdb --no-data-checksums --encoding=UTF8 --locale=C.UTF-8"
    [ "$rc" -eq 0 ] && pass "gm-pg-upgrade initdb matching the old cluster (no checksums, UTF8, C.UTF-8)" || fail "initdb: exit $rc: $out"
    w=$(gm sh -c "ls /var/lib/postgresql/$PAIR/data/postgresql.conf /var/lib/postgresql/$PAIR/data/pg_hba.conf 2>/dev/null | wc -l; stat -c '%U' /var/lib/postgresql/$PAIR/data/PG_VERSION; cat /var/lib/postgresql/$PAIR/data/PG_VERSION" | tr '\n' ' ')
    [ "$w" = "0 postgres $PAIR " ] && pass "the new cluster is postgres's, PostgreSQL $PAIR, without initdb's configuration files ($w)" || fail "the new cluster: $w"
    t0=$(date +%s%N)
    up "gm-pg-upgrade pg_upgrade --check"
    t1=$(date +%s%N)
    logdir=$(printf '%s\n' "$out" | sed -n 's/^gm-pg-upgrade: pg_upgrade exit 0; its output: //p')
    case $out in
        *"Clusters are compatible"*) [ "$rc" -eq 0 ] && [ -n "$logdir" ] \
            && pass "pg_upgrade --check against the live $ENGINE server: compatible ($logdir)" || fail "pg_upgrade --check: exit $rc: $out" ;;
        *) fail "pg_upgrade --check: exit $rc: $(printf '%s' "$out" | tail -n 8)" ;;
    esac
    echo "MEASURE pair-upgrade check_seconds=$(( (t1 - t0) / 1000000 ))e-3"
    w=$(pssh "find '$logdir' -type f | head -n 20 | xargs cat | wc -c" 2>&1)
    v=$(gm stat -c '%a %U:%G' /var/log/postgresql/pg_upgrade "$logdir" 2>&1 | tr '\n' ' ')
    [ "${w:-0}" -gt 0 ] 2>/dev/null && [ "$v" = "2750 postgres:pgconf 2750 postgres:pgconf " ] \
        && pass "pg_upgrade's output kept for the players' group, readable by player ($w bytes; $v)" || fail "pg_upgrade's output: [$w] [$v]"
    check "pg_upgrade_output.d not left in the new cluster (no --retain)" gm test ! -e "/var/lib/postgresql/$PAIR/data/pg_upgrade_output.d"
    # The outage: off, pg_upgrade --link, the switch to the pair
    info "pgdata before the upgrade: $(gm du -sh /var/lib/postgresql/$ENGINE/data | cut -f1)"
    t0=$(date +%s%N)
    up "gm-pg-switch off"
    t1=$(date +%s%N)
    [ "$rc" -eq 0 ] && pass "gm-pg-switch off: the service down ($(printf '%s' "$out" | tail -n 1))" || fail "switch off: exit $rc: $out"
    up "gm-pg-upgrade pg_upgrade --link --jobs 2"
    t2=$(date +%s%N)
    logdir=$(printf '%s\n' "$out" | sed -n 's/^gm-pg-upgrade: pg_upgrade exit [0-9]*; its output: //p')
    if [ "$rc" -eq 0 ] && [ -n "$logdir" ]; then
        pass "pg_upgrade --link through the wrapper (exit 0; $logdir)"
    else
        fail "pg_upgrade --link: exit $rc: $(printf '%s' "$out" | tail -n 8)"
        [ -z "$logdir" ] || gm sh -c "for f in \$(find '$logdir' -name '*.log'); do echo \"== \$f\"; tail -n 15 \"\$f\"; done" 2>&1 | cut -c1-300
    fi
    up "gm-pg-switch $PAIR"
    t3=$(date +%s%N)
    [ "$rc" -eq 0 ] && pass "gm-pg-switch $PAIR: serving ($(printf '%s' "$out" | tail -n 1))" || fail "switch to $PAIR: exit $rc: $out"
    echo "MEASURE pair-upgrade stop_seconds=$(( (t1 - t0) / 1000000 ))e-3 link_seconds=$(( (t2 - t1) / 1000000 ))e-3 start_seconds=$(( (t3 - t2) / 1000000 ))e-3 outage_seconds=$(( (t3 - t0) / 1000000 ))e-3"
    pair_checks() {  # pair_checks <when>: the node serves the pair, with its data
        v=$(docker exec -e PGPASSWORD="$DBA_PASSWORD" "$CLIENT" psql -h db -U dba -d postgres -XAtc 'show server_version' 2>&1)
        case $v in "$PAIR".*) pass "$1: serves PostgreSQL $PAIR over TCP as dba ($v)" ;; *) fail "$1: server_version $v" ;; esac
        w=$(pssh "psql -XAtc 'select i from stack_test union all select i from snap_test'" 2>&1 | tr '\n' ' ')
        [ "$w" = "42 7 " ] && pass "$1: the data written on $ENGINE is there ($w)" || fail "$1: data: $w"
        w=$(gm sh -c 'echo $(cat /var/lib/gm-state/pg-active) $(cat /run/s6/container_environment/PG_MAJOR)' 2>&1)
        [ "$w" = "$PAIR $PAIR" ] && pass "$1: pg-active and s6's PG_MAJOR name $PAIR" || fail "$1: active cluster: $w"
        w=$(pssh "sh -lc 'command -v pg_ctl'" 2>&1)
        [ "$w" = "/usr/lib/postgresql/$PAIR/bin/pg_ctl" ] && pass "$1: player's PATH names $PAIR's tools" || fail "$1: player's PATH: $w"
        out=$(pssh sudo -n gm-validate 2>&1); rc=$?
        [ "$rc" -eq 0 ] && pass "$1: gm-validate green" || fail "$1: gm-validate: exit $rc: $out"
    }
    pair_checks "after the upgrade"
    up "gm-pg-upgrade discard"
    [ "$rc" -eq 2 ] && pass "discard refused while $PAIR is the active cluster" || fail "discard on the active cluster: exit $rc: $out"
    up "gm-pg-upgrade initdb"
    [ "$rc" -eq 2 ] && pass "initdb refused on the active, upgraded cluster" || fail "initdb on the upgraded cluster: exit $rc: $out"
    info "forcing a new container after the upgrade"
    docker service update --force --detach "$SERVICE" >/dev/null 2>&1
    if C2=$(wait_healthy "$C"); then
        pass "new container healthy after the upgrade ($C2)"
        C=$C2
    else
        fail "new container after the upgrade did not become healthy"
    fi
    pair_checks "in a new container"
    check "the new container's start names the active cluster $PAIR" sh -c "docker logs $C 2>&1 | grep -q 'pair image: engines $ENGINE and $PAIR under /var/lib/postgresql, the active cluster $PAIR'"
    w=$(gm_psql -d postgres -XAtc 'select current_user' 2>&1)
    [ "$w" = gm_check ] && pass "gm_check connects through check-psql on $PAIR" || fail "gm_check on $PAIR: $w"
    w=$(pg_q "select string_agg(b.rolname, ',' order by b.rolname) from pg_auth_members m join pg_roles b on b.oid = m.roleid join pg_roles r on r.oid = m.member where r.rolname = 'gm_check'" 2>&1)
    [ "$w" = "pg_monitor,pg_read_all_data,pg_use_reserved_connections" ] && pass "gm_check's memberships are $PAIR's ($w)" || fail "gm_check on $PAIR: $w"
    w=$(pg_q "show reserved_connections" 2>&1)
    [ "$w" = 2 ] && pass "the GM's reserve on $PAIR: reserved_connections 2" || fail "reserved_connections on $PAIR: $w"
fi

echo
if [ "$failures" -eq 0 ]; then
    echo "stack test: all checks passed"
    exit 0
fi
echo "stack test: $failures check(s) failed"
docker service logs --tail 40 "$SERVICE" 2>&1 || true
exit 1
