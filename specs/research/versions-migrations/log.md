# Versions and migrations: research log

Status: append-only research log. Each entry is dated and says what was
**verified** (read in source at a cited commit, or on a live official
page) and what is **inferred**. L1 was read by a `codebase-explorer`
agent, L2 by a `web-researcher` agent, L3 by the spec writer; all on
2026-11-24. No image was built and no stack touched.

## L1 (2026-11-24): the game's code, for several versions of a tool

Read in this worktree at `1dae627` (verified in source unless marked
inferred). Paths are relative to the repository root.

**The tools never read `technology.version`.** No match for
`technology` in `tools/` (`*.py`, `*.sh`). The PostgreSQL major is
fixed in three other places: the brick id, the brick folder and literal
paths.

- **One definition per id.** `find_definition` (`tools/gm/model.py`
  :1174–1198) reads `bricks/<id>/brick.yaml` only and refuses a pin
  whose version differs (:1192). `id` must equal the folder name
  (:652). Older brick versions exist only in git.
- **Pins** are read at `model.py:1318`, recorded in the implementation
  as `{brick: {id, version}, image}` (`localimpl.py:1386`), re-checked
  at render (`render.py:897`). `image` is read by fit, deploy,
  snapshot, restart, cleanrestart, history and render; only its
  registry prefix is checked (`model.py:654`).
- **The brick id is a constant**: `POSTGRES_BRICK = "postgres"`
  (`model.py:73`, used at :2421, :5094, :5100, :5186, :5432, :5465,
  :5659), a literal at `model.py:2491`, `fill.py:540`,
  `localimpl.py:78`, `:630` (`is_postgres_node`), `deploy.py:101`,
  `:396` (`CERTIFICATE_BRICK`), `cleanrestart.py:60`.
- **The major as a literal**:
  - tools: `cleanrestart.py:62` (`/var/lib/postgresql/19/data`), `:201`
    (`/usr/lib/postgresql/19/bin/pg_ctl`);
  - the image: `bricks/postgres/Dockerfile:22` already has `ARG
    PG_MAJOR=19`, but :87–88 assert `19.*`, :210 puts
    `/usr/lib/postgresql/19/bin` in `PATH`, and the cron and pgaudit
    package pins (:30, :34) are 19's; `brick.yaml:233` mounts the volume
    at `/var/lib/postgresql/19/data`;
  - the rootfs scripts: `gm-entrypoint:38`, `gm-reload-db:11`,
    `gm-restart-db:13`, `gm-snapshot-db:27`, `clone-standby:35`,
    `check-psql:33`, the s6 `postgres/run:17,21`,
    `profile.d/gm-postgres.sh:2`; `docs/gm.md` in eight places;
  - tests: `run-stack-test.sh:298` asserts `server_version 19.*` (and
    seven more places), every `stack.test.yml` mounting the 19 path
    across seven bricks, `tools/tests/test_coherence.py:1099` and
    three fixtures.
- **Features newer than 13 in the brick's own setup**:
  `reserved_connections` (16; s6 `run:25`, `gm-restart-db:31`),
  `pg_use_reserved_connections` and `WITH INHERIT TRUE` (16;
  `gm-entrypoint:370`), `pg_read_all_data` (14; same line). Inferred:
  the brick fails to start as it is on 13.
- **Fake aging reads 17's views**: `fill.py:169–191` (`EXPORTER_SQL`,
  `pg_stat_checkpointer`, slots' `inactive_since`, `failover`,
  `synced`), `cleanrestart.py:176`, `history.py:89` (counter prefixes),
  `tools/fake_aging/tells.sh:132`, `m1_dump.sh:154`.
- **Faults**: `applies_to` takes exact versions only
  (`EXACT_VERSION_RE`, `model.py:63`, :1157), matched by
  `_applies_to_brick` (:1895). 18 of 40 faults name `postgres`, each
  listing brick versions 0.1.0 to 0.5.1. Tied to a major:
  `purpose-heavy-job-on-database-node` (`pg_stat_checkpointer`, 17),
  `security-crontab-superuser` (`MAINTAIN`, 17); `.tech:314` notes that
  pgaudit 19 logs differently from 18 and that faults reading audit
  lines were re-checked on 19.
- **Options** (`brick.yaml:81`; checked at `model.py:4766`, resolved
  at `localimpl.py:966`, passed as `GM_OPTIONS` by `render.py:679`)
  change a node's setup at start, never its image. A standby is not an
  option but a node field, `standby_of`.
