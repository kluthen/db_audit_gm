# PostgreSQL node for db_audit_gm (master spec 9.1), one image per engine
# (v1.2 master spec 5.2, 5.5; capture W1 §2.2, §2.3): ENGINE is the major,
# ENGINE_SOURCE its package source, the engine's source.packages in
# brick.yaml the package build arguments below. ENV PG_MAJOR carries the
# major into the image: every script of the brick reads it from there.
#
# Generic image: no scenario content. Seed files, the envelope file and the
# secrets arrive at run time at the fixed paths declared in brick.yaml.
# Build: the command gmctl fit and deploy print for a pin (fit.build_command),
#   for the current engine (19):
#     docker build --pull --no-cache -t 127.0.0.1:5000/dbagm/postgres:0.9.0 \
#         -t 127.0.0.1:5000/dbagm/postgres:0.9.0-pg19 --build-arg ENGINE=19 \
#         --build-arg ENGINE_SOURCE=pgdg --build-arg PG_AUDIT_PACKAGE=... bricks/postgres
#   (--pull: the base's security updates, v1.1 G4)
#   for a pair (capture W3 §14.1), the engine's arguments, then PAIR,
#   PAIR_SOURCE and the pair entry's packages as PAIR_<NAME>, tagged
#   <version>-<suffix>-<pair> alone (127.0.0.1:5000/dbagm/postgres:0.9.0-pg13-19).
# Architecture: x86_64 only in v0.1 (the s6-overlay archive below).

# --- rootfs/, its modes independent of the checkout --------------------------
# COPY keeps the modes files have in the checkout, which follow the umask it
# was made with (umask 002 gives 775 directories and 664 files, and COPY
# rootfs/ / would apply them to /etc, /usr, /usr/local...). Normalised here:
# directories and executables 0755, other files 0644. The files given other
# modes on purpose get them in the node stage, after the copy.
FROM debian:13-slim AS rootfs-modes
COPY rootfs/ /rootfs/
RUN chmod -R u=rwX,go=rX /rootfs

# --- the node ----------------------------------------------------------------
FROM debian:13-slim

# The engine (capture W1 §2.3): its default the current engine, 19 (v0.6
# spec D587, PGDG's 19.0 at its release).
ARG ENGINE=19
ARG ENGINE_SOURCE=pgdg
# libpq5 is PGDG main's current major whatever the engine (G3, v1.2 wave 2):
# never pinned to the engine's, asserted at this major.
ARG LIBPQ_MAJOR=19
# The server and client packages' exact version (G3: 13's
# 13.23-2.pgdg13+2, brick.yaml's 13 entry); empty, PGDG main's current
# release of the major, asserted at the major (19's, as before).
ARG PG_PACKAGE=
ARG S6_OVERLAY_VERSION=3.2.3.2
# pg_cron, pinned exactly (G5, specs/versions/v0.4/wave-log.md; the
# pgbouncer precedent, D177): 1.6.8 stops cron.unschedule matching a job's
# owner case-insensitively, so 1.6.7 is not acceptable. PGDG's +3 of
# postgresql-19-cron is the only 19 build declaring `>> 19~rc2` (v0.6
# G9.2: CVE-2026-6460 needs C extensions rebuilt; +1 and +2 do not).
ARG PG_CRON_PACKAGE=1.6.8-1.pgdg13+3
# pgaudit, pinned exactly (G5, specs/versions/v0.5/wave-log.md): upstream
# 19.0, always installed, turned on by a seed only (v0.5 master spec 7.1).
# The release build, never PGDG's 19~rc1 ones (v0.6 G9.2).
ARG PG_AUDIT_PACKAGE=19.0-1.pgdg13+1
# plpgsql_check, pinned exactly (G3, specs/versions/v1.4/wave-log.md; v1.4
# master spec 7.1, D902): engine 19's image only, installed beside pg_cron and
# pgaudit, inert until a CREATE EXTENSION. Empty: none, asserted absent (the
# engine-13 image and the 13-19 pair image carry none).
ARG PLPGSQL_CHECK_PACKAGE=
# pgCluu, pinned exactly (G9, specs/versions/v0.5/wave-log.md): PGDG's 5.0,
# which collects from PostgreSQL 17 and later (Debian's 4.0 does not; 19
# exercised by the stack test, v0.6 G9.2); a
# report tool run on demand by the players, as pgBadger is (master spec
# 7.4), never a daemon. Its CGI and Apache files are removed below.
# Empty: no pgCluu, asserted absent (13: it collects from 17 only, v1.2
# master spec 5.5).
ARG PG_CLUU_PACKAGE=5.0-1.pgdg13+1
# The OpenSSL floor PostgreSQL's TLS runs on (G5: DSA-6531-1, raised for
# DSA-6682-1, spec D818; fixed only in trixie-security); the libraries come
# with postgresql-common.
ARG LIBSSL_FLOOR=3.5.10-1~deb13u1
# zlib1g, named in the install below (v0.6 spec D588): debian:13-slim ships
# +b1, and DSA-6613-1's fix is in trixie-security
# only, so naming it upgrades it; the build fails below this floor.
ARG ZLIB_FLOOR=1:1.3.dfsg+really1.3.1-1+deb13u1

