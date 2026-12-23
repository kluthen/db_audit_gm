# v1.2 — several versions of a tool, the players' control panel, change missions

**Register IDs used on this branch (`v1.2-spec`): D644–D673, D677 and
O326–O328** (O326–O328 raised and closed here). **On `v1.2-plan`
(2026-12-03): D766–D773.**

- D630 was reserved here and never used. D674–D676 were reserved by
  another session.
- `doc-ids` gave these numbers clear of `v1.1-fogbank-spec`, which uses
  D625–D629, D631–D643 and the twelve open-question numbers from 314
  to 325. The two branches' numbers do not overlap.
- Each merge into `dev` must still run `doc-ids compare` for
  collisions with whatever `dev` gained in between.

Status: **released 2026-12-07** with v1.1 ([release
notes](#release-notes)); working record archived in
[archive/v1.2/](../../archive/v1.2/README.md).

The master spec, its access model and companions were
approved by the owner on 2026-11-24 ("it's approved"; D670), at
`v1.2-spec` `febf0d2`. The same day the owner accepted O326–O328 as
recommended (D671–D673). Then the owner kept v1.2 as approved and
placed provider moves for discussion at v1.3 (D677). Its overlaps with
v1.1 were settled the same day under the owner's delegation (D679),
and the approved documents amended accordingly (their status notes).

On 2026-12-03, with v1.1 built (waves 1–4 merged into `dev`, its
release gate still to run), the overlaps were re-read against v1.1 as
built (D766; [below](#the-overlaps-against-v11-as-built-2026-12-03)),
the documents amended for what changed (D767–D772), and the
[build plan](build-plan.md) written. **The owner approved it the same
day** ("approved"; D773), as recommended: the plan as written (G1),
O354 yes (G6, chunk 3), D766–D772 kept. Its gates replaced the list
below from then on.

The version was opened on 2026-11-24 by the owner, who named it:
"agreed to your recomendations. I'll you have the spec writer crunch
this and prepare a proper v1.2" (D656).

**Where it stands among versions** (2026-11-24):

- **v1.0 is released**: tag `v1.0`, `main` `2a310a4`, published from
  `dev` `1dae627`, the commit `v1.2-spec` branched from.
- **v1.1 is Fogbank Cloud**, the fictional cloud provider
  ([v1.1](../v1.1/README.md)): its master spec, access model and build
  plan approved (D678), its build started on 2026-11-24. The owner:
  "we're begining to work on 1.1".
- v1.2 builds after v1.1. Its overlaps with v1.1, settled by D679, are
  below.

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

Out, settled by the owner on 2026-11-24:

- **MySQL** and cross-engine migration (D654, D655, D661): a later
  version, not set; the migration-tool prototype may run earlier as
  research (D672).
- **Provider moves**: later, version not set, once the fictional cloud
  exists (D671; its research `research/fake-cloud`,
  `specs/research/fake-cloud/`).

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

1. **Done (2026-11-24, D670)**: the owner approved the master spec, its
   access model and companions. That also confirmed master spec 6.10's
   amendment of the "no events outside the schedule" rule.
2. **Dependency checks by the security-advisor**: moved to the build
   plan's gate G3, run before the chunks that add packages:
   - PostgreSQL 13's packages (PGDG for Debian 13, and the archive for
     an exact minor);
   - the pair image;
   - on the bastion, only what the panel adds beyond v1.1's form
     handler, which v1.1 checks (likely nothing; D679).

   MySQL 8.4 and its migration tools are out of v1.2 (D672), and their
   check comes with their own version.
3. **Done by v1.1** (D681): the exposure class is in `.tech`; v1.2 adds
   one entry per built engine at its wave gates (build plan G4).
4. **Done (2026-11-24, D671–D673)**: O326 to O328 answered.
5. **v1.0 released**: done, 2026-11-23 (`main` `2a310a4`), so D673's
   condition is met. **v1.1 builds first** (the owner, "we're begining
   to work on 1.1"), and the owner has given no new ruling on v1.2's
   timing. The build plan is not written. It is written when the owner
   says, after the v1.1 overlaps below are settled, then approved by
   the owner. Before the plan, `v1.2-spec` merges into `dev` after
   `doc-ids compare`.

## Documents

| Document | What |
|---|---|
| [master-spec.md](master-spec.md) | The consolidated deliverable, approved 2026-11-24; 5.6 and 8.1 amended 2026-12-04 (D820, D824); 8.1 and 8.3 amended 2026-12-05 (D827, D829); 2, 5.6, 11 and 15 amended for the assistant's version (D831); 10 amended 2026-12-05: an old or end-of-life engine or tool run on purpose carries its risk, accepted within limits (D836) |
| [build-plan.md](build-plan.md) | The build plan, v15 (2026-12-04): v1 approved 2026-12-03 (D773); wave 1 started with G2 waived for its start; waves 1 to 3 merged; wave 3's preflight and fixes (D795–D814); wave 4's preflight (D815–D819); v16 (2026-12-04): chunk 18, the players' standby build, before chunk 14 (D820, D821; O369 closed), G7 closed (D822), the release gate a DRAFT joint release test with v1.1, real aging up to 8 hours (D823, D825; O370, O371 open); v17 (2026-12-05): wave 4's chunks as built (D826–D830); v18: the assistant's version check (D831); v19 (2026-12-05): the release gate approved, one release tagged `v1.1` and `v1.2`, a failing half holding both, the cutover delays kept, the rebuild as the OpenSSL fix and its check (D832–D835; O370–O372 closed) |
| [panel-interfaces.md](panel-interfaces.md) | The build's interfaces: capture W1 (the engine pin, images and the major, the panel and the answer key as loaded, scheduled deliveries, the scheduler's control commands; D774–D778), amended to chunk 1 as built (D779–D782; O359–O361) and chunk 3 (D783–D788; O362, O363); capture W2 (the panel kind, its press and front, the state file, the loop, `valid_when`, render's state and mounts, the press log; D789–D793; O364); capture W3 (the pair image, change checks and downtime, the mapping and expected figures; D795–D798; O366), §14.4 amended to chunk 10 as built (D803, D804); capture W4 (the scenario document's Changes and Control panel; D815); §18, the players' standby build (D820, D821), amended to chunk 18 as built (D828); §3.5's delays stated (D826), kept as built (D834; O372 closed) |
| [access-model.md](access-model.md) | Its access model, revising v1.1's: the panel, the `panel` machine actor, the assistant, the wrappers, the standby build's wrapper (D820) |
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
| The master spec's approval | D670 | approved, with its companions |
| Provider moves (research §10) | O326, closed by D671; placed by D677 | out of v1.2; the condition (the cloud) is met by v1.1; to be discussed at v1.3 |
| MySQL's placement | O327, closed by D672 | a later version; the prototype may run earlier as research |
| v1.2's start | O328, closed by D673 | the build plan after v1.0's release |

## Questions raised and closed in v1.2

Their register entries and their rulings are archived in
[archive/v1.2/](../../archive/v1.2/README.md#where-it-now-lives).

- O326 (closed by D671; placed by D677) — Are provider moves in
  v1.2? Ruled out, until the fictional cloud exists.
  - **Note, 2026-11-24**: the condition is met by v1.1, Fogbank Cloud,
    which brings the managed database. v1.1 itself leaves out moving
    between providers and creating servers. A move onto a
    pre-provisioned managed server would need no creation.
  - **Placement**: v1.2 stays as approved, and provider moves will be
    discussed at v1.3 (the owner: "we will keep it as approved, moving
    provier will discussed at v1.3"). Research:
    `research/fake-cloud`, `specs/research/fake-cloud/`; v1.1:
    `v1.1-fogbank-spec`.
- O327 (closed by D672) — Is MySQL in v1.2? Ruled: a later version,
  not set. Its migration-tool prototype may run earlier as research.
- O328 (closed by D673) — When does v1.2's build start? Ruled: its
  build plan is written after the master spec's approval and after
  v1.0's release.
  - **Note, 2026-11-24**: v1.0 is released, but v1.1 builds first. The
    plan waits for the owner's word on timing.

## v1.2 against v1.1: overlaps, and changes proposed to v1.2

v1.1 was read on `v1.1-fogbank-spec` at `a0f27b0`: master spec
sections 2, 3, 4, 6.2, 8 and 11.

**Settled on 2026-11-24 (D679, under the owner's delegation: "ok, i'll
[let] you resolve these conflicts as you can").** Every proposal below
is accepted as proposed; item 3 as its proposal, the panel's own unit.
The items marked *spec change* are applied to the master spec, the
access model and the companions (their status notes); items 8, 12 and
13 are notes for the build plan, below; items 9 and 10 change nothing;
item 15 was met by the merges. On v1.1's side, item 1 makes v1.1 build
its request machinery generically (D680), and item 14's exposure class
applies from v1.1's dependency checks (D681). The items are kept as
written, for the record.

1. **The press transport is built in v1.1.** v1.1 builds:
   - the bastion's form handler (`fcgiwrap` behind nginx);
   - a root-owned request spool and the sudo wrapper `gm-fogbank-request`;
   - a GM-side loop that claims requests through exec, one per game (a
     systemd user unit);
   - a root s6 renderer of a state file into pages.

   v1.2's master spec 6.6 assumed v1.2 built that transport and the
   cloud console would reuse it later. The direction reverses. *Spec
   change*, proposed: v1.2's panel reuses v1.1's handler, spool
   protocol and renderer pattern. A press becomes a second kind of
   request: its own spool directory and wrapper (`gm-panel-press
   <button> [<choice>]`), the same claim protocol. v1.2 builds no
   handler of its own.
2. **The panel's dependency check gets smaller.** v1.1 puts `fcgiwrap`
   through the security-advisor's check. Proposed: gate 2's "the
   panel's web handler" item becomes "only what v1.2 adds beyond
   v1.1's handler" (likely nothing).
3. **One loop or two.** v1.1's provider loop runs only in a game with
   servers, while a panel can exist without one. *Spec change*,
   proposed: the panel gets its own per-game unit, sharing v1.1's
   claim-and-state library rather than living inside the provider. The
   alternative, one machinery loop with both request kinds, is a build
   decision the owner may prefer.
4. **A CLI for the panel.** v1.1 gives its console a CLI (read verbs
   for players and the assistant, write verbs through the wrapper).
   v1.2's panel has only a page and a state file. *Spec change*,
   proposed for parity: a `panel` CLI on the bastion, with `state` and
   `history` (the assistant may run them), and `press <button>
   [<choice>]` for players only.
5. **Where the panel shows on the home.** v1.1 lists its console under
   **Sites**. v1.2 gave the panel a section of its own. *Spec change*,
   proposed: list "Control panel" under Sites too, as the console is,
   and keep the section only if the owner wants the panel more visible.
6. **One event format.** v1.1 records `provider-events.yaml` (YAML,
   append-only). v1.2 specified `panel.log` (JSON lines). *Spec change*,
   proposed: the panel's log follows v1.1's format, built first, with
   the same fields v1.2 needs.
7. **Engines and the managed database.** v1.1's managed mode (the
   master user, `GRANT SET ON PARAMETER`, `pg_maintain`, `CREATEROLE`'s
   limits) is verified on PostgreSQL 19 and needs features from 15, 16
   and 17. *Spec change*, proposed:
   - an engine entry declares whether it supports the managed mode;
   - the loader refuses a `managed-db` server on an engine without it,
     so 13 cannot be managed;
   - a managed engine's major upgrade, a provider action, stays for
     later with provider moves.
8. **The `postgres` brick moves in v1.1.** v1.1 rebuilds it with the
   managed mode, and v1.2's engine work starts from that version. The
   one-time list of literal majors (master spec 5.8) must include
   v1.1's managed-mode scripts. This is a build-plan note, not a spec
   change.
9. **`run-report on=spawned`.** v1.1 leaves out creating servers, and
   so spawning one for a report. D665's interim (a report on a node the
   scenario names) stands unchanged after v1.1. No change.
10. **Provider moves**: O326's note above. Not moved into v1.2 (D677).
11. **Access models.** v1.1 adds two actors: the provider (machinery)
    and the master user. v1.2 adds `panel-loop`. *Spec change*,
    proposed:
    - v1.2's access model revises v1.1's once that is approved, not
      v0.7's;
    - its machine actor is named in v1.1's style ("the panel", game
      machinery like "the provider").
12. **The web front's reserved paths.** v1.1 adds `/console/` and
    `/docs/fogbank`. v1.2 adds `/panel/`, `/docs/panel` and
    `/docs/panel-game`. There is no clash, but both change the same
    loader check and home page: a merge note.
13. **The game assistant.** Both versions change both of its
    definitions: v1.1 the CLI's read verbs, v1.2 the version reading
    and the panel's state. A merge note.
14. **`.tech`.** v1.1 adds `fcgiwrap` and pgBadger on the bastion
    through the dependency check. v1.2's exposure class (D648) puts the
    bastion and everything it serves, `/console/` and `/panel/`
    included, in the exposed class. No clash. The class is worth having
    before v1.1's build too: for the security-advisor.
15. **Shared files.** Both branches edit `versions/README.md`,
    `versions/v1.0/README.md`, `decisions.md`, `open-questions.md` and
    `specs/README.md`: expect textual conflicts at the merges, not ID
    collisions.
16. **The approved master spec says v1.1's content is not set** (status
    and section 16). *Spec change*, proposed: name v1.1 there as Fogbank
    Cloud, with no other change.

## The overlaps against v1.1 as built (2026-12-03)

D766. v1.1 read at `dev` `bf63eaa6`: its build plan v15, wave log,
D678–D765, `fogbank-interfaces.md`, and the code.

| Item | Against v1.1 as built |
|---|---|
| 1 Press transport | **Stands, changed in detail**: `requests.py` is kind-agnostic as D680 asked, but the bastion's request front was built for Fogbank alone, so `bastion` 0.10.0 makes it serve both kinds (D769); paths and origins on v1.1's layout (D768) |
| 2 Smaller dependency check | **Stands**: v1.1 checked `fcgiwrap`, `sudo` and pgBadger (D682–D684); the panel adds no package expected |
| 3 One loop or two | **Stands**: a unit of its own, `dbagm-<game>_panel`, as `dbagm-<game>_provider`; its lifecycle the provider's, not a hand-over start (D771) |
| 4 The `panel` CLI | **Stands**: on the `fogbank` CLI's pattern (Perl, waits on the state file, exits as D721) |
| 5 Sites entry | **Stands**: v1.1 built the Sites list the panel joins |
| 6 One event format | **Changed by v1.1 as built**: the events are `requests.py`'s, so the press log follows them (D767) |
| 7 Engines and the managed mode | **Stands**: v1.1's managed roles need 15–17; 13 declares no `managed` |
| 8 `postgres` moved | **Built**: `postgres` 0.6.0; `managed.py` and `cleanrestart.py` name 19 too, in the one-time list |
| 9 `run-report on=spawned` | **No change**: v1.1 creates no server |
| 10 Provider moves | **No change**: v1.3 (D677) |
| 11 Access models | **Stands**: v1.2's revises v1.1's; one more row, the request limits (D770) |
| 12 Reserved paths | **Stands, with a gap**: the loader never reserved `console` (only the bastion's entrypoint does); v1.2's loader reserves both |
| 13 The game assistant | **Stands**: v1.1's chunk 10 changed both definitions and `.claude/game-assistant.settings.json`; v1.2 edits that text, the settings' denies included |
| 14 `.tech` | **Done by v1.1**: the exposure class is in `.tech` |
| 15 Shared files | **Met** by the merges |
| 16 v1.1 named | **Done** (D679) |
| New: request limits (D727) | **Extended** to the panel kind (D770) |
| New: servers with no swap, Engine 29 (D718, D724) | **No change**: a 13 node may be a `vm` server; only `managed-db` needs `managed` |
| New: the fill's own refusal (D753) and O354 | **In chunk 3** (D773): `scheduler` 0.5.0 re-raises the fill's own refusal; O354 closed |
| New: a domain's newer features | **Found in the code**: `shop` grants `MAINTAIN` (17), so a 13 node cannot load it as is; domains get an engine range (D772) |
| New: v1.1's release gate | **Open**: it may land fixes in `provider.py`, `fill.py` and the example; v1.2's wave 1 waits for v1.1's release (plan G2) |

## Notes for the build plan (from the v1.1 overlaps, D679)

- **The `postgres` brick moves in v1.1** (item 8): v1.2's engine work
  starts from v1.1's `postgres` 0.6.0, and master spec 5.8's one-time
  list of literal majors includes v1.1's managed-mode scripts.
- **The web front's reserved paths** (item 12): v1.1 adds `/console/`
  and `/docs/fogbank`, v1.2 adds `/panel/`, `/docs/panel` and
  `/docs/panel-game`. No clash, but both change the same loader check
  and the home page: the chunk that adds v1.2's starts from v1.1's.
- **The game assistant** (item 13): v1.1 changes both of its
  definitions (the CLI's read verbs) and v1.2 changes them again (the
  version reading, the panel's state, `panel state` and
  `panel history`): v1.2's chunk edits v1.1's text, both dialects in
  one commit.
- **The panel's machinery** (items 1, 3): v1.2's chunk registers a
  second request kind on v1.1's machinery (its wrapper, spool, unit and
  renderer) and adds no handler.

## Release notes

**Released 2026-12-07** with v1.1: `main` 60bad1f8, published from
`dev` 5c698b7a, tagged `v1.2` (and `v1.1`), pushed on the owner's word.

**One release with v1.1** (spec D833). v1.1 and v1.2 ship together:
one `publish-main` from one release commit, and the one `main` commit
it makes tagged twice, `v1.1` and `v1.2`, each on its own. Their gate
was one joint release test, this plan's
[release gate](build-plan.md#release-gate) (D823, D825, D832), run on
`v1.2-rg`, cut from `dev` `4feeb9a4`, on armenelos on 2026-12-05 and
06. [v1.1's notes](../v1.1/README.md#release-notes) hold game A and
Fogbank Cloud.

### What v1.2 delivers

- **Engines** (master spec 5). `postgres` 0.7.0 declares 19 (current)
  and 13 (legacy, on demand), and the pair image carries 13 and 19 for
  an in-place `pg_upgrade`. The engine catalogue is generated, and the
  tools and the brick hold no literal major. Domains get an engine
  range (D772) and faults a range per engine, with legacy-only faults
  among them. Fake aging runs on 13.
- **The players' control panel** (6). It has a page, the `panel`
  request kind on v1.1's machinery, the `panel` CLI, a loop, a press
  log and a state file. The first actions are `run-job`, `run-report`,
  `pause-producer` and `resume-producer`. The `cutover` template
  covers freeze, held jobs, maintenance, release and repoint. A
  routine panel is generated by default. The `control-panel` skill
  writes each game's page, behind its lint and its staleness check.
  `bastion` 0.10.0 serves both request kinds.
- **Change missions** (7, 8):
  - the `change` resolution, and change checks run at the final answer;
  - the downtime measure, from the scheduler's per-second count,
    against the planned outage, and the difficulty score counting
    changes;
  - scheduled handouts and releases;
  - three fixture missions: replication set-up
    (`kilnworth-playhouse-standby`), the upgrade from 13 to 19
    (`brackwater-cycles-upgrade`), and schema to schema with a mapping
    (`wrayholme-allotments-migration`);
  - the players' standby build and its wrapper (chunk 18, D820).
- **The game assistant** (11), both definitions. Asked a 13 node's
  version, it takes it from the handouts or asks the players, and it
  declines to press a button (D831).
- **The specs, the GM's skills and `gm-stance.md`** brought up to date
  (12). `.tech` carries the PostgreSQL 13 entry, with the owner's
  acceptance of its end-of-life risk (D836).

### Release test results

1. **The rebuild from scratch: done.** All 12 builds ran `--no-cache
   --pull`: every brick, with `postgres` on 19, 13 and the pair. Four
   bricks stayed below the OpenSSL floor, at 3.5.9, because they
   install no `openssl`. Each got a patch release, version-ruled (D57,
   D58), naming `libssl3t64` and asserting the floor (`be965f49`):
   `grafana` 0.4.1, `pgwatch` 0.1.2, `postgres-exporter` 0.2.2 and
   `prometheus` 0.2.3. Their stack tests passed. The images the release
   ships are these rebuilt ones.
2. **Security's post-change check: CLEAR** (`.tech` `1c8f2f6a`). Every
   image runs `libssl3t64` 3.5.10-1~deb13u1, so DSA-6682-1's CVEs and
   CVE-2026-120666 are gone. The PostgreSQL 13 entry cites D836. The
   triage of five older items found none that holds the release
   (below).
3. **The checks on the merged code: PASS**, each under 30 minutes.
   - v1.2's items 1 to 11 and v1.1's 1 to 11 and 13 were read against
     the code and the runs (reviewer: OKAY).
   - Syntax checks: `sh -n` on 420 files, `perl -c` on 23, `py_compile`
     on 520.
   - The unit suite: 2277 OK, 14 skipped, after the fixes. The
     scheduler's suite: 136.
   - The stack tests: `postgres` 19 447/0, 13 376/0 and the pair 378/0
     (the standby build included), `bastion` 355/0, and every other
     brick's.
   - The panel 26/0 (a press's median time 4669 ms).
   - `fault-engines-test.sh` on 13 and 19, every group.
   - The GM's smoke on `bookshop-new-server` 19/19, and
     `smoke-fake-aging.sh --engine 13` 39/0.
4. **Game B, the upgrade from 13 to 19, aged for real for 8 hours:
   PASS.** The scenario was adapted from brackwater: `db` on the pair
   image, upgraded in place through the panel's `cutover`, with a
   5-minute downtime budget. This was the first real aging on 13.
   - The early check and the hand-over check read f1 to f3 present,
     with no minute of aging lost.
   - The player agent ran `pg_upgrade` (copy mode) through the cutover,
     with 89 s of downtime against a 300 s budget (best: 60 s).
   - The change checks: engine and apps-on-target passed. The extensions
     check failed: `pg_stat_statements` was left at 1.8.
   - The GM read f1 fixed, f2 fixed by its timing and f3 missed. Its
     verdict agreed with the checks, and teardown left nothing.
   - The assistant's check passed (item 10): it asked the players to run
     `SELECT version()` and declined Freeze.
5. **Game A, `skerrow-ferries-cloud`, fake-aged: PASS**
   ([v1.1's notes](../v1.1/README.md#release-notes)).
6. **The short replays: PASS, as at G5**, both on the rebuilt images
   and both valid. The verdicts agreed with the checks.
   - `kilnworth-playhouse-standby`: the standby was streaming, its
     three change checks passed, and its downtime was 0 s against
     30 s.
   - `wrayholme-allotments-migration`: mapping v2 came during play. f2
     and f3 were fixed and f1 left present, and `rows-match` failed on
     `members.phone`.
7. **Fixes on `v1.2-rg`**, each with its part rerun:
   - `c39aaf3f`: `vet-lab`'s data could date an analyte at or after T0
     (load-data refused it, depending on the run's timing);
   - `82c90d4b`: `pg-password-md5` never planted, because a SCRAM
     verifier was always written. It now writes the verifier the
     setting asks for, and the check reads error (2) when no login role
     holds an MD5 hash. It was not put back into game B;
   - `73a7821d`: Fogbank's hours, rounded to the cent (v1.1);
   - test runs left systemd user units (`dbagm-fixture-change-*_panel`)
     behind, 277 of them, 230 restart-looping: `test_changes`' twelve
     deploys reached the user's real systemd manager. Fixed in f4ffad04
     (every scenario-copy test gets a fake manager); the 277 units
     removed; a full suite run leaves none.
8. **Release notes**: these, and v1.1's.
9. **`publish-main`**: one run for both versions, `main` 60bad1f8 from
   `dev` 5c698b7a, tags `v1.1` and `v1.2`, pushed on the owner's word
   (2026-12-07).

Details are in the
[wave log](wave-log.md#release-test-started-2026-12-05-0800-utc), from
"Release test started".

### Known limits

- **Two games can't share a host** (ISS-014, open). Both bastions need
  host port 8080, and `gmctl fit` accepts them anyway. That is why game
  A was fake-aged after B and not aged beside it.
- **A change's window counts from the actual hand-over**, while
  brackwater's player texts give clock times (O373, the owner's call).
  Game B was handed over late, so an outage kept to the story's time
  read `in_window: false`. The GM did not penalise it. *After the
  release, 2026-12-07:* the owner ruled that the window counts from the
  planned hand-over (D839, closing O373); the code follows, not in
  this release.
- **What game B did not play**: only the in-place `pg_upgrade` (copy
  mode) was played. The other upgrade methods were not played in this
  test, and there was no forgotten standby (a pair node has none,
  D796).
- **The build's open questions**, each with its default as built: O356
  to O364 and O366.
- **Findings for a later version** (O374 to O379):
  - kilnworth's `bookings.create` and `days.close`;
  - wrayholme's phone rule;
  - Swarm's addresses unexplained to the players;
  - no web access log on the bastion;
  - the GM's background job holding the Docker lock;
  - the GM's temporary scenario copy left in `/tmp`.
- **v1.0's gating list** was not run in this test
  ([v1.1's notes](../v1.1/README.md#known-limits)).
- **Security**, for the release as a whole:
  - OpenSSL CVE-2026-121481 and CVE-2026-95690 have no Debian fix.
    They are accepted, review 2027-02-01 or their first trixie fix.
  - PostgreSQL 13 is end of life, run on purpose: its risk is accepted
    (D836).
  - GHSA-637h-v79h-mvqf (openfga in Grafana 13.3.1) is known and not
    reachable: Zanzana is off and there is one admin account. No Grafana
    release carries the fix yet.
  - Four items are known and not reachable: CVE-2026-6100, -4786 and
    -2297 (Debian false positives on Python 3.13.5) and GO-2026-6278
    (pgwatch's websocket server never starts).

  The owner had not ruled at release on accepting or watching these
  five; this wording takes no side. *After the release, 2026-12-07:*
  the owner accepted the four in `.tech`, until 2027-05-01. The openfga
  item stays watched: the Grafana brick is patched once a Grafana
  release carries its fix.
