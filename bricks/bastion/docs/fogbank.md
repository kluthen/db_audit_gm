# Fogbank Cloud — the console and the `fogbank` command

The customer runs some of its servers at Fogbank Cloud, a hosting
provider. Fogbank shows the customer's account in two ways, both on the
bastion: the **Fogbank console**, a web site, and the **`fogbank`
command**. They show the same figures. This page is on the bastion's
web site only in a game where the customer has servers at Fogbank.

## Words

- A **server** is a machine Fogbank runs for the customer. It is one of
  two **kinds**:
  - **`vm`**: a server you reach as any other node, `ssh <server>`, and
    work on as usual;
  - **`managed-db`**: a PostgreSQL database Fogbank manages. You have no
    SSH on it and no account on its machine: you connect with `psql` as
    the **master user**, `admin` (see "Managed databases" below).
- A server's **type** sets its CPU and memory, written
  `<family>.<size>`: `std.m`, `mem.l`. Family **Standard** (`std`) has
  1 GiB of memory per CPU, family **Memory** (`mem`) 2 GiB; each size
  (`s`, `m`, `l`, `xl`, `2xl`) doubles the one below. The console words
  a type in full: "Memory, size L: 1 vCPU, 2 GiB".
  - On a `vm` server, the limits the type sets are the cgroup's:
    `/sys/fs/cgroup/memory.max` and `cpu.max` show them, while
    `/proc/meminfo` and `nproc` still show the whole host.
- A server's **storage** is separate from its type: a size allocated
  (`200G`) of a class (`standard`).
- A server's **zone** is where it runs.
- A server's **status** is `available`, `modifying` (a change under
  way), `rebooting`, `pending reboot` (a setting waits for a reboot) or
  `failed`.
- On a `managed-db` server, the **parameter set** holds the server-wide
  settings, Fogbank's equivalent of `postgresql.conf`. A value may be a
  formula of the type, such as `{memory}/4`: the console shows it and its
  value for the current type. A **static** setting changes only at a
  reboot; until then it is **pending** and the server shows
  `pending reboot`.
- Everything has a **price**, a month's: a type's compute (a `managed-db`
  server costs more than a `vm` of the same type) and the storage
  allocated, per GiB.

Times are in **game time**, the customer's own clock, as on the
customer's systems.

## The console

Open `http://<address>:<web port>/console/`, linked from the home page's
**Sites** as "Fogbank console". It asks for no login. Its pages:

| Page | What it shows |
|---|---|
| **Servers**, `/console/` | each server: its kind, type, zone, storage, status and monthly price |
| **A server**, `/console/servers/<server>` | the above; its CPU and memory use against its type, game hour by game hour; its out-of-memory kills and throttled CPU time; its storage used against allocated; its events; on a `managed-db` server, its parameter set, extensions, log files and **Replication** (see "Replication" below) |
| **Types and prices**, `/console/types` | every type, its CPU, memory and monthly price as a `vm` and as a `managed-db` server; storage's price; data transfer out's price |
| **Events**, `/console/events` | every request, its outcome, and each change of a server's status, newest first |
| **Budget**, `/console/budget` | the account's spending (see "The budget" below) |

The pages follow the account within a minute.

A server's page also has its **Requests** (see "Asking Fogbank for a
change" below), when the customer's contract lets you change that
server.

## The `fogbank` command

On the bastion, as you:

| Command | What it prints |
|---|---|
| `fogbank servers` | the Servers page, as a table |
| `fogbank show <server>` | a server's page, its Replication block included |
| `fogbank types` | the types and their prices, storage's and data transfer out's |
| `fogbank events [<server>]` | the events, newest first; a server's only, when you name one |
| `fogbank budget` | the budget page, as text |
| `fogbank params <server>` | a `managed-db` server's parameter set, and the settings pending a reboot |
| `fogbank logs <server>` | a `managed-db` server's log files |

`fogbank help` lists them. A server's name is as on the Servers page.

## Asking Fogbank for a change

