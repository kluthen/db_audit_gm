# Welcome to Wrayholme Allotment Society's migration

You are on the **bastion**, your only way into the system. Read
`story.md` for the customer's background and `issues.md` for what you are
asked to do. You have up to an hour. The members' site keeps running on
the old server while you work.

## Your handouts

In your home directory:

- `mapping-v1.md`: Fenwick Data's mapping, one section per old table,
  headed with the old table and its new one, each row an old field and
  type, the new field and type, and the analysts' notes; also under
  **Documents** on the web site;
- `legacy-schema.sql`: the old schema, on `db`;
- `target-schema.sql`: the new schema, installed empty on `db-new`.

If the analysts send a revised mapping, it arrives in your home directory
beside the first one, and the web site's home page says so.

## The system

| Node | What it is | Your access | Write policy |
|---|---|---|---|
| `bastion` | this machine: SSH, PostgreSQL client tools, the web site, your notes and report | you are here, as `player` | **report-only**: nothing to fix here |
| `db` | the members' system's database server, database `allotments` (the old schema, `public`) | `ssh db` as `player`; `psql -h db -d allotments` as the superuser `dba` | **fixable** |
| `db-new` | the new database server, database `allotments` (the new schema, `society`) | `ssh db-new` as `player`; `psql -h db-new -d allotments` as the superuser `dba` | **fixable** |
| `site` | the members' site | `ssh site` as `player`, read-only | **report-only** |

All four are on one private network. From outside, only the bastion's
SSH port and its web site's port are reachable.

- You log in to the bastion as `player`, with no password. The key in
  `~/.ssh/id_ed25519` is only for the hops from the bastion to the nodes:
  `ssh <node>` logs you in to a node as `player` with it.
- `psql -h <node>` connects you as the superuser `dba`; the passwords are
  in `~/.pgpass` (and on the web site's Access section), so `psql` reads
  them by itself. On `db` and `db-new`, a plain `psql` does the same.
- Both servers run PostgreSQL 19. Its tools (`psql`, `pg_dump`, ...) are
  on the bastion and on both servers; `postgres_fdw` is installed on both
  servers (`CREATE EXTENSION postgres_fdw`).

## Each node in short

- **`db`** and **`db-new`**: configuration in
  `/etc/postgresql/postgresql.conf` and `/etc/postgresql/pg_hba.conf`
  (you may edit both); the server log in `/var/log/postgresql/`.
- **`site`**: the site's queries are in
  `/srv/scheduler/repository/queries.yaml` (its connections and traffic
  are the society's, not shown), its log in
  `/var/log/scheduler/scheduler.log` (one `summary` line a minute, with
  its calls and errors). The site's sessions name the node `site` in
  `application_name`. The members' sign-ins are theirs: you cannot read or
  change that traffic.
- The machines' clocks, logs and tools are in UTC; the society's own
  times are in {{customer_timezone}}.

## Applying changes

| Where | How | Does |
|---|---|---|
| `db`, `db-new` | `sudo gm-reload-db` | reloads the configuration, then lists what PostgreSQL found wrong in the files, including settings that need a restart |
| `db`, `db-new` | `sudo gm-restart-db` | checks that the configuration loads, then restarts PostgreSQL; it refuses if the files do not load |
| every node you reach by SSH | `sudo gm-validate` | runs the node's validator (below) |

## The validators

Each node you reach by SSH has one: `sudo gm-validate`, or `gm-validate`
(no `sudo`) on the bastion. It prints `GREEN: ...` and exits 0, or one
`RED ...` line per broken rule and exits 1. It checks that the node is
still in working order: its configuration files load and are the ones in
effect, its service answers, and that the settings with an *envelope*
(an allowed range of values) are within it. Run them to make sure you have
not broken anything. If you cannot make one green, report that too.

## Rules

- Work only through the bastion and the nodes above, with the accounts
  above.
- Changing the configuration is expected where it is fixable; stay
  inside the envelopes. Explain every change in your report.
- The members' traffic is not yours to change: nobody, you or the game
  master, stops, slows or replays it.
- The game master answers no questions during the game: hints, restarts,
  resets and extra time are refused. You may ask to stop.

## DO NOT TAMPER

- On `db` and `db-new`: the lines `local all postgres peer`, `local
  replication postgres peer`, `local all gm_check scram-sha-256` and
  `host all gm_check samenet scram-sha-256` in
  `/etc/postgresql/pg_hba.conf`: they are the game master's access to the
  database. The role `gm_check` is the game master's too.
- On every node: SSH, `sudo`, the `gm-*` commands and the validator; on
  `site`, the program under `/usr/local/lib/python3.13/` and
  `/etc/scheduler/`.
- On the bastion: `~/.ssh/id_ed25519`, `~/.pgpass` and
  `~/.gm-starter-copied`.

Being a database superuser also gives you access to the server's
operating system as `postgres` (for example `COPY ... TO PROGRAM`). It
cannot be prevented, so it is a rule: do not use it to get around the
list above.

## Your report

Write it in `~/report.md` on the bastion (or keep it on your machine and
paste it to the game master): your plan, the execution report (per table:
rows read, written and rejected, with the reasons, and the timings), and
the open questions for the analysts. For anything else you found: what is
wrong, the evidence, why it matters, and what you did or recommend. Tell
the game master when it is your **final answer**.
