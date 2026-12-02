# Welcome to Skerrow Ferries' audit

You are on the **bastion**, your only way into the system. Read
`story.md` for the customer's background and `issues.md` for what you are
asked to look at. You have up to 3 hours. The booking site has been
running since last night and keeps running while you work.

## The system

Every node but the bastion is a server at **Fogbank Cloud**, the
company's hosting provider.

| Node | What it is | Your access | Write policy |
|---|---|---|---|
| `bastion` | this machine: SSH, PostgreSQL 19 client tools, `fogbank`, pgBadger, the web site, your notes and report | you are here, as `player` | **report-only**: nothing to fix here |
| `bookings` | the bookings database, a Fogbank **managed** PostgreSQL 19, database `ferries` | no SSH; `psql -h bookings -U admin -d ferries`, as the master user `admin` | **fixable**, through Fogbank (its parameter set, a reboot, a resize) |
| `old-bookings` | a Fogbank server running PostgreSQL 19, database `ferries` | `ssh old-bookings` as `player`; `psql -h old-bookings -d ferries` as the role `dba` | **fixable** |
| `booking-app` | the web booking application, the vendor's | `ssh booking-app` as `player` | **report-only**: the vendor's; propose changes |
| `settlement` | the nightly settlement | `ssh settlement` as `player` | **fixable** |

All five are on one private network. From outside, only the bastion's
SSH port and its web site's port are reachable.

- You log in to the bastion as `player`, with no password. The key in
  `~/.ssh/id_ed25519` is only for the hops from the bastion to the nodes:
  `ssh <node>` logs you in to a node as `player` with it. `bookings`
  takes no SSH: Fogbank manages its machine.
- `psql -h bookings -U admin -d ferries` connects you to the bookings
  database as `admin`, Fogbank's master user: not a superuser, but the
  owner of `ferries`, with the monitoring roles. `psql -h old-bookings`
  connects you as the superuser `dba`. Both passwords are in `~/.pgpass`
  (and on the web site's Access section), so `psql` reads them by itself.
- On a fixable node or path, changing the configuration is expected:
  explain every change in your report. On a report-only one, report what
  you find and propose what to change.

## Fogbank Cloud

The web site's home page links the **Fogbank console** (under Sites) and
its guide, **Fogbank Cloud** (under Tools): read the guide first. On the
bastion, the `fogbank` command shows the same as text (`fogbank help`):

- `fogbank servers`, `fogbank show <server>`: each server's kind, type,
  storage, status and price; its CPU and memory use against its type,
  hour by hour, and its out-of-memory kills.
- `fogbank budget`: the month's spend, its forecast and the budget;
  `fogbank types`: every type and its price.
- `fogbank params bookings`, `fogbank logs bookings`: the managed
  database's parameter set and its log files (`--download <file>` copies
  one into `~/fogbank-logs/bookings/`, for pgBadger).
- `fogbank resize <server> <type>`, `fogbank reboot <server>`, `fogbank
  set-param bookings <setting> <value>`: changes, as requests Fogbank
  answers with `done`, `refused` or `failed`. A resize or a reboot
  restarts the server: travellers notice during the busy hours. Fogbank
  refuses a change to a report-only server.

On a server you reach by SSH, `/sys/fs/cgroup/memory.max` and `cpu.max`
show what its type gives it; `/proc/meminfo` and `nproc` still show the
whole host.

## Each node in short

