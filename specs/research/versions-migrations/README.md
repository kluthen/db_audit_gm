# Research: several versions of a tool, migration missions, and the players' control panel (D396, D272, O11)

Status: research, 2026-11-24, on branch `research/versions-migrations`
(from dev `1dae627`). **The owner ruled on 2026-11-24**: VM-Q1 to
VM-Q18 are accepted as recommended ("otherwise ok"), and VM-Q15 is
replaced by a control panel. Ruled the same day on VM-Q22: the GM
decides each scenario's buttons, and the panel becomes a game tool of
its own. VM-Q19, Q20, Q21 and Q23 are superseded by that ruling, and
VM-Q24 to VM-Q27 were then accepted as recommended ("agreed to your
recomendations"). **This research is closed**: it continues as v1.2
(branch `v1.2-spec`, `specs/versions/v1.2/`, which maps each VM-Q to
its D or O entry). The rulings stand on this branch. They reach the main registers (D numbers,
closing O11's open part) only when the research is brought into `dev`.
Nothing is built into the game. It advances D396 ("from v1.0: versions
at a game-wide scope") and D272's migration exercises.

The owner's request (2026-11-24): allow several versions of a tool
("new bricks ? or sub bricks?"), adding older ones when needed and
keeping track of them; and add migration missions, from one version to
a newer one and from one database provider to another, with MySQL added
to the bricks. Added the same day:

- relax `.tech`, since the services are not exposed to the internet;
- downtime is an objective to reduce to the minimum;
- a "dev team" the players synchronise with;
- a schema-to-schema migration driven by a mapping workbook, with a
  revised mapping arriving mid-job.

## Documents

| Document | Purpose |
|---|---|
| [versions-draft.md](versions-draft.md) | The version model, sub-bricks called engines, with the alternatives weighed. It covers the engine catalogue in `brick.yaml`, faults' engine ranges, images and pair images, what players and agents see, the `mysql` family, security and `.tech`, tests, footprint, the worked example (adding PostgreSQL 13) and the one-time work |
| [migrations-draft.md](migrations-draft.md) | Migration missions. It covers the `change` resolution and its answer-key entry, downtime as a measured objective, what the GM plants, the dev team as a control panel on the bastion (summary; the detail is in control-panel.md), and the PostgreSQL upgrade methods. It also has the trap catalogues: major upgrade, schema-to-schema with a mapping, MySQL to PostgreSQL. It ends with provider moves (with the fake cloud), replication and hotfixes, and the order of work |
| [control-panel.md](control-panel.md) | The players' control panel, a game tool of its own, usable in any scenario. It covers its uses (a report run on demand, a rerun, a producer paused, a cutover) and the declaration: `scenario.yaml` for what players see, the answer key for the GM side. It also covers the fixed action catalogue, the `cutover` template, and what stays fixed game-wide (look, behaviour, the press log, the stance). Player documentation is a generic page plus a page generated per scenario, spoiler-safe by construction. It ends with the author's guidance (buttons for a fault without giving it away), the D117 and D131 amendment, the game assistant, and its cost and place |
| [open-questions.md](open-questions.md) | VM-Q24 to VM-Q27, open; VM-Q22, answered 2026-11-24 (the GM decides the buttons); VM-Q19, Q20, Q21 and Q23, superseded; VM-Q1 to VM-Q18, answered, with the owner's words |
| [log.md](log.md) | The dated research log: L1, the game's code as it stands; L2, upstream facts (support dates, packages, pg_upgrade, logical replication, MySQL, tools), with sources; L3, how a game is exposed |

Sibling research: `research/fake-cloud` (`738f757`),
`specs/research/fake-cloud/`. Its managed database is one end of a
provider move (migrations-draft §10, §8.6). The players' control panel
(control-panel §5) uses the same request path as its console's forms (a
handler on the bastion, a spool, a GM-side loop), so both are built
once.

## Status snapshot

- **Ruled: sub-bricks, called engines** (VM-Q1; versions-draft §1).
  - One brick per tool, its versions an `engines:` catalogue (status,
    upstream end of life, packages, built or on demand).
  - A node pins `{id, version, engine}`, and faults gain an engine
    range.
  - A generated catalogue tracks what exists.
  - **New bricks only for a new tool** (MySQL).
- **The tools never read `technology.version`** (log.md L1). The major
  is fixed in the `postgres` id, the folder and literal `19` paths.
  - The axis fits because the catalogue already holds one definition
    per id.
  - The one-time work is in versions-draft §15.
- **PostgreSQL 13 is dearer than it looks.** The brick's own setup uses
  16's reserved connections and 14's `pg_read_all_data`, and fake aging
  reads 17's views.
  - PGDG still builds 10 to 14 for Debian 13. A 13 engine layer costs
    about 180 MB more, because it depends on `libllvm19`.
- **`.tech`: an exposure class, not paperwork** (owner direction,
  ruled VM-Q5; versions-draft §8). The mechanism is the
  security-advisor's.
  - Internal nodes' engines are reported but raise no TODO.
  - The bastion, everything its web front proxies, and the hosts keep
    the full treatment.
- **Missions: a fifth resolution, `change`** (ruled VM-Q8;
  migrations-draft §4).
  - It carries a window, a **measured downtime budget** (the
    scheduler's per-minute errors and latencies, plus lost writes) and
    sealed end-state checks.
  - The target is pre-provisioned; the GM stays "stop only".
- **Four mission kinds with trap catalogues**: PostgreSQL major upgrade
  (four methods, blue/green through PgBouncer the low-downtime one),
  schema-to-schema with a mapping, MySQL to PostgreSQL, and provider
  moves.
- **The players' control panel is a game tool of its own** (ruled
  VM-Q15 and VM-Q22; control-panel.md).
  - The GM decides each scenario's buttons. The players use them to ask
    the customer's teams for an action: run a report now (D265, D269),
    rerun a job, pause a producer, a cutover.
  - Buttons are declared in `scenario.yaml`'s `panel:` (what players
    see). Their `valid_when` and expected use go in the answer key's
    `panel:`.
  - Actions come only from a fixed, game-wide catalogue, extended by a
    build.
  - The **`cutover` template** (Freeze changes, Stop the application,
    Start the application on `<target>`, Roll back to `<source>`, Close
    the change) is the recommended default for migrations, every
    default changeable.
  - Fixed game-wide: the look, greyed buttons, running actions, a
    duplicate press refused, the press log and the state file, and the
    GM agent only stopping the game.
  - Player documentation is a generic page plus a generated page per
    scenario, spoiler-safe by construction. The game assistant learns
    from both and never presses.
  - The press log feeds the downtime measure and the evaluation.
  - The D117 and D131 amendment now covers every scenario with a panel.
- **Order** (ruled VM-Q13, with the panel's step 0 proposed, VM-Q25):
  0. the players' control panel on its own, before `change`;
  1. `change` and the downtime measure;
  2. schema-to-schema with the `cutover` template;
  3. the engine axis with PostgreSQL 13;
  4. `pg_upgrade`;
  5. MySQL 8.4;
  6. provider moves.

  All of it comes after v1.0 (VM-Q7).
- **Ruled last** (VM-Q24 to VM-Q27, accepted as recommended):
  - a closed-list choice on a button;
  - the panel first, on its own;
  - `run-report` before the fake cloud, revising D269;
  - a routine panel by default.

## Safety, as kept

- Drafting only: no image was built, no container or stack started, and
  no game touched.
- The `research-fake-aging` worktree was not touched.
- Nothing was added to `.tech`, a manifest or a lockfile.
