# Versions and migrations: questions for the owner

Status: research, 2026-11-24. These are local IDs (VM-Q*), not register
IDs. The draft section each question concerns is in
[versions-draft.md](versions-draft.md) (V§) or
[migrations-draft.md](migrations-draft.md) (M§).

**The owner ruled on 2026-11-24.**

- On VM-Q15 the control panel replaces the scripted mailbox (below).
- On every other question from VM-Q1 to VM-Q18, in the owner's words:
  "otherwise ok". The recommended answers are accepted as written.

These are rulings on the research branch. They go to the main
registers (D numbers, closing O11's open part) only when the research
is brought into `dev`, which has not been done.

The owner on the panel, twice more on 2026-11-24. First: "buttons
(number and value) need to be polished a bit, these were just
propositions. the usage of this command pannel need to be well
documented as well." Then, on the polished set (VM-Q20 to VM-Q23):
"honest for the button, i'd leave that to the GM to decide. depending
on the mission/fault we may need more or less interactions. (i clearly
see starting batch processing for report manually, etc) So maybe that
could become a tool in itself for some specific game purposes." The
panel is now a game tool of its own, in
[control-panel.md](control-panel.md) (CP§). It raised VM-Q24 to VM-Q27.

**Closed record.** The owner answered VM-Q24 to VM-Q27 on 2026-11-24:
"agreed to your recomendations. I'll you have the spec writer crunch
this and prepare a proper v1.2". Every question is now answered or
superseded, and this folder is the closed research record. The work
continues as version v1.2 (branch `v1.2-spec`,
`specs/versions/v1.2/`), whose README maps each VM-Q to its D or O
entry.

## Answered 2026-11-24: the panel's last four, accepted as recommended

The owner, verbatim: "agreed to your recomendations."

- **VM-Q24 (CP§2.4): may a button take a choice?**
  - "Run March's report now" needs a month. VM-Q15 ruled out free text
    and request types.
  - Recommended: one **closed list** per button at most (a period, a
    job, a release), its values fixed by the scenario or computed
    ("the last twelve months"), never free text.
  - The alternative, one button per value, crowds the panel.
- **VM-Q25 (CP§10, M§12): the panel's place in the order.**
  - Recommended: **a step of its own, before the `change` resolution**
    (step 0 of VM-Q13's order). It brings the page, the loop, the press
    log, the documentation and generator, and a first catalogue
    (`run-job`, `run-report`, `pause-producer` and `resume-producer`).
  - Audit scenarios can use it at once. The `cutover` template's
    actions come with the first `change` mission.
- **VM-Q26 (CP§3, CP§8): `run-report` before the fake cloud.**
  - D269 placed "run March's report now" later, on an instance spawned
    for the occasion, so the live setup is barely disturbed.
  - Recommended: allow `run-report` on a node the scenario names (the
    live reporting server, or a pre-provisioned one) before spawning
    exists, which revises D269's "on a spawned instance". The
    disturbance to the live setup is then part of what the players
    weigh. `on=spawned` comes with the fake cloud.
  - The alternative keeps D269 as is, and the panel has no report run
    until the fake cloud exists.
- **VM-Q27 (CP§7.4): a panel's presence as a hint.**
  - If only scenarios with a panel-related fault have a panel, its
    presence alone is a hint.
  - Recommended: **a routine panel by default** in every scenario with
    scheduler jobs: one "Run a job now" button over all its jobs (a
    choice), and one "Run a report now" where it has periodic reports.
    The GM may remove it or add to it. Its presence then says nothing.
  - The alternative is a panel only where the GM declares one, with the
    designed-system rule (CP§6.2) as the only guard.

Each of the four is ruled as its "Recommended" line reads.

## Answered 2026-11-24 (earlier)

### VM-Q22 (CP§5): one button set for every mission? Answered no

- **The owner**, verbatim: "honest for the button, i'd leave that to the
  GM to decide. depending on the mission/fault we may need more or less
  interactions. (i clearly see starting batch processing for report
  manually, etc) So maybe that could become a tool in itself for some
  specific game purposes."
- **Ruled**:
  - **The GM decides a scenario's buttons**: how many, their labels,
    their order and states, and what each triggers. They are decided
    per mission and per fault, as fault selection is.
  - **The panel becomes a game tool of its own**, usable in any
    scenario.
- **Draft**:
  - CP§2: the declaration, in `scenario.yaml` for what players see and
    in the answer key for the GM side.
  - CP§3: the fixed action catalogue.
  - CP§4: the five-button set as the **`cutover` template**, the
    recommended default for a `change` mission.
  - CP§5: what stays fixed game-wide.
  - CP§6: the generic and generated player pages.
  - CP§7: the author's guidance.
  - CP§8: the stance, with the D117 and D131 amendment now covering
    every scenario with a panel.

### Superseded by the VM-Q22 ruling

- **VM-Q20 (the five-button set)**: it is now the `cutover` template's
  default set, not a fixed set (CP§4).
- **VM-Q21 (Roll back after Start, until Close)**: now a template
  default the GM may change.
- **VM-Q23 (the application team acknowledges completion only)**: now a
  template default the GM may change.
- **VM-Q19 (an Abort button)**: it became the template's "Roll back to
  `<source>`", superseded with VM-Q20.

### VM-Q15 (M§6): the dev team during play: a control panel

- **Asked**: may a scripted dev team act during play? The draft
  recommended a mailbox with a closed set of requests and scripted
  replies.
- **The owner**, verbatim: "i believe simplified communication would be
  even easier (a control pannel with distinct button to notify our
  readiness, execution and end of procedure from our side, and
  triggering whatever procedure need to be done on the backend side) ?"
- **Ruled**: a control panel replaces the mailbox.
  - It has one button per step on the players' side: ready, executing
    (the cutover has started) and done (the end of the procedure).
  - Each press triggers the backend's procedure for that step: the dev
    team's freeze or drain, the application's release, the repoint, or
    whatever the mission defines.
  - There is no free text and there are no request types.
  - For each mission, the answer key defines what each button triggers
    and when pressing it is valid.
  - The panel logs every press with its time. The log feeds the downtime
    measure and the evaluation. Pressing too early, pressing out of
    order and desync become failure modes and traps.
  - The panel sits on the bastion's web front, beside the home's
    sections, and every `change` mission reuses it.
  - The GM agent stays "stop only".
- **Draft**: M§6.3 covers the panel, M§6.4 the stance check, M§6.5 the
  coordination traps. Also changed: the answer key's `panel:` (M§4),
  the scheduled handout for the revised mapping (M§8.3) and the order
  (M§12).
- **What the ruling implies**: the panel's procedures, and handouts
  delivered at a scenario time during play, change the load mid-game.
  D117 and D131 rule that out today, so they need an amendment for
  `change` missions when this reaches the spec (M§6.4). "Stop only",
  the report as the only interaction with the GM, and D48 are all left
  as they are.

### Accepted as recommended ("otherwise ok")

- **VM-Q1 (V§1): new bricks or sub-bricks?**
  - **Sub-bricks, called engines.**
    - One brick per tool, its versions an `engines:` catalogue in its
      `brick.yaml`.
    - A node pins `{id, version, engine}`.
    - One image per brick version and engine.
  - A new brick only for a new tool (MySQL).
- **VM-Q2 (V§11): the first legacy engine.**
  - **PostgreSQL 13.** It costs about the same as 14, and it carries
    the most legacy traps.
- **VM-Q3 (V§5, V§9): when engines are built.**
  - The current engine is built and tested at every release.
  - A legacy engine is built and tested when a scenario first pins it,
    with a dependency check at that first build.
- **VM-Q4 (V§11): fake aging.**
  - The fill, history and clean restart become engine-aware for each
    legacy engine that is built, as part of adding it.
- **VM-Q5 (V§8): the scope of relaxing `.tech`.**
  - **An exposure class.**
    - Engines and tools on nodes with no published port and no web
      route: `cve-watch` reports them, but they raise no TODO and need
      no `[[ignore]]`.
    - The bastion, everything its web front proxies, the host engines,
      and anything on an internet-facing host outside the overlay keep
      today's treatment.
    - A CVE that reaches the host is flagged even when internal.
  - The security-advisor owns the mechanism.
- **VM-Q6 (V§13): hand-installed servers and older operating systems.**
  - Later, as engine-entry fields (`layout:`, `base:`), after the first
    legacy engine has been played.
- **VM-Q7 (V§14): when.**
  - The first release after v1.0. Nothing enters v1.0.
  - Exception: the brick's hard-coded `19` paths may be replaced by
    `PG_MAJOR` when a v1.0 chunk touches those files anyway.
  - O11's open part closes on these answers once they reach the
    registers.
- **VM-Q8 (M§1, M§4): a fifth expected resolution.**
  - **`change`**, with an answer-key entry: the goal; the constraints
    (window, downtime budget, no data loss, what to keep); sealed
    change checks; the accepted methods; the deliverables.
  - "Migration mission" stays an informal name.
- **VM-Q9 (M§4): the difficulty score.**
  - A change counts three, each trap one.
- **VM-Q10 (M§2): plan-only missions.**
  - `propose` on a change is allowed, judged on the report.
- **VM-Q11 (V§7, M§9): which MySQL.**
  - Oracle's MySQL **8.4 LTS**, from Oracle's APT repository, on the
    game's `debian:13-slim` base.
  - The direction is MySQL to PostgreSQL only. MariaDB and PostgreSQL
    to MySQL come later, if ever.
- **VM-Q12 (M§9.1): the MySQL data.**
  - A small legacy domain written for MySQL first, not a translation of
    the clinic's domains.
- **VM-Q13 (M§12): the order.**
  1. `change`, the downtime measure and the plan-only mission, with
     replication set-up as the first `change`.
  2. The schema-to-schema mission on PostgreSQL 19, with the dev-team
     control panel (VM-Q15).
  3. The engine axis with 13, and an upgrade onto a pre-provisioned 19
     node.
  4. The pair image and `pg_upgrade`.
  5. MySQL.
  6. Provider moves, after the fake cloud.
- **VM-Q14 (V§6): the game assistant.**
  - It reads the node's version and writes SQL for that version, with
    both dialects changed together.
  - With MySQL, the same assistant covers both engines.
  - It reads the panel's state but never presses a button (CP§9).
- **VM-Q16 (M§3.1): a finer downtime measure.**
  - The scheduler's minute line gains a per-second error count, or the
    first and last error instants.
- **VM-Q17 (M§8.1): the mapping workbook.**
  - One CSV per sheet on the bastion, the canonical form.
  - An optional `.xlsx` generated from the same source, its generator
    through the dependency check.
- **VM-Q18 (M§9.1): the MySQL-to-PostgreSQL tool.**
  - A throwaway prototype before choosing: pgloader against 8.4, with
    and without `mysql_native_password`, and pg_chameleon.
  - The `mysqldump`/CSV path is always available.
