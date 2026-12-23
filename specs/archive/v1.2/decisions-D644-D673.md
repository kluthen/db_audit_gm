> **Archived 2026-12-23.** v1.2 was released on 2026-12-07 with v1.1 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); entries D644 to D673 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`.

- **D644 (2026-11-24, the owner, "otherwise ok"; research VM-Q1):
  several versions of a tool are a brick's engines.** One brick per
  tool, an `engines:` catalogue in `brick.yaml`, a node pinning `{id,
  version, engine}`, one image per brick version and engine; a new
  brick only for a new tool. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 5.1–5.3.
- **D645 (2026-11-24, the owner; VM-Q2): PostgreSQL 13 is the first
  legacy engine,** about as dear as 14 and richer in legacy traps.
  Closes O11's open part with D650. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 5.5.
- **D646 (2026-11-24, the owner; VM-Q3): the current engine is built and
  tested at every release, a legacy engine on demand** at its first
  pin, its dependency check then. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 5.3.
- **D647 (2026-11-24, the owner; VM-Q4): fake aging is made engine-aware
  for each built legacy engine,** as part of adding it. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 5.5.
- **D648 (2026-11-24, the owner; VM-Q5 and his direction "relax .tech a
  bit"): an exposure class in `.tech`:** internal game content reported
  without to-do items or per-CVE acceptance; the bastion, what its front
  proxies and the hosts keep full treatment; host-reaching CVEs flagged.
  The mechanism is the security-advisor's. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 10.
- **D649 (2026-11-24, the owner; VM-Q6): install layouts and older
  bases for engines come later,** after PostgreSQL 13 is played. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 2.
- **D650 (2026-11-24, the owner; VM-Q7): versions game-wide come after
  v1.0, in v1.2;** nothing enters v1.0 but replacing the brick's literal
  `19` where a v1.0 chunk touches it. With D645 closes O11's open part.
  Now in: [versions/v1.2/README.md](versions/v1.2/README.md).
- **D651 (2026-11-24, the owner; VM-Q8): `change` is a fifth expected
  resolution,** with an answer-key entry (goal, constraints, change
  checks, methods, deliverables). Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 7.1–7.3.
- **D652 (2026-11-24, the owner; VM-Q9): a change counts three in the
  difficulty score, each trap one.** Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 7.3.
- **D653 (2026-11-24, the owner; VM-Q10): plan-only missions** (`propose`
  on a change) are allowed, judged on the report. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 7.1.
- **D654 (2026-11-24, the owner; VM-Q11): MySQL enters as Oracle's MySQL
  8.4 LTS** on the game's `debian:13-slim`, MySQL to PostgreSQL only;
  MariaDB and the reverse later, if ever. Its version is O327. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 14.
- **D655 (2026-11-24, the owner; VM-Q12): MySQL's data is a small legacy
  domain written for MySQL first,** not a translation. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 14.
- **D656 (2026-11-24, the owner; VM-Q13, then "prepare a proper v1.2"):
  the order is the panel, `change`, schema-to-schema, the engine axis,
  `pg_upgrade`, MySQL, provider moves; the owner names it v1.2** and has
  it consolidated. Now in: [versions/v1.2/README.md](versions/v1.2/README.md).
- **D657 (2026-11-24, the owner; VM-Q14): the game assistant reads the
  node's version, learns the panel from the players' pages, never
  presses;** both definitions change together. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 11.
- **D658 (2026-11-24, the owner; VM-Q15): a control panel of buttons,
  not a mailbox, is how players reach the customer's teams;** no free
  text; the GM agent stays "stop only". Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 6.
- **D659 (2026-11-24, the owner; VM-Q16): the scheduler's minute line
  gains a per-second error count.** Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 7.4.
- **D660 (2026-11-24, the owner; VM-Q17): the mapping workbook is one CSV
  per sheet,** an `.xlsx` optional. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 8.3.
- **D661 (2026-11-24, the owner; VM-Q18): MySQL's migration tool is
  chosen after a throwaway prototype** (pgloader on 8.4, pg_chameleon);
  the dump path always works. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 14.
- **D662 (2026-11-24, the owner, "i'd leave that to the GM to decide";
  VM-Q22): the GM decides each scenario's buttons; the panel is a game
  tool of its own;** the five cutover buttons become the `cutover`
  template, its defaults changeable. Supersedes research VM-Q19–21, 23.
  Now in: [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 6.2, 6.5.
- **D663 (2026-11-24, the owner, "agreed to your recomendations";
  VM-Q24): a button may offer one closed list,** never free text. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 6.3.
- **D664 (2026-11-24, the owner; VM-Q25): the panel comes first, on its
  own,** before `change`, with `run-job`, `run-report` and the producer
  pause. Now in: [versions/v1.2/README.md](versions/v1.2/README.md).
- **D665 (2026-11-24, the owner; VM-Q26): a report may run on demand on
  a node the scenario names** before the fictional cloud can spawn one.
  Revises D269's "on an instance spawned for the occasion". Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 6.4.
- **D666 (2026-11-24, the owner; VM-Q27): a routine panel by default** in
  every scenario with scheduler jobs, so a panel's presence hints at
  nothing; the GM may remove it. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 6.9.
- **D667 (2026-11-24, the owner, "reduce down time to a maximum"):
  downtime is a change's objective, measured from the producers' logs**
  and set against a budget, never declared. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 7.4.
- **D668 (2026-11-24, the owner's direction, relayed): a schema-to-schema
  migration following a mapping workbook is a mission kind,** with a
  revised mapping delivered in play; written generically. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 8.3.
- **D669 (2026-11-24, the owner, "it isn't mandatory for it to be an
  xlsx. A dedicated md file is enough"): the mapping is one Markdown
  handout per version** (`mapping-v1.md`, the revision `mapping-v2.md`
  delivered in play), one section per table; generated from GM-side
  YAML, its authority. Revises D660: no CSV, no `.xlsx`. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 8.3.
- **D670 (2026-11-24, owner approval, relayed by the coordinator): v1.2's
  master spec, access model and companions approved** ("it's approved"),
  at `v1.2-spec` `febf0d2`, with the point reviewed in context: master
  spec 6.10's wording of in-play actions as part of the schedule. Now
  in: [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md)
  (status); [versions/v1.2/README.md](versions/v1.2/README.md) (gates).
- **D671 (2026-11-24, the owner, accepting the recommendation): provider
  moves stay out of v1.2,** later, version not set, once the fictional
  cloud exists. Closes O326. Now in:
  [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 2, 16.
- **D672 (2026-11-24, the owner, accepting the recommendation): MySQL and
  cross-engine migration go to a later version, not set;** the
  migration-tool prototype may run earlier as research. Closes O327.
  Now in: [versions/v1.2/master-spec.md](versions/v1.2/master-spec.md) 14, 16.
- **D673 (2026-11-24, the owner, accepting the recommendation): v1.2's
  build plan is written after the master spec's approval and after
  v1.0's release;** nothing of v1.1 assumed. Closes O328. Now in:
  [versions/v1.2/README.md](versions/v1.2/README.md) (gates).
