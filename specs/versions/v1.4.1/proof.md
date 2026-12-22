# v1.4.1 — What is proven, and when

Status: the evidence and reasons behind the
[master spec](master-spec.md), sections 7 to 11, which wins where they
differ.

## Three levels

| Level | Shows | When | Cost |
|---|---|---|---|
| The brick | the tool serves, its wrappers, validator, snapshot and GM access work | at `add` | 8 to 12 min for `postgres` |
| The scenario | its data loads, its load runs, each planted fault reads present | at setup, by the hand-over check | none added |
| The catalogue | every fault, planted and fixed | in development, for a release | on 13: 511 + 867 + 1132 s, about 42 min |

**The change from the first idea.** The proposal was to offer a fault on
an added version only once its check had passed there. That needs the
whole catalogue run at each addition: some 42 minutes, by a script and
fixtures a game clone does not have. Yet `gmctl check --handover-check`
already judges **every planted fault** in every game, and a failure
forbids the hand-over. So the picked faults are proven where they will be
played, and the others cost nothing (D925).

## Fault states on an added engine

A fault without a range is expected to work on every version (D928;
[ranges.md](ranges.md)).

- **excluded**: outside the fault's range. The loader refuses it.
- **expected**: inside the range, or no range, never seen here. It may be
  picked.
- **seen**, planted and fixed: by a release of the game, for a version
  it has proven.

The hand-over check writes nothing about them: a game's results stay in
that game's own files, never in the brick.

21 of the 30 catalogue faults on `postgres` have no range, so they claim
every engine; five more say `">=17"`. Fault runs exist on 13 and 19 only.
The states above keep a claim apart from a proof.

**What stays unproven**: that a fault's check reads *fixed* after a
correct fix. The planted half is seen before the hand-over, the fixed
half only at the evaluation. On an added engine, when a check and the
players' evidence disagree, the GM verifies on the live system before
judging and says nothing against the players on the check alone.

## A real-aged game

The hand-over check comes after hours of aging; a failure then wastes
them. So before a real-aged game's first use of an added engine, the GM
runs the scenario once through its planting and check, tears it down,
then starts the real one. A quick, fake-aged game needs no such run.

Fake aging picks its queries by major, with thresholds at 14 to 17. A
development run on 14 to 18 is part of this version.

## Domains

A domain may carry an engine range; none does today. A schema that does
not load on an engine fails at `load-data`, which tears the game down and
says why. That is loud enough: no proof at `add`.

## Tools against databases (D921)

**A tool that cannot work with the database's version is never offered**
(the owner).

No brick states which PostgreSQL versions it works with. v1.2's rule is
that clients stay at the latest and read older servers, which covers most
cases. Three remain: a tool older than the database, a database older
than the tool still reads, and an engine that is not PostgreSQL.

- A tool's version file declares `reads:`, a range per database product
  (`{postgresql: ">=13"}`), from the publisher's documentation, with the
  engines the tests ran.
- The loader refuses a scenario where a tool watches a database outside
  its range.
- Inside the range and never tested together: the scenario's own setup
  proves it, as for faults. A monitoring tool collecting nothing fails
  the hand-over check only if a check looks: this version adds a check
  that each watched database answers its tool.
- `add`'s report names, for each tool, the known version that reads the
  new engine. When the only fitting one is not in the brick, the GM adds
  it with the same command. When none fits, the tool is left out of the
  design.

## Tools on PostgreSQL 13

Run on 2026-12-22 against throwaway 13 and 19 servers, each tool from its
current image:

| Tool | On 13 today | Fix |
|---|---|---|
| **pgwatch 6.2.0** | **broken, silently.** It connects and reports the instance up, but collects no database statistics, size or WAL: from 5.0 its queries start at 14. The Grafana dashboard is empty | pgwatch **4.2** as a second version. 4.2.0 (2026-07-30) returned every series checked on 13, eleven of eleven |
| **pgCluu** | absent from the image; 5.0 collects from 17 only | pgCluu **4.0** (4.0-2.pgdg130+1, in PGDG's index) in the 13 image: it collected from 13 and wrote its report |
| **plpgsql_check** | absent: v1.4 left the module out of 13 (D902) | **2.7.15**, the last for 13, in the 13 image: it found the planted mistake |
| postgres_exporter 0.21.1 | works: every collector succeeds, every PostgreSQL series the Grafana panels read is there. Three series that 13 has no source for are absent, none on a panel | none |
| check_postgres | works: seven of the eight actions answer as on 19; `hot_standby_delay` needs a standby and was not run | none |
| PgBouncer | works: SCRAM login by the lookup function, then a pooled query | none |
| pgBadger, pg_cron, pgaudit | in the 13 image and covered by its stack test | none |

The two packages change the `postgres` brick's 13 entry, so the brick's
version moves. The player and GM pages that say 13 has no pgCluu and no
module change with them.

## Upgrades between added versions (D923)

**Between two servers**: nothing to build. Each side is an ordinary
added engine.

**In place**: an image holding both majors, tested as a pair.

- **It works on added versions**: 15 to 17 ran through the players'
  wrappers in a throwaway build, five seconds of outage, with no change
  to the image's recipe ([grounding.md](grounding.md)).
- **What it adds for the GM**: one more command per pair of versions,
  about 12 minutes of test and a 513 MB image, on top of the two
  engines.
- **What it adds to the build**: the command's pair form, a pair's file,
  and a stack test that knows what each target version does. That is
  modest, so it stays in this version.
- The limit is by design: a pair node has no standby and no PL/pgSQL
  module.
- What a player meets depends on the pair. From 13 to 19 the new
  cluster's checksums block `pg_upgrade`; from 15 to 17 they do not,
  because `initdb` turns them on only from 18. The GM must read the
  report before writing the mission.

## Security (D918)

Any version of any brick may be added, the web front's tools included:
the game is temporary and not exposed to the internet (the owner). This
widens v1.2's D836, which accepted old versions only on nodes behind the
bastion, listed in `brick.yaml` and recorded in `.tech`. A copy of the
game makes no vulnerability check; ours comes when the version reaches
`dev`.

**pgwatch 4.2, pgCluu 4.0 and plpgsql_check 2.7.15** passed the
security-advisor's check on 2026-12-22, none dropped. pgwatch 4.2 has
known vulnerabilities in its bundled libraries, with conditions of use
(D931; master spec, section 9).

**Where the premise fails**: a game whose bastion runs on a host with a
public address. Its SSH and web ports are published there with no
password (D675), so an old Prometheus or Grafana is open to anyone. The
standing rule already forbids it (the ports stay on the playground's
network, D686); the GM reminds the initiator when an added version is
used on such a host.

**Trust in a download.** Packages are verified by the repository's
signature. A GitHub download is checked against the checksum published
beside it, which proves an intact file, not an honest publisher. A
developer's pin today rests on more review. The version's file keeps the
checksum, so later rebuilds get the same file.
