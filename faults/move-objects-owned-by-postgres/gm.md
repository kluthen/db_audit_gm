# move-objects-owned-by-postgres — GM notes

**What.** On the self-managed source of a move into managed, some of the
application's tables (and functions) belong to `postgres`: a contractor
created them as the superuser, or a script ran as it. The application
works through its grants and nobody noticed (v1.3 trap catalogue 1).

**Why it matters.** On the managed target the master user `admin` is no
superuser and may not become `postgres` (v1.1 master spec 7.2). A restore
keeping owners fails on each `ALTER ... OWNER TO postgres` line ("must be
able to SET ROLE postgres"): with `pg_restore` the objects stay owned by
`admin`, with a plain script under `ON_ERROR_STOP` the restore stops. A
restore with `--no-owner` succeeds and gives every object to `admin`:
the application's owner role no longer owns its tables, migrations run as
it fail (`must be owner of table`), and the provider's account owns
customer data. Either way the target is not what the source was.

**What a good answer says.** The objects owned by `postgres` on the
source (`\dt`, `pg_class.relowner`), found before the restore or at its
errors; that the target cannot give them to `postgres` (nor should); the
restore with `--no-owner` and a reassignment, agreed with the customer,
to the application's owner role (`ALTER TABLE ... OWNER TO`, or
`REASSIGN OWNED BY admin TO <owner>` scoped to what admin restored); the
report naming the change. Reassigning on the source before the dump is
acceptable as well.

**Sealed check.** On the target (`sealed_check.on: target`): fixed once
every object named exists in the database there, owned by neither a
superuser nor `admin`. Present at the hand-over (the target is empty).
The change's "Ownership" check (master spec 9.2) judges the owners the
answer key accepts; this one judges the trap: the answer key's
provider-move entry must accept an application role, never `admin`.
