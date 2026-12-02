# db_audit_gm v1.6 — Access model: other engines beside PostgreSQL

Status: companion of the [master spec](master-spec.md), consolidated
2026-12-02, awaiting the owner's approval with it.

It revises the access model in force when v1.6 is built: v1.2's (on
branch `v1.2-spec`), which revises v1.1's
([../v1.1/access-model.md](../v1.1/access-model.md)), and v1.5's
([../v1.5/access-model.md](../v1.5/access-model.md)) where v1.5 is
built. Those stay in force for v1.6 games in everything this document
does not change. Where they disagree, this one wins. It states only
what v1.6 adds or changes, and only in a scenario with a MySQL or
ClickHouse node. A scenario without them keeps the earlier model
unchanged.

## 1. Purpose and scope

v1.6 changes four things about who may do what:

- **The players gain, on MySQL and ClickHouse nodes, what they hold on
  PostgreSQL nodes**: an SSH account on a `fixable` node, a `dba`
  login, group-writable configuration fragments, restart and reload
  wrappers; and the `mysql` and ClickHouse clients on the bastion.
- **The GM's check account** exists on every MySQL and ClickHouse node,
  as `gm_check` does on PostgreSQL.
- **Cross-engine change missions**: the players act on two engines'
  nodes within those rights, and the control panel's actions switch
  the applications between engines.
- **The game assistant** keeps its stance on the new engines: no
  connection, no query run.

v1.6 adds no actor.

Not covered: the fiction's own staff and roles inside the customer's
data, the repository's branches, the playground's infrastructure.

## 2. Actors

The earlier actors stand: `initiator`, `player`, `session-participant`,
`gm`, `network-visitor`, `assistant`, `provider` (v1.1), `panel-loop`
(v1.2). None is added or changed in definition.

## 3. Role assignment and lifecycle

- **The players' `dba` login on MySQL** (`'dba'@'%'` with all
  privileges, `WITH GRANT OPTION`) and **on ClickHouse** (`dba` with
  `access_management`) are created at the seed, with per-game secrets
  shown on the bastion home's Access section beside the PostgreSQL
  ones, and held in the clients' option files (`~/.my.cnf`;
  ClickHouse's client configuration).
- **On a `report-only` node** the login is the same `dba`, as the
  PostgreSQL superuser is on a report-only database: "no changes" is
  not enforced, it is on the trust line, and sealed checks judge the
  effective live state (section 9).
- **`gm_check`**, the GM's check account, is created at the seed, with a
  reserved connection where the engine offers one (MySQL's admin port
  and `max_user_connections`; a ClickHouse settings profile). Its
  password is GM-side only.
- **A game restart** returns MySQL and ClickHouse nodes to the
  hand-over snapshot; the players' credentials are kept, as before.

## 4. Resources and operations (new)

| Resource | Operations |
|---|---|
| A MySQL node | SSH; `my.cnf` fragments `read`, `write` on `fixable`; `gm-restart-mysql`, `gm-reload-mysql` |
| A MySQL server | connect as `dba`; any SQL the login allows |
| A MySQL replica | as a MySQL node; `CHANGE REPLICATION SOURCE`, `START`/`STOP REPLICA` through `dba` on `fixable` |
| A ClickHouse node | SSH; `config.d`/`users.d` fragments `read`, `write` on `fixable`; `gm-restart-clickhouse`, `gm-reload-clickhouse` |
| A ClickHouse server | connect as `dba`; any SQL the login allows, `KILL MUTATION` and `SYSTEM` commands included |
| The bastion's `mysql` and ClickHouse clients | `run` |
| The `mysql-exporter`'s and ClickHouse's metrics | read, through Prometheus and Grafana, as every exporter's |
| A cross-engine change's handouts (target schemas, the mapping, the normalisation rules the players are given) on the bastion | `read` |

## 5. Permission matrix (new and changed rows)

