# Prometheus node for db_audit_gm (v0.2 master spec 7 and 7.2).
#
# Generic image: no scenario content. The seed configuration (scrape
# targets, retention) and the secret arrive at run time at the fixed paths
# declared in brick.yaml.
# Build:  docker build -t 127.0.0.1:5000/dbagm/prometheus:0.2.3 bricks/prometheus
# Architecture: x86_64 only (the s6-overlay and Prometheus archives below).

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

ARG S6_OVERLAY_VERSION=3.2.3.2
ARG PROMETHEUS_VERSION=3.16.0
# zlib1g, named in the install below (v0.6 spec D588): debian:13-slim ships
# +b1, and DSA-6613-1's fix is in trixie-security
# only, so naming it upgrades it; the build fails below this floor.
ARG ZLIB_FLOOR=1:1.3.dfsg+really1.3.1-1+deb13u1
# libssl3t64, named in the install below (spec D835): debian:13-slim ships
# 3.5.9, and DSA-6682-1's fix is in trixie-security only, so naming it
# upgrades it; the build fails below this floor.
ARG LIBSSL_FLOOR=3.5.10-1~deb13u1

# s6-overlay v3, pinned, verified against the release's published SHA-256.
ADD --checksum=sha256:5379750ed30a84bbd2e2dd74847ba6b5bd29cd0b2e3ea2ec58049b57eb2eda12 \
    https://github.com/just-containers/s6-overlay/releases/download/v${S6_OVERLAY_VERSION}/s6-overlay-noarch.tar.xz /tmp/
ADD --checksum=sha256:e6befcc96a437a3831386ecfc51808c5d3e939dc5fe3c02ae9284599e8aa2408 \
    https://github.com/just-containers/s6-overlay/releases/download/v${S6_OVERLAY_VERSION}/s6-overlay-x86_64.tar.xz /tmp/
# Prometheus, pinned, verified against the release's sha256sums.txt.
ADD --checksum=sha256:68727009472a2c02e1ff7f062fd5b3e637285bffc8fc2d340c76fb449d6e0f34 \
    https://github.com/prometheus/prometheus/releases/download/v${PROMETHEUS_VERSION}/prometheus-${PROMETHEUS_VERSION}.linux-amd64.tar.gz /tmp/

RUN set -eux; \
    export DEBIAN_FRONTEND=noninteractive; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        xz-utils openssh-server sudo curl procps less nano vim-tiny zlib1g libssl3t64; \
    tar -C / -Jxpf /tmp/s6-overlay-noarch.tar.xz; \
    tar -C / -Jxpf /tmp/s6-overlay-x86_64.tar.xz; \
    tar -C /tmp -xzf "/tmp/prometheus-${PROMETHEUS_VERSION}.linux-amd64.tar.gz"; \
    install -o root -g root -m 0755 \
        "/tmp/prometheus-${PROMETHEUS_VERSION}.linux-amd64/prometheus" \
        "/tmp/prometheus-${PROMETHEUS_VERSION}.linux-amd64/promtool" /usr/local/bin/; \
    rm -rf /tmp/s6-overlay-noarch.tar.xz /tmp/s6-overlay-x86_64.tar.xz \
        "/tmp/prometheus-${PROMETHEUS_VERSION}.linux-amd64.tar.gz" \
        "/tmp/prometheus-${PROMETHEUS_VERSION}.linux-amd64"; \
    apt-get purge -y xz-utils; \
    apt-get autoremove -y; \
    rm -rf /var/lib/apt/lists/*; \
    # host keys are generated per container start (gm-entrypoint), never baked
    rm -f /etc/ssh/ssh_host_*; \
    # libssl3t64 at or above DSA-6682-1's fix (D835)
    dpkg --compare-versions "$(dpkg-query -W -f '${Version}' libssl3t64)" ge "${LIBSSL_FLOOR}"; \
    # zlib1g at or above DSA-6613-1's fix (D588)
    dpkg --compare-versions "$(dpkg-query -W -f '${Version}' zlib1g)" ge "${ZLIB_FLOOR}"; \
    /usr/local/bin/prometheus --version | grep -q "version ${PROMETHEUS_VERSION} "

# Accounts: `prometheus` runs the server and owns its data; `player` (SSH by
# key only) is in `promconf`, which owns the configuration with `prometheus`.
RUN set -eux; \
    groupadd --system prometheus; \
    useradd --system --gid prometheus --home-dir /var/lib/prometheus --no-create-home \
        --shell /usr/sbin/nologin prometheus; \
    groupadd --system promconf; \
    useradd --create-home --home-dir /home/player --shell /bin/bash --groups promconf player; \
    usermod --password '*' player; \
    chmod 0750 /home/player; \
    # configuration directory (volume `promconf`)
    install -d -o prometheus -g promconf -m 2775 /etc/prometheus; \
    # TSDB (volume `promdata`)
    install -d -o prometheus -g prometheus -m 0750 /var/lib/prometheus; \
    # seed marker directory (volume `gmstate`), root-owned, out of promconf's reach
    install -d -o root -g root -m 0755 /var/lib/gm-state; \
    # fixed in-container paths for seeds, secrets, validator
    install -d -m 0755 /opt/gm /opt/gm/seed /opt/gm/secrets /opt/gm/validator /usr/local/lib/gm; \
    # read-only root: temporary files live under /run (see gm-entrypoint)
    rm -rf /tmp /var/tmp; \
    ln -s /run/tmp /tmp; \
    ln -s /run/tmp /var/tmp

COPY --from=rootfs-modes /rootfs/ /
COPY validator/validate.sh /opt/gm/validator/validate.sh

# Protected files: root-owned, read-only for everyone else.
RUN set -eux; \
    chown -R root:root /etc/s6-overlay /usr/local/sbin /usr/local/lib/gm /opt/gm/validator \
        /etc/ssh/sshd_config /etc/sudoers.d/gm-player /etc/motd; \
    chmod 0755 /usr/local/sbin/gm-entrypoint /usr/local/sbin/gm-reload-prometheus \
        /usr/local/sbin/gm-validate /usr/local/lib/gm/healthcheck /opt/gm/validator/validate.sh \
        /etc/s6-overlay/s6-rc.d/prometheus/run /etc/s6-overlay/s6-rc.d/sshd/run; \
    chmod 0644 /etc/ssh/sshd_config /etc/motd; \
    chmod 0440 /etc/sudoers.d/gm-player; \
    visudo -c

ENV S6_READ_ONLY_ROOT=1 \
    S6_BEHAVIOUR_IF_STAGE2_FAILS=2 \
    S6_SERVICES_GRACETIME=8000 \
    S6_KILL_GRACETIME=1000 \
    PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

EXPOSE 9090 22

# gm-entrypoint prepares /run and the configuration, then execs s6-overlay's
# /init, which supervises `prometheus` and `sshd`.
ENTRYPOINT ["/usr/local/sbin/gm-entrypoint"]
