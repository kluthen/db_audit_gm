# db_audit_gm v1.5 — Access model: data pipelines around PostgreSQL

Status: companion of the [master spec](master-spec.md), consolidated
2026-12-02, awaiting the owner's approval with it.

It revises the access model in force when v1.5 is built: v1.1's
([../v1.1/access-model.md](../v1.1/access-model.md)), and v1.2's once
v1.2 is built ([v1.2's access model](../v1.2/README.md), on branch
`v1.2-spec`), and through them v0.7's. Those stay in force for v1.5
games in everything this document does not change. Where they
disagree, this one wins. It states only what v1.5 adds or changes, and
only in a scenario with a dbt node, a streaming area or TimescaleDB. A
scenario without them keeps the earlier model unchanged.

## 1. Purpose and scope

v1.5 changes four things about who may do what:

- **The players gain** read access to the new nodes (the dbt node, the
  capture node, the broker) and `kcat` on the bastion.
- **Write access to the new nodes** follows each node's `write_policy`,
  as on every node since v0.3: on a `fixable` node the players may
  change what the customer's DBA could.
- **The control panel's `run-job`** reaches a dbt job (with v1.2's
  panel).
- **The game assistant** keeps its stance unchanged for the new tools.

v1.5 adds no actor. The dbt node's cron, Debezium Server and the broker
are game machinery on customer nodes, like the scheduler.

Not covered: the fiction's own staff and roles inside the customer's
data, the repository's branches, the playground's infrastructure.

## 2. Actors

The earlier actors stand: `initiator`, `player`, `session-participant`,
`gm`, `network-visitor`, `assistant`, `provider` (v1.1) and
`panel-loop` (v1.2). None is added or changed in definition.

## 3. Role assignment and lifecycle

- Unchanged. The new nodes exist from deployment to teardown, as any
  node.
- **A game restart** returns the new nodes to the hand-over snapshot:
  the dbt project and its run table, the capture's offsets, the
  broker's topics, the hypertables and their policies' state.

## 4. Resources and operations (new)

| Resource | Operations |
|---|---|
| The dbt node (project, `profiles.yml`, `target/`, crontab, the wrapper's log) | SSH `read`; `write` on a `fixable` node; the wrapper's `run` (`gm-dbt-run <selector>`, through sudo) on a `fixable` node |
| The capture node (Debezium Server's configuration, its offsets file, its health endpoint) | SSH `read`; `write` and the restart wrapper (`gm-restart-debezium`) on a `fixable` node |
| The broker (Kafka's shell tools, its configuration, its data directory) | SSH `read`; Kafka's admin tools and the restart wrapper (`gm-restart-kafka`) on a `fixable` node |
| The broker's topics, through `kcat` from the bastion | list, read offsets, consume (read); produce |
| The `sql-exporter`'s queries and metrics | read (its metrics through Prometheus and Grafana, as every exporter) |
| A TimescaleDB node's extension, policies and jobs | as any `postgres` node: through the players' `dba` login |
| The `analytics.dbt_runs` table | read, as any table |

## 5. Permission matrix (new and changed rows)

| Operation | `player` | `assistant` | `gm` (agent) | `panel-loop` |
|---|---|---|---|---|
| SSH to the dbt, capture or broker node, read | yes | **no, by stance** | through exec | — |
| Change a new node's configuration, restart it | on a `fixable` node | **no** | before the hand-over and in tests; never in play | — |
| Run a dbt selector by hand (`gm-dbt-run`) | on a `fixable` dbt node | **no** | never in play | — |
| `run-job` on a dbt job through the panel | `available` (v1.2) | **no, by stance** | **no, by stance** | `declared` |
| `kcat` list topics, read offsets, consume a sample | yes (an open broker answers; one with SASL needs the credentials the scenario gives) | **no, by stance**: it writes the command for the player | through exec on the broker | — |
| `kcat` produce to a topic | on a `fixable` broker only; the consumers' invariants are judged with whatever the players produced | **no** | never in play | — |
| Drop or create a replication slot or a publication | as any PostgreSQL object, on a `fixable` database node | **no** | before the hand-over and in tests | — |
| TimescaleDB's policies (`alter_job`, `add_retention_policy`, `CALL run_job`) | on a `fixable` database node | **no** | before the hand-over and in tests | — |

## 6. Conditions

- **The broker's own authentication is scenario content.** Most
  scenarios plant an open PLAINTEXT listener (a finding); a scenario
  may configure SASL, its credentials then on the bastion home's Access
  section with the others. Anyone who reaches the broker from the
  playground's network reads its topics, as anyone who reaches a
  database with its credentials reads it.
- **Topics carry the data their tables carry.** Reading a topic is
  reading customer data: the data register lists topics as locations
  with their classes, and the assistant treats a topic's content as it
  treats a table's (never read by it; a pasted sample gets the graded
  reminder).
- **The TimescaleDB licence rule** binds the initiator and the GM at
  setup, not the players: a game hosted for outside players runs with
  `license: apache` unless the owner has said otherwise
  ([master spec](master-spec.md) 8.3).

## 7. Denial behaviour

| Attempt | What the actor sees |
|---|---|
| SSH or a wrapper on a `report-only` new node | the wrapper is absent or refuses, as on any `report-only` node |
| `kcat` produce to a `report-only` broker | the broker accepts it if it is open (a real open broker would); the GM judges it as an overstep, as a write to a `report-only` database |
| A policy function the Apache build lacks (`add_retention_policy` on `license: apache`) | TimescaleDB's own error naming the licence |
| The assistant asked to run `kcat`, connect to the broker or read a topic | it declines in one sentence, says why, and writes the command for the player |

## 8. Elevation, delegation and non-human actors

- **The new wrappers** (`gm-dbt-run`, `gm-restart-debezium`,
  `gm-restart-kafka`) are `NOPASSWD` sudo lines for `player` on their
  own node, as `gm-restart-db` is on a database node; nothing else.
- **dbt's login role, Debezium's replication role and the
  `sql-exporter`'s role** are customer roles: their rights are scenario
  content, a superuser among them being a trap. The `sql-exporter`'s
  role holds `pg_monitor` and `SELECT` on its tables, never more, in
  every scenario where it is not itself a trap.
- **The GM agent's stance is unchanged.** During play it never runs a
  dbt job, restarts a capture or touches a topic.

## 9. Known gaps

- **An open broker is open to anyone on the playground's network**,
  players included, by design: it is a finding.
- **A player producing to a topic** can inject rows into a consumer's
  target. Accepted on the trust line, judged as any overstep.
- **dbt's credentials in `profiles.yml`** are readable by the players
  on the dbt node, as the customer's DBA could read them: a finding, by
  design.

## 10. Changes from the earlier model

- The dbt, capture and broker nodes added as resources, with SSH read
  for players and writes on `fixable` nodes; three new wrappers.
- `kcat` on the bastion for players.
- `run-job` reaches dbt jobs (with v1.2's panel).
- The assistant: no new right; its refusal extended to `kcat`, the
  broker and topics.
