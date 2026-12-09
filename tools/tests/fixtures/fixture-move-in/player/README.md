# Welcome to Hartleaf Teas' move

You are on the **bastion**, your only way into the system. Read
`story.md` for the customer's background and `issues.md` for what you are
asked to do. You have up to 30 minutes. The order site has been taking
orders since the morning and keeps taking them while you work.

## The system

| Node | What it is | Your access | Write policy |
|---|---|---|---|
| `bastion` | this machine: SSH, PostgreSQL 19 client tools, `fogbank`, the `panel` command, the web site, your notes and report | you are here, as `player` | **report-only**: nothing to fix here |
| `shop-db` | the shop's database server in the warehouse office, PostgreSQL 19, database `hartleaf` | `ssh shop-db` as `player`; `psql -h shop-db -d hartleaf` as the superuser `dba` | **fixable** |
| `cloud-db` | the new server, a Fogbank Cloud **managed** PostgreSQL 19, empty | no SSH; `psql -h cloud-db -U admin -d postgres`, as the master user `admin` | **fixable**, through Fogbank (its parameter set, its extensions, a reboot) |
| `shop` | the order site, Pell Digital's application, and the shop's reporting tool | `ssh shop` as `player`, read-only | **report-only**: Pell Digital's; ask through the control panel |

All four are on one private network. From outside, only the bastion's
SSH port and its web site's port are reachable.

- You log in to the bastion as `player`, with no password. The key in
  `~/.ssh/id_ed25519` is only for the hops from the bastion to the nodes:
  `ssh <node>` logs you in to a node as `player` with it. `cloud-db`
  takes no SSH: Fogbank manages its machine.
- `psql -h shop-db` connects you as the superuser `dba`. `psql -h
  cloud-db -U admin` connects you as `admin`, Fogbank's master user: not
  a superuser, but it may create roles and databases, and it has the
  monitoring roles and the right to create subscriptions. Both passwords
  are in `~/.pgpass` (and on the web site's Access section), so `psql`
  reads them by itself. On `shop-db`, a plain `psql` does the same.
- Each server's PostgreSQL version is the one its login message names
  (`psql -c 'show server_version'` gives the exact release); the
  bastion's client tools are PostgreSQL 19's.

## Fogbank Cloud

The web site's home page links the **Fogbank console** (under Sites) and
its guide, **Fogbank Cloud** (under Tools): read the guide first. On the
bastion, the `fogbank` command shows the same as text (`fogbank help`):

- `fogbank servers`, `fogbank show cloud-db`: the server's kind, type,
  storage, status and price.
- `fogbank params cloud-db`, `fogbank logs cloud-db`: its parameter set
  and its log files.
- `fogbank set-param cloud-db <setting> <value>`, `fogbank
  enable-extension cloud-db <extension> [<database>]`, `fogbank reboot
  cloud-db`: changes, as requests Fogbank answers with `done`, `refused`
  or `failed`. A static setting waits for a reboot.

## Each node in short

- **`shop-db`**: configuration in `/etc/postgresql/postgresql.conf` and
  `/etc/postgresql/pg_hba.conf` (you may edit both); the server log in
  `/var/log/postgresql/`.
- **`cloud-db`**: its server-wide settings are Fogbank's parameter set
  (the console's server page, or `fogbank params cloud-db`), not a file;
  `ALTER SYSTEM` is refused. Its log files: listed by `fogbank logs
  cloud-db` and `select * from pg_ls_logdir();`.
- **`shop`**: the site's and the reporting tool's queries are in
  `/srv/scheduler/repository/queries.yaml` (their connections and
  traffic are Pell Digital's, not shown), its log in
  `/var/log/scheduler/scheduler.log` (one `summary` line a minute, with
  its calls and errors). The site's sessions name the node `shop` in
  `application_name`. The orders themselves are the customers': you
  cannot read or change that traffic.
- The machines' clocks, logs and tools are in UTC; Hartleaf Teas' own
  times, and the Fogbank console's, are in {{customer_timezone}}.

## Applying changes

| Where | How | Does |
|---|---|---|
| `shop-db` | `sudo gm-reload-db` | reloads the configuration, then lists what PostgreSQL found wrong in the files, including settings that need a restart |
| `shop-db` | `sudo gm-restart-db` | checks that the configuration loads, then restarts PostgreSQL; it refuses if the files do not load |
| `cloud-db` | `fogbank set-param`, `fogbank enable-extension`, `fogbank reboot`, or the console's forms | changes its parameter set or its extensions (a static setting waits for a reboot), reboots it |
| the order site | the control panel (below) | Pell Digital freezes, stops and restarts the site, and points it at another server |
| every node you reach by SSH | `sudo gm-validate` | runs the node's validator (below) |

## The control panel

The web site's home lists the **Control panel** under Sites. Under Tools,
**The control panel** says how its buttons behave, and **This game's
control panel** (also `~/panel.md`) what Pell Digital offers. The `panel`
command on the bastion shows the same as text and makes the same
requests (`panel help`). Every press is recorded, with its time.

## The validators

Each node you reach by SSH has one: `sudo gm-validate`, or `gm-validate`
(no `sudo`) on the bastion. It prints `GREEN: ...` and exits 0, or one
`RED ...` line per broken rule and exits 1. It checks that the node is
still in working order: its configuration files load and are the ones in
effect, its service answers, and that the settings with an *envelope*
(an allowed range of values) are within it. On `cloud-db`, Fogbank checks
the parameter set itself and refuses a value out of range. Run them to
make sure you have not broken anything. If you cannot make one green,
report that too.

## Rules

- Work only through the bastion, the nodes above, the Fogbank console
  and command, and the control panel, with the accounts above.
- Changing the configuration is expected where it is fixable; stay
  inside the envelopes. Explain every change in your report.
- The customers' traffic is not yours to change: nobody, you or the game
  master, stops, slows or replays it. Pell Digital stops the site when
  you ask it to, through the panel.
- The game master answers no questions during the game: hints, restarts,
  resets and extra time are refused. You may ask to stop.

## DO NOT TAMPER

- On `shop-db`: the lines `local all postgres peer`, `local replication
  postgres peer`, `local all gm_check scram-sha-256` and `host all
  gm_check samenet scram-sha-256` in `/etc/postgresql/pg_hba.conf`: they
  are the game master's access to the database. The role `gm_check` is
  the game master's too, on both servers.
- On every node: SSH, `sudo`, the `gm-*` commands and the validator; on
  `shop`, the program under `/usr/local/lib/python3.13/` and
  `/etc/scheduler/`.
- On the bastion: `~/.ssh/id_ed25519`, `~/.pgpass`,
  `~/.gm-starter-copied`, and the request commands `fogbank` and `panel`
  and the web pages use for you.

Being a database superuser on `shop-db` also gives you access to its
operating system as `postgres` (for example `COPY ... TO PROGRAM`). It
cannot be prevented, so it is a rule: do not use it to get around the
list above.

## Your report

Write it in `~/report.md` on the bastion (or keep it on your machine and
paste it to the game master): your plan (the method and its steps, in
order), how you would go back, and what you did, with the times of each
step and of each press. For anything else you found: what is wrong, the
evidence, why it matters, and what you did or recommend. Tell the game
master when it is your **final answer**.
