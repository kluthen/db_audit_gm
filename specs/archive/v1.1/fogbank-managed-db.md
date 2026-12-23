> **Archived 2026-12-23.** Consolidated into the v1.1 master spec on 2026-11-24, and v1.1 released on 2026-12-07 (`main` `60bad1f8`, tag `v1.1`). Live summary: [v1.1 page](../../versions/v1.1/README.md). Relative links were written from `specs/versions/v1.1/`: `master-spec.md` is in `../../versions/v1.1/`; the four drafts link to each other here.

> **Consolidated 2026-11-24** into the [v1.1 master spec](master-spec.md), which wins where they differ (spec D643; its questions O314–O325 closed by D631–D642). Kept as the working record until v1.1 is archived. Written for v1.0 (spec D625) and moved here when the owner made Fogbank its own version; its links to `../../open-questions.md` and the scenario now point at the v1.1 tree.

# v1.1 (drafted for v1.0) — Fogbank Cloud: the managed database

Status: draft v1, 2026-11-24.

- **Ruled:** the managed database is in v1.0's cut, as research P5
  built it: the master user without superuser, the parameter set,
  pending reboot (D626).
- **Proposed:** the details below, with O322 for the owner's batch.
- Part of the split drafts listed in [fogbank-cloud.md](fogbank-cloud.md);
  research citations as there.

## 1. How the clouds do it

The owner asked whether RDS and Aurora are "recompiled with fewer
options (preventing shell access)" and whether they "also prevent
parameter changes". The research found (research L5):

- **Privileges close the shell, not recompilation.**
  - RDS's master user is `NOSUPERUSER CREATEROLE CREATEDB`, a member of
    `rds_superuser`. The real superuser, `rdsadmin`, is AWS's own.
  - `COPY ... PROGRAM`, server files and `lo_import`/`lo_export` need
    predefined roles the master user doesn't hold, and from PostgreSQL
    16 cannot grant itself.
  - Untrusted languages and `file_fdw` are not shipped.
- **Parameters are moved, not prevented.**
  - Server-wide settings live in a parameter group: dynamic ones apply
    at once, static ones leave the instance **pending-reboot**, and
    some are not modifiable.
  - `SET`, `ALTER ROLE ... SET` and `ALTER DATABASE ... SET` stay open
    for what a user may set, and a few superuser-only settings are
    elevated for the admin role.
- **Google Cloud SQL and Azure Flexible Server** follow the same pattern.

## 2. The kind on the `postgres` brick

A `managed-db` server is a `postgres` node rendered in the brick's
**managed mode**: a new version, built in v1.0
([fogbank-formats.md](fogbank-formats.md) 5).

| | Managed mode | Today, and on a `vm` server |
|---|---|---|
| `player` over SSH to the node | **none**: no key, no account | yes |
| The players' database login | **the master user**, `fogbank_admin`'s member, not a superuser | `dba`, a superuser (D34) |
| `postgresql.conf`, `pg_hba.conf` | the provider's, root-owned, never seeded editable | seeded, group-writable on a fixable node |
| Server-wide settings | the **parameter set**, through the console or the CLI | the files, `ALTER SYSTEM`, the sudo wrappers |
| Logs | downloaded through the console or the CLI to the bastion | read on the node |
| Restart | **reboot** in the console or the CLI | `gm-restart-db` |
| Jobs | `pg_cron`, once enabled | cron daemon and `pg_cron` (D206) |
| GM side (`gm_check`, validators, sealed checks, injection) | unchanged: through exec | unchanged |

- The master user's name is `admin` (proposed, O322). The GM hands its
  password over with the others: the brick's secret
  `fogbank_admin_password`, kind `password`, `handed_over: true`.
- It owns the scenario's application databases.

## 3. The roles, as P5 built them

The provider side runs as the real superuser `postgres`, which no
player ever holds:

- **`fogbank_admin`**, the group role (like `rds_superuser`):
  - `NOLOGIN NOSUPERUSER CREATEROLE CREATEDB`, no replication, no
    bypassrls;
  - granted, **with admin option**: `pg_monitor`, `pg_signal_backend`,
    `pg_checkpoint`, `pg_maintain`, `pg_read_all_settings`,
    `pg_read_all_stats`, `pg_stat_scan_tables`,
    `pg_create_subscription`, `pg_use_reserved_connections`;
  - `GRANT SET ON PARAMETER` on the **user-settable allowlist**
    (proposed, O322): `log_min_duration_statement`, `log_statement`,
    `log_lock_waits`, `log_temp_files`, `log_min_messages`,
    `deadlock_timeout`, `track_io_timing`, `temp_file_limit`,
    `session_replication_role`, `lc_messages`. These are the "what and
    when to log", never the "where", as on RDS (research L5).
- **`admin`**, the master user: `LOGIN CREATEROLE CREATEDB`, in
  `fogbank_admin`.
- **No `GRANT ALTER SYSTEM ON PARAMETER` to anyone.**

**Closed for the master user**, each checked in research P5 on
PostgreSQL 19:

- `COPY ... TO/FROM PROGRAM`, and `COPY` to or from server files;
- `pg_read_file`, `pg_ls_dir`, server-side `lo_import`/`lo_export`;
- granting itself `pg_execute_server_program` or
  `pg_read/write_server_files`;
- `ALTER ROLE ... SUPERUSER`, and creating a superuser, a `REPLICATION`
  or a `BYPASSRLS` role;
- `SET ROLE` or `SET SESSION AUTHORIZATION` to `postgres`;
- C functions, untrusted extensions, event triggers;
- terminating a superuser's backend;
- `pg_hba_file_rules`;
- `ALTER SYSTEM`.

