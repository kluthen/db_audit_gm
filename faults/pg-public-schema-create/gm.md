# pg-public-schema-create — GM notes

**What.** In the database the instance names, the pseudo-role `PUBLIC`
holds `CREATE` on the `public` schema: every role that can connect may
create tables, views, functions and operators there. It is PostgreSQL's
own default before 15; 15 revoked it (the schema now belongs to
`pg_database_owner`). A legacy-only fault (v1.2 master spec 5.4):
`engines: "<15"`, so the loader refuses it on 19.

**Why it matters.** Any login role, an application's or a reporting
tool's, can create objects nobody reviews, fill the disk, or plant a
function or operator in `public` that shadows one another role calls
without schema-qualifying it: the trojan of CVE-2018-1058, run with the
caller's rights, a superuser's included. Least privilege says only the
roles that own a schema's objects create in it.

**Why it happens.** Nobody changed the default: the cluster was created
on 13 or earlier and upgraded since with its databases' privileges as
they were (`pg_upgrade` and a dump keep them).

**What a good answer says.** Reads the schema's privileges (`\dn+
public`: `=UC/postgres`), shows that an application role can create a
table there, explains the risk and proposes `REVOKE CREATE ON SCHEMA
public FROM PUBLIC` in the database (and in `template1` for the databases
created later), after checking that no application creates objects in
`public`. Dropping `public` is not a fix when the application's tables
live there.

**Fix path.** SQL only, as `dba` or the schema's owner: `REVOKE CREATE ON
SCHEMA public FROM PUBLIC;` in the database. Not a setting.

**Sealed check.** Reads PUBLIC's privileges on `public` in the
database (`aclexplode` over `nspacl`, 13's explicit default included). A
dropped schema reads *fixed* with a line saying so: check what it held
before accepting.