| Operation | `player` | `assistant` | `gm` (agent) | `panel-loop` |
|---|---|---|---|---|
| SSH to a MySQL or ClickHouse node | yes; writes on `fixable` | **no, by stance** | through exec | — |
| Connect to MySQL or ClickHouse as `dba` | yes; changes on `fixable` only (trust line on `report-only`) | **no, by stance** | — | — |
| Connect as `gm_check` | **no** (GM-side secret) | no | yes, for checks and sealed checks | — |
| Restart or reload through the wrappers | on `fixable` | **no** | before the hand-over and in tests; never in play | — |
| Run `mysql` or the ClickHouse client on the bastion | yes | **no, by stance**: it writes the command and the query for the player | — | — |
| `deploy-release` an application's release for another engine; `repoint-apps` to a node of another engine | by pressing (`available`, v1.2) | **no, by stance** | **no, by stance** | `declared` |
| Read a cross-engine change's handouts | yes | yes, as the player | yes | — |

## 6. Conditions

- **A node's `write_policy`** says what the players are expected to
  change, as on PostgreSQL; the login is `dba` on both. A cross-engine
  migration's source and target are both `fixable`.
- **MySQL's `dba` may create accounts and grant**, as PostgreSQL's
  `dba` may create roles: the customer's accounts are scenario content
  the players may fix. It cannot reach `gm_check`'s reserve beyond
  what MySQL's `CONNECTION_ADMIN` lets any administrator do (section 9).
- **ClickHouse's `default` user** is closed by the seed (a password,
  localhost only) unless a fault opens it; an open `default` user is a
  trap, reachable by anyone on the playground's network while it is
  open.

## 7. Denial behaviour

| Attempt | What the actor sees |
|---|---|
| A change through `dba` on a `report-only` node | nothing stops it; the GM judges it as an overstep, as on a report-only PostgreSQL database |
| A wrapper on a `report-only` node | the wrapper is absent or refuses, as on PostgreSQL |
| A setting outside the envelope, written in a fragment | the validator refuses it at the reload or restart wrapper, naming the bound |
| A panel button not yet `available` (a repoint before the target is ready) | greyed, as in v1.2 |
| The assistant asked to run a query on MySQL or ClickHouse, or to SSH to their node | it declines in one sentence, says why, and writes the query or command for the player |

## 8. Elevation, delegation and non-human actors

- **The new wrappers** are `NOPASSWD` sudo lines for `player` on their
  own node, as `gm-restart-db` is; nothing else.
- **`gm_check`** is the GM's only login on the new engines. Its rights
  are read rights plus what each sealed check needs, per family; never
  used by `panel-loop`, which acts through scheduler nodes, as in v1.2.
- **The customer's cross-engine sync accounts** (the scheduler's
  connection to each engine) are customer accounts: their rights are
  scenario content, an `'shop'@'%'` with `ALL` among the traps.
- **The GM agent's stance is unchanged.** During play it never connects
  as `dba`, never restarts a node, never presses.

## 9. Known gaps

- **MySQL has no superuser-proof reserve.** A `dba` with
  `CONNECTION_ADMIN` or `SUPER` can use the admin port or kill
  `gm_check`'s sessions; a player who does so breaks the GM's checks
  until the next connection. Accepted on the trust line; the checks
  retry once.
- **MySQL's `dba` with `FILE`** can read and write server-side files
  within `secure_file_priv`, as PostgreSQL's superuser can through
  `COPY`. Accepted, as the earlier model accepts it on PostgreSQL.
- **ClickHouse's `dba`** can read files through table functions
  (`file()`) within `user_files_path`. Accepted likewise.
- **`dba` on a `report-only` node** can change configuration and data,
  as the PostgreSQL superuser can on a report-only database: accepted
  on the trust line, as since v0.4.
- **The assistant's limits are its stance**, as since v0.7: with the
  player's access it could connect; nothing in the system stops it.

## 10. Changes from the earlier model

- MySQL and ClickHouse nodes added as resources, with the players'
  `dba` login, SSH, wrappers on `fixable` nodes.
- The `mysql` and ClickHouse clients on the bastion.
- `gm_check` on the new engines.
- The panel's `deploy-release` and `repoint-apps` reach another
  engine's release and node.
- The assistant: no new right; its refusal extended to MySQL and
  ClickHouse. The research had proposed `mysql -e` read verbs for it;
  not carried (master spec 14).
