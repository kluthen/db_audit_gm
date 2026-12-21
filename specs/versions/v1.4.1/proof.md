# v1.4.1 — What is proven, and when

Status: draft v1. Everything is `(proposed)`.

## Three levels

| Level | Shows | When | Cost |
|---|---|---|---|
| The brick | the tool serves, its wrappers, validator, snapshot and GM access work | at `add` | about 8 min for `postgres` |
| The scenario | its data loads, its load runs, each planted fault reads present | at setup, by the hand-over check | none added |
| The catalogue | every fault, planted and fixed | in development, for official engines | on 13: 511 + 867 + 1132 s, about 42 min |

**The change from the first idea.** The proposal was to offer a fault on
an added version only once its check had passed there. That needs the
whole catalogue run at each addition: some 42 minutes, by a script and
fixtures a game clone does not have. Yet `gmctl check --handover-check`
already judges **every planted fault** in every game, and a failure
forbids the hand-over. So the picked faults are proven where they will be
played, and the others cost nothing (O386).

## Fault states on an added engine

- **excluded**: outside the fault's range. The loader refuses it.
- **expected**: inside the range, or no range, never seen here. It may be
  picked.
- **seen**: read present on this engine by a hand-over check in this
  clone. The check writes it to the record.

21 of the 28 catalogue faults on `postgres` have no range, so they claim
every engine; five more say `">=17"`. Tests have run on 13 and 19 only.
The states above keep those claims from reading as proof.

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

Fake aging picks its queries by major, with thresholds at 14 to 17 that
have never run on those majors. A development run on 14 to 18 is part of
this version.

## Domains

A domain may carry an engine range; none does today. A schema that does
not load on an engine fails at `load-data`, which tears the game down and
says why. That is loud enough: no proof at `add`.

## Tools against databases (O390)

No brick states which PostgreSQL versions it works with. v1.2's rule is
that clients stay at the latest and read older servers, which covers most
cases. Three remain: a tool older than the database, a database older
than the tool still reads, and an engine that is not PostgreSQL.

- A tool's engine entry declares `reads:`, a range per database product
  (`{postgresql: ">=13"}`), from the publisher's documentation, with the
  engines the tests ran.
- The loader refuses a scenario where a tool watches a database outside
  its range.
- Inside the range and never tested together: the scenario's own setup
  proves it, as for faults. A monitoring tool collecting nothing fails
  the hand-over check only if a check looks: this version adds a check
  that each watched database answers its tool.
- `add` does not search for another tool version. It names the tools
  that leave the new engine out, and the GM adds one. A version nobody
  has declared has no range to search by.

## Security (O387)

- **Accepted already** (spec D836): old versions run on purpose, on
  nodes the players alone reach. Its limits: listed in the brick's
  `engines:`, recorded in `.tech`, never on something exposed.
- **An added engine meets neither formality.** It is not in the tracked
  list, and a game clone has no `.tech` and no vulnerability check.
- **Exposed tools fall outside it.** Prometheus, Grafana and the health
  page are reached through the bastion's web front. pgwatch has no page
  of its own, though v1.2 lists it as exposed.

Proposed: an internal tool may be added at any version its recipe covers;
an exposed one only newer than its current engine. Always the newest
release of the line; never over the build's security floors. The record
says `vulnerability check: none`, and the GM tells the initiator so for a
game on a machine reachable from the internet.

**Trust in a download.** Packages are verified by the repository's
signature. A GitHub download is checked against the checksum published
beside it, which proves an intact file, not an honest publisher. A
developer's pin today rests on more review. The record keeps the
checksum, so later rebuilds get the same file.
