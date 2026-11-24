# Decisions

Append-only. Look an entry up by its ID; don't read the log whole. Each
entry links to the document that now states the ruling.

Archived, verbatim, with where each one now lives in its milestone's
README:

- D1–D54 (v0.1):
  [archive/v0.1/decisions-D1-D54.md](archive/v0.1/decisions-D1-D54.md),
  mapped in [archive/v0.1/README.md](archive/v0.1/README.md#where-it-now-lives).
- D55–D106 (v0.2):
  [archive/v0.2/decisions-D55-D106.md](archive/v0.2/decisions-D55-D106.md),
  mapped in [archive/v0.2/README.md](archive/v0.2/README.md#where-it-now-lives).
- D108–D112 and D114–D189 (v0.3):
  [archive/v0.3/decisions-D108-D112.md](archive/v0.3/decisions-D108-D112.md)
  and [archive/v0.3/decisions-D114-D189.md](archive/v0.3/decisions-D114-D189.md),
  mapped in [archive/v0.3/README.md](archive/v0.3/README.md#where-it-now-lives).
- D190–D191, D193–D195, D197–D200, D202–D231, D239–D247, D252–D258,
  D281–D284, D305 and D310–D313 (v0.4), one file per range in
  [archive/v0.4/](archive/v0.4/README.md#archived-files), mapped in
  [archive/v0.4/README.md](archive/v0.4/README.md#where-it-now-lives).
- D107, D113, D192, D196, D201, D233–D238, D248–D251, D260–D280,
  D285–D304, D306–D309 and D314–D476 (v0.5), one file per range in
  [archive/v0.5/](archive/v0.5/README.md#archived-files), mapped in
  [archive/v0.5/README.md](archive/v0.5/README.md#where-it-now-lives).
- D480–D544, D548, D578–D600 and D602 (v0.6), one file per range in
  [archive/v0.6/](archive/v0.6/README.md#archived-files), mapped in
  [archive/v0.6/README.md](archive/v0.6/README.md#where-it-now-lives).
- D545–D547, D549–D577 and D603–D615 (v0.7), one file per range in
  [archive/v0.7/](archive/v0.7/README.md#archived-files), mapped in
  [archive/v0.7/README.md](archive/v0.7/README.md#where-it-now-lives).

Archived IDs keep their meaning and are cited as they are. Never issued:
D232 and D259 (v0.4); D337, D341, D359, D371, D392, D429, D430 and D470
(reserved during v0.5 and never used); D477–D479 (set aside for v0.5's
close, unused at its archive); D526 (reserved during v0.6's wave 2,
never used), D531 and D579 (reserved during v0.6's build, never used).
The live entries below: D601, v0.6's last, kept live until what it
rules is done: O298 (O299 done, D613; ISS-009 resolved, D618); D616
and D617, v0.7's release, written after v0.7's archive (whose files
stay verbatim); D618 to D620, ISS-009's fix before the junior week;
D621 to D624, the junior week as a v1.0 gating candidate and the
owner's first answers on it;
all archived with the next milestone.
Take the next number from `doc-ids`; no ID is reused.

- **D601 (2026-11-20, the owner, G11: wave 4's items, all as
  proposed):** D595's two readings and f8's `counter_per_call` (4 a
  call) confirmed; O298 ruled (pgaudit in `lab` and `portal`, a later
  build), O299 ruled (the owner amends his grid, the copy refreshed);
  ISS-009 fixed in v0.7. Now in: [open-questions.md](open-questions.md) O298, O299;
  [ISS-009](../issues/ISS-009_20261120_scenario_document_template_gaps.md); [release notes](versions/v0.6/README.md#release-notes).
- **D616 (2026-11-22, the owner, "Publish and push"): v0.7 released.**
  The first `publish-main` run, from `dev` `1463c44`, made `main`
  `530ca24`, the first game-mode `main`, and it was pushed (a
  fast-forward carrying v0.6's unpushed commits, D575): the release
  gate's item 5 done, master spec 11 item 6 met. Now in:
  [v0.7 page](versions/v0.7/README.md#release-gate-results) item 5;
  [wave log](versions/v0.7/wave-log.md#first-publish--2026-11-22).
- **D617 (2026-11-22, the owner): ISS-009 targets v0.8,** no v0.7 chunk
  having built it; amends D601's placement, which stays live until O298
  and ISS-009 are done. Now in:
  [ISS-009](../issues/ISS-009_20261120_scenario_document_template_gaps.md) "Target".
- **D618 (2026-11-22, the owner): "fix ISS-009 before the junior
  week",** overriding D617's v0.8 target. A read-only sweep found 20
  gaps; the top 10 and two one-liners were fixed (merge `8996615`), the
  rest is ISS-010, target v0.8. D601 now stays live for O298 alone. Now in:
  [ISS-009](../issues/ISS-009_20261120_scenario_document_template_gaps.md) "Target", "Status";
  [ISS-010](../issues/ISS-010_20261122_scenario_document_template_remaining_gaps.md).
- **D619 (2026-11-22, the driver, under the owner's delegation, "I'll
  bow to your recommendations"): the scenario document's fifth read
  exception,** a scheduler node's seed `jobs.yaml`, its `schedule.yaml`'s
  shapes and keys, a non-database node's crontab; their jobs listed
  under the node. The fourth (fault definitions) also gives the aging
  minimum and `option_absent`. Now in:
  [scenario-document](../.claude/skills/scenario-document/SKILL.md) "Generating it" step 2;
  [formats.md](formats.md#what-a-scenario-must-contain) "The scenario document".
- **D620 (2026-11-22, the driver): a scenario's weekday dependence is
  derived** from the schedulers' `schedule.yaml` `days:`, no new format
  key: section 1's "Weekdays" row, which game-master-setup's "Real
  aging" points to. Now in:
  [template](../.claude/skills/scenario-document/template.md) section 1;
  [game-master-setup](../.claude/skills/game-master-setup/SKILL.md#setup) "Real aging";
  [formats.md](formats.md#what-a-scenario-must-contain).
- **D621 (2026-11-22, the owner): "this week junior sessions will
  probably be used to gate the v1.0".** The junior week (2026-11-23 to
  27) is a candidate v1.0 gating run for the items it can reach,
  observed unprimed, judged after; the rest stays for a separate
  session. "Probably": the gate itself is still set when v1.0's gate is
  planned. Now in: [gating-junior-week.md](versions/v1.0/gating-junior-week.md);
  [open-questions.md](open-questions.md#v10-gating-the-junior-week) O306–O312.
- **D622 (2026-11-22, the owner, "Nothing to age, fine"): Monday is
  static,** closing O309; the first real aging is Tuesday's, started
  Monday evening. Now in:
  [gating-junior-week.md](versions/v1.0/gating-junior-week.md#2-the-week-at-a-glance) 2.
- **D623 (2026-11-22, the owner, "Yes, no root read"): the passive
  sampler runs, with no `pg_wal` read and no sudoers change,** closing
  O308; built by the driver, first sample 14:57. `pg_wal` per database
  is unmeasured this week. Now in:
  [gating-junior-week.md](versions/v1.0/gating-junior-week.md#5-the-passive-sampler) 5.
- **D624 (2026-11-22, the owner, "I'll make them"): the owner makes the
  deliberate requests of 4.2,** as initiator or from an extra player
  seat, at most two a day, none in the last 30 minutes, no tell
  reported on purpose; no player briefed. Closes O307. Now in:
  [gating-junior-week.md](versions/v1.0/gating-junior-week.md#42-the-deliberate-requests-by-day) 4.2.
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
- **D677 (2026-11-24, the owner, "we will keep it as approved, moving
  provier will discussed at v1.3"): v1.2's scope stays as approved;
  provider moves are to be discussed at v1.3,** O326's condition being
  met by v1.1 (Fogbank Cloud). Places D671's "out". Now in:
  [versions/v1.2/README.md](versions/v1.2/README.md) (O326);
  [versions/README.md](versions/README.md) (roadmap).