# s6-overlay v3, pinned, verified against the release's published SHA-256.
ADD --checksum=sha256:5379750ed30a84bbd2e2dd74847ba6b5bd29cd0b2e3ea2ec58049b57eb2eda12 \
    https://github.com/just-containers/s6-overlay/releases/download/v${S6_OVERLAY_VERSION}/s6-overlay-noarch.tar.xz /tmp/
ADD --checksum=sha256:e6befcc96a437a3831386ecfc51808c5d3e939dc5fe3c02ae9284599e8aa2408 \
    https://github.com/just-containers/s6-overlay/releases/download/v${S6_OVERLAY_VERSION}/s6-overlay-x86_64.tar.xz /tmp/

# PostgreSQL ${ENGINE} (server and client, pg_stat_statements included,
# built with OpenSSL), pg_cron, pgaudit, pgBadger and pgCluu from the PGDG repository, whose signing key Debian
# ships in postgresql-common (packages verified by apt against it), and
# Debian's cron daemon, unpinned as openssh-server and sudo are (master
# spec 7.2). Both jobs packages sit idle until a scenario uses them: a seed
# preloading pg_cron, a seed crontab starting the s6 service `cron`. They
# come in the second install, after postgresql-common has created
# `postgres`, so its 100:102 holds. No cluster is created at install time:
# the entrypoint initialises PGDATA on first start.
RUN set -eux; \
    PG_MAJOR="${ENGINE}"; \
    case "${PG_MAJOR}" in ''|*[!0-9]*) echo "ENGINE ${PG_MAJOR}: not a major" >&2; exit 1 ;; esac; \
    case "${ENGINE_SOURCE}" in pgdg) ;; *) echo "ENGINE_SOURCE ${ENGINE_SOURCE}: only pgdg is built" >&2; exit 1 ;; esac; \
    export DEBIAN_FRONTEND=noninteractive; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates postgresql-common xz-utils; \
    sed -ri 's/^#?[[:space:]]*create_main_cluster.*/create_main_cluster = false/' /etc/postgresql-common/createcluster.conf; \
    echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] https://apt.postgresql.org/pub/repos/apt trixie-pgdg main" \
        > /etc/apt/sources.list.d/pgdg.list; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        "postgresql-${PG_MAJOR}${PG_PACKAGE:+=${PG_PACKAGE}}" "postgresql-client-${PG_MAJOR}${PG_PACKAGE:+=${PG_PACKAGE}}" \
        pgbadger ${PG_CLUU_PACKAGE:+"pgcluu=${PG_CLUU_PACKAGE}"} \
        "postgresql-${PG_MAJOR}-cron=${PG_CRON_PACKAGE}" \
        "postgresql-${PG_MAJOR}-pgaudit=${PG_AUDIT_PACKAGE}" \
        ${PLPGSQL_CHECK_PACKAGE:+"postgresql-${PG_MAJOR}-plpgsql-check=${PLPGSQL_CHECK_PACKAGE}"} cron \
        openssh-server openssh-client sudo procps less nano vim-tiny zlib1g; \
    tar -C / -Jxpf /tmp/s6-overlay-noarch.tar.xz; \
    tar -C / -Jxpf /tmp/s6-overlay-x86_64.tar.xz; \
    rm -f /tmp/s6-overlay-noarch.tar.xz /tmp/s6-overlay-x86_64.tar.xz; \
    apt-get purge -y xz-utils; \
    apt-get autoremove -y; \
    rm -rf /var/lib/apt/lists/*; \
    # host keys are generated per container start (gm-entrypoint), never baked
    rm -f /etc/ssh/ssh_host_*; \
    test -x "/usr/lib/postgresql/${PG_MAJOR}/bin/postgres"; \
    # The engine's major only (G9.2; G3, v1.2 wave 2): the server and client
    # at it, libpq PGDG main's, no other major's server, client or extension
    case "$(dpkg-query -W -f '${Version}' "postgresql-${PG_MAJOR}")" in "${PG_MAJOR}".*) ;; *) exit 1 ;; esac; \
    case "$(dpkg-query -W -f '${Version}' "postgresql-client-${PG_MAJOR}")" in "${PG_MAJOR}".*) ;; *) exit 1 ;; esac; \
    case "$(dpkg-query -W -f '${Version}' libpq5)" in "${LIBPQ_MAJOR}".*) ;; *) exit 1 ;; esac; \
    others=$(dpkg-query -W -f '${Package} ${Status}\n' 'postgresql-[0-9]*' 'postgresql-client-[0-9]*' 2>/dev/null \
        | awk -v m="${PG_MAJOR}" '/ok installed$/ && $1 != "postgresql-" m && $1 != "postgresql-client-" m && index($1, "postgresql-" m "-") != 1 { print $1 }'); \
    if [ -n "$others" ]; then echo "another major's packages: $others" >&2; exit 1; fi; \
    if [ -n "${PG_PACKAGE}" ]; then \
        test "$(dpkg-query -W -f '${Version}' "postgresql-${PG_MAJOR}")" = "${PG_PACKAGE}"; \
        test "$(dpkg-query -W -f '${Version}' "postgresql-client-${PG_MAJOR}")" = "${PG_PACKAGE}"; \
    fi; \
    test -f "/usr/lib/postgresql/${PG_MAJOR}/lib/pg_stat_statements.so"; \
    pgbadger --version; \
    # pgCluu (G9): the pinned package; its report CGI and Apache
    # configuration deleted (no web server here, a report is read with scp);
    # no sysstat (players pass --disable-sar). Without a pin, none at all.
    if [ -n "${PG_CLUU_PACKAGE}" ]; then \
        test "$(dpkg-query -W -f '${Version}' pgcluu)" = "${PG_CLUU_PACKAGE}"; \
        rm -f /usr/lib/cgi-bin/pgcluu.cgi /etc/apache2/conf-available/pgcluu.conf; \
        rmdir --ignore-fail-on-non-empty /usr/lib/cgi-bin /etc/apache2/conf-available /etc/apache2 2>/dev/null || true; \
        test ! -e /usr/lib/cgi-bin/pgcluu.cgi; \
        test ! -e /etc/apache2/conf-available/pgcluu.conf; \
        test -x /usr/bin/pgcluu; \
        test -x /usr/bin/pgcluu_collectd; \
    else \
        if dpkg-query -W -f '${Status}' pgcluu 2>/dev/null | grep -q 'ok installed'; then exit 1; fi; \
        test ! -e /usr/bin/pgcluu; \
        test ! -e /usr/bin/pgcluu_collectd; \
    fi; \
    if dpkg-query -W -f '${Status}' sysstat 2>/dev/null | grep -q 'ok installed'; then exit 1; fi; \
    test "$(dpkg-query -W -f '${Version}' "postgresql-${PG_MAJOR}-cron")" = "${PG_CRON_PACKAGE}"; \
    test -f "/usr/lib/postgresql/${PG_MAJOR}/lib/pg_cron.so"; \
    test "$(dpkg-query -W -f '${Version}' "postgresql-${PG_MAJOR}-pgaudit")" = "${PG_AUDIT_PACKAGE}"; \
    test -f "/usr/lib/postgresql/${PG_MAJOR}/lib/pgaudit.so"; \
    # plpgsql_check (v1.4): the pinned package, or none at all
    if [ -n "${PLPGSQL_CHECK_PACKAGE}" ]; then \
        test "$(dpkg-query -W -f '${Version}' "postgresql-${PG_MAJOR}-plpgsql-check")" = "${PLPGSQL_CHECK_PACKAGE}"; \
        test -f "/usr/lib/postgresql/${PG_MAJOR}/lib/plpgsql_check.so"; \
    else \
        if dpkg-query -W -f '${Status}' "postgresql-${PG_MAJOR}-plpgsql-check" 2>/dev/null | grep -q 'ok installed'; then exit 1; fi; \
        test ! -e "/usr/lib/postgresql/${PG_MAJOR}/lib/plpgsql_check.so"; \
    fi; \
    # TLS (G5): OpenSSL at or above the floor; ssl-cert's snakeoil pair, the
    # same in every game built from this image, deleted: a game's TLS
    # certificate and key are per-game secrets (brick.yaml)
    dpkg --compare-versions "$(dpkg-query -W -f '${Version}' libssl3t64)" ge "${LIBSSL_FLOOR}"; \
    # zlib1g at or above DSA-6613-1's fix (D588)
    dpkg --compare-versions "$(dpkg-query -W -f '${Version}' zlib1g)" ge "${ZLIB_FLOOR}"; \
    rm -f /etc/ssl/private/ssl-cert-snakeoil.key /etc/ssl/certs/ssl-cert-snakeoil.pem; \
    test ! -e /etc/ssl/private/ssl-cert-snakeoil.key; \
    test ! -e /etc/ssl/certs/ssl-cert-snakeoil.pem; \
    # vault-post's core Perl (G5: no package added for the posting command)
    perl -MHTTP::Tiny -e 1; \
    perl -MJSON::PP -MFile::Temp -MSys::Hostname -e 1; \
    test -x "/usr/lib/postgresql/${PG_MAJOR}/bin/pg_basebackup"; \
    test -x /usr/sbin/cron; \
    # cron reads only postgres's crontab in its spool (volume cronspool):
    # no system crontab, no /etc/cron.d entry, no run-parts job as root
    rm -f /etc/crontab; \
    for d in /etc/cron.d /etc/cron.hourly /etc/cron.daily /etc/cron.weekly /etc/cron.monthly /etc/cron.yearly; do \
        if [ -d "$d" ]; then find "$d" -mindepth 1 ! -name .placeholder -delete; fi; \
    done; \
    # a job's files 0644, not 0664: Debian's pam_umask (USERGROUPS_ENAB) gives
    # postgres's jobs umask 0002, which would let the players' group pgconf
    # write the job logs in the setgid /var/log/postgresql/cron/
    printf 'session    optional   pam_umask.so umask=0022 nousergroups\n' >> /etc/pam.d/cron; \
    test "$(tail -n 1 /etc/pam.d/cron)" = "session    optional   pam_umask.so umask=0022 nousergroups"; \
    # the spool as Debian makes it (cron skips a crontab of another owner or mode)
    test "$(stat -c '%a %U:%G' /var/spool/cron/crontabs)" = "1730 root:crontab"; \
    # brick.yaml mounts the secret monitoring_password with postgres' gid
    test "$(id -u postgres):$(id -g postgres)" = "100:102"

# The pair (capture W3 §14.1; master spec 5.3, 8.2): PAIR, the second
# engine, its source and packages (brick.yaml's pair entry), declared after
# the engine's install so the engine's layer is shared by its image and its
# pair; empty on a single-engine image, where this step does nothing. The
# pair's server, client and extensions at their pins, so pg_upgrade --check
# finds both majors' builds (G3, v1.2 wave 3); pgCluu stays out of the pair
# image (G3: PAIR_PG_CLUU_PACKAGE is not installed), as does the pair's JIT
# (--no-install-recommends). Both majors' servers present, no third major.
ARG PAIR=
ARG PAIR_SOURCE=
ARG PAIR_PG_PACKAGE=
ARG PAIR_PG_CRON_PACKAGE=
ARG PAIR_PG_AUDIT_PACKAGE=
ARG PAIR_PG_CLUU_PACKAGE=
# Declared for the pair build's PAIR_<NAME> arguments, never installed: the
# 13-19 image carries no plpgsql_check (v1.4 D902).
ARG PAIR_PLPGSQL_CHECK_PACKAGE=
RUN set -eux; \
    if [ -z "${PAIR}" ]; then exit 0; fi; \
    case "${PAIR}" in *[!0-9]*) echo "PAIR ${PAIR}: not a major" >&2; exit 1 ;; esac; \
    if [ "${PAIR}" = "${ENGINE}" ]; then echo "PAIR ${PAIR}: the engine itself" >&2; exit 1; fi; \
    case "${PAIR_SOURCE}" in pgdg) ;; *) echo "PAIR_SOURCE ${PAIR_SOURCE}: only pgdg is built" >&2; exit 1 ;; esac; \
    export DEBIAN_FRONTEND=noninteractive; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        "postgresql-${PAIR}${PAIR_PG_PACKAGE:+=${PAIR_PG_PACKAGE}}" "postgresql-client-${PAIR}${PAIR_PG_PACKAGE:+=${PAIR_PG_PACKAGE}}" \
        "postgresql-${PAIR}-cron=${PAIR_PG_CRON_PACKAGE}" \
        "postgresql-${PAIR}-pgaudit=${PAIR_PG_AUDIT_PACKAGE}"; \
    rm -rf /var/lib/apt/lists/*; \
    for m in "${ENGINE}" "${PAIR}"; do \
        test -x "/usr/lib/postgresql/$m/bin/postgres"; \
        test -x "/usr/lib/postgresql/$m/bin/initdb"; \
        test -f "/usr/lib/postgresql/$m/lib/pg_stat_statements.so"; \
        test -f "/usr/lib/postgresql/$m/lib/pg_cron.so"; \
        test -f "/usr/lib/postgresql/$m/lib/pgaudit.so"; \
        case "$(dpkg-query -W -f '${Version}' "postgresql-$m")" in "$m".*) ;; *) exit 1 ;; esac; \
        case "$(dpkg-query -W -f '${Version}' "postgresql-client-$m")" in "$m".*) ;; *) exit 1 ;; esac; \
    done; \
    test -x "/usr/lib/postgresql/${PAIR}/bin/pg_upgrade"; \
    if [ -n "${PAIR_PG_PACKAGE}" ]; then \
        test "$(dpkg-query -W -f '${Version}' "postgresql-${PAIR}")" = "${PAIR_PG_PACKAGE}"; \
        test "$(dpkg-query -W -f '${Version}' "postgresql-client-${PAIR}")" = "${PAIR_PG_PACKAGE}"; \
    fi; \
    if [ -n "${PG_PACKAGE}" ]; then \
        test "$(dpkg-query -W -f '${Version}' "postgresql-${ENGINE}")" = "${PG_PACKAGE}"; \
    fi; \
    test "$(dpkg-query -W -f '${Version}' "postgresql-${PAIR}-cron")" = "${PAIR_PG_CRON_PACKAGE}"; \
    test "$(dpkg-query -W -f '${Version}' "postgresql-${PAIR}-pgaudit")" = "${PAIR_PG_AUDIT_PACKAGE}"; \
    case "$(dpkg-query -W -f '${Version}' libpq5)" in "${LIBPQ_MAJOR}".*) ;; *) exit 1 ;; esac; \
    others=$(dpkg-query -W -f '${Package} ${Status}\n' 'postgresql-[0-9]*' 'postgresql-client-[0-9]*' 2>/dev/null \
        | awk -v a="${ENGINE}" -v b="${PAIR}" '/ok installed$/ { ok = 0; \
            for (i = 1; i <= 2; i++) { m = (i == 1) ? a : b; \
                if ($1 == "postgresql-" m || $1 == "postgresql-client-" m || index($1, "postgresql-" m "-") == 1) ok = 1 } \
            if (!ok) print $1 }'); \
    if [ -n "$others" ]; then echo "a third major's packages: $others" >&2; exit 1; fi; \
    if dpkg-query -W -f '${Status}' "postgresql-${PAIR}-jit" 2>/dev/null | grep -q 'ok installed'; then exit 1; fi; \
    if dpkg-query -W -f '${Status}' pgcluu 2>/dev/null | grep -q 'ok installed'; then exit 1; fi; \
    test "$(ls /usr/lib/postgresql | sort -n | tr '\n' ' ')" = "$(printf '%s\n' "${ENGINE}" "${PAIR}" | sort -n | tr '\n' ' ')"

# Accounts: `player` (SSH by key only, member of `pgconf`, which owns the
# configuration with `postgres`); `postgres` comes from the package.
RUN set -eux; \
    groupadd --system pgconf; \
    useradd --create-home --home-dir /home/player --shell /bin/bash --groups pgconf player; \
    usermod --password '*' player; \
    chmod 0750 /home/player; \
    # configuration directory (volume `pgconf`), outside PGDATA
    rm -rf /etc/postgresql; \
    install -d -o postgres -g pgconf -m 2775 /etc/postgresql; \
    # seed marker directory (volume `gmstate`), root-owned, out of pgconf's reach
    install -d -o root -g root -m 0755 /var/lib/gm-state; \
    # the managed mode's parameter set, /etc/fogbank/params.conf (v1.1 master
    # spec 7.4): the root filesystem is read-only, so /etc/fogbank links to a
    # directory gm-entrypoint makes on the root-owned volume gmstate, in the
    # managed mode only (dangling otherwise)
    ln -s /var/lib/gm-state/fogbank /etc/fogbank; \
    # log directory (volume `pglog`): files readable by the players' group
    rm -rf /var/log/postgresql; \
    install -d -o postgres -g pgconf -m 2750 /var/log/postgresql; \
    # PGDATA (volume `pgdata`); on a pair image both majors' (capture W3 §14.2)
    for m in "${ENGINE}" ${PAIR}; do install -d -o postgres -g postgres -m 0700 "/var/lib/postgresql/$m/data"; done; \
    # fixed in-container paths for seeds, secrets, protected configs, validator
    install -d -m 0755 /opt/gm /opt/gm/seed /opt/gm/secrets /opt/gm/protected /opt/gm/validator /usr/local/lib/gm; \
    # read-only root: temporary files live under /run (see gm-entrypoint)
    rm -rf /tmp /var/tmp; \
    ln -s /run/tmp /tmp; \
    ln -s /run/tmp /var/tmp

COPY --from=rootfs-modes /rootfs/ /
COPY validator/validate.sh /opt/gm/validator/validate.sh

# Protected files: root-owned, read-only for everyone else.
RUN set -eux; \
    chown -R root:root /etc/s6-overlay /usr/local/sbin /usr/local/lib/gm /usr/local/bin/vault-post /opt/gm/validator \
        /etc/ssh/sshd_config /etc/sudoers.d/gm-player /etc/motd /etc/profile.d/gm-postgres.sh; \
    chmod 0755 /usr/local/sbin/gm-entrypoint /usr/local/sbin/gm-reload-db /usr/local/sbin/gm-restart-db \
        /usr/local/sbin/gm-validate /usr/local/sbin/gm-crontab /usr/local/lib/gm/healthcheck \
        /usr/local/sbin/gm-pg-switch /usr/local/sbin/gm-pg-upgrade /usr/local/sbin/gm-pg-basebackup \
        /opt/gm/validator/validate.sh /usr/local/bin/vault-post \
        /etc/s6-overlay/s6-rc.d/postgres/run /etc/s6-overlay/s6-rc.d/sshd/run /etc/s6-overlay/s6-rc.d/cron/run; \
    # root only: the GM check role's psql (its secret is root's alone), the
    # hand-over snapshot of pgdata and the standby's clone (not sudo wrappers)
    chmod 0700 /usr/local/lib/gm/check-psql /usr/local/sbin/gm-snapshot-db /usr/local/lib/gm/clone-standby; \
    perl -c /usr/local/bin/vault-post; \
    chmod 0644 /etc/ssh/sshd_config /etc/motd /etc/profile.d/gm-postgres.sh; \
    # the motd names the image's engine; on a pair image its pair and the
    # upgrade's wrappers, which a single-engine image's motd leaves out
    sed -i "s/@PG_MAJOR@/${ENGINE}/g" /etc/motd; \
    if [ -n "${PAIR}" ]; then \
        sed -i -e "s/@PG_PAIR@/${PAIR}/g" -e 's/^@PAIR@//' /etc/motd; \
    else \
        sed -i '/^@PAIR@/d' /etc/motd; \
    fi; \
    grep -q "PostgreSQL ${ENGINE} database node" /etc/motd; \
    if grep -q '@P' /etc/motd; then exit 1; fi; \
    chmod 0440 /etc/sudoers.d/gm-player; \
    visudo -c

# The accounts, generated at each start (v0.5 master spec 10.2, `no-access`;
# docs/gm.md, "Accounts and access"). The root filesystem is read-only, so
# the account files and the player's sudo rules live under /run, written
# by gm-entrypoint from the copies kept here: as built on a `fixable` or
# `report-only` node; without `player`, its group and its sudo rules on a
# `no-access` node. The image's own /run/gm-accounts holds the files as
# built: the Docker daemon resolves `docker exec -u postgres` (gmctl's
# exec) from the image's root filesystem, where the /run volume is not
# mounted, so the links must resolve there too; inside the container the
# volume, rewritten at each start, hides that copy. Last step: nothing
# after it resolves a name at build.
RUN set -eux; \
    install -d -o root -g root -m 0755 /usr/local/lib/gm/accounts /run/gm-accounts; \
    for f in passwd group shadow gshadow; do \
        cp -p "/etc/$f" "/usr/local/lib/gm/accounts/$f"; \
        cp -p "/etc/$f" "/run/gm-accounts/$f"; \
    done; \
    mv /etc/sudoers.d/gm-player /usr/local/lib/gm/accounts/sudoers-gm-player; \
    test "$(stat -c '%a %U:%G' /usr/local/lib/gm/accounts/shadow)" = "640 root:shadow"; \
    test "$(stat -c '%a %U:%G' /usr/local/lib/gm/accounts/sudoers-gm-player)" = "440 root:root"; \
    for f in passwd group shadow gshadow; do \
        ln -sfn "/run/gm-accounts/$f" "/etc/$f"; \
    done; \
    ln -s /run/gm-accounts/sudoers-gm-player /etc/sudoers.d/gm-player

ENV PG_MAJOR=${ENGINE} \
    PG_PAIR=${PAIR} \
    S6_READ_ONLY_ROOT=1 \
    S6_BEHAVIOUR_IF_STAGE2_FAILS=2 \
    S6_SERVICES_GRACETIME=8000 \
    S6_KILL_GRACETIME=1000 \
    PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/lib/postgresql/${ENGINE}/bin

EXPOSE 5432 22

# gm-entrypoint prepares /run, the configuration, the cron spool and PGDATA,
# then execs s6-overlay's /init, which supervises `postgres`, `sshd` and
# `cron` (down on a node seeding no crontab).
ENTRYPOINT ["/usr/local/sbin/gm-entrypoint"]
