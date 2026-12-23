# PostgreSQL brick — GM notes

GM documentation of the `postgres` brick (`brick.yaml`, master spec 9.1;
required sections: spec D56). Never shipped to players. Brick version
0.9.0 (0.8.0 plus plpgsql_check in the engine-19 image and the option
`plpgsql`, v1.4: see "Option `plpgsql`"; 0.8.0 was 0.7.0 plus the managed
mode's way out, v1.3: see "Managed mode"; 0.7.0 was 0.6.0 serving engines 19 and 13, v1.2: see "Engines"; 0.6.0
was 0.5.1 plus the managed mode, v1.1), expected to evolve as games are
played.

## Purpose

A PostgreSQL database server on Debian 13 (trixie), with an SSH server
for the players, one image per engine (see "Engines"): the node's pin
names its engine, 19 by default, in the image
`127.0.0.1:5000/dbagm/postgres:0.9.0`, and 13 in
`127.0.0.1:5000/dbagm/postgres:0.9.0-pg13`. It
fills the role `database`: the node the players audit, holding the
scenario's data and its planted faults. The GM picks it for every
database node of a scenario; in v0.2 it is still the only database
brick. The catalog faults are no longer all its own: those that do not
name it in `applies_to` apply to the monitoring bricks `prometheus` and
`grafana` (see "Supported faults" for the ones it hosts).

The image (19's; 13's differences in "Engine 13"):

- Debian 13 (`debian:13-slim`), PostgreSQL 19 server and client from the
  PGDG repository (`trixie-pgdg`, major version pinned by package name;
  19.0 at the 0.5.1 build, v0.6 spec D587; the build asserts the server,
  the client and libpq at 19 and no other major's server or client;
  `pg_stat_statements` ships with the server), pgBadger from the same
  repository (13.2 at the 0.2.0 build, 13.3 at the 0.5.1 build, its
  checkpoint section empty on 19: see "Logging" below), `openssh-server`, `sudo`, `nano`,
  `vim-tiny`, `less`, `procps`. About 265MB (pgCluu included, 0.5.0).
- From 0.5.0, pgCluu 5.0 from the same repository (G9: `pgcluu=5.0-1.pgdg13+1`,
  build argument `PG_CLUU_PACKAGE`, pinned exactly and checked at build;
  not Debian's 4.0, which does not collect from PostgreSQL 17 and later;
  pgCluu's notes stop at 18, and the stack test runs one collection and
  its report against 19 with no error, v0.6 G9.2), a
  report tool beside pgBadger (master spec 7.4, O225): run on demand by
  the players, never a daemon or a node of its own. Its report CGI
  (`/usr/lib/cgi-bin/pgcluu.cgi`) and Apache configuration
  (`/etc/apache2/conf-available/pgcluu.conf`) are deleted at build and
  asserted gone; no `sysstat`, so the collector runs with `--disable-sar
  --disable-pidstat`. It brings `libjs-jquery` and `libjs-underscore` for
  the report's own pages (G9: CVE-2026-27601 in underscore, a recursion
  in the browser's JavaScript, not reachable here). Cosmetic: every run
  prints `Duplicate specification "no-sysinfo!"`; `--help` exits 1.
