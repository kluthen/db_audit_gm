# Versions and migrations: questions for the owner

Status: research, 2026-11-24. These are local IDs (VM-Q*), not register
IDs. They advance O11's open part, D396 and D272, and touch no decision
of record. Each has a recommended answer; the draft section it concerns
is in [versions-draft.md](versions-draft.md) (V§) or
[migrations-draft.md](migrations-draft.md) (M§). The first six matter
most.

## The ones that shape the work

- **VM-Q1 (V§1): new bricks or sub-bricks?**
  - Recommended: **sub-bricks, called engines**. One brick per tool,
    the tool's versions an `engines:` catalogue in its `brick.yaml`,
    a node pinning `{id, version, engine}`, one image per brick version
    and engine. A new brick only for a new tool (MySQL).
  - Weighed: one brick per major (cheap to start, copies drift, a dozen
    call sites hard-code the `postgres` id); a base brick with children
    (machinery the game doesn't need); old brick versions as old
    engines (rejected: frozen docs and validators).
- **VM-Q15 (M§6): may a scripted dev team act during play?**
  - The owner's dev team means in-play changes made on the players'
    request, which D117 and D131 rule out today. The GM talking to the
    players mid-game is D48's later idea.
  - Recommended: a **scripted mailbox** on the bastion. It takes a
    closed vocabulary (announce a window, freeze, request a release,
    repoint, go, no-go). Replies and actions (switch a scheduler to the
    release's queries, repoint a connection) are written at design time
    and applied by a GM-side loop. The GM agent stays "stop only". The
    same mailbox carries scheduled injects such as the revised mapping.
- **VM-Q5 (V§8): the scope of relaxing `.tech`.**
  - Owner direction: relax it, since services are not exposed to the
    internet.
  - Recommended: an **exposure class**, not a blanket rule.
    - **Internal game content** covers engines and tools on nodes with
      no published port and no web route, on the game's overlay.
      `cve-watch` reports their matches but raises no TODO and needs no
      `[[ignore]]`. One owner ruling covers the class.
    - **Exposed** covers the bastion, everything its web front proxies
      (Grafana, Prometheus, pgwatch, docs), the host engines, and
      anything on an internet-facing host outside the overlay. These
      keep today's treatment.
    - Flagged even when internal: a CVE that reaches the host
      (container escape).
    - The mechanism is the security-advisor's.
- **VM-Q2 (V§11): the first legacy engine.**
  - The candidates:
    - **13**: D396's example, out of support since 2025-11-13.
    - **14**: out of support since 2026-11-12.
    - **16** or **17**: the cheapest. The brick's own setup uses 16's
      reserved connections, and fake aging reads 17's views.
  - Recommended: **13**.
    - It costs about the same as 14, since both need the same fallbacks.
    - It carries the most legacy traps: MD5 by default, `PUBLIC`'s
      `CREATE` on `public`, the most removed settings.
    - It is the version the owner named.
- **VM-Q8 (M§1, M§4): a fifth expected resolution, `change`.**
  - Recommended: yes. A migration is a requested change on a system
    that may be healthy, not a fault to fix.
  - Its answer-key entry holds:
    - the goal;
    - the constraints: window, downtime budget, no data loss, what to
      keep;
    - sealed change checks on the end state;
    - the accepted methods and the deliverables.
  - "Migration mission" stays an informal name for a scenario centred
    on a `change`.
- **VM-Q13 (M§12): the order.**
  - Recommended:
    1. `change`, the downtime measure and the plan-only mission, with
       replication set-up as the first `change`: no new image.
    2. The schema-to-schema mission on PostgreSQL 19, with the dev-team
       mailbox.
    3. The engine axis with 13, and an upgrade onto a pre-provisioned 19
       node.
    4. The pair image and `pg_upgrade`.
    5. MySQL.
    6. Provider moves, after the fake cloud.

## Versions

- **VM-Q3 (V§5, V§9): build every engine at every release, or on
  demand?**
  - Recommended: the current engine is built and tested at every
    release.
  - A legacy engine is built and tested when a scenario first pins it.
    Its first build passes the dependency check.
  - This keeps test time and `.tech` small.
- **VM-Q4 (V§11): fake aging on a legacy engine.**
  - The fill, history and clean restart read 17's views.
  - Recommended: make them engine-aware for each built legacy engine,
    as part of adding it. Quick games (the junior week's kind) are fake
    aged, and an upgrade mission is a natural quick game.
  - The alternative, real aging only, is cheaper but keeps legacy
    engines out of quick games.
- **VM-Q6 (V§13): hand-installed servers and older operating systems.**
  - D396's "tools installed by hand" is a layout (paths, service
    scripts), not a version. A collation-corruption trap needs an older
    Debian under the old engine.
  - Recommended: both later, as engine-entry fields (`layout:`,
    `base:`), after the first legacy engine has been played.
- **VM-Q7 (V§14): when.**
  - Recommended: the first release after v1.0. Nothing enters v1.0.
  - Exception: the brick's hard-coded `19` paths may be replaced by
    `PG_MAJOR` whenever a v1.0 chunk touches those files anyway.
  - On the owner's reading, O11's open part (which engine versions
    first; how upgrade scenarios fit the budget) closes with this draft.
- **VM-Q14 (V§6): the game assistant across engines.**
  - Today both definitions say "PostgreSQL 19".
  - Recommended: it reads the node's version and writes SQL for it,
    with both dialects changed together. When MySQL comes, the same
    assistant covers both engines rather than a second assistant.

## Missions

- **VM-Q9 (M§4): a change in the difficulty score.**
  - Recommended: a change counts three and each trap counts one. A
    "normal" mission (10) is then one change, a handful of traps and
    two or three hidden audit faults.
- **VM-Q10 (M§2): plan-only missions.**
  - Recommended: allow `propose` on a change ("tell us how and what
    will break"), judged on the report.
  - They are cheap and need no target node: the first missions
    available.
- **VM-Q16 (M§3.1): a finer downtime measure.**
  - The scheduler logs errors per minute, too coarse for a cutover of a
    few seconds.
  - Recommended: add a per-second error count, or the first and last
    error instants, to its minute line. This is a small scheduler
    change.
- **VM-Q17 (M§8.1): the mapping workbook's form.**
  - Recommended: one CSV per sheet on the bastion, the canonical form.
  - An `.xlsx` generated from the same source on the web front is
    optional; its generator needs a dependency check.
- **VM-Q11 (V§7, M§9): which MySQL, which direction.**
  - Recommended: Oracle's MySQL **8.4 LTS**, from Oracle's APT
    repository on the game's `debian:13-slim` base, in the
    **MySQL-to-PostgreSQL** direction only.
  - MariaDB, a brick of its own, and PostgreSQL to MySQL come later, if
    ever.
- **VM-Q12 (M§9.1): the MySQL data.**
  - Recommended: a small legacy domain written for MySQL first (the old
    booking system), not a translation of the clinic's PostgreSQL
    domains.
- **VM-Q18 (M§9.1): the MySQL-to-PostgreSQL tool.**
  - Debian 13's pgloader most likely cannot log in to MySQL 8.4's
    default authentication. That is inferred, not tested.
  - Recommended: a throwaway prototype before choosing, testing
    pgloader against 8.4 with and without `mysql_native_password`, and
    pg_chameleon.
  - The `mysqldump`/CSV path always works, and the mission should not
    depend on one tool.
