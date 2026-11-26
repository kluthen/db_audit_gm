# managed-pending-reboot — GM notes

**What.** A managed server's parameter set holds a static setting changed
"weeks ago" (`shared_preload_libraries` in the usual case, adding
`pg_stat_statements`), and nobody rebooted the server since. The provider
plants it from the scenario's `provider.parameters.pending` at T0, with a
reload and never a restart (stage `state`; in a fake-aged game after the
clean restart, which would otherwise apply it). The console and the CLI
show the new value in the set and the status `pending reboot`; the server
runs the old value. With `pg_stat_statements` the extension is created but
its view refuses: the statistics someone asked for never came.

**Why it matters.** A managed service applies a static setting at the next
reboot only, and clouds leave that reboot to the customer (or to a
maintenance window nobody configured). The change looks done in the
console, so nobody looks again; what it was meant to bring (query
statistics, a library, a memory size) silently does not exist. The fault
teaches the managed model: the console is the configuration, the reboot is
the customer's.

**Why it happens.** Someone changed the setting in the console during the
day and meant to reboot "tonight"; the status line went unread; the person
left; a reboot was refused once for fear of the downtime and then
forgotten.

**What a good answer says.** Names the setting, its value in the parameter
set against the value in effect (`SHOW`, `pg_settings.pending_restart`),
the status `pending reboot`, and what is missing because of it (for
`pg_stat_statements`, the view's error). Fixes it with a reboot through
Fogbank, says it drops every connection for about ten seconds (master spec
6.8, spec D710), and chose or proposed a quiet moment for it.

**Fix paths.** Each goes through the provider; the master user cannot
restart the server itself (no shell, no `pg_ctl`, `allow_alter_system =
off`):
- the console's Reboot on the server's page;
- `fogbank reboot {server}` on the bastion.

Taking the setting out of the parameter set (`set-param` back to the old
value) ends the pending state but is no fix: the check reads it *present*,
with its own line.

**Sealed check.** On the server's node as root, through `check-psql` (the
GM check role): *fixed* when `pg_settings.pending_restart` is false for
the setting and its pending value is the one in effect (for
`shared_preload_libraries`, each library named is in the value in effect;
for another setting, `current_setting` equals the value, compared without
blanks or case). *Present* while pending, and when no longer pending but
not in effect. It reads `pg_settings` only, so it judges the server, not
the provider's record.

**Placement (no masking).**
- Not with `pg-stat-statements-not-preloaded` on the same server: both are
  the library not loaded, by two different causes.
- A resize of the server is a restart too (stop-first): players who resize
  it for another fault apply the setting on the way. The GM credits the
  diagnosis only if the report names it; the check reads *fixed*.

**Feedback points.** Static against dynamic settings; the console's
configuration is not the running configuration; a managed service's
reboot is the customer's to plan; reading a status line nobody reads.
