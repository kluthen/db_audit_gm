# Decisions

Append-only. Look an entry up by its ID; don't read the log whole. Each
entry links to the document that now states the ruling.

Archived, verbatim, with where each one now lives in its milestone's
README:

- D1–D54 (v0.1):
  [archive/v0.1/decisions-D1-D54.md](archive/v0.1/decisions-D1-D54.md),
  mapped in [archive/v0.1/README.md](archive/v0.1/README.md#where-it-now-lives).
- D55–D106 (v0.2):
  [archive/v0.2/decisions-D55-D106.md](archive/v0.2/decisions-D55-D106.md),
  mapped in [archive/v0.2/README.md](archive/v0.2/README.md#where-it-now-lives).
- D108–D112 and D114–D189 (v0.3):
  [archive/v0.3/decisions-D108-D112.md](archive/v0.3/decisions-D108-D112.md)
  and [archive/v0.3/decisions-D114-D189.md](archive/v0.3/decisions-D114-D189.md),
  mapped in [archive/v0.3/README.md](archive/v0.3/README.md#where-it-now-lives).
- D190–D191, D193–D195, D197–D200, D202–D231, D239–D247, D252–D258,
  D281–D284, D305 and D310–D313 (v0.4), one file per range in
  [archive/v0.4/](archive/v0.4/README.md#archived-files), mapped in
  [archive/v0.4/README.md](archive/v0.4/README.md#where-it-now-lives).
- D107, D113, D192, D196, D201, D233–D238, D248–D251, D260–D280,
  D285–D304, D306–D309 and D314–D476 (v0.5), one file per range in
  [archive/v0.5/](archive/v0.5/README.md#archived-files), mapped in
  [archive/v0.5/README.md](archive/v0.5/README.md#where-it-now-lives).
- D480–D544, D548, D578–D600 and D602 (v0.6), one file per range in
  [archive/v0.6/](archive/v0.6/README.md#archived-files), mapped in
  [archive/v0.6/README.md](archive/v0.6/README.md#where-it-now-lives).
- D545–D547, D549–D577 and D603–D615 (v0.7), one file per range in
  [archive/v0.7/](archive/v0.7/README.md#archived-files), mapped in
  [archive/v0.7/README.md](archive/v0.7/README.md#where-it-now-lives).
- D616–D624, D674–D676 and D838 (v1.0), one file per range in
  [archive/v1.0/](archive/v1.0/README.md#archived-files), mapped in
  [archive/v1.0/README.md](archive/v1.0/README.md#where-it-now-lives).
- D625–D629, D631–D643, D678, D680–D694, D699–D710, D712–D724,
  D727–D733, D751–D755 and D760–D765 (v1.1), one file per range in
  [archive/v1.1/](archive/v1.1/README.md#archived-files), mapped in
  [archive/v1.1/README.md](archive/v1.1/README.md#where-it-now-lives).
- D644–D673, D677, D679, D766–D836 and D839 (v1.2), one file per range
  in [archive/v1.2/](archive/v1.2/README.md#archived-files), mapped in
  [archive/v1.2/README.md](archive/v1.2/README.md#where-it-now-lives).
- D734, D736–D739, D756–D758, D885–D892, D900–D903, D905–D914,
  D916–D917 and D939–D944 (v1.4), one file per range in
  [archive/v1.4/](archive/v1.4/README.md#archived-files), mapped in
  [archive/v1.4/README.md](archive/v1.4/README.md#where-it-now-lives).

Archived IDs keep their meaning and are cited as they are. Never issued:
D232 and D259 (v0.4); D337, D341, D359, D371, D392, D429, D430 and D470
(reserved during v0.5 and never used); D477–D479 (set aside for v0.5's
close, unused at its archive); D526 (reserved during v0.6's wave 2,
never used), D531 and D579 (reserved during v0.6's build, never used); D695–D698 and
D711 (reserved during v1.1's build, never used); D725 holds no entry;
D630 and D837 (reserved during v1.2, never used).
The live entries below: D601, v0.6's last, kept live until what it
rules is done: O298 (O299 done, D613; ISS-009 resolved, D618). D726, a standing rule: `dev` is pushed as `main` is, on the owner's word
only. D840 to D884, v1.3's, kept live until its archive. D735, the
roadmap's v1.5, D740 to D750 and D759, its rulings and v1.6's, live
until their versions' archives, with D946, their approval; D904,
`vet-noshow-calls`, outside any version; D915 and D918 to D938, v1.4.1's, live until its
archive; D945, v1.4's release, written at its archive.
D885 to D888 were D752 to D755 on branch `v1.4-spec` until 2026-12-09,
renumbered at the merge of `dev`. D893 to D899 were left on that branch
to v1.3's release gate (branch `v1.3-rg`) and hold no entry.
Take the next number from `doc-ids`; no ID is reused.

- **D601 (2026-11-20, the owner, G11: wave 4's items, all as
  proposed):** D595's two readings and f8's `counter_per_call` (4 a
  call) confirmed; O298 ruled (pgaudit in `lab` and `portal`, a later
  build), O299 ruled (the owner amends his grid, the copy refreshed);
  ISS-009 fixed in v0.7. Now in: [open-questions.md](open-questions.md) O298, O299;
  [ISS-009](../issues/ISS-009_20261120_scenario_document_template_gaps.md); [release notes](versions/v0.6/README.md#release-notes).
- **D726 (2026-11-28, the owner; form by spec-writer): push both.**
  `dev` is pushed to the public remote as well as `main` (published from
  `dev` through `publish-main`), its answers public: "true game will be
  spawned by the end users, these here are test subjects". Reverses
  D575's last clause (`dev` off the public remote); pushes still run
  only on the owner's word. Now in: [v0.7 master spec](versions/v0.7/master-spec.md#16-deferred-items-open-questions-and-points-left-to-the-build)
  16.
- **D840 (2026-12-08, the owner, "ok follow your recomendations i
  agree", on PM-Q1): v1.3 is opened as provider moves, framing C: both
  directions executed,** the plan-only form included, none of the server
  lifecycle. The research record `research/provider-moves/` is closed.
  Now in: [v1.3 master spec](versions/v1.3/master-spec.md) 1, 2;
  [v1.3's page](versions/v1.3/README.md).
- **D841 (2026-12-08, the owner, PM-Q2 as recommended): a move is
  between self-managed PostgreSQL (no provider, or a `vm` server) and a
  Fogbank managed server, either way;** managed to managed and a second
  provider out. Now in: [master spec](versions/v1.3/master-spec.md) 5.1.
- **D842 (2026-12-08, the owner, PM-Q3 as recommended): the target is
  pre-provisioned by the scenario,** resizable by the players; no
  server creation. Now in: [master spec](versions/v1.3/master-spec.md) 9.4.
- **D843 (2026-12-08, the owner, PM-Q4 as recommended): the source is
  retired by a report with its saving,** judged as a cost finding; no
  delete action. Now in: [master spec](versions/v1.3/master-spec.md) 9.1, 9.3.
- **D844 (2026-12-08, the owner, PM-Q5 as recommended): logical
  replication is opened out of a managed server,** behind a static
  switch and a replication grant, physical replication kept out; D853
  rules the form after the prototype. Now in:
  [master spec](versions/v1.3/master-spec.md) 6.
- **D845 (2026-12-08, the owner, PM-Q6 as recommended): a panel action
  through which the application team takes a new password,**
  `set-app-password`; the applications' passwords are never handed to
  the players. Now in: [master spec](versions/v1.3/master-spec.md) 7.
- **D846 (2026-12-08, the owner, PM-Q7 as recommended): egress is a
  data-transfer-out rate on the price list and budget page, a planning
  figure, not metered,** with an exit waiver in Fogbank's documentation.
  Now in: [master spec](versions/v1.3/master-spec.md) 8.
- **D847 (2026-12-08, the owner, PM-Q8 as recommended): no migration
  tool beyond PostgreSQL's own** (no DMS-like service, no pgcopydb).
  Now in: [master spec](versions/v1.3/master-spec.md) 2.
- **D848 (2026-12-08, the owner, PM-Q9 as recommended): no endpoint or
  DNS alias;** `repoint-apps` and the players' pooler cover the cutover.
  Now in: [master spec](versions/v1.3/master-spec.md) 2.
- **D849 (2026-12-08, the owner, PM-Q10 as recommended): the location
  trap is a catalogue row,** judged as a governance finding; no regions
  in the provider. Now in: [trap catalogue](versions/v1.3/trap-catalogue.md) 3.
- **D850 (2026-12-08, the owner, PM-Q11 as recommended): the example
  scenario is played out of managed, in skerrow-ferries-cloud's world;
  into managed is a short fixture.** Now in:
  [master spec](versions/v1.3/master-spec.md) 11.
- **D851 (2026-12-08, the owner, "v1.3 first, then 1.4 and 1.5", on
  PM-Q12): the build order is v1.3, then v1.4, then v1.5.** Replaces the
  research's "whichever is approved first builds first". v1.4 and v1.5
  rebase on v1.3; v1.3 writes the shared logical-slot fault that v1.5
  reuses. Now in: [roadmap](versions/README.md);
  [master spec](versions/v1.3/master-spec.md) 10, 17.
- **D852 (2026-12-08, the owner, PM-Q13 as recommended): server
  lifecycle is a later version of its own, not numbered,** with a report
  on a spawned instance and a managed major upgrade. Now in:
  [master spec](versions/v1.3/master-spec.md) 19.
- **D853 (2026-12-08, the owner's top-level session under the owner's
  delegation, on the PM-Q5 prototype): logical replication out stays, with seven
  mitigations:** `REPLICATION` only on a provider-made role; `pg_hba`
  pinning it to one database and the destination, physical `reject`;
  the SQL slot functions revoked, a drop-slot action; slot bounds;
  `log_replication_commands` on, a physical command out of bounds and
  checked at evaluation; the role revoked at the move's end; the
  residual `BASE_BACKUP` path a known limit, no `.tech` entry. Why: the
  prototype showed `pg_hba.conf` closes physical connections but not
  physical commands on an open logical walsender. Closes O380. Now in:
  [master spec](versions/v1.3/master-spec.md) 6.2–6.4;
  [access model](versions/v1.3/access-model.md) 11.
- **D855 (2026-12-08, the owner's top-level session under the owner's
  delegation, on the independent review's REJECT of the v1.3 master
  spec): four blocking points and five notes settled.** The managed
  `pg_hba.conf` rule refuses network `replication` lines only, the local
  `postgres` line kept for the snapshot; the out-of-bounds check counts
  only physical commands after the hand-over, by a role other than
  `postgres`, off the local socket, with `log_line_prefix` kept to a
  timestamp and `%u` by refusal; `log_min_messages` bounded at `log`
  and taken from `admin` while the switch is on, changing v1.1's
  envelope (`log`, the exact bound, amended from `error` the same day),
  a value above it found in force reported out of bounds; the assistant
  denied both password files. Notes: the staged
  password's storage the build's, under a constraint; the role set by a
  SCRAM verifier; the walsender's reach narrowed; Give the password
  valid when stopped; the switch's lines' placement the build's. Now in:
  [v1.3 master spec](versions/v1.3/master-spec.md) 6.2, 6.4, 6.6, 7, 9.2, 12–14, 18, 19;
  [access model](versions/v1.3/access-model.md) 5, 7, 8, 11, 12.
- **D856 (2026-12-08, the owner's top-level session as wave driver,
  under the owner's delegation "you're allowed to run the waves without
  interruption"; not the owner's own approval): v1.3's master spec,
  access model and trap catalogue approved as they stand at `516ccc2e`,**
  after the independent re-review's OKAY, with the five points v1.3's
  page put for approval: D853 and D855, the password drop, the example
  `skerrow-ferries-repatriation`, the names and figures chosen. The
  owner may revisit any of them. Now in:
  [v1.3 master spec](versions/v1.3/master-spec.md) status;
  [v1.3's page](versions/v1.3/README.md).
- **D857 (2026-12-08, the wave driver under the owner's delegation, on
  the re-review's three notes): a restart's loss of the walsender log
  before it is an accepted limit; the provider's default
  `log_line_prefix` sits in the parameter set's file, included last;
  the out-of-bounds check counts from the game's first hand-over.** Now
  in: [master spec](versions/v1.3/master-spec.md) 6.4;
  [access model](versions/v1.3/access-model.md) 11.
- **D858 (2026-12-08, the owner's top-level session as wave driver,
  under the owner's delegation "you're allowed to run the waves without
  interruption"; not the owner's own approval): v1.3's build plan v1
  approved as written,** with its three choices confirmed: chunk 7's
  proposed traps for the fixture, the pick left to the chunk owner; the
  example's `aging.minimum` at most 8 hours; no intent or data
  preflight. Clears G1. The owner may revisit it. Now in:
  [build plan](versions/v1.3/build-plan.md) gates.
- **D859 (2026-12-08, spec-writer for the wave driver, capture W1):
  what the spec left to the loader and the panel's template is fixed.**
  A `provider-move` carries a `direction`, its methods are the three
  named, `egress` and `retirement` only where the source is Fogbank's;
  `keep`'s words `backups` and `monitoring`; chunk 1 owns the
  replication settings' list, envelopes and log rules, which chunk 3
  calls; `cutover-password` sits after Stop, is refused in place, and a
  failed drop names its file in the history. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §1.1–§1.5;
  [build plan](versions/v1.3/build-plan.md) chunks 1, 3.
- **D860 (2026-12-08, spec-writer for the wave driver, capture W1): the
  staged password lives in the scheduler program's memory, and for a
  restart of the program in a root-only file on the node's `/run`, fed
  back on its standard input;** a repoint takes the password staged for
  the node, else the one last used there, else the current one. Chosen
  over the GM's side, which a press-to-repoint gap and a loop restart
  would have to bridge. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §1.6.
- **D861 (2026-12-08, spec-writer for the wave driver, capture W1):
  `postgres` 0.8.0's managed mode** sets `log_replication_commands` in
  the provider's trailer, opens `pg_hba.conf` with the provider's empty
  marked block, and revokes the slot functions by name at initdb; the
  provider's default prefix is the seeds' usual one with `%m`. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §1.3, §1.7.
- **D862 (2026-12-08, spec-writer for the wave driver, capture W2): a
  `managed-db` server's service renders `endpoint_mode: dnsrr`; the
  provider writes the destination's task address `/32`; players and
  subscriptions connect to `<server>`.** Through a VIP swarm shows every
  client on a host as the load balancer (measured), so master spec
  6.2's intent holds only without it. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.1.
- **D870 (2026-12-08, spec-writer for the wave driver, capture W2):
  wave 1's three departures the driver accepted are written into W1:**
  the `credentials` prefix `panel.use[cutover]`, the revocations in
  `postgres`, `template1` and `template0`, the slot fault without an
  `engines` range. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §1.4, §1.7, §1.8, §2.11.
- **D871 (2026-12-08, the owner: "you're allowed to work up to 3 chunk
  at a time"): κ = 3 for v1.3 from wave 2,** replacing D703's one at a
  time; Docker stays serialised by the lock. Wave 2 runs 3, then 4 and
  6; wave 3 runs 8, then 9 and 10. Now in:
  [build plan](versions/v1.3/build-plan.md) v3, waves and workflow deltas.
- **D872 (2026-12-08, spec-writer for the wave driver, capture W2): the
  switch's settings and the defaults (slot bounds, prefix) are the
  provider's own lines in the include, before the set's;** the switch is
  pending while they are; `admin`'s `SET` on `log_min_messages` is
  revoked and granted back in the edit that turns the switch, not at
  the reboot. Now in: [v1.3 interfaces](versions/v1.3/interfaces.md) §2.2, §2.3.
- **D873 (2026-12-08, spec-writer for the wave driver, capture W2):
  turning the switch off is refused while a replication role exists**
  ("replication roles exist on `<server>`: drop them first"), a refusal
  master spec 6.5 lacks: a role's walsender outlives the switch, and the
  log's bound with it. The owner may revisit it. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.2.
- **D874 (2026-12-08, spec-writer for the wave driver, capture W2): the
  requests' mechanics:** three more refusals (a role name over 63
  bytes, the destination the server itself, the destination not
  running); the block records each destination and is refreshed by a
  hook between changes; the credentials file is libpq keywords; a drop
  runs `DROP OWNED` and leaves the file. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.4–§2.6.
- **D875 (2026-12-08, spec-writer for the wave driver, capture W2): the
  state's `replication` block shows the switch, the bounds in force,
  roles and slots, never an address; the transfer-out rate is a
  top-level `transfer_out` key,** and `fogbank.bill` is unchanged:
  nothing is metered. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.7, §2.9.
- **D876 (2026-12-08, spec-writer for the wave driver, capture W2): a
  move check reads what the answer key lists from its own `end_state`
  entry's `expect:`,** with the direction, `keep`, the hand-over, the
  switch's spans and the prefixes as variables; eleven standard
  `move-*.sh` scripts; chunk 6 takes `model.py` for it. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.10.
- **D877 (2026-12-08, the owner, resuming after the pause: "limit
  number of parallel chunk to 2"): κ = 2 for v1.3 from now on, wave 2
  and wave 3,** superseding D871's κ = 3; Docker stays serialised by the
  lock. The run orders are unchanged: wave 2 runs 3, then 4 and 6; wave
  3 runs 8, then 9 and 10. Now in:
  [build plan](versions/v1.3/build-plan.md) v4, waves and workflow deltas.
- **D878 (2026-12-08, the wave driver under the owner's delegation,
  chunk 6, 85110f34): three readings of the move's checks.** Within
  bounds counts `BASE_BACKUP` and any `START_REPLICATION` or
  `CREATE_REPLICATION_SLOT` without `LOGICAL` (`pg_receivewal` names no
  `PHYSICAL`); move-ownership takes `public` left to `pg_database_owner`
  as owned, array and row types following their base object;
  move-within-bounds exits 2 on an unreadable physical-command line, a
  move into managed, or an empty `CHANGE_HANDOVER_AT`; two known limits
  noted. Now in: [v1.3 master spec](versions/v1.3/master-spec.md) 6.4, 9.2;
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.10.
- **D879 (2026-12-09, spec-writer for the wave driver, capture W3): the
  scenario document's `## Changes` shows a `provider-move`'s move
  fields** (direction and ends, the switch at hand-over, egress with the
  rate's figure and the servers staying, the retirement's saving), each
  check's `expect:`, and a **Missing** line for §3.2's rules; a
  scenario without a move keeps its document byte for byte. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §3.1.
- **D880 (2026-12-09, spec-writer for the wave driver, capture W3): the
  retirement's judged saving is the source's monthly bill at its
  planted type, computed by `fogbank.price`;** no answer-key key holds
  it, as wave 1 built none. The egress `estimate` is the volume times
  the listed rate, and the story keeps the change stream under a fifth
  of the size so every accepted method lies within ±25%. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §3.1, §3.2 steps 6, 7.
- **D881 (2026-12-09, spec-writer for the wave driver, capture W3):
  `pg-logical-slot-retained` and the switch-off trap exclude each other
  on one managed source,** since the planted slot needs the switch on in
  `set` (§1.8). Chunk 10 keeps the switch off (master spec 9.4's
  default, and the version's headline mechanic played in G4); its
  slot-left-behind trap is the players' own, judged by
  `move-no-slot.sh`. DoD item 9 is already met by chunk 7. The GM's
  pick: the owner may reverse it. Now in:
  [build plan](versions/v1.3/build-plan.md) v5, chunk 10;
  [v1.3 interfaces](versions/v1.3/interfaces.md) §3.2 step 8.
- **D882 (2026-12-09, spec-writer for the wave driver, capture W3): a
  move's preparation rules:** out of managed, `keep` names `backups` and
  `monitoring`, the end state carries the five out-of-managed checks,
  `cutover` takes `credentials: true` and the panel path
  `cutover-password`; into managed, `credentials` stays off unless the
  story rotates a password; the location row needs a scenario-only
  fault definition. Held by the skills and the document, not the
  loader. Now in: [v1.3 interfaces](versions/v1.3/interfaces.md) §3.2.
- **D884 (2026-12-09, spec-writer for the wave driver, from chunk 9's
  finding): the panel lint masks the scenario's node names in a player
  field before matching fault parameter values;** a node's name is on
  the network overview, so the move faults' `target` may be named.
  Spoiler words, fault ids and titles still match the unmasked field.
  Chunk 11 builds it. Now in: [v1.3 interfaces](versions/v1.3/interfaces.md)
  §3.4; [build plan](versions/v1.3/build-plan.md) v6, chunk 11.
- **D735 (2026-12-02, the owner, relayed by the top-level session): v1.5
  is other databases and data-pipeline tools:** MySQL (placing D672's
  "version not set"), TimescaleDB and columnar databases (out of D47's
  "beyond v1.0" list), Kafka and the like, dbt and the like. Research on
  branch `research/v1.5-engines`. Now in: [versions/README.md](versions/README.md) (roadmap).
- **D740 (2026-12-02, the owner; O344): v1.5 is split in two:** v1.5,
  pipelines around PostgreSQL (dbt, streaming, TimescaleDB); v1.6, other
  engines (ClickHouse, MySQL), which share the non-PostgreSQL GM tooling.
  The order inside v1.6 is O352. Closes O344. Now in:
  [research/v1.5-engines/open-questions.md](research/v1.5-engines/open-questions.md)
  (O344), [README](research/v1.5-engines/README.md).
- **D741 (2026-12-02, the owner; O351): recommendations are a game
  goal,** "do not migrate" included: a `propose` change's answer key
  names the expected recommendation. Closes O351. Now in:
  [research/v1.5-engines/mysql.md](research/v1.5-engines/mysql.md) 3.2, 8.
- **D742 (2026-12-02, the owner; O350, against the recommendation):
  migrations in both directions are game subjects, carried out,** MySQL
  to PostgreSQL and PostgreSQL to MySQL; revises D654's "MySQL to
  PostgreSQL only" (MariaDB stays out). Closes O350; the reverse tool is
  O353. Now in: [research/v1.5-engines/mysql.md](research/v1.5-engines/mysql.md) 1, 3.2, 7.2.
- **D743 (2026-12-02, the owner): coexistence is MySQL's default shape
  in scenarios:** estates run both engines for diverse reasons (tools
  shipping on MySQL, acquisitions), and players navigate either;
  migration and recommendation missions sit on top. Now in:
  [research/v1.5-engines/mysql.md](research/v1.5-engines/mysql.md) 1.1, 8.
- **D744 (2026-12-02, the owner, "agreed for the other tools"; O337):
  ClickHouse is the columnar engine,** one server on the game's base;
  pg_duckdb a later `postgres` option, a DuckDB file only an artefact.
  Closes O337. Now in: [research/v1.5-engines/columnar.md](research/v1.5-engines/columnar.md) 1, 2.
- **D745 (2026-12-02, the owner; O338): Apache Kafka 4.4, one KRaft
  node in combined mode, not Redpanda,** whose Community Edition went
  proprietary in November 2026. Closes O338. Now in:
  [research/v1.5-engines/streaming.md](research/v1.5-engines/streaming.md) 2.1.
- **D746 (2026-12-02, the owner; O339): MySQL's engines are 9.7
  `current` and 8.4 `supported`, no 8.0;** amends D654's first
  engine, not its brick. Closes O339. Now in: [research/v1.5-engines/mysql.md](research/v1.5-engines/mysql.md) 2, 3.1.
- **D747 (2026-12-02, the owner; O340): TimescaleDB's PostgreSQL 19
  support is re-checked when its spec is written;** without it,
  TimescaleDB runs on an 18 engine of the `postgres` brick (v1.2's
  engines). Closes O340. Now in: [research/v1.5-engines/timescaledb.md](research/v1.5-engines/timescaledb.md) 2, 3.1.
- **D748 (2026-12-02, the owner's rule, not a legal ruling; O341):
  TimescaleDB's TSL build for local games;** before hosting a
  TimescaleDB game for others, ask the owner, or use the Apache build
  there with the reduced trap list. Closes O341. Now in:
  [research/v1.5-engines/timescaledb.md](research/v1.5-engines/timescaledb.md) 2.
- **D749 (2026-12-02, the owner; O343): dbt Core 1.x with
  dbt-postgres** (1.12, then 1.13); dbt 2 cannot target PostgreSQL;
  SQLMesh a later variant. Closes O343. Now in:
  [research/v1.5-engines/transformations.md](research/v1.5-engines/transformations.md) 1.
- **D750 (2026-12-02, the owner; O342, O345–O349): the technical
  defaults as proposed:** no Fogbank managed MySQL in v1.6; a
  `sql-exporter` brick for job metrics; roles `warehouse` (new),
  `queue`, `transformer`; no ClickHouse replication at first; `kcat`,
  Oracle's `mysql`, `clickhouse-client` or `curl`, no Kafka web UI;
  Debezium Server before Connect. Closes them. Now in:
  [research/v1.5-engines/open-questions.md](research/v1.5-engines/open-questions.md).
- **D759 (2026-12-02, the owner): the game assistant executes no query
  or command against any engine or tool** (PostgreSQL, MySQL,
  ClickHouse, Kafka's `kcat`, dbt): it drafts them for the players.
  Confirms v0.7's access rule for every engine; the research's `mysql
  -e` read verbs for it are rejected ("no, indeed the assistant isn't
  allowed to execute any query"). Now in:
  [v1.6 master spec](versions/v1.6/master-spec.md) 14,
  [v1.5 master spec](versions/v1.5/master-spec.md) 12.
- **D904 (2026-12-17, the owner): aldermoor-centre gains a seventeenth
  purpose, vet-noshow-calls, as the reference pipeline for an external
  data-governance course file.** It has no fault and is outside v1.3's
  scope. v1.3's release must be published from a commit that does not
  contain it. Now in: [purposes/vet-noshow-calls/gm.md](../purposes/vet-noshow-calls/gm.md);
  [aldermoor-centre's scenario.yaml](../scenarios/aldermoor-centre/scenario.yaml)
  `purposes:`.
- **D915 (2026-12-21, the owner): a version right after v1.4, provisionally
  v1.4.1, for a repeatable procedure to add supported versions of a
  brick's tool, reachable by the GM.** A procedure, not a one-off
  addition of PostgreSQL 15 and 17; for any brick, `bastion`, `api` and
  `scheduler` possibly excepted. Its design is not ruled (O386–O393).
  Now in: [versions/v1.4.1/](versions/v1.4.1/README.md).
- **D918 (2026-12-22, the owner): security does not limit added
  versions.** "security within the game isn't much of an issue: the game
  by itself isn't exposed to internet and is temporary." Reading: any
  version of any brick, web-front tools included (widens D836). Closes
  O387. Now in: [proof.md](versions/v1.4.1/proof.md#security-d918).
- **D919 (2026-12-22, the owner): contributing added versions comes
  later.** "maybe we should push request to gather new versions later."
  Reading: the record stays in the clone with a copy in the scenario, and
  can later be sent upstream (O396). Closes O388. **Reading replaced by
  D929.**
- **D920 (2026-12-22, the owner): v1.4.1 ships no new version, tools for
  PostgreSQL 13 excepted.** "we won't add new version in this setup
  except ... tooling adapted to pg13 if that's not already done." Closes
  O389; which bricks get a recipe is O394. Now in:
  [proof.md](versions/v1.4.1/proof.md#tools-on-postgresql-13).
- **D921 (2026-12-22, the owner): a tool that does not fit the database's
  version is never offered.** "if the tool isn't adaptable to the db
  version then it can't be proposed." Handwritten substitutes go to a
  later version (O395). Closes O390. Now in:
  [proof.md](versions/v1.4.1/proof.md#tools-against-databases-d921).
- **D922 (2026-12-22, the owner): the PL/pgSQL module on added versions,
  the cloud later.** "pl/sql yes, cloud ... in a later version. but
  expect cloud version to be selectable as well." Reading: from 13,
  widening D902; the formats leave room for the managed mode. Closes
  O391. Now in: [master spec](versions/v1.4.1/master-spec.md#2-scope).
- **D923 (2026-12-22, the owner): upgrade missions between added versions
  are allowed.** "of course they are allowed." Reading: between two
  servers and in place. Closes O392. Now in:
  [proof.md](versions/v1.4.1/proof.md#upgrades-between-added-versions-d923).
- **D924 (2026-12-22, the owner): the version is v1.4.1, and its goal is
  the streamlining.** "1.4.1: really the major objective for this version
  is to streamline 'adding a version' to a brick." Its scope is tested
  against that. Closes O393. Now in:
  [versions/v1.4.1/](versions/v1.4.1/README.md#the-goal-the-owner-d924).
- **D925 (2026-12-22, the owner: "otherwise agreed"): what passes before a
  hand-over on an added version.** The brick's own test at the addition,
  then the scenario's faults by the hand-over check every game runs; no
  catalogue run at each addition. Closes O386 (a). Now in:
  [proof.md](versions/v1.4.1/proof.md#three-levels).
- **D926 (2026-12-22, the owner: "otherwise agreed"): four bricks get a
  recipe in v1.4.1:** `postgres`, `postgres-exporter`, `pgwatch` and
  `prometheus`, the last as data only, to test the goal; the others give
  their reason. Closes O394 (a). Now in:
  [grounding.md](versions/v1.4.1/grounding.md#brick-by-brick).
- **D927 (2026-12-22, the owner: "otherwise agreed"): the readings of
  D918 to D923 are confirmed,** the PL/pgSQL module on 13 by name, which
  widens D902. Now in:
  [v1.4.1's page](versions/v1.4.1/README.md#the-owners-answers-2026-12-21-and-22).
- **D928 (2026-12-22, the owner): faults and tests work on every version
  unless a range says otherwise.** "Unless specify we will expect those to
  work for all, but add appropriate field in the scheme to handle that."
  The field is v1.2's `engines:`; how it is carried out is `(proposed)`.
  Now in: [ranges.md](versions/v1.4.1/ranges.md).
- **D929 (2026-12-22, the owner): an added version is filed in the brick,
  in the repository.** "when a new version is being added to our system,
  it get filed appropriately in the repos, and eventually pushed with a
  merge request"; ours "land in the dev". The restated model, nothing
  sent without the person's word: "yes that's exactly what i meant".
  Replaces D919's reading. Now in:
  [master spec](versions/v1.4.1/master-spec.md#4-a-version-in-the-brick).
- **D930 (2026-12-22, the owner: "otherwise i agree with your
  propositions"): the architect's ten recommendations,** in the form the
  reworked design gives them (releases compared, sources in the brick,
  one inspection script, ranges naming their tool, pins in one place, the
  loader's version code moved out, and the rest). Now in:
  [design.md](versions/v1.4.1/design.md#agreed-checked-against-the-new-model).
- **D931 (2026-12-22, coordinator): pgwatch 4.2 is used under D918's
  words, not by an acceptance of its own.** Its bundled libraries have
  known vulnerabilities and no fixed release reads 13. The owner was told
  and may object. Web interface off and asserted, no route, no port;
  review on 2027-06-01. Now in: [master spec](versions/v1.4.1/master-spec.md#9-postgresql-13s-tools).
- **D932 (2026-12-22, spec-writer; approved by the owner, D933): four
  working choices.** No brick version raise for a pure addition; a
  scenario names an added version's release; one commit into `dev`,
  completed by us; fully supported once a release tested it. Now in:
  [master spec](versions/v1.4.1/master-spec.md#16-settled-at-the-approval).
- **D933 (2026-12-22, the owner): v1.4.1's master spec and access model
  approved,** at `80f34f15`, D932's four choices included. "agreed with
  your recomendations. i approve the specs". Now in:
  [master spec](versions/v1.4.1/master-spec.md).
- **D934 (2026-12-22, the owner, as recommended; closes O397): PostgreSQL
  19 is pinned to an exact release.** Every machine builds the same 19; a
  minor update becomes a change made on purpose. Who notices and how it is
  applied: [master spec](versions/v1.4.1/master-spec.md#46-postgresql-19-is-pinned-and-updated-on-purpose).
- **D935 (2026-12-22, the owner): a new brick is accepted by `engine
  add`.** "i expect that when we add mysql or other tools, they'll be
  added to the engine add acceptable list". A recipe is what makes a brick
  accepted, so an outside tool's needs one; the guard's form is ours. Now
  in: [master spec](versions/v1.4.1/master-spec.md#47-a-new-brick-comes-with-its-recipe).
- **D936 (2026-12-22, spec-writer; approved by the owner, D937): six
  precisions made while planning,** among them how a tool blind
  on purpose is declared, `list --newer`, and an updated 19 staying "by
  release" until the next gate. Now in:
  [master spec](versions/v1.4.1/master-spec.md#16-settled-at-the-approval).
- **D937 (2026-12-22, the owner): v1.4.1's build plan approved,** with
  D936's six precisions: "approved." It clears G2. The next step is G1:
  v1.4 released, the branch merged on the owner's word, the plan re-read
  against `dev` as released. Now in:
  [build plan](versions/v1.4.1/build-plan.md#gates).
- **D938 (2026-12-22, the owner; closes O398): no written coding rules.**
  "we don't quite write code here, it's mostly documents", answering
  whether to leave them for v1.5. Read as: none wanted, and the question
  is not carried to v1.5.
- **D945 (2026-12-23, the owner's word on publishing, "you may merge and
  push and publish"): v1.4 released, and its working record archived.**
  `main` `30ba0add` published from `dev` `6b0048f3`, tag `v1.4`, `main`,
  the tag and `dev` pushed. The archive takes v1.4 alone: v1.0 to v1.3
  still wait for theirs. Now in:
  [v1.4's page](versions/v1.4/README.md#release-notes);
  [archive/v1.4/](archive/v1.4/README.md).
- **D946 (2026-12-23, the owner): v1.5's and v1.6's master specs
  approved,** at `6f87893b`, by the ruling to merge "v1.4.1-spec and
  v1.5-spec" into `dev`. The question said v1.5's were "still waiting for
  your approval"; the coordinator read the answer as that approval.
  Closes O352 and O353 as proposed. Now in:
  [v1.5](versions/v1.5/README.md), [v1.6](versions/v1.6/README.md).
