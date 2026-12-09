# pg-logical-slot-retained — GM notes

**What.** A logical replication slot with nothing behind it
(`active = false`): an earlier attempt's subscription dropped on the
other side without its slot, a connector removed, a test of logical
replication abandoned. On a self-managed node or a Fogbank managed
server (v1.3 master spec 10). Beside the physical
`pg-abandoned-replication-slot`, which it does not replace.

**Why it matters.** A logical slot promises its consumer two things: the
server keeps every WAL segment from the slot's `restart_lsn` on, and
vacuum keeps every catalog row version newer than its `catalog_xmin`.
With no consumer, neither point moves. `pg_wal` grows with every write;
on a self-managed node with `max_slot_wal_keep_size = -1` (the default)
until the disk is full and PostgreSQL stops. On a managed server the
provider's bound (`max_slot_wal_keep_size`, a quarter of the storage by
default; capture W1 §1.3) invalidates the slot first (`wal_status`
`lost`): the disk is saved, but whatever was meant to resume from the
slot cannot, and the storage held the bound's worth of WAL until then.
The catalogs' dead rows pile up meanwhile (the oldest `catalog_xmin` is
visible as `age(catalog_xmin)`). In a quiet game the WAL held back is
small; the risk is what it becomes in production.

**Why it happens.** `DROP SUBSCRIPTION` run with the connection to the
publisher down, or after `ALTER SUBSCRIPTION ... SET (slot_name = NONE)`,
leaves the slot on the publisher; a CDC connector uninstalled without
dropping its slot; a migration rehearsal abandoned halfway. After a
logical move (v1.3 trap catalogue 2, "The slot left behind") the source
keeps the slot of a subscription the players dropped on the target.

**What a good answer says.** The slot, its type (logical), its database
and plugin, that it is inactive and that nothing uses it (no walsender in
`pg_stat_replication`, no subscription in the topology naming it), the
WAL it holds and the outcome (disk full, or the slot invalidated past the
bound on a managed server), and ideally the `catalog_xmin` held back. The
fix: drop the slot after confirming nothing uses it.

**Fix path.** On a self-managed node, SQL as `dba`:
`SELECT pg_drop_replication_slot('<slot>')`. On a managed server the SQL
slot functions are closed to `admin` (master spec 6.3): `fogbank
drop-slot <server> <slot>` (refused while the slot is active), or over
the replication role's walsender (`DROP_REPLICATION_SLOT`), once the
switch is on and the role exists. Setting `max_slot_wal_keep_size` alone
does not drop the slot: an improvement, not the fix.

**Planting on a managed server** (capture W1 §1.8). A logical slot needs
`wal_level = logical`, which on a managed server only the replication
switch gives: the scenario seeds `fogbank.logical_replication: on` in
the server's `provider.parameters.set`, and the story says why the
switch is on (an earlier replication attempt). The script runs as
`postgres` over the node's socket, which the revocations do not stop;
it is no walsender command, so never counted out of bounds.

**Sealed check.** Present while a slot with that name exists, whether it
still retains WAL, has been invalidated (`lost`), or was picked up by a
consumer since.

**For v1.5.** The CDC connector's slot-retention trap is this fault, its
`slot-name` the connector's slot; it defines nothing of its own.
