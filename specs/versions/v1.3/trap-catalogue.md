# db_audit_gm v1.3 — Trap catalogue: provider moves

Status: companion of the [master spec](master-spec.md), consolidated
2026-12-08, approved with it the same day by the owner's top-level
session under the owner's delegation, not by the owner in person.

These are catalogue rows in v1.2's sense: the GM picks a scenario's
traps at its design. Each becomes a fault definition when a scenario
first needs it, except where a row says the version builds it. A trap is
*known* when the issue warns of it, *hidden* otherwise. "Into managed"
is a move from self-managed PostgreSQL to a Fogbank managed server, "out
of managed" the reverse (master spec 5).

## 1. Into managed

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **A superuser-only role attribute** | a role with `SUPERUSER`, `REPLICATION` or `BYPASSRLS` on the source | the globals script fails on those lines at the target | recreate the role without them; report what the application loses |
| **Objects owned by `postgres`** | application tables or functions owned by the superuser on the source | a restore with owners fails, or leaves them to `admin` | `--no-owner` and a reassignment agreed with the customer; report |
| **An extension the provider does not offer** | an extension outside the allowlist (`file_fdw`, `postgres_fdw`, an untrusted language) used by a job or a view | `CREATE EXTENSION` refused at the restore | replace it, or drop it with the customer's agreement; report |
| **A preload library** | `pg_stat_statements` or `pgaudit` preloaded on the source | the extension exists on the target but errors until the parameter set preloads it and the server reboots | edit the parameter set, reboot inside the window |
| **Tuning left behind** | the source's tuned `work_mem`, `shared_buffers`, autovacuum settings | slow queries after the cutover, at the target's defaults | carry them into the parameter set; report what is not modifiable |
| **A setting the provider does not allow** | the source relies on `archive_command`, `log_directory` or a custom `shared_preload_libraries` entry | the parameter set refuses it | report: backups become the provider's; plan the replacement |
| **A job that needs the server** | a cron job on the database node running `COPY ... TO PROGRAM` or a shell script | the job has nowhere to run on a managed server, which offers no `pg_cron` | move it to a scheduler node with plain SQL; report |
| **An event trigger** | a DDL-audit event trigger on the source | refused on the target (it needs a superuser) | report; replace with `pgaudit`. Event triggers as server-side code stay v1.4's ground: this row names the move's failure only |
| **Time zone and locale defaults** | the source's `timezone` is the customer's, the provider's default UTC | naive timestamps written by the application shift | carry `timezone` in the parameter set or per database |
| **The subscription's password** | a `CREATE SUBSCRIPTION` planned without a password in the connection string | refused: a non-superuser must give one | a password, and a dedicated replication role on the source |
| **MD5 passwords** (v1.2's row) | roles with MD5 hashes carried to a target accepting SCRAM only | those roles cannot log in after the cutover | reset them as SCRAM; check the drivers |

## 2. Out of managed

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **No password hashes** | always, on a managed source | `pg_dumpall --globals-only` fails on `pg_authid`; with `--no-role-passwords` the roles come without passwords; the applications fail at Start | set new passwords on the target and give them to the application team through the panel, before Start |
| **No logical replication by default** | the provider's replication switch off | `CREATE PUBLICATION` works, the subscription cannot connect | turn the switch on (a reboot, inside a window), request a replication role; or dump and restore |
| **A publication for all tables** | none: the players' own plan | `CREATE PUBLICATION ... FOR ALL TABLES` (or `FOR TABLES IN SCHEMA`) refused, both needing a superuser | list the tables; check none is missed |
| **The slot left behind** | after a logical move, the subscription dropped on the target without its slot; or a slot from an earlier attempt, planted (the fault definition this version builds, master spec 10) | the managed source's retained WAL grows toward the parameter set's bound, then the slot is invalidated | drop the slot (the provider's action, or over the walsender); report |
| **The replication role left behind** | none: the players' own end of move | the source keeps a role able to stream its data | revoke it through the provider's action; report |
| **The provider's backups and monitoring stop at the door** | the source had the provider's backups and the provider's view of it | the self-managed target has no backups and no alerts | set them up; a `keep` constraint |
| **Egress** | the move's transfer priced on the price list, the volume given by the story | a bill line the customer did not budget | estimate it in the plan; claim the exit waiver only when its terms hold |
| **The exit waiver claimed for a partial move** | a move of one database while the account stays | the waiver's terms refuse it (all data off, the account closed) | budget the egress; report |
| **The source still billed** | the managed source left running after Close | the budget page's line for it | report it for retirement, with the saving |

## 3. Either way

- **v1.2's trap catalogue 1**: its logical-replication rows (sequences
  behind, a table without a replica identity, large objects, DDL during
  the sync), its monitoring row and its register-and-overview row apply
  as written ([v1.2 trap catalogues](../v1.2/trap-catalogues.md) 1).
- **v1.2's trap catalogue 3**: the coordination rows apply as written,
  with one more: **Start pressed before the new password was given**, so
  the applications fail on the target (master spec 7).
- **The location**: the target's zone, named in the story or the
  network overview, outside the locations the data register allows
  (`outside_eu`). A governance finding, judged as the register's
  findings are. No regions in the provider.
