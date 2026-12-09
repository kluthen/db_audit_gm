# Issue: a managed server restarted by the provider's first round can race `load-data`

**ID:** `ISS-015_20261209_managed_initialize_restart_races_load_data`
**Ref:** `ISS-015`
**Date:** 2026-12-09
**Severity:** Medium
**Status:** Open
**Component:** `tools/gm/managed.py`
**Affects:** `gmctl load-data` on any scenario whose managed server's parameter set holds a restart-only setting (such as `shared_preload_libraries`) that its seed `postgresql.conf` lacks
**Seen on:** armenelos; v1.3-w3, chunk 10's throwaway setup of `skerrow-ferries-repatriation` (WIP c06a50b0)
**Reported by:** chunk 10's owner (coding-leader), v1.3 wave 3

---

## Summary

On its first round, the provider's `initialize` hook writes the managed
server's parameter set and calls `server.restart()` when a setting needs a
restart. `load-data` doesn't wait for the provider, so its psql found no
socket while the server was in its fast shutdown. `skerrow-ferries-cloud`
never hit it because its preload sits under `pending`.

## Workaround

Put the restart-only setting in the node's seed `postgresql.conf` as well,
so nothing waits for a restart at first start (done in
`skerrow-ferries-repatriation`).

## Fix direction

Either `load-data` waits for the provider's first round on managed nodes,
or `initialize` applies restart-only settings before the server's first
start.
