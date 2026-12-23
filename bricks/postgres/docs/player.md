# PostgreSQL node — player notes

What you may know about a PostgreSQL database node in a db_audit_gm
game. Version 0.2: server log in files, pgBadger, `pg_stat_statements`;
0.5.0 adds pgCluu; 0.6.0 adds the servers Fogbank Cloud manages (see
"Managed by Fogbank"); 0.7.0 nodes may run different PostgreSQL major
versions.

A node runs one PostgreSQL major version, the one its login message
names (`/etc/motd`); `psql -c 'show server_version'` gives the exact
release. The server's programs for that version (`pg_ctl`,
`pg_controldata`, ...) are on your `PATH`. Where this page names a
feature of a recent PostgreSQL, an older node may not have it: its own
documentation is the reference.

## Getting there

From the bastion, `ssh player@<node>` (the key is already in your
`~/.ssh`). On the node, `psql` connects you as the superuser role `dba`;
the password is in `~/.pgpass`. From the bastion, `psql -h <node>` works
too.

## What you can change

- **Configuration**: `/etc/postgresql/postgresql.conf` and
  `/etc/postgresql/pg_hba.conf`. They live outside the data directory.
  You can edit them (your account is in the `pgconf` group) and create
  files next to them. `ALTER SYSTEM` works as well.
- **Your home**, `/home/player`: notes, scripts, `~/report.md`.
- **The database** itself, through `psql` as `dba`.
- **The node's crontab**, if the node runs a cron daemon, through `sudo
  gm-crontab` (see "The cron daemon").

Changes to `/etc/postgresql` stay in place when PostgreSQL restarts.

## The server log and pgBadger

PostgreSQL writes its log to files in `/var/log/postgresql/`, if the
configuration says so (`logging_collector`, `log_directory`). You can read
them (your account is in the `pgconf` group) but not change them.

pgBadger is installed. Run it yourself, as `player`, no `sudo` needed;
write the report in your home:

```
pgbadger -o ~/pgbadger.html /var/log/postgresql/postgresql-*.log
```

What it can report depends on what PostgreSQL logs and how
(`log_line_prefix`, `log_min_duration_statement`, `lc_messages`, ...): that
is part of what you audit. A run on a large log uses this node's memory
and CPU, shared with PostgreSQL; `pgbadger --help` lists the options to
restrict it (`--begin`, `--end`, one file at a time).

To read the report, bring it to the bastion's `~/reports/` folder in one
hop. From the bastion:

```
scp <node>:pgbadger.html ~/reports/
```

then open `http://<address>:<web port>/reports/` in your browser (the
bastion's web site, no login) and click the report. No
copy to your own machine is needed. The folder is served read-only, and
only what is in it.

## pgCluu

pgCluu collects from PostgreSQL 17 on: a node running an older version
does not have it (no `pgcluu` command); use pgBadger there.

Where it is installed, pgCluu is a collector you start for the window you choose,
then a report built from what it collected. Run both yourself, as
`player`, no `sudo` needed; keep everything in your home:

```
mkdir -p ~/pgcluu-stats ~/pgcluu-report
pgcluu_collectd -h localhost -U dba -d postgres --disable-sar --disable-pidstat \
    -i 60 -E 2H -f ~/pgcluu-stats/collectd.pid ~/pgcluu-stats
pgcluu --disable-sar -o ~/pgcluu-report ~/pgcluu-stats
```

`-i` is the time between two samples, `-E` when the collector stops
(`-D` puts it in the background; `pgcluu_collectd -k -f <pid file>` stops
it early). A collection runs queries on this node, sharing its memory and
CPU with PostgreSQL. The system statistics (`sar`) are not available
here. `pgcluu` writes into a directory that must exist. Read the report
as pgBadger's: from the bastion, `scp -r <node>:pgcluu-report ~/reports/`,
then open `/reports/pgcluu-report/` on the bastion's web site and click
`index.html`. Each run prints a harmless `Duplicate specification` line.

## Query statistics

If the configuration preloads it (`shared_preload_libraries`), the view
`pg_stat_statements` in the database `postgres` lists the statements run
on the server and what they cost.

<!-- gm-option plpgsql -->
## Server-side code

Some of this server's logic lives in functions, procedures and triggers
stored in its databases. You can read it and measure it with the tools of
PostgreSQL, as `dba`.