- **Images**: no build script and no build arguments; `fit.py:105`
  prints `docker build -t <image> <brick folder>`, deploy never pulls
  and tells the GM to build (`deploy.py:751`); other hosts get images by
  `docker save | load` (`deploy.py:186`). The tag is the brick version
  by convention only. Recorded sizes: `postgres` 262 MB (v0.2's wave
  log), bastion 199 MB, grafana 845 MB, prometheus about 490 MB,
  postgres-exporter 168 MB; none for the PG 19 image.
- **What players see**: the network overview's System and Applications
  lines come from the `network-overview` skill reading `technology`
  (`.claude/skills/network-overview/SKILL.md:165`), the one consumer of
  it, and an agent skill, not code; scenario handouts and
  `bricks/postgres/docs/player.md:3` say "PostgreSQL 19"; the bastion's
  `PATH` names `19/bin`; the game assistant says "PostgreSQL 19" in both
  definitions (`.claude/agents/game-assistant.md:48,50,222`,
  `.opencode/agents/game-assistant.md:67,69,241`).
- **`.tech`**: TOML, `schema = 1`, a `[stack]` table, 26
  `[[platform]]` entries and 124 `[[ignore]]` entries (`id`, `reason`,
  `approved_by`, `until`). One PostgreSQL entry (:262), version 19.0,
  CPE `cpe:2.3:a:postgresql:postgresql`; pg_cron and pgaudit entries
  tied to 19. `cve-watch` lives outside the repository.
- **The clients** (bastion, pgbouncer, health-check, scheduler, api)
  install `postgresql-client-19` or libpq 19 and assert no 10–18
  package. Inferred: they talk to an older server unchanged (see L2,
  pg_dump). pgCluu 5.0 in the `postgres` image collects from 17 only.
