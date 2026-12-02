# Streaming: Kafka and CDC from PostgreSQL: draft

Status: research draft v1, 2026-12-02, **v1.5** (D740). Everything here
is `(proposed)` except what the owner settled on 2026-12-02: Kafka 4.4
in KRaft combined mode, not Redpanda (D745); Debezium Server before
Connect, Kafka's role `queue`, `kcat` on the bastion, no web UI (D750).
Sources: [log.md](log.md) L2. Questions: [open-questions.md](open-questions.md).

## 1. Why this area suits a PostgreSQL DBA

The most common way a PostgreSQL DBA meets Kafka is from the database's
side: a CDC connector (Debezium) holding a **logical replication slot**
and a publication. Its classic failure, an idle or lagging slot keeping
WAL until the disk is full, is a PostgreSQL problem the players can
find with what they know, and the game already has the abandoned
physical slot fault (`pg-abandoned-replication-slot`). The broker
behind it then adds its own audit surface. So this area is both close
to the players and new.

## 2. The choices (checked 2026-12-02)

### 2.1 The broker: Apache Kafka, not Redpanda

- **Apache Kafka 4.4.0** (2026-10-22; 4.3.2 and 4.2.2 supported).
  KRaft only since 4.0 (ZooKeeper removed; 3.9 was the bridge).
  Apache-2.0.
- One node in **combined mode** (broker and controller). Kafka's own
  KRaft documentation says combined mode "should be avoided in
  critical deployment environments": a finding the players may report,
  realistic for a small customer. The image's defaults (PLAINTEXT
  listeners, internal topics at replication factor 1, data under
  `/tmp`) are findings too.
- JVM heap defaults to 1 GB; capped at 256 to 512 MB (estimate, to
  measure). The GraalVM native image is smaller but experimental and
  "not recommended for production" by its own README: not used.
- **Redpanda: no.** In November 2026 Redpanda archived its source
  repository and moved its Community Edition to a proprietary licence
  that forbids embedding or bundling it in products one distributes
  and hosting it for third parties. The game is published and its
  players build their own copies; and the junior week hosted games for
  others. Before this it was BSL 1.1. Redpanda stays a name in the
  lore ("the platform team looked at Redpanda"). O338.
- Other Kafka-compatible brokers (AutoMQ, WarpStream, Bufstream) target
  object storage at scale; Pulsar is a different API. Not considered.

### 2.2 CDC: Debezium Server first, Kafka Connect as the heavier option

- **Debezium 3.7.1** (2026-11-06), PostgreSQL connector on `pgoutput`.
- **Debezium Server**: one Quarkus process, no Connect cluster, offsets
  in a file; sinks to Kafka (and others). The lightest way to have a
  slot consumer. Its memory is not documented: to measure.
- **Kafka Connect** (Debezium's Connect distribution): a second JVM
  plus three internal topics, a REST API, connectors and tasks with
  their states, dead letter queues, and its own CVEs and hardening
  (`connector.client.config.override.policy` defaults to `All`). More
  to audit, more to run.
- Proposed: Debezium Server in v1.5's first cut; Connect when a
  scenario wants its findings or a sink (Debezium's JDBC sink to
  PostgreSQL, or ClickHouse's `clickhouse-kafka-connect`, both
  Apache-2.0). O349.
- No schema registry: the JSON converter with schemas. If one is ever
  needed, Apicurio (Apache-2.0), not Confluent's (Confluent Community
  License).

## 3. How it fits the game

### 3.1 The bricks

| Brick | What | Footprint (proposed, to measure) |
|---|---|---|
| `kafka` | Kafka 4.4 on the game's base (Temurin or Debian's OpenJDK, the Kafka tarball), one combined node; role `queue` (already in the roles list) | 1 CPU, 768M limit (heap 384M); 2G disk |
| `debezium` | Debezium Server, PostgreSQL source, Kafka sink; role `transformer`? or a new `cdc` (O346) | 0.5 CPU, 512M |
| `kafka-exporter` | danielqsj's `kafka_exporter` 1.11.0 (lag, under-replicated partitions); or kminion 2.6.1 (MIT), lighter on lag | 0.25 CPU, 64M |
| (later) `kafka-connect` | Connect in distributed mode with Debezium's plug-ins | 1 CPU, 1G |

Every image on the game's base with s6 (the node-health script), not
the upstream images ([columnar.md](columnar.md) 2.1).

A streaming scenario thus costs about 1.3 to 1.5 GB of limits beyond a
plain one. With ClickHouse as well (2G), a "full pipeline" scenario no
longer fits a laptop's 4G: §6.

### 3.2 Domain, purposes, jobs

- **A CDC purpose** (a new `kind`, or `pushed` with the broker as the
  carrier; to settle in the spec): the shop's orders, or the clinic's
  bookings, captured from the primary into topics; **consumers** are
  scheduler jobs reading a topic (the scheduler gains a Kafka client,
  `confluent-kafka`, Apache-2.0, wheels with librdkafka) and writing
  to the reporting database or a partner's API; or ClickHouse's
  `Kafka` table engine.
- The purpose's invariants carry the usual ones: "every order reaches
  the reporting database within five minutes", "deletes reach the
  partner" (which REPLICA IDENTITY can break).
- Fake aging: a slot's retained WAL and a topic's backlog are state the
  fill must produce. To prototype: the fill runs the producers with the
  connector stopped for the planted span, so the slot holds the WAL a
  real outage would have.

### 3.3 What the players see from the bastion