You ask Fogbank for a change with a **request**, from a server's page in
the console or with `fogbank`. Fogbank applies each request in turn,
one change at a time per server, and answers it with an **outcome**:
`done`, `refused` (with the reason) or `failed`. Every request and its
outcome show under **Events**. Requests open at the hand-over.

| Command | The request |
|---|---|
| `fogbank resize <server> <type>` | change the server's type (a type of **Types and prices**) |
| `fogbank reboot <server>` | reboot the server |
| `fogbank set-param <server> <setting> <value>` | on a `managed-db` server, set a setting of its parameter set, and apply it: a static setting waits for a reboot |
| `fogbank enable-extension <server> <extension> [<database>]` | on a `managed-db` server, enable an extension, in a database you name or the server's default one |
| `fogbank logs <server> --download <file>` | on a `managed-db` server, copy one of its log files (as `fogbank logs <server>` lists them) into `~/fogbank-logs/<server>/` on the bastion |
| `fogbank replication-role <server> <database> <destination>` | on a `managed-db` server, create the replication role of one database, for one destination node (see "Replication" below) |
| `fogbank drop-replication-role <server> <database>` | on a `managed-db` server, drop that database's replication role |
| `fogbank drop-slot <server> <slot>` | on a `managed-db` server, drop a replication slot that is not active |

- `fogbank` prints `submitted: request <id>` at once, then waits up to a
  minute for the outcome and prints it, such as `done: resized from
  mem.l to mem.m`. It exits 0 when the request is done, and 1 when it is
  refused or failed, or when no outcome came within the minute: the
  request is still on its way, and `fogbank events <server>` shows its
  outcome when it comes.
- A request that is not well formed (a name that does not exist as
  written, a value with a line break, a missing argument) is refused
  before it is sent: `fogbank` prints why and exits 2.
- In the console, a server's **Requests** section has a form for each:
  resize, reboot and, on a `managed-db` server, set a parameter, enable an
  extension, download a log file, create and drop a replication role, and
  drop a slot. A form leads to the request's page,
  which shows "submitted" until the outcome replaces it.
- Names are written in lowercase letters, digits, `.`, `_` and `-`; a
  value has at most 256 characters.
- When Fogbank is busy, it may refuse a request and ask you to wait:
  submit it again once some are done.

## The budget

