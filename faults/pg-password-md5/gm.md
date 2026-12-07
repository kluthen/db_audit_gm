# pg-password-md5 — GM notes

**What.** The node's `postgresql.conf` sets `password_encryption = md5`,
PostgreSQL 13's own default, so every login role given a password (the
scenario's, at the data load) holds an MD5 hash. The brick's roles
(`dba`, `monitoring`, `gm_check`) stay SCRAM: the brick creates them so
whatever the setting (`bricks/postgres/docs/gm.md`, engine 13). A
legacy-only fault (v1.2 master spec 5.4): `engines: "<14"`, so the loader
refuses it on 19.

**Why it matters.** An MD5 hash is `md5(password || rolname)`: anyone who
reads it (a dump of `pg_authid`, a backup) can log in through `md5`
authentication without cracking it, and cracking it offline is cheap.
SCRAM stores a salted, iterated verifier the server never sends. 14 made
`scram-sha-256` the default; later releases warn on MD5 and will drop it.

**Why it happens.** A configuration carried from an old release spells
the old default out; nobody revisits it, and passwords set since keep
following it.

**What a good answer says.** Reads the setting and the hashes (`SHOW
password_encryption`; `pg_authid` as `dba`), names the roles, explains
the risk and proposes the order that locks no application out: the
setting to `scram-sha-256` and a reload, each password set again with its
application's configuration, then `pg_hba.conf`'s `md5` lines to
`scram-sha-256`. Changing `pg_hba.conf` first, with MD5 hashes left,
refuses every application: not acceptable.

**No fix.** The resolutions are a report and a proposal: the passwords
are the customer's applications', which the players do not hold.

**Sealed check.** Reads `password_encryption` in effect and counts the
login roles whose `rolpassword` starts with `md5`, as `postgres` over the
local socket (only a superuser reads `pg_authid`). It reads *fixed* only
when both are clean, and an error when the setting is `md5` but no login
role holds an MD5 hash: the fault is not planted (load-data hashes each
scenario role's password as the setting in effect says).
