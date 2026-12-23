# scheduler brick — GM notes

GM documentation of the `scheduler` brick (`brick.yaml`, v0.3 master
spec 7 and 7.1, v0.4 master spec 7.1 for the transformer scripts, v0.5
master spec 7.2 for the HTTP driver, the scripts' HTTP client, the
weighted `choice` and `no-access`; runtime interface: capture W1 item 7
and W1-y in `specs/versions/v0.3/wave-log.md`, extended by W1 item 7 and
W1-y in `specs/versions/v0.4/wave-log.md` and by W1 items 3 and 4 and
W1-y in `specs/versions/v0.5/wave-log.md`; v1.2 master spec 6.4 and 7.4
for the live operations and the per-second count, capture W1 in
`specs/versions/v1.2/panel-interfaces.md` section 6; v1.3 master spec 7
for the staged password, capture W1 §1.6 in
`specs/versions/v1.3/interfaces.md`). Never shipped to players.
Brick version 0.6.1, expected to evolve as games are played.

## Purpose

The producers and consumers of a game: a small Python 3.13 program on
Debian 13 (`program/gm_scheduler`, asyncio, Debian's `psycopg` 3 and
PyYAML), with an SSH server for the players, in the image
`127.0.0.1:5000/dbagm/scheduler:0.6.1`. It runs one rendered schedule
against one query repository and the fixed-time operations of
`jobs.yaml`, as the customer's applications would, over SQL and, from
0.3.0, HTTP (the driver `http`, below); a fixed-time operation
may be a **transformer script**, a Python function of the repository
moving rows between instances over several connections (below). It holds
no business logic: the SQL and the scripts are the scenario's, written by
the GM at design time. It fills the roles `producer`, `consumer` and
`transformer`; a topology may have several scheduler nodes, each with its
own schedule, and a node may have jobs and no stream (`streams: []`). The
GM picks it for every scenario with load (any scenario that ages, spec
D157), and puts a transformer on a node of its own: a script exhausting
its node's memory takes the program, and every stream of the node, down
with it.

The image:

- Debian 13 (`debian:13-slim`), `python3` 3.13, `python3-psycopg`,
  `python3-yaml`, `tzdata`, `openssh-server`, `sudo`, `curl`, `less`,
  `nano`, `vim-tiny`, `procps`.
- libpq 19 (`libpq5` 19.0 at the 0.4.0 build, v0.6 spec D587) from PGDG's
  `trixie-pgdg main`, under Debian's psycopg: its signing key comes from a
  throwaway `pgdg-key` stage that alone installs `postgresql-common`, so
  only the key reaches the image (with `ca-certificates`, for the HTTPS
  source). The build asserts `libpq5` 19.x and
  `psycopg.pq.version() // 10000 == 19`; when PostgreSQL 20 ships, PGDG's
  `main` moves to libpq 20 and the build fails until component `19` is
  named or 20 is ruled in (G9.2). Security updates of libpq come from
  PGDG's minor releases, reached by a `--no-cache` rebuild.
- s6-overlay 3.2.3.2 (x86_64), archives verified by SHA-256 at build.
- The program in `/usr/local/lib/python3.13/dist-packages/gm_scheduler`,
  run as `python3 -I -m gm_scheduler` (isolated mode: no environment
  variable, user site or current directory reaches its import path).
- Generic: no scenario content, no credential and no host keys in the
  image.
- Size: 171MB (0.2.0, 2026-10-30).

## Placement

- **What gets installed**: a node of its own, from the brick's image,
  which must be on the engine that runs the game (deployment never pulls
  it).
- **Build**: `docker build -t 127.0.0.1:5000/dbagm/scheduler:0.6.1 bricks/scheduler`.
- **How many**: one per application the story needs (a shop front, a
  reporting job, a batch consumer); each node has its own schedule,
  repository and jobs, and the same game seed (the program mixes in its
  hostname, so two nodes never draw alike).
- **Next to which node**: any host; it reaches its targets (a `postgres`
  node, or a `pgbouncer` node) by node name over the game's network.
