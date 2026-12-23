# Research: provider moves, v1.3 (D677, D671, D272)

> **Closed 2026-12-08** (spec D840): the owner accepted every
> recommendation except the build order, fixed as v1.3, v1.4, v1.5
> (D840–D852); the PM-Q5 prototype settled by D853. Consolidated into
> [v1.3's master spec](../../versions/v1.3/master-spec.md), which wins
> where they differ. Kept in place as the research record; v1.3 was archived on 2026-12-23.

Status: research, 2026-12-08, on branch `research/provider-moves`
(from dev `04470bbc`). Research and objective-shaping only: no master
spec, no build plan. The owner discusses it next. Nothing here takes a
number in `dev`'s registers.

The owner's request (2026-12-08): "ok let's investigate v1.3 first (do
some research) and crunch a bit the objective. We will discuss it
afterward." v1.3 was a placeholder: "Provider moves are to be
discussed there" (D677: "we will keep it as approved, moving provier
will discussed at v1.3").

## Documents

| Document | Purpose |
|---|---|
| [research-draft.md](research-draft.md) | What a provider move means in this game; the real-world patterns, with sources; what the code does today; what can be reused and what is missing; a trap catalogue sketch; overlaps with v1.4 and v1.5 |
| [objective-draft.md](objective-draft.md) | The objective crunched, four candidate framings (players, GM, build, size, risks), the recommendation, and its in and out list |
| [open-questions.md](open-questions.md) | PM-Q1 to PM-Q13, each with a recommended answer |

Earlier research this builds on: `research/fake-cloud`
(`specs/research/fake-cloud/`, Fogbank's design) and
`research/versions-migrations` (`migrations-draft.md` §10, "Moving
providers").

## Status snapshot

- **A move is between self-managed PostgreSQL and Fogbank's managed
  database**, either way; the game has one provider (R§1).
- **The teaching is the asymmetry**: into managed loses the superuser,
  the files, some extensions and settings; out of managed finds no
  password hashes, no replication unless the provider opens it, and
  the backups gone (R§1.2, R§2).
- **v1.2's machinery carries a move unchanged**: the `change`
  resolution, change checks, downtime measure, window (D839) and
  `cutover` template are tied to application nodes, not database nodes
  (R§3.3).
- **Today a managed server can subscribe but not publish**, and a move
  out can only be a dump, whose roles come without passwords (R§3.1).
- **Recommended (proposed): framing C**, both directions executed,
  about half of v1.2; target pre-provisioned, source retired by a
  report, server lifecycle a later version of its own (O§3).
- **One prototype is needed before a spec**: a `REPLICATION` role on a
  managed server with `pg_hba.conf` keeping physical replication out
  (PM-Q5).