- From 0.4.0, for jobs on the node (see "`pg_cron`" and "The cron
  daemon"): `postgresql-19-cron` from the same repository, pinned exactly
  (`1.6.8-1.pgdg13+3`, build argument `PG_CRON_PACKAGE`, checked at build;
  security preflight G5; `+3` is PGDG's only 19 build declaring `>>
  19~rc2`, v0.6 G9.2, CVE-2026-6460: not `+1` or `+2`), and Debian's
  `cron` (`3.0pl1-197` at the 0.4.0 build, unpinned, without recommends,
  so no mail transfer agent). Both
  sit idle unless the scenario uses them. They add Debian's group
  `crontab` (gid 997), so `pgconf` is gid 996 from 0.4.0 (997 before).
- From 0.9.0, `postgresql-19-plpgsql-check` from the same repository,
  pinned exactly (`2.12.1-1.pgdg13+1`, build argument
  `PLPGSQL_CHECK_PACKAGE`, checked at build with `dpkg-query`; G3 of
  v1.4, 2.11.1-1.pgdg13+1 the fallback), installed beside `pg_cron` and
  pgaudit in engine 19's image only, whatever the node's options (v1.4
  master spec 7.1, D902). Inert until a `CREATE EXTENSION`. Its
  argument is empty for engine 13 and for the 13-19 pair image, which
  carry none (the build asserts it absent). It adds no other package.
- s6-overlay 3.2.3.2 (x86_64), archives verified by SHA-256 at build.
- Generic: no scenario content and no host keys in the image.

## Placement

- **What gets installed**: a node of its own, from the brick's image. The
  image must be on the engine that runs the game: deployment never pulls
  it (`gmctl deploy` deploys with `--resolve-image never`).
- **Build**: the command `gmctl fit` and `gmctl deploy` print for the
  node's pin (`fit.build_command`, capture W1 §2.2), run from the
  catalog root with `--pull --no-cache`: for 19, `docker build --pull
  --no-cache -t 127.0.0.1:5000/dbagm/postgres:0.9.0 -t
  127.0.0.1:5000/dbagm/postgres:0.9.0-pg19 --build-arg ENGINE=19
  --build-arg ENGINE_SOURCE=pgdg --build-arg
  PG_AUDIT_PACKAGE=19.0-1.pgdg13+1 --build-arg
  PG_CLUU_PACKAGE=5.0-1.pgdg13+1 --build-arg
  PG_CRON_PACKAGE=1.6.8-1.pgdg13+3 --build-arg
  PLPGSQL_CHECK_PACKAGE=2.12.1-1.pgdg13+1 bricks/postgres` (the Dockerfile's
  defaults are 19's, so a bare `docker build` gives the same image); 13's
  in "Engine 13".
  (`--pull`: the base image's security updates, v1.1 G4; the 0.6.0 build
  of 2026-11-24 resolved Debian 13.8, `postgresql-19` `19.0-2.pgdg13+1`,
  OpenSSL `3.5.9-1~deb13u1`, glibc `2.41-12+deb13u5`, the exact pins
  unchanged).
- **How many**: one per database node of the scenario. Each is its own
  container with its own volumes; the per-game secrets (`dba_password`,
  `monitoring_password`, `gm_check_password`, `pgbouncer_lookup_password`
  in a scenario with a pooler node, `player_ssh_pubkey`) are generated
  once per game, so every database node of a game gets the same values.
- **Next to which node**: any host. The node needs no other node on its
  host; in v0.2 the renderer still runs the whole game on one host (one
  host remains the only playground shape, master spec 8).
- **Stateful**: yes (`stateful: true`). Its volumes `pgdata`, `pgconf`,
  `home`, `gmstate`, `pglog`, `run` and `cronspool` (see "Configuration")
  must follow the node if it is replaced; otherwise the data, the
  players' changes, the seed marker, the server log and the crontab are
  lost.
- **Networks**: it must share a network with the bastion, which is the
  players' only way in (see "Connections"). Each network a scenario
  declares renders as `<game_id>_<network name>`; v0.2 scenarios declare
  one network, and the scripts refuse a second (master spec 6.3), so it
  shares it with every node.

## Configuration

`brick.yaml` declares two parameters, from 0.5.0, both default null:
`vault_target`, cold storage's `<host>:<port>`, and `vault_credential`,
the name of the credential `vault-post` sends (see "WAL archiving and the
nightly base backup"). Everything else scenario-specific reaches the node
through the seed files, the per-game secrets, the envelope file, the
node's choices (`write_policy`, `options:`, `standby_of:`) and the data
load.

### Values the GM sets per scenario and per game

| What | Where it lands | Set by |
|---|---|---|
| Seed files `postgresql.conf`, `pg_hba.conf` (`seed.files`) | `/opt/gm/seed/`, root `0444`, copied into `/etc/postgresql/` at first start | the scenario's `seed_files` (`nodes/<node>/...`) |
| Seed file `crontab` (`seed.optional`: a node may leave it out) | `/opt/gm/seed/crontab`, root `0444`, installed at first start as `postgres`'s crontab; its presence turns the cron daemon on | the scenario's `seed_files`, when the node runs a cron daemon (see "The cron daemon") |
| Envelope file (protected config `envelopes`) | `/opt/gm/protected/envelopes.conf`, root `0444` | `gmctl render`, from the node's `knobs` envelopes |
| Secret `player_ssh_pubkey` (kind `key-pair`, pair `player_ssh_key`, half `public`) | `/opt/gm/secrets/player_ssh_pubkey`, root `0444` | `gmctl deploy`: the public half of the bastion's `player_ssh_key` |
| Secret `dba_password` (kind `password`, not handed over) | `/opt/gm/secrets/dba_password`, root `0400` | `gmctl deploy`: the same secret as the bastion's |
| Environment `GM_WRITE_POLICY`, `GM_OPTIONS`, `GM_STANDBY_OF` | the container's environment, read by `gm-entrypoint` at each start (`GM_STANDBY_OF` also by `clone-standby`) | `gmctl render`: the node's `write_policy` (`fixable` or `no-access`, see "`no-access`"), the options it chooses, space-separated, `""` when none, and its `standby_of:`, `""` when it is no standby (v0.5 capture W1 item 0) |
| Environment `GM_VAULT_TARGET`, `GM_VAULT_CREDENTIAL` | written by `gm-entrypoint` into `/run/gm-vault/` for `vault-post` | `gmctl render`, from the parameters `vault_target` and `vault_credential`; absent when null |
| Secret `replication_password` (kind `password`, not handed over) | `/opt/gm/secrets/replication_password`, root `0400`; on every node | `gmctl deploy`; set on a primary by `load-data`'s clone step, read by a standby's entrypoint (see "The standby") |
| Secret `http_<credential>` (the vault's credential) | `/opt/gm/secrets/http_<credential>`, root `0400`, copied for `postgres` into `/run/gm-vault/credential` | mounted by `gmctl render` on a node naming `vault_credential` (wave 2's chunk 7; v0.5 capture W1 items 0, 3) |
| Secret `monitoring_password` (kind `password`, not handed over), brought by the option `monitoring` | `/opt/gm/secrets/monitoring_password`, uid `0`, gid `102` (`postgres`), `0440`: root and `postgres` only; mounted only on a node choosing the option | `gmctl deploy`: the same secret as the `postgres-exporter` node's (see "Option `monitoring`") |
| Secrets `tls_certificate` and `tls_key` (kind `certificate`, pair `tls`, halves `certificate` and `key`) | `/opt/gm/secrets/tls.crt`, root `0444`; `/opt/gm/secrets/tls.key`, uid `0`, gid `102`, `0440`; on every node | `gmctl deploy`: one self-signed pair per game, with the host's `openssl` (see "TLS") |
| Secret `gm_check_password` (kind `password`, not handed over) | `/opt/gm/secrets/gm_check_password`, root `0400`: root only | `gmctl deploy`; declared by this brick only (see "The GM check role and the reserve") |
| Secret `pgbouncer_lookup_password` (kind `password`, not handed over, `only_with_role: pooler`) | `/opt/gm/secrets/pgbouncer_lookup_password`, root `0400`: root only | `gmctl deploy`, only in a scenario with a `pooler` node: the same secret as the `pgbouncer` node's (see "The PgBouncer lookup role") |
| Secret `fogbank_admin_password` (kind `password`, handed over, `only_with_provider_kind: managed-db`) | `/opt/gm/secrets/fogbank_admin_password`, root `0400`: root only; on every `postgres` node of the game, read only on a `managed-db` server | `gmctl deploy`, only in a game with a `managed-db` server: the master user `admin`'s password, handed over to the players (see "Managed mode") |
| Secrets `role_<role>_password` (kind `password`, not declared in `brick.yaml`), one per role of the node's `crontab_roles` | `/opt/gm/secrets/role_<role>_password`, root `0400`; written into the crontab's password file at each start | `gmctl render`, from `crontab_roles` in `scenario.yaml`: the game's secret of that name, the one any scheduler node naming the role holds (spec D167) |
| Data | streamed in once, after deployment | `gmctl load-data`, from `data/<node>.sql` |

### Knobs and their default envelopes

All in `/etc/postgresql/postgresql.conf`. The default envelopes are sized
for the default footprint; a scenario may tighten them, never widen them.

| Setting | Default | Default envelope |
|---|---|---|
| `shared_buffers` | `128MB` | `32MB` to `256MB` |
| `work_mem` | `4MB` | `1MB` to `64MB` |
| `maintenance_work_mem` | `64MB` | `16MB` to `256MB` |
| `max_connections` | `100` | `10` to `200` |
| `max_wal_size` | `1GB` | `64MB` to `1GB` |
| `autovacuum` | `on` | `on` only |

### Fixed paths (capture W1-B)

| What | Path | Notes |
|---|---|---|
| Seed directory | `/opt/gm/seed/` | configs `postgresql.conf`, `pg_hba.conf` and, optional, `crontab`, read-only |
| Configuration | `/etc/postgresql/` | volume `pgconf`; `postgres:pgconf`, dir `2775`, seeded files `0664` |
| Seed marker | `/var/lib/gm-state/.gm-seeded` | volume `gmstate`; dir root `0755`, marker root `0444`; present means never seed again |
| PGDATA | `/var/lib/postgresql/<major>/data`, the node's engine's (`/var/lib/postgresql/19/data` on 19) | volume `pgdata`, whose path `brick.yaml` writes `/var/lib/postgresql/{engine}/data` (capture W1 §2.3) |
| Player home | `/home/player` | volume `home`; pgBadger reports land here |
| Server log | `/var/log/postgresql/` | volume `pglog`; `postgres:pgconf`, dir `2750` (setgid), files `0640` |
| Crontab's job logs | `/var/log/postgresql/cron/` | on `pglog`; `postgres:pgconf`, dir `2750` (setgid), a job's files `0644` |
| Cron spool | `/var/spool/cron/crontabs/` | volume `cronspool`; `root:crontab`, dir `1730`; `postgres`'s crontab `postgres:crontab` `0600` (`seed.paths.crontab`) |
| Crontab's password file | `/run/gm-cron/pgpass` | `postgres:postgres`, dir `0700`, file `0600`; absent with no crontab role |
| Standby's password file | `/run/gm-replication/pgpass` | `postgres:postgres`, dir `0700`, file `0600`; on a standby only, named by `passfile=` in `primary_conninfo` |
| Vault's files | `/run/gm-vault/target`, `/run/gm-vault/credential` | `postgres:postgres`, dir `0700`, files `0600`; only with `vault_target` (the credential only with `vault_credential`) |
| Posting command | `/usr/local/bin/vault-post` | root `0755`, on `PATH`, readable as a customer's tool (see "WAL archiving and the nightly base backup") |
| Standby's clone | `/usr/local/lib/gm/clone-standby` | root `0700`, run by `load-data` (see "The standby") |
| Runtime | `/run` | volume `run`, emptied at each start (see below) |
| Secrets | `/opt/gm/secrets/player_ssh_pubkey`, `/opt/gm/secrets/dba_password`, `/opt/gm/secrets/monitoring_password`, `/opt/gm/secrets/gm_check_password`, `/opt/gm/secrets/pgbouncer_lookup_password`, `/opt/gm/secrets/role_<role>_password`, `/opt/gm/secrets/tls.crt`, `/opt/gm/secrets/tls.key` | the monitoring password's only with the option `monitoring`; the lookup role's only with a pooler node; a role's for each of the node's `crontab_roles` |
| Account files | `/run/gm-accounts/{passwd,group,shadow,gshadow,sudoers-gm-player}` | written at each start from `/usr/local/lib/gm/accounts/`; `/etc/passwd`, `/etc/group`, `/etc/shadow`, `/etc/gshadow` and `/etc/sudoers.d/gm-player` link to them (see "`no-access`") |
| Envelope file | `/opt/gm/protected/envelopes.conf` | protected config `envelopes`, root, `0444` |
| Validator | `/opt/gm/validator/validate.sh` | |
| Wrappers | `/usr/local/sbin/gm-reload-db`, `gm-restart-db`, `gm-validate`, `gm-crontab`, `gm-pg-switch`, `gm-pg-upgrade`, `gm-pg-basebackup` | `gm-pg-switch` and `gm-pg-upgrade` act on the pair image only (see "The pair image"); `gm-pg-basebackup` on a node choosing `standby_build` only (see "Option `standby_build`") |
| Entrypoint | `/usr/local/sbin/gm-entrypoint` | |
| Snapshot helper | `/usr/local/sbin/gm-snapshot-db` | root `0700`, not a `sudo` wrapper (see "Snapshot") |
| Health check | `/usr/local/lib/gm/healthcheck` | |
| Check role's `psql` | `/usr/local/lib/gm/check-psql` | root `0700`; the sealed checks connect through it (see "The GM check role and the reserve") |
| `sudo` log | `/run/gm/sudo.log` | root, lost when the container is replaced |
| Socket | `/run/postgresql/.s.PGSQL.5432` | |

### Start-up (`gm-entrypoint`, every container start)

1. Empties `/run`, writes the account files into `/run/gm-accounts`
   (the image's, or without `player` on a `no-access` node: see
   "`no-access`"), and recreates `/run/postgresql` (`postgres`, `2775`),
   `/run/sshd`, `/run/sshd-keys`, `/run/gm`, `/run/tmp` (`/tmp` and
   `/var/tmp` are symlinks to it).
2. Generates an ed25519 sshd host key in `/run/sshd-keys`.
3. Fails the container if `GM_OPTIONS` names an option the brick does
   not declare, or if `player_ssh_pubkey` (not needed on a `no-access`
   node), `dba_password` or, with the option `monitoring`,
   `monitoring_password` is missing or empty, or if a password secret is
   not a single line. On a standby (`GM_STANDBY_OF` set): a value that is
   no node name, or `replication_password` missing or empty, fails it
   too; and with a vault, a `GM_VAULT_TARGET` that is no `<host>:<port>`
   or a `GM_VAULT_CREDENTIAL` whose secret `http_<credential>` is missing
   or empty. `gm_check_password` missing only logs a warning
   (another brick's test stack runs without it; a game always mounts
   it), and the check role is then neither created nor updated.
   `pgbouncer_lookup_password` is optional: mounted means a pooler node.
4. If `/var/lib/gm-state/.gm-seeded` is absent: copies the seed files into
   `/etc/postgresql/` and writes the marker. A missing seed file fails the
   container. If the node seeds a `crontab`, installs it the same once
   as `postgres`'s crontab, through Debian's `crontab -u postgres`, which
   checks it (a seed it refuses fails the container) and writes the
   header `crontab -l` leaves out. Never overwrites afterwards. The marker is on its own
   root-owned volume, out of reach of `player` and `postgres`: the
   configuration directory is group-writable without the sticky bit, so
   that editors saving by rename (`sed -i`) work, and a marker there could
   be removed. At every start, seeded or not, gives `postgresql.conf` and
   `pg_hba.conf` their seeded owner and mode back (`postgres:pgconf`,
   `0664`), as the wrappers do (see "Wrappers"); and gives the spool its
   `root:crontab` `1730`, and `postgres`'s crontab, when there is one,
   `postgres:crontab` `0600` (cron skips a crontab of another owner or
   mode; a symlink is left alone).
5. Sets `/var/log/postgresql` to `postgres:pgconf`, `2750` with the
   setgid bit, so every log file PostgreSQL writes there gets the group
   `pgconf` (the players' group); creates `/var/log/postgresql/cron/` when
   missing (anything but a directory there is removed first) and sets it
   the same.
6. If PGDATA is empty: `initdb` (UTF8, `C.UTF-8`, data checksums on by
   default since 18), then, in single-user mode, creates the role `dba`
   (`LOGIN SUPERUSER`, password from its secret), with the option
   `monitoring` the role `monitoring` (`LOGIN`, member of `pg_monitor`,
   password from `monitoring_password`); then the extension
   `pg_stat_statements` in the database `postgres`, through a server
   started for it alone (no TCP, its socket in `/run/gm-initdb`, which
   only `postgres` enters, nothing preloaded, then stopped): single-user
   mode gives a relation no array type and an extension an OID below
   16384, which `pg_dump` reads as built in, so `pg_upgrade` failed on
   it and a dump lost it (v1.2 chunk 10; a cluster initialised before
   keeps that flaw); then removes initdb's
   own `postgresql.conf` and `pg_hba.conf` from PGDATA, so the live files
   are only in `/etc/postgresql`. `pg_ident.conf` stays in PGDATA. The
   single-user session runs on initdb's configuration, before the seed's
   is ever read, with no preload library and no statement logged, even
   on an error: pgaudit, which a seed preloads, never sees these
   passwords (see "pgaudit"). The start-up log says
   `cluster initialised: roles dba and monitoring (option monitoring on)`
   or `roles dba (option monitoring off)`.
7. Creates or updates the GM's roles, at every start, in single-user
   mode before the server listens: the check role `gm_check` and, when
   `pgbouncer_lookup_password` is mounted, the lookup role
   `pgbouncer_lookup` with its schema and function (see the two sections
   below), except on a standby (`standby.signal` in PGDATA): single-user
   mode cannot run in standby mode, and the primary's roles reach it by
   replication (the log says `standby of <primary> (standby.signal): the
   GM's roles come from the primary`). Single-user mode runs on PostgreSQL's defaults
   (`config_file=/dev/null`), so a player's broken `postgresql.conf`
   does not stop it, with no preload library and no statement logged
   (the passwords). On a fresh cluster a failure fails the container;
   on an existing one it logs a warning and the roles stay as they were,
   rather than lock the players out of the node. Success logs
   `gm-entrypoint: GM roles up to date: gm_check pgbouncer_lookup`
   (`gmctl logs`).
8. Writes `/home/player/.pgpass` (`*:*:*:dba:<password>`, `0600`; not on
   a `no-access` node, whose home volume is left as it is) and,
   when a `role_<role>_password` secret is mounted, the crontab's
   password file (see "The cron daemon"). A secret of that form not
   naming a role (`[a-z_][a-z0-9_]*`), empty or not a single line fails
   the container. On a standby, writes the replication password file
   `/run/gm-replication/pgpass` (`*:*:*:replicator:<password>`); with a
   vault, `/run/gm-vault/target` and, with a credential,
   `/run/gm-vault/credential` (see "WAL archiving and the nightly base
   backup").
9. Execs s6-overlay's `/init`, which supervises `postgres`, `sshd` and
   `cron` (down on a node seeding no crontab).

Seeded once: the configuration files (first start on a fresh `gmstate`
volume) and the cluster with its role `dba`, the role `monitoring` with
the option, and the extension (first start on a fresh `pgdata` volume).
Rewritten at each start: `/run` and the account files, the sshd host
key, `~/.pgpass`, the crontab's password
file, and the GM's roles' attributes, memberships, grants and passwords.

PostgreSQL runs as
`postgres -D /var/lib/postgresql/19/data -c config_file=/etc/postgresql/postgresql.conf -c hba_file=/etc/postgresql/pg_hba.conf -c reserved_connections=2`
on 19 (the GM's reserve, see "The GM check role and the reserve"; 13's
command line in "Engine 13"), with
`PG_OOM_ADJUST_FILE` and `PG_OOM_ADJUST_VALUE` in its environment (see
"The out-of-memory victim") and, from 0.5.0, `PATH` set by the run
script (`/usr/local/bin:/usr/bin:/bin:/usr/lib/postgresql/19/bin` on 19), so
`archive_command` finds `vault-post`: s6 gives its services a minimal
environment.

**The major** (0.7.0, capture W1 §2.3): the image's `PG_MAJOR`
(`ENV PG_MAJOR=${ENGINE}`), never a literal in a script. `gm-entrypoint`
reads it from its environment; the scripts that run after it (the s6
run script, the sudo wrappers, `gm-snapshot-db`, `clone-standby`,
`check-psql`, the players' profile) read s6-overlay's copy of the
container's environment, `/run/s6/container_environment/PG_MAJOR`
(root-owned, world-readable), never their caller's: a player's
environment under `sudo` cannot choose the binaries. The motd names the
major, written into it at build.
With the seed's `logging_collector = on`, it writes its log to files in
`/var/log/postgresql` (see "What the seed files must contain"); only the
lines before the collector starts reach the container's output (`gmctl
logs`). Without it, the log goes to the container's output as in v0.1.

### Why `/run` is a volume

A stack file's tmpfs mount is `noexec`, and the stack loader drops the
`exec` option and `mode`. s6-overlay refuses a `noexec` `/run`:

```
preinit: warning: your container manager pre-mounts run with the incorrect noexec option, which s6-overlay cannot work with
stage0: 83: exec: /run/s6/basedir/bin/init: Permission denied
```

(seen with s6-overlay 3.2.3.2 on Docker 29.8.2, task exit 126). The only
run-time fix it offers is `CAP_SYS_ADMIN`. So `/run` is the named volume
`run` (fallback (a) of the build plan's chunk 2), and the entrypoint
empties it before `/init`, so nothing survives from one container to the
next. The root filesystem stays read-only.

### What the seed files must contain

The scenario's seed files replace PostgreSQL's defaults entirely:

- `postgresql.conf`: `listen_addresses = '*'` (otherwise the bastion
  cannot connect), `port = 5432` (the health check, the wrappers and the
  validator use 5432), and whatever initdb would have set that the scenario
  cares about (`dynamic_shared_memory_type`, `timezone`, `lc_messages`...).
  Do not set `config_file`, `hba_file` or `data_directory`. Plus the
  logging and preload settings below.
- `pg_hba.conf`: the line `local all postgres peer`, before any other line
  matching `postgres` on the local socket, and the check role's line
  `local all gm_check scram-sha-256`, before any other line matching
  `gm_check` (v0.3 spec D171), both under a comment marking them DO NOT
  TAMPER, so a player tightening the general `local` line keeps the
  sealed checks working; and `local replication postgres peer` beside
  them (v0.3 spec D164), the hand-over snapshot's connection (see
  "Snapshot"); plus the players' access for `dba`, for example
  `local all all scram-sha-256` and `host all all 0.0.0.0/0 scram-sha-256`
  (the password is SCRAM-hashed).
- `wal_level` `replica` or `logical` (the default is `replica`), and
  `max_wal_senders` and `max_replication_slots` left at 1 or more (their
  defaults are 10): the snapshot needs a replication connection and a
  slot.
- `max_connections` above 5: the server does not start unless it is
  more than `superuser_reserved_connections` (3) plus the GM's
  `reserved_connections` (2). The envelope's minimum, 10, leaves five
  ordinary slots.
- Every knob should be inside its envelope unless an out-of-envelope value
  is a planted finding. A knob the seed does not set takes PostgreSQL's
  default, which the validator checks too.

### Logging and `pg_stat_statements` in the seed `postgresql.conf`

The logging settings live in the seed, not in the image, so a scenario can
plant a logging fault there (master spec 7.5). The stack test's seed
(`tests/fixtures/postgresql.conf`) carries the reference values:

```
logging_collector = on
log_destination = 'stderr'
log_directory = '/var/log/postgresql'
log_filename = 'postgresql-%Y-%m-%d_%H%M%S.log'
log_file_mode = 0640
log_rotation_age = 0
log_rotation_size = 10MB
log_truncate_on_rotation = off
log_line_prefix = '%t [%p]: user=%u,db=%d,app=%a,client=%h '
log_timezone = 'UTC'
log_min_duration_statement = 100ms
log_checkpoints = on
log_connections = on
log_disconnections = on
log_lock_waits = on
log_temp_files = 0
log_autovacuum_min_duration = 0
log_autoanalyze_min_duration = 0
lc_messages = 'C.UTF-8'
shared_preload_libraries = 'pg_stat_statements'
```

- `log_directory` must be `/var/log/postgresql`, the volume `pglog`: a
  relative path lands in PGDATA, which players cannot read.
- `log_file_mode = 0640` with the directory's setgid bit makes the files
  readable by `pgconf`, so the players read them and run pgBadger without
  `sudo`; they cannot write them.
- Rotation is by size only (`log_rotation_size`, a new file per 10MB;
  `log_rotation_age = 0`). The file name carries the time the file was
  opened, so no file is ever overwritten.
- `log_line_prefix` is the stderr prefix pgBadger's documentation
  recommends: pgBadger reads it with no `--prefix` option. Timestamps
  (`%t`) are in `log_timezone`, UTC like the node (`TZ=UTC`).
- `log_autoanalyze_min_duration` (new in PostgreSQL 19) governs
  autovacuum's `automatic analyze` lines, which
  `log_autovacuum_min_duration` governed before 19; every seed setting the one to 0 sets the
  other beside it (v0.6 spec D592), so the logs keep their autoanalyze
  lines as designed.
- `log_min_duration_statement` sets which queries pgBadger can report
  (`-1` logs none, `0` logs all); `lc_messages` must be English (`C`,
  `C.UTF-8` or `en_*`) for pgBadger to classify the messages.
- **Known limit on PostgreSQL 19: pgBadger's checkpoint section is
  empty** (v0.6 spec D591). PostgreSQL 19 writes its `checkpoint
  complete:` line in a new form (the checkpoint's reasons and the SLRU
  buffers in it: `checkpoint complete: fast force wait: wrote 162 buffers
  (1.0%), wrote 3 SLRU buffers; 0 WAL file(s) added, ...`, read on 19.0,
  v0.6 chunk 17c), which pgBadger 13.3 no longer reads: its *Checkpoints*
  report stays empty however many checkpoints ran. No fault's witness
  reads that section; the lines themselves are in the log
  (`log_checkpoints = on`) and the counters in `pg_stat_checkpointer`,
  which is where a player or the GM reads checkpoints on 19. The next
  pgBadger release that reads 19's lines is taken under D396; until then
  this is a limit for the release notes, not a fault.
- `shared_preload_libraries = 'pg_stat_statements'` loads the library
  (restart only). The extension already exists in the database `postgres`
  (start-up step 6), so the view `pg_stat_statements` answers as soon as
  the library is preloaded, and fails with "pg_stat_statements must be
  loaded via shared_preload_libraries" when it is not. A data file
  creating it in another database should use `CREATE EXTENSION IF NOT
  EXISTS`.

These are not knobs: the validator does not check them, so leaving one
out or getting one wrong is a finding for the players, not a red
validator.

### TLS

Always available, turned on by the seed (v0.5 master spec 7.1). Not an
option: a seed turning it off, or a `host` line where the policy demands
`hostssl`, is a fault to plant. The image is built `--with-openssl` and
needs no TLS package of its own (G5): OpenSSL comes with
`postgresql-common`, at or above the floor `libssl3t64
3.5.7-1~deb13u3` the build asserts; `postgres` is in the group
`ssl-cert`. `ssl-cert`'s snakeoil pair, the same in every game built from
the image, is deleted at build, and the build asserts it gone.

- **The pair**: one per game, the secrets `tls_certificate` and `tls_key`
  (kind `certificate`, pair `tls`), generated by `gmctl deploy` with the
  host's `openssl`, as `ssh-keygen` makes the key pairs: a self-signed
  certificate with a P-256 key, its subject `CN` the first `postgres`
  node, its subject alternative names every `postgres` node's name and
  `localhost`, valid 365 days from the deployment; files
  `secrets/tls.crt` and `secrets/tls.key`. Mounted on every `postgres`
  node: `/opt/gm/secrets/tls.crt` root `0444`, `/opt/gm/secrets/tls.key`
  root, group `postgres` (102), `0440`, which PostgreSQL accepts for a
  root-owned key (at most `u=rw,g=r`). Used only where a seed turns TLS
  on (17.5: the existing scenarios keep theirs, TLS unused). Nothing
  verifies a host name in v0.5, though a client may (`verify-full`
  against the certificate works for every node); an expiry inside a
  game is a fault to plant, never an accident.
- **The seed**: in `postgresql.conf`,

  ```
  ssl = on
  ssl_cert_file = '/opt/gm/secrets/tls.crt'
  ssl_key_file = '/opt/gm/secrets/tls.key'
  ```

  and in `pg_hba.conf`, `hostssl` lines for what must arrive encrypted
  (the portal's API reaching `records`), a `host ... reject` after them
  turning a plain connection away. The stack test's `rec`
  (`tests/fixtures/postgresql-v05.conf`, `pg_hba-v05.conf`) is the
  reference: TLS from the whole network, plain connections refused.
- **Seen**: `pg_stat_ssl` (`ssl`, `version`) for a session; `show ssl`;
  `openssl s_client -starttls postgres -connect <node>:5432` prints the
  certificate served. A node whose seed leaves `ssl` off answers a client
  asking for TLS "server does not support SSL".

### pgaudit

Always available, turned on by the seed (v0.5 master spec 7.1). Not an
option: removing the settings can be a fault. The package
`postgresql-19-pgaudit` is pinned exactly (`19.0-1.pgdg13+1`, upstream
19.0, G5; the release build, never PGDG's `19~rc1` ones, v0.6 G9.2), the
build asserting its version and `/usr/lib/postgresql/19/lib/pgaudit.so`.

- **What 19.0 logs differently from 18.0** (v0.6 G9.2; upstream's 18.1
  and 19.0 release notes). The line's format is unchanged: the
  `SESSION`/`OBJECT` fields, the statement text, `log_statement_once`,
  `log_rows` and the `<REDACTED>` password in a `ROLE` line read as in
  18.0, and the stack test's class and redaction checks pass on 19.0 as
  written. What changed, all from 18.1, which 19.0 carries:
  - only a statement's own permission checks are audited: checks made
    by pgaudit's own event-trigger queries or by another extension are
    no longer logged against the DDL or statement running;
  - checks that enforce nothing are no longer audited: `ALTER TABLE ...
    ADD CONSTRAINT` of a foreign key (or `VALIDATE CONSTRAINT`) logs its
    validation reads and its `DDL` line, no longer bogus `READ` lines in
    place of the `DDL` one;
  - object auditing (`pgaudit.role`) no longer logs the columns an
    `INSERT`/`UPDATE ... RETURNING` writes against the role's `SELECT`
    grant;
  - a `COPY` reads `COPY` in the command field (no longer `SELECT` or
    `INSERT`), and with `log_rows` on a table `COPY` reports its rows and
    relation (no longer 0 rows and none).
  19.0's own changes are PostgreSQL 19's foreign-key fast path (its
  checks no longer logged against the statement, `CALL` or `DO`) and
  internal ones that log the same lines. The four faults whose planting
  or evidence passes through pgaudit (`governance-statement-log-personal`,
  `purpose-herd-use-dropped`, `pg-monitoring-option-absent`,
  `security-policy-ownership-end-dropped`) were re-run on 19 (v0.6 chunk
  17c): no played scenario's or fixture's seed preloads pgaudit (only
  this brick's stack test and `fixture-composed` do), so each meets it
  only through the guard of a session kept out of the log (`SET
  pgaudit.log = 'none'`, a placeholder setting where the library is not
  loaded), which 19.0 accepts as 18.0 did; their logs hold no `AUDIT:`
  line, and no witness of theirs changed.

- **The seed**: `shared_preload_libraries` naming it beside
  `pg_stat_statements` (a restart), and its classes. The stack test's
  `rec` seeds

  ```
  shared_preload_libraries = 'pg_stat_statements,pgaudit'
  pgaudit.log = 'ddl, role, write'
  pgaudit.log_catalog = off
  pgaudit.log_parameter = off
  pgaudit.log_relation = off
  pgaudit.log_statement_once = off
  ```

  Session auditing needs no `CREATE EXTENSION` (the stack test runs
  without one).
- **Where it writes**: the server log, as `LOG:  AUDIT:
  SESSION,<statement>,<substatement>,<class>,<command>,...` lines in the
  file log (`log_line_prefix` before them), which the players' group
  reads and pgBadger counts. Its volume weighs on the disk budget: each
  audited statement is a line, its text included; the domains' GM notes
  count it per class.
- **Passwords never reach the log**: the `role` class logs `CREATE
  ROLE`, `ALTER ROLE` and the user mappings with their text. pgaudit
  (18.0 and 19.0 alike) redacts a password there (`... password <REDACTED>`, which the
  stack test shows), but PostgreSQL's own statement logging
  (`log_statement`, `log_min_duration_statement`, an error's statement)
  does not, and G5 asked for neither to see them. So every secret this
  brick or `gmctl` writes into a database goes where neither can see
  it: `dba`'s and `monitoring`'s
  at initdb, before the seed's configuration is ever read (start-up step
  6); `gm_check`'s and `pgbouncer_lookup`'s in single-user mode on
  PostgreSQL's defaults, no preload library (step 7); `load-data`'s
  roles' passwords and user mappings in a session that sets
  `pgaudit.log = 'none'` beside statement logging off, a role's password
  as a SCRAM verifier (`inject.NO_AUDIT_SQL`); the replication role's
  likewise (see "The standby"). The stack test shows none of them in
  `rec`'s log, and a canary `ALTER ROLE ... PASSWORD` run with
  `log_statement = 'ddl'` and without the guard landing there in clear.

### Option `monitoring`

The brick's first option (v0.5 master spec 7.1, "Options"), declared in
`brick.yaml`'s `options:`: it brings the secret `monitoring_password`
(its entry under `secrets:` unchanged) and the role `monitoring`, a
member of `pg_monitor`, created at initdb. A scenario chooses it per node
with `options: [monitoring]`, and it is off unless chosen: the role and
its secret exist only on a node that chooses it, as every node a
monitoring brick targets (`postgres-exporter`, `pgwatch`,
`health-check`) does. Each option has its own section here; the player
documentation and the starter pack mention the role only when the
option is on.

- **Rendered**: `gmctl render` passes the node's options as
  `GM_OPTIONS` (`monitoring`, or `""`), and mounts `monitoring_password`
  only on a node choosing the option (`localimpl.node_secret_declarations`
  leaves out a secret an option the node does not choose brings); the
  `postgres-exporter` node, which declares the same secret, mounts it as
  before. A game whose `postgres` nodes all leave the option off has no
  `monitoring_password` at all, unless an exporter declares it.
- **At start**: `gm-entrypoint` refuses an option the brick does not
  declare, requires `monitoring_password` only with the option, and
  creates the role at initdb only then (start-up step 6; "The monitoring
  role" below).
- **Checked by `gmctl`** (chunk 6): a monitoring node targeting a node
  without the option is refused, unless a fault plants that gap; a fault
  may require the option (a lost `pg_monitor` grant).
- **Changed later**: choosing the option on a node whose `pgdata` already
  exists creates nothing; the role exists only on a cluster initialised
  with it.

### Option `standby_build`

The node the players may turn into a copy of another server, a streaming
standby when they ask for one (v1.2 master spec 8.1; access model 6,
`marked-node`; capture §18, spec D820, D821). Declared in `brick.yaml`'s
`options:` from 0.7.0, it brings nothing (no secret, no role): a scenario
chooses it per node with `options: [standby_build]`, `gmctl render`
passes it in `GM_OPTIONS` as any option, and `gm-entrypoint` knows it and
changes nothing at start. The loader adds no rule for it; where the
wrapper refuses is the GM's design to respect:

- **The wrapper** `sudo gm-pg-basebackup [options]` refuses (exit 2,
  nothing stopped, the reason named) unless the node chooses
  `standby_build`, carries one engine (no `PG_PAIR`: a pair node's
  clusters are `gm-pg-switch`'s and `gm-pg-upgrade`'s) and is no standby
  the GM built (`standby_of:` empty: that one is `clone-standby`'s). A
  `no-access` node and the managed mode have no `player`, so no wrapper
  at all. Choose it on a fixable, single-engine node with no
  `standby_of:`.
- **What it does**, in order: every argument checked (a refusal stops
  nothing); PostgreSQL stopped through s6 (fast shutdown, 60 s; the
  sessions on it end); the node's own data directory,
  `/var/lib/postgresql/<major>/data`, emptied as `postgres`;
  `pg_basebackup -D <data> -F p <options>` as `postgres`, with a clean
  environment, the terminal kept so `-W` prompts; on its success,
  PostgreSQL started through s6 and waited for (60 s), the wrapper
  printing whether it is in recovery.
- **Options**, allow-listed: `-h`/`--host`, `-p`/`--port`,
  `-U`/`--username`, `-d`/`--dbname` (keyword=value pairs among `host`,
  `hostaddr`, `port`, `user`, `password`, `application_name`, `sslmode`,
  `connect_timeout`; any other keyword, `passfile`, `service`, `dbname`
  and the TLS file paths included, and a URI refused), `-w`, `-W`,
  `-S`/`--slot`, `-C`/`--create-slot`, `--no-slot`,
  `-R`/`--write-recovery-conf`, `-X`/`--wal-method` (`stream`, `fetch`,
  `none`), `-c`/`--checkpoint` (`fast`, `spread`), `-l`/`--label`,
  `-r`/`--max-rate`, `-s`/`--status-interval`, `-k`, `-P`, `-v`, each
  short option alone (`-Pv` refused). `-D` and `-F p` are fixed;
  everything else is refused (`-D`, `-F`, `-T`, `--waldir`, `-t`, `-z`,
  `-Z`, `--incremental`, the manifest options among them), the refusal
  naming the allowed options and the fixed directory.
- **Exit**: 0 started (accepting connections, or running and not yet
  accepting them after 60 s: still starting, or a standby with
  `hot_standby` off); 1 not done: `pg_basebackup` failed (the node left
  down with an empty or partial data directory; running the wrapper again
  is the way back) or the server did not start (its log under
  `/var/log/postgresql` says why); 2 refused.
- **A password** given with `-W` or in `-d` is written by `-R` into
  `postgresql.auto.conf`'s `primary_conninfo`, as `pg_basebackup` does:
  the players' choice, open to judgement.
- **The primary** gets nothing: the players make its replication role,
  its `pg_hba.conf` line and the slot (or `-C`) with `dba` and the
  writable `/etc/postgresql`.
- **Around it, unchanged**: the healthcheck stays healthy (PostgreSQL was
  ready once); at a later start `gm-entrypoint` sees `standby.signal` and
  leaves the roles to the primary, as for a GM standby; `gmctl restart`
  restores the hand-over copy, the node as it was before the players
  built it. The copied `gm_check` is the primary's, and `check-psql`
  works on the built standby (the stack test checks it).

### Option `plpgsql`

The PL/pgSQL module's option (v1.4 master spec 5.2, D905; capture W1
§1.1). Declared in `brick.yaml`'s `options:` from 0.9.0, it brings no
secret and no role: a scenario chooses it per node with `options:
[plpgsql]`, `gmctl render` passes it in `GM_OPTIONS`, and `gm-entrypoint`
knows it and does nothing at start. A node without it starts as before;
an option the entrypoint does not know still stops the start.

- **What it brings**: the module material of the domains and purposes
  loaded on the node, the player documentation's section "Server-side
  code" (the marked section of `docs/player.md`, shown only in a game
  whose node chooses the option), and the precondition of the module's
  faults (`requires_option: plpgsql`, refused by `gmctl` on a node that
  does not choose it).
- **Engine 19 only**: the loader refuses the option on a node whose
  engine is not 19 (chunk 1); the engine-13 image and the 13-19 pair
  image carry no plpgsql_check.
- **plpgsql_check**: in the engine-19 image whatever the option (see
  "Image"), inert: no extension is created in any database and nothing
  is preloaded. The players create it (`CREATE EXTENSION plpgsql_check`,
  superuser, as `dba`); a seed may preload it
  (`shared_preload_libraries`) for the profiler when a scenario wants it.
- **Defaults**: `track_functions`, `pg_stat_statements.track`,
  `auto_explain`, `plpgsql.variable_conflict` and `check_function_bodies`
  stay at upstream's defaults (master spec 7.2); a scenario changes one
  only as a fault or a story choice.

### The monitoring role

Who creates the exporter's monitoring role and how its password reaches
the database (master spec 15, settled by the build of this brick):

- **Who and when**: this brick's start-up (`gm-entrypoint`, step 6), once,
  when it initialises a fresh `pgdata` volume on a node choosing the
  option `monitoring`, in single-user mode, before PostgreSQL first
  listens. Not the data load: the role exists before
  `gmctl load-data` runs, whatever the scenario's data file holds.
- **The role**: `monitoring`, `LOGIN`, not superuser, member of
  `pg_monitor` (`GRANT pg_monitor TO monitoring`); it reads every
  statistics view, `pg_stat_statements` included.
- **The password**: the per-game secret `monitoring_password` (kind
  `password`, 32 characters, not handed over), generated by `gmctl
  deploy` from the declarations of this brick and of `postgres-exporter`
  (the same name in both, so one secret per game), mounted at
  `/opt/gm/secrets/monitoring_password` (root and `postgres` only). The
  entrypoint reads it as root and sets it as the role's SCRAM password.
  It is never written to the player's files.
- **Connection**: over TCP to port 5432, database `postgres`, user
  `monitoring`, `scram-sha-256` through the seed `pg_hba.conf`'s `host`
  line for the game's network (the stack test's seed: `host all all
  0.0.0.0/0 scram-sha-256`). A scenario restricting `pg_hba.conf` must
  keep a line letting `monitoring` in from the exporter's node.
- **Not re-applied**: a later start leaves the role as it is. The players
  (as superuser `dba`) can alter or drop it, which only breaks their own
  monitoring (access model 8); a fault taking `pg_monitor` away is a state
  change after the data load.

### The GM check role and the reserve

The sealed checks' connection (v0.3 master spec 6.5, 7.3 and 11, rule 5;
capture W1 item 8), so that a check always gets in, even when the load or
a planted exhaustion fault holds every ordinary slot. As built on 19; on
13, the reserve and the read rights are the fallbacks of "Engine 13":

- **The reserve**: `reserved_connections = 2`, on the server's command
  line in the run script (`s6-rc.d/postgres/run`), which overrides
  `postgresql.conf` and `ALTER SYSTEM` alike (`pg_settings.source` reads
  `command line`). `superuser_reserved_connections` keeps its default 3.
  With `max_connections = N`, ordinary roles get `N - 5` slots, the
  members of `pg_use_reserved_connections` two more, superusers (`dba`,
  `postgres`) the last three. Two: the GM runs its checks one at a time,
  and a timer-fired early check may overlap one the GM runs by hand. The
  stack test shows it with `max_connections = 10`: five sessions of an
  ordinary role take the five ordinary slots and a sixth is refused
  ("reserved for roles with privileges of the pg_use_reserved_connections
  role"), two `gm_check` sessions get in, a third is refused (the
  superuser slots), and `dba` still connects.
- **The role** `gm_check`: `LOGIN`, not superuser, no `CREATEDB`,
  `CREATEROLE`, `REPLICATION` or `BYPASSRLS`; member, with `INHERIT`, of
  `pg_use_reserved_connections`, `pg_monitor` (settings, statistics,
  activity) and `pg_read_all_data` (the data checks); `SELECT` on
  `pg_catalog.pg_hba_file_rules` and `EXECUTE` on the function
  `pg_catalog.pg_hba_file_rules()` behind it (the view alone is not
  enough). A check needing more says so in its fault and is a build
  finding.
- **When**: created at the first start and brought back at every
  container start (start-up step 7): its attributes, memberships, grants
  and password are re-applied, so a cluster restored from the hand-over
  snapshot carries it and a `dba` who altered or dropped it is undone at
  the next new container. `gm-restart-db` does not re-apply it.
- **Its password**: the per-game secret `gm_check_password` (kind
  `password`, 32 characters, not handed over), declared by this brick
  only, mounted root `0400`. Never in a player's file, nor in the
  server's log.
- **How a check connects**: as root inside the node (`gmctl exec --node
  <node> --user root`), through `/usr/local/lib/gm/check-psql`, root
  `0700`, protected:

  ```
  /usr/local/lib/gm/check-psql -d <db> -Atq -v ON_ERROR_STOP=1 <<'SQL'
  select ...;
  SQL
  ```

  It runs `psql -X -w -h /run/postgresql -p 5432 -U gm_check "$@"`,
  standard input and output passed through, with the password in a
  `0600` `PGPASSFILE` under the root-only `/run/gm`, removed on every
  exit, and the caller's `PG*` connection variables cleared. Exit status:
  psql's (0 done, 1 a psql error, 2 the connection failed or was lost,
  3 a script error under `ON_ERROR_STOP`), and 2 with one `check-psql:
  ...` line on standard error when the helper cannot run (not root, the
  secret missing). It connects over the local socket through the seed's
  `local all gm_check scram-sha-256` line.
- **Another database node's instance** (from 0.4.0; master spec 6.5 and
  7.2, capture W1-x): a check comparing two instances, run on one
  database node, reaches the other's with the other node's name first:

  ```
  /usr/local/lib/gm/check-psql --node <node> -d <db> -Atq -v ON_ERROR_STOP=1 <<'SQL'
  select ...;
  SQL
  ```

  `<node>` is the other node's name in the scenario, which the game
  network resolves (`[a-z]`, then `[a-z0-9-]`, not ending in `-`, at
  most 63 characters). It runs `psql -X -w -h <node> -p 5432 -U gm_check
  "$@"` over the game network, as `gm_check` with this node's secret
  (one password per game), the connection given up after 10 s
  (`PGCONNECT_TIMEOUT`). The other node's seed `pg_hba.conf` must admit
  `gm_check` from the game network, under its DO NOT TAMPER comment:
  `host all gm_check samenet scram-sha-256`, which every database node of
  a scenario with `governance:` keeps (v0.4 capture W1 item 1). Same
  streams and exit status as above; 2 also for `--node` without a node
  name, and psql's 2 for a node that does not answer. The connection
  lands in the other node's reserve like any `gm_check` session.
- **Players see it**: with `log_connections = on` the server log, and so
  pgBadger, records the `gm_check` sessions, as `pg_stat_activity` shows
  them while they run.
- **Under row-level security** (v0.5 spec D432, capture W4 item 7):
  `gm_check` has no `BYPASSRLS` (it would be T272's witness), so a
  table with row security shows it no row unless a policy lets it.
  `load-data` gives it one, `gm_check_read`, permissive, `FOR SELECT TO
  gm_check USING (true)`: on `cron.job` and `cron.job_run_details` where
  `pg_cron` is (v0.4), and, at step (2c) of the composed load (after the
  purposes' DDL, before the derivations, histories and coherence
  queries), on every table (`relkind` `r` or `p`) with row security
  outside `pg_catalog`, `information_schema` and `gm_src_*` in each
  database a `domains:` entry's `at:` holds, as `postgres`, unseen, each
  commented "the game master's read access: DO NOT TAMPER" (a database
  of a node's data file is the data file's to cover). Permissive
  policies add up: the tables' own policies, and faults editing or
  dropping them, are untouched. The players see the policies in
  `pg_policies` and are told not to tamper with them (`player.md`). A
  dropped `gm_check_read`, or a `RESTRICTIVE` policy naming `public` or
  `gm_check`, would blind a check into reading nothing, so **every check
  reading a table with row security guards itself first**: from
  `pg_policies`, `gm_check_read` on each such table it reads and no
  `RESTRICTIVE` policy naming `public` or `gm_check` there; else it
  exits 2, `cannot judge: the GM's read policy on <table> is gone`,
  never a verdict on an empty read (as a dropped `gm_check` errs). The
  guard is the purposes' checks' (v0.5 chunks 18 to 21).

### The PgBouncer lookup role

PgBouncer's `auth_query` on the database side (v0.3 master spec 7.2;
capture W1 item 8), present only in a scenario with a `pooler` node:

- **The role** `pgbouncer_lookup`: `LOGIN`, not superuser, `NOINHERIT`,
  no membership; its only right is `EXECUTE` on the lookup function and
  `USAGE` on its schema.
- **The function**, in the database `postgres`:
  `gm_pgbouncer.lookup(p_usename text) RETURNS TABLE (usename name,
  passwd text)`, `LANGUAGE sql STABLE SECURITY DEFINER`, owned by
  `postgres`, `SET search_path = pg_catalog, pg_temp`. It returns
  `rolname` and `rolpassword` from `pg_authid` for the login role named,
  when its password has not expired (`rolvaliduntil` null or in the
  future), superusers included (`dba`, the players' console role). The
  schema `gm_pgbouncer` and the function have every right revoked from
  `PUBLIC`.
- **PgBouncer's side** (the `pgbouncer` brick): `auth_user =
  pgbouncer_lookup`, `auth_dbname = postgres`, `auth_query = SELECT
  usename, passwd FROM gm_pgbouncer.lookup($1)`. It connects over TCP,
  so the seed `pg_hba.conf` must let `pgbouncer_lookup` in from the
  pooler's node by password.
- **When**: created and brought back at every container start (start-up
  step 7) when `/opt/gm/secrets/pgbouncer_lookup_password` is mounted,
  which `gmctl render` does only for a scenario with a node of role
  `pooler` (`only_with_role: pooler`). Its password is that per-game
  secret (kind `password`, not handed over), root `0400` here, the same
  secret as the `pgbouncer` node's.

### The out-of-memory victim

The run script (`s6-rc.d/postgres/run`) exports
`PG_OOM_ADJUST_FILE=/proc/self/oom_score_adj` and
`PG_OOM_ADJUST_VALUE=300` to the postmaster (master spec 7.2). PostgreSQL
writes the value into that file in every process it forks, right after
the fork: each backend and each background process (checkpointer,
autovacuum, the logger, `pg_cron`'s launcher and workers) runs at +300,
while the postmaster, s6, `sshd`, `cron` and the jobs cron starts stay
at 0. The kernel's out-of-memory killer picks the process of the
container's cgroup with the highest score, its memory plus
`oom_score_adj` in thousandths of the cgroup's limit: a backend outranks
any process at 0 unless that process holds 30 % of the limit more, and
among backends the largest dies. A process may raise its own score
without a capability; lowering one needs `CAP_SYS_RESOURCE`, which the
brick does not get, so a player cannot undo it from a backend. The
postmaster then ends the other backends and recovers in place (s6 keeps
the container; the health check needs only `sshd` once PostgreSQL has
accepted connections). Nothing changes in a game where memory never runs
out. The stack test reads +300 in a backend (`pg_read_file` of
`/proc/self/oom_score_adj`) and in every child of the postmaster, and 0
in the postmaster, s6, `sshd` and `cron`.

### The standby

A node in standby mode is a readable, asynchronous replica of a primary
named in the scenario (v0.5 master spec 6.2, 7.1, 11.1): `standby_of:
<primary>` on a `postgres` 0.5.0 node, the primary a `postgres` node that
is no standby itself, the standby with no `data:` entry (its data is the
clone). Its role stays `database`. Several standbys of one primary would
each get their slot; v0.5 builds one (`standby` in the clinic).

- **The replication role** `replicator`, `LOGIN REPLICATION`, not
  superuser, set on the primary by `load-data`'s clone step from the
  secret `replication_password` as a SCRAM verifier, with statement
  logging, pgaudit and `pg_stat_statements` off for the session: never
  created at initdb nor by a data file; it exists where a standby needs
  it. The secret is mounted on every `postgres` node (a spare secret costs
  nothing); only a standby reads it, into `/run/gm-replication/pgpass`,
  rewritten at each start. The password is never in `primary_conninfo`.
- **The slot**: physical, on the primary, named for the standby (its node
  name, `-` read as `_`); seen in the primary's `pg_replication_slots`
  (active) and `pg_stat_replication` (its sender, `application_name` the
  standby's name, `state` `streaming`).
- **The seeds**: the primary's `pg_hba.conf` carries `host replication
  replicator samenet scram-sha-256` (before any line rejecting the
  network); the standby's `postgresql.conf` sets `hot_standby_feedback =
  on` (and `hot_standby`, on by default), so the reports' long queries
  there are not cancelled, at the cost of vacuum held back on the
  primary. The stack test's `tests/fixtures/postgresql-standby.conf` and
  `pg_hba-v05.conf`.
- **The clone**, `load-data`'s last step (after every other, so the
  standby copies the checked load; before the aging), for each standby
  in topology order: on the primary, `replicator` created or updated
  and an inactive slot of the standby's name dropped (a rerun); then, as
  root in the standby, `/usr/local/lib/gm/clone-standby` (no arguments;
  it reads `GM_STANDBY_OF`): waits, bounded (120 s), for the primary to
  answer on 5432, its name resolving included, so a standby started
  before its primary waits for it; stops `postgres` (s6), empties PGDATA;
  `pg_basebackup -X stream -C -S <slot> -R -d "host=<primary> port=5432
  user=replicator passfile=/run/gm-replication/pgpass
  application_name=<standby>"` as `postgres` (`-R` writes
  `standby.signal`, `primary_conninfo` and `primary_slot_name` into
  `postgresql.auto.conf`; the helper refuses a `primary_conninfo` holding
  a password); starts `postgres`, and waits, bounded, until it answers in
  recovery. Exit 0 on success, 1 when a step fails (the node left down: a
  failed setup), 2 for a usage error. `load-data` then waits, bounded by
  its `--timeout` (300 s without one), until the primary's
  `pg_stat_replication` shows the slot's sender `streaming`. Any failure
  is a failed setup. Every other `load-data` step skips a standby: no
  data file, password, grant, survey, mapping or log clean-up runs there;
  a role a schedule names on a connection to the standby gets its
  password on the primary.
- **After**: the standby restarts as a standby (its `standby.signal`
  stays), its password file rewritten, its start skipping the GM's roles
  step: `dba`, `monitoring`, `gm_check` and `replicator` are the
  primary's, replicated, so `check-psql` works there with the game's
  `gm_check_password`. It answers read-only queries (`dba` over TLS
  where its seed turns it on); a write is refused ("cannot execute ... in
  a read-only transaction"). The players may change its own settings
  (`fixable`) and never promote it (access model 5).
- **The hand-over snapshot** works on both: on the primary the temporary
  slot `gm_snapshot` comes and goes beside the standby's, which stays;
  on the standby `gm-snapshot-db` takes its base backup from the standby
  itself (see "Snapshot").
- **A restart from the hand-over snapshot** gives the standby back as a
  standby, streaming from its restored primary (v0.5 master spec 15, "The
  restore from the hand-over snapshot"; capture W2-g; spec D397). Before
  the stack starts, `gmctl restart` writes `standby.signal` (`postgres`,
  0600) into the standby's restored data volume, so it starts in standby
  mode, read-only, and never runs as a primary of its own: its walreceiver
  finds no slot on the primary yet and retries, while it reaches
  consistency from the WAL its copy holds and turns healthy. Once the
  stack is healthy, after the primary's recorded slots are re-created
  (see "Snapshot"), each standby in topology order is cloned again as
  `load-data` does (`replicator` set, then `clone-standby --restore`,
  then the wait until the slot's sender streams): its copy and its
  primary's are taken at different moments and no WAL is kept to replay
  between them. **`clone-standby --restore`** is the clone above with
  one difference: the standby's own `postgresql.auto.conf` (the settings
  its restored copy holds) is saved under `/run/gm` once `postgres` is
  stopped, before PGDATA is emptied, and put back (`postgres`, 0600) in
  place of the one `pg_basebackup -R` wrote, the check refusing a
  `primary_conninfo` holding a password applied to the result. Without
  an argument it is `load-data`'s mode, unchanged; any other argument
  exits 2. Its configuration volume (`pgconf`) is restored from its copy
  and the clone does not touch it. `replicator`, its password and the
  standby's password file are unchanged (every secret's value is kept).
  A job reaching the standby during the clone fails as at any outage of
  it; its next run reads it. A failure in any of these steps is a failed
  restart (torn down, recorded, the snapshot kept, a retry accepted).
- **The fault `pg-abandoned-replication-slot`** applies beside a standby
  when its slot is an orphan: its `slot-name` is not the standby's (see
  "Supported faults").

### WAL archiving and the nightly base backup

The vault is cold storage itself, types `wal` and `basebackup` (v0.5
master spec 10.4, 11.2): plain PostgreSQL tools, and the brick's small
posting command they call, `vault-post`, on the same trust line as every
seed script. The vault discards the payload; nothing is restored in
v0.5. Which instances archive and send a base backup is the scenario's
(the clinic: `records` and `lab` both, `machines` the base backup only).

- **The seed** (`postgresql.conf`):

  ```
  archive_mode = on
  archive_command = 'vault-post wal %f %p'
  archive_timeout = 1h
  ```

  `archive_timeout` makes a quiet night still ship, once an hour. A
  standby does not archive with `archive_mode = on`.
- **The nightly base backup**: a line of the node's seed `crontab`, in
  the crontab's baseline form, low hours, scenario time (render shifts
  it to UTC), with `PATH` on a line of its own (cron's default finds
  neither command; `pg_basebackup` through postgresql-common's wrapper
  in `/usr/bin`, the node's engine's whatever it is; a 19 scenario's
  crontab naming `/usr/lib/postgresql/19/bin` works as before on 19):

  ```
  PATH=/usr/local/bin:/usr/bin:/bin
  30 3 * * * pg_basebackup -h /run/postgresql -D - -Ft -X fetch | vault-post basebackup "<node>-$(date -u +\%Y\%m\%dT\%H\%MZ)" >> /var/log/postgresql/cron/basebackup.log 2>&1
  ```

  It connects as `postgres` through the seed's `local replication
  postgres peer` line, and posts the tar whole: `vault-post` spools it to
  `/run/tmp` first, and refuses one without tar's end-of-archive blocks
  (a `pg_basebackup` that failed midway). Its receipt or its refusal goes
  to `cron/basebackup.log`, which the players read.
- **`vault-post <type> <name> [<file>]`**, `/usr/local/bin/vault-post`,
  Perl with core `HTTP::Tiny` and `JSON::PP` (no package added, G5; the
  build asserts `perl -MHTTP::Tiny -e 1`): `<type>` `wal` or
  `basebackup`, `<name>` the segment's file name or the backup's name,
  the payload `<file>` (`%p`, relative to the data directory) or standard
  input. Its vault: `/run/gm-vault/target` and `credential`, which the
  entrypoint writes from `vault_target`, `vault_credential` and the
  secret `http_<credential>`; with no target it exits 1, "no vault
  configured" (an archiving seed on a node with no vault fills `pg_wal`:
  a design error, or a fault to plant).
  - **The request**: `POST http://<target>/shipments`, the payload's
    bytes as the body (`application/octet-stream`, `Content-Length`),
    headers `Shipment-Id` and `Shipment-Name` (the name),
    `Shipment-Type`, `Shipment-Rows` (`1`), `Shipment-From` and
    `Shipment-To` (the posting day, UTC), `Shipment-Source` (the node's
    name), and `Authorization: Bearer <credential>` when there is one;
    `User-Agent: vault-post (<node>)`. Timeout 60 s.
  - **Honest failure**: exit 0 only on a 2xx JSON receipt naming the
    shipment (`shipment_id`) whose `size` equals the bytes sent (the
    receipt: `{shipment_id, type, rows_declared, rows_received, size,
    received_at}`). Anything else (a refusal, a timeout, no connection, a
    short or foreign receipt) exits 1 with one `vault-post: ...` line on
    standard error saying why, in the server log for `archive_command`:
    PostgreSQL keeps the segment (`pg_wal/archive_status/<segment>.ready`),
    counts the failure in `pg_stat_archiver` and retries. Exit 2 for a
    usage error. A success prints one `vault-post: <type> <name>
    shipped, <n> bytes` line.
- **Seen**: `pg_stat_archiver` (`last_archived_wal`, `failed_count`,
  `last_failed_wal`), the server log, `cron/basebackup.log`, and cold
  storage's manifests and page (each manifest names its node).

### The partners' database: `partners-db`'s `pg_hba.conf`

A scenario's third parties share one small `postgres` node, `partners-db`
(`no-access`), holding the database `partners`, each partner's role and
schema its own (v0.5 master spec 10.2; capture W2 item 1, W2-f;
[`partners/README.md`](../../../partners/README.md)). Its seed
`pg_hba.conf` is the catalogue's
[`partners/shared/partners-db/pg_hba.conf`](../../../partners/shared/partners-db/pg_hba.conf),
the partners' line filled by the GM. It departs from "What the seed
files must contain" in one way: no players' access, no `dba` line.

- **The form**: the GM's DO NOT TAMPER `local` lines (as every seed),
  then one line for the partners, then a reject:

  ```
  local   all       postgres                          peer
  local   replication postgres                        peer
  local   all       gm_check                          scram-sha-256
  host    partners  <the partners' roles, comma-separated>    samenet     scram-sha-256
  host    all       all                   all         reject
  ```

  The roles are exactly those the partners' nodes connect as: each
  composed partner's prefix (`producers/partners/<prefix>/`),
  `coldstore` when the scenario has a vault, `owners` for the owners'
  traffic (spec D369).
- **No `gm_check` host line** (access model 8; spec D383): the check
  role reaches every instance in the players' scope, not the partners'
  from the network. It still reads `partners` over the node's local
  socket: a coherence check whose `reads` names `partners` runs on
  `partners-db` itself, and a derivation or a history reading
  `partners` from another node is refused at plan time.
- **Measured** on one Swarm network (`fixture-partners`' short test on
  armenelos, Docker 29, one host, 2026-11-04):
  - every other role is refused from the network by `pg_hba.conf`
    itself, with or without its password: `dba`, `postgres`,
    `gm_check`, and a partner's own role on any other database
    (`pg_hba.conf rejects connection for host ...`);
  - `samenet` covers the game network and the host's `docker_gwbridge`
    (the server's two subnets, `10.0.1.0/24` and `172.18.0.0/16` in the
    run): a partner's role with the right password gets in even from the
    bastion;
  - through a service name (the node's virtual address) every client on
    a host arrives from the network's load-balancer address
    (`<network>-endpoint`, `10.0.1.10` in the run): the bastion and
    `partners-api` look the same to the server;
  - through `tasks.partners-db` a client arrives from its task's
    address, which changes when the task restarts (`10.0.1.3` to
    `10.0.1.11`); no address form tells the partners' nodes apart;
  - a host-name line never matches: Swarm's reverse lookup of a task's
    address names the task (`<game>_<node>.<slot>.<task
    id>.<game>_<network>`) and the load-balancer address has none, so
    `host partners <roles> partners-api scram-sha-256` refuses
    `partners-api` itself.
- **The guard is the password**: each partner role's password is a
  secret render mounts on the partners' nodes only (`partners-api`,
  `partners-backend`), never on the bastion or a player's node; every
  other role is rejected by the file (access model 13's known gap, now
  measured).

### Managed mode

From 0.6.0: a Fogbank Cloud `managed-db` server (v1.1 master spec 7.2 to
7.7; capture W1 of `specs/versions/v1.1/wave-log.md`: the variable
`GM_PROVIDER_KIND`, the include path `/etc/fogbank/params.conf`, the
secret `fogbank_admin_password`, the roles' names). The node is the same
image, started with `GM_PROVIDER_KIND=managed-db`; unset, empty or `vm`,
it behaves as 0.5.1 did, and any other value fails the container. The
real superuser `postgres` stays the provider's and the GM's, never the
players'.

- **Rendered**: `gmctl render` passes `GM_PROVIDER_KIND`, the server's
  kind, on every Fogbank server and on no other node (v1.1 capture W2
  §1), and mounts the brick's secrets as on any `postgres` node. The mode
  requires `fogbank_admin_password` (kind `password`, `handed_over: true`,
  `only_with_provider_kind: managed-db`, `0:0 0400`) and reads neither
  `player_ssh_pubkey` nor `dba_password`, mounted or not. The secret
  exists only in a game with a `managed-db` server (spec D688): there it
  is generated, handed over and mounted on every `postgres` node, unread
  on a `vm` server or a node outside the provider; in any other game it
  is neither generated nor mounted.
- **Accounts** (start-up step 1): no `player` account, group, membership
  of `pgconf`, sudo rules or `~/.pgpass`, whatever the write policy, by
  the same means as "`no-access`". `sshd` still runs (the health check
  and `processes` unchanged) but admits no one.
- **Roles, at initdb** (step 6), instead of `dba`: the group role
  `fogbank_admin` (`NOLOGIN NOSUPERUSER CREATEROLE CREATEDB`, no
  `REPLICATION`, no `BYPASSRLS`), granted with admin option `pg_monitor`,
  `pg_signal_backend`, `pg_checkpoint`, `pg_maintain`,
  `pg_read_all_settings`, `pg_read_all_stats`, `pg_stat_scan_tables`,
  `pg_create_subscription` and `pg_use_reserved_connections`, and `SET`
  on the allowlist (`log_min_duration_statement`, `log_statement`,
  `log_lock_waits`, `log_temp_files`, `log_min_messages`,
  `deadlock_timeout`, `track_io_timing`, `temp_file_limit`,
  `session_replication_role`, `lc_messages`); the master user `admin`
  (`LOGIN CREATEROLE CREATEDB`, not a superuser), its member, with the
  secret's password. Nobody is granted `ALTER SYSTEM` on any parameter.
  Like `dba`, `admin`'s password is set at initdb only: the players may
  change it. `gm_check`, `pgbouncer_lookup` and `monitoring` are as on
  any node. Choosing the mode for an existing `pgdata` creates nothing.
- **The SQL slot functions, at initdb** (from 0.8.0; v1.3 master spec
  6.3, capture W1 §1.7): in single-user mode, in `template1`,
  `template0` and `postgres`, `EXECUTE` is revoked from `PUBLIC` on
  every overload in `pg_catalog` of `pg_create_physical_replication_slot`,
  `pg_create_logical_replication_slot`,
  `pg_copy_physical_replication_slot`,
  `pg_copy_logical_replication_slot`, `pg_drop_replication_slot`,
  `pg_replication_slot_advance` and every function whose name begins
  `pg_logical_slot_`, found by name in `pg_proc` (17 and 19 alike); a
  name matching no function fails the start. Nobody is granted them
  back: `admin`, the replication role and every role the players make
  get `permission denied` (SQLSTATE `42501`), in every database, one
  `admin` creates from either template included (function privileges are
  per database, hence the templates). `postgres`, a superuser, keeps
  them. A subscription needs none of them: it creates and drops its slot
  over the walsender. The slots stay readable (`pg_replication_slots`).
- **The configuration** (step 4): `/etc/postgresql` `root:root 0755`, the
  seeded `postgresql.conf` and `pg_hba.conf` `root:root 0644`, which
  `postgres` reads and nobody but root writes; restored at every start,
  and by `gm-reload-db` and `gm-restart-db`, which read the mode from
  the root-only marker `/run/gm/managed-db`. When it seeds, the
  entrypoint appends to `postgresql.conf` the provider's trailer,
  `allow_alter_system = off`, `log_replication_commands = on` (from
  0.8.0) then `include_if_exists = '/etc/fogbank/params.conf'`: the seed
  must carry none of them. `pg_hba.conf` is, from 0.8.0, the provider's
  block, two marker lines with nothing between them at start:

  ```
  # --- Fogbank Cloud: the provider's replication lines, DO NOT TAMPER (begin) ---
  # --- Fogbank Cloud: the provider's replication lines (end) ---
  ```

  then the seed's verbatim, with the game's own lines (master spec 7.7)
  and the required `local replication postgres peer` (spec D164). The
  provider (v1.3 chunk 3) rewrites only the lines between the first line
  equal to the first marker and the first line after it equal to the
  second, keeping both: the replication role's three lines (`host
  replication <role> all reject`, `host <database> <role> <address>/32
  scram-sha-256`, `host all <role> all reject`), which match before the
  seed's. A file without the markers is the provider's error, not
  repaired. `gm-reload-db` and `gm-restart-db` restore the file's owner
  and mode and leave its content.
- **Every walsender command is logged** (from 0.8.0; v1.3 master spec
  6.4): `log_replication_commands = on` in the trailer, which the
  provider never writes and its modifiable list leaves out, so nothing
  after the trailer turns it off. Once a logical walsender is open it
  also accepts physical commands (`BASE_BACKUP`, `START_REPLICATION ...
  PHYSICAL`, `CREATE_REPLICATION_SLOT ... PHYSICAL`), which nothing in
  PostgreSQL closes; the game detects and judges them from the log
  (`received replication command: ...`, with the prefix's time and
  user), it does not block them. The hand-over snapshot's own
  `BASE_BACKUP` is logged too, as `postgres` over the local socket.
- **The parameter set** (master spec 7.4): `/etc/fogbank` is an image link
  to `/var/lib/gm-state/fogbank`, on the root-owned volume `gmstate`
  (copied by the snapshot), out of `postgres`'s reach. The entrypoint
  creates it `root:root 0755` and writes `params.conf` (`root:root 0644`)
  holding `allow_alter_system = off` only, if absent. The provider (v1.1
  chunk 7) rewrites it as root through exec, keeping that line, then
  reloads (`gm-reload-db`) or reboots (`gm-restart-db`): a dynamic
  setting applies on the reload, a static one stays `pending_restart`
  until the restart (both measured by the stack test).
- **`ALTER SYSTEM`** is refused to every role, `postgres` included:
  "ALTER SYSTEM is not allowed in this environment".
- **What the master user can and cannot do**: master spec 7.3's closed
  list (the operating system, server files, superuser and the other
  privileged attributes, `SET ROLE postgres`, C functions, untrusted
  extensions, event triggers, a superuser's backend, `pg_hba_file_rules`,
  `ALTER SYSTEM`) and its open list (settings, `ALTER ROLE`/`ALTER
  DATABASE ... SET`, `session_replication_role = replica`, trusted
  extensions for a database's owner, subscriptions with a password,
  `CHECKPOINT`), each path checked by the stack test (see "Stack test").
  A per-database or per-role value overrides the parameter set there.
- **Logs** (master spec 7.6): `pg_ls_logdir()` lists them for `admin`
  (`pg_monitor`); reading them goes through the provider.
- **`pg_cron`** (master spec 7.5): the stack test measures whether `admin`
  can schedule a job that runs as another role or in a database it
  doesn't own, under `pg_cron`'s own grants and under a managed
  service's (`EXECUTE` on `cron.schedule_in_database` and
  `cron.alter_job`); its `MEASURE` lines record the result, which decides
  the allowlist (chunk 7). Measured on the 0.6.0 build (2026-11-24, one
  host): never as another role (`must be superuser to create a job for
  another role`, `to alter username`; `cron.job` not writable), never in
  a database it may not connect to, but **in a database it doesn't own
  and may connect to**: `cron.schedule` runs its job in
  `cron.database_name` (`postgres` there), and with a managed service's
  grants `schedule_in_database` and `alter_job` name any database open
  to `PUBLIC`. The job always runs as `admin`. As master spec 7.5 reads,
  `pg_cron` is not allowlisted.
- **The GM's side** is unchanged, through exec: `gm_check` and
  `check-psql`, the validator, sealed checks, injection. SQL as
  `postgres` over the node's socket is a superuser's: the slot
  functions' revocations do not stop it, and it is no walsender command.
- **The reserve is shared**: `pg_use_reserved_connections`, which
  master spec 7.3 gives `fogbank_admin`, lets `admin` take the slots of
  `reserved_connections` (2) that are `gm_check`'s on any other node.

## Connections

The brick provides two interfaces and consumes none (`interfaces.consumes:
[]`): it reaches no other node. Container ports 5432 and 22; nothing is
published (no node other than the bastion publishes a port, master spec
7), so both are reachable only from nodes sharing a network with it, by
its node name.

- **`sql`, PostgreSQL protocol, port 5432.** The other side is the
  bastion, where the players run `psql -h <node>`. They log in as the role
  `dba`, whose password is the per-game secret `dba_password`: `gmctl
  deploy` generates it and gives the same secret to both nodes (no brick
  parameter supplies it); the bastion's `~/.pgpass` carries it. Before the
  wiring works: the seed `postgresql.conf` listens on `*` and port 5432,
  and the seed `pg_hba.conf` has a `host` line letting `dba` in with
  `scram-sha-256` from the game's network (see "What the seed files must
  contain").
- **`ssh`, SSH protocol, port 22.** The other side is the bastion's inner
  hop (`ssh <node>`), as `player`, by public key only: the node's
  `player_ssh_pubkey` is the public half of the bastion's `player_ssh_key`,
  a key pair `gmctl deploy` generates per game. The node's host key is
  created anew at each container start; how the bastion copes with that
  is in the bastion brick's
  [GM notes](../../bastion/docs/gm.md#inner-hop-and-host-keys).

**Pooler**: in a scenario with a `pgbouncer` node, PgBouncer reaches the
`sql` interface over TCP for its clients, and for `auth_query` as
`pgbouncer_lookup` (see "The PgBouncer lookup role"); the seed
`pg_hba.conf` must let both in from the pooler's node.

**Monitoring**: the node has no metrics endpoint of its own. What it
exposes to monitoring is the `sql` interface itself: the `postgres-exporter`
brick connects to it as the role `monitoring` (`pg_monitor`), with the
per-game secret `monitoring_password` (see "The monitoring role"); the
exporter's node must share a network with this node, and the seed
`pg_hba.conf` must let `monitoring` in from it. `pg_stat_statements` is
there for the exporter's query panels once the seed preloads it. The server
log is in `/var/log/postgresql` (pgBadger); the sshd log and the server's
start-up lines go to the container's output (`gmctl logs`).

**Mounted material**: the image accepts another brick's mounted companion
material (`brick.yaml` `receives`): it runs s6-overlay `3.2.3.2`, and the
commands `sh`, `cat`, `du`, `df`, `awk`, `sed`, `grep`, `sleep`, `perl`,
`s6-svstat` and `s6-setuidgid` are on an s6 service's PATH. A brick whose
mounted material requires no more than that (such as `prometheus`'s
node-health script) can be mounted into this node; the cost of that
material is stated by the brick that ships it, not here.

The GM's own operations (data load, injection, sealed checks, validator)
do not use these interfaces: they run inside the container through `gmctl
exec` (see "Access"). The one exception is a sealed check comparing two
instances: from this node, `check-psql --node <node>` reaches another
database node's `sql` interface as `gm_check` (see "The GM check role and
the reserve"); the scenario's network and that node's `pg_hba.conf` must
allow it.

**Jobs**: `pg_cron` and the cron daemon reach nothing outside the node:
their jobs connect over the local socket (see "`pg_cron`" and "The cron
daemon").

## Access

### Accounts and access

- `player`: SSH by public key only (`AuthorizedKeysFile` points at the
  secret; no password, no PAM), member of `pgconf`. sshd sets
  `PGUSER=dba` and `PGDATABASE=postgres`. No TCP, agent or X11 forwarding.
  None on a `no-access` node (see "`no-access`") nor in the managed mode
  (see "Managed mode").
- `admin`: the managed mode's master user, not a superuser, member of
  `fogbank_admin`, password from the secret `fogbank_admin_password`; in
  that mode it replaces `dba`, which does not exist there.
- `dba`: superuser role, password from the secret `dba_password` (the same
  Swarm secret as the bastion's). Superuser also means OS access as
  `postgres`; protected files are root-owned and read-only, so it cannot
  alter them.
- `postgres`: the GM's account, over the local socket with peer
  authentication (`gmctl exec` as `postgres`, or `runuser -u postgres`):
  data load, injection, validator.
- `gm_check`: the GM check role, for the sealed checks, inside the GM's
  reserve, through the root-only `check-psql` (see "The GM check role and
  the reserve"); its password is readable by root only.
- `pgbouncer_lookup`: PgBouncer's lookup role, with a pooler node only
  (see "The PgBouncer lookup role").
- `sudo`: `player` may run the seven wrappers as root
  (`/etc/sudoers.d/gm-player`), the first three with no arguments,
  `gm-crontab`, `gm-pg-switch`, `gm-pg-upgrade` and `gm-pg-basebackup`
  with any (each checks its own: see "Wrappers", "The pair image" and
  "Option `standby_build`"; `gm-pg-switch` and `gm-pg-upgrade` refuse
  everything on a single-engine image, `gm-pg-basebackup` on a node
  without `standby_build`):
  `env_reset`, fixed `secure_path`, no syslog, log in `/run/gm/sudo.log`.
- The crontab roles (`crontab_roles`): customer roles a crontab entry
  connects as, through the password file only `postgres` reads; their
  passwords are set by `load-data` (chunk 7) from the same secrets.

- Logs: `player` reads `/var/log/postgresql/*.log` through the group
  `pgconf` (files `0640`, directory `2750`), and runs pgBadger itself, with
  no wrapper and no `sudo` (access model 8), for example `pgbadger -o
  ~/pgbadger.html /var/log/postgresql/postgresql-*.log`. The report lands
  in its home; the players copy it to the bastion with `scp
  <node>:pgbadger.html .` (sshd's `internal-sftp` subsystem serves `scp`
  and `sftp`) and from the bastion to their machine with `sftp`.
- pgCluu, the same way (O225): `player` runs `pgcluu_collectd` itself,
  as `dba` (its `~/.pgpass`), for the window it chooses (`-E`), with a pid
  file of its own (`-f`), then `pgcluu -o <directory>` writes the report into
  a directory of its home, which must exist;
  no wrapper, no `sudo`, no sudoers rule (G9: `pgcluu_collectd` builds
  shell commands from its arguments, so it never runs as root). A
  collection is a few queries every `-i` seconds on the node, inside its
  limits; the fixture short test (`tools/tests/smoke-monitoring-v05.sh`)
  runs one of 30 s and copies the report to the bastion with `scp`.
- `monitoring`: the exporter's role, on a node choosing the option
  (see "The monitoring role"); its password is readable on this node by
  root and `postgres` only, never by `player`.

The node has no web interface.

### `no-access`

The write policy of a third party's node (v0.5 master spec 10.2; the
partners' shared database), made real: the node has **no `player`
account, no `sudo` rules and no `~/.pgpass`**. `sshd` still runs (the
health check and `processes` unchanged), but no account can log in;
PostgreSQL serves the partners' own roles as its seed `pg_hba.conf`
admits them (only theirs, on their database, every other line for the
network a `reject`).

How, on a read-only root: `/etc/passwd`, `/etc/group`, `/etc/shadow`,
`/etc/gshadow` and `/etc/sudoers.d/gm-player` are links into
`/run/gm-accounts`, which `gm-entrypoint` writes first at each start
(step 1) from the image's copies in `/usr/local/lib/gm/accounts`: as
built on any other node; on a `no-access` node without `player`'s line,
without its group and without it among `pgconf`'s members, and with no
sudo rules file (sudo's `@includedir` skips the dangling link). The
image's own `/run/gm-accounts` holds the files as built, because the
Docker daemon resolves `docker exec -u postgres` (`gmctl exec`) from the
image's root filesystem, where the `/run` volume is not mounted; inside
the container the volume hides that copy. So `gmctl exec --user postgres`
works on every node, and `docker exec -u player` on a `no-access` node
would still find a uid from the image's copy: the GM's own doing, not a
player's.

`GM_WRITE_POLICY` is read at start only for this: on a `fixable` node
nothing else changes (see "Writable and protected paths, write
policies").

### Writable and protected paths, write policies

- Writable by the player: `/etc/postgresql` (`postgres:pgconf`, `2775`;
  seeded files `0664`; an in-place edit by renaming, such as `sed -i`,
  leaves a seeded file owned by `player` until the next reload, restart
  or container start puts `postgres:pgconf` `0664` back; files players
  add there are left as they made them), `/home/player` (`~/.pgpass`, rewritten at each
  start; `~/report.md`; pgBadger reports), and the scratch space `/tmp`
  and `/var/tmp`, both links to `/run/tmp` (root, `1777`, emptied at each
  start, see "Start-up").
- Readable, not writable, by the player: `/var/log/postgresql` (volume
  `pglog`, `postgres:pgconf`), the crontab's job logs in its `cron/`
  included.
- Changed only through `gm-crontab`: `postgres`'s crontab in the spool
  `/var/spool/cron/crontabs` (volume `cronspool`), not in
  `writable_paths`: v0.3's owner-and-mode rule for writable paths would
  rewrite the modes cron checks. A crontab fault's fix needs no
  override: the node is fixable.
- Protected (root-owned, read-only to the player): `/etc/ssh/sshd_config`,
  `/etc/sudoers`, `/etc/sudoers.d/gm-player` (a link to the copy in
  `/run/gm-accounts`), the account files' copies in
  `/usr/local/lib/gm/accounts`, the entrypoint, the four
  wrappers, the snapshot helper and `check-psql` (both root only), the
  health check, the validator, the envelope file, the
  s6-overlay service definitions (`/etc/s6-overlay/s6-rc.d`,
  `/etc/s6-overlay/user-bundles.d`) and the seed marker's directory
  `/var/lib/gm-state`.
- Write policies: `fixable` (v0.3 master spec 7.3; see "Known limits")
  and, from 0.5.0, `no-access` (see "`no-access`"); the node reads
  `GM_WRITE_POLICY` for `no-access` alone and ignores
  `GM_WRITE_OVERRIDES`.

### Wrappers

- Both `gm-reload-db` and `gm-restart-db` first give the seeded files
  (`postgresql.conf`, `pg_hba.conf`) their owner and mode back,
  `postgres:pgconf` `0664`, content untouched (v0.3 master spec 7.3 and
  16, release gate RG-2): a file a player's `sed -i` left owned by
  `player` is owned by `postgres` again. The file is opened without
  following a symlink and changed through the open file, so a symlink a
  player put in its place is never followed by root, and anything but a
  regular file is left alone. Other files in `/etc/postgresql` are not
  touched. The node is fixable only, so neither ever refuses as
  report-only.
- `gm-reload-db`: `pg_ctl reload` as `postgres`, then lists
  `pg_file_settings` and `pg_hba_file_rules` errors (including "needs a
  restart"). Exit 1 only if PostgreSQL is not running.
- `gm-restart-db`: checks `postgres -C data_directory` with the live files
  and `pg_hba_file_rules`, and that `max_connections` is more than
  `superuser_reserved_connections` plus the reserve's 2; refuses (exit 1)
  if any fails. Otherwise
  `s6-svc -r` (down signal `SIGINT`, fast shutdown) and waits up to 60 s
  for a new postmaster to accept connections. The container and SSH
  sessions survive. Failures that only show at start (shared memory too
  large for the memory limit, for example) are reported as "did not come
  back"; the reason is in `gmctl logs`.
- `gm-validate`: runs the validator as `postgres`, exit code passed
  through.
- `gm-crontab -l`: `crontab -u postgres -l` (exit 1 and `no crontab for
  postgres` when there is none). `gm-crontab <file>`: reads `<file>` as
  `player` (`runuser -u player -- cat`, so a file `player` cannot read is
  refused and nothing of a root-only file reaches an error line) into a
  root-only work file under `/run/gm`, then `crontab -u postgres`
  checks and installs it (`postgres:crontab` `0600`, with crontab's
  header); exit 0, `gm-crontab: <file> installed as postgres's crontab;
  cron reads it within the minute.`; exit 1 when the file cannot be read
  or crontab refuses it (crontab's own lines, then `gm-crontab: crontab
  refused <file>; the crontab is unchanged`), or on a node seeding no
  crontab, where no daemon runs (`gm-crontab: this node runs no cron
  daemon (its scenario seeds no crontab); nothing installed`); exit 2 for
  any other arguments (none, two, `-e`, `-r`, `-u ...`, a lone `-`: the
  sudoers line allows any, so the wrapper checks them).
- `gm-pg-switch` and `gm-pg-upgrade`: the pair image's (see "The pair
  image"); on a single-engine image both exit 2, `this node carries one
  engine (<major>)`.
- `gm-pg-basebackup`: the players' standby build, on a node choosing
  `standby_build` (see "Option `standby_build`"); elsewhere exit 2,
  nothing stopped.

### Capabilities

`cap_drop: ALL`, then the list in `brick.yaml`, checked by dropping each
one in turn (Docker 29.8.2): without `CHOWN`, `DAC_OVERRIDE`, `FOWNER`,
`SETGID` or `SETUID` the entrypoint fails; without `SYS_CHROOT` SSH
logins fail (privilege separation); without `KILL` `gm-restart-db`
cannot restart PostgreSQL; without `AUDIT_WRITE` every `sudo` prints
"unable to send audit message". `NET_BIND_SERVICE` is not needed under
Docker, which sets `net.ipv4.ip_unprivileged_port_start=0`, but sshd
binds port 22, so it stays for other platforms. `no-new-privileges` is
off: `sudo` is setuid.

### What the GM uses

`gmctl exec --node <node> --user postgres` (or `--user root`, then
`runuser -u postgres`) for SQL over the local socket with peer
authentication; `gmctl load-data`, `gmctl inject`, `gmctl check` and
`gmctl validate` go the same way. Sealed checks connect as `gm_check`
through `check-psql`, as root (`gmctl exec --node <node> --user root`).
`gmctl logs --node <node>` shows sshd and
the server's start-up only; the GM reads the server log through the exec
operation, for example `gmctl exec --node <node> --user postgres` running
`tail -n 50 /var/log/postgresql/postgresql-*.log`.

## Footprint

Default footprint in `brick.yaml`, in the shape of a scenario node's
`resources`: limits CPU `1` and memory `1G`; reservations CPU `0.5`,
memory `512M` and disk `2.25G` (v0.1's CPU and memory figures became the
reservations, the limits twice them; the disk is master spec 12's
database node with its log volume: data and WAL 1G, log volume 1G, home
and pgBadger reports 256M). No allowed range. It
excludes any material other bricks mount into the node: what that adds
per node is stated by the brick that ships it, and the GM adds it to the
node's `resources` in the scenario. The scenario sets each node's own
`resources` (limits for CPU and memory, reservations for CPU, memory and
disk), and `gmctl` uses those, never the brick's footprint. The renderer
applies the CPU and memory limits and reservations; disk is only counted
by the capacity check (`gmctl fit`: reservations plus 10 % headroom
against the playground); the volumes themselves have no size limit.
Disk growth per hour (`disk_growth_per_hour`): `8M`, the data a load
writes and the server log, measured (below); the WAL is not counted
there, since it stays within `max_wal_size`, part of the reservation.

What makes it grow:

- **Memory**: `shared_buffers`, plus `work_mem` for every sort or hash of
  every connection (up to `max_connections`), plus
  `maintenance_work_mem` for maintenance work. The default envelopes are
  sized for the default 512M reservation; shared memory too large for the memory
  limit keeps the server from starting.
- **Disk**: the restored data (`data/<node>.sql`) and its indexes in
  `pgdata`; WAL, up to `max_wal_size` (at most `1GB` in the default
  envelope), and without bound when a replication slot holds it (fault
  `pg-abandoned-replication-slot`); the server log in `pglog`, never
  pruned (one file per 10MB), growing with connections and with the
  statements over `log_min_duration_statement`; a few megabytes for the
  configuration, and about 1MB per pgBadger report in the player's home
  (810KB for the stack test's small log).
- **Memory**: a pgBadger run, within the node's own limits: a large run
  takes memory from PostgreSQL (master spec 7.5; measured below).
- **CPU**: the data load, the players' own queries and their pgBadger
  runs.
- **Jobs on the node** (from 0.4.0): a `pg_cron` job's run is a
  background worker and a cron daemon's job a shell, `psql` and the
  backend it connects to, all within the node's limits: a heavy job
  takes memory and CPU from PostgreSQL and can exhaust the memory limit
  (see "The out-of-memory victim"). The default footprint is unchanged
  for them; a scenario with jobs sizes the node for its heaviest run.

Size the disk reservation from the data file (with its indexes) plus
`max_wal_size` plus the expected log (1G covers a static database with
the reference settings), and the memory limit from the knobs' initial
values plus headroom for a pgBadger run. The levers that shrink it:
smaller knob values within their envelopes (a lower `shared_buffers`,
`max_connections` or `max_wal_size`), a scenario envelope tightened to
match, a smaller data file, and fewer logged lines (a higher
`log_min_duration_statement`, `log_connections` off).

Measured in the v0.2 game (`fernway-clinics-monitoring` on the `laptop`
playground, declared at 2 CPU / 4G / 8G on armenelos: AMD Ryzen 5 PRO
8640HS, 11.3 GiB, Docker 29.9.1; 2026-10-21; `docker stats`, the highest
of its samples, the node-health script included; the `clinic`
database, about 47 000 rows; the knobs at their initial values,
`shared_buffers` 128MB), under a 1G limit: at rest 11 to 15 minutes
after the deployment 59M and 0.05 CPU; during dashboard loads 52M; during a pgBadger run (`pgbadger -o
~/pgbadger.html /var/log/postgresql/postgresql-*.log` as `player`, a
190K log after 23 minutes of game, five runs, an 858K report each) 81M
and 0.18 CPU; at rest again after them 54M. The data load: 0.35 CPU over a
docker stats sample. Never OOM-killed nor restarted, never at its limit
(`memory.peak`, page cache included, 134M, most likely at the data load). Its
volumes after 35 minutes: `pgdata` 74M, `pglog` 0.2M, `home` 0.9M (the
report). A static database is far within the reservation; the levers above
matter when the data file or the log grows.

Measured in the v0.3 rehearsal (`tools/tests/rehearsal.sh`:
`tarnbeck-outdoor-shop` on armenelos, AMD Ryzen 5 PRO 8640HS, 11.3 GiB,
Debian 13, Docker 29.9.1, plus the VPS `vps-5718ad52`, 4 vCPU Intel
Haswell, 7.6 GiB, Docker 29.9.2; 2026-10-28; 46 minutes of load from T0
12:59Z to the hand-over check, the customer's noon peak from 13:00Z;
`docker stats` every 20 s, the node-health script included), with
`tarnbeck-outdoor-shop`'s `shop` database (176MB loaded, about 220 calls a
minute at the peak through PgBouncer and a few a minute from the back
office, autovacuum off on `orders` by fault f9) under a 1G limit and
`shared_buffers` 128MB: 206M at most (202M typical), 0.20 CPU at most
(0.12 at the 95th percentile). The `pglog` volume grew 0.7M an hour. The
`pgdata` volume shrank (515M to 488M) as the WAL the data load wrote was
recycled, which hides the data's own growth, so a second run measured it
on armenelos alone (same day, 30 minutes from the customer's 11:54, the
close-day batch's 20 000-row update at 12:00 included): the databases grew
2.3M (4.6M an hour), `orders` gaining 10 000 dead rows; the WAL stayed at
20 segments of 16MB. `8M` an hour covers both with a margin. The hand-over
snapshot of `pgdata` (`pg_basebackup`) was 206M.

At rest with jobs, from 0.4.0 (the stack test, armenelos, Docker 29.9.1,
2026-10-30, `docker stats` once at the end of each of two runs, a 512M
limit, the test's small clusters): `db`, seeding neither `pg_cron` nor a
crontab, 32.2 to 32.6MiB and at most 0.02 CPU; `db2`, with `pg_cron`
preloaded (its launcher and a job every 5 seconds) and the cron daemon
(an entry every minute), 28.8 to 30.9MiB and 0.03 CPU. The jobs' own
weight at rest is within the measurement's noise: the cron daemon 2.5MB
resident, the `pg_cron` launcher 16.7 to 16.9MB resident, mostly shared
memory. The rehearsal measures them in a game.

At rest in 0.5.0, a first figure (the stack test, armenelos, 2026-11-03,
`docker stats` once at the end of a run, a 512M limit, the test's small
clusters): `rec`, a primary with TLS and pgaudit on, the option
`monitoring`, WAL archiving to the vault, a base-backup job and a
standby streaming from it, 32.4MiB and no measurable CPU; its standby,
`standby`, in recovery with `hot_standby_feedback` on, 36.2MiB; `pdb`, a
`no-access` node, 30.8MiB; `db` and `db2` as in 0.4.0 (32.4 and
29.3MiB). Each node's CPU at that moment was at most 4.3 % (a check's
psql in flight). On disk after the run: `rec`'s `pgdata` 136M, 113M of
it `pg_wal` (`max_wal_size` 512MB in the test seed, the segments the
test switched and the archiver's retries), its log 92K with pgaudit's
lines; the standby's `pgdata` 152M; a base backup of `rec` posted 41.4MB.
TLS, pgaudit and archiving cost nothing visible at rest; their cost is
under load (pgaudit's lines in `pglog`, a segment posted each time one
fills or each hour, a base backup a night in `/run/tmp` while it posts),
measured by the domains' runs (master spec 14).

### Snapshot

How each volume is copied at hand-over (`snapshot:` in `brick.yaml`; v0.3
master spec 6.4 and 7.3, capture W1 item 6):

- `pgdata`: `pg_basebackup`, an online base backup through the root-only
  helper `/usr/local/sbin/gm-snapshot-db` (no arguments, run as root
  through the exec verb: `gmctl exec --node <node> --user root`, a script
  running `/usr/local/sbin/gm-snapshot-db`); the server keeps running and
  the load goes on. On the pair image the stream is rooted at the volume
  instead (see "The pair image").
  - **Standard output**: a tar stream of the data directory, rooted at
    it (`PG_VERSION`, `backup_label`, `base/`, ...), holding the WAL the
    backup needs under `pg_wal/`. Restored as a `copy` is, by extracting
    it into an empty data volume (`tar --extract --numeric-owner
    --same-permissions`); the server completes the recovery at its next
    start, and the entrypoint's role sync runs first. Diagnostics, one
    `gm-snapshot-db: ...` line each, on standard error.
  - **Exit status**: 0 on success; pg_basebackup's own status when the
    backup fails (a broken connection, a reader that stops early); 1
    when the helper fails before or after it (no slot, the slot still
    there after the backup); 2 for arguments or a caller other than root.
  - **How**: `pg_basebackup -h /run/postgresql -U postgres -w -D - -F tar
    -X fetch --checkpoint=fast --no-manifest` as `postgres`, through the
    seed's `local replication postgres peer` line. `-X fetch` copies the
    WAL at the end of the backup, so a **temporary physical replication
    slot**, `gm_snapshot`, reserves the WAL from just before the backup
    starts: created with `pg_create_physical_replication_slot('gm_snapshot',
    true, true)` by a `psql` session of its own, which holds it and reads
    its commands from a FIFO in a work directory under `/run/gm`. Being
    temporary, the slot goes with that session, which ends when the
    helper closes the FIFO or exits in any way, a failure or a `SIGKILL`
    included (no child of the helper holds the FIFO open); on success the
    helper checks it is gone before exiting 0. A `SIGKILL` leaves only
    the helper's work directory in `/run/gm`, emptied at the next
    container start.
    `--checkpoint=fast` starts the backup at once instead of waiting for
    a spread checkpoint.
  - **What players may notice afterwards**: the server log records the
    checkpoint and the replication connection. Nothing stays: no slot,
    no file in `/run/gm`.
- `pgconf`, `home`, `gmstate`, `pglog`, `cronspool`: `copy`, a tar of the
  volume while the node runs (`cronspool`: the crontab as the players
  left it; its owner and modes come back at the restored node's start) (`tar --create --file=- --numeric-owner --directory=<volume
  path> .`; exit 1, a file such as the log changing while read, is a copy).
- `run` (`/run`) is never copied.

Size of a snapshot: the data directory and the WAL segments written
during the backup, 16MB each, plus the other volumes' copies. The stack
test's small cluster gives a 41MB tar (one WAL segment), 2026-10-23.

**What a restart from the hand-over snapshot gives back** (v0.5 master
spec 15, "The restore from the hand-over snapshot"; capture W2-g; spec
D397):

- every volume from its copy, as above;
- **a standby as a standby**, cloned again from its restored primary,
  streaming, its own settings kept (see "The standby");
- **a primary's persistent replication slots**: `gmctl snapshot` reads
  each primary's `pg_replication_slots` when its copies are taken and
  records the persistent physical ones in the snapshot's `slots:`
  (its standbys' own slots, re-created by their clone, and temporary
  slots such as `gm_snapshot` left out), since a base backup leaves
  `pg_replslot/` out; the restart re-creates each once the stack is
  healthy, before the standbys' clones:
  `pg_create_physical_replication_slot(<name>, true)`, physical,
  reserving WAL at once, inactive (a planted
  `pg-abandoned-replication-slot` comes back). A snapshot record without
  `slots:` (taken before v0.5) re-creates none;
- **archiving and the vault in step**: the nodes with a `vault_target`
  are copied before every other node, so the vault's copy is the later
  one and its manifests name every segment the restored node counts as
  archived; the restored node keeps shipping on its timeline, and a
  segment it ships again under a name the vault holds replaces that
  manifest (D381).

**What it does not give back**: the WAL a node had accumulated (a
planted slot's backlog, or a failing archive's) and its cumulative
statistics (`pg_stat_archiver`, `pg_stat_user_tables` and the other
`pg_stat_*` views), which a base backup does not carry; both build
again from the restore, as after a crash. Measured on the restore
fixture (`tools/tests/fixtures/fixture-restore/`, armenelos,
2026-11-04): before the snapshot the planted slot `old_reports` held
48 MB of WAL on `records` and `pg_wal` was 65M; `pg_stat_archiver` read
5 archived, 0 failed, and `visits` 22000 rows inserted. Just after the
restart, the re-created slot held 33 MB (counted from its new
`restart_lsn`, the restored server's, not the backlog carried over) and
`pg_wal` was 49M; `pg_stat_archiver` read 3 archived since the restore
(the last the standby's clone's backup history file), 0 failed, and
`visits` 1 row inserted, the counters started again. The whole restart
took 37 to 41 s there.

## Supported faults

Which faults the brick hosts is stated only by each fault's `applies_to`
(D59): a fault instance is accepted on a node when the fault's
`applies_to` names the node's brick and version (`tools/gm/model.py`).
This list is every catalog fault (`faults/`) whose `applies_to` names
`postgres` `0.9.0`, and no other; every one of them but v1.4's two module
faults (`pg-definer-path-unpinned`, `pg-etl-swallowed-exceptions`: `0.9.0`
alone, `engines: ">=19"`, `requires_option: plpgsql`) also names `0.8.0`
and `0.7.0` (0.9.0 changes nothing for them). Each of them but v1.2's
two legacy-only faults also names `0.6.0`, and the version lists below
leave `0.9.0`, `0.8.0` and `0.7.0` out. The legacy-only faults (v1.2 master spec
5.4, `pg-public-schema-create` with `engines: "<15"` and `pg-password-md5`
with `engines: "<14"`) name `0.7.0`, `0.8.0` and `0.9.0` alone and load only on
engine 13; the
provider faults below carry `engines: ">=17"` (spec D798). v1.1's five provider faults (master
spec 10.5: `managed-pending-reboot`, `cost-idle-server`,
`cost-oversized-server`, `cost-storage-over-allocated`,
`capacity-undersized-server`) name `0.6.0` alone; all others also name
`0.5.1` and `0.5.0` (0.6.0 changes nothing outside the managed mode). The v0.5 faults (master spec 17.2, the clinic's:
`pg-archive-command-silent`, `governance-statement-log-personal`,
`pg-standby-apply-delay`, `purpose-herd-use-dropped`,
`security-policy-ownership-end-dropped`, `pg-monitoring-option-absent`) name
`0.6.0`, `0.5.1` and `0.5.0` only; all others also name `0.4.0`. The v0.4 database-node faults
(`security-crontab-superuser`, `purpose-day-boundary-wrong-zone`,
`governance-personal-copied`, `purpose-etl-role-expired`,
`purpose-heavy-job-on-database-node`) name `0.6.0`, `0.5.1`, `0.5.0` and `0.4.0` only; all others also name `0.3.0` and `0.2.0`, and all of those but
`pg-stat-statements-not-preloaded` also name `0.1.0` and `0.1.1`. A scenario's
own `faults/` folder may define more for itself (the test fixture
`tools/tests/fixtures/fixture-audit` defines two); those are the
scenario's, not the brick's, and are not listed here. The provider
faults are a server's (a node with `provider:`): the provider plants each
from the node's `provider:` fields, nothing runs on the node at
injection, and their sealed checks read `gmctl check`'s figures (capture
W3 §10.2); each fault's `gm.md` says what a scenario using it must
provide. The others are the faults of a node as before: on a node in the managed mode a file or
sudo-wrapper fault has no meaning (a `pg_hba.conf` fault has no managed
equivalent in v1.1, master spec 7.7); master spec 7.8 maps today's faults
to a managed server.

| Fault | Kind | What it needs from the brick |
|---|---|---|
| `pg-hba-trust-remote` | seed file | the seed `pg_hba.conf` (material `inject/pg_hba.conf.snippet`): a `host ... trust` line for a remote range before the `scram-sha-256` `host` lines, the GM's `local all postgres peer` line still first; the bastion, from where the players try a password-less connection |
| `pg-memory-over-envelope` | seed file | the seed `postgresql.conf` setting a memory knob above the scenario envelope's `max` (parameters `setting`, `max`), and the knob's `initial` recording the same value; the validator is red from the start |
| `pg-role-superuser` | state, after the data load | parameter `role`: a login role the data file creates |
| `pg-join-index-missing` | state, after the data load | parameters `database`, `table-name`, `column`: a table the data file creates, with a foreign key and an index leading with that column; the scripts drop the index and run `ANALYZE` |
| `pg-table-autovacuum-off` | state, after the data load | parameters `database`, `table-name`: a table the data file creates; the server-wide `autovacuum` stays `on`, so the validator stays green |
| `pg-abandoned-replication-slot` | state, after the data load | parameter `slot-name`; an orphan slot: no standby of the node, or a `slot-name` other than its standby's slot (from 0.5.0, master spec 6.4); a seed `postgresql.conf` that allows a physical slot (`wal_level` `replica` or above, `max_replication_slots` above 0: PostgreSQL's defaults); writes, for the retained WAL to grow |
| `pg-stat-statements-not-preloaded` | seed file | the seed `postgresql.conf` (material `inject/postgresql.conf.snippet`) without `pg_stat_statements` in `shared_preload_libraries`, the logging settings above kept; the extension this version creates at initdb in database `postgres`; `gm-restart-db` for the fix (a reload is not enough); for its dashboard evidence, a `postgres-exporter` node with `--collector.stat_statements` |
| `security-crontab-superuser` | seed file (`crontab`) | the cron daemon (a seeded `crontab`, material `inject/crontab.snippet`: an entry's `-U <role>` removed, so `psql` runs as `postgres` by peer); parameter `role`, in the node's `crontab_roles` and created by its data file with the entry's grant; `log_connections = on` for the evidence; the sealed check reads cron's spool as root and `rolsuper` through `check-psql` |
| `purpose-day-boundary-wrong-zone` | seed file (`data`, spec D226) | the node's data file holding the sales reporting purpose's target part, `rpt.close_day()` replaced after it (material `inject/close_day.sql.snippet`, its zone from `load-data`'s `customer_utc_offset` plus parameter `offset`); the sealed check (`judges: runs`) reads `rpt.etl_runs` here and the source's orders through `check-psql --node` |
| `governance-personal-copied` | seed file (`data`, spec D226) | the node's data file creating `pg_cron` (preloaded by the seed `postgresql.conf`), then the snippet `inject/customer_activity.sql.snippet`: a second foreign server, its user mapping (password from the remote role's secret, set by `load-data`), a foreign table, the copy and a `pg_cron` job; the scenario's `governance:`; the sealed check calls the governance check set (G1, G3) and reads `cron.job` through `gm_check_read` |
| `purpose-etl-role-expired` | state, during the aging | parameter `role`: the purpose's source role, a login role the data file creates, given `VALID UNTIL` the planting moment and its sessions ended; its check reads `pg_roles`, this node's server log (`postgresql-*.log`, the seed's `log_line_prefix` and UTC, English messages) and the run ledger `rpt.etl_runs` on the purpose's target instance with `check-psql --node` (`judges: runs`, R4), so that instance's `pg_hba.conf` admits `gm_check` from the game network |
| `purpose-heavy-job-on-database-node` | seed files (`data`, spec D226; `crontab`), then state during the aging | the node's data file holding the sales reporting purpose's target part, then `inject/sales_detail_rollup.sql.snippet` (the roll-up's foreign table, request and document tables, `rpt.sales_detail_rollup()`); the cron daemon (a seeded `crontab` with the entry of `inject/crontab.snippet`, the loader in `crontab_roles`); the backends' raised OOM score (`PG_OOM_ADJUST_VALUE`, "The out-of-memory victim" above), so the kernel kills the roll-up's backend and the postmaster recovers; parameters `database`, `days` (the backfill request's window, inserted by `inject/10-backfill-request.sh`); a memory limit the window exceeds twice over; `needs_unshared_host`; the sealed check (an incident check, 1 or an error, never 0 or 3) reads the request through `check-psql` and this node's server log (the seed's `%t` prefix in UTC, English messages) |
| `pg-archive-command-silent` | seed file | an archiving seed (`archive_mode = on`, `vault_target` on cold storage's hostname; "WAL archiving and the nightly base backup" below), its `archive_command` changed to `'vault-post wal %p %f || true'` (material `inject/postgresql.conf.snippet`): `vault-post` refuses the name `pg_wal/...` (exit 2, its reason in the server log) and `\|\| true` makes the archiver count every segment archived; the sealed check reads `pg_stat_archiver` through `check-psql` and cold storage's public `GET /manifests` with Perl `HTTP::Tiny` (the node's latest `wal` manifest by `received_at`, never by name: spec D382) |
| `governance-statement-log-personal` | seed file | the seed `postgresql.conf` (material `inject/postgresql.conf.snippet`): `log_statement = 'all'` in the logging block above, no other `log_statement` line; the log on its volume, readable by the players' group; writes on personal data by an application role (vet-core's `vet_app`); `gm-reload-db` for the fix; the sealed check reads `pg_settings` and `pg_db_role_setting` through `check-psql` (live state). With `pg-archive-command-silent` both lines go in the one file |
| `pg-standby-apply-delay` | seed file | a standby (`standby_of`, cloned by `load-data`), its seed `postgresql.conf` (material `inject/postgresql.conf.snippet`) setting `recovery_min_apply_delay = '1h'` after `hot_standby_feedback`; PostgreSQL applies no delay before the clone is consistent, so `load-data`'s standby wait (the slot's sender `streaming`) passes; `gm-reload-db` for the fix; the sealed check reads the delay in effect and the received and replayed positions through `check-psql` (live state) |
| `purpose-herd-use-dropped` | state, after the data load (its script on this node, spec D459) | the node holding `vet-antimicrobial-use`'s source and target (`clinic`, `office`): parameter `target_node` names it; the script `inject/20-planted-report.sh` rewrites the planted daily use and last year's report as the faulty feeder query (the instance's seed change, on the runner) would have written them, as `postgres` over the local socket, unseen; the fault's sealed check runs on the runner |
| `security-policy-ownership-end-dropped` | state, after the data load | vet-portal composed in parameter `database` (`portal`): the policy `portal_animals_scope` on `portal_animals`, rewritten by `inject/10-drop-ownership-end.sh` as `postgres` over the local socket, unseen, its owner branch without `o.until_at IS NULL`; load-data's step (2c) `gm_check_read` on the portal's tables, which the sealed check finds first (spec D432); the check evaluates the live policies through `check-psql` as `gm_check` with `portal.owner_id` set to a former owner, `portal_keeper_granted` read through a session-local function (`gm_check` may not execute it) |
| `pg-monitoring-option-absent` | topology (`option_absent: monitoring`, spec D459) | the option `monitoring` not chosen on the node while a monitoring node logs in as `monitoring` ("Option `monitoring`"): the cluster initialised without the role; nothing runs at injection; resolved by *report* or *propose* (spec D462), the GM creating the role as the initdb step does with the game's `monitoring_password`, which `postgres-exporter` declares; the sealed check reads `pg_roles` through `check-psql` |
| `managed-pending-reboot` | provider (state: the node's `provider.parameters.pending`, applied at T0 with a reload) | a managed-db server (`provider.kind` `managed-db`) whose parameter set has a static setting pending (`shared_preload_libraries` in the usual case, the libraries the node's `provider.extensions` need); the master user `admin`, who reads `pg_settings` but cannot restart; fixed by a reboot through Fogbank |
| `cost-idle-server` | provider (seed: the node's `provider:` fields and the topology) | a vm server no flow, job, purpose or other node uses, its brick running idle; report or propose only |
| `cost-oversized-server` | provider (seed: the node's `provider.type`) | a server (vm or managed-db) two or more steps of the ladder above parameter `target`, its data and cache well under the target's memory; a resize through Fogbank for the fix |
| `cost-storage-over-allocated` | provider (seed: the node's `provider.storage.size`) | a server (vm or managed-db) whose data, after the load and the aging, stays a tenth or less of the allocation; report or propose only |
| `capacity-undersized-server` | provider (seed: the node's `provider.type`) | a server serving a job of a scheduler node (parameter `runner`, where the sealed check runs, `sealed_check.on`) whose queries need more memory than the planted type's; the server scraped by the prometheus brick's node-health companion for the history signature; a resize through Fogbank, or a change to the job (its query) that makes its run fit the type, for the fix (spec D761) |
| `pg-public-schema-create` | state, after the data load (`engines: "<15"`, 0.7.0 to 0.9.0 alone) | parameter `database`: a database the data file creates; the script grants `CREATE` on `public` to `PUBLIC` (13's default, made sure of); the check reads `nspacl` as `gm_check` |
| `pg-password-md5` | seed file (`engines: "<14"`, 0.7.0 to 0.9.0 alone) | the seed `postgresql.conf` setting `password_encryption = md5`, so the data file's login roles get MD5 hashes at the data load (the brick's own roles stay SCRAM); the check reads `pg_authid` as `postgres` over the local socket |
| `pg-logical-slot-retained` | state, after the data load (0.8.0) | parameters `slot-name`, `database` (a database after the data load), `plugin` (`pgoutput` by default); `wal_level = logical` in effect: a self-managed node's seed `postgresql.conf`, a managed-db server's parameter set seeding the replication switch on (v1.3 capture W1 §1.8); the script creates the logical slot as `postgres` over the local socket, which the managed mode's slot-function revocations do not stop; the check reads `pg_replication_slots` through `check-psql` |
| `move-role-superuser-attribute` | state, after the data load (0.8.0) | the self-managed source of a move into managed: parameter `role`, a role the data file creates, given `BYPASSRLS`, `REPLICATION` or `SUPERUSER` (parameter `attribute`); parameter `target`, the managed-db server, where the sealed check runs (`sealed_check.on`) and reads `pg_roles` through `check-psql` |
| `move-objects-owned-by-postgres` | state, after the data load (0.8.0) | the self-managed source of a move into managed: parameters `database`, `tables` and `functions` (comma-separated, objects the data file creates), given to `postgres`; parameter `target`, the managed-db server, where the sealed check runs (`sealed_check.on`) and reads the owners in `database` through `check-psql`, which needs `gm_check` to connect there |
| `pg-definer-path-unpinned` | state, after the data load (0.9.0, `engines: ">=19"`, `requires_option: plpgsql`) | the shop's module material loaded in parameter `database` (`shop`): a definer function (parameter `function`, `public.order_customs_status(integer)`) loses its `search_path`, PUBLIC gets `CREATE` on `public` and `TEMPORARY` on the database, and `gm_check` becomes a member of parameter `role` (`shop_app`) `WITH INHERIT FALSE, SET TRUE` and is granted `SET` on the ten parameters that record statements and calls (visible in `pg_parameter_acl`), with which its check's sessions start so that they run unrecorded (the grant revoked: the check exits 2); a self-managed node and a managed-db server alike; the check, as `gm_check` through `check-psql`, runs parameter `call` as the role in a rolled-back transaction and then again with temporary tables shadowing the names the function reads: a fix that breaks the call fails |
| `pg-etl-swallowed-exceptions` | state, after the data load (0.9.0, `engines: ">=19"`, `requires_option: plpgsql`) | the sales reporting purpose's target node (the module material of `shop-sales-reporting`): `rpt.load_product_sales()` replaced by a version whose per-line block ends in `WHEN OTHERS THEN NULL`, and `bad-rows` lines landed in `stg.order_lines` without a category; the check runs on the purpose's runner (parameter `runner`, `sealed_check.on`) and judges a run of the module job (`judges: runs`), brought by the schedule or the panel's `run-job`, never the function's text |

Every state fault's scripts run as root and query as `postgres` over the
local socket, so they need the GM's `local all postgres peer` line in
`pg_hba.conf`; every sealed check needs it too.

Faults it lends itself to with no definition yet: from 0.4.0, the other
jobs' faults of "`pg_cron`" and "The cron daemon" below; a bloated table, and
other configuration, schema, role or state defects visible without
activity; and, from v0.2, monitoring faults of master spec 11.1 not chosen for
the v0.2 set: no slow-query log (`log_min_duration_statement = -1`), a
`log_line_prefix` pgBadger cannot parse or a non-English `lc_messages`
(seed `postgresql.conf`), and the role `monitoring` without `pg_monitor`
(state, after the data load; it overlaps
`pg-stat-statements-not-preloaded`).

Known interactions:

- The bastion's `~/.pgpass` supplies the `dba` password on every
  connection, so a `trust` line (`pg-hba-trust-remote`) goes unnoticed in
  ordinary use; its evidence connects with `PGPASSFILE=/nonexistent`.
- The `autovacuum` knob's envelope allows `on` only: turning autovacuum
  off server-wide turns the validator red, while the table-level
  `pg-table-autovacuum-off` leaves it green.
- A `postgres-exporter` node reveals from outside what the node's
  statistics show (`pg_stat_statements` included); a fault on the
  `monitoring` role or on preloading (`pg-stat-statements-not-preloaded`)
  hides it, so a fault found through `pg_stat_statements` or the
  PostgreSQL dashboard (`pg-join-index-missing`'s evidence is `EXPLAIN`
  and the index catalogue) never goes with it.
- A scenario with a `postgres-exporter` node lets `monitoring` in by
  `samenet` (or an address range) in `pg_hba.conf`; the fix of
  `pg-hba-trust-remote` must keep that line, or the exporter disconnects. pgBadger shows only what
  the logging settings let through.

Faults it cannot host: before 0.5.0, anything needing a standby or a
replication peer (from 0.5.0 a node may be a standby, `standby_of`:
`pg-standby-apply-delay`); and
anything visible only under load (the brick has no load generator): those
live in the nodes that make the load, below.

**Faults of other bricks read on this one** (v0.3 capture W4). Seven
catalog faults apply to `scheduler` 0.3.0, 0.2.0 and 0.1.0 (`scheduler-query-error`,
`scheduler-update-without-where`, `scheduler-report-unbounded`,
`scheduler-insert-retry-duplicates`, `scheduler-transaction-held-open`,
`scheduler-batch-at-peak`, `scheduler-job-wrong-timezone`) and one to
`pgbouncer` 0.1.1 and 0.1.0 (`pgbouncer-pool-too-small`); none applies to
`postgres`, so none is listed above, but much of their evidence is read
here. A scenario using them gives this node a seed `postgresql.conf` with
the logging block above (`log_min_duration_statement`, `log_lock_waits =
on`, `log_temp_files = 0`, `log_autovacuum_min_duration = 0` and
`log_autoanalyze_min_duration = 0`) and
`pg_stat_statements` in `shared_preload_libraries` (players read it from
the bastion: rows per call, temporary blocks, mean time); the PostgreSQL
log and pgBadger readings are the scenario's, in its answer key.
`scheduler-insert-retry-duplicates`' sealed check connects to this node's
port 5432 as `gm_check` from the scheduler node (spec D185): the
scenario's `pg_hba.conf` admits it from the game network under its DO NOT
TAMPER comment (`host all gm_check samenet scram-sha-256`), beside the
`local` line every `postgres` 0.5.0 seed carries.

## Checks

### Validator

`/opt/gm/validator/validate.sh [envelope-file]`, run as `postgres`. The
official run is `gmctl validate` (the GM's exec as `postgres`). It may be
red from the start, when a knob's initial value is a planted finding
outside its envelope.

Envelope file format (capture W1-B), one rule a line, `#` comments:

```
shared_buffers  range 64MB 256MB    # bounds as PostgreSQL accepts them, - for unbounded
autovacuum      enum on             # allowed values, comma-separated, no spaces
wal_level       enum replica,logical
```

Values are compared in the setting's base unit: memory through
`pg_size_bytes`, time through `interval`, bare numbers as the base unit
(`shared_buffers = 16384` is 16384 blocks of 8kB); booleans as `on`/`off`;
enums case-insensitively. Both the value in effect (`pg_settings`) and the
pending value (the last `pg_file_settings` entry for the setting, which a
reload or restart would apply, `postgresql.auto.conf` included) are
checked. A setting no file sets has no pending value.

Output: `GREEN: ...` and exit 0; one `RED <rule>: ...` line per broken
rule and exit 1, for example

```
RED work_mem: in effect 128MB; pending 128MB (/etc/postgresql/postgresql.conf:18); envelope 1MB..64MB
RED max_connections: pending 300 (/etc/postgresql/postgresql.conf:4); envelope 10..200
RED pg_hba: the GM's line 'local all postgres peer' is missing from /etc/postgresql/pg_hba.conf (DO NOT TAMPER)
RED server: postgres cannot connect over the local socket (...)
```

`ERROR: ...` and exit 2 for a missing or malformed envelope file, an
unknown setting, a bound that is not a valid value, or an unexpected query
failure. If `postgres` cannot connect (GM line removed, server down), the
knob rules are reported red as not checked.

### Health check

Healthy while `sshd` is up, once PostgreSQL has accepted connections at
least once in this container (marker `/run/gm/postgres-was-ready`). After
that, PostgreSQL being down does not make the container unhealthy: a
player's broken configuration is the game's business, and Swarm replacing
the container would cut the players' SSH sessions. `gmctl deploy` waiting
for health therefore waits for the first PostgreSQL start.

### Companion checks

None: the brick ships no `companion/` material.

### After deployment

`gmctl deploy` returns once the node is healthy, which proves PostgreSQL
started with the seed files. `gmctl validate` shows the node's validator.
The wiring to the bastion is confirmed from the bastion, as `player`:
`ssh <node>` and `psql -h <node>` as `dba` (see the bastion brick's
[GM notes](../../bastion/docs/gm.md#after-deployment)).

### Stack test

From 0.7.0 it runs on one engine at a time, `GMTEST_ENGINE=<major>` (the
default engine otherwise), on the engine's image as `brick.yaml` names it
(build it first, "Engine 13"): every built engine at a release, 13 while
v1.2 builds it. The same checks on both, each in the engine's own form
where they differ (the reserve, the read rights, `gm_check`'s
memberships, pgCluu absent, the `password_encryption` default); the
seeds as the engine reads them (a 19-only setting commented out, SCRAM
set where the engine defaults to MD5); no `mdb` where the engine has no
managed mode, whose refusal it checks instead. On a single-engine image
it checks that `gm-pg-switch` and `gm-pg-upgrade` refuse. From chunk 18
(`db2` choosing `standby_build`, `standby` too): `gm-pg-basebackup`
refusing with nothing stopped on `db` (no option), on the GM's
`standby`, on the pair image, and for each refused option and
connection keyword; then, on a single-engine image, `db2` rebuilt by
`player` from `db` with `-X stream -C -S <slot> -R` (a replication role
and its `pg_hba.conf` line made as `dba` and `player`), in recovery,
streaming, the slot active on `db`, healthy, `check-psql` working; a
wrong host leaving it down, a rerun bringing it back.
`GMTEST_ENGINE=13 GMTEST_PAIR=19` runs it on the pair image (see "The
pair image"): every check on 13's cluster, the data volumes at their
`pair_path`, the snapshot rooted at the volume and restored to 13's
cluster, then the players' upgrade of `db` through the wrappers, the
outage measured (`MEASURE pair-upgrade` lines), the node serving 19 with
its data, and still 19 in a new container.

`sh bricks/postgres/tests/run-stack-test.sh` deploys the brick as a
two-service stack (`tests/stack.test.yml`, test fixtures in
`tests/fixtures/`): `db`, seeding neither `pg_cron` nor a crontab, as a
0.3.0 node, and `db2`, the node with jobs (`postgresql-jobs.conf`
preloading `pg_cron`, `pg_hba-jobs.conf` admitting only `gm_check` from
the network, the seed `crontab`, the crontab role `cron_app`'s secret).
It checks v0.1 chunk 2's and v0.2 chunk 6's Done-when
(the file log in UTC on `pglog` readable by `player`, a pgBadger run as
`player` into its home, `pg_stat_statements`, the role `monitoring` with
`pg_monitor` and the secret's password, the secret out of `player`'s
reach; v0.3 chunk 4a's: the reserve on the command line and out of
`ALTER SYSTEM`'s reach, `gm_check` and `check-psql` with every ordinary
slot taken reading `pg_hba_file_rules`, two check sessions fitting and a
third refused, `gm-restart-db` refusing a `max_connections` that leaves
no room, the lookup role and its function, the roles brought back in a
new container; v0.3 chunk 4b's: a player's `sed -i` leaving
`postgresql.conf` owned by `player` and `gm-reload-db`, `gm-restart-db`
and a new container's start giving it its owner back, a symlink in
place of `pg_hba.conf` never followed, `gm-snapshot-db`'s tar with its
WAL, no slot left after it nor after a snapshot cut short, the tar
restored with the other volumes' copies into a fresh container of a
second stack, `gmtest-pgr`, that starts with the data and no slot; v0.4
chunk 4a's: on `db` the service `cron` down and `gm-crontab` refusing to
install, on `db2` the daemon up as root after `postgres` and stopped
before it, the seed crontab installed once in the spool with cron's
owners and modes, its entry running as `cron_app` through the password
file and appending to its log under `/var/log/postgresql/cron/`, which
`player` reads and cannot write, `gm-crontab` listing, refusing bad
arguments, a root-only file and a bad crontab, and replacing the crontab,
the replacement running and surviving a new container, an empty crontab
leaving the daemon up, `pg_cron` preloaded and a job scheduled with
`username => 'cron_app'` running as that role into
`cron.job_run_details`; v0.4 chunk 4b's: +300 in every child of the
postmaster and 0 in the postmaster, s6, `sshd` and `cron`, on both
nodes, and `check-psql --node` both ways, its refusals and its
timeout; v0.5 chunk 3a's: the image's G5 conditions (pgaudit's exact
pin and library, the OpenSSL floor, no snakeoil pair), `rec`, the v0.5
primary (`postgresql-v05.conf`, `pg_hba-v05.conf`), serving TLS with the
game's certificate made by `gmctl deploy`'s own generator (`verify-full`
against it, its fingerprint on the wire) and turning plain connections
away, `db` refusing TLS (its seed leaves it off), pgaudit's classes in
the file log and readable by `player`, no password of `dba`,
`monitoring`, `gm_check` or a role `load-data` sets (its own SQL, from
`tools/gm/inject.py`) in that log and no SCRAM verifier either, the role
`monitoring` on `db` and `rec` (the option) and neither it nor its
secret on `db2`, an unknown option refused, and `pdb`, a `no-access`
node (`pg_hba-partners.conf`): no `player` account, group, membership,
sudo rules, `~/.pgpass` or SSH login, `sshd` and PostgreSQL up, `gmctl
exec` as `postgres` working, `dba` rejected from the network; v0.5
chunk 3b's: `standby`, cloned from `rec` the way `load-data` does it
(`inject.replication_sql`, `clone-standby`, `inject.streaming_sql`),
started while `rec` is down so the clone waits for it, then in recovery
with `hot_standby_feedback` on, streaming from its slot `standby` in
`rec`'s `pg_stat_replication`, answering a read over TLS and refusing a
write, holding the primary's roles, its `primary_conninfo` naming the
password file only, streaming again in a new container whose start skips
the roles step, the hand-over snapshot on both nodes leaving only the
standby's slot, and no replication password in either log; chunk 28's:
`clone-standby --restore`, run as a restart runs it (the standby's
`postgres` stopped, no slot of its name on `rec`), keeping a setting
written into the standby's `postgresql.auto.conf` before it (the file
put back `postgres` 0600, its `primary_conninfo` naming the password
file only), the standby streaming after it and a row written on `rec`
read there, the default mode keeping nothing of that file and streaming
too, an unknown argument exiting 2; `rec`'s
`archive_command` posting a switched segment to `vault` (a stand-in for
cold storage, `tests/fixtures/vault-standin.pl`, run by the image's own
Perl) whole with every header and the credential, a refusal and a short
receipt failing honestly (the segment kept as `.ready`, `vault-post`'s
reason in the server log, `pg_stat_archiver`'s failures), then shipped
on the retry; `vault-post` with no vault (exit 1) and a bad usage (exit
2); the base-backup job moved to the next minute, posted once, whole,
its receipt in `cron/basebackup.log`); v1.1 chunk 3's: `mdb`, a node in
the managed mode (`GM_PROVIDER_KIND=managed-db`, written `fixable` and
mounting the player's key and `dba_password`, which the mode ignores):
no `player` account, sudo rules, `~/.pgpass` or SSH login, no `dba`,
`fogbank_admin` and `admin` as master spec 7.3 builds them (attributes,
the nine roles with admin option, `SET` on the ten parameters, no `ALTER
SYSTEM` grant), the provider's files and the parameter set root-owned
with the trailer, kept so by `gm-reload-db` and `gm-restart-db`, a
parameter set written as the provider would applying a dynamic setting
on reload and leaving a static one pending until the restart, every
path of 7.3's closed list refused to `admin` and every path of its open
list allowed (with two controls: a superuser-only setting off the
allowlist, a subscription without a password), `ALTER SYSTEM` refused to
`postgres`, `check-psql` working, the `pg_cron` measurement of 7.5, and
`tools/gm/model.py`'s `STATIC_SETTINGS` against the server's
`pg_settings` (postmaster context; the four preloadable libraries loaded)
(both `MEASURE` lines, never a failure)); v1.3 chunk 2's, on `mdb` (0.8.0):
`pg_hba.conf` opening with the provider's block, empty, then the seed
verbatim; `log_replication_commands` on (off on `db`, whose files and
slot functions are unchanged); the SQL slot functions closed to `admin`
(no overload executable, each name matched, a call failing with
`42501`) in `postgres`, `appdb` and databases `admin` creates from
`template1` and `template0`, open to `postgres`; `wal_level = logical`
from the parameter set and a reboot; a replication role made by the
test with its three lines written into the block, as the provider will
(v1.3 chunk 3): `db` subscribing through them (the initial copy and a
streamed row), the role refused for `pg_basebackup`, `pg_receivewal`,
`replication=true`, another database and another address (the client
container) and for the slot functions; its `BASE_BACKUP` over its
logical walsender in `mdb`'s log with its time and user; the hand-over
snapshot working, its own `BASE_BACKUP` logged as `postgres`, local; the
block, the revocations and the subscription surviving `gm-restart-db`
and a new container; `DROP SUBSCRIPTION` dropping its slot over the
walsender. It removes everything it
created, volumes included. `GMTEST_STACK=<name>` names its stack
(`gmtest-pg` by default; the restore stack is `<name>r`). No job is run by hand: each waits for its
schedule (the base backup's moved one included); time is placed, never
waited for: a WAL segment is switched by the test. A run takes a few
minutes, well under 30.
Its seed has `max_connections = 10`, the envelope's minimum. Needs a
swarm manager and the image built.

The monitoring role, by hand, from the GM side: `gmctl exec --node <node>
--user postgres` running `psql -XAtc "select pg_has_role('monitoring',
'pg_monitor', 'member')"` (`t`); that the exporter actually connects is
the `postgres-exporter` brick's check.

## Known limits

- **Host key per container.** The sshd host key is generated at each
  container start. If the container is replaced, players see a changed
  host key on the inner hop.
- **`.pgpass` is rewritten** at each container start from the secret.
- **`gmctl logs` shows only the start-up.** With file logging, the server
  log leaves Docker's service logs: `gmctl logs` shows the lines before
  the logging collector starts and sshd's log; the GM reads the file log
  through the exec operation (see "What the GM uses").
- **The log is never pruned.** PostgreSQL rotates by size but keeps every
  file; the volume grows until the game ends. The disk reservation counts
  1G for it.
- **pgBadger shares the node's limits.** A large run competes with
  PostgreSQL for the node's memory and CPU.
- **The monitoring role is created once**, with a fresh `pgdata` volume
  on a node choosing the option: a cluster from an older image, or one
  initialised without the option, has no `monitoring` role, and a
  password changed in the secret is not applied to an existing cluster.
- **The reserve is not the GM's alone.** `dba`, a superuser, can take
  the superuser slots and use the reserve too (access model 11); and
  `gm_check` is put back only at a container start, so a `dba` who
  dropped it locks the sealed checks out until then (the GM's checks
  report an error, never "fixed").
- **Write policy**: `fixable` and `no-access` (v0.3 master spec 7.3, v0.5 10.2). A `report-only` node would need
  the configuration files not group-writable, decided at start from a
  value the renderer passes; not built.
- **Stop timing**: s6 gives services 8 s to stop, inside Docker's default
  10 s stop grace period.
- **Node-health cannot watch `cron`** in v0.4: `processes` stays
  `[postgres, sshd]`, since a node-health entry `default` expands to it
  and `cron` is down by design on every node seeding no crontab; the
  loader refuses an entry naming a service outside `processes` (capture
  W1 item 8). A dead cron daemon shows only as jobs that stop running.
- **Cron logs nowhere of its own**: no syslog and no mail, so a job's
  failure is visible only in the log its entry writes, if any.
- **Any OS user may run `crontab`** (no `cron.allow`, spec D211):
  `postgres`, reached by `dba`, changes the crontab `gm-crontab` changes,
  and `player` could install a crontab of its own in the spool, which
  cron would run as `player` on a node with a daemon. Neither gives more
  than those accounts already have; the checks read `postgres`'s
  crontab only.
- **`gm-crontab` on a node without a daemon** refuses a replacement:
  turning the daemon on is the scenario's seed, not the players'.
- **The base backup's own errors go nowhere**: the crontab line's
  `>> ... 2>&1` applies to `vault-post`, the pipeline's last command;
  `pg_basebackup`'s messages are lost (no mail). Its failure still shows:
  `vault-post` refuses a tar without its end-of-archive blocks, or
  nothing on standard input, and says so in `cron/basebackup.log`.
- **`vault-post` spools a base backup** to `/run/tmp` (the `run` volume)
  before posting it, so the node needs room for one backup there, for
  the time of the post.
- **An archiving seed without a vault** fills `pg_wal`: every segment
  waits for an `archive_command` that exits 1 ("no vault configured").
  The scenario gives every archiving node `vault_target`.
- **`docker exec -u player` on a `no-access` node** resolves from the
  image's account files, not the container's (see "`no-access`"): the
  GM's own doing; no player reaches the node.

## Engines

From 0.7.0 (v1.2 master spec 5.2, 5.5; capture W1 §1 to §2.3) the brick
serves two engines, listed in `brick.yaml`'s `engines:` and in the
catalogue (`bricks/CATALOGUE.md`, `gmctl catalogue`). A node's pin names
its engine (`brick: {id: postgres, version: 0.9.0, engine: "13"}`), the
default 19 when it names none. One brick version covers both: the same
Dockerfile, scripts, wrappers and validator, each reading the major from
the image's `PG_MAJOR` (see "Start-up"), never a literal; `grep` finds
none in `rootfs/` or the validator, and the stack test checks it in the
image. The data directory is Debian's, `/var/lib/postgresql/<major>/data`.

What differs by engine is decided by feature, not by name, in the
scripts: the reserve and `WITH INHERIT` from 16, `pg_read_all_data` from
14, the managed mode's `pg_maintain` from 17, `pg_hba_file_rules.file_name`
from 16.

### Engine 19

The current engine: built and tested at every release, the image
`127.0.0.1:5000/dbagm/postgres:0.9.0` (also tagged `0.9.0-pg19`), the same
packages and behaviour as 0.6.0's, with plpgsql_check from 0.9.0. Everything else in these notes
describes it unless it says otherwise. It alone supports the managed mode
(`managed: true`).

### Engine 13

Legacy (upstream support ended 2025-11-13), built on demand
(`built: false`): the image `127.0.0.1:5000/dbagm/postgres:0.9.0-pg13`,
built with the command `gmctl fit` prints for a 13 pin:

```
docker build --pull --no-cache -t 127.0.0.1:5000/dbagm/postgres:0.9.0-pg13 \
    --build-arg ENGINE=13 --build-arg ENGINE_SOURCE=pgdg \
    --build-arg PG_AUDIT_PACKAGE=1.5.3-2.pgdg13+1 --build-arg PG_CLUU_PACKAGE= \
    --build-arg PG_CRON_PACKAGE=1.6.8-1.pgdg13+3 --build-arg PG_PACKAGE=13.23-2.pgdg13+2 \
    bricks/postgres
```

- **Packages** (G3, v1.2 wave 2): `postgresql-13` and
  `postgresql-client-13` pinned at `13.23-2.pgdg13+2` (13.23, the last
  13.x, from PGDG's `trixie-pgdg` main; `pgdg-archive` serves the same
  build), asserted at build; `postgresql-13-cron` `1.6.8-1.pgdg13+3` and
  `postgresql-13-pgaudit` `1.5.3-2.pgdg13+1`, pinned exactly; `libpq5`
  stays PGDG main's 19.x, asserted at 19 as on the 19 image, never pinned
  to 13; LLVM's library `libllvm19` (13's JIT), unpinned, a hard
  dependency the 19 image does not install. The build refuses any other
  major's server, client or extension. Still `--no-install-recommends`.
- **Footprint**: 435 MB against 19's 266 MB (the 0.7.0 builds of
  2026-12-03), about 170 MB more, LLVM's library most of it; once per
  host that runs a 13 node.
- **No pgCluu**: it collects from 17 only (`PG_CLUU_PACKAGE` empty: no
  package, no `pgcluu` or `pgcluu_collectd`, asserted at build). The
  player documentation says so; a 13 node's players have pgBadger.
- **`password_encryption` defaults to `md5`** (the engine's knob,
  `brick.yaml`): a role a player or a scenario's data creates with a
  password gets an MD5 hash unless the seed sets `scram-sha-256`, and a
  `scram-sha-256` line in `pg_hba.conf` then refuses it. A legacy trap a
  13 scenario may keep. The brick's own roles are SCRAM whatever the
  seed says: `dba`, `monitoring` and the managed mode's at initdb, and
  `gm_check` and `pgbouncer_lookup` at every start, are created with
  `password_encryption = scram-sha-256` on the single-user command line.
- **The GM's connection reserve** (master spec 5.5; the build's choice):
  13 has neither `reserved_connections` nor `pg_use_reserved_connections`.
  `check-psql`'s local form connects as `postgres` over the socket, by
  the GM's own `local all postgres peer` line, into the superuser slots
  (`superuser_reserved_connections`), which ordinary roles cannot take,
  with the startup option `role=gm_check`: the check runs with
  `gm_check`'s rights (`current_user` is `gm_check`, `session_user`
  `postgres`), its sessions show as `postgres` with `application_name`
  `gm_check`. `superuser_reserved_connections` stays the players'
  setting (the seed's 3 by default, `N - 3` ordinary slots), but never
  below the reserve: when the files and `ALTER SYSTEM` give less than 2,
  the run script sets 2 on the command line. `gm-restart-db` refuses a
  `max_connections` at or below it. Like 19's reserve, superusers (`dba`)
  can still take every slot. `gm_check`'s `LOGIN` and password do not
  matter to the local checks; `--node` still logs in as `gm_check` over
  the network, outside any reserve on a 13 target.
- **The read rights** (master spec 5.5): no `pg_read_all_data` (14).
  Before each local check, `check-psql` gives `gm_check`, in every
  database taking connections, `USAGE` on every schema and `SELECT` on
  every table, view, materialized view, foreign table and sequence it
  cannot read yet (`pg_catalog`'s included, as `pg_read_all_data` reads
  them), in a session that logs no statement (`log_statement`,
  `log_min_duration_statement`, `pgaudit.log` off). Only what is missing
  is granted, so a check on a quiet cluster writes nothing. The grants
  are visible in the ACLs (`\dp`), as 19's membership is in `\du`; not
  on a standby, which gets its primary's by replication. `gm_check` keeps
  `pg_monitor`. `gmctl load-data` relies on the same grants: before each
  derivation, history and coherence query reading a database on a 13
  node (as `gm_check`, through `postgres_fdw`), it runs a `SELECT 1`
  through `check-psql` as root on that node (spec D799); nothing on 14
  and later. `gmctl check` (its `--early-check` and `--handover-check`
  too) does the same once per run, after its refusals and before the
  first instance or change check, on every non-standby database node
  below 14 (spec D813), so that a check reading 13 over the network (a
  scheduler's `check-sql`, `check-psql --node`) finds what a local one
  does; a node where it fails (stopped, refused) gets one line on
  standard error, and the run goes on, its lines and exit code unchanged.
- **What the wrappers read differently**: `pg_hba_file_rules` has no
  `file_name` before 16; `gm-reload-db` and `gm-restart-db` report the
  `hba_file` instead. 13's programs warn on stderr when they cannot enter
  the current directory (a player's home, under `sudo`), which would
  spoil a value read with `postgres -C`: the `sudo` wrappers and
  `clone-standby` work from `/` on every engine.
- **Settings 19 refuses** (`settings_removed_after`, read from both
  images): `db_user_namespace`, `escape_string_warning`,
  `extension_destdir`, `force_parallel_mode`, `old_snapshot_threshold`,
  `operator_precedence_warning`, `promote_trigger_file`,
  `stats_temp_directory`, `trace_recovery_messages`,
  `vacuum_cleanup_index_scale_factor`, `vacuum_defer_cleanup_age`. The
  other way, a 19 seed's `log_autoanalyze_min_duration` stops a 13 server
  from starting: a 13 node's seed is written for 13.
- **No managed mode** (`managed: false`): the loader refuses a
  `managed-db` server on 13, and `gm-entrypoint` refuses
  `GM_PROVIDER_KIND=managed-db` below 17.
- **Exposure** (master spec 10): past its end of support, 13 receives no
  fixes; it is internal game content, on the overlay, no published port
  and no web route reaching it.

### The pair image

13 pairs with 19 (`pair_with: ["19"]`; v1.2 master spec 5.3, 8.2;
capture W3 §14): a node pinning `{engine: "13", pair: "19"}` runs
`127.0.0.1:5000/dbagm/postgres:0.9.0-pg13-19`, which serves 13 at the
hand-over and carries 19 beside it, so the players can upgrade it in
place with `pg_upgrade`. It is built only when a scenario pins it, with
the command `gmctl fit` prints: 13's arguments, then `PAIR=19`,
`PAIR_SOURCE` and 19's packages as `PAIR_<NAME>` (the loader refuses a
package argument named `PAIR`, `PAIR_SOURCE` or `PAIR_*`).

- **The image**: 13's install layer, shared with the 13 image, then one
  step installing 19's server, client, `pg_cron` and pgaudit at their
  pins (G3; both majors' extension builds are there for `pg_upgrade
  --check`), no pgCluu and no JIT package; the build asserts both
  majors and no third, and `libpq5` at 19. `PG_MAJOR=13`, `PG_PAIR=19`,
  the `PATH` 13's. The motd adds the pair and the two wrappers.
- **The volume**: `pgdata` is mounted at its `pair_path`,
  `/var/lib/postgresql` (postgres's home, `postgres:postgres` `0755`),
  with `13/data` and `19/data` (`0700`) under it, made by
  `gm-entrypoint` when absent; anything else in their place (a symlink
  `postgres` left) is removed, never followed. `implementation.yaml`
  records the path; `localimpl.pg_paths` reads 13's binaries and
  `/var/lib/postgresql/13/data` (the fill, the clean restart, the
  managed check). At the hand-over 13's cluster is there and `19/data`
  is empty.
- **The active cluster**: `/var/lib/gm-state/pg-active` (volume
  `gmstate`, root-owned), one line, the major; absent means 13.
  `gm-entrypoint` reads it at every start and exports it as `PG_MAJOR`
  before `/init`, so s6-overlay's copy of the environment names it to
  the run script, `gm-reload-db`, `gm-restart-db`, `check-psql`, the
  snapshot and the profile, which follow it unchanged. A `docker exec`'s
  own `PG_MAJOR` stays 13: after the hand-over read the active major
  from the node (`cat /var/lib/gm-state/pg-active`, or
  `server_version_num`), never from the pin. The health check needs no
  change: once the server has accepted connections, its being down is
  the game's business.
- **The configuration** is one directory, `/etc/postgresql`, for both
  majors (spec D796): a setting 19 refuses (`settings_removed_after`) is
  the players' to remove before 19 starts.
- **`gm-pg-switch`** (sudo, any arguments, checked): no argument prints
  `active=<m> engines=13,19 service=up|down`; `off` stops the service
  (`s6-svc -wD -d`, 60 s; not recorded, a container restart starts the
  active cluster); `<major>`, one of the two whose `data` holds
  `PG_VERSION`, stops the service, writes `pg-active` and the container
  environment's `PG_MAJOR`, starts it and waits 60 s for `pg_isready`.
  Exit 0 done, 1 not done (the server log says why), 2 refused.
- **`gm-pg-upgrade`** (sudo, any arguments, checked; everything as
  `postgres` with a clean environment, the players having no
  `postgres` shell):
  - `initdb [options]`: 19's `initdb -D /var/lib/postgresql/19/data`,
    refused unless that directory is empty; the cluster's shape only
    (`-k`, `--data-checksums`, `--no-data-checksums`, `-E`/`--encoding`,
    the locale options and providers, `-A`/`--auth*`, `-U`/`--username`,
    `--wal-segsize`, `-g`, `-N`); never a path, `-c` or a password file.
    No `LANG` is passed: initdb's defaults are the C locale and, from
    18, checksums on, so matching 13's cluster (UTF8, `C.UTF-8`, no
    checksums) is the players' part. initdb's own `postgresql.conf` and
    `pg_hba.conf` are removed, as at the first start.
  - `pg_upgrade [options]`: 19's `pg_upgrade` from
    `/var/lib/postgresql`, `-b`, `-B`, `-d`, `-D` fixed to 13's and 19's
    binaries and data, `-o` and `-O` naming `/etc/postgresql`'s
    `postgresql.conf` and `pg_hba.conf`, the sockets in
    `/run/postgresql`, the old server on 5432 when it runs (so
    `--check` works against the live server) and on 50432 otherwise,
    the new on 50433. Allowed: `--check`, `--link`, `--copy`,
    `--clone`, `--copy-file-range`, `--swap`, `--jobs`, `--verbose`,
    `--retain`. The wrapper always retains `pg_upgrade_output.d`,
    copies it and the scripts the run wrote into `/var/lib/postgresql`
    (`update_extensions.sql`, `delete_old_cluster.sh`) to
    `/var/log/postgresql/pg_upgrade/<UTC yyyymmddThhmmssZ>/`
    (`postgres:pgconf` `2750`, files group-readable), prints the path,
    then removes the output from the new cluster unless the players
    asked for `--retain`. `pg_upgrade` judges whether the servers are
    stopped.
  - `discard`: empties `19/data` while 13 is the active cluster and no
    server runs there.
  - A refusal (exit 2) names the allowed options and the fixed
    directories (access model 7).
- **The snapshot** (`gm-snapshot-db`) is rooted at the volume: the
  active cluster's base backup under `./<active>/data/` (13's before the
  hand-over), the other's `./<major>/data/` empty, `postgres` `0700`,
  nothing else of the home; built as a plain backup into a scratch
  directory `/var/lib/postgresql/.gm-snapshot.*`, then one tar, the slot
  held until the tar is written (a scratch directory a SIGKILL left is
  removed at the next run). `snapshot.py` and the restore are unchanged:
  the restore extracts the stream at the volume's root, and the
  `gmstate` copy carries `pg-active`.
- **No standby**: a pair node is no standby and has none in v1.2 (spec
  D796); the loader refuses both. The sourced coherence checks (spec
  D799) treat it by its pin, 13, below 14: `check-psql` as root gives
  `gm_check` its read rights before the hand-over, and after an upgrade
  to 19 the same call is a plain `SELECT 1` as `gm_check`.
- **Exposure**: as 13's, no web route reaches a pair node.

## `pg_cron`

**What it is**: the PostgreSQL extension `pg_cron` (PGDG package
`postgresql-19-cron` 1.6.8, pinned), which runs SQL on a schedule from
inside the server: a launcher, one background worker, reads the jobs
from its tables and starts a background worker per run. The image ships
the library and the extension's files only; nothing runs until a seed
preloads it (master spec 7.2). It needs no `brick.yaml` entry.

**How a scenario turns it on**: the seed `postgresql.conf` and the data
file, as `pg_stat_statements`:

```
shared_preload_libraries = 'pg_stat_statements,pg_cron'
cron.database_name = 'shop'              # the database holding its tables; one the data file creates
cron.use_background_workers = on         # a job runs as its role: no password, no pg_hba.conf line
cron.timezone = '{{customer_timezone}}'  # render fills in the bare zone (8.5)
cron.log_run = on                        # cron.job_run_details; a check on its runs needs it (12.5)
cron.log_statement = on                  # a log line per run, in the file log and pgBadger
```

The data file creates the extension in `cron.database_name` as
superuser (`CREATE EXTENSION pg_cron`, written at the start of a line,
which the loader reads) and schedules each job with
`cron.schedule_in_database(<name>, <schedule>, <command>, <database>,
username => <role>)`, the job then running as that role. Jobs are rows,
so the restored backup carries them, and the hand-over snapshot with it.
The loader checks that a data file creating `pg_cron` belongs to a node
whose seed preloads it and that `cron.database_name` names a database
that file creates; a fault may still remove the preload. The stack test
shows it on db2 (`tests/fixtures/postgresql-jobs.conf`).

From boot until the data file has created `cron.database_name`, the
preloaded launcher cannot connect: it exits (`FATAL:  database "..." does
not exist`, then the postmaster's `background worker "pg_cron launcher"
(PID n) exited with exit code 1`) and is restarted about once a second.
The brick cannot avoid it (creating the database at start-up would fail
the data file's `CREATE DATABASE`; holding the preload back would fail its
`CREATE EXTENSION`, which loads the library only when preloaded), so
`load-data`, last, waits for the launcher to be connected, has the
collector switch files and removes those lines, and only those, from the
files it closed (`tools/gm/inject.py`): the players' log holds none.

**What players and the GM see**: `\dx`, the preload, `cron.job` (the
jobs) and `cron.job_run_details` (start, end, status, message, while
`cron.log_run` is on). Both tables show a role its own jobs only, unless
it is a superuser or bypasses row-level security: `dba` sees them all;
`gm_check` reads them through a read policy `load-data` adds where the
extension exists (chunk 7). Changing them: `cron.schedule`,
`cron.unschedule`, `cron.alter_job` and the settings, as `dba`.

**Its cost**: the launcher (one background worker, about 17MB resident in
the stack test, most of it the server's shared memory, which the
container counts once), and one background worker per run while it runs, out
of `max_worker_processes` (8 by default, the other background workers
included): at most eight jobs run at once, fewer beside parallel query,
and a scenario needing more raises `max_worker_processes` (a restart).
`cron.job_run_details` gains a row per run and is never purged by
`pg_cron`: a job every few seconds makes it grow. A run's memory and
CPU are a backend's, within the node's limits.

**The faults it allows**: a job running as a superuser or as the wrong
role, at the wrong time (its schedule, `cron.timezone`), too heavy for the
database node, its trace turned off (`cron.log_run`, so a check on its
runs answers 3), its preload removed (no job runs). The catalogue faults
using it are listed in "Supported faults".

## The cron daemon

**What it is**: Debian's `cron` (`3.0pl1-197`), as on a Debian database
host, running the crontab of OS user `postgres` (master spec 7.2). A
third s6 longrun, `cron`, runs `/usr/sbin/cron -f` as root, started after
`postgres` (`dependencies.d/postgres`); cron switches to `postgres` for
each job. The image removes Debian's `/etc/crontab` and the entries of
`/etc/cron.d` and `/etc/cron.{hourly,daily,weekly,monthly,yearly}` (its
`apt-compat` and `dpkg` jobs as root), so the only crontab cron reads is
the spool's; and it sets the jobs' umask to `0022` in `/etc/pam.d/cron`
(Debian's `pam_umask` would give `postgres`'s jobs `0002`, letting the
players' group write the job logs).

**How a scenario turns it on**: by seeding `crontab` (the optional seed
file, `seed.optional`) and naming the node's `crontab_roles` in
`scenario.yaml`. Render mounts `/opt/gm/seed/crontab` only when the
node's `seed_files` names it, and the service's run script decides by that
file: without it, it prints `cron: this node seeds no crontab; the cron
daemon does not run` (`gmctl logs`), marks itself to run once at most
(`s6-svc -O`) and exits, so `s6-svstat /run/service/cron` reads down and
not wanted up, and no daemon runs. With it, the daemon runs even if a
player empties the crontab, as on a host.

**The crontab**: installed once, at the first start (start-up step 4),
as `/var/spool/cron/crontabs/postgres` on the volume `cronspool`
(`snapshot: copy`), `postgres:crontab` `0600` in the spool `root:crontab`
`1730`, both set again at every start. A player's replacement survives a
restart and a new container. Its baseline entry (capture W1 item 8), with
`PGPASSFILE` on a line of its own above the entries:

```
PGPASSFILE=/run/gm-cron/pgpass
0 3 * * * psql -X -w -h /run/postgresql -U <role> -d <database> -c "<statement>" >> /var/log/postgresql/cron/<job>.log 2>&1
```

- **Connections** go over the local socket. An entry naming no role
  connects as `postgres` by peer, a superuser: a fault. The baseline
  connects as a customer role through the password file
  `/run/gm-cron/pgpass`, written at every start (start-up step 8) from
  each mounted `/opt/gm/secrets/role_<role>_password` (the role named by
  the file name), one line `*:*:*:<role>:<password>` each, `:` and `\`
  escaped; its directory `postgres:postgres` `0700`, the file `0600`, so
  only OS user `postgres` reads it; on `/run`, so no password lands on a
  volume or in the hand-over snapshot. No entry holds a password. The
  node's seed `pg_hba.conf` must let the role in over the local socket
  by password (`local all all scram-sha-256` does).
- **Output**: there is no mail transfer agent and no syslog, so cron's
  own lines and a job's output go nowhere unless the entry redirects
  them. The baseline appends to one file per entry, named by its job
  (`[a-z0-9-]+`), in `/var/log/postgresql/cron/` on `pglog`: the
  directory `postgres:pgconf` `2750`, set at every start, a job's file
  `0644` with the group `pgconf`, so the players read the logs and cannot
  write them.
- **Times**: cron reads the node's clock, UTC; render shifts each entry's
  hours from scenario time, as it shifts `jobs.yaml` (8.5).
- **Shutdown**: s6 stops `cron` (SIGTERM) before `postgres` (fast
  shutdown); a job running then is not waited for and is a failed run, as
  on a host. `gm-restart-db` restarts PostgreSQL alone (`s6-svc -r`):
  cron goes on, and a job starting meanwhile fails to connect. The
  hand-over snapshot never stops `cron`.
- **`gm-crontab`**, the players' way in (see "Wrappers"): `sudo
  gm-crontab -l` and `sudo gm-crontab <file>`; cron reads a replacement
  within the minute. Debian's default lets any OS user run `crontab`
  (no `cron.allow`, spec D211): `postgres`, which `dba` reaches through
  `COPY ... TO PROGRAM`, changes the same crontab, on a node the players
  may change anyway (access model 9.4).

**Its cost**: the daemon, 2.5MB resident at rest in the stack test;
each run is a shell and its programs as `postgres`, sharing the
container's memory limit with PostgreSQL, so a heavy one can exhaust it
(see "The out-of-memory victim"; master spec 16.3).

**The faults it allows**: an entry connecting as `postgres` by peer (a
superuser), a password written into an entry, a heavy job on the
database node, an entry at the wrong hour (UTC against the customer's
time), an entry whose output goes nowhere. The catalogue faults using it
are listed in "Supported faults". Node-health cannot watch `cron` in v0.4
(see "Known limits").
