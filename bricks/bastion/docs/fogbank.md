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
| **A server**, `/console/servers/<server>` | the above; its CPU and memory use against its type, game hour by game hour; its out-of-memory kills and throttled CPU time; its storage used against allocated; its events; on a `managed-db` server, its parameter set, extensions and log files |
| **Types and prices**, `/console/types` | every type, its CPU, memory and monthly price as a `vm` and as a `managed-db` server; storage's price |
| **Events**, `/console/events` | every request, its outcome, and each change of a server's status, newest first |
| **Budget**, `/console/budget` | the account's spending (see "The budget" below) |

The pages follow the account within a minute.

## The `fogbank` command

On the bastion, as you:

| Command | What it prints |
|---|---|
| `fogbank servers` | the Servers page, as a table |
| `fogbank show <server>` | a server's page |
| `fogbank types` | the types and their prices |
| `fogbank events [<server>]` | the events, newest first; a server's only, when you name one |
| `fogbank budget` | the budget page, as text |
| `fogbank params <server>` | a `managed-db` server's parameter set, and the settings pending a reboot |
| `fogbank logs <server>` | a `managed-db` server's log files |

`fogbank help` lists them. A server's name is as on the Servers page.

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
- **By dimension**: compute and storage.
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
