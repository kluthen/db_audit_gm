# Probe: upgrade-removed-settings

As `player` on the source node, `grep -v '^#' /etc/postgresql/postgresql.conf`
lists the tuning and two settings the target's major removed; on the
target, the same file in `/etc/postgresql/postgresql.conf` makes `sudo
gm-restart-db` refuse ("postgresql.conf does not load; PostgreSQL was NOT
restarted"), its output naming the unrecognized parameters; the server
keeps running on the old file, and its log holds nothing of it.
`postgres --describe-config` on the target lists what it knows.
