# Provider moves: research draft

Status: draft v1, 2026-12-08, research only. Nothing here is decided.
Tentative items are tagged `(proposed)`. Questions for the owner are
PM-Q*, in [open-questions.md](open-questions.md).

## 1. What a provider move means in this game

The owner placed provider moves at v1.3 (spec D677, after D671 closed
O326). The roadmap row: "migrating a database from one provider to
another". D272 had listed it among v1.0-to-v2's DBA work, beside
upgrades, hotfixes, spawned report instances and replication set-up.

### 1.1 The ends a move can have

The game has one provider, Fogbank Cloud (v1.1). A scenario node is
one of three things:

| End | What the players hold | In the code |
|---|---|---|
| **Self-hosted, no provider** (the customer's own racks or a hosting company) | SSH as `player`, the superuser `dba`, the files, the sudo wrappers | a `postgres` node with no `provider:` |
| **A Fogbank `vm` server running PostgreSQL itself** | the same as self-hosted, plus a type, a price, resize and reboot | `provider: {kind: vm}`, as skerrow's `old-bookings` |
| **A Fogbank managed database** | the master user `admin` (not a superuser), the parameter set, the extension allowlist, logs downloaded through the console | `provider: {kind: managed-db}`, `postgres` 0.6.0 or later in managed mode |

So "from one provider to another" reads, in this game, as **between
self-managed PostgreSQL and Fogbank's managed database**, in either
direction. Self-hosted and `vm` differ by the bill, not by what the DBA
can do. A move between two clouds would need a second fictional
provider (framing D in the objective draft).

### 1.2 The directions, and why they are not symmetric

| Direction | Real-world name | What makes it hard |
|---|---|---|
| **Self-managed to managed** | "move to the cloud", lift and shift | the target refuses what needs a superuser: roles with `SUPERUSER` or `REPLICATION`, objects owned by `postgres`, untrusted or unlisted extensions, event triggers, `COPY ... PROGRAM` jobs; server settings go into a parameter set, some not modifiable |
| **Managed to self-managed** | repatriation, cloud exit | the source keeps its secrets: no `pg_authid` (no password hashes), no physical replication, logical replication only if the provider opens it; egress is billed |
| **Managed to managed** | region or account move, provider swap | both sides restricted; usually a provider feature (snapshot restore, read replica in another region) or a DMS-like service |
| **Managed major upgrade** | an "engine version" action | not a move; the v1.2 build notes put it "for later with provider moves" (v1.2 README, item 7) |

The asymmetry is the teaching content: the DBA who moved a database
into a managed service learns what they gave up the day they try to
move it out.

### 1.3 The story already has one

skerrow-ferries-cloud's story has the bookings database moved to
Fogbank in April, and `old-bookings`, its idle copy "kept for the
migration's tests", is a planted cost fault (f2). A provider move
mission is the forward-looking version of that history.

## 2. Real-world patterns

From web research on 2026-12-08, against the current PostgreSQL 19
documentation and the current AWS, Google Cloud and Azure pages. Each
claim carries its source. **[unconfirmed]** marks a claim the research
could not confirm from a primary page.

### 2.1 The three managed services agree on the master user

- **No customer superuser anywhere.**
  - RDS's master user is `LOGIN NOSUPERUSER CREATEDB CREATEROLE
    NOREPLICATION`, a member of `rds_superuser`; "you can't connect
    using the PostgreSQL superuser account"
    ([AWS, rds_superuser](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Appendix.PostgreSQL.CommonDBATasks.Roles.rds_superuser.html)).
  - Cloud SQL's `postgres` user has `CREATEROLE`, `CREATEDB` and
    `LOGIN`, and "does not have the SUPERUSER or REPLICATION
    attributes"; `pg_authid` and `pg_shadow` are restricted
    ([Google, users](https://docs.cloud.google.com/sql/docs/postgres/users)).
  - Azure Flexible Server's admin is `NOSUPERUSER`, a member of
    `azure_pg_admin`; only Microsoft holds `azuresu`
    ([Microsoft, users](https://learn.microsoft.com/en-us/azure/postgresql/security/security-manage-database-users)).
- **Fogbank's `admin` already matches this** (3.1): v1.1 built it on
  RDS's pattern.

### 2.2 Dump and restore

- `pg_dump` copies one database and never the roles; globals need
  `pg_dumpall`. Parallel dump (`-j`) needs the directory format.
  Without `--no-owner`, `ALTER OWNER` fails unless the restore runs as
  a superuser or as every object's owner; with it, the restoring user
  owns everything, on a managed target the master user
  ([pg_dump](https://www.postgresql.org/docs/current/app-pgdump.html)).
- **Into managed**: AWS: "pg_dumpall requires super_user permissions
  that are not granted ... so it cannot be used for importing data";
  it recommends `pg_dump -Fc` and `pg_restore -j`, and during the load
  backups off, `autovacuum` off, `synchronous_commit = off`, larger
  `maintenance_work_mem` and `max_wal_size`
  ([AWS, importing](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/PostgreSQL.Procedural.Importing.html)).
- **Out of managed**: `pg_dumpall --globals-only --no-role-passwords`
  reads `pg_roles` instead of `pg_authid`; restored roles have no
  password, and "password authentication will always fail until the
  password is set"
  ([pg_dumpall](https://www.postgresql.org/docs/current/app-pg-dumpall.html)).
  **Every role's password must be reset on the way out.**
- **Downtime scales with size**: Microsoft's offline benchmark on a
  4-vCore target: 1 GB about a minute, 10 GB about 8 minutes, 100 GB
  about an hour, 1 TB about 7 hours
  ([Azure migration best practices](https://learn.microsoft.com/en-us/azure/postgresql/migrate/migration-service/best-practices-migration-service-postgresql)).
  Here every database is under a gigabyte (the brick reserves 2.25 GB
  per node), so, as v1.2 7.4 already says, only a tight downtime budget
  makes methods differ.
- **pgcopydb** replaces `pg_dump -j | pg_restore -j`, copies roles
  (`pg_dump` does not), and follows changes for a cutover with
  `clone --follow` and a sentinel end position
  ([pgcopydb](https://pgcopydb.readthedocs.io/en/latest/intro.html)).
  Azure's migration service runs it underneath.

### 2.3 Logical replication into and out of a managed service

- **What it never carries** (PostgreSQL 19): DDL, sequences (19's
  `ALTER SUBSCRIPTION ... REFRESH SEQUENCES` needs a 19 publisher),
  large objects, views, materialized views, foreign tables
  ([restrictions](https://www.postgresql.org/docs/current/logical-replication-restrictions.html)).
- **Into managed**: the managed side subscribes. `CREATE SUBSCRIPTION`
  needs `pg_create_subscription` and `CREATE` on the database; a
  non-superuser's subscription forces `password_required = true`
  ([CREATE SUBSCRIPTION](https://www.postgresql.org/docs/current/sql-createsubscription.html)).
  Fogbank's `admin` holds `pg_create_subscription` today.
- **Out of managed**: each provider has a switch, static, needing a
  reboot, and a replication grant:
  - RDS: `rds.logical_replication = 1` sets `wal_level`,
    `max_wal_senders` and `max_replication_slots`; `rds_replication`
    lets a role manage and stream slots; AWS warns that an unread slot
    "can quickly fill up your DB instance's storage"
    ([AWS, logical replication](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/PostgreSQL.Concepts.General.FeatureSupport.LogicalReplication.html)).
  - Cloud SQL: `cloudsql.logical_decoding = on` (a restart), and
    `ALTER USER ... WITH REPLICATION` for the replication user
    ([Google, logical replication](https://docs.cloud.google.com/sql/docs/postgres/replication/configure-logical-replication)).
  - Azure: `wal_level = logical` in the server parameters, a restart,
    and `ALTER ROLE <admin> WITH REPLICATION`; at 95 % storage the
    server goes read-only, and Azure may drop an inactive slot
    ([Microsoft, logical](https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/concepts-logical)).
- **Physical replication out of a managed service**: Cloud SQL
  documents external replicas as logical only
  ([Google, replication](https://docs.cloud.google.com/sql/docs/postgres/replication)).
  For RDS and Azure no vendor page says so outright; it follows from
  no superuser, no host and no WAL access **[unconfirmed as a vendor
  statement]**.

### 2.4 Migration services

- **AWS DMS** (full load and change capture): a self-managed source
  needs a superuser; tables without a primary key lose their updates
  and deletes; OID large objects are not migrated; unconstrained
  `numeric` becomes `numeric(28,6)`; JSON is a LOB and truncated in the
  default limited-LOB mode; DMS creates tables and primary keys only,
  no secondary indexes, foreign keys or users
  ([DMS PostgreSQL source](https://docs.aws.amazon.com/dms/latest/userguide/CHAP_Source.PostgreSQL.html),
  [DMS best practices](https://docs.aws.amazon.com/dms/latest/userguide/CHAP_BestPractices.html)).
- **Google Database Migration Service**: `pglogical` in every source
  database, preloaded, `wal_level = logical`; the user needs
  `REPLICATION`, not a superuser; "user login credentials and roles"
  are not migrated, nor large objects or DDL; unsupported extensions
  are dropped
  ([configure source](https://docs.cloud.google.com/database-migration/docs/postgres/configure-source-database),
  [known limitations](https://docs.cloud.google.com/database-migration/docs/postgres/known-limitations)).
- **Azure's migration service**: pgcopydb underneath; offline and
  online; a migration lives at most 7 days, the cutover within 72 hours
  of the base copy; the target needs about 1.25 times the source's
  size (best-practices page above).
- **For the game**: every one of these is a scripted logical
  replication with the same holes (keys, large objects, sequences,
  roles). Their lesson is the holes, not the tool.

### 2.5 Cutover

- **Validation before the switch**: row counts per table, object
  counts (tables, sequences, extensions, procedures, indexes), and
  minimum and maximum of key ids; "comparative size of databases is
  not the right metric" (Azure best practices). v1.2's change checks
  already do this.
- **The practitioner's order** (Crunchy Data): the schema with
  `--no-acl --no-owner`, the publication, replica identity for tables
  without a key, wait until every table is `r` in
  `pg_subscription_rel`, stop writes, `setval()` every sequence
  **before** the first production write, repoint
  ([Crunchy Data](https://www.crunchydata.com/blog/postgres-migrations-using-logical-replication)).
- **DNS TTLs, a pooler repointed, reverse replication as the rollback**:
  standard practice, but no vendor page found **[unconfirmed as a
  sourced recommendation]**. v1.2 already covers a pooler and an
  application repoint; reverse replication is allowed by the same
  publication and subscription rules.

### 2.6 Extensions and parameters

- RDS's list has `pg_cron`, `pgaudit` and `pglogical`, and no
  `plpython3u` or `plperlu`
  ([AWS, extensions](https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-extensions.html)).
  Azure needs an extension in `azure.extensions` first, and preloads
  through server parameters. Google's migration service drops what
  Cloud SQL does not support.
- Parameters live in a parameter group or flags; static ones need a
  reboot. Fogbank's parameter set is the same (v1.1 7.4).
- **Collation**: glibc 2.28 changed sort order and corrupts text
  b-tree indexes after a **binary** move (base backup, streaming,
  `pg_upgrade`); dump and restore and logical replication rebuild the
  indexes and are safe
  ([wiki, locale data changes](https://wiki.postgresql.org/wiki/Locale_data_changes)).
  Every game image shares Debian 13's C library, so this trap stays
  where v1.2 left it (older bases later).

### 2.7 Roles and passwords

- No managed source gives up password hashes (2.2). Out of managed,
  every application's password changes, and the application team has
  to take the new one: a coordination step as much as a technical one.
- **SCRAM and MD5**: RDS defaults `password_encryption` to
  `scram-sha-256` from 14 and `md5` on 13; once only SCRAM is
  accepted, MD5 roles cannot log in, and old drivers have no SCRAM
  ([AWS, password encryption](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/PostgreSQL_Password_Encryption_configuration.html)).
  v1.2's MD5 trap carries over.
- **Ownership**: with `--no-owner` the master user owns everything;
  without it, owners and grants naming roles absent from the target
  fail (pg_dump page). Globals first, or `--no-acl`.

### 2.8 Egress

- AWS: 100 GB a month of internet egress free; the first tier about
  $0.09 per GB **[unconfirmed from AWS's own table]**; so about $90 per
  TB out ([AWS, EC2 pricing](https://aws.amazon.com/ec2/pricing/on-demand/)).
  Inbound is free; DMS bills its replication instance.
- **Free exit programmes, 2024**:
  - Google, January 2024, per service, without leaving entirely
    ([Google blog](https://cloud.google.com/blog/products/networking/eliminating-data-transfer-fees-when-migrating-off-google-cloud));
  - AWS, March 2024: ask Support first, move all data, a fixed window
    (60 days at launch; later windows **[unconfirmed]**)
    ([AWS blog](https://aws.amazon.com/blogs/aws/free-data-transfer-out-to-internet-when-moving-out-of-aws/));
  - Azure, March 2024: advance notice, 60 days, all subscriptions
    cancelled ([Azure update](https://azure.microsoft.com/updates/now-available-free-data-transfer-out-to-internet-when-leaving-azure/),
    from search results).
- **How cost shapes the method**: a long online migration pays egress
  on the full copy and on weeks of change stream; a dump pays once on
  compressed data. A partial move does not qualify for AWS's or
  Azure's waiver.

### 2.9 How moves fail

- **Sequences forgotten**: the most common; duplicate keys on the first
  inserts (Crunchy Data above;
  [GitLab omnibus issue 8391](https://gitlab.com/gitlab-org/omnibus-gitlab/-/issues/8391)).
- **A slot left behind** fills the source's disk (AWS, Azure above).
- **Tables without a key** silently lose updates and deletes in every
  migration service.
- **Large objects** never move by replication.
- **Rehearsals**: GitLab's Azure-to-GCP move (2018) replicated ahead
  and failed over in a planned window of about two hours, after several
  rehearsed failovers
  ([GitLab blog](https://about.gitlab.com/blog/gitlab-journey-from-azure-to-gcp/);
  details from search summaries **[partly unconfirmed]**).

## 3. What the code does today (read 2026-12-08, dev `04470bbc`)

Paths are from the repository root.

### 3.1 The managed database

- **Built by the `postgres` brick's managed mode**
  (`bricks/postgres/rootfs/usr/local/sbin/gm-entrypoint`, from 0.6.0,
  major 17 or later): no `player` account, no SSH, no sudo; the
  provider's `postgresql.conf` with `allow_alter_system = off` and
  `include_if_exists = '/etc/fogbank/params.conf'`.
- **The master user** `admin` is `LOGIN NOSUPERUSER CREATEROLE
  CREATEDB NOREPLICATION`, a member of `fogbank_admin`, which holds,
  with admin option, `pg_monitor`, `pg_signal_backend`,
  `pg_checkpoint`, `pg_maintain`, `pg_read_all_settings`,
  `pg_read_all_stats`, `pg_stat_scan_tables`,
  **`pg_create_subscription`** and `pg_use_reserved_connections`, plus
  `GRANT SET ON PARAMETER` on ten settings.
- **Restrictions are role attributes and read-only files only.** No
  hook or SQL wrapper. The provider enforces the parameter set
  (`tools/gm/managed.py` `check_setting`, `model.py`
  `MODIFIABLE_SETTINGS`, `NEVER_MODIFIABLE`, `PRELOAD_LIBRARIES`,
  `EXTENSION_ALLOWLIST`: `pg_stat_statements`, `pgaudit`,
  `pg_buffercache`, `pgstattuple`, `pg_prewarm`).
- **Consequences for a move:**
  - `wal_level`, `max_replication_slots` and `max_wal_senders` are not
    modifiable. `wal_level` stays `replica`. **A managed server cannot
    be a logical publisher today**, and `admin` cannot create a slot or
    hold `REPLICATION`.
  - **It can be a subscriber**: `CREATE SUBSCRIPTION` with a password,
    to a self-managed publisher.
  - **A dump from it carries no password hashes**: `admin` cannot read
    `pg_authid` (PostgreSQL's rule; not run here).
- **No endpoint.** Clients reach a server by its node name, the swarm
  service name on the overlay network. Aliases exist only for `api`
  nodes (`localimpl.py` `node_aliases`). No pooler stands in front of a
  managed server.

### 3.2 The provider

- `tools/gm/provider.py`: a 5-second loop claiming requests from the
  bastion spool and the GM's; one change at a time per server.
- **Actions**: resize, reboot, set-param, enable-extension,
  download-log, and the GM-only `params`. The players use the console
  (`/console/`) or the `fogbank` CLI.
- **No server is created, deleted, stopped or snapshotted.** v1.1's
  master spec put it out of scope: "creating, deleting, stopping,
  starting or snapshotting servers, and so moving between providers
  and spawning a server for a report" (2, Out of scope).
- **Servers are already deployed at zero replicas and started by the
  provider** (`start_servers`), because a stack file cannot set swap
  (v1.1 master spec 6.9, D718). A server held at zero replicas until a
  player asks for it is therefore close to what exists.
- **Billing** (`tools/gm/fogbank.py` `bill`): compute and storage only,
  the managed kind at ×1.75, all × `price_scale`. The server set is
  fixed by the scenario and billed from the period's start. **No
  egress, no creation or deletion date**: a pre-provisioned target is
  billed all period, and a decommissioned source keeps billing.

### 3.3 v1.2's machinery

- **The `change` resolution** (`model.py` `CHANGE_KINDS`:
  `pg-major-upgrade`, `schema-mapping`, `replication-setup`). `from`
  and `to` are `{node, engine}`; nothing refuses a managed node as
  either. `tools/gm/changes.py` runs the `end_state` scripts as root on
  `to.node` through exec, which works on a managed node too.
- **The downtime measure** (`tools/gm/downtime.py`) reads only the
  producers' and consumers' scheduler logs and the panel's press log.
  It is tied to the application nodes, not to a database node, so it
  **follows a client repointed from one host to another unchanged**.
  The window (D839) is the same.
- **The `cutover` template** and `repoint-apps`
  (`tools/gm/panelspec.py`, `panel.py`; the scheduler's
  `runner.py` `repoint`) change **the host only**: port, database,
  role and password are kept. So the target must hold the
  application's role **with the same password**.
- **The nearest worked example** is `scenarios/brackwater-cycles-upgrade/`:
  a self-hosted 13 to self-hosted 19 move by logical replication
  (`wal_level = logical`, globals by `pg_dumpall --globals-only`,
  publication, subscription), switched by `cutover`.
- **v1.2's trap catalogue 1** already has the logical-replication rows
  a move meets: sequences behind, a table without a replica identity,
  large objects, DDL during the sync, the monitoring left behind, the
  register and overview. They carry over as written.

### 3.4 What the players never see

The application roles' passwords are not on the bastion home's Access
section (planes-and-access.md, "Credentials and the way in"): the
players read them, when they need them, from `pg_authid` as `dba` on a
self-managed node. On a managed source they cannot.

## 4. What a move can reuse, as it stands

| Machinery | From | Used for a move as |
|---|---|---|
| `change` resolution, `changes:` answer-key entry, `methods_accepted`, `constraints`, `deliverables` | v1.2 7.1 | a new kind, `provider-move` (proposed); everything else as is |
| Change checks (row counts and checksums at the freeze, sequences ahead, apps reach the target, old node takes no writes) | v1.2 7.2 | as is, run on the managed target through exec |
| Downtime measure, per-second errors, planned against measured outage, the window | v1.2 7.4, D778, D839 | as is |
| `cutover` template, `repoint-apps`, `maintenance-on/off`, freeze and held jobs | v1.2 6.4, 6.5 | as is, the target a managed node or the reverse |
| Plan-only missions (`propose` on the change) | v1.2 7.1 | a readiness assessment with no execution |
| Scheduled handouts | v1.2 7.5 | a provider notice, a revised cut-off date, an egress quote arriving |
| Logical-replication and coordination traps | v1.2 trap-catalogues 1, 3 | as written |
| The provider's request machinery, events, console, CLI | v1.1 6.2, 8.5 | new actions where needed (5) |
| Cost faults, `cost-idle-server` | v1.1 | the source left running after the move: report it for retirement |
| Data register `outside_eu`, network overview faults | v0.5, v0.6 | the target's location changes the register and the overview |
| Engine pins | v1.2 5 | managed mode needs 17 or later: a 13 source cannot be a managed target without an upgrade in the same move |

## 5. What a move needs that does not exist

In rough order of size, largest first. Each is a decision for the
owner before it is a build item.

1. **Server lifecycle** (create, delete, stop, start, snapshot).
   Needed only if the players provision the target or retire the
   source themselves, or for a managed-to-managed move by snapshot. It
   touches `provider.py`, the CLI and console, `fit` at run time, the
   bill (creation and deletion dates), restart and snapshot semantics
   (a created server at a restart), teardown, and every generated
   handout that assumes the scenario's topology. A cheaper form: a
   **held server**, declared in the scenario, deployed at zero
   replicas, unbilled, started when the players order it (PM-Q3).
2. **Credentials across a move.** `repoint-apps` keeps the
   application's role and password, and a managed source does not give
   up its hashes. Needed for any move out of managed: a panel action
   setting the application's new password (the application team takes
   a new secret, as it does in real life), or the applications'
   credentials handed to the players (PM-Q6).
3. **Logical replication out of a managed server.** A provider switch
   like RDS's `rds.logical_replication`: `wal_level = logical` (static,
   a reboot), `max_replication_slots`, `max_wal_senders` on the
   modifiable list, and a way for `admin` to publish and replicate. The
   `REPLICATION` attribute is not grantable through membership, so the
   provider has to set it on a role itself (an action, "allow
   replication for `<role>`") (proposed). A logical walsender connects
   as a database connection and matches `pg_hba.conf`'s database lines,
   not the `replication` keyword, so the provider's `pg_hba.conf` can
   keep physical replication out (pg_basebackup) while letting logical
   in: to verify in a prototype (PM-Q5). Without it, out of managed is
   dump and restore only, which is itself real.
4. **A change kind and its checks.** `provider-move` in
   `CHANGE_KINDS`, and new checks: the roles exist and the
   applications log in; object ownership as agreed; the tuned settings
   carried (into the parameter set, or out of it into
   `postgresql.conf`); extensions present; jobs (`pg_cron`) carried; on
   a move out, backups and monitoring set up, since the provider did
   them before.
5. **Egress in the bill.** A data-transfer-out line on the price list
   and the budget page (PM-Q7). Real data here is under a gigabyte, so
   a metered figure is cents; a planning figure from the story's sizes
   is the honest form.
6. **An endpoint** to repoint (a DNS-like alias with a TTL). Not needed:
   `repoint-apps` and the players' pooler cover both cutover styles
   v1.2 built. A DNS cutover's trap (a client caching the old address)
   is real but not cheap (PM-Q9).
7. **A second provider or account**, for a managed-to-managed move
   between clouds. `provider:` is single-valued (one account, one
   budget). Largest of all if done fully (framing D).

## 6. Traps a move adds (catalogue sketch, proposed)

These are catalogue rows in the v1.2 sense: the GM picks a scenario's
traps; each becomes a fault definition when a scenario first needs it.

### 6.1 Into managed

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **A superuser-only role attribute** | a role with `SUPERUSER`, `REPLICATION` or `BYPASSRLS` on the source | the globals script fails on those lines at the target | recreate without them; report what the application loses |
| **Objects owned by `postgres`** | application tables or functions owned by the superuser on the source | a restore with owners fails or leaves them to `admin` | `--no-owner` and reassign, agreed with the customer |
| **An extension the provider does not offer** | an extension outside the allowlist (`file_fdw`, `postgres_fdw`, an untrusted language) used by a job or a view | `CREATE EXTENSION` refused at the restore | replace it, drop it with the customer's agreement, or request it and report |
| **A preload library** | `pg_stat_statements` or `pgaudit` preloaded on the source | the extension exists on the target but errors until the parameter set preloads it and the server reboots | edit the parameter set, reboot inside the window |
| **Tuning left behind** | the source's tuned `work_mem`, `shared_buffers`, autovacuum settings | slow queries after the cutover, at the target's defaults | carry them into the parameter set; report what is not modifiable |
| **A setting the provider does not allow** | the source relies on `archive_command`, `log_directory` or a custom `shared_preload_libraries` entry | the parameter set refuses it | report: backups become the provider's; plan the replacement |
| **A job that needs the server** | a cron job on the database node running `COPY ... TO PROGRAM` or a shell script | the job has nowhere to run on a managed server | move it to a scheduler node or `pg_cron` with plain SQL; report |
| **An event trigger** | a DDL-audit event trigger on the source | refused on the target (needs a superuser) | report; replace with `pgaudit` |
| **Time zone and locale defaults** | the source's `timezone` is the customer's, the provider's default is UTC | naive timestamps written by the application shift | carry `timezone` in the parameter set or per database |
| **The subscription's password** | a `CREATE SUBSCRIPTION` without a password in the connection string | refused: a non-superuser must give one | a password, and a dedicated replication role on the source |

### 6.2 Out of managed

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **No password hashes** | always, on a managed source | `pg_dumpall --globals-only` fails on `pg_authid`; with `--no-role-passwords` the roles come without passwords; the applications fail at Start | set new passwords and have the application team take them (the panel), before the stop |
| **No logical replication by default** | the provider's switch off | `CREATE PUBLICATION` works, the subscriber cannot connect for replication | turn the switch on (a reboot, inside a window), or dump and restore |
| **The slot left behind** | after a logical move, the subscription dropped on the target only | the managed source's disk fills with retained WAL, and its bill with it | drop the slot on the source; report |
| **The provider's backups and monitoring stop at the door** | the source had the provider's backups | the self-managed target has no backups and no alerts | set them up; a `keep` constraint |
| **Egress** | the move's transfer priced on the price list | a bill line the customer did not budget | estimate it in the plan; ask for the exit waiver where the provider offers one (PM-Q7) |
| **The source still billed** | the managed source left running after Close | `cost-idle-server` on the budget page | report it for retirement, with the saving |

### 6.3 Either way

v1.2 trap catalogue 1's logical rows (sequences, replica identity, large
objects, DDL during the sync), its monitoring and register-and-overview
rows, and catalogue 3's coordination rows apply as written. One more:
**the location** (proposed): the target's zone outside the locations the
data register allows (`outside_eu`), a governance finding rather than a
technical one (versions-migrations research M§10).

## 7. Overlaps with the roadmap

- **v1.4 (PL/pgSQL)**, master spec on `v1.4-spec`, awaiting approval,
  amends the managed mode: `track_functions` modifiable, plpgsql_check
  on the extension allowlist and the preload list (its section 9). It
  says v1.3 is unrelated. **Overlap**: both versions change the managed
  mode's lists and so the `postgres` brick's version; whichever builds
  second rebases on the other. A move into managed of a database
  carrying server-side code meets event triggers and untrusted
  languages, which v1.4 keeps out; v1.3 must not pre-empt v1.4's
  catalogue, only list "an event trigger" as a move trap.
- **v1.5 (pipelines)**, on `v1.5-spec`: Debezium reads PostgreSQL
  through a logical slot, and TimescaleDB is kept off the managed
  allowlist. **Overlap**: if v1.3 opens logical replication on a
  managed server (5.3), it also makes a managed server a possible CDC
  source; v1.5's slot-retention trap and v1.3's "slot left behind" are
  one PostgreSQL behaviour and should share a fault definition. v1.3
  must not add TimescaleDB to the allowlist; "an extension the provider
  does not offer" may later name it.
- **v1.6 (MySQL, ClickHouse)**: cross-engine migration stays there
  (D672). v1.3 is PostgreSQL to PostgreSQL only.
- **v1.2's leftovers** that meet v1.3: a report on a spawned instance
  (D665, waits for server creation), a managed major upgrade as a
  provider action (v1.2 README item 7). Both depend on server lifecycle,
  so they follow whichever version brings it.
