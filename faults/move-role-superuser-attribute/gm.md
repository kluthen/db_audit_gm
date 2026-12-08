# move-role-superuser-attribute — GM notes

**What.** On the self-managed source of a move into managed, a role holds
`BYPASSRLS`, `REPLICATION` or `SUPERUSER`: given once by a contractor to
"make it work" (a reporting job blocked by a row-level policy, a sync
tool, a migration script). The managed target's master user `admin` is
no superuser (v1.1 master spec 7.2), and only a superuser may grant those
attributes, so the role's line in the globals script is refused there (v1.3
trap catalogue 1).

**Why it matters.** The move's script fails on that line: the role is
missing on the target, or exists without the attribute, and the
application fails at Start or behaves differently. With `BYPASSRLS` gone,
row-level security applies to the role: queries that saw every row now
see a policy's subset, silently, or none. With `REPLICATION` gone, the
tool that streamed stops. With `SUPERUSER` gone, everything that relied on
it (reading any table, `COPY ... TO PROGRAM`, creating untrusted
functions) fails. A managed provider never sells these; the players must
find out before the cutover, not at it.

**What a good answer says.** The role and its attribute, found on the
source (`\du`, `pg_roles`) or from the refused line; that the target
cannot grant it; what the application loses; the role recreated without
it (its password set again, with the application team's agreement),
what replaces the attribute where the application needs one (a policy
for the role, `pg_read_all_data`, the provider's replication role), and
the report naming the change.

**Fix path.** On the target as `admin`: `CREATE ROLE <role> LOGIN
PASSWORD ...` without the attribute, or the globals script edited; the
grants the source's role had, repeated. Removing the attribute on the
source before the dump is acceptable too, once the application is shown
not to need it: the check reads the target only.

**Sealed check.** On the target (`sealed_check.on: target`): fixed once
the role exists there without the attribute. Present at the hand-over
(the target is empty) and while the role's line stays refused. The
change's "Roles and logins" check (master spec 9.2) judges the
application roles' logins; this one judges the trap.

**With pg-role-superuser.** `SUPERUSER` on an application's login is
`pg-role-superuser`'s security finding as well: plant one or the other on
a role, not both, unless the answer key accepts either finding for it.
