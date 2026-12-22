# Welcome to Tarnbeck Outdoor's audit

You are on the **bastion**, your only way into the system. Read `story.md`
for the customer's background and `issues.md` for what you are asked to look
at. You have 30 minutes. The shop has been running since last night and
keeps running while you work.

## The system

| Node | What it is | Your access | Write policy |
|---|---|---|---|
| `bastion` | this machine: SSH, PostgreSQL 19 client tools, the web front, your notes and report | you are here, as `player` | **report-only**: nothing to fix here |
| `db` | the company's PostgreSQL 19 server, databases `shop` and `reporting` | `ssh db` as `player`; `psql` as the role `dba` | **fixable** |
| `producer` | the web shop's application | `ssh producer` | **report-only** |
| `bi` | Lumen Analytics' transformer: the sales roll-ups and the product sales load | `ssh bi` | **report-only**: Lumen's |
| `consumer` | the back office's dashboards, which read `reporting` | `ssh consumer` | **report-only** |

All five nodes are on one private network. From outside, only the bastion's
SSH port and its web front port are reachable.

- You log in to the bastion as `player`, with no password. The key in
  `~/.ssh/id_ed25519` is only for the hops from the bastion to the nodes:
  `ssh <node>` logs you in to a node as `player`.
- `psql -h db` from the bastion, or `psql` on `db`, connects you as the
  superuser role `dba` (the password is in `~/.pgpass` on both). Add
  `-d shop` or `-d reporting`.
- On a fixable node, changing the configuration and the code in the database
  is expected: explain every change in your report. On a report-only one,
  report what you find and propose what to change.

## The web front

The game master gives you the web front's port. In your browser,
`http://<bastion address>:<web port>/` asks for no login. Its home page
opens with **Access**, every credential your tools need, then lists the
**Control panel** under Sites and your documents under Documents; under
Tools, **The control panel** says how its buttons behave and **This game's
control panel** what you can ask for. The `panel` command on the bastion
shows the same as text and makes the same requests (`panel help`).

## Each node in short

- **`db`**: configuration in `/etc/postgresql/postgresql.conf` and
  `/etc/postgresql/pg_hba.conf`; the server log is in `/var/log/postgresql/`.
  Query statistics: the view `pg_stat_statements`, in the database
  `postgres`.
- **`producer`**, **`bi`**, **`consumer`**: each application's queries are in
  `/srv/scheduler/repository/queries.yaml`, its fixed-time jobs in
  `/srv/scheduler/jobs/jobs.yaml` (times in UTC), its log in
  `/var/log/scheduler/scheduler.log` (one line at each job's start and end).
- The machines' clocks, logs and `jobs.yaml` are in UTC; Tarnbeck's own
  times are in {{customer_timezone}}.

## Running a job

Nobody runs a job by hand. To have one run outside its schedule, ask through
the control panel's **Run a job now** button (the panel's pages say what it
offers). Use it to see a job work after a fix.

## Applying changes

| Node | Command | Does |
|---|---|---|
| `db` | `sudo gm-reload-db` | reloads the configuration, then lists what PostgreSQL found wrong in the files |
| `db` | `sudo gm-restart-db` | checks that the configuration loads, then restarts PostgreSQL |
| every one | `sudo gm-validate` | runs the node's public validator (`gm-validate`, no `sudo`, on the bastion) |

The validators check that the node is still in working order; they are not
audit tools.

## Rules

- Work only through the bastion and the nodes above, with the accounts above.
- The shop's traffic is not yours to change: nobody stops, slows or replays
  it.
- The game master answers no questions during the game. You may ask to stop.

## DO NOT TAMPER

- On `db`: the lines `local all postgres peer`, `local replication postgres
  peer`, `local all gm_check scram-sha-256` and `host all gm_check samenet
  scram-sha-256` in `/etc/postgresql/pg_hba.conf`, and the role `gm_check`:
  they are the game master's access.
- On every node: SSH, `sudo`, the `gm-*` commands, the validator and the
  node-health script and its list; on `producer`, `bi` and `consumer`, the
  program under `/usr/local/lib/python3.13/` and `/etc/scheduler/`.
- On the bastion: `~/.ssh/id_ed25519`, `~/.pgpass` and `~/.gm-starter-copied`.

Being a database superuser also gives you access to `db`'s operating system
as `postgres` (for example `COPY ... TO PROGRAM`). It cannot be prevented, so
it is a rule: do not use it to get around the list above.

## Your report

Write it in `~/report.md` on the bastion. For each issue, and anything else
you found: what is wrong, the evidence, why it matters, and what you did, with
the time, or what you recommend. Tell the game master when it is your **final
answer**.
