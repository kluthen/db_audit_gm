# Research: several versions of a tool, and migration missions (D396, D272, O11)

Status: research, 2026-11-24, on branch `research/versions-migrations`
(from dev `1dae627`). It is exploratory: nothing here is ruled or built
into the game. It advances O11's open part, D396 ("from v1.0: versions
at a game-wide scope") and D272's migration exercises. Any decision
goes to the main registers once the owner rules.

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
| [migrations-draft.md](migrations-draft.md) | Migration missions. It covers the `change` resolution and its answer-key entry, downtime as a measured objective, what the GM plants, the dev team as a scripted mailbox, and the PostgreSQL upgrade methods. It also has the trap catalogues: major upgrade, schema-to-schema with a mapping, MySQL to PostgreSQL. It ends with provider moves (with the fake cloud), replication and hotfixes, and the order of work |
| [open-questions.md](open-questions.md) | VM-Q1 to VM-Q18, the owner's decisions, each with a recommended answer |
| [log.md](log.md) | The dated research log: L1, the game's code as it stands; L2, upstream facts (support dates, packages, pg_upgrade, logical replication, MySQL, tools), with sources; L3, how a game is exposed |

Sibling research: `research/fake-cloud` (`738f757`),
`specs/research/fake-cloud/`. Its managed database is one end of a
provider move (migrations-draft §10, §8.6). Its request spool is the
pattern for the dev-team mailbox (§6.3).

## Status snapshot

- **Recommendation: sub-bricks, called engines** (versions-draft §1).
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
- **`.tech`: an exposure class, not paperwork** (owner direction;
  versions-draft §8).
  - Internal nodes' engines are reported but raise no TODO.
  - The bastion, everything its web front proxies, and the hosts keep
    the full treatment.
- **Missions: a fifth resolution, `change`** (migrations-draft §4).
  - It carries a window, a **measured downtime budget** (the
    scheduler's per-minute errors and latencies, plus lost writes) and
    sealed end-state checks.
  - The target is pre-provisioned; the GM stays "stop only".
- **Four mission kinds with trap catalogues**: PostgreSQL major upgrade
  (four methods, blue/green through PgBouncer the low-downtime one),
  schema-to-schema with a mapping, MySQL to PostgreSQL, and provider
  moves.
- **For the owner first**: VM-Q1 (the model), VM-Q15 (a scripted dev
  team in play, a stance change), VM-Q5 (`.tech`'s scope), VM-Q2 (the
  first legacy engine), VM-Q8 (`change`) and VM-Q13 (the order).

## Safety, as kept

- Drafting only: no image was built, no container or stack started, and
  no game touched.
- The `research-fake-aging` worktree was not touched.
- Nothing was added to `.tech`, a manifest or a lockfile.