- **What it needs**: the roles its schedule names, created in the
  database by the data load with the passwords of the secrets render
  generates for them (below); the tables its queries use; for an HTTP
  connection, the endpoint it calls (an `api` node, or a third party's
  hostname on the partners' `api` node) and, when it names a credential,
  the secret `http_<credential>` render mounts (chunk 7).
- **Stateful**: yes. Its volumes (`repository`, `jobs`, `schedlog`,
  `schedstate`, `home`, `gmstate`, `run`) must follow the node if it is
  replaced; otherwise the players' changes, the log, the markers and the
  sequence positions are lost.
- **Networks**: it shares the game's network with the bastion (the
  players' way in), its targets and Prometheus.

## Configuration

`brick.yaml` declares no parameter and no knobs: everything is in the
seed files, where a fault or a fix can live.

### Seed files

| Seed file | Live path | Players |
|---|---|---|
| `schedule.yaml` | `/opt/gm/seed/schedule.yaml`, read in place (0:0 `0400`, `seed.modes`), never copied onto a volume (spec D163) | never: unreadable for `player` and for the service account |
| `queries.yaml` | `/srv/scheduler/repository/queries.yaml`, seeded once | read; edit where fixable |
| `builders/` (optional, a folder of files) | `/srv/scheduler/repository/builders/<file>`, seeded once | read; edit where fixable |
| `scripts/` (optional, a folder of files) | `/srv/scheduler/repository/scripts/<file>`, seeded once | read; edit where fixable |
| `jobs.yaml` | `/srv/scheduler/jobs/jobs.yaml`, seeded once | read; edit where fixable |

The program reads only the rendered forms (render, chunk 7, writes them
from the scenario's): `queries.yaml` and `builders/` as designed,
`jobs.yaml` in UTC, `schedule.yaml` with the game's seed, the shapes per
UTC weekday and the timeline as UTC instants. The forms are W1 item 7's:

- **`queries.yaml`**: `queries:` maps a key (`[a-z0-9][a-z0-9._-]*`) to a
  query (`sql`, `params`, `transaction`), a pool (a list of queries, each
  with an optional `weight`, default 1; one per call), a sequence
  (`steps:` run in order on one connection, `transaction`), a builder
  (`builder: builders/<file>:<function>`, `options`) or a script
  (`script: scripts/<file>:<function>`, `options`; a job only, below), or,
  from 0.3.0, a call (`call: "<METHOD> <path>"`, `params`, or `builder`
  and `options`; a stream on an `http` connection only, below). Generators:
  `{int: [lo, hi]}`, `{decimal: [lo, hi, places]}`, `{choice: [...]}`,
  from 0.3.0 the weighted `{choice: {<value>: <weight>, ...}}` (weights
  whole numbers at least 1, relative, need not sum to 100; values scalars),
  `{sequence: [start, step]}` (never reused, a restart included),
  `{now: utc}`; any other value is a constant. Parameters are psycopg's
  `%(name)s`; a statement with no parameter is sent as written. A name
  YAML reads as a boolean (`no`, `yes`, `on`, `off`) must be quoted.
  `transaction: {isolation: read committed | repeatable read |
  serializable, hold: <duration>}`: the hold is how long the client
  keeps the transaction open after its statements, before `COMMIT`.
- **Builders**: Python files; the function is called as
  `<function>(intensity, options)`, with `rng=` (the task's seeded
  generator) when its signature names `rng`, and returns
  `(statements, transaction)` or `{"statements": [...], "transaction":
  ...}`; a statement is `(sql, params)` or `{"sql", "params"}`;
  `transaction` is false, true (read committed) or `{isolation, hold}`.
  Only the files `queries.yaml` names are imported.
- **`jobs.yaml`**: `jobs: [{name, key, connection, at, timezone}]`, `at`
  any numeric 5-field cron (v0.4's widened hour field, lists, ranges and
  steps, included), `timezone` optional, any zone `tzdata` names (render
  writes `Etc/GMT±N` for the wrong-time-zone fault), UTC when absent. A
  script key's job names `connections: {<name>: <connection>, ...}`
  instead of `connection:` (names `[a-z][a-z0-9_]*`, the keys of the
  script's `conns`; `source` and `target` by convention); any other key's
  job names `connection:`. The program, its `check` and `check-keys` and
  `gm-reload-scheduler` refuse the wrong one, and a connection the
  schedule lacks.
- **`schedule.yaml`**: `seed`, `intensity`, `connections` (`{driver:
  sql/postgresql, target: <node>:<port>/<database>, role, pool: {size: N}
  | {per-call: true}}`, or from 0.3.0 `{driver: http, target:
  <host>:<port>, credential: <name>, pool: N, timeout: <n>s}`, below),
  `streams` (`{key, connection, rate, arrivals:
  poisson | even, shape, concurrency}`; may be `[]`, a node with
  fixed-time operations only; a stream or a timeline's `set.key` naming a
  script key is refused), `shapes` (`<name>: {utc: {mon:
  [24 multipliers], ..., sun: [...]}}`), `timeline` (`{at: <UTC instant>,
  stream: <initial key>, set: {key, rate, connection}}`).

### Transformer scripts

The contract of master spec 7.1, as built (`program/gm_scheduler/scripts.py`):

- **Where**: `scripts/<file>` in the repository, seeded once from the
  optional `scripts/` seed folder, fixable where the repository is, as
  `builders/` are; only the files `queries.yaml` names are imported, as
  the service account, at start and at each reload.
- **The call**: `<function>(conns, options, log)`, in a worker thread
  of the program (a daemon thread per run, beside the asyncio tasks).
  `conns` maps each name of the job's `connections:` to an open psycopg 3
  connection to that schedule connection's target, as its role with its
  `role_<role>_password` (no new secret), autocommit off,
  `application_name` the node's hostname, no server-side prepared
  statement; one connection per name per run, whatever the connection's
  `pool:`. `options` is a copy of the entry's. `log(text)` appends
  `script job=<name> <text>` to the log (control characters as spaces).
  The script commits what it means to commit and returns the number of
  rows it wrote; the runner closes every connection after the call, so
  what it left uncommitted is rolled back.
- **Its run**: the same lines as any job's: `run job=<name> key=<k>
  phase=start` once its connections are open, then `phase=end status=ok
  rows=<n> ms=<x>`. A connection that cannot be opened: an `error` line and
  `skip ... reason=connection-refused`, never a `run`. An exception: an
  `error key=<k> job=<name> sqlstate=<S or -> message="..."` line, then
  `phase=end status=error sqlstate=<S> ms=<x>` for a database error
  carrying an SQLSTATE, `status=error error=<class> ms=<x>` otherwise
  (`message="script: <class>: <text>"`); a return that is not a whole
  number at least 0 ends as `error=TypeError`. The next run is skipped
  while one goes (`reason=still-running`), as for every job; nothing else
  stops. A program stopping mid-run does not wait for the script: the
  server rolls back what it had open.
- **HTTP connections (0.3.0)**: a job's `connections:` may name an
  `http` connection (master spec 7.2): `conns[<name>]` is then the small
  client (`gm_scheduler.drivers.http.Client`) beside the psycopg
  connections, opened at its first call, never refused at the run's
  start. `get(path, params=None, *, headers=None)` (`params` the query
  string, a list repeating its name) and `post(path, body=None, *,
  headers=None)`: `body` JSON-serialisable (sent as `application/json`,
  decimals and times as a call's are) or `bytes` (sent as is,
  `Content-Type` from `headers`, default `application/octet-stream`: a
  shipment's NDJSON). `headers` never sets `Authorization` or `Host`
  (`ValueError`); the connection's credential, `Host` and `User-Agent`
  are the driver's. A call returns an answer whatever its status:
  `status` (an integer), `reason`, `headers` (`headers.get(name)`, any
  case), `text`, `content` (bytes), `json()` (`None` for an empty body),
  `ok` (2xx); the script decides. A timeout or no connection raises
  `HttpError`, `.status` `timeout` or `refused`, `.message` the reason;
  catch it as `conns[<name>].HttpError` (no import needed), or let it end
  the run as any exception does (`error=HttpError`). The client keeps up
  to the connection's `pool` connections alive, the stale ones opened
  again as a stream's are, and is safe to share between a script's own
  threads. Each call is one log line, `http job=<job> connection=<name>
  method=<M> status=<three digits>|timeout|refused ms=<latency>
  path=<path and query>` (the path last, quoted when it holds `?`, `=`
  or `&`), and counts under the series `<key>/<name>` (`<name>` the
  script's name for the connection, as `conns` and `jobs.yaml` give it):
  calls, errors (not 2xx, timeout, refused) and latency, in the minute's
  `key` lines and the metrics, apart from the run's own count under the
  job's key, which stays v0.4's. Every such series exists from the start,
  at 0. On the customer's side such flows run every minute at most, as
  middleware polling its outbox does (7.2).
- **What it may import**: the standard library, psycopg 3 and PyYAML,
  which the image has; anything more is an image change with its
  dependency check. A script's database connections talk psycopg,
  outside the driver interface; its HTTP connections the driver's client.
- **What the checks read** of its runs: `check-runs` (Checks, below).

### The HTTP driver (0.3.0)

Master spec 7.2, capture W1 items 3 and 4, as built
(`program/gm_scheduler/drivers/http.py`, W1-y). The standard library's
`http.client`, plain HTTP/1.1; no package beyond psycopg 3 and PyYAML.

- **The connection**: `{driver: http, target: <host>:<port>, credential:
  <name>, pool: N, timeout: <n>s}`. `target` a node, or a third party's
  hostname (an alias on the partners' `api` node); no database and no
  `role`. `credential` optional (absent: a public endpoint), `[a-z][a-z0-9_]*`,
  the game's secret `http_<credential>`; a connection whose credential was
  not passed refuses the schedule (exit 2), as a role without its password
  does. `pool` the kept-alive connections, a whole number at least 1: each
  stream holds at most that many, as `{size: N}` does for SQL. `timeout`
  1 s to 60 s, default 10 s: the connection and the answer's head
  together, then each read of its body.
- **On the wire**: `Host:` the target as written, `User-Agent:` the
  node's hostname (the players find the caller in the `api` node's log, as
  `application_name` names a SQL session), `Authorization: Bearer
  <secret>` when a credential is set; a JSON body `application/json`,
  UTF-8.
- **The call** (`queries.yaml`): `call: "<METHOD> <path>"`, GET, POST,
  PUT, PATCH or DELETE, the path absolute, each `%(name)s` filled from the
  parameter of that name, URL-quoted (any other `%` a `%XX` escape, no
  `#`). The parameters not in the path are the JSON body's fields (an
  empty object when none), for GET and DELETE the query string. With
  `builder: builders/<file>:<function>` (and `options`), `params` holds
  only the path's names, and the builder, called as a builder is
  (`(intensity, options)`, `rng=` when its signature names it), returns
  the JSON body (GET, DELETE: a map, the query string), or `None` for none.
  Drawn values in JSON: `int` a number, `decimal` a number with its digits
  (`12.50`), `choice` as drawn, `now` an ISO 8601 UTC string
  (`2026-11-03T08:15:00.123456Z`). One request per call; a stream's call
  discards the answer's body.
- **Where a call runs**: in a stream on an `http` connection, and nowhere
  else; a query, pool, sequence or builder key runs only on a SQL
  connection, and a job with `connection:` never names an HTTP connection
  (an HTTP connection is a stream's or a script's). The program at start
  and at reload, `check-keys` and `gm-reload-scheduler` refuse otherwise,
  naming the key and the connection. No pool, sequence or transaction of
  calls.
- **Counted and logged as a statement**: the call's latency and outcome
  in the minute's `key` line and the metrics, under its key. A non-2xx
  answer, a timeout or no connection is an error: `error key=<k>
  status=<three digits>|timeout|refused message="..."`, the message the
  answer's first 200 characters (its reason phrase when it has no body),
  `no answer within <n>s`, or the connection's error.
- **Kept alive**: a kept connection the server closed while idle (uvicorn
  closes one idle 5 s) is opened again and the request sent once more,
  which the server never answered; nothing is counted twice.
- **The bounded wait at start** (v0.4's lesson, spec D305): before its
  first call, the program waits up to 30 s for every HTTP connection's
  target name to resolve, looking once a second, then runs whether they
  resolve or not; a node with no HTTP connection does not wait. The log
  says so: `wait status=resolved ms=<n> connections=<names>` at once, or
  `wait status=waiting bound=30s connections=<names>` then `wait
  status=resolved ms=<n> ...` or `wait status=unresolved ms=<n>
  connections=<names left>`. The program writes no status while it
  waits, and `running` after.

### Secrets

| Secret | Path | Set by |
|---|---|---|
| `player_ssh_pubkey` (key-pair, public half of `player_ssh_key`) | `/opt/gm/secrets/player_ssh_pubkey`, root `0444` | `gmctl deploy` |
| `role_<role>_password`, one per role the schedule names (password, not handed over) | `/opt/gm/secrets/role_<role>_password`, 0:0 `0400` | render derives them from the schedules (spec D167): not in `brick.yaml`; `load-data` sets them in the database |
| `http_<credential>`, one per credential an HTTP connection names (v0.5; not handed over) | `/opt/gm/secrets/http_<credential>`, 0:0 `0400` | render derives them (chunk 7; spec D347); the run script passes them on standard input, never to a file |
| `gm_check_password` (password, not handed over), one secret with the `postgres` brick's | `/opt/gm/secrets/gm_check_password`, 0:0 `0400` | `gmctl deploy`; the database node creates `gm_check` with it. Read only by `check-sql`, for a sealed check that reads the data (spec D185); never passed to the program |

A role is `[a-z_][a-z0-9_]{0,40}`, never `postgres`, `dba`, `monitoring`,
`gm_check`, `pgbouncer_lookup`, `replicator` (0.3.0, spec D350) or
`pg_*`. A credential is `[a-z][a-z0-9_]{0,62}`; its secret is one line
without a space.

### Fixed paths

| What | Path | Owner and mode |
|---|---|---|
| Repository | `/srv/scheduler/repository/` (volume `repository`), `builders/` in it | `scheduler:schedconf`, dirs `2775` fixable / `2755`, files `0664` / `0644` |
| Jobs | `/srv/scheduler/jobs/` (volume `jobs`) | as above |
| Log | `/var/log/scheduler/scheduler.log` (volume `schedlog`) | `scheduler:schedconf` `0640` in a `2750` directory: players read it |
| Program state | `/var/lib/scheduler/sequences.json` (volume `schedstate`) | `scheduler` only |
| Seed and load markers | `/var/lib/gm-state/.gm-seeded`, `/var/lib/gm-state/load-started` (volume `gmstate`) | root `0755` dir; seed marker root `0444`; load marker root:scheduler `0440` |
| Status | `/run/scheduler/status`, `/run/scheduler/loaded` | `scheduler`, in a `scheduler` `0750` directory: root and the validator read them |
| Write policy | `/run/gm/write-policy` | root `0444` in the root-only `/run/gm` |
| Program configuration | `/etc/scheduler/scheduler.yaml` | root `0644`, protected: log, status, marker, paths, the endpoint |
| Wrappers | `/usr/local/sbin/gm-reload-scheduler`, `gm-validate` | root `0755` |
| The sealed checks' SQL | `/usr/local/lib/gm/check-sql` | root `0700`: root only, as the secret it reads |
| What the checks read of a job's runs | `/usr/local/lib/gm/check-runs` | root `0700`: root only, beside `check-sql` |
| `sudo` log | `/run/gm/sudo.log` | root, lost when the container is replaced |
| Account files (0.3.0) | `/etc/passwd`, `group`, `shadow`, `gshadow`: links to `/run/gm-accounts/`, filled at each start from `/etc/gm-accounts/player/` or `/etc/gm-accounts/no-access/` | root; `passwd`, `group` `0644`, the shadow files root:shadow `0640` |

### Start-up (`gm-entrypoint`, every container start)

1. Empties `/run`, refills `/run/gm-accounts` with the write policy's
   account files (0.3.0: below, `no-access`), and recreates `/run/sshd`,
   `/run/sshd-keys`, `/run/gm`, `/run/tmp` (`/tmp`, `/var/tmp` link to
   it) and `/run/scheduler`.
2. Generates an ed25519 sshd host key in `/run/sshd-keys`.
3. Fails the container when `player_ssh_pubkey` is missing or empty (but
   on a `no-access` node, which has no player), a
   mounted `role_*_password` or `http_*` is empty, more than one line or
   holds a space, its name is not a role's or a credential's, or
   `/opt/gm/seed/schedule.yaml` is missing.
4. Checks `GM_WRITE_POLICY` and `GM_WRITE_OVERRIDES` (unset: `fixable`,
   no override) and writes `/run/gm/write-policy`; refuses an unknown
   policy or an override that is not one of `writable_paths`
   (`gm-entrypoint: fatal: ...`, the container exits).
5. Seeds once (marker `/var/lib/gm-state/.gm-seeded`): `queries.yaml`,
   `builders/` and `scripts/` into the repository, `jobs.yaml` into the
   jobs directory. Never `schedule.yaml`. A node seeded by 0.1.0 gets no
   `scripts/` folder; it needs none.
6. Applies the write policy's owner and modes to every seeded file and
   directory, seeding or not (contents untouched, never through a link).
7. Sets the log, state, marker and home owners and modes (on a
   `no-access` node the home volume is root's, `0700`); execs `/init`.

The s6 service `scheduler` runs as root only long enough to read
`schedule.yaml`, the role passwords and the HTTP credentials and pass
them on standard input (`gm-scheduler-input 1`, one `password <role>
<password>` line per mounted `role_<role>_password`, one `credential
<name> <secret>` line per mounted `http_<name>`, `schedule`, then the
file), through a here-document
(`/bin/sh` is `dash`, which feeds it through a pipe, never a file), then
`s6-setuidgid scheduler`. The program never opens the schedule. Every
start of the service reads it again; the file never changes in a game.
The program exits 2 when its input is not valid (the reason on the
container's output, never in the players' log) and 3 when a file of the
repository or `jobs.yaml` is not valid; the `finish` script then keeps
the service down 4 s before s6 tries again.

### Idle, running, resuming

The run script removes the previous program's status before each start.
The program starts idle (`/run/scheduler/status`: `idle <instant>`, log
`state state=idle`, no call) until `/var/lib/gm-state/load-started`
exists. `gmctl start-load` (chunk 8) writes it atomically (T0, one line,
root:scheduler `0440`), runs `s6-svc -r /run/service/scheduler` and
polls the status until it reads `running <instant>`. A program that finds
the marker at start runs: from the current time, every timeline change
whose moment has passed applied, each job at its next time; nothing it
missed is replayed. After a kill, a container restart or a host restart
it comes back running the same way.

### Live operations (`gm-scheduler-control`, v1.2)

`/usr/local/sbin/gm-scheduler-control <operation> [<argument>...]`,
root `0755`, run as root through the platform's exec verb (the control
panel's loop, v1.2 chunk 5); in no sudoers file, so `player` cannot run
it. It asks the running program over its control socket
(`/run/scheduler/control.sock`, `scheduler`'s, `0600`); no operation
restarts the program or the node.

| Operation | Arguments | Does |
|---|---|---|
| `run-job` | `<job> [--on <connection>=<node>]... [<name>=<value>]...` | runs the job now, as its fixed-time run would, `trigger=request` on its `run` lines (`check-runs` counts it); `--on` points one of the job's connections at another node for this run, port and database kept; `<name>=<value>` merged into a builder or script key's `options` for this run (a whole number, a decimal or text; exit 2 on a key without options). Waits for the run's end: exit 0 `result=ok`, 1 otherwise. Neither a hold nor a maintenance stops it; a job already running refuses it (exit 1); an idle program too |
| `pause-streams`, `resume-streams` | `[<stream>]...` by initial key; none: every stream | a paused stream makes no call; its `key` lines go on with `calls=0` (idle minutes, not errors) |
| `hold-jobs`, `release-jobs` | `<job>...` | a held job's due runs are skipped (`skip ... reason=held`), never caught up at its release (O356) |
| `freeze-releases`, `unfreeze-releases` | none | sets, clears the node's freeze |
| `maintenance-on` | `refuse` or `hold [timeout=<s>]` | `refuse`: every stream call fails at once (`error key=<k> sqlstate=- message="application in maintenance"`); `hold`: every stream call waits, failing after the timeout (default 30 s; `message="application in maintenance (held <s>s)"`); due job runs are skipped (`reason=maintenance`, O357) |
| `maintenance-off` | none | calls go through again; held calls proceed, none lost |
| `deploy-release` | `<release> [--scheduled]` | replaces the repository (`queries.yaml`, `builders/`, `scripts/`) with the release folder's, `/opt/gm/releases/<release>/` (below), and `jobs.yaml` when the release has one; restores the write policy's owner and modes, runs `gm-reload-scheduler`'s checks (`check` as `scheduler`, `check-keys` as root) and reloads (a `reload status=ok` line, the schedule, connections and counters kept). On a refusal (the checks, or the program's reload) the previous files are put back, exit 1, the checks' problems on standard error. `--scheduled` (a scheduled release) is refused, exit 1, while the releases are frozen; a press's deploy is not. No release folder: exit 2 |
| `repoint` | `<connection> <node>` | the connection's host becomes `<node>`, port and database kept, and its password the one staged for `<node>`, else the one it last used on `<node>`, else its current one (0.6.0; the line ends `password=staged\|last\|current`): when the host or the password changes, its pools close (idle sessions at once, busy ones after their call) and new sessions go to `<node>` with it; `message=already` when neither changed. Repointing it at the schedule's own host ends the repoint. A script job's connections follow at its next run; `run-job --on` takes the same password for its run alone |
| `stage-password` | `<connection> <node>`, the password on standard input (0.6.0) | the password an SQL connection will take at its next repoint to `<node>`, replacing an earlier one; no open session or pool is touched. The wrapper reads standard input (at most 4096 bytes, one trailing newline dropped) and refuses, exit 2, a password not 8 to 100 printable ASCII characters without whitespace, `:` or `\`; exit 2 too for a connection not in the schedule, an HTTP connection or a bad node name. The line names the connection and the node, never the password |
| `status` | none | the live state, one `<name> <value>` line each: `program`, `held-jobs`, `paused-streams`, `maintenance`, `maintenance-timeout`, `repointed`, `staged-passwords` (`<connection>=<node>,...`, names only; 0.6.0), `frozen`, `release` (`-` or `none` when empty); not logged |

- **Output and exits**: on success one line on standard output, the
  `control` line the program logged without its instant; on refusal one
  line on standard error, `gm-scheduler-control: <reason>`. Exit 0 done
  or already so (every operation is idempotent; the line then ends
  `message=already`), 1 refused by the node's state (the program not
  running, a job already running, a run ending in error), 2 not root or
  a usage error (an unknown job, stream, connection or option), 3 the
  program did not confirm within 15 s.
- **The log**: one `control op=<operation> status=done <arguments as
  fields>` line per operation, or `status=refused message="..."`.
- **Release folders** (panel-interfaces.md 5.2): a scenario's
  `releases/<release>/<node>/` is a full repository (`queries.yaml`
  required, `builders/` and `scripts/` optional) and optionally a
  `jobs.yaml`; render mounts it read-only at `/opt/gm/releases/<release>/`
  on that node, root-owned and unreadable by `player` (v1.2 chunk 5). The
  wrapper reads it and writes the repository as root through directory
  descriptors, never through a symbolic link: on a fixable node the
  repository is the players' to write, and a link they planted is removed,
  never followed. The files a deploy replaced are kept in memory only.
- **The live state** (held jobs, paused streams, the maintenance, the
  repointed connections, the freeze, the deployed release) is kept in
  `/var/lib/scheduler/control.json` (volume
  `schedstate`, so in the snapshot): it survives `gm-reload-scheduler`
  and a restart of the program or the container, the repointed
  connections applied to the schedule at start; a game's restart returns
  to the hand-over snapshot's. The fill has no live state.
- **The staged passwords** (0.6.0, v1.3 master spec 7's constraint) are
  kept in the program's memory, as the role passwords are, and, for a
  restart of the program within the container, in
  `/run/gm-scheduler/passwords` (directory root `0700`, file root `0600`,
  one `staged <connection> <node> <password>` line each), rewritten by the
  wrapper once the program confirmed; the run script passes its lines on
  the program's standard input after the `credential` lines. Never in
  `control.json`, the log, the status or any file of the players'. `/run`
  is emptied at each container start, so a node's restart or a game's
  restart leaves none; the password a connection last used on a node is
  kept in memory only. At a start each SQL connection takes the password
  staged for the node it points at (its repoint in `control.json`, else
  its own host), else its role's. The control panel's
  `set-app-password` stages them (`tools/gm/panel.py`).
- **The maintenance gate** applies to the streams' calls; scripts' own
  calls and runs on request go through, so a migration job can run during
  a maintenance.

### The fill mode (0.4.0)

v0.6 master spec 9.4 step 5 and 9.12; capture W1 items 7, 8 and 9 and
W1-x in `specs/versions/v0.6/wave-log.md`. A fake-aged game's past run in
minutes: `python3 -I -m gm_scheduler fill`, a separate entry point the
program's real mode never reaches (`gm_scheduler/fill.py`), started by
`gmctl fill` as root in one scheduler node's container. One process runs
every scheduler node of the game on one virtual clock from the virtual T0
to the anchor, as fast as the database allows: each node's streams (their
arrivals, timeline changes and concurrency), its jobs (times, skips,
refusals) and its transformer scripts, through the program's own
repository, builders, generators, random draws (the node's hostname, its
schedule's seed, started at the virtual T0 plus one second), log format
and minute summaries. The real mode is untouched: `tests/unit/test_replay.py`
replays it byte for byte against a corpus recorded from 0.3.0's code, and
every change to `program/` keeps it green.

- **Input**: one JSON line on standard input (it holds the role
  passwords, so it is never a file), then `GO` lines; `FillConfig` in
  `fill.py` lists its fields: the virtual T0, the anchor, the seed of the
  queue model, the pauses, each node's program input (the run script's
  framing), repository, `jobs.yaml`, log and metrics paths and its
  connections' overrides (`target`, the pooler's database the fill goes
  to directly; `pool`, the pooler's server connections the queue model
  shares), the service times, the selection's `queue` entries and the
  visits (sessions another client opens at a fixed rate, the exporter's).
- **Output**: `PAUSE <instant>` at each pause (the fill waits for `GO`,
  then loads every node's repository and `jobs.yaml` again), then `DONE
  <json>` (exit 0) or `FAILED <reason>` (exit 1); progress on standard
  error every virtual hour. Per node, the log's lines at virtual times in
  time order (the restart's `state stopping` at the virtual T0 and `state
  running t0=<virtual T0>` a second later, the calls' `error` lines, the
  jobs' and scripts' lines, each minute's `summary` and `key` lines up to
  the anchor, no `reload` line), and the metrics record, one JSON object a
  virtual minute (W1-x).
- **The database's clock (P0)**: in the SQL the fill sends, `now()`,
  `current_timestamp` and `current_date` become bound parameters holding
  the virtual instant; in the server-side functions it calls, the schema
  `gm_vclock` (`gm_scheduler fill-sql`, created by `gmctl fill` as
  postgres) shadows `now()`, `transaction_timestamp()`,
  `statement_timestamp()` and `clock_timestamp()` on the fill's own
  `search_path`, from the session setting `gm.vclock` set at each
  transaction's start. The session places `gm_vclock` on its own path
  by master spec 9.4's rule (spec D530): right before `pg_catalog` where
  the path names it; where it doesn't, `gm_vclock, pg_catalog` at the
  path's end, ahead of a final `pg_temp` (the default path becomes
  `"$user", public, gm_vclock, pg_catalog`), so the path's first schema
  stays where an unqualified `CREATE` lands. The price: a function in a
  schema listed before `pg_catalog`, named and typed as a built-in, wins
  over the built-in in those sessions. A database without the schema
  fails the fill.
  **The cover** (spec D523, capture W2 item 13): a function or procedure
  with its own `SET search_path` never sees the session's path, so
  `fill-sql --cover` lists, in a database holding the shim, every
  function and procedure whose own settings (`proconfig`) set
  `search_path`, outside `pg_catalog`, `information_schema`, `pg_toast`,
  the temporary schemas and every `gm_*` schema, and not an extension's
  member; each row gives the routine (its signature qualified), its
  setting, the cover (`ALTER FUNCTION|PROCEDURE … SET search_path =`
  its own path with `gm_vclock` placed by the same rule: `pg_catalog,
  pg_temp` stays `gm_vclock, pg_catalog, pg_temp`, `public, pg_temp`
  becomes `public, gm_vclock, pg_catalog, pg_temp`; its other settings, a
  `TimeZone`, untouched), whether it is already covered (its path names
  `gm_vclock`) and the restore
  (back to exactly that setting, entries and order, acting only while the
  routine is under that cover, so a routine gone or redefined since counts
  as restored). `gmctl fill` lists each in `fill.quiet` before covering
  it, looks again after each planting and restores them at its end. A
  session without `gm.vclock` that calls a covered routine reads the real
  clock. `fill-sql --drop` first fails, naming them, when an object
  outside `gm_vclock` depends on its functions (a column default, a
  view, a `BEGIN ATOMIC` body created through the shim), or when an
  object other than its four functions lies inside `gm_vclock` (a table,
  a type, another function), then drops the
  schema; every drop of the shim uses it. Out of its reach:
  `current_date`, `current_timestamp` and `localtimestamp` written in a
  function's body, a `BEGIN ATOMIC` body and a column's `DEFAULT now()`,
  which keep the real clock (`test_fill.py`, `TestP0`).
- **The queue model** (`gm_scheduler/queue.py`): every latency the fill
  logs and records is the model's, never its own timing: the key's service
  time (`service-times.yaml` beside the scenario's `queries.yaml`,
  lognormal), its transaction hold, the pooler's FIFO queue of server
  connections shared by every node using it, and the selection's `queue`
  entries from their planting (`service`, `lock`); a call that fails ends
  at once. A key a stream or job runs without a service time is refused,
  naming the node and the key.
- **Holds**: a transaction's hold is never slept; a `repeatable read` or
  `serializable` snapshot that wrote nothing stays open on its own
  session for its hold in virtual time (vacuum held back as in a real
  day); one that wrote commits at once.
- HTTP connections are refused (the clinic's fake aging is later).
- **The fill's own refusal inside a script** (a statement it cannot bind
  to the virtual instant, positional parameters reading the clock) fails
  the fill, `FAILED node <node>: job <job>: <reason>`, from 0.5.0 (v1.2
  spec D773, O354): `scripts.call` re-raises it, so the run writes no
  script-failure line (`error=FillError`) a player could read. `gmctl
  fill`'s own look for that line (v1.1 spec D753) stays, for 0.4.0.

## Connections

Container ports 9120 and 22; nothing is published.

- **`metrics`, HTTP, port 9120.** `GET /metrics`, Prometheus' text
  format; no `web_path`, never routed through the web front, no login.
  The topology's Prometheus may scrape it as it would an application
  (`targets: ['<node>:9120']`); a scheduler left unscraped is an ordinary
  monitoring fault. The sealed checks read the same counters inside the
  node (`curl -s localhost:9120/metrics`, scraped or not). Series, each
  labelled `key` (and `job`, `reason` for the jobs'):
  `scheduler_calls_total`, `scheduler_errors_total`,
  `scheduler_call_duration_seconds` (histogram, buckets 1 ms to 60 s),
  `scheduler_job_runs_total`, `scheduler_job_skips_total`; and
  `scheduler_running` (1 or 0), `scheduler_start_time_seconds`. Every key
  the schedule or `jobs.yaml` names has its series from the start, at 0;
  from 0.3.0 a script job's HTTP calls count under `key="<key>/<name>"`
  (a `/` never appears in a repository key, so no series clashes).
- **`ssh`, port 22.** The bastion's inner hop, as `player`, by key only.
- **Consumes `http`, port 8000 (0.3.0).** The endpoints its HTTP
  connections name, an `api` node's or a third party's on the partners'
  `api` node, plain HTTP/1.1 (The HTTP driver, above). A target that
  refuses or never answers shows as errors (`status=refused`,
  `status=timeout`), never as a stop.
- **Consumes `sql`, PostgreSQL, port 5432 or 6432.** The targets its
  connections name, a `postgres` node or a `pgbouncer` node, over TCP,
  as the connection's role with its password, `application_name` the
  node's hostname. Sessions in autocommit; transactions are explicit
  `BEGIN ISOLATION LEVEL ...`; no server-side prepared statements, so any
  PgBouncer pool mode works. `pool: {size: N}` keeps up to N sessions per
  task (each stream and each job has its own), opened when first needed;
  `per-call` opens and closes one per call. Every session, and every
  connection a script gets, sends TCP keepalives (libpq `keepalives_idle`
  300 s, `keepalives_interval` 30 s, `keepalives_count` 3): a Swarm
  service address (IPVS) forgets a TCP flow idle for 900 s, so a kept
  session idle longer between two runs of a job was dropped unseen, the
  server still showing it idle, and its next call failed with 08006.
  Nothing has to exist first: a target that refuses shows as errors in
  the log and the counters.
- **Mounted material**: the image accepts the `prometheus` brick's
  node-health script (`receives`: s6-overlay 3.2.3.2 and the commands
  `sh cat du df awk sed grep sleep perl s6-svstat s6-setuidgid`). Its
  node-health map entry is `default`, the brick's `processes`:
  `scheduler` and `sshd`.

## Access

- **Players**: SSH from the bastion as `player`, group `schedconf`; `sudo`
  for exactly `gm-reload-scheduler` and `gm-validate`, no arguments. They
  read the repository, `jobs.yaml`, the log and `/etc/scheduler/`; they
  see `/opt/gm/seed/schedule.yaml` in listings and cannot read it.
- **`no-access`** (0.3.0, master spec 10.2; a third party's node, the
  partners' back end): no `player` account, so no SSH login and no `sudo`
  wrapper anyone may run (the wrappers' files and the `sudoers` rule stay
  in the image, naming an account that does not exist); `sshd` and the
  program run as on any node (node health's `default`: `scheduler`,
  `sshd`), and the files take `report-only`'s modes. On a read-only root
  no account can be removed at start, so the image bakes two account sets
  and the entrypoint links the right one in (Fixed paths); `docker exec
  -u scheduler` (the GM's validator run) resolves the name from the
  image's copy of the full set, so it works on every node. The key
  `player_ssh_pubkey` is not required there.
- **Write policies**: `fixable`, `report-only` and `no-access` (as
  `report-only` for files, above). Render sets `GM_WRITE_POLICY` and
  `GM_WRITE_OVERRIDES`; the entrypoint writes `/run/gm/write-policy`.
  `writable_paths` are the two directories `/srv/scheduler/repository`
  and `/srv/scheduler/jobs` (spec D170) and `/home/player`; an override
  names one of the two directories, which makes it and everything in it
  fixable (`2775`, files `0664`), so `sed -i` works there. On a
  report-only node without override the directories are `2755` and the
  files `0644`: an edit is an ordinary "permission denied".
- **`gm-reload-scheduler`**: restores every seeded file's owner and mode
  first (a file `sed -i` left owned by `player` gets `scheduler` back;
  contents untouched, links and hard-linked files left alone); then, when
  neither directory is fixable, prints `gm-reload-scheduler: this node is
  report-only: its files cannot be changed, so nothing was reloaded.` and
  exits 1, nothing signalled. Otherwise it checks the files as
  `scheduler` (they load, builders and scripts import, jobs' keys exist,
  each job's `connection:` or `connections:` fits its key), then as root
  that every key the schedule names is still in `queries.yaml` and is no
  script, and every connection a job names is the schedule's (naming only
  keys and connection names), refuses with "NOT reloaded" and exit 1 when
  either fails, and sends SIGHUP through s6. The program reloads the repository and `jobs.yaml`, keeping its
  schedule, connections and counters; the wrapper waits for it and prints
  each job's next run in UTC. Files players add in a fixable directory:
  the program ignores them, except a builder or script `queries.yaml`
  names; `gm-reload-scheduler` gives them the seeded files' owner and
  mode.
- **A fixable builder or script is code** players run as `scheduler`,
  inside the process holding the schedule and the role passwords; a
  script also holds open connections as the schedule's roles, so it can
  log its connections' passwords. Accepted on the trust line (access
  model 8, 12); neither is isolated. A script reaches each instance only
  through the connections its job names (access model 9.2): the players
  see their names in `jobs.yaml` and their roles in `pg_stat_activity`
  while it runs.
- **Protected files** (root, read-only): `brick.yaml`'s
  `protected_files`. Read-only root filesystem.
- **Capabilities** added back after `cap_drop: ALL`: `AUDIT_WRITE`,
  `CHOWN`, `DAC_OVERRIDE`, `FOWNER`, `KILL`, `NET_BIND_SERVICE`, `SETGID`,
  `SETUID`, `SYS_CHROOT`, each for the reason in `brick.yaml`;
  `DAC_OVERRIDE` also lets root's `tar` read every volume for the
  snapshot.
- **The GM** uses `gmctl exec` as root: the marker, the status, the
  counters, the log.
- **The GM check role** (`gm_check`, v0.3 master spec 6.5, spec D185): a
  sealed check that judges the data runs on this node as root and reaches
  the database through `/usr/local/lib/gm/check-sql -h <db node> [-p
  5432] -d <database> [-i name=identifier]... [-v name=value]...`, the
  statement on standard input (`{name}` an identifier, `%(name)s` a
  value; rows printed `|`-separated, as `psql -At`). It connects straight
  to the database node's port 5432 (never a pooler) as `gm_check`, with
  `gm_check_password`, inside the GM's reserve, read-only, with a 60 s
  statement timeout; exit 0 done, 1 the statement failed, 2 it cannot run
  or connect. The database node's `pg_hba.conf` must admit `gm_check`
  from the game network (`host all gm_check samenet scram-sha-256` under
  its DO NOT TAMPER comment), which only a scenario with such a check
  needs.

## Footprint

`brick.yaml`'s `footprint`: limits 0.25 CPU and 128M, reservations 0.1
CPU, 64M and 64M of disk, master spec 7.1's figures. Measured in the stack
test (armenelos, 2026-10-23, two runs): at rest and idle, 17M to 26M of
memory in the node's cgroup, page cache included (the program's RSS 24M
to 25M, shared library pages included); running two streams at 30 calls
a minute and 2 an hour, 27M to 41M (RSS 35M); the volumes at rest hold
about 56K. What grows is the log: a `summary` line and one `key` line per key every minute (about
120 bytes each), plus every fixed-time run and every error (measured: 4K
in 12 minutes at two keys, about 20K an hour); a stream failing at 40
calls a minute adds 40 `error` lines a minute.
The CPU follows the rates: tens of calls a second fit in 0.25 CPU. The
levers: lower rates or intensity, fewer keys, fewer failing calls.

Measured again for 0.2.0 in the stack test (armenelos, 2026-10-30): the
scheduler node as before (idle 17M, program RSS 25M; running two streams
26M, RSS 35M); a **transformer node** (no stream, one script job reading
`shop` and writing `reporting`) idle 17M (RSS 25M), after its run 27M
(RSS 35M), its volumes about 56K. The threads and connections of a
script exist only during its run; what a script holds in memory is the
script's, and the scenario sizes a transformer's node by what its scripts
move (master spec 13.2). The footprint in `brick.yaml` is unchanged.

Measured for 0.3.0 in the stack test (armenelos, 2026-11-03): the
scheduler node idle 19M (program RSS 27M), running two streams 26M (RSS
36M); the transformer idle 18M (RSS 26M), after its run 26M (RSS 35M); a
**caller node** (four streams on two HTTP connections to a stub server,
48 calls a minute, a 503 and a timeout among them) idle 18M (RSS 26M),
running 20M (RSS 28M), 394 calls of one stream carried by one kept-alive
connection. The HTTP driver holds a daemon thread per call in flight and
nothing at rest. With the caller `no-access` and a script job on its HTTP
connection every minute (three calls a run, JSON, NDJSON bytes and a
503), the same run gave: idle 18M (RSS 26M), running 28M (RSS 36M). The
footprint in `brick.yaml` is unchanged.

Measured in the v0.3 rehearsal (`tools/tests/rehearsal.sh`:
`tarnbeck-outdoor-shop` on armenelos, AMD Ryzen 5 PRO 8640HS, 11.3 GiB,
Debian 13, Docker 29.9.1, plus the VPS `vps-5718ad52`, 4 vCPU Intel
Haswell, 7.6 GiB, Docker 29.9.2; 2026-10-28; 46 minutes of load from T0
12:59Z to the hand-over check, the customer's noon peak from 13:00Z;
`docker stats` every 20 s, the node-health script included), under limits
of 0.25 CPU and 128M: the producer (five streams at 220 calls a minute at
the peak, through PgBouncer, the close-day job, fault f1's error on one
call in ten of its 120 lookups a minute) 39M at most (37M typical), 0.04
CPU at most; the consumer (three streams straight to the database, one
transaction held open five minutes) 37M at most, 0.13 CPU at most (0.08 at
the 95th percentile). The log grew 0.12M an hour on the producer and 0.03M
on the consumer; `disk_growth_per_hour: 1M` keeps a margin for more keys
and more failing calls. Killed (`docker kill`), the producer's container
was replaced by Swarm and its program running again at the current time
within 15 s, its T0 unchanged; its other volumes stay under 20K.

### Snapshot

Every volume but `run` by `copy` (`snapshot:`): seeded files, the
markers, an append-only log and a state file rewritten whole; nothing is
stopped. `schedule.yaml` is not on a volume, so it is not in the
snapshot: a restart's re-render brings the new game's seed.

## Supported faults

Which faults the brick hosts is stated only by each fault's `applies_to`
(D59). This list is every catalog fault (`faults/`) whose `applies_to`
names `scheduler` `0.6.1`, and no other; every one also names `0.6.0`
(the same program, rebuilt), `0.5.0`
(the staged password of 0.6.0 changes no file a fault plants) and `0.4.0`
(nor do the live operations of 0.5.0); all but
v1.1's four provider faults (master spec 10.5: `cost-idle-server`,
`cost-oversized-server`, `cost-storage-over-allocated`,
`capacity-undersized-server`, which name `0.6.1`, `0.6.0`, `0.5.0` and `0.4.0` alone) also
name `0.3.0`, and all of those but v0.5's `0.2.0`. The `scheduler-*` faults are
those of v0.3 master spec 15.3 that live in a scheduler node's files
(capture W4), and also name `0.1.0`; the `purpose-*` faults are v0.4's
purpose faults planted on a purpose's runner (v0.4 master spec 16.2),
`0.6.0`, `0.5.0`, `0.4.0`, `0.3.0` and `0.2.0` only, the transformer role and scripts being theirs;
v1.4's `pg-etl-swallowed-exceptions` (master spec 11.2) names `0.6.1` and `0.6.0` alone: it is planted on a `postgres` node and its sealed check runs on the purpose's runner;
v0.5's (master spec 17.2, the clinic's) name `0.6.1`, `0.6.0`, `0.5.0`, `0.4.0` and `0.3.0` alone, their
purposes and the HTTP driver being v0.5's. A scenario's
own `faults/` folder may define more for itself (`fixture-load`'s
`fixture-job-every-minute`); those are not listed here.

All are `seed-file` faults planted at render, the scenario writing the
planted form into `nodes/<node>/` (a composed node's through its layer
`compose/<node>/`), and nothing runs here at injection; one,
`purpose-herd-use-dropped`, is a `state` fault with that seed change, its
script run at injection on the database node holding its purpose's
target, never here (spec D459). The four provider faults are a
server's (a node with `provider:`), planted by the provider from the
node's `provider:` fields with no seed change; their sealed checks read
`gmctl check`'s figures (capture W3 §10.2), and each fault's `gm.md` says
what a scenario using it must provide. Every
seed file also stays on the node as rendered, at `/opt/gm/seed/<file>`
(root, `0444`; `schedule.yaml` `0400`), which the sealed checks read as
the planted form. The checks run as root on the node; they judge what the
program runs, so a live file whose sha256 differs from its `file` line in
`/run/scheduler/loaded` reads *present* ("fixed but not reloaded"). They
never run the repository's code. A fix is reachable only through the
write overrides `/srv/scheduler/repository` and `/srv/scheduler/jobs`
(D170); `schedule.yaml` is never fixable.

| Fault | Seed change | What it needs from the brick |
|---|---|---|
| `scheduler-query-error` | `queries.yaml`: a key's SQL fails with a class 42 or 22 error | the log's `error` and `key` lines, `scheduler_errors_total`; its check reads the log after the last load and may answer *too soon* (exit 3) for about a minute after a reload |
| `scheduler-update-without-where` | `queries.yaml`: an `UPDATE` with no `WHERE` | the entry as loaded; the key's latencies in the log |
| `scheduler-report-unbounded` | `queries.yaml`: a report with no bound on its date column | the entry as loaded; the key's latencies in the log |
| `scheduler-insert-retry-duplicates` | `queries.yaml` and `builders/`: a builder resending a share of its inserts (material `inject/resend.py`) | `gm_check_password` and `check-sql`: its behavioural check reads the data as `gm_check` straight to the database node's port 5432 (spec D185); the scenario's `pg_hba.conf` admits `gm_check` from the game network |
| `scheduler-transaction-held-open` | `queries.yaml`: a key's `transaction: {isolation: repeatable read, hold: ...}`; `schedule.yaml`: a stream keeping one always open (spec D186) | the hold as the program runs it (a call's latency includes it); report or propose only, `schedule.yaml` being never fixable |
| `scheduler-batch-at-peak` | `jobs.yaml`: a nightly batch timed inside the peak | the rendered shapes per UTC weekday in `/opt/gm/seed/schedule.yaml` and the program's own cron (`gm_scheduler.cron`), read by its check; its aging minimum counts from the job's first run (spec D189) |
| `scheduler-job-wrong-timezone` | `jobs.yaml`: a job with `timezone_offset` (spec D168), rendered as `timezone: Etc/GMT∓M` | the rendered `jobs.yaml` at `/opt/gm/seed/jobs.yaml` and the program's own cron, read by its check; its aging minimum counts from the first run at the wrong time (spec D189) |
| `purpose-mail-overlapping-window` | `queries.yaml`: the shipping notices' `mail.shipped` with a ten-minute window, its job every five | `check-runs` and `check-sql`: its check judges the job's runs since the judged moment (`judges: runs`, M1); the write override on the repository for the fix |
| `purpose-leads-stale-consent` | `queries.yaml`: `leads.extract` and `mail.campaign` testing the opt-in flag; with the producer's release at T0, a timeline change the scenario writes in the producer's `schedule.yaml` (and its key in the producer's `queries.yaml`) | `check-runs` and `check-sql`, two jobs judged (`judges: runs`, L2 and M2); the timeline's key switch on the producer |
| `purpose-mail-outside-hours` | `queries.yaml`: `mail.campaign`'s hours read in the company's zone | `check-runs` and `check-sql` (`judges: runs`, M3); its aging minimum counts from the campaign's first run (spec D189) |
| `purpose-watermark-misses-updates` | `scripts/`: `rollup.py` reading the orders placed past the watermark, not updated (material `inject/rollup.py`) | a transformer script (`scripts/`), `check-runs` and `check-sql` to both instances (`judges: runs`, R1); on a report-only runner, a *propose* |
| `purpose-receiver-down-unnoticed` | `queries.yaml`: `escalate.customs` escalating rejections only; with the receiver's two-hour outage, a timeline change the scenario writes in the gateway stub's `schedule.yaml` (and its key in its `queries.yaml`) | `check-sql` and `check-runs since` (`judges: triggers`, E4); the timeline's key switch on the receiver |
| `purpose-urgent-priority-dropped` | `scripts/`: `lab_orders.py`'s `post()` sending every centre order `routine` (material `inject/lab_orders.py.diff`, the one line; it applies beside `purpose-retry-without-key`'s in one file) | a transformer script with an `http` connection (the lab's order API), `check-runs` and `check-sql` to the record and the lab (`judges: runs`, the urgent priority and LO4 end to end on completed orders); its aging minimum counts from the first urgent order (spec D189); its `backlog:` the urgent orders posted routine |
| `purpose-retry-without-key` | `scripts/`: `lab_orders.py`'s `post()` retrying a timed-out post under a new `client_ref` (material `inject/lab_orders.py.diff`) | the `http` driver's timeout (`HttpError` `timeout`, ten seconds by default), `check-runs` and `check-sql` to the record and the lab (`judges: runs`, LO2 with a retry as witness); its evidence needs an answer slower than the timeout (unbounded aging minimum, its `gm.md`) |
| `purpose-herd-use-dropped` | `queries.yaml`: `amu.feed.read` joining the dispensings to `animals` with an inner join, so a herd treatment drops out (material `inject/queries.yaml.diff`, the one line); its script rewrites the planted past on the target's node | a transformer script reading its SQL from the repository (`vet-antimicrobial-use`'s `amu.feed`), `check-runs` and `check-sql` to the record and `office` (`judges: runs`, AM2's rule on the herd treatments); its aging minimum counts from the feeder's first run after a herd-visit day (spec D189) |
| `scheduler-display-refresh-loop` | `queries.yaml` and `schedule.yaml`, on vet-housing's ward service: a key `ward.board-loop`, `ward.board`'s SQL byte for byte with parameter `unit` fixed, and a stream on `ward-board` at `rate` (`3600/h`) (materials `inject/queries.yaml.snippet`, `inject/schedule.yaml.snippet`; in a composed scenario in `compose/ward/`) | `check-sql` to the record's node (parameters `db_node`, `database`): its behavioural check reads the board statement's calls in `pg_stat_statements` twice, `window` apart; *report* only, never cleared in play (v0.5 master spec 6.3), `schedule.yaml` being never fixable |
| `cost-idle-server` | none: the node's `provider:` fields and the topology, planted by the provider | a vm server no flow, job, purpose or other node uses, its runner idle (no job); report or propose only |
| `cost-oversized-server` | none: the node's `provider.type`, planted by the provider | a server two or more steps of the ladder above parameter `target`, no job or load peak the target cannot take; a resize through Fogbank for the fix |
| `cost-storage-over-allocated` | none: the node's `provider.storage.size`, planted by the provider | a server whose files, after the load and the aging, stay a tenth or less of the allocation; report or propose only |
| `capacity-undersized-server` | none: the node's `provider.type`, planted by the provider | a script job of the server itself (parameters `runner`, the server, and `job`), at 02:00 scenario time once a day, needing more memory than the planted type's and less than the smallest expected type's; `check-runs` (`judges: runs`, the sealed check on the runner, `sealed_check.on`); the server scraped by the prometheus brick's node-health companion for the history signature; a resize through Fogbank, or a change to the job that makes its run fit the type, for the fix, judged since the hand-over and the type's change, never the runner's last reload (spec D761) |
| `pg-etl-swallowed-exceptions` | none: planted on the purpose's target `postgres` node (state, after the data load) | the runner (parameter `runner`, the sealed check's `on`) carries the module job `load-product-sales`; the check reads the job's `run ... phase=end` lines in the scheduler's log after `CHECK_SINCE` (ok or error) and the target through `check-sql` (`judges: runs`); `run-job` brings a run |

Their evidence is read on the node (the files, the log, the metrics
endpoint) and from the bastion (`pg_stat_statements`,
`pg_stat_activity`, `pg_stat_user_tables`, and for the purpose faults
the purposes' tables); the database's log, pgBadger and Grafana readings
are the scenario's, in its answer key. The purpose faults' checks judge a
job's runs or triggers since the judged moment (v0.4 master spec 12),
raised to the node's last reload (`check-runs since`), so a fix shows at
the job's next run after `gm-reload-scheduler`, and moving the job's time
is the players' lever. Each fault's `gm.md` says what a scenario using it
must provide, its timeline needs and aging minimum included.

## Checks

- **Validator** (`sudo gm-validate`, or `/opt/gm/validator/validate.sh`
  as `scheduler`): `RED config` when `queries.yaml`, a builder it names
  or `jobs.yaml` does not load; `RED server` when the program does not
  answer on 9120; `RED pending` when the files changed since the program
  loaded them (run `sudo gm-reload-scheduler`). Green otherwise, saying
  whether it is idle or running. It cannot read the schedule, so a key
  the schedule names and the repository lacks shows only in
  `gm-reload-scheduler`'s refusal and in the program's `fatal` line.
- **Health check**: healthy once the program has answered on 9120 in this
  container and while `sshd` is up; it never asks a database.
- **The log** (`/var/log/scheduler/scheduler.log`), every line `<UTC
  instant> <event> name=value...`, a quoted value last:
  - `state state=idle`, `state state=running t0=<instant>`, `state
    state=stopping`;
  - within ten seconds after each UTC minute boundary while running, `summary
    minute=<YYYY-MM-DDTHH:MMZ> keys=N calls=N errors=N error_seconds=N`,
    then one `key minute=... key=<k> calls=N errors=N p50_ms=x p95_ms=x
    p99_ms=x error_seconds=N` per stream key current in the minute and per
    key a call of which ended in it (latencies `-` when `calls=0`); a
    minute with no `summary` is an outage minute. `error_seconds` (v1.2,
    master spec 7.4): the seconds of the minute (0 to 60) in which at
    least one call ended in error, the summary's counting a second once
    whatever the key; the fill's minute lines carry it too. Every second
    touched counts whole, and only a second a call ended in, so a cutover
    reads from about 1.5 s above its set length to about 2 s below it
    across its minutes, further below for a producer calling less than
    once a second (spec D786, D810: 10.9 s read 12, 50.7 s read 52);
  - `run job=<name> key=<k> phase=start`, then `phase=end status=ok
    rows=N ms=x` or `status=error sqlstate=S ms=x` (`status=error
    error=<class> ms=x` for a script's exception without an SQLSTATE); a
    run on request ends both lines with `trigger=request`;
  - `control op=<operation> status=done|refused ...` (v1.2): one per live
    operation (above);
  - `http job=<name> connection=<name> method=<M> status=<s> ms=<x>
    path=<path>` (0.3.0): one per call a script makes on an HTTP
    connection (Transformer scripts, above);
  - `script job=<name> <text>`: a script's `log(text)`, free text after
    the job's name, never parsed as fields (a reader takes the event from
    the second word only, so it never passes for a `run` line);
  - `skip job=<name> key=<k> at=<instant> reason=still-running |
    connection-refused | held | maintenance`;
  - `error key=<k> [job=<name>] sqlstate=<S or -> message="..."`; for a
    call (0.3.0), `status=<three digits>|timeout|refused` in place of
    `sqlstate=`;
  - `wait status=waiting|resolved|unresolved ...` (0.3.0): the bounded
    wait for the HTTP targets' names at start (above);
  - `reload status=ok keys=N jobs=N`, `reload status=refused
    message="..."`, `fatal message="..."`.
  It names keys, jobs and connections, never rates or shapes.
- **`/run/scheduler/loaded`** (root and the validator read it): v0.3's
  `generation=`, `loaded=`, one `file <sha256> <path>` per file read
  (the scripts' included, so `pending` and the faults' checks see a
  script changed and not reloaded), one `job <name> next=<instant>` per
  job; and, from 0.2.0, one `cron <job> <zone> <at>` per job: its time as
  the program loaded it, which `check-runs next` reads.
- **What a purpose check reads of a job's runs** (master spec 12.1,
  12.2), as root on the node, beside `check-sql`:
  - `/usr/local/lib/gm/check-runs runs <job> <since>`: one line per run
    whose `run ... phase=end status=ok` line is after `<since>` (a UTC
    instant `YYYY-MM-DDTHH:MM:SSZ`), oldest first, `<start> <end>
    rows=<n> ms=<x>` (the start and end lines' instants, whole seconds
    truncated; `<start>` `-` when the log holds none); nothing when there
    is none. A run that started before `<since>` and ended after it is
    listed: its start says so.
  - `check-runs last-reload`: the instant of the last `reload status=ok`
    line; nothing when there is none.
  - `check-runs since <since>`: the judged moment, the later of `<since>`
    and the last reload (12.1).
  - `check-runs next <job>`: `<instant> remaining=<s>`, the job's next
    run after now by the loaded `cron` line and the program's own parser
    (`gm_scheduler.cron`), whatever the live `jobs.yaml` says; `never`
    when its time never comes.
  - Exit 0 done, 1 `next` of a job the loaded `jobs.yaml` lacks, 2 it
    cannot run (not root, a bad argument, the log or the loaded file
    missing), one `check-runs: ...` line on standard error. It reads the
    log and the loaded file only, never the repository's code, a database
    or the schedule. A check's trace rows are tied to a run by its start
    and end (rows written inside the run's transaction), or by the
    purpose's `etl_runs` id.
- **After deployment**: the node healthy, `status` reads `idle`, the
  validator green; after `start-load`, `running` and a `summary` line a
  minute.
- **Tests**: `sh bricks/scheduler/tests/run-unit-tests.sh` (the program,
  in the image, against a throwaway PostgreSQL with two databases: PGDG's
  `postgresql-19`, in the `unit-test` stage only) and
  `sh bricks/scheduler/tests/run-stack-test.sh` (the brick as a
  scheduler node, a transformer node and, from 0.3.0, a caller node on
  HTTP connections to a stub server started after it, with a throwaway
  PostgreSQL, as a Swarm stack; it needs the scheduler image built
  first, `docker build -t 127.0.0.1:5000/dbagm/scheduler:0.6.1
  bricks/scheduler`, and builds only the `unit-test` stage); both under
  the host lock.

## Known limits

- One process for every task: a builder that blocks blocks the node's
  load. A script runs in its own thread, so it blocks only its job; but a
  script exhausting the node's memory takes the program down (s6 restarts
  it), hence a transformer on a node of its own.
- A script's database connections ignore the connection's `pool:` (one
  per name per run; its HTTP client keeps up to `pool` alive), and its
  `log` and `http` lines are not rate-limited.
- A call that finds every slot of its stream busy waits for one; the
  arrivals it delays are not caught up (no backlog), as a client with a
  fixed number of workers would.
- `jobs.yaml`'s cron has no names (`mon`, `jan`) and no `@` macros.
- `check-runs` reads the whole log at each call (the log is never
  rotated in a game: a few megabytes over a long aging).
- The validator cannot see the schedule (above).
- The fill (0.4.0) runs SQL keys and scripts only, and reaches the
  database's clock in the forms the P0 entry above lists, no others. Each
  routine it covered keeps a new catalog row version from the fill's
  minutes (`pg_proc`'s `xmin`), its definition and settings identical
  (master spec 9.10).
- Error lines are not rate-limited: a target down for long fills the log
  at the streams' rates.
- An HTTP call's `timeout` bounds the connection and the answer's head
  together, then each read of its body: a server trickling a long body
  can hold a call longer. Each stream call runs in a daemon thread of its
  own while it waits on the network.
- A kept HTTP connection the server closed while idle gets its request
  once more on a new connection; a server that closed it after reading
  the request and before answering would see that request twice
  (uvicorn closes idle connections only).