The figures side by side, for the billing period (a calendar month of
game time, unless the account's period starts on another day):

- **Monthly budget**: what the customer means to spend a month.
- **Spend to date**: what the servers have cost since the period's
  start. Each server costs, hour by hour, its type's price at that hour
  plus its storage's.
- **Forecast**: the spend to date, plus the current hourly rate to the
  period's end.
- **Status**: `on track`, `at risk` (the forecast within 10% of the
  budget) or `over`.
- **Spend by day**: a bar per game day. A change of type shows as a step.
- **By server**: each server's hours, spend and forecast, its CPU and
  memory as a share of its type (average and peak), and its storage used
  against allocated. Sort by any column by selecting its heading.
- **By dimension**: compute and storage, and **data transfer out**: its
  price per GiB, and "none recorded this period" (see "Leaving
  Fogbank").
- **Changes this period**: each change that moved the bill, with its
  effect on a month's price.

## Managed databases

- Connect from the bastion with `psql -h <server> -U admin -d
  <database>`. `admin`, the master user, is not a superuser. Its password
  is on the home page's **Access** section, and in `~/.pgpass`, so
  `psql` reads it by itself.
- Its log files are listed in the console and by `fogbank logs
  <server>`; `select * from pg_ls_logdir();`, as `admin`, lists them too.
- **pgBadger** is installed on the bastion: run it on a PostgreSQL log
  file you have there, its report into `~/reports/`, to read in your
  browser at `/reports/`:

  ```
  pgbadger -o ~/reports/<server>.html <log file>
  ```

## Replication

A `managed-db` server can send its data elsewhere by **logical
replication**: a publication on the server, a subscription on the
destination. Fogbank keeps the parts that need more than `admin` may do,
and does them on request.

**The switch.** The parameter set's setting
`fogbank.logical_replication`, `on` or `off` (`off` unless set), turns
logical replication on: `fogbank set-param <server>
fogbank.logical_replication on`. It is static: the server is `pending
reboot` until you reboot it. While it is on, Fogbank sets the server's
replication settings itself, and bounds its slots:

- `max_slot_wal_keep_size`, by default a quarter of the storage
  allocated: a slot that holds back more WAL than that is invalidated
  (its status `lost`), and its subscription cannot go on from it;
  unlimited (`-1`) is refused;
- `idle_replication_slot_timeout`, on PostgreSQL 18 and later, by
  default one day: a slot unused that long is invalidated.

You may set either in the parameter set, within Fogbank's bounds. While
the switch is on, `log_min_messages` stays at `log` or below, and only
in the parameter set: Fogbank keeps every replication command in the
server's log. Turning the switch off is refused while a logical slot or
a replication role exists: drop them first.

**The replication role.** `admin` may not replicate. Fogbank creates, on
request, one role per database that may, for one destination node only:

```
fogbank replication-role <server> <database> <destination>
```

- The role is `fogbank_repl_<database>`. It connects to `<database>`
  alone, from `<destination>` alone, and for logical replication only:
  no `pg_basebackup`, no physical replication.
- Its credentials land in your home on the bastion,
  `~/fogbank/<server>/replication-<database>`, mode `600`: libpq's
  settings, one per line, after a comment:

  ```
  # Fogbank Cloud: replication role for database appdb on bookings, from bookings-own only
  host=bookings
  port=5432
  dbname=appdb
  user=fogbank_repl_appdb
  password=...
  ```

  `grep -v '^#' <file> | tr '\n' ' '` gives the connection string of a
  `CREATE SUBSCRIPTION ... CONNECTION '...'` on the destination.
- The role reads only what it is granted: as the tables' owner, grant it
  `SELECT` on the tables you publish, and create the publication.
- It is refused when the switch is off or pending a reboot, when the
  database is not one of the server's, when the destination is not a
  node of the system or is the server itself, when the role exists
  already, or when the destination is not running.

```
fogbank drop-replication-role <server> <database>
```

drops the role and its access. It is refused while the role has a
connection open (`fogbank_repl_<database> is in use`): drop or disable
the subscription first. The credentials file stays in your home, its
password dead. A role left behind once its work is done is an open
door.

**Slots.** `admin` cannot create or drop a slot with SQL functions; a
subscription creates its slot and `DROP SUBSCRIPTION` drops it, through
the replication role. To drop a slot left behind:

```
fogbank drop-slot <server> <slot>
```

It is refused for a slot that is active (`<slot> is active`). A slot
nobody reads holds back WAL on the server's storage until its bound
invalidates it.

**The Replication block**, on a `managed-db` server's console page and
in `fogbank show <server>`: the switch (`on`, `off`, or either "pending
reboot"); the slot bounds in force, each the default or set by you; the
replication roles, their database, their destination, and whether they
are in use; the slots, their type, database, whether active, the WAL
each retains, in MiB, and their status as PostgreSQL gives it
(`reserved`, `extended`, `unreserved`, `lost`). It follows the server
within a minute and after each request.

## Leaving Fogbank

Data that **leaves** Fogbank, to a node that is not one of the account's
servers, is priced per GiB: **data transfer out**, its price in
`fogbank types` and on **Types and prices**. Data coming into Fogbank,
and data moving between two Fogbank servers, is free.

Fogbank does not meter it: the budget shows data transfer out's price
and "none recorded this period". To plan a move off Fogbank, estimate it
yourself: the volume that will leave (the database's size, and the
changes that flow while the move runs) times the price per GiB.

**The exit waiver.** Fogbank waives data transfer out for a customer
who leaves Fogbank, when all three hold:

1. the customer asks Fogbank's support for the waiver **before** the
   move;
2. it moves **all** its data off Fogbank;
3. it does so, and closes its Fogbank account, within **60 days**.

A partial move does not qualify: data that leaves while the account
keeps servers at Fogbank is charged at the price above.
