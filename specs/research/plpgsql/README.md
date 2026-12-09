# Research: server-side code, PL/pgSQL and its kin (D734, v1.4)

Status: **closed on 2026-12-02, consolidated into
[v1.4](../../versions/v1.4/README.md)** (D885) on branch `v1.4-spec`;
where this record and v1.4's documents differ, v1.4 wins. Researched on
branch `research/plpgsql` (from `dev` `6578d4b`). **The owner ruled on
2026-12-02** (D736–D739): an optional module, trusted languages only,
players report, edit or create code, tests short; a full scenario
later. PL-Q1 to PL-Q3 closed by those rulings; PL-Q4 to PL-Q9 accepted
as recommended the same day (D886–D888, D756–D758, O336 closed).

The owner's request (2026-12-02, D734): "add plsql capabilities (both in
usage, and failure points)". The customer's systems use server-side code
the way real shops do: players meet it, read it, measure it, sometimes
write some to fix things, and its failure points become faults. First
read as PL/pgSQL plus plpython3u and plperl, Oracle-heritage code as a
usage pattern; narrowed by D737 to trusted languages, PL/pgSQL mostly.
First proposed for v1.3, placed in v1.4 since v1.3 holds provider moves
(D677).

## Documents

| Document | Purpose |
|---|---|
| [usage-draft.md](usage-draft.md) | How the customer uses server-side code: what the domains already carry, where more would live, the brick's packages, what players see and do from the bastion, the managed database's limits, monitoring, aging, the game's agents, the dependencies on v1.1 and v1.2 |
| [trap-catalogue.md](trap-catalogue.md) | The traps in v1.2's catalogue format, grouped (security, performance, concurrency, correctness, operations, monitoring blind spots), each with its aging class and source; the "fixes collide" two-layer faults; what four representative rows need as fault definitions |
| [open-questions.md](open-questions.md) | PL-Q1 to PL-Q9, all answered 2026-12-02: PL-Q1 to PL-Q3 with the owner's words, PL-Q4 to PL-Q9 accepted as recommended |
| [log.md](log.md) | L1, the two research reports; L2, the game's code as it stands; L3, PGDG's packages for PostgreSQL 19 |
| [sources/usage.md](sources/usage.md), [sources/failures.md](sources/failures.md) | The research reports, verbatim, checked 2026-12-02, sources beside each claim, marked [V], [V-snippet] or UNCONFIRMED |

## Status snapshot

- **The baseline is already safe** (log L2): every persistent routine
  in the domains pins its own `search_path`; the portal's API, the
  machinery's partitions, the scheduling function and trigger, and the
  sales close are server-side code today. Faults degrade it.
- **An optional module** (D736): at the GM's discretion or the
  initiator's request; proposed opt-in, a `postgres` brick option
  `plpgsql` (PL-Q9). A full scenario around it comes later.
- **Trusted languages only, PL/pgSQL mostly** (D737); orafce, dblink
  and untrusted languages later (catalogue 9).
- **Players report, edit or create code** (D738); sealed checks judge
  behaviour.
- **v1.4 tests the short traps only** (D739).
- **Usage** (proposed): more code in the existing domains (audit and
  `updated_at` triggers, counters, purge procedures with `COMMIT`,
  ETL and report functions, definer wrappers, an event trigger, an
  optional Oracle-heritage story), no new domain.
- **The brick** (proposed): plpgsql_check 2.11.1 (verified in PGDG,
  L3) with the option; seeds keep upstream's defaults, `track_functions = none` and
  `pg_stat_statements.track = top`, which are the blind spots.
- **Managed (Fogbank)**: trusted languages only, as real providers;
  `track_functions` isn't settable there today (proposed: add it).
- **The catalogue**: 39 traps in six groups, 3 more for later, each classed S (short,
  fake-aged), T (tail or real aging) or R (real load); the "fixes
  collide" faults: pinning a path blocks `COMMIT` in a procedure and
  inlining in a SQL function.
- **Faults**: four rows sketched as fault definitions, two of them S
  and tested in v1.4; no new injection kind or resolution needed.

## Safety, as kept

- Drafting only: no image built, no container or stack started, no game
  touched. One public read: PGDG's package index (L3).
- The `research/v1.5-engines` branch and worktree, and `v1.1-w4`, were
  not touched.
- Nothing was added to `.tech`, a manifest or a lockfile.
