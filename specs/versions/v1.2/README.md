# v1.2 — several versions of a tool, the players' control panel, change missions

**Register IDs used on this branch (`v1.2-spec`): D644–D669 and
O326–O328.**

- D630 was reserved here and never used.
- These were taken from `doc-ids`, which saw D625–D629 and O314–O325
  already used by another branch's worktree (`v1.1-fogbank-spec`) and
  D631–D643 reserved in the repository. The merge into `dev` must still
  run `doc-ids compare` for collisions with whatever `dev` gained in
  between: the junior week is writing to `dev`'s registers.

Status: draft. **The master spec is consolidated (2026-11-24) and
awaits the owner's approval**, with its access model and companions.
There is no build plan yet; it is written once the owner approves (and
see O328).

The version was opened on 2026-11-24 by the owner, who named it:
"agreed to your recomendations. I'll you have the spec writer crunch
this and prepare a proper v1.2" (D656). What v1.1 holds is not set
here, and v1.2 assumes nothing of it.

## Goal

DBA work closer to production practice, as D272 set for after v1.0
("exercices on migration (pg from one version to another, ...)") and
D396 placed from v1.0 ("versions at a global scope: pg 13, older
tools ... and migrate up to standard"):

- **Several versions of a tool**: a brick's engines, PostgreSQL 13
  first (D644–D647).
- **The players' control panel**: a game tool through which players ask
  the customer's teams for actions, its buttons the GM's choice
  (D658, D662–D666).
- **Change missions**: the `change` resolution, measured downtime,
  replication set-up, a PostgreSQL major upgrade, and a schema-to-schema
  migration with a mapping (D651–D653, D659, D660, D667, D668).

## Scope

In v1.2, in this order (D656, D664):

0. **The players' control panel**: page, loop, press log, state file,
   generic documentation, the `control-panel` skill and its lint. The
   first actions: `run-job`, `run-report` (on a named node, D665),
   `pause-producer` and `resume-producer`. The routine panel by default
   (D666). Audit scenarios use it at once.
1. **`change`**: the resolution, change checks, the downtime measure
   with the scheduler's per-second count, plan-only missions,
   scheduled handouts; replication set-up as the first change.
2. **Schema-to-schema with a mapping** on PostgreSQL 19, with the
   `cutover` template and its actions (freeze, held jobs, maintenance,
   release, repoint).
3. **The engine axis** with PostgreSQL 13, and the upgrade from 13 to
   19 by dump and restore, logical replication or blue/green onto a
   pre-provisioned 19 node.
4. **The pair image** and in-place `pg_upgrade`.

Proposed out, each an owner question:

- **MySQL** and cross-engine migration (D654, D655, D661): a later
  version (O327).
- **Provider moves**: after the fictional cloud (O326).

Out by ruling: hotfix missions, install layouts and older bases (D649),
old clients, PostgreSQL to MySQL and MariaDB (D654), a report on a
spawned instance (D665).

## Definition of done

Master spec section 15: engines and the pair image, the brick and fault
tests per engine, fake aging on 13, the control panel and its
documentation, change missions and the downtime measure, three short
fixture scenarios played through (each under thirty minutes, minimal
environment, no aged run), security, the assistant, and the specs and
skills.

## Gates before the build plan

1. **The owner approves** the master spec, its access model and
   companions, which also confirms master spec 6.10's amendment of the
   "no events outside the schedule" rule.
2. **Dependency checks by the security-advisor**:
   - PostgreSQL 13's packages (PGDG for Debian 13, and the archive for
     an exact minor);
   - the pair image;
   - the panel's web handler on the bastion.

   MySQL 8.4 and pgloader or pg_chameleon join if O327 places MySQL
   here. They are not run yet.
3. **A v1.2 prerequisite, the security-advisor's**: the exposure class
   in `.tech` (D648), with one platform entry per built engine.
4. **O326 to O328 answered**.

## Documents

| Document | What |
|---|---|
| [master-spec.md](master-spec.md) | The consolidated deliverable, awaiting approval |
| [access-model.md](access-model.md) | Its access model: the panel, the `panel-loop` machine actor, the assistant, the wrappers |
| [control-panel-player.md](control-panel-player.md) | The players' documentation: the generic page, the `cutover` template's player text, an example of a generated game page |
| [control-panel-author.md](control-panel-author.md) | The GM and author's documentation: the declaration, the action catalogue, the `cutover` template, designing buttons without giving a fault away, the press log |
| [trap-catalogues.md](trap-catalogues.md) | The trap catalogues: major upgrade, schema-to-schema, coordination, and MySQL for later |

**The research behind it** is
[specs/research/versions-migrations/](../../research/versions-migrations/README.md),
closed on 2026-11-24. It holds the drafts, the research log with its
sources (the code read, upstream support dates and packages,
`pg_upgrade`, logical replication, MySQL, tools, the game's exposure)
and the owner's questions VM-Q1 to VM-Q27. Where the research and this
version differ, this version wins.

## From the research's questions to the registers

| Research | Register | Ruling |
|---|---|---|
| VM-Q1 | D644 | engines: sub-bricks, a new brick only for a new tool |
| VM-Q2 | D645 | PostgreSQL 13 first |
| VM-Q3 | D646 | current built every release, legacy on demand |
| VM-Q4 | D647 | fake aging engine-aware |
| VM-Q5 | D648 | `.tech` exposure class |
| VM-Q6 | D649 | layouts and older bases later |
| VM-Q7 | D650 | after v1.0, in v1.2; closes O11's open part with D645 |
| VM-Q8 | D651 | the `change` resolution |
| VM-Q9 | D652 | a change counts three |
| VM-Q10 | D653 | plan-only missions |
| VM-Q11 | D654 | MySQL 8.4 LTS, MySQL to PostgreSQL; its version O327 |
| VM-Q12 | D655 | a MySQL-first legacy domain |
| VM-Q13 | D656 | the order; v1.2 named |
| VM-Q14 | D657 | the assistant |
| VM-Q15 | D658 | a control panel, not a mailbox |
| VM-Q16 | D659 | per-second error count |
| VM-Q17 | D660, revised by D669 | the mapping: one Markdown handout per version, generated from a GM-side YAML source (D669); D660's CSV and `.xlsx` dropped |
| VM-Q18 | D661 | MySQL tool after a prototype |
| VM-Q19, Q20, Q21, Q23 | D662 | superseded: the `cutover` template's buttons and defaults |
| VM-Q22 | D662 | the GM decides the buttons; the panel a tool of its own |
| VM-Q24 | D663 | one closed-list choice per button |
| VM-Q25 | D664 | the panel first |
| VM-Q26 | D665 | `run-report` on a named node; revises D269 |
| VM-Q27 | D666 | a routine panel by default |
| Owner direction: downtime | D667 | measured downtime as the objective |
| Owner direction: the schema mission | D668 | schema-to-schema with a mapping |
| Owner ruling: the mapping's format | D669 | one Markdown handout per version, generated from a GM-side YAML source; no `.xlsx` (revises D660) |
| Provider moves (research §10) | O326 | open |
| MySQL's placement | O327 | open |
| v1.2's start | O328 | open |

## Open

- **O326**: provider moves out of v1.2 (recommended).
- **O327**: MySQL in a later version (recommended).
- **O328**: the build plan after the master spec's approval and v1.0's
  release; nothing assumed of v1.1 (recommended).