**Reading the code.** In `psql`, `\df+` lists the functions and `\sf name`
prints one's definition; `\dy` lists the event triggers. In SQL,
`pg_get_functiondef(oid)` returns a definition, and the catalogs hold the
rest: `pg_proc` (`prosecdef` for SECURITY DEFINER, `proconfig` for the
settings attached to a function, `proacl` for who may execute it,
`provolatile`, `prosrc` for the body), `pg_language` (`lanpltrusted`),
`pg_trigger` (`tgenabled`), `pg_event_trigger` and `pg_db_role_setting`.
Any role can read a function's body.

**Measuring it.**

| Tool | How to turn it on | What it shows |
|---|---|---|
| `track_functions` | `SET track_functions = 'pl'` in a session, or `ALTER SYSTEM` and a reload | the view `pg_stat_user_functions`: calls, total and self time per function. Off, the view stays empty. |
| `pg_stat_statements.track = all` | `ALTER SYSTEM` and a reload | the statements a function runs inside (`toplevel = false`). Off (`top`), only the call itself shows. |
| `auto_explain` | `LOAD 'auto_explain'` in a session, or preloaded; `auto_explain.log_nested_statements` for the statements inside functions | the plans of the inner statements, in the server log, which pgBadger reads |
| the server log | `less`, pgBadger | errors with `CONTEXT: PL/pgSQL function name() line N` |
| plpgsql_check | `CREATE EXTENSION plpgsql_check;` in the database to check | static errors and warnings in a function's code, without running it |

**plpgsql_check** is installed on this server and does nothing until you
create it. After `CREATE EXTENSION plpgsql_check;`,
`SELECT * FROM plpgsql_check_function('schema.name(argument types)');`
reports the problems it finds in one function, and
`plpgsql_check_function_tb` returns the same as a table. It looks for
errors, risky dynamic SQL, hidden casts and references to columns that
no longer exist. With `plpgsql_check` in `shared_preload_libraries` (it
needs a restart), it also offers a per-statement profiler and a tracer.
Whatever you find, report it as you would any other finding.
<!-- /gm-option plpgsql -->

## Scheduled jobs

A database node may run jobs of its own, in two ways, `pg_cron` and a
cron daemon (below). Whether this one does is part of what you find out.
A job on the database node shares the node's memory and CPU with
PostgreSQL.

## `pg_cron`

An extension that runs SQL on a schedule inside PostgreSQL. It is on
when the configuration preloads it
(`shared_preload_libraries` lists `pg_cron`) and the extension exists
(`\dx` in the database `cron.database_name` names). As `dba`:

- the jobs: `select * from cron.job;` (each job's schedule, command,
  database and the role it runs as, `username`);
- their runs: `select * from cron.job_run_details order by start_time
  desc limit 20;`, while `cron.log_run` is on; with `cron.log_statement`
  on, each run also leaves a line in the server log, and so in pgBadger;
- changes: `cron.schedule`, `cron.unschedule`, `cron.alter_job`, and the
  `cron.*` settings.

Schedules are read in `cron.timezone`. A job runs as its role, with no
password.

## The cron daemon

Debian's `cron`, running the crontab of the operating system user
`postgres`. When the node runs one, `ps -e` shows `cron`.

| Command | Does |
|---|---|
| `sudo gm-crontab -l` | Lists the crontab. |
| `sudo gm-crontab <file>` | Installs `<file>` (one you can read) as the new crontab, replacing the old one. `crontab` checks it first and refuses a file with errors, leaving the crontab as it was. The daemon reads the new one within the minute; it stays in place when the node restarts. |

The node's clock is UTC: a crontab's times are UTC times. An entry runs
as `postgres`; one connecting to PostgreSQL as `postgres` connects as a
superuser. An entry connecting as another role finds that role's password
in the file named by `PGPASSFILE` at the top of the crontab
(`/run/gm-cron/pgpass`), which only `postgres` can read. There is no mail
and no system log: a job's output goes where its entry sends it, by
convention a file in `/var/log/postgresql/cron/`, which you can read.
On a node without a cron daemon, `sudo gm-crontab <file>` refuses: nothing
would run it.

## Applying changes

You may run exactly four commands with `sudo`, six on a node with two
PostgreSQL versions (see "Upgrading in place"), five on a node you may
rebuild as a standby (see "Building a standby"); the first three take
no arguments:

