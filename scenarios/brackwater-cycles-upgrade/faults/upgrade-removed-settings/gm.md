# upgrade-removed-settings — GM notes

**What.** The source's configuration, which the customer wants carried
over ("keep the settings our contractor tuned"), holds
`stats_temp_directory` (removed in 15) and `vacuum_defer_cleanup_age`
(removed in 16), set by the contractor's template (trap catalogue 1, "A
removed setting"). Planted in the source's seed `postgresql.conf`.

**Why it matters.** The new server refuses to start with a setting it does
not know: copy the file as is and restart, and the target is down. With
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
