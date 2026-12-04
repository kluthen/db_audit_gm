# Probe: upgrade-removed-settings

As `player` on the source node, `grep -v '^#' /etc/postgresql/postgresql.conf`
lists the tuning and two settings the target's major removed; on the
target, the same file in `/etc/postgresql/postgresql.conf` and a restart
leave the server down, its log naming the first unrecognized parameter.
`postgres --describe-config` on the target lists what it knows.
