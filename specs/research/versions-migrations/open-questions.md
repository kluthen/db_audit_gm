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

The owner on the panel, later on 2026-11-24: "buttons (number and value)
need to be polished a bit, these were just propositions. the usage of
this command pannel need to be well documented as well." The polished
set and its documentation are in [control-panel.md](control-panel.md)
(CP§). They raise VM-Q20 to VM-Q23.

## Open

- **VM-Q20 (CP§1–§3): the panel's buttons.**
  - Recommended: **five buttons**, from the steps of a real cutover
    where the DBA asks the application team to act:
    1. **Freeze changes**: no release, no schema change, listed jobs
       held. Valid from Not started.
    2. **Stop the application**: the go. The application is put in
       maintenance and its writes stop. Valid from Frozen.
    3. **Start the application on `<target>`**: our side is done and
       checked. The release, the connection, maintenance off. Valid from
       Application stopped.
    4. **Roll back to `<source>`**: the no-go. The old release and
       connection, maintenance off, the freeze kept. Valid from
       Application stopped, and from Running on `<target>` (VM-Q21).
    5. **Close the change**: we are finished. The freeze is lifted and
       the held jobs released. Valid from Frozen and from Running on
       `<target>`.
  - Pre-checks, the data move and validation are the players' own work,
    with nothing to trigger, so they have no button: they go in the
    report.
  - The panel enforces the buttons' order, never readiness. Stop, Start
    and Roll back ask for one confirmation.
- **VM-Q21 (CP§2): Roll back after Start.**
  - Recommended: yes, until Close. A real team can roll back for a
    while after the hand-back.
  - Writes the application made on the target are then the players'
    problem (a reverse sync, or the loss stated in the report). Judging
    that is the lesson.
  - The alternative, Roll back only before Start, is simpler but leaves
    a broken start with no way back.
- **VM-Q22 (CP§5): one set for every mission.**
  - Recommended: the same five buttons, labels and meanings in every
    `change` mission. A mission fills in only the node names in the
    labels and the actions behind each button.
  - A mission may neither rename nor omit a button. A button its best
    path doesn't need (Stop and Start under a blue/green cutover
    through the players' own pooler) stays, unpressed.
  - Missions with no application team (setting up a standby,
    plan-only) have no panel.
- **VM-Q23 (CP§4): what the application team says back.**
  - Recommended: only that each action completed, and when. "Running on
    records-new since 14:09", with no verdict such as "smoke test
    passed".
  - Whether the application works is read in its logs and dashboards.
    A verdict from the application team would do part of the players'
    checking for them.

## Settled by VM-Q20

- **VM-Q19 (M§6.3): an Abort button.**
  - It was recommended as a fourth button after the owner's three.
  - The polished set keeps it as **Roll back to `<source>`**, named for
    what the application team does. It now leaves the panel Frozen, so
    a retry can follow, and Close lifts the freeze.
  - It stands or falls with VM-Q20 and VM-Q21.

## Answered 2026-11-24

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
  - It reads the panel's state but never presses a button (M§6.3).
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
