# db_audit_gm v1.1 — Access model: Fogbank Cloud

Status: **approved by the owner on 2026-11-24** with the
[master spec](master-spec.md) it accompanies (spec D678). Amended in
wave 1: the spool's writers and root through the wrapper only (4, 8;
spec D683, D684); the console on the open front, the master user's
password on the home's Access section, the front's reach (3, 5, 9;
spec D685, D686); the master user's password only in a game with a
managed server, and its hold on the application databases and roles
(3; spec D688, D691). After wave 3: the request limits' denials, under
the game's option (7; spec D727).

It revises the access model in force at v1.0's release. That is the
[v0.7 access model](../v0.7/access-model.md), and through it v0.6's and
v0.5's, as changed by D675 and D676
([v1.0 page](../v1.0/README.md#access-at-the-release)). The earlier model stays in force for v1.1
games in everything this document does not change. Where they disagree,
this one wins. It states only what Fogbank Cloud adds or changes, and
only in a scenario with servers. A scenario without them keeps the
earlier model unchanged.

## 1. Purpose and scope

Fogbank Cloud changes four things about who may do what:

- **The players gain** a console and a CLI to read the provider and to
  request changes to servers.
- **On a managed database, the players lose** the shell and the
  superuser, and gain a master user that is not a superuser.
- **A new non-human actor, the provider,** applies their requests on
  the GM's side.
- **The game assistant gains** the CLI's read verbs.

The fiction's access (the customer's staff, roles and partners) is
unchanged. Fogbank has no accounts, roles or policies of its own.

## 2. Actors

The earlier actors stand: `initiator`, `player`,
`session-participant`, `gm`, `network-visitor`, `assistant`. One is
added:

| Actor | Definition | How acquired | Stacks? |
|---|---|---|---|
| `provider` (new) | The Fogbank provider: game machinery on the GM's side (`gmctl provider run`), not the GM agent | Installed by `gmctl deploy` in a scenario with servers, as a systemd user unit on the manager host, for the game's life | No: it acts only on requests in its vocabulary and on the GM's own `gmctl provider` commands |

## 3. Role assignment and lifecycle

- **The master user `admin`** exists only on a `managed-db` server,
  created at initdb by the brick's managed mode. Its password is a
  per-game secret, existing only in a game with a `managed-db` server
  (spec D688), shown with every other credential the players' tools
  need on the bastion home's Access section and held in `~/.pgpass`
  (spec D675, D685). At the data load it is made owner of the server's
  application databases, and granted their roles with admin option, as
  their creator would be (master spec 7.2; spec D691).
- **The provider** starts at deployment, sampling only. It accepts the
  players' requests from the hand-over, and stops at teardown.
- **A game restart** reverts every server to the scenario's types and
  parameter sets, starting a new event record. The players' credentials
  are kept, as before.

## 4. Resources and operations (new)

| Resource | Operations |
|---|---|
| The Fogbank console (`/console/`) | read pages; submit a request through a form |
| The `fogbank` CLI | read verbs; write verbs (requests) |
| The request spool on the bastion (`/var/spool/fogbank/requests/`), the `fogbank` kind's (master spec 8.5) | write a request (only through `gm-fogbank-request`, which the CLI as `player` and the form handler as `www-data` call through sudo); claim and remove (the provider) |
| A server | resize; reboot; read its state, use and events |
| A managed server's parameter set | read; edit and apply |
| A managed server's extensions | enable one from the allowlist |
| A managed server's logs | list; download to the bastion |
| A managed server's database | connect as the master user |

## 5. Permission matrix (new and changed rows)

| Operation | `player` | `assistant` | `gm` (agent) | `provider` |
|---|---|---|---|---|
| Read the console (the open front, no login since `bastion` 0.8.0) | yes | no (never the web front) | yes | — |
| Run the CLI's read verbs | yes | **yes** | yes | — |
| Submit a request (form or CLI write verb) | yes, on a `fixable` server | **no** | no during play, outside stopping the game | — |
| Apply a request | — | — | — | yes, if it passes 6's conditions |
| `gmctl provider apply` / `params` (a GM-side change) | — | — | yes, before the hand-over (planting) and in tests | applies it |
| Connect to a managed server as `admin` | yes | no (never a database) | — | — |
| Connect to a managed server as `dba` (superuser) | **no** (no such role there) | no | — | — |
| SSH to a managed server as `player` | **no** (no account there) | no | — | — |
| Read or edit a managed server's configuration files | **no** | no | through exec, as root | writes them, as root |
| `ALTER SYSTEM` on a managed server | **no** (off for every role) | no | no | no (the parameter set is a file) |
| Download a managed server's log file | yes (CLI or console) | no (it reads a downloaded copy when a player asks) | — | performs the copy |
| SSH and `dba` on a `vm` server | as before | as before | as before | — |

## 6. Conditions

The provider applies a request only when all of these hold:

- the game is past the hand-over;
- the server exists, and its `write_policy` is `fixable`;
- the action is in the fixed set, and its argument is in its vocabulary:
  a type of the ladder, a setting on the modifiable list with a value
  within its knob envelope, an extension on the allowlist;
- for a resize, the live capacity check passes on the server's host;
- no other change is in flight on that server, or the request waits its
  turn.

The master user holds what `fogbank_admin` holds
([master spec](master-spec.md#73-the-roles) 7.3): `pg_monitor`,
`pg_signal_backend`, `pg_checkpoint`, `pg_maintain`,
`pg_read_all_settings`, `pg_read_all_stats`, `pg_stat_scan_tables`,
`pg_create_subscription` and `pg_use_reserved_connections`, with
`CREATEROLE`, `CREATEDB`, and `SET` on the user-settable allowlist.

## 7. Denial behaviour

| Attempt | What the actor sees |
|---|---|
| A write request on a `report-only` server | the event "refused: not permitted on this server" |
| A resize that doesn't fit | the event "refused: insufficient capacity in zone `<zone>`"; nothing changes |
| A setting off the modifiable list | the event "refused: `<setting>` is not modifiable" |
| A value outside its envelope, or shared memory beyond the type | the event "refused", with the bound |
| A malformed request | the wrapper or handler refuses it before the spool: the CLI prints the reason, the form shows it |
| With the game's request limits on ([master spec](master-spec.md#87-request-limits-a-game-option) 8.7): a 17th pending request, a fourth change waiting on one server, more than the front's rate, a form posted from another site | 8.7's texts: "too many requests waiting (16)…" before the spool; the event "refused: busy: `<server>` has 3 changes waiting…"; the front's 429 page; "this form must be sent from the Fogbank console". The GM's requests are never refused by them |
| The master user's closed paths (`COPY PROGRAM`, server files, `ALTER SYSTEM`, a superuser) | PostgreSQL's own errors (research P5 records each) |
| SSH to a managed server | the connection is refused: no `player` account |
| The assistant asked for a write verb | it declines in-world, and tells the player to run it |

## 8. Elevation, delegation and non-human actors

- **The provider** holds the Docker access `gmctl` holds, on the GM's
  side only. It never exposes it: it pulls requests, never listens for
  them.
- **Root on the bastion is reached only through the wrapper.** The
  form handler runs as `www-data` under `fcgiwrap`, never as root, and
  submits through `gm-fogbank-request` by sudo, as the CLI does (spec
  D683). The sudoers file holds only `NOPASSWD` lines for the wrappers,
  for `player` and `www-data`; `player` is never in the `sudo` group,
  so its empty password (spec D675), which Debian's PAM `nullok`
  accepts, opens nothing else; the stack test asserts that
  `sudo -n -l` as `player` lists only the wrapper (spec D684).
- **The real superuser `postgres`** of a managed server is the
  provider's and the GM's only.
- **The master user** may create roles and grant them the predefined
  roles it holds with admin option. It can grant no more than it holds:
  never a superuser, never the server-file or program roles.
- **The GM agent's stance is unchanged.** During play, a resize or a
  reboot is never the GM's: it is the provider's, on the players'
  request.

## 9. Known gaps

- **Open by design on a managed server**, as managed services allow:
  - `session_replication_role = replica`, which switches off foreign
    keys and triggers;
  - per-database and per-role settings overriding the parameter set;
  - `pg_create_subscription`, with a password, reaching other nodes of
    the game's network;
  - trusted extensions.
- **Anyone who reaches the front** can read the console and submit any
  request its forms offer, as anyone who reaches the bastion is acting
  as a `player` (spec D675). The requests are the players' own actions,
  held to each server's `write_policy` and the provider's checks; the
  front is reached from the playground's network only, never published
  beyond it: accepted on the trust line (spec D686).
- **On a classroom swarm**, a student owning a host can reach the
  containers there, as before. The provider runs on the manager's host,
  which the GM operates.
- **Drift.** A hand-made `docker update` on a host changes a server's
  limits without the provider. It is reported to the GM side, never
  corrected or shown to players.

## 10. Changes from the earlier model

- `provider` added (2).
- On a `managed-db` server: the `player` SSH account, the sudo wrappers
  and the `dba` superuser are removed, and the master user `admin` is
  added. The earlier model's accepted gaps there are closed: a
  superuser's operating-system access through `COPY ... TO PROGRAM`,
  and `ALTER SYSTEM` on a report-only database.
- The console, the CLI and the spool are added for players. The CLI's
  read verbs are added for the assistant.
- `vm` servers and nodes outside the provider: unchanged.
