# v1.2 — Trap catalogues

Status: companion of the [master spec](master-spec.md), consolidated
2026-11-24, approved by the owner with it the same day.

These are catalogues: the GM picks a scenario's traps, and the owner
does not. Each row becomes a fault definition when a scenario first
needs it. Its `applies_to` names the engines it is planted on. The
version each PostgreSQL change came in is stated with it. The sources
are the release notes of each major, checked on 2026-11-24
(`specs/research/versions-migrations/log.md` L2).

## 1. PostgreSQL major upgrade (13 to 19)

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **A removed setting** | `postgresql.conf` carries a setting the target removed: `stats_temp_directory` (15), `vacuum_defer_cleanup_age`, `promote_trigger_file` (16), `old_snapshot_threshold`, `db_user_namespace` (17), `escape_string_warning` (19) | the new server refuses to start with the old file; `pg_upgrade` itself passes | carry the configuration over by hand; found by a pre-check or at the first start |
| **A removed authentication method** | a `radius` line in `pg_hba.conf` (RADIUS removed in 19) | the new server refuses its `pg_hba.conf` | replace the method; report who used it |
| **Checksums mismatch** | the 13 cluster has no data checksums, and a 19 `initdb` enables them by default (from 18) | `pg_upgrade` refuses mismatched clusters | `initdb --no-data-checksums`, then `pg_checksums` later; say so |
| **An extension without a target build** | an extension's library missing from the target, or binary-incompatible | `pg_upgrade --check` reports it; a restore fails at `CREATE EXTENSION` | install it in the new tree, or drop it with the customer's agreement |
| **Extensions not updated** | extensions left at their old version after `pg_upgrade` | `\dx` against `pg_available_extensions` | `ALTER EXTENSION ... UPDATE` |
| **reg\* columns** | a table with a `regproc`-style column holding data | `pg_upgrade --check` refuses | change the column, or dump and restore |
| **19's own blockers** | a `btree_gist` index on `inet` or `cidr`; a role or database name with a line break | `pg_upgrade --check` refuses (new in 19) | rebuild the index another way; rename |
| **Not enough disk for a copy** | the volume too small for `--copy` (counted by `fit`, not enforced) | `df`; the plan | `--link` or `--swap` (no rollback), or the other node |
| **Statistics** | dump and restore carries none; `pg_upgrade` to 18 or later carries optimizer statistics but not extended statistics or cumulative counters | slow plans after the cutover; `pg_stat_statements` empty | `vacuumdb --all --analyze-in-stages --missing-stats-only`, then `--analyze-only`; `ANALYZE` after a restore |
| **The forgotten standby** | the source has a standby | the standby still on 13, streaming from nothing | rebuild it from the new primary, or the rsync procedure (after `--link` only) |
| **Replication slots lost** | a logical slot a consumer depends on; `pg_upgrade` carries logical slots only from a source of 17 or later, physical slots never | the consumer's job fails | recreate the slot and resync |
| **Sequences behind** (logical) | from a 13 publisher sequences are not replicated (19's sequence sync needs a 19 publisher) | duplicate keys on the first inserts after the cutover | `setval` every sequence before the cutover |
| **A table without a replica identity** (logical) | a table with no primary key | updates and deletes fail on the source once published | a key, or `REPLICA IDENTITY FULL`; or another method |
| **Large objects** (logical) | data in large objects | silently absent from the target | move them by dump; report |
| **DDL during the sync** (logical) | a purpose's job altering a table during the sync | the subscription errors | pause the job, apply the DDL on both sides |
| **`public` schema rights** | applications relying on `PUBLIC`'s `CREATE` on `public` (revoked by default from 15; kept by `pg_upgrade`, lost by a restore into a fresh database) | an application's `CREATE TABLE` fails after a restore | grant it explicitly, or a schema of its own; report |
| **MD5 passwords** | roles with MD5 hashes (13's default; deprecated with warnings from 18) | warnings in the target's log at login | reset as SCRAM, `pg_hba.conf` to `scram-sha-256`; report |
| **`standard_conforming_strings`** | an application's strings relying on backslash escapes, or a dump made with the setting off | 19 forces it on: wrong strings, or a restore that fails | fix the queries (the application team's), or the dump; report |
| **Changed defaults** | settings tuned around 13's defaults: `max_locks_per_transaction` (its meaning changed in 19), JIT (off by default in 19) | a lock-table error or a plan change under load | retune; report |
| **The monitoring left behind** | the exporter, pgwatch or a dashboard on the old node, or reading `pg_stat_bgwriter`'s columns moved in 17 | gaps in Grafana after the cutover | repoint and fix; report |
| **The register and the overview** | the move puts data on a new node | the data register's locations and the network overview still name the old node | *propose* the corrected entries, as a register or overview fault is judged |

A collation trap (an index corrupted by a C library change) needs an
old engine on an older Debian. 13 and 19 on Debian 13 share one C
library, so it waits for engines with older bases.

## 2. Schema-to-schema migration with a mapping

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **A mapping row contradicting the target** | the mapping says `varchar(50)` where the target DDL says `varchar(30)`, or names a target column that does not exist | the load errors, or the players follow the mapping into a wrong type | follow the DDL, raise the row as an open question |
| **A lossy cast** | `numeric(10,2)` mapped to `integer`; a timestamp to a date | cents or times gone, silently | keep the precision, or ask; report |
| **Silent truncation** | a text value longer than the target's `varchar(n)`; an explicit cast to `varchar(n)` truncates without error in PostgreSQL | shortened values in the target | no truncating cast; reject and report the rows |
| **`NOT NULL` with no default and no source** | a new required column the mapping leaves blank | the load fails on the first row | a default agreed with the customer, an open question meanwhile |
| **Orphan rows** | legacy child rows whose parent is gone (the legacy schema had no foreign key) | the foreign key's validation fails after the load | reject and report them, or ask; never drop the constraint |
| **The JSON key spelled three ways** | the "extra info" column holding `phone`, `Phone` and `phone_number` across the years, numbers as strings and as numbers, a few rows not valid JSON | many values missing in the new column | coalesce the variants, report the invalid rows |
| **A date format that changed** | a text date in `DD/MM/YYYY`, older rows in `MM/DD/YY` or with two-digit years; a validity rule stored as `"1Y"` turned into an end date | dates shifted or rejected | parse per period; ask about the ambiguous ones |
| **Booleans from codes** | `Y`, `N`, `O` or empty mapped to `boolean` | the load errors on `O`, or empty becomes false silently | ask; report |
| **A new unique constraint** | duplicates in the legacy data the target forbids | the load fails, or the players drop the constraint | de-duplicate with a rule, report |
| **A dropped table still referenced** | a mapping row reading a legacy table the revised mapping drops | a script fails after the revision | follow the revision; report |
| **Reference data with no legacy source** | a new lookup table the target's foreign keys need, filled by nobody | every insert of a child fails | seed it from the target's documentation, or ask |
| **Triggers on the target during the load** | an audit trigger on the new tables | the load is slow and the audit table fills with the migration's rows | disable it for the load where allowed, or accept and report |
| **Sequences behind** | explicit ids loaded, sequences left at 1 | duplicate keys when the application starts | `setval` from each column's maximum |
| **The revision changes what is already loaded** | the revised mapping changes a type or rule on a table already migrated | the target holds the first mapping's values | reload that table; report the revision's effects |
| **Naive timestamps** | legacy timestamps without a zone, the target in `timestamptz` | times shifted by the zone offset | load in the customer's zone |

## 3. Coordination through the panel (with the `cutover` template)

The failure modes in master spec 8.4 need no planting. These are the
planted ones:

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **The release still writes an old column** | the application's new release has one query left on a legacy column name | errors on one key after Start | *report*, or Roll back and report: the application team's bug, found by the players |
| **The release built on the first mapping** | the application team built against the first mapping, the players migrated the revised one | errors after Start | *report*: the revision was not passed on |
| **A job not held** | a nightly job missing from the freeze's held jobs, running during the cutover | writes to the old node mid-cutover | include it in the plan; *report* |

## 4. MySQL to PostgreSQL (for the later version that takes MySQL)

| Trap | Planted as | Shows up after the move | Accepted resolution |
|---|---|---|---|
| **Zero dates** | `0000-00-00` values (data from before strict mode) | rejected rows, or `NULL` silently (pgloader's mapping) | `NULL`, a sentinel or a fix at the source, agreed; report |
| **Sequences not reset** | `AUTO_INCREMENT` values loaded, sequences at 1 | duplicate keys on the first inserts | `setval` each |
| **`ON UPDATE CURRENT_TIMESTAMP` lost** | an `updated_at` maintained by MySQL | the column stops changing; a purpose's watermark misses updates | a trigger on the target; report |
| **Case- and accent-insensitive comparisons** | the application relies on 8.4's default `utf8mb4_0900_ai_ci` | lookups that matched now miss; duplicates differing by case | a nondeterministic collation or `citext`, or `lower()` with a unique index |
| **Implicit coercion** | queries comparing strings to numbers (`'1abc' = 1` is accepted by MySQL) | errors in the PostgreSQL release | the application team fixes the query; *report* |
| **`tinyint(1)`, `unsigned`** | flags and unsigned counters | type errors, or values out of range | `boolean`; a wider integer or a check |
| **`ENUM` and `SET`** | enumerated columns | a value the target rejects; `SET`'s multiple values | an enum type or a check; an array or a join table |
| **`utf8` (3-byte) and mojibake** | double-encoded text, 4-byte characters cut off | garbled names | fix at the source before the load; report |
| **`DATETIME` against `TIMESTAMP`** | naive local times beside UTC-stored timestamps | times shifted | per column, in the customer's zone |
| **Identifier case** | mixed-case table names | the PostgreSQL release misses them | lower-case on load; report |
| **Loose `GROUP BY`** | a report query written for a server without `ONLY_FULL_GROUP_BY` | the query errors on PostgreSQL | rewrite it (the application team's); *report* |
| **The authentication plug-in** | the source account on `caching_sha2_password` | the migration tool cannot log in | a migration account on an accepted plug-in, or the dump path |
| **Triggers, procedures, events** | business logic in MySQL triggers or scheduled events | silently gone after a tables-only load | port them, or report what was dropped |