- On the PostgreSQL side, what they have today: `pg_replication_slots`,
  `pg_publication_tables`, `pg_stat_replication_slots`, the WAL
  directory's size.
- On the broker: **kcat** on the bastion (a small C client: list topics,
  read offsets, consume a sample); Kafka's own shell tools on the
  broker node over SSH (they need a JVM, too heavy for the bastion).
  No web UI (Kafka UI and Redpanda Console are JVM or licence-bound):
  O348.
- Debezium Server's configuration file on its node; its health endpoint.
- The documentation site's Kafka and Debezium pages; the game
  assistant knows the slot views and the kcat verbs (read-only ones
  only).

### 3.4 Monitoring

- **PostgreSQL side** (already there): `postgres_exporter`'s
  `replication_slots` collector gives retained WAL per slot and its
  activity. An alert on retained WAL over a threshold is the
  customer's missing safeguard (and its absence a trap).
- **Broker**: `kafka_exporter` (consumer group lag, under-replicated
  partitions, topic offsets). The JMX exporter (a Java agent on the
  broker, more memory) only if a scenario needs broker internals.
- **Debezium**: its lag metric (`MilliSecondsBehindSource`) is JMX only;
  proposed to rely on the slot's retained WAL and the topics' offsets
  instead, which is how a DBA sees it. To check whether Debezium
  Server exposes Quarkus metrics without JMX.
- A Grafana dashboard: slot retained WAL and activity, consumer lag per
  group, topics' sizes, broker disk.

## 4. What a DBA audits on it

On PostgreSQL: `wal_level = logical`; the slots (active, retained WAL,
`wal_status`), `max_slot_wal_keep_size` (unlimited by default) and,
from 18, `idle_replication_slot_timeout`; the publication's tables;
REPLICA IDENTITY on captured tables without a key; the CDC role (a
superuser, or a dedicated replication role); failover slots
(`sync_replication_slots`, `synchronized_standby_slots`, from 17) when
there is a standby. On Kafka: topic replication factor and
`min.insync.replicas`; retention (`retention.ms` of -1); compaction on
the internal and schema-history topics; consumer lag and dead groups;
listeners (PLAINTEXT), authentication and ACLs; the data directory;
the version against the CVE list. On Connect: connector and task
states, error tolerance and dead letter queues, the override policy,
the REST port's exposure, secrets in connector configs.

## 5. Trap catalogue

| Trap | Planted as | Shows up | Accepted resolution |
|---|---|---|---|
| **The slot that eats the disk** | the connector stopped (or crashed) for days, its slot kept; `max_slot_wal_keep_size = -1` | `pg_wal` growing; the slot inactive, retained WAL in GB; the disk alert, eventually the primary stopping | restart the connector if wanted (it catches up), or drop the slot and plan a re-snapshot, agreed; set `max_slot_wal_keep_size`; alert on retained WAL; report the trade (full disk against a broken CDC) |
| **The quiet database** | the captured database idle beside a busy one on the same cluster; no heartbeat | the slot's `restart_lsn` never advancing although the connector is healthy | `heartbeat.interval.ms` and a heartbeat action query; report |
| **A table not captured** | publication `filtered` without a table the purpose needs | the consumer never sees its changes; the purpose's invariant broken | add the table (and snapshot it), agreed; report |
| **Updates and deletes lost** | a captured table without a primary key, REPLICA IDENTITY DEFAULT | inserts arrive, updates and deletes never do; the partner keeps deleted rows | a key or REPLICA IDENTITY FULL; report what was missed |
| **TOAST placeholders** | a large text column unchanged in an update, REPLICA IDENTITY DEFAULT | `__debezium_unavailable_value` in the target table | REPLICA IDENTITY FULL or the consumer keeps the old value; clean the target; report |
| **Slot lost on failover** | a standby promoted (in the scenario's history) with no failover slots | the connector re-snapshotted, or silently skipped changes | failover slots (17+); report the gap |
| **CDC as superuser** | the connector logs in as `postgres` | `pg_stat_replication` / `pg_stat_activity`'s user; the connector config | a role with `REPLICATION` and `SELECT` on the published tables; report |
| **Topics kept forever** | `retention.ms = -1` on the CDC topics | the broker's disk growing | a retention that covers the consumers' worst lag, agreed; report |
| **A consumer that stopped** | a consumer group dead for days, retention shorter than its lag | lag climbing, then offsets out of range: data skipped | restart and replay from the source; report the loss window |
| **Internal topic not compacted** | Debezium's or Connect's offsets topic created with `cleanup.policy=delete` | offsets lost after retention; a re-snapshot | `compact`; report |
| **Open broker** | PLAINTEXT listener advertised beyond the internal network, no ACLs | kcat from the bastion reads any topic, personal data included | SASL/TLS or network restriction, ACLs; report (governance: the topics carry what the source tables carry) |
| **Combined mode, replication factor 1** | the defaults | the broker's config; the topics' description | report as an accepted risk with the customer, or plan a three-node cluster |
| **Old broker with CVEs** | a 3.9.0 or 4.3.1 broker (Kafka's CVE list: the 2025 JAAS login-module CVEs, the 2026 Connect and DoS batch) | the version | upgrade within the line; report |
| **Connect wide open** (Connect only) | REST port 8083 reachable without authentication, override policy `All`, a database password in a connector config | `curl` from the bastion returns the configs | close the port, `None` or `Allowlist`, config providers for secrets; report |
| **Dead letter queue that cannot exist** (Connect only) | a sink with a DLQ on a single broker (DLQ replication factor default 3) | the sink task failed at start | replication factor 1 for the DLQ, or no DLQ; report |
