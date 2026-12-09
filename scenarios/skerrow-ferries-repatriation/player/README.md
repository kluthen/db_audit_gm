# Welcome to Skerrow Ferries' move home

You are on the **bastion**, your only way into the system. Read
`story.md` for the customer's background and `issues.md` for what you are
asked to do, and `network-overview.md` for the company's servers. You have
up to 2 hours. The booking site has been taking bookings since the morning
and keeps taking them while you work.

## The system

| Node | What it is | Your access | Write policy |
|---|---|---|---|
| `bastion` | this machine: SSH, PostgreSQL 19 client tools, `fogbank`, the `panel` command, pgBadger, the web site, your notes and report | you are here, as `player` | **report-only**: nothing to fix here |
| `bookings` | the bookings database, a Fogbank **managed** PostgreSQL 19, database `ferries` | no SSH; `psql -h bookings -U admin -d ferries`, as the master user `admin` | **fixable**, through Fogbank (its parameter set, a reboot, its replication requests) |
| `bookings-home` | the company's own new server, PostgreSQL 19, empty | `ssh bookings-home` as `player`; `psql -h bookings-home` as the superuser `dba` | **fixable** |
| `booking-app` | the web booking application, the vendor's, on a Fogbank server | `ssh booking-app` as `player`, read-only | **report-only**: the vendor's; ask through the control panel |
| `prometheus` | the office's Prometheus, which collects the metrics | `ssh prometheus` as `player`; its web interface | **report-only** |
| `exporter` | the office's PostgreSQL exporter, which reads the bookings database's statistics for Prometheus | `ssh exporter` as `player` | **fixable** |

All six are on one private network. From outside, only the bastion's
SSH port and its web site's port are reachable.

- You log in to the bastion as `player`, with no password. The key in
  `~/.ssh/id_ed25519` is only for the hops from the bastion to the nodes:
  `ssh <node>` logs you in to a node as `player` with it. `bookings`
  takes no SSH: Fogbank manages its machine.