- **Tests and gates**: per-brick stack tests (the postgres one 317
  checks at the v0.6 gate), `check-base.sh` (checks `base:` only), nine
  planted-fault overlays (three on `postgres` faults); 67 scenario and
  fixture pins at `postgres` 0.5.1. No CI: the release gate is a manual
  checklist (v0.6's README, 358–395).
- **Specs already allow a plural**: formats.md :954 ("technology and
  engine version(s)"); concept.md :187 ("one image per engine version
  for both server and client tools", from the prior art);
  bricks-and-faults.md :16 and :155 (a "Versions" fault family:
  outdated engine, hotfix, major upgrade). D263's "variants" are
  domain data, not engines.
- **The scheduler's log** (`bricks/scheduler/docs/gm.md` :700–712):
  every minute `summary minute=... keys=N calls=N errors=N`, then per
  key `calls`, `errors`, `p50_ms`, `p95_ms`, `p99_ms`; per job run
  `status=ok rows=N ms=x` or `status=error sqlstate=S`. A minute with no
  summary is an outage minute. Connections are in `schedule.yaml`,
  hidden from players. `pgbouncer.ini` is player-writable on a fixable
  `pgbouncer` node.

## L2 (2026-11-24): upstream facts

Checked against live official pages, repository indexes and APIs on
2026-11-24. Inferences are marked.

**PostgreSQL support** (postgresql.org/support/versioning;
docs/release/19.0):

| Major | Current minor | Released | End of support |
|---|---|---|---|
| 19 | 19.0 | 2026-11-19 | 2031-11-19 |
| 18 | 18.7 | 2025-09-25 | 2030-11-14 |
| 17 | 17.12 | 2024-09-26 | 2029-11-08 |
| 16 | 16.16 | 2023-09-14 | 2028-11-09 |
| 15 | 15.20 | 2022-10-13 | 2027-11-11 |
| 14 | 14.25 (final) | 2021-09-30 | 2026-11-12 |
| 13 | 13.23 (final) | 2020-09-24 | 2025-11-13 |

- **PGDG for Debian 13** (`trixie-pgdg` amd64 Packages index): 10 to 19
  are published, 13 as `13.23-2.pgdg13+2`. The wiki: "versions down to
  8.2 exist in the repositories for salvaging old installations". EOL
  majors get no upstream fixes. `apt-archive.postgresql.org`'s
  `trixie-pgdg-archive` holds every version ever published, to pin an
  exact older minor.
- **Sizes**: Docker Hub, compressed, amd64: `postgres:13-trixie` 155.8
  MB (last pushed 2025-11-14), 19 169.9 MB; `postgres:19` 477 MB
  uncompressed. PGDG trixie, installed: `postgresql-13` 46.2 MB,
  `postgresql-client-13` 6.8 MB, `postgresql-19` 38.1 MB,
  `postgresql-19-jit` 25.6 MB (separate from 18, only recommended).
  `postgresql-13` hard-depends on `libllvm19` (126.7 MB installed).
  Inferred: 13 costs about 180 MB in a slim image without JIT.
- **The official images' data path**: from 18, `PGDATA` is
  `/var/lib/postgresql/NN/docker` with the volume at
  `/var/lib/postgresql`, so `pg_upgrade --link` works across majors.
- **`pg_upgrade`** (docs/19/pgupgrade.html): sources from 9.2; modes
  `--copy` (default), `--link`, `--clone`, `--copy-file-range` (17),
  `--swap` (18, destructive to the old cluster once transfer starts);
  `--check` runs against a live old server, with the mode flag for the
  mode's checks. Blockers: reg\* columns, missing or incompatible
  extension libraries, **checksum mismatch** (18's `initdb` enables
  checksums by default; `--no-data-checksums` to match), new in 19
  `btree_gist` indexes on `inet`/`cidr` and names with CR/LF. From 18
  optimizer statistics are carried (not extended statistics, not
  cumulative counters); the docs recommend `vacuumdb --all
  --analyze-in-stages --missing-stats-only`, then `--analyze-only`.
  Inferred: `pg_stat_statements` counters do not survive. Debian's
  `pg_upgradecluster` handles checksums and rewrites removed settings
  (salsa.debian.org postgresql-common, `pg_upgradecluster` :577).
- **`pg_dump`** dumps servers back to 9.2, never newer than itself; 19
  forces `standard_conforming_strings` on, so dumps made with it off by
  an older `pg_dump` will not load.
- **Logical replication 13 to 19** (docs/19/logical-replication-
  restrictions.html): no DDL, **no large objects**, tables only; no
  `UPDATE`/`DELETE` without a replica identity; 19's sequence sync
  needs a 19 publisher, so from 13 sequences are set by hand. Logical
  slots and subscriptions are carried by `pg_upgrade` only from a 17+
  source; physical slots never. `pg_createsubscriber` (17+) needs one
  major on both sides.
- **Standbys after `pg_upgrade`**: rebuild, or `rsync --hard-links
  --size-only`, after link mode only.
- **CVEs after 13's end** (postgresql.org/support/security/13): the last
  fixed in 13.23 are CVE-2025-12817 and -12818. Later advisories say
  "versions before 18.2, 17.8, 16.12, 15.16, and 14.21 are affected";
  13 was not evaluated. Inferred, very likely affecting 13.23:
  CVE-2026-2006 (multibyte length validation, code execution, 8.8),
  CVE-2026-2005 (pgcrypto heap overflow, 8.8), CVE-2026-6478 (MD5
  timing channel, 6.5, naming "MD5-hashed passwords originating in
  upgrades from PostgreSQL 13 or earlier"). CPE form
  `cpe:2.3:a:postgresql:postgresql:13.23`.
- **Upgrade traps by version** (docs/release/NN.0):
  - 14: `password_encryption` defaults to `scram-sha-256` (existing MD5
    hashes carry over); postfix operators removed.
  - 15: `PUBLIC` loses `CREATE` on `public` (an upgraded database keeps
    its old ACL, a new one does not); `stats_temp_directory` and
    exclusive backup mode removed; per-database collation versions.
  - 16: `vacuum_defer_cleanup_age`, `promote_trigger_file` removed.
  - 17: `old_snapshot_threshold`, `db_user_namespace` removed;
    `pg_stat_bgwriter` columns moved; `pg_stat_statements` I/O columns
    renamed.
  - 18: checksums on by default; MD5 deprecated with warnings;
    statistics carried by `pg_upgrade`; `--swap`.
  - 19: RADIUS removed; `escape_string_warning` removed; `io_workers`
    replaced; `standard_conforming_strings` forced on; JIT off by
    default; `max_locks_per_transaction` 64 to 128 with the lock
    memory computed differently; new `pg_upgrade` blockers.
  - Every jump: `ALTER EXTENSION ... UPDATE`; rebuild standbys. A
    collation (C library) trap needs an older Debian on the old side:
    13 and 19 on Debian 13 share glibc 2.41.
- **MySQL** (endoflife.date/mysql, updated 2026-10-31; Oracle's
  October 2026 GA post): 8.0 ended 2026-04-30 (last 8.0.46); LTS lines
  8.4 (8.4.13) and 9.7 (9.7.4, the newest); innovation now
  calendar-numbered (26.10.0). `mysql:8.4` is on Oracle Linux 9 slim,
  231 MB compressed. Debian 13's `default-mysql-server` is MariaDB
  11.8.9; Oracle's APT repository serves trixie with `mysql-8.4-lts`,
  `mysql-9.7-lts` and `mysql-innovation`, no 8.0.
- **MariaDB** (endoflife.date/mariadb): LTS 11.8 (to 2028-06) and 12.3
  (to 2029-06). Its differences from MySQL (authentication defaults,
  no `utf8mb4_0900_*` collations, JSON as `LONGTEXT`, native sequences)
  are general knowledge, not checked one by one.
- **MySQL to PostgreSQL tools**: pgloader's last v3 release is 3.6.9
  (2022-10-24); Debian 13 ships 3.6.10-4; a v4 JVM rewrite is a
  pre-release (2026-06-20). Its MySQL driver failed on
  `caching_sha2_password` (issue #782); upstream qmynd fixed it in
  December 2024, but Debian 13's `cl-qmynd` is from 2018. Inferred, not
  tested: Debian 13's pgloader cannot log in to an 8.4 default account.
  `mysql_native_password` is disabled by default in 8.4 and removed in
  9.0 (dev.mysql.com 8.4 manual). Alternatives: pg_chameleon (v2.0.21,
  2025-01), Debezium, `mysqldump --compatible` and hand editing.
  PostgreSQL to MySQL has no pgloader-like tool.
- **MySQL pitfalls** (dev.mysql.com 8.4 `sql_mode`; pgloader README):
  zero dates (pgloader maps them to `NULL`); 8.4's default `sql_mode`
  has `ONLY_FULL_GROUP_BY` and `STRICT_TRANS_TABLES`, legacy data may
  predate them; 8.4's default collation `utf8mb4_0900_ai_ci` is case-
  and accent-insensitive; `utf8` is `utf8mb3`; `lower_case_table_names`
  is set at initialisation only; `TIMESTAMP` is stored as UTC,
  `DATETIME` naive; `'1abc' = 1` is accepted by MySQL, an error in
  PostgreSQL.

Sources: postgresql.org/support/versioning/, /docs/release/19.0/,
/docs/release/18.0/, /docs/19/pgupgrade.html,
/docs/19/logical-replication-restrictions.html,
/docs/19/logical-replication-upgrade.html,
/docs/19/app-pgcreatesubscriber.html, /support/security/;
wiki.postgresql.org/wiki/Apt; apt-archive.postgresql.org;
endoflife.date/mysql, /mariadb;
blogs.oracle.com/mysql/mysql-october-2026-ga-releases-now-available;
dev.mysql.com/doc/refman/8.4/en/native-pluggable-authentication.html;
github.com/dimitri/pgloader/releases;
github.com/docker-library/docs (postgres/content.md);
hub.docker.com/_/postgres, /_/mysql.

## L3 (2026-11-24): how a game is exposed

Read in this worktree's specs at `1dae627`, for the owner's direction on
relaxing `.tech` (versions-draft §8). Verified in the specs; not
re-checked against a running game.

- **The bastion publishes the only ports**: SSH, and its web front's
  port, in host mode, never through the routing mesh, so no other node
  is reachable from outside directly (planes-and-access.md :17–31,
  :160; D35, D68, D77).
- **The web front proxies other nodes' UIs** (Grafana, Prometheus,
  pgwatch, the documentation site, the status pages) under HTTP basic
  authentication on the per-game tools password, plain HTTP
  (planes-and-access.md :23–31; D79). Those nodes are exposed one hop
  removed.
- **Hosts**: armenelos and the VPS share a Tailscale network; the VPS
  is shared with public applications (platform.md :37, :45; D159). A
  game whose bastion lands on the VPS publishes its ports there.
- **The swarm's overlay ports** (2377, 7946, 4789) are between the
  hosts; platform.md :284 notes overlays can be encrypted. Whether the
  game's overlay is encrypted was not checked.
- **`.tech`'s weight today**: 124 `[[ignore]]` entries, each with a
  reason, an approver and an `until` (L1).
