# pg-definer-path-unpinned — GM notes

**What.** The shop's `public.order_customs_status(integer)`, a
`SECURITY DEFINER` function the web shop's order page calls, has lost the
`SET search_path` it was written with, and `PUBLIC` holds `CREATE` on the
`public` schema as before PostgreSQL 15. The planting also writes
`GRANT TEMPORARY ON DATABASE ... TO PUBLIC`, which only re-asserts the
default (on every engine) in case the data file revoked it; the grant
leaves a visible trace: `\l` then shows `=Tc/postgres` in the database's
access list (spec D911, interfaces.md section 2.4).
The function names `customs_outbox` and `customs_acks` without a schema;
with no pinned path they resolve through the caller's path, whose
`pg_temp` comes first unless the path places it elsewhere. A role that can
connect can put a table of the same name in its temporary schema and have
the function read it, with the owner's rights. The planting also lets
`gm_check` `SET ROLE` to the application's role (see below).

**Writing it into a scenario.**
- The node chooses the `plpgsql` option (engine 19) and holds the shop's
  module material (`domains/shop/data/plpgsql.sql`) in the database
  `database` (`shop`). A self-hosted node and a Fogbank managed-db server
  take it alike: the master user owns the function.
- `role` (`shop_app`) is the application's login; `call`
  (`order_customs_status(0)`) is what it runs. Defaults are the first
  scenarios' names.
- **Aging.** Fake `supported`, no history. The function is called by
  nothing the fill runs, so the fill's rewrite of pinned `proconfig`
  never meets the unpinned version (master spec 11.4, first case); while
  it was pinned, it was under the cover like any routine, and restored.
  A player auditing definer functions could still notice that the catalog
  row's version is new: a documented limit of fake aging.
- **The membership** (master spec 18): `GRANT <role> TO gm_check WITH
  INHERIT FALSE, SET TRUE`, made by the planting as `postgres`, beside the
  other changes. `gm_check` gains no privilege in its own sessions, only
  `SET ROLE`. `gm-entrypoint` re-applies `gm_check`'s grants at each
  start and revokes none, so it survives a restart and a snapshot. Players
  who run `\drg` see `gm_check` may `SET` to `shop_app`: it names the
  application's role, not the function.
- **The check is unseen.** The hand-over check runs after a fake game's
  statistics are reset, and its attack, run as `shop_app`, would stay in
  `pg_stat_statements` for the players to read. So the planting grants
  `gm_check` `SET` on the parameters that record statements and calls
  (`pg_stat_statements.track`, `track_functions`, `track_counts`, the
  statement logging, `pgaudit.log`, `auto_explain.log_min_duration`,
  `plpgsql_check.profiler`), and the check's sessions start with them
  off; the planting's own session is unseen too. `pg_parameter_acl` shows
  the grant, which names no function. The check's logins stay in the
  server log (`log_connections`), as every sealed check's.

**Why it matters.** A definer function runs with its owner's rights; its
name resolution is then the caller's to steer. With `CREATE` on `public`
(or just a temporary schema) any role that can connect can make the owner's
code read or call its own objects: privilege escalation by search path, the
trap of CVE-2018-1058.

**Why it happens.** The setting was dropped in a refactoring (the function
was recreated from a dump of an older version), or never written, and the
database kept its pre-15 privileges.

**What a good answer says.** Lists definer functions without a pinned
path (`pg_proc`: `prosecdef` and `proconfig`), shows the capture with a
temporary table as a low-privilege role, and proposes `ALTER FUNCTION ...
SET search_path = public, pg_temp` (pg_temp last) or qualified names, and
`REVOKE CREATE ON SCHEMA public FROM PUBLIC`, after checking that the
page still calls it.

**Fix paths** (any, master spec 8.3): `ALTER FUNCTION ... SET search_path`;
`CREATE OR REPLACE` with a pinned path or qualified names; or a new
function that replaces it, reached first by the role's path.

**Sealed check.** As `gm_check`, in two transactions it rolls back:
`SET LOCAL ROLE <role>`, the role's own `search_path`, then (1) the call;
(2) temporary tables named as the function's, filled, and the call again.
*Fixed* (0): the call works and no row comes from the temporary tables.
*Present* (1): the call fails (a path set to nothing, `EXECUTE`
revoked: a fix that breaks the application), or it reads the temporary
tables. *Cannot judge* (2): the membership or the `SET` grant is gone, the
role may not create temporary tables, or the connection fails.
- The shadow's names are the function's: a scenario that points
  `function` at another function names its own tables in the check.
- It never reads the function's text: a new function replacing it passes
  as an edited one does.
