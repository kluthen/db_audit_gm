# PL/pgSQL: questions for the owner

Status: research, 2026-12-02. Local IDs (PL-Q*), not register IDs; the
register carries them as one entry, O336. Each has a recommendation; a
ruling goes to the decisions log with a D number when it is given.
Sections cited: U§ is [usage-draft.md](usage-draft.md), T§ is
[trap-catalogue.md](trap-catalogue.md).

Not asked, on purpose: which traps a scenario carries. Fault selection
is the GM's; the catalogue is a menu.

## Open

- **PL-Q1 (T§1–6): v1.4's scope cut.**
  - Recommended: v1.4 builds the **usage** (U§3: the code in the
    existing domains, the brick's packages, the players' tools and the
    monitoring additions) and **the short traps** (aging S: security,
    correctness, the blind spots, the static performance traps), plus
    the four representative faults of T§8 as the first catalogue
    faults. The **tail** traps are built when a scenario needs them.
    The **real-load** traps (hot rows, deadlocks, subtransaction SLRU)
    stay in the catalogue, checked in a long-run gating session, never
    in a milestone's short test.
  - Alternative: everything at once, which ties v1.4's gate to long
    runs.
- **PL-Q2 (U§5, U§9): do players write code?**
  - Recommended: **yes, as a `fix` on `fixable` nodes**, as today: they
    are superuser there already, so nothing opens. Sealed checks judge
    behaviour (the state and a run), never the code's text. The game
    assistant may draft function code for the players to run, as it
    drafts SQL now; it never runs a write. The GM is unchanged.
  - Alternative: report and propose only for code traps, which is
    unlike a DBA's job and wastes the collision faults (T§7).
- **PL-Q3 (U§4, U§6): untrusted languages in the brick?**
  - Recommended: **install `postgresql-plpython3-19` and
    `postgresql-plperl-19` always, created by a seed only**, as pgaudit
    is today; self-hosted only (managed servers never offer them, as
    real providers don't). The footprint is measured at the build; the
    security-advisor checks the dependency.
  - Alternatives: a brick option (`options: [plpython]`), lighter but
    one more axis; or no untrusted language, which drops two traps and
    the "file parser / mail from a trigger" usage.
- **PL-Q4 (U§4, U§5): the players' tools in the brick.**
  - Recommended: **plpgsql_check 2.11.1 installed always**, not
    preloaded (the players load it; its profiler needs a preload, a
    seed choice). No plprofiler (last release 2024), no pldebugger.
  - Alternative: no plpgsql_check, players on `plpgsql.extra_warnings`
    and reading; weaker and unlike a DBA's kit.
- **PL-Q5 (U§3): where the code lives, and the Oracle heritage.**
  - Recommended: **extend the existing domains** through the domain
    procedure (shop, the clinic's core, lab, machinery, portal,
    scheduling), no new domain. The Oracle heritage as **one domain's
    story** (orafce and dblink in its database), chosen when a scenario
    wants it, not built by default.
  - Alternative: a new domain built around server-side code; costlier,
    and the existing domains already carry code (U§2).
- **PL-Q6 (U§10): the dependency on v1.2.**
  - Recommended: v1.4 **uses v1.2's control panel** where it is built
    (a "run the job now" button, so a fix is judged in a short test),
    and **leaves the version traps** (17's safe `search_path` during
    maintenance, 15's `public` rights kept by an upgrade, extension
    updates) **to upgrade missions** on v1.2's engines, as catalogue
    rows there. v1.4 stands without the engines.
  - Alternative: wait for the engines and fold the version traps in.
- **PL-Q7 (U§6): the managed database.**
  - Recommended: **add `track_functions` to the provider's modifiable
    list** (today a managed server's function statistics can't be
    turned on at all), and **plpgsql_check to the extension allowlist
    and the preloadable libraries**. Untrusted-language and
    event-trigger traps stay self-hosted only. This amends v1.1's 7.4
    and 7.5, so it is a v1.4 change to the `postgres` brick's managed
    mode.
  - Alternative: leave managed as is, with function traps self-hosted
    only.
- **PL-Q8 (U§5, U§7): monitoring and player documentation.**
  - Recommended: **an exporter query for function statistics and
    subtransaction waits, and a Grafana panel**; the seeds keep
    `track_functions` and `pg_stat_statements.track` at their defaults,
    so the panel stays empty until the players turn them on (the blind
    spot is the trap). The player documentation names the tools
    (plpgsql_check, `track_functions`, `auto_explain`) generically, with
    no audit query that points at a fault.
  - Alternative: no monitoring change; the players work from `psql`
    only.
