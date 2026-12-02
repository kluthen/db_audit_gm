# Research: server-side code, PL/pgSQL and its kin (D734, v1.4)

Status: **research draft for v1.4**, 2026-12-02, on branch
`research/plpgsql` (from `dev` `6578d4b`). Nothing is built into the
game. The owner's questions are open (PL-Q1 to PL-Q8, register O336).

The owner's request (2026-12-02, D734): "add plsql capabilities (both in
usage, and failure points)". The customer's systems use server-side code
the way real shops do: players meet it, read it, measure it, sometimes
write some to fix things, and its failure points become faults. Read as
PL/pgSQL plus PostgreSQL's other server-side languages where they share
failure points (plpython3u, plperl), Oracle-heritage code (ora2pg,
orafce) as a usage pattern. First proposed for v1.3, placed in v1.4
since v1.3 holds provider moves (D677).

## Documents

| Document | Purpose |
|---|---|
| [usage-draft.md](usage-draft.md) | How the customer uses server-side code: what the domains already carry, where more would live, the brick's packages, what players see and do from the bastion, the managed database's limits, monitoring, aging, the game's agents, the dependencies on v1.1 and v1.2 |
| [trap-catalogue.md](trap-catalogue.md) | The traps in v1.2's catalogue format, grouped (security, performance, concurrency, correctness, operations, monitoring blind spots), each with its aging class and source; the "fixes collide" two-layer faults; what four representative rows need as fault definitions |
| [open-questions.md](open-questions.md) | PL-Q1 to PL-Q8, for the owner, each with a recommendation |
| [log.md](log.md) | L1, the two research reports; L2, the game's code as it stands; L3, PGDG's packages for PostgreSQL 19 |
| [sources/usage.md](sources/usage.md), [sources/failures.md](sources/failures.md) | The research reports, verbatim, checked 2026-12-02, sources beside each claim, marked [V], [V-snippet] or UNCONFIRMED |

## Status snapshot

- **The baseline is already safe** (log L2): every persistent routine
  in the domains pins its own `search_path`; the portal's API, the
  machinery's partitions, the scheduling function and trigger, and the
  sales close are server-side code today. Faults degrade it.
- **Usage** (proposed): more code in the existing domains (audit and
  `updated_at` triggers, counters, purge procedures with `COMMIT`,
  ETL and report functions, definer wrappers, an event trigger, an
  optional Oracle-heritage story), no new domain.
- **The brick** (proposed): plpgsql_check 2.11.1 (verified in PGDG,
  L3), plpython3u and plperl installed and created by a seed only;
  seeds keep upstream's defaults, `track_functions = none` and
  `pg_stat_statements.track = top`, which are the blind spots.
- **Managed (Fogbank)**: trusted languages only, as real providers;
  `track_functions` isn't settable there today (proposed: add it).
- **The catalogue**: 40 traps in six groups, each classed S (short,
  fake-aged), T (tail or real aging) or R (real load); the "fixes
  collide" faults: pinning a path blocks `COMMIT` in a procedure and
  inlining in a SQL function.
- **Faults**: four rows sketched as fault definitions; no new
  injection kind or resolution needed.

## Safety, as kept

- Drafting only: no image built, no container or stack started, no game
  touched. One public read: PGDG's package index (L3).
- The `research/v1.5-engines` branch and worktree, and `v1.1-w4`, were
  not touched.
- Nothing was added to `.tech`, a manifest or a lockfile.