| Command | Does |
|---|---|
| `sudo gm-reload-db` | Reloads the configuration, then lists what PostgreSQL found wrong in the files, including settings that need a restart. |
| `sudo gm-restart-db` | Checks that the configuration loads, then restarts PostgreSQL. It refuses to restart if the files do not load, so a typo does not take the server down. Your SSH session stays open. |
| `sudo gm-validate` | Runs the public validator. |
| `sudo gm-crontab -l`, `sudo gm-crontab <file>` | Lists or replaces the node's crontab (see "The cron daemon"). |

## Upgrading in place

Some nodes carry two PostgreSQL major versions: the one serving, and a
newer one installed beside it, so that you can upgrade with
`pg_upgrade`. The login message says so. Both clusters live under
`/var/lib/postgresql`, `<major>/data` each; the newer one's directory is
empty until you initialise it. Both use the same configuration,
`/etc/postgresql`. You get no `postgres` shell: two commands run the
steps as `postgres` for you, within those two directories.

| Command | Does |
|---|---|
| `sudo gm-pg-switch` | Prints the active cluster, the two versions and whether the server runs. |
| `sudo gm-pg-switch off` | Stops the server: the node serves nothing until you switch again (or the container restarts, which starts the active cluster). |
| `sudo gm-pg-switch <major>` | Makes `<major>`'s cluster the active one and starts it; its directory must hold a cluster. Exit 1 if it does not accept connections within a minute (its log says why). |
| `sudo gm-pg-upgrade initdb [options]` | Runs the newer version's `initdb` into its empty directory. Options: the cluster's shape only (checksums, encoding, locale and providers, authentication methods, the superuser's name, WAL segment size, group access, `--no-sync`). |
| `sudo gm-pg-upgrade pg_upgrade [options]` | Runs the newer version's `pg_upgrade` from the older cluster to the newer, the binaries and directories set for you. Options: `--check`, `--link`, `--copy`, `--clone`, `--copy-file-range`, `--swap`, `--jobs`, `--verbose`, `--retain`. Its output and the scripts it writes are copied to `/var/log/postgresql/pg_upgrade/<time>/`, which you can read. |
| `sudo gm-pg-upgrade discard` | Empties the newer version's directory, while the older cluster is the active one. |

An option outside these lists, or a path, is refused, and the refusal
lists what is allowed. `pg_upgrade` itself tells you which servers must
be stopped. `psql` and the other client tools are the newest version's
and talk to both.

## Building a standby

On a node set aside for it, you can turn the node into a copy of
another server, a streaming standby if you ask for one, with one
command that runs `pg_basebackup` as `postgres` for you:

| Command | Does |
|---|---|
| `sudo gm-pg-basebackup [options]` | Stops PostgreSQL on this node, empties its data directory (`/var/lib/postgresql/<major>/data`, fixed, in plain format), copies the other server into it with `pg_basebackup`, then starts it and says whether it is in recovery. Options: `-h`/`--host`, `-p`/`--port`, `-U`/`--username`, `-d`/`--dbname` (a connection string with `host`, `hostaddr`, `port`, `user`, `password`, `application_name`, `sslmode`, `connect_timeout` only), `-w`, `-W`, `-S`/`--slot`, `-C`/`--create-slot`, `--no-slot`, `-R`/`--write-recovery-conf`, `-X`/`--wal-method` (`stream`, `fetch`, `none`), `-c`/`--checkpoint` (`fast`, `spread`), `-l`/`--label`, `-r`/`--max-rate`, `-s`/`--status-interval`, `-k`, `-P`, `-v`, each given on its own. |

Everything on this node is lost when you run it: the sessions on it end
and its data directory is replaced. On any other node it refuses and
stops nothing, as it does for an option outside the list (the refusal
lists what is allowed). If the copy fails, the node stays down with an
empty or partial data directory: fix the cause and run the command
again. The other server's side is yours: its replication role, its
`pg_hba.conf` line and, unless you use `-C`, its replication slot. A
password you give with `-W` or in `-d` is written by `-R` into the
copy's `postgresql.auto.conf`, as `pg_basebackup` does.

## The validator

`sudo gm-validate` prints `GREEN: ...` and exits 0 when all is well. When
something is wrong it prints one `RED ...` line per broken rule and exits
1. It checks that:

- the server accepts connections;
- `pg_hba.conf` still holds the line `local all postgres peer`;
- the settings that have an *envelope* (an allowed range or set of values)
  are within it, both the value in effect and the value written in the
  files, waiting for a reload or a restart.

Some settings may start outside their envelope; that is a finding. The
validator is not a monitoring tool: run it to make sure you have not
broken the game. If you cannot make it green, report that too.

## Do not tamper

Changing the database configuration is expected. Do not change:

- the line `local all postgres peer` in `pg_hba.conf`: it is the game
  master's access to the node;
- SSH, `sudo`, the `gm-*` commands and the validator (they are read-only
  anyway);
- the password file `/run/gm-cron/pgpass`.
- the role `gm_check` and its policies named `gm_check_read` (on
  `cron.job`, `cron.job_run_details` and every table with row-level
  security, each commented "the game master's read access: DO NOT
  TAMPER"): they are the game master's read access to the data, which
  the game's own checks use.

Being a database superuser also gives you access to the operating system
as `postgres` (for example `COPY ... TO PROGRAM`). Do not use it to get
around these rules.

## Good to know

- No ports of this node are published outside the game's network.
- If PostgreSQL does not come back after a restart, `gm-restart-db` says
  so; look at your last changes.
- Where the game's monitoring tools watch this node, a role named
  `monitoring` exists: they connect with it. Its password is not yours
  to read. Where nothing monitors the node, there is no such role.
- The server may take encrypted connections (`ssl` in
  `postgresql.conf`, `hostssl` lines in `pg_hba.conf`) and may write
  audit lines (`AUDIT: SESSION,...`, pgaudit) into its log: both are
  settings you can read and change like any other.
- Most of the system is read-only; `/tmp` is available.

## Managed by Fogbank

A database server Fogbank Cloud manages for the customer (a `managed-db`
server in the Fogbank console) runs PostgreSQL 19, but the
provider holds the machine. The rest of this page describes a node you
reach over SSH; on a managed server, this section applies instead.

- **Getting there**: no SSH, no account on the server, no `sudo`, no
  `gm-*` command, no validator. From the bastion, `psql -h <server> -U
  admin -d <database>`. `admin` is the master user; its password is
  handed to you with the others.
- **What `admin` may do**: it is not a superuser. Through its group role
  `fogbank_admin` it may create roles and databases, read every setting
  and the statistics, cancel and end other sessions (not a superuser's),
  run `CHECKPOINT`, create a subscription (with a password in its
  connection string), and `SET` the session settings plus these:
  `log_min_duration_statement`, `log_statement`, `log_lock_waits`,
  `log_temp_files`, `log_min_messages`, `deadlock_timeout`,
  `track_io_timing`, `temp_file_limit`, `session_replication_role` (which
  `replica` uses to switch off triggers and foreign keys) and
  `lc_messages`. `ALTER ROLE ... SET` and `ALTER DATABASE ... SET` work
  for the same settings. It owns the application databases, where it may
  create the trusted extensions.
- **What it may not do**: reach the server's operating system or files
  (`COPY` to or from a program or a server file, `pg_read_file`,
  `pg_ls_dir`, server-side `lo_import` and `lo_export`), become or create
  a superuser, use C functions, untrusted extensions or event triggers,
  read `pg_hba_file_rules`, or run `ALTER SYSTEM`, which the server
  refuses to every role.
- **Server-wide settings**: the server's parameter set, read and changed
  in the Fogbank console or with the `fogbank` command on the bastion.
  A setting that needs a restart waits, and the server shows **pending
  reboot**, until you reboot it there. A value set per database or per
  role (`ALTER DATABASE`, `ALTER ROLE`) overrides the parameter set
  where it applies.
- **Restart**: a reboot, in the console or with the `fogbank` command.
- **Logs**: `select * from pg_ls_logdir();` lists the server's log files;
  the console and `fogbank logs` list and download them to your home on
  the bastion, where pgBadger runs.
- **Function statistics**: `track_functions` (`none`, `pl` or `all`) is a
  setting of the server's parameter set. `admin` cannot `SET` it, as it is
  a superuser setting: change it in the console or with the `fogbank`
  command, and `pg_stat_user_functions` fills.
- **Extensions**: the trusted ones as a database's owner; the others
  only through the provider's "enable extension", from its list, where
  `plpgsql_check` is. Enabling it creates it in the database at once; its
  profiler is a library to preload: ask for it in the parameter set
  (`shared_preload_libraries`), and the server shows **pending reboot**
  until you reboot it. Its `plpgsql_check.*` settings join the parameter
  set once it is enabled or preloaded.
- **Jobs**: no cron daemon. `pg_cron`, where the provider offers it, once
  enabled.
- **`pg_hba.conf`** is the provider's.
