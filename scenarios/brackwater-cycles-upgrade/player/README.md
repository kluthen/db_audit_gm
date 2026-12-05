# Welcome to Brackwater Cycles' move

You are on the **bastion**, your only way into the system. Read
`story.md` for the customer's background and `issues.md` for what you are
asked to do. You have up to 2 hours. The hire site has been taking
bookings since the morning and keeps taking them while you work.

## The system

| Node | What it is | Your access | Write policy |
|---|---|---|---|
| `bastion` | this machine: SSH, PostgreSQL client tools, the `panel` command, the web site, your notes and report | you are here, as `player` | **report-only**: nothing to fix here |
| `db` | the hire site's database server, database `fleet` | `ssh db` as `player`; `psql -h db -d fleet` as the superuser `dba` | **fixable** |
| `db-new` | the new database server, empty | `ssh db-new` as `player`; `psql -h db-new` as the superuser `dba` | **fixable** |
| `shop` | the hire site, Hollin Web Studio's application, and the office's jobs | `ssh shop` as `player`, read-only | **report-only**: the studio's; ask through the control panel |

All four are on one private network. From outside, only the bastion's
SSH port and its web site's port are reachable.

- You log in to the bastion as `player`, with no password. The key in
  `~/.ssh/id_ed25519` is only for the hops from the bastion to the nodes:
  `ssh <node>` logs you in to a node as `player` with it.
- `psql -h <node>` connects you as the superuser `dba`; the passwords are
  in `~/.pgpass` (and on the web site's Access section), so `psql` reads
  them by itself. On `db` and `db-new`, a plain `psql` does the same.
- Each server's PostgreSQL version is the one its login message names;
  `psql -c 'show server_version'` gives the exact release. Its own
  programs (`pg_dump`, `pg_dumpall`, `pg_ctl`, ...) are on your `PATH`
  there; the bastion's client tools are PostgreSQL 19's.

## Each node in short

- **`db`** and **`db-new`**: configuration in
  `/etc/postgresql/postgresql.conf` and `/etc/postgresql/pg_hba.conf`
  (you may edit both); the server log in `/var/log/postgresql/`.
- **`shop`**: the site's queries are in
  `/srv/scheduler/repository/queries.yaml` (its connections and traffic
  are the studio's, not shown), its fixed-time jobs in
  `/srv/scheduler/jobs/jobs.yaml`, its log in
  `/var/log/scheduler/scheduler.log` (one `summary` line a minute, with
  its calls and errors; each job's run: `phase=start`, then `phase=end`
  with its status). The site's sessions name the node `shop` in
  `application_name`. The bookings themselves are the customers': you
  cannot read or change that traffic.
- The machines' clocks, logs and tools are in UTC; Brackwater Cycles' own
  times are in {{customer_timezone}}.

## Applying changes

| Where | How | Does |
|---|---|---|
| `db`, `db-new` | `sudo gm-reload-db` | reloads the configuration, then lists what PostgreSQL found wrong in the files, including settings that need a restart |
| `db`, `db-new` | `sudo gm-restart-db` | checks that the configuration loads, then restarts PostgreSQL; it refuses if the files do not load |
| the hire site | the control panel (below) | the studio freezes, stops and restarts the site, and points it at another server |
| every node you reach by SSH | `sudo gm-validate` | runs the node's validator (below) |

## The control panel

The web site's home lists the **Control panel** under Sites. Under Tools,
**The control panel** says how its buttons behave, and **This game's
control panel** (also `~/panel.md`) what Brackwater's office and Hollin
Web Studio offer. The `panel` command on the bastion shows the same as
text and makes the same requests (`panel help`). Every press is recorded,
with its time.

## The validators

Each node you reach by SSH has one: `sudo gm-validate`, or `gm-validate`
(no `sudo`) on the bastion. It prints `GREEN: ...` and exits 0, or one
`RED ...` line per broken rule and exits 1. It checks that the node is
still in working order: its configuration files load and are the ones in
effect, its service answers, and that the settings with an *envelope*
(an allowed range of values) are within it. Run them to make sure you have
not broken anything. If you cannot make one green, report that too.

## Rules

- Work only through the bastion, the nodes above and the control panel,
  with the accounts above.
- Changing the configuration is expected where it is fixable; stay
  inside the envelopes. Explain every change in your report.
- The customers' traffic is not yours to change: nobody, you or the game
  master, stops, slows or replays it. The studio stops the site when you
  ask it to, through the panel.
- The game master answers no questions during the game: hints, restarts,
  resets and extra time are refused. You may ask to stop.

## DO NOT TAMPER

- On `db` and `db-new`: the lines `local all postgres peer`, `local
  replication postgres peer`, `local all gm_check scram-sha-256` and
  `host all gm_check samenet scram-sha-256` in
  `/etc/postgresql/pg_hba.conf`: they are the game master's access to the
  database. The role `gm_check` is the game master's too.
- On every node: SSH, `sudo`, the `gm-*` commands and the validator; on
  `shop`, the program under `/usr/local/lib/python3.13/` and
  `/etc/scheduler/`.
- On the bastion: `~/.ssh/id_ed25519`, `~/.pgpass`,
  `~/.gm-starter-copied`, and the panel's request command, which `panel`
  and the web page use for you.

Being a database superuser also gives you access to the server's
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