The built brick's tests repeat that list (the definition of done,
[fogbank-cloud.md](fogbank-cloud.md) 1).

**Open by design**, as managed services allow:

- `SET`, `ALTER ROLE` and `ALTER DATABASE ... SET` for user-level
  settings and the allowlist. A per-database value **overrides the
  parameter set** in that database (research P5).
- `session_replication_role = replica`, which switches off triggers and
  foreign-key enforcement;
- trusted extensions, for a database owner;
- `pg_create_subscription`, with a password, as non-superusers must
  give one;
- `CHECKPOINT`.

## 4. The parameter set

A server's parameter set is its server-wide settings, our word for a
parameter group.

- **Where it lives:** an include file only the provider writes,
  `/etc/fogbank/params.conf`, root-owned, read through
  `include_if_exists` at the end of the provider's `postgresql.conf`.
- **It always sets `allow_alter_system = off`.** That setting can be
  set only in a file, which ALTER SYSTEM refuses (research P5). Even the
  superuser then gets "ALTER SYSTEM is not allowed in this
  environment".
- **The modifiable list** (proposed, O322) is a closed list the provider
  checks every request against:
  - memory and planner settings;
  - checkpoints and WAL sizing;
  - autovacuum;
  - logging what and when;
  - `shared_preload_libraries` from a fixed set (`pg_stat_statements`,
    `pg_cron`, `pgaudit`, `auto_explain`);
  - `max_connections`;
  - the extensions' own settings.

  Never modifiable, because each is a shell or file path or the game's
  own: `archive_command`, `restore_command`, `archive_library`,
  `ssl_passphrase_command`, `log_directory`, `data_directory`,
  `hba_file`, `config_file`, `dynamic_library_path`,
  `session_preload_libraries`, `local_preload_libraries`,
  `allow_alter_system`.
- **Values may be formulas of the type**, `{memory}` and `{cpu}`
  (`shared_buffers = {memory}/4`), recomputed at every resize, as RDS's
  `{DBInstanceClassMemory}` is (research L3).
- **Applying an edit:**
  - The provider validates the set: the modifiable list, the brick's
    envelope for each setting, and shared memory within the type.
  - It rewrites the file and reloads.
  - A **dynamic** setting applies at once.
  - A **static** one leaves `pending_restart` true in `pg_settings`, and
    the console shows the server **pending reboot**, with the settings
    waiting, until a **reboot**.

  The status is read from the server itself, never kept beside it
  (research P5).
- **The scenario seeds the initial set**
  ([fogbank-formats.md](fogbank-formats.md) 1). A planted fault may sit
  in it, or in a pending state the story explains.

## 5. Extensions, logs, `pg_hba`

- **Extensions.**
  - Trusted extensions are creatable by a database owner, as upstream
    allows.
  - Others come through the action **enable extension `<name>`
    [`<database>`]**, from an allowlist (proposed, O322:
    `pg_stat_statements`, `pg_cron`, `pgaudit`, `pg_buffercache`,
    `pgstattuple`, `pg_prewarm`). The provider runs `CREATE EXTENSION`
    as the superuser and grants the master user what RDS's master user
    gets on it.
  - An extension needing a preload adds it to the parameter set's
    `shared_preload_libraries` and waits for a reboot, as on RDS.
  - **`pg_cron` under the master user** is re-tested on the built image
    before it is allowed (job ownership: research P5 could not test it
    on `postgres:19`).
- **Logs.**
  - `pg_ls_logdir()` lists them for the master user (`pg_monitor`).
  - Reading them goes through the provider: `fogbank logs <server>` and
    the console list the files, and `fogbank logs <server> --download
    <file>` copies one to the players' home on the bastion, where
    **pgBadger** runs (the bastion gains it). This replaces D95's
    reading on the node, for managed servers only.
- **`pg_hba.conf`** is the provider's and always right. Network access
  rules come with networking, after v1.0 (research L5: on RDS, security
  groups and `rds.force_ssl` stand in for it). So `pg-hba-trust-remote`
  has no managed equivalent in v1.0.

## 6. Faults on a managed database

For each of today's catalogue faults living on a database node, the
managed equivalent
([fogbank-formats.md](fogbank-formats.md) 4 for the definitions):

| Catalogue fault | On a managed server |
|---|---|
| `pg-memory-over-envelope` | the same setting in the parameter set |
| `pg-stat-statements-not-preloaded` | the parameter set; the fix needs a reboot. The new fault `managed-pending-reboot` is the set changed and **never rebooted** |
| `pg-monitoring-option-absent` | the parameter set |
| `governance-statement-log-personal` | the parameter set, or a per-role or per-database setting; the evidence is in the downloaded logs |
| `pg-role-superuser` | becomes "the application connects as the master user" (a new variant, later) |
| `security-crontab-superuser`, `purpose-heavy-job-on-database-node` | through `pg_cron` |
| `pg-archive-command-silent` | not modifiable. Backups are the provider's, with the backup family (O49) |
| `pg-hba-trust-remote` | none in v1.0 (§5) |
| `pg-table-autovacuum-off`, `pg-join-index-missing`, `pg-abandoned-replication-slot` | unchanged (SQL) |
| `pg-standby-apply-delay` | a replica's parameter set, when replicas are servers (later) |
| new: a per-database setting overriding the set | managed only, later |

v1.0 builds `managed-pending-reboot` and the capacity and cost faults.
The other managed variants are listed for later scenarios.
