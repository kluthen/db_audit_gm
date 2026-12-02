# v1.6 — Trap catalogues

Status: companion of the [master spec](master-spec.md), consolidated
2026-12-02, awaiting the owner's approval with it.

These are catalogues: the GM picks a scenario's traps, and the owner
does not. Each row becomes a fault definition when a scenario first
needs it (or when the definition of done asks for a few, master spec
19). Its `applies_to` names the engines it is planted on. The sources
are the research's, checked on 2026-12-02 (`specs/research/v1.5-engines/log.md`
L2, and the motives report `sources/mysql-pg-motives.md`, whose
unconfirmed claims stay unconfirmed). Rows marked *inferred* follow
from the two engines' documentation, not from a reported case.

## 1. A MySQL estate, audited as it runs

**What a DBA audits**: version and end of life; `sql_mode` (strict or
not); `character_set_server` and collations (`utf8mb3` against
`utf8mb4`); `innodb_flush_log_at_trx_commit` and `sync_binlog` (both 1
for durability); buffer pool sizing; `binlog_expire_logs_seconds`;
`max_connections`; `skip_name_resolve`; `local_infile`,
`secure_file_priv`, `bind_address`, `require_secure_transport`;
accounts (host `%`, empty passwords, anonymous users, application users
with `ALL`, `SUPER`, `FILE`, `PROCESS`, the authentication plug-in per
account, `DEFINER`s that no longer exist); replication (`SHOW REPLICA
STATUS`, GTID consistency, `super_read_only` on replicas, semi-sync
status); backups (consistency, the binlog position captured, a restore
ever tested); 8.0-era InnoDB values carried into an 8.4 or 9.7
configuration.

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **Binlogs filling the disk** | `binlog_expire_logs_seconds` raised to months, or binlogs kept for a replica long gone | the data volume grows steadily; `mysql_binlog_size_bytes` climbs; the disk alert | `PURGE BINARY LOGS` up to what the live replicas and the backups need; a sane expiry; report |
| **Broken replica** | the replica's SQL thread stopped on a duplicate key (a row written on the replica) | `Replica_SQL_Running: No`, `Last_SQL_Error`; lag grows on the dashboard; reports read stale data | find the conflicting row, fix it or skip the transaction with the customer's agreement, then re-clone if in doubt; report the cause |
| **Errant GTID** | a write on the replica (`read_only` off), its GTID absent from the source | `GTID_SUBTRACT(replica, source)` not empty; a failover would replay or lose it | `super_read_only` on the replica; inject an empty transaction on the source or re-clone; report |
| **Semi-sync fell back to async** | `rpl_semi_sync_source_timeout` low and the replica slow | `Rpl_semi_sync_source_status = OFF` while the customer believes every commit is on two servers | fix the replica's lag or the timeout; tell the customer what their guarantee really is |
| **Durability off** | `innodb_flush_log_at_trx_commit=2`, `sync_binlog=0` "for speed" | the configuration; nothing visible until a crash | 1 and 1, or report the accepted risk |
| **`utf8mb3` left behind** | old tables in `utf8` (3-byte) on a `utf8mb4` server | emoji and some names rejected or cut; mixed-collation join errors | convert the tables, agreed and measured; report |
| **Permissive `sql_mode`** | `STRICT_TRANS_TABLES` removed | silent truncation, zero dates in new rows | strict mode, with the application team (they own the inserts); report |
| **Native password on an application account** | the account on `mysql_native_password` (8.4 engine with the plug-in switched on) | works today; breaks on 9.7, where the plug-in is gone | move the account to `caching_sha2_password`; report as an upgrade blocker |
| **Auto-increment near its end** | an `INT` key near 2^31 | `mysql_info_schema_auto_increment_column_ratio` near 1 | widen to `BIGINT`, planned (a locking `ALTER`); report the date it runs out |
| **Long idle transaction** | a job that opens a transaction and sleeps | history list length grows, purge stalls, undo grows; `innodb_trx` oldest age | kill it, fix the job (the owning team's); report |
| **Metadata lock pile-up** | a nightly `ALTER` behind an open transaction, everything queued behind the `ALTER` | `Waiting for table metadata lock` in the process list; the application stalls | kill the blocker or the `ALTER`; schedule DDL; report |
| **Accounts from anywhere** | `'app'@'%'` with `ALL`, an anonymous account, a `dba` with an empty password | `mysql.user` | restrict hosts and grants; drop anonymous accounts |
| **Backup without consistency** | `mysqldump` without `--single-transaction`, or without the binlog position | the dump's header; no point-in-time recovery possible | fix the command; test a restore; report |
| **Name resolution** | `skip_name_resolve` off and a slow resolver, or the host cache blocking a host | slow connections, `Host is blocked`; (8.4 removed `FLUSH HOSTS`) | `skip_name_resolve` on with IP-based accounts; `TRUNCATE performance_schema.host_cache` |
| **Exporter metric types changed** | dashboards or alert rules written for exporter 0.20 against a 0.21 exporter | a panel empty, an alert that never fires | rewrite the query; report the monitoring gap |

## 2. MySQL to PostgreSQL: additions

v1.2's catalogue (v1.2 trap-catalogues.md 4, on branch `v1.2-spec`)
stands as it is: zero dates, sequences, `ON UPDATE CURRENT_TIMESTAMP`,
collations, implicit coercion, `tinyint(1)` and `unsigned`, `ENUM` and
`SET`, `utf8mb3` and mojibake, `DATETIME`, identifier case, loose
`GROUP BY`, the authentication plug-in, triggers and events. These rows
are added to it, from the technical differences the motives report
lists:

| Trap | Planted as | Shows up after the move | Accepted resolution |
|---|---|---|---|
| **Silent truncation by the migration tool** | AWS DMS-style limited LOB mode (32 KB default) on a JSON or text column with longer values; in the game, the copy tool's equivalent setting | the long values cut; the truncation only in the tool's log | full LOB mode or a size check before the cutover; compare lengths; report |
| **Upsert semantics** | `INSERT ... ON DUPLICATE KEY UPDATE` on a table with two unique keys, translated to `ON CONFLICT (id)` | conflicts on the other key now error; a retry loop double-counts | `ON CONFLICT` on the right target, or a `MERGE`; the application team's change; report |
| **`tinyint(1)` that is not a flag** | a `status tinyint(1)` holding 0 to 4 | pgloader's default cast to boolean loses the values | a `smallint` cast rule; report |
| **No pooler at the cutover** | an application with thousands of connections, thread-per-connection on MySQL | `too many clients` on PostgreSQL at the first peak | PgBouncer (the game's `pgbouncer` brick) before the cutover; report |
| **Explicit ids beside the identity** | a backfill inserting explicit ids while the application inserts through the sequence | duplicate keys after the backfill (Yelp's bug) | `setval` after the backfill; report |
| **Strict mode was off** | `sql_mode = ''` on the source | zero dates, cut strings and `'abc'` stored as 0 surface as rejected rows | clean at the source or map, agreed; report what the data really held |

## 3. PostgreSQL to MySQL

| Trap | Planted as | Shows up after the move | Accepted resolution |
|---|---|---|---|
| **Triggers and functions without a twin** | business rules in PL/pgSQL triggers (a no-double-booking check, Yelp's case) | the rule silently gone; double bookings | port to MySQL triggers or to the application, agreed; report what was dropped |
| **DDL is not transactional** | the migration script assumes a failed step rolls back | a half-applied schema after an error | idempotent steps, a checked order, a tested rollback; report |
| **Arrays and `jsonb`** | array columns, a `jsonb` column with a GIN index | no array type; JSON indexed only through generated columns | a join table or JSON plus generated-column indexes; report the queries that change |
| **`ON CONFLICT` and `RETURNING`** | the application's upserts on a named target, inserts reading back ids | `ON DUPLICATE KEY UPDATE` fires on any unique key; no `RETURNING` (MySQL 9.7: to verify) | the application team rewrites them; *report* |
| **Case-insensitive collation on load** | `Bob@x` and `bob@x` both in a unique column (PostgreSQL's deterministic collation allowed it) | the load fails on the unique key, or a row is dropped | decide the canonical row with the customer, or a binary collation on that column; report |
| **`timestamptz` against `DATETIME`** | times stored with zones | times shifted or zone lost (*inferred*) | `TIMESTAMP` (UTC, its 2038 limit) or `DATETIME` in UTC by convention; report |
| **Random UUID keys** | `uuid` primary keys generated at random | InnoDB's clustered index fragments; inserts slow down as the table grows | `BINARY(16)` with time-ordered UUIDs, or an integer key; report |
| **Sequences to `AUTO_INCREMENT`** | sequences shared by several tables, or set by hand | ids collide or restart (*inferred*) | `AUTO_INCREMENT` per table seeded above the maximum; report the shared case |
| **Partial indexes and expression indexes** | `WHERE deleted_at IS NULL` unique indexes | no partial index: the uniqueness rule is lost or blocks the load | a generated column plus a unique index; report |
| **Schemas against databases** | several PostgreSQL schemas in one database, cross-schema queries | MySQL schemas are databases: grants and names change | one MySQL database per schema, grants per database; report |
| **Identifiers over 64 characters** | long table or constraint names | the load refuses them (*inferred*) | shorten, with a mapping; report |
| **Readers left on PostgreSQL** | the BI tool reads the old database directly (Yelp's last blocker) | its figures freeze at the cutover | repoint it, or keep a feed; report |
| **No pooler needed, but connections still matter** | the PgBouncer settings carried over as `max_connections` | too few or too many threads | size `max_connections` and the thread cache; report |

## 4. ClickHouse

**What a DBA audits**: users and their passwords, host restrictions,
grants, quotas and settings profiles (`system.users`, `system.grants`);
the `default` user; `listen_host` and exposure; active parts per
partition and the partition key's cardinality; merges and mutations;
TTL clauses and whether they are applied; memory settings against the
container; disks and free space; backups (native `BACKUP`, incremental
chains) and a restore ever tested; the system log tables' own growth;
the monitoring endpoint.

The row marked *with replication only* waits for ClickHouse
replication (master spec 2, out of scope); it is kept so it is not
lost.

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **`default` user open** | `default` without a password, listening beyond localhost (the image's `CLICKHOUSE_SKIP_USER_SETUP` case; the DeepSeek exposure of 2025 was this) | connect as `default` from the bastion with no password | a password or no network for `default`; named users; report as critical |
| **Too many parts** | the loader inserting row by row, or a partition key by hour on a year's data | `system.parts` active parts per partition climbing; inserts delayed, then `TOO_MANY_PARTS` | batch the inserts (the loader's team), a coarser partition key; report |
| **TTL not applied** | a 30-day TTL the customer believes enforced, `merge_with_ttl_timeout` 4h and no merges on old partitions | rows past their TTL still there; the retention promised to the data register broken | `ALTER TABLE ... MATERIALIZE TTL`, or `ttl_only_drop_parts`; report |
| **Stuck mutation** | an `ALTER TABLE ... UPDATE` that fails on some parts | `system.mutations` with `is_done = 0`, a `latest_fail_reason`; merges blocked behind it | `KILL MUTATION`, fix and rerun; report |
| **Memory over the container** | `max_server_memory_usage` above the cgroup limit, the low-memory profile not applied | OOM kills of the server; `MEMORY_LIMIT_EXCEEDED` on reports | settings within the envelope; report |
| **System logs filling the disk** | `query_log`, `trace_log`, `metric_log` with no TTL | the disk alert; `system.parts` of the `system` database | TTLs on the system tables, or off; report |
| **Monitoring endpoint off** | the `<prometheus>` block left commented, a scrape target configured | the target down in Prometheus; an empty dashboard | enable it; report the gap |
| **Backup chain broken** | incremental `BACKUP`s whose base was deleted | a restore test fails | a new full backup; a retention that keeps the chain; report |
| **Replica of a ghost** (with replication only, later) | Keeper lost or wiped | `system.replicas.is_readonly = 1`, inserts refused | `SYSTEM RESTORE REPLICA` after Keeper is back; report |
| **Analytics copy of personal data** | the loader copies the customers' names and emails where the data register says only aggregates go | the tables' columns against the register | drop or pseudonymise, agreed; report (a governance finding) |
| **An analyst's DuckDB file** | a `.duckdb` file of the customers' table on the reporting node, outside the register | a file listing; the register | report; delete with the customer's agreement |
