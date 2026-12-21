# PL/pgSQL: questions for the owner

Status: research, closed 2026-12-02, every question answered. Local
IDs (PL-Q*), not register IDs; the register carried the open ones as
one entry, O336, now closed. Each has a
recommendation; a ruling goes to the decisions log with a D number when
it is given. Sections cited: U§ is [usage-draft.md](usage-draft.md), T§
is [trap-catalogue.md](trap-catalogue.md).

Not asked, on purpose: which traps a scenario carries. Fault selection
is the GM's; the catalogue is a menu.

**The owner ruled on 2026-12-02**, verbatim: "for plsql in short. this
is an optionnal module (at the discretion of both the GM and the
initiator (if he wants such tech to be specifically be present)). we
will keep to trusted pl (pl pgsql, mostly). it's acceptable for both
reporting fault, editing existing procedure, or even creating new one to
be in the game. Keep the test short and to the point here. We may
include in a later version a full scenario that will use this."
Recorded as D736 to D739; PL-Q1 to PL-Q3 closed, PL-Q5 narrowed, PL-Q9
raised.

**PL-Q4 to PL-Q9 were accepted as recommended on 2026-12-02** (the
owner: "i'll bow to your recomendations"), recorded as D886 to D888 and D756 to D758;
O336 closed; consolidated into [v1.4](../../versions/v1.4/README.md)
(D885). The section below keeps them as they were asked.

## Accepted as recommended, 2026-12-02 (D886–D888, D756–D758)

- **PL-Q4 (U§4, U§5): the players' tools in the brick.** (D886)
  - Recommended: **plpgsql_check 2.11.1 with the `plpgsql` option**
    (PL-Q9), not preloaded (the players create it; its profiler needs
    a preload, a seed choice). No plprofiler (last release 2024), no
    pldebugger.
  - Alternative: no plpgsql_check, players on `plpgsql.extra_warnings`
    and reading; weaker and unlike a DBA's kit.
- **PL-Q5 (U§3): where the module's code lives.** (D887) (The Oracle heritage
  is settled by D737: trusted forms only, orafce and dblink later.)
  - Recommended: **extend the existing domains** through the domain
    procedure (shop, the clinic's core, lab, machinery, portal,
    scheduling), the module's material landing only with the option.
    The trusted Oracle heritage as one domain's optional story.
  - Alternative: a new domain built around server-side code; that is
    closer to the later full scenario (D736) than to v1.4's module.
- **PL-Q6 (U§10): the dependency on v1.2.** (D888)
  - Recommended: v1.4 **uses v1.2's control panel** where it is built
    (a "run the job now" button, so a fix to a nightly job is judged
    within a short test, D739), and **leaves the version traps** (17's
    safe `search_path` during maintenance, 15's `public` rights kept by
    an upgrade, extension updates) **to upgrade missions** on v1.2's
    engines. v1.4 stands without the engines.
  - Alternative: wait for the engines and fold the version traps in.
- **PL-Q7 (U§6): the managed database.** (D756)
  - Recommended: **add `track_functions` to the provider's modifiable
    list** (today a managed server's function statistics can't be
    turned on at all), and **plpgsql_check to the extension allowlist
    and the preloadable libraries**. Event-trigger traps stay
    self-hosted only. This amends v1.1's 7.4 and 7.5.
  - Alternative: leave managed as is, with the module self-hosted only.
- **PL-Q8 (U§5, U§7): monitoring and player documentation.** (D757)
  - Recommended: **an exporter query for function statistics and
    subtransaction waits, and a Grafana panel**, on a game with the
    module; the seeds keep `track_functions` and
    `pg_stat_statements.track` at their defaults, so the panel stays
    empty until the players turn them on (the blind spot is the trap).
    The player documentation names the tools generically, with no
    audit query that points at a fault.
  - Alternative: no monitoring change; the players work from `psql`
    only.
- **PL-Q9 (U§1): how a scenario opts in to the module** (raised by
  D736). (D758)
  - Recommended: **a `postgres` brick option, `options: [plpgsql]`**,
    the mechanism `monitoring` already uses. It brings plpgsql_check and
    the module's domain material; the module's faults name it in their
    preconditions. The initiator asks for it in the brief; the GM may
    choose it unasked.
  - Alternative: a scenario-level flag; one more format field, where
    the option is per node as the code is.

## Answered 2026-12-02

- **PL-Q1 (T§1–6): v1.4's scope cut.** Closed by D739: v1.4 tests the
  short traps (S) only; tail and real-load traps stay in the
  catalogue, untested in v1.4. A full scenario around PL/pgSQL is a
  later version (D736). (Recommended was: usage, short traps and four
  sketched faults; the two T sketches are now untested in v1.4, T§8.)
- **PL-Q2 (U§5, U§9): do players write code?** Closed by D738,
  broader than recommended: reporting, editing an existing function or
  procedure, or creating a new one. Sealed checks judge behaviour,
  never the code's text. The game assistant may draft code for the
  players to run; the GM is unchanged.
- **PL-Q3 (U§4, U§6): untrusted languages in the brick?** Closed by
  D737: none. plpython3u and plperl(u) stay out; the untrusted-language
  trap moves to T§9, later. (Recommended was: installed, created by a
  seed.)