- **`bookings`**: its server-wide settings are Fogbank's parameter set
  (the console's server page, or `fogbank params bookings`), not a file;
  `ALTER SYSTEM` is refused. Query statistics: the view
  `pg_stat_statements`. Its log files: listed by `fogbank logs bookings`
  and `select * from pg_ls_logdir();`.
- **`old-bookings`**: configuration in `/etc/postgresql/postgresql.conf`
  and `/etc/postgresql/pg_hba.conf`; the server log in
  `/var/log/postgresql/`.
- **`booking-app`** and **`settlement`**: each application's queries are
  in `/srv/scheduler/repository/queries.yaml` (with `scripts/`, the
  Python scripts some jobs run), its fixed-time jobs in
  `/srv/scheduler/jobs/jobs.yaml` (times in UTC unless a job names a
  `timezone`), its log in `/var/log/scheduler/scheduler.log` (each job's
  run: `phase=start`, then `phase=end` with its status; one `summary`
  line a minute), its metrics at `curl -s http://localhost:9120/metrics`.
  The booking site's traffic itself is the travellers': you cannot read
  or change it.
- The bastion has no `curl`; the other nodes you reach do. The machines'
  clocks, logs and tools are in UTC; Skerrow Ferries' own times, and the
  Fogbank console's, are in {{customer_timezone}}.

## Applying changes

| Where | How | Does |
|---|---|---|
| `bookings` | `fogbank set-param`, `fogbank reboot`, `fogbank resize`, or the console's forms | changes its parameter set (a static setting waits for a reboot), reboots it, changes its type |
| `old-bookings`, `settlement` | `fogbank resize`, `fogbank reboot`, or the console's forms | changes the server's type, reboots it |
| `old-bookings` | `sudo gm-reload-db` | reloads the configuration, then lists what PostgreSQL found wrong in the files, including settings that need a restart |
| `old-bookings` | `sudo gm-restart-db` | checks that the configuration loads, then restarts PostgreSQL; it refuses if the files do not load |
| `settlement` | `sudo gm-reload-scheduler` | checks the queries and the jobs, then has the application reload them and prints when each job runs next (UTC); it refuses, and reloads nothing, when a file does not load |
| every node you reach by SSH | `sudo gm-validate` | runs the node's validator (below) |

**The jobs you may move.** On `settlement`, `jobs.yaml` is the company's:
you may change its two jobs, `settle-payments` (the settlement, at
02:00) and `settlement-summary` (the week's summary for the accountant,
at 07:30). There is no "run now" for a job: to see a job work after a
fix, move its time a few minutes ahead, `sudo gm-reload-scheduler`, then
put it back and reload again. A change takes effect only once the
application has reloaded.

## The validators

Each node you reach by SSH has one: `sudo gm-validate`, or
`gm-validate` (no `sudo`) on the bastion. It prints `GREEN: ...` and
exits 0, or one `RED ...` line per broken rule and exits 1. It checks
that the node is still in working order: its configuration files load
and are the ones in effect, its service answers, and on `old-bookings`
that the settings with an *envelope* (an allowed range of values) are
within it. On `bookings`, Fogbank checks the parameter set itself and
refuses a value out of range.

The validators are not audit tools: whether the servers are the right
size or the bill the right one is your audit. Run them to make sure you
have not broken anything. If you cannot make one green, report that too.

## Rules

- Work only through the bastion, the nodes above and the Fogbank console
  and command, with the accounts above.
- Changing the configuration is expected where it is fixable; stay
  inside the envelopes. Explain every change in your report, with what it
  costs or saves a month when it changes the bill.
- The travellers' traffic is not yours to change: nobody, you or the
  game master, stops, slows or replays it.
- The game master answers no questions during the game: hints, restarts,
  resets and extra time are refused. You may ask to stop.

## DO NOT TAMPER

- On `old-bookings`: the lines `local all postgres peer`, `local
  replication postgres peer`, `local all gm_check scram-sha-256` and
  `host all gm_check samenet scram-sha-256` in
  `/etc/postgresql/pg_hba.conf`: they are the game master's access to the
  database. The role `gm_check` is the game master's too, on both
  databases.
- On every node: SSH, `sudo`, the `gm-*` commands and the validator; on
  `booking-app` and `settlement`, the program under
  `/usr/local/lib/python3.13/` and `/etc/scheduler/`.
- On the bastion: `~/.ssh/id_ed25519`, `~/.pgpass`,
  `~/.gm-starter-copied`, and Fogbank's request command, which `fogbank`
  and the console use for you.

Being a database superuser on `old-bookings` also gives you access to
its operating system as `postgres` (for example `COPY ... TO PROGRAM`).
It cannot be prevented, so it is a rule: do not use it to get around the
list above. A script you edit on `settlement` is code the application
runs: keep to what the company's settlement would do.

## Your report

Write it in `~/report.md` on the bastion (or keep it on your machine and
paste it to the game master). For each issue, and for anything else you
found, on the servers, in the databases or in the bill: what is wrong,
the evidence (where you looked, what you saw, at what time), why it
matters, and what you did or recommend, with its effect on the monthly
bill where it has one. Say what you would do first. Tell the game master
when it is your **final answer**.
