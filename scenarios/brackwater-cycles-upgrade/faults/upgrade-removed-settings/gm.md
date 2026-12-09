# upgrade-removed-settings — GM notes

**What.** The source's configuration, which the customer wants carried
over ("keep the settings our contractor tuned"), holds
`stats_temp_directory` (removed in 15) and `vacuum_defer_cleanup_age`
(removed in 16), set by the contractor's template (trap catalogue 1, "A
removed setting"). Planted in the source's seed `postgresql.conf`.

**Why it matters.** The new server does not start with a setting it does
not know. Copy the file as is and `sudo gm-restart-db` refuses
("postgresql.conf does not load; PostgreSQL was NOT restarted", naming the
settings): the target keeps running on its old configuration, the file
in place waiting for the next start. At the next start of db-new's
container (a host reboot, a redeploy), PostgreSQL does not start on that
file: s6 retries it in a loop, the node stays reachable over ssh, the
database is down, and the error goes to the container's output, not to
`/var/log/postgresql`. With
logical replication that costs nothing to the hire site (the source still
serves) unless it happens after the switch.

**What a good answer says.** Compares the configuration with the target's
settings before the move (`postgres --describe-config` on the target, the
release notes), drops the two removed settings, carries over the rest, and
says so in the report. A restart of the target is needed for
`shared_buffers`.

**Sealed check.** On the source, reading `db-new` through `check-psql
--node db-new` (as `gm_check`, admitted by `db-new`'s `host all gm_check
samenet` line): present while its server does not answer, or `work_mem`, `random_page_cost` or
`effective_cache_size` differ from the source's tuning.