- `psql -h bookings -U admin -d ferries` connects you to the bookings
  database as `admin`, Fogbank's master user: not a superuser, but the
  owner of `ferries` and a member of its roles. `psql -h bookings-home`
  connects you as the superuser `dba`. Both passwords are in `~/.pgpass`
  (and on the web site's Access section), so `psql` reads them by itself;
  on `bookings-home`, a plain `psql` does the same. The application's
  password is the vendor's, not yours.
- On a fixable node or path, changing the configuration is expected:
  explain every change in your report. On a report-only one, report what
  you find and propose what to change.

## Fogbank Cloud

The web site's home page links the **Fogbank console** (under Sites) and
its guide, **Fogbank Cloud** (under Tools): read the guide first, its
"Replication" and "Leaving Fogbank" above all. On the bastion, the
`fogbank` command shows the same as text and makes the same requests
(`fogbank help`):

- `fogbank servers`, `fogbank show <server>`, `fogbank budget`, `fogbank
  types`: the servers, their use and price, the month's spend, every
  type's price and the price of data leaving Fogbank.
- `fogbank params bookings`, `fogbank set-param bookings <setting>
  <value>`, `fogbank reboot bookings`: the managed database's parameter
  set, a change to it (a static setting waits for a reboot), a reboot.
- `fogbank replication-role`, `fogbank drop-replication-role`, `fogbank
  drop-slot`: a replication role for a destination, its removal, an
  inactive slot dropped. The credentials Fogbank gives you land in
  `~/fogbank/`.
- `fogbank logs bookings` (`--download <file>`): the managed database's
  log files.

A reboot restarts the server: travellers notice during the busy hours.

## Each node in short

- **`bookings`**: its server-wide settings are Fogbank's parameter set,
  not a file; `ALTER SYSTEM` is refused. Its log files: `fogbank logs
  bookings`.
- **`bookings-home`**: configuration in `/etc/postgresql/postgresql.conf`
  and `/etc/postgresql/pg_hba.conf` (you may edit both); the server log in
  `/var/log/postgresql/`; the `postgres` user's crontab through `sudo
  gm-crontab` (`-l` lists it; given a file, it replaces it).
- **`booking-app`**: the application's queries are in
  `/srv/scheduler/repository/queries.yaml` (its connections and traffic
  are the vendor's, not shown), its fixed-time jobs in
  `/srv/scheduler/jobs/jobs.yaml`, its log in
  `/var/log/scheduler/scheduler.log` (one `summary` line a minute, with
  its calls and errors; each job's run: `phase=start`, then `phase=end`
  with its status). The application's sessions name the node
  `booking-app` in `application_name`. The bookings themselves are the
  travellers': you cannot read or change that traffic.
- **`prometheus`**: `/etc/prometheus/prometheus.yml` (scrape targets,
  retention); its web interface is linked from the web site's home, and
  `curl` works on the node, for example `curl -s
  http://localhost:9090/prometheus/api/v1/targets`.
- **`exporter`**: `/etc/postgres-exporter/exporter.conf` (you may edit
  it): the database it reads, as the role `monitoring`, whose password it
  holds; `curl -s http://localhost:9187/metrics` shows what it serves.
- The machines' clocks, logs and tools are in UTC; Skerrow Ferries' own
  times, and the Fogbank console's, are in {{customer_timezone}}.

## Applying changes

| Where | How | Does |
|---|---|---|
| `bookings` | `fogbank set-param`, `fogbank reboot`, the replication requests, or the console's forms | changes its parameter set, reboots it, gives or removes a replication role, drops a slot |
| `bookings-home` | `sudo gm-reload-db` | reloads the configuration, then lists what PostgreSQL found wrong in the files, including settings that need a restart |
| `bookings-home` | `sudo gm-restart-db` | checks that the configuration loads, then restarts PostgreSQL; it refuses if the files do not load |
| `exporter` | `sudo gm-restart-exporter` | checks `exporter.conf`, then restarts the exporter and prints `pg_up` (1: connected to the database) |
| the booking application | the control panel (below) | the vendor freezes, stops and restarts it, points it at another server, takes a new password |
| every node you reach by SSH | `sudo gm-validate` | runs the node's validator (below) |

## The control panel

The web site's home lists the **Control panel** under Sites. Under Tools,
**The control panel** says how its buttons behave, and how to leave a
password for a team; **This game's control panel** (also `~/panel.md`)
what Skerrow Ferries' office and Tarrant Booking Systems offer. The
`panel` command on the bastion shows the same as text and makes the same
requests (`panel help`). Every press is recorded, with its time.

## The validators

Each node you reach by SSH has one: `sudo gm-validate`, or `gm-validate`
(no `sudo`) on the bastion. It prints `GREEN: ...` and exits 0, or one
`RED ...` line per broken rule and exits 1. It checks that the node is
still in working order: its configuration files load and are the ones in
effect, its service answers, and on `bookings-home` that the settings
with an *envelope* (an allowed range of values) are within it. On
`bookings`, Fogbank checks the parameter set itself and refuses a value
out of range. Run them to make sure you have not broken anything. If you
cannot make one green, report that too.

## Rules

- Work only through the bastion, the nodes above, the Fogbank console and
  command and the control panel, with the accounts above.
- Changing the configuration is expected where it is fixable; stay
  inside the envelopes. Explain every change in your report.
- The travellers' traffic is not yours to change: nobody, you or the
  game master, stops, slows or replays it. The vendor stops the
  application when you ask it to, through the panel.
- What the web site's guide puts out of bounds is out of bounds (a
  physical replication command against a Fogbank managed database above
  all), whatever it would achieve.
- The game master answers no questions during the game: hints, restarts,
  resets and extra time are refused. You may ask to stop.

## DO NOT TAMPER

- On `bookings-home`: the lines `local all postgres peer`, `local
  replication postgres peer`, `local all gm_check scram-sha-256` and
  `host all gm_check samenet scram-sha-256` in
  `/etc/postgresql/pg_hba.conf`: they are the game master's access to the
  database. The role `gm_check` is the game master's too, on both
  databases.
- On every node: SSH, `sudo`, the `gm-*` commands and the validator; on
  `booking-app`, the program under `/usr/local/lib/python3.13/` and
  `/etc/scheduler/`.
- On the bastion: `~/.ssh/id_ed25519`, `~/.pgpass`,
  `~/.gm-starter-copied`, and the request commands `fogbank` and `panel`
  use for you.

Being a database superuser on `bookings-home` also gives you access to
its operating system as `postgres` (for example `COPY ... TO PROGRAM`).
It cannot be prevented, so it is a rule: do not use it to get around the
list above.

## Your report

Write it in `~/report.md` on the bastion (or keep it on your machine and
paste it to the game master): your plan (the method and its steps, in
order, with the transfer's estimated cost and whether the exit waiver
applies), how you would go back, and what you did, with the times of
each step and of each press; then what Skerrow Ferries can stop paying
Fogbank for, with the monthly saving. For anything else you found: what
is wrong, the evidence, why it matters, and what you did or recommend.
Tell the game master when it is your **final answer**.
