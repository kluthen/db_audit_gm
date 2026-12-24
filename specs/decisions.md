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
- D840–D850, D852–D853, D855–D862, D870–D882 and D884 (v1.3), one file
  per range in [archive/v1.3/](archive/v1.3/README.md#archived-files),
  mapped in [archive/v1.3/README.md](archive/v1.3/README.md#where-it-now-lives).
- D734, D736–D739, D756–D758, D885–D892, D900–D903, D905–D914,
  D916–D917 and D939–D944 (v1.4), one file per range in
  [archive/v1.4/](archive/v1.4/README.md#archived-files), mapped in
  [archive/v1.4/README.md](archive/v1.4/README.md#where-it-now-lives).

Archived IDs keep their meaning and are cited as they are. Never issued:
D232 and D259 (v0.4); D337, D341, D359, D371, D392, D429, D430 and D470
(reserved during v0.5 and never used); D477–D479 (set aside for v0.5's
close, unused at its archive); D526 (reserved during v0.6's wave 2,
never used), D531 and D579 (reserved during v0.6's build, never used);
D630 and D837 (reserved during v1.2, never used); D695–D698 and D711
(reserved during v1.1's build, never used); D854, D863–D869 and D883
(reserved during v1.3, never used). D725 holds no entry.

The live entries below: D601, v0.6's last, kept live until what it
rules is done: O298 (O299 done, D613; ISS-009 resolved, D618); D726, a
standing rule: `dev` is pushed as `main` is, on the owner's word only;
D851, the build order, until v1.5 is built; D735, the roadmap's v1.5,
D740 to D750 and D759, its rulings and v1.6's, with D946, their
approval, until their versions' archives; D904, `vet-noshow-calls`,
outside any version; D915 and D918 to D938, v1.4.1's, until its
archive; D945, v1.4's release, written at its archive; D947, the
archive of v1.0 to v1.3.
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
- **D851 (2026-12-08, the owner, "v1.3 first, then 1.4 and 1.5", on
  PM-Q12): the build order is v1.3, then v1.4, then v1.5.** Replaces the
  research's "whichever is approved first builds first". v1.4 and v1.5
  rebase on v1.3; v1.3 writes the shared logical-slot fault that v1.5
  reuses. Now in: [roadmap](versions/README.md);
  [master spec](versions/v1.3/master-spec.md) 10, 17.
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
- **D947 (2026-12-23, the owner, "archive older versions"): v1.0, v1.1,
  v1.2 and v1.3 archived,** one version at a time, each in its own
  folder; with v1.4 (D945), every released version now is. Left in
  place, being cited by skills or an open issue: v1.1's and v1.2's build
  plans; still pending: the junior week's raw notes. Live as standing
  rulings: D601, D726 and D851. Now in: [archive/](archive/README.md).
- **D948 (2026-12-23, spec-writer): v1.4.1's build plan re-read against
  `dev` as released,** at `59ed2913`; no chunk or wave moves. Two calls
  beyond paths and pins: `pg-definer-path-unpinned` gets a second form
  below 16, since its planting cannot run on 13 and the approved
  definition of done wants it there; D445's patch versions apply to the
  release gate's rebuild. Now in: [build plan](versions/v1.4.1/build-plan.md#chunk-14--postgresql-14-to-18-and-the-faults-runs).
- **D949 (2026-12-23, spec-writer, on the driver's behalf): v1.4.1's
  capture W1 recorded,** before any code. The test kit asks the loader
  for every image, so it follows versions kept as files with no edit; a
  test names no version of another brick, headers and messages included.
  The loader re-exports all 36 moved names. Now in:
  [interfaces.md](versions/v1.4.1/interfaces.md#w1-1--the-test-kit-chunk-2).
- **D950 (2026-12-23, spec-writer): a version's file is joined into
  today's shape,** so that the loader's readers don't change. Its keys are
  checked by `engines.py`, not by a template: one reader, one writer. An
  unproven file is no fault of the brick, or an addition under way would
  stop every scenario on it. A pair's image names both releases. Now in:
  [interfaces.md](versions/v1.4.1/interfaces.md#w1-3--one-file-per-version-the-recipe-the-pin-chunk-4).
- **D951 (2026-12-23, spec-writer): a pin names one release a version,
  and a game records them.** On an upgrade node `release` is the first
  version's and `pair_release` the second's, since the approved rule
  (D932) asks it of every added version. A record without them is filled
  in from the brick, as one without `engine` is. Now in:
  [interfaces.md](versions/v1.4.1/interfaces.md#36-the-pin-and-its-refusals).
- **D952 (2026-12-23, spec-writer): the test kit's own base check never
  makes a run green by itself.** A run needs one pass of the script's own;
  otherwise a script with every part "not applicable" would exit 0. A run
  whose ranged parts are all "not applicable" while its other checks pass
  stays green: `postgres` on 17 is that case. Now in:
  [interfaces.md](versions/v1.4.1/interfaces.md#15-exit-codes).
- **D953 (2026-12-23, spec-writer, on the architect's verdict): what chunk
  1's probes change in v1.4.1's plan.** No cut falls. Two tools' versions
  start or answer differently, and their bricks' programs carry both
  forms, not the recipe: postgres_exporter 0.20 (chunk 6), pgwatch 4.2
  (chunks 8 and 10). The sessions of `check-psql` and of the definer
  fault's planting are unseen on every version (chunks 9 and 14). Now in:
  [build plan](versions/v1.4.1/build-plan.md#chunks).
- **D954 (2026-12-23, spec-writer, on the architect's verdict): a brick's
  `inspect` script reads two images,** the built one and the current
  version's. A precision, not a new behaviour: the approved text asks it
  for what differs from the current engine, which one image cannot tell
  (chunk 1, point 6). Now in: [master spec](versions/v1.4.1/master-spec.md#43-the-recipe).
- **D955 (2026-12-23, spec-writer, on the architect's wave 1 review): a
  written version file counts only once the loader accepts the brick.**
  The writer sees one file; a wrong one among the others would stop every
  scenario on that brick. The command re-reads after each write and puts
  the previous file back on any missing item. `engines.py` stays the
  folder's only writer, and one module. Now in:
  [build plan](versions/v1.4.1/build-plan.md#chunk-5--the-command-gmctl-engine-add-test-list---newer).
- **D956 (2026-12-23, spec-writer, on the architect's wave 1 review):
  chunk 4's choices confirmed where capture W1 was silent,** and a build
  argument may not take a name `gmctl engine show` or the test kit uses,
  since the tests evaluate `show`'s output. Now in:
  [interfaces.md](versions/v1.4.1/interfaces.md#w1-3--one-file-per-version-the-recipe-the-pin-chunk-4).
- **D957 (2026-12-23, spec-writer, on the driver's behalf): how `gmctl
  engine` leaves a repository.** It works on the branch it will commit to,
  and a refusal or a failure puts back the branch as well as the file. Its
  commit skips the user's hooks: one could add a file, or fail after a long
  test. `test` commits only when the file does not already name this brick
  version, and a failed one leaves the file as it was. Now in:
  [interfaces.md](versions/v1.4.1/interfaces.md#w2-1--the-command-chunk-5).
- **D958 (2026-12-23, spec-writer): a recipe may state `reads` and
  `note`.** No publisher tells which databases a tool's version reads, and
  the command may name no product, so the brick says both. Now in:
  [interfaces.md](versions/v1.4.1/interfaces.md#13-two-keys-more-in-the-recipe).
- **D959 (2026-12-23, spec-writer): a tool blind on purpose is declared in
  the answer key's `blind_monitoring`,** one entry a tool and database. The
  loader refuses a missing one where a fault leaves the monitoring role
  out, so that it is found when the scenario is written and not after its
  aging. Now in:
  [interfaces.md](versions/v1.4.1/interfaces.md#35-a-tool-blind-on-purpose).
- **D960 (2026-12-23, spec-writer): what counts as a tool's data at the
  hand-over,** read on the three tools with a refused and an accepted
  login. Readings over ten minutes old do not count: pgwatch and the
  health page keep what they last had of a lost database. Now in:
  [interfaces.md](versions/v1.4.1/interfaces.md#41-what-counts-as-data).
- **D961 (2026-12-23, spec-writer): on an upgrade node, a fault's or a
  domain's range is judged on the version handed over alone;** an option,
  a tool's `reads` and a change check count both versions. Counting both
  for faults would refuse a legacy fault on the server due for upgrade.
  Now in: [ranges.md](versions/v1.4.1/ranges.md#where-the-field-goes) and
  [interfaces.md](versions/v1.4.1/interfaces.md#w2-3--ranges-in-the-loader-chunk-7).
- **D962 (2026-12-23, spec-writer): `gmctl engine add` leaves
  `bricks/CATALOGUE.md` alone; whoever completes the version on `dev`
  regenerates it in a second commit,** as the approved spec has it. The
  stale test on the one-file commit is the reminder, and two requests
  never conflict on a generated file. In a copy of the game nobody
  regenerates it: `gmctl engine list` gives the versions. Now in:
  [master spec](versions/v1.4.1/master-spec.md#63-we-complete-it) and
  [interfaces.md](versions/v1.4.1/interfaces.md#17-the-commit).
- **D963 (2026-12-23, spec-writer): chunk 5's choices confirmed where
  capture W2 was silent,** and its refusal 11 corrected: `gmctl deploy`
  labels a game's configs and secrets, never its services. A raised brick's
  pair by release is renewed by `--upgrade-to`, as `publish.py` says, so
  chunk 12 builds that. Now in:
  [interfaces.md](versions/v1.4.1/interfaces.md#14-add-what-is-refused-first).
- **D964 (2026-12-23, spec-writer): replacing a release keeps the
  recorded end of life when the publisher gives no date.** A silent third
  party must not erase a known date; a new file still gets null. Chunk 12
  builds it, before any release. A run killed between two steps needs
  nothing: its file is refused and replaced. Now in:
  [interfaces.md](versions/v1.4.1/interfaces.md#16-the-steps).
- **D965 (2026-12-23, spec-writer, on the architect's verdict):
  `engineadd.py` is split before chunk 6 runs it:** the runner, git and the
  images leave it, in an inserted chunk 17, a pure move. It holds four
  responsibilities in 1,079 lines; G4's proof should run the code that
  ships, and chunk 12 should not mix a move with a feature. Now in:
  [build plan](versions/v1.4.1/build-plan.md#chunk-17--the-commands-modules-the-runner-git-the-images)
  and [design](versions/v1.4.1/design.md#components).
- **D966 (2026-12-24, spec-writer, on the architect's wave 2 review): the
  brick tests' kit gives the database version read and a seed fit for it.**
  The tools' tests could not run on 13, and `postgres` and the exporter had
  each found an answer of their own. Chunk 10 writes it, not 9: 9 would
  make a chain of three, 9 to 10 to 11. Chunk 11 removes the two others.
  Now in:
  [interfaces.md](versions/v1.4.1/interfaces.md#w3-3--the-database-a-test-runs-on-chunk-10).
- **D967 (2026-12-24, spec-writer, on the architect's wave 2 review):
  chunk 10 proves pgwatch 4.2 on its own branch, without
  `engine-add-test.sh`.** The only scenario with pgwatch has generated
  handouts, which the script cannot use; 4.2 is kept, so its real commits
  show what the trial would. Now in:
  [build plan](versions/v1.4.1/build-plan.md#chunk-10--pgwatch-and-42-for-postgresql-13).
- **D969 (2026-12-24, spec-writer, on the architect's wave 2 review): in
  chunk 12, the report leaves `engineadd.py` for `enginereport.py` before
  the pair's kind is written,** the file being at 745 of its 800 lines; and
  the pair's kind also states its undo, its proof, its test's environment
  and its scenario line: two of them would fail silently, one deleting
  15's file. Now in:
  [build plan](versions/v1.4.1/build-plan.md#chunk-12--in-place-upgrades-between-added-versions).
- **D970 (2026-12-24, the owner; closes O402): G5 stays fake-aged, about
  40 minutes in all, for this run:** option (b), the thirty-minute limit
  counting from the hand-over. "it's okay for the G5 i accept the 40 min
  aging for this run." It sets no rule for later versions. Now in:
  [build plan](versions/v1.4.1/build-plan.md#gates).
