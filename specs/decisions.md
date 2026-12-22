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
owner's first answers on it; D674 to D676, v1.0's release, the
bastion's open access and the game assistant's revision; all archived
with the next milestone, v1.0's, after the junior week. D625 to D643
and D678, Fogbank Cloud: placed in v1.0, then made v1.1, its own
version (D643), its rulings and its approval; D644 to D673 and D677,
v1.2's rulings and approval, and D766 to D772, its re-reading against
v1.1 as built; each kept live until its version's archive. D837 was
reserved at the joint release test's step 6 and never used. D838,
v1.0's gating list dropped, goes with v1.0's archive; D839, a change's
window, with v1.2's. D734 and D735, the roadmap's v1.4 and v1.5; D736
to D739, D756 to D758 and D885 to D888 (D752 to D755 on branch
`v1.4-spec` until 2026-12-09, renumbered at the merge of `dev`), v1.4's
rulings and consolidation, D889 to D892, its revision for v1.3 as
built and its review, and D900 onward, its approval and build plan,
kept live until v1.4's archive. D893 to D899 were left on branch
`v1.4-spec` to v1.3's release gate (branch `v1.3-rg`).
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
- **D625 (2026-11-24, the owner, "ok yes we should build this. and
  prepare a simple example scenario"; "this will be bundled into v1.0
  once this week is done"): Fogbank Cloud is built in v1.0, after the
  junior week,** as the research's first cut proposed it: our own
  provider in `gmctl`, no AWS emulator. This overrides D205's "after
  v1.0". The owner first answered "v1.1" and corrected it with the
  sentence quoted. Closes O130; its open parts are O314–O325. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#1-concept-and-objective) 1, 6.1 (the drafts
  moved to `versions/v1.1/`). **Amended by D643**: Fogbank is v1.1, its
  own version, after v1.0.
- **D626 (2026-11-24, the owner): the cut includes the managed
  database,** as research P5 built it: the master user without
  superuser, the parameter set, pending reboot. Chosen over keeping it
  for later. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#7-the-managed-database) 7;
  [v1.1 access model](versions/v1.1/access-model.md).
- **D627 (2026-11-24, the owner, "something funsy but that clearly
  indicates it's a cloud provider, otherwise you're free to choose"):
  the provider is Fogbank Cloud,** spec-writer's pick under that
  leave. The console is the Fogbank console, and the CLI `fogbank`.
  Runners-up Cloud Cuckoo and Soggy Compute; Mizzle and Overcast
  collide with real cloud products. No trademark registry was searched.
  Now in: [v1.1 master spec](versions/v1.1/master-spec.md#4-glossary-additions) 4.
- **D628 (2026-11-24, the owner): real figures, on AWS's principles,
  not a copy of AWS** ("having true figures might be better than a
  scaled down version. but it should follow the same principles as what
  aws provides"). Families and doubling sizes on CPU and memory, and
  storage separate and billed. v1.0 enforces only what swarm enforces;
  other dimensions enter with the faults that need them. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#63-types) 6.3, 6.4.
- **D629 (2026-11-24, the owner, "yes we do need pricing and a nice
  budget page. Keeping unused, or ill sized nodes is going to be
  detrimental"): pricing, and a budget page in the console.** Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#9-pricing-and-the-budget-page) 9.
- **D631 (2026-11-24, the owner, "ok for all"): the types' names and
  wording as proposed.** Families `std` and `mem`, sizes `s` to
  `2xl`, written `std.m`, "Standard, size M" in the console. Closes
  O314. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#63-types) 6.3.
- **D632 (2026-11-24, the owner, "ok for all"): the price list and the
  scoring of cost findings as proposed,** `price_scale` and the ±25%
  saving tolerance included. Closes O315. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#91-prices) 9.1,
  [9.5](versions/v1.1/master-spec.md#95-how-evaluation-judges-capacity-and-cost-findings).
- **D633 (2026-11-24, the owner, "ok for all"): the billing period is
  the game month holding the hand-over, and the bill is computed, never
  sampled.** Closes O316. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#92-accrual) 9.2.
- **D634 (2026-11-24, the owner, "ok for all"): no automatic advice on
  the budget page.** Closes O317. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#94-the-budget-page) 9.4.
- **D635 (2026-11-24, the owner, "ok for all"): in a fake-aged game the
  use figures read "use since the tail's start".** Closes O318. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging) 6.9.
- **D636 (2026-11-24, the owner, "ok for all"): the console's forms
  and the CLI both, the CLI built first, one request spool.** Closes
  O319. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#83-forms) 8.3–8.5.
- **D637 (2026-11-24, the owner, "ok for all"): opt-in per scenario;
  never the bastion nor a third party's node; report-only servers
  read-only; hosts as zones.** Closes O320. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#66-which-nodes-are-servers-and-who-may-act) 6.5, 6.6.
- **D638 (2026-11-24, the owner, "ok for all"): resizes apply now, no
  maintenance window; player-caused downtime noted, not penalised.**
  Closes O321. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#68-what-a-resize-does)
  6.8, 9.5.
- **D639 (2026-11-24, the owner, "ok for all"): the managed database's
  details as proposed:** the master user `admin`, the allowlist, the
  modifiable lists, the extension action (`pg_cron` after its test),
  log download, no customer `pg_hba`. Closes O322. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#73-the-roles) 7.3–7.7.
- **D640 (2026-11-24, the owner, "ok for all"): use figures from the
  provider's cgroup sampling only, for the console and the budget
  page.** Closes O323. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#610-usage-sampling) 6.10.
- **D641 (2026-11-24, the owner, "ok for all"): out of the first cut:**
  burst, a storage cap and I/O classes, maintenance windows, systemd
  timers, creating to snapshotting servers, networking. Closes O324.
  Now in: [v1.1 master spec](versions/v1.1/master-spec.md#out-of-scope) 2.
- **D642 (2026-11-24, the owner, "ok for all"): the assistant runs the
  CLI's read verbs, never a write verb; a Fogbank node is a "server".**
  Closes O325. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#86-the-game-assistant)
  8.6, [4](versions/v1.1/master-spec.md#4-glossary-additions).
- **D643 (2026-11-24, the owner, "v1.1, its own version"): Fogbank
  Cloud is v1.1, its own version, after v1.0; v1.0 ships without it.**
  This amends D625's placement: D625's sentence "this will be bundled
  into v1.0 once this week is done" stays its record. Asked to confirm,
  the owner chose its own version, with its own master spec and build
  plan ("Prepare a proper v1.1 spec content with this, prepare the
  plan"). Building starts once v1.0 is released. Now in:
  [v1.1 page](versions/v1.1/README.md);
  [roadmap](versions/README.md#in-v11-fogbank-cloud-the-fictional-cloud-provider-d205-d625-d643).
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
- **D674 (2026-11-24, the owner, "ok we will tag v1.0 and we will
  begin working on v1.1"): v1.0 released on the owner's word,** tag
  `v1.0` on `main` `2a310a4`, published from `dev` `1dae627`: v0.1 to
  v0.7, plus D675 and D676. It had no master spec, build plan or gate of
  its own: its unrun gating checks and the junior week's unjudged rows
  are carried to v1.1's release gate, not waived; the week runs to
  Friday, judged after it against that gate; v1.0's archive follows the
  week. Now in: [v1.0 page](versions/v1.0/README.md#release-notes);
  [roadmap](versions/README.md#v10-gating).
- **D675 (2026-11-23, the owner, after the junior week's first game:
  "no passwords should be required to access it, be it through ssh or
  web", "ONLY about the bastion access"): the bastion's open access,**
  `bastion` 0.8.0 (`d467c23`): SSH by OpenSSH's `none` method (an empty
  password, `PermitEmptyPasswords yes`, `UsePAM no`), the web front with
  no login, `player_password` gone; the home opens on
  `<section id="access">`, every credential the players' tools need;
  `AUDIT_WRITE` for terminal sessions. Now in:
  [planes-and-access.md](planes-and-access.md#credentials-and-the-way-in-d31);
  [v1.0 page](versions/v1.0/README.md#access-at-the-release); O329.
- **D676 (2026-11-23, the owner: the assistant "too forthcoming with
  its analysis results, have it tone down a bit"): the game assistant
  reads the bastion directly and coaches with less of its own
  analysis** (`cfb9a70`, both dialects): one read-only `ssh` command at
  a time as `player`, the shared socket optional, never the web front;
  it asks first, teaches how to read an output, adds at most one
  unasked pointer, and leaves what the player hasn't raised to them.
  Now in: [planes-and-access.md](planes-and-access.md#the-game-assistant-from-v07);
  [v1.0 page](versions/v1.0/README.md#access-at-the-release).
- **D677 (2026-11-24, the owner, "we will keep it as approved, moving
  provier will discussed at v1.3"): v1.2's scope stays as approved;
  provider moves are to be discussed at v1.3,** O326's condition being
  met by v1.1 (Fogbank Cloud). Places D671's "out". Now in:
  [versions/v1.2/README.md](versions/v1.2/README.md) (O326);
  [versions/README.md](versions/README.md) (roadmap).
- **D678 (2026-11-24, the owner, "Approved, merge and start"): v1.1's
  master spec, access model and build plan approved as written** (G1),
  at `v1.1-fogbank-spec` `a0f27b0`; the branch merged into `dev` (G2).
  G3 is cleared by v1.0's release on the owner's word (D674), not by a
  release gate; v1.0's carried gating list joins v1.1's release gate.
  Docker runs of the build go to the afternoons while the junior week's
  games and agings run on the host, never touching a live game. Now in:
  [v1.1 build plan](versions/v1.1/build-plan.md) (gates);
  [roadmap](versions/README.md).
- **D679 (2026-11-24, the driver under the owner's delegation: "ok,
  i'll [let] you resolve these conflicts as you can"; delegated, the
  owner may revisit): v1.2's sixteen overlaps with v1.1 settled as
  proposed;** the panel a second request kind on v1.1's machinery, with
  its own unit, `gm-panel-press`, a `panel` CLI, a Sites entry and its
  log in the provider's event form; engines declare the managed mode;
  v1.2's access model revises v1.1's, its actor `panel`. Now in:
  [versions/v1.2/README.md](versions/v1.2/README.md#v12-against-v11-overlaps-and-changes-proposed-to-v12);
  [v1.2 master spec](versions/v1.2/master-spec.md) (status note).
- **D680 (2026-11-24, the driver under the owner's delegation, "ok,
  i'll [let] you resolve these conflicts as you can"; delegated, the
  owner may revisit): v1.1 builds its request machinery generically,
  one kind built** (D679's item 1): a request carries a kind; each kind
  has its own spool and root wrapper; the claim protocol, the
  claim-and-state library (`requests.py`) and the renderer pattern are
  kind-agnostic, the provider the first kind. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#85-the-request-spool)
  8.5; [v1.1 build plan](versions/v1.1/build-plan.md) v2 (W2, chunks 5,
  7, 8).
- **D681 (2026-11-24, the driver under the owner's delegation, as
  D680; delegated, the owner may revisit): D648's exposure class
  applies from v1.1's dependency checks on** (D679's item 14): the
  bastion, what its front serves (`/console/` included) and the hosts
  keep full treatment. Writing it in `.tech` stays security-advisor's.
  Now in: [v1.1 build plan](versions/v1.1/build-plan.md) ("Read
  first", G4).
- **D682 (2026-11-24, the driver under the owner's delegation, "ok,
  i'll [let] you resolve these conflicts as you can"; delegated, the
  owner may revisit): pgBadger's Perl XS dependencies
  (`libjson-xs-perl`, `libtext-csv-xs-perl`), on `postgres` and on
  `bastion` from 0.9.0, accepted until a Debian 13 fix or 2027-02-01,
  whichever comes first:** JSON::XS is used to encode only, Text::CSV_XS
  reads PostgreSQL's own csvlogs as `player`, across no privilege
  boundary; trixie has no fix. The `.tech` note is security-advisor's,
  at the wave gates. Now in: [v1.1 master spec](versions/v1.1/master-spec.md)
  11; [build plan](versions/v1.1/build-plan.md) G4.
- **D683 (2026-11-24, as D682; delegated, the owner may revisit):
  `fcgiwrap` runs as `www-data`, never root;** the form handler submits
  through `gm-fogbank-request` by sudo, as the CLI does. Unix socket
  0660 `root:www-data` out of `player`'s reach, never TCP; a fixed
  `SCRIPT_FILENAME`; `spawn-fcgi` with it, no `systemd`. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#83-forms) 8.3, 8.5;
  [access model](versions/v1.1/access-model.md) 8; build plan chunk 8.
- **D684 (2026-11-24, as D682; delegated, the owner may revisit):
  `sudo` on the bastion despite `player`'s empty password (D675, PAM
  `nullok`):** the sudoers file holds only `NOPASSWD` lines for the
  wrappers, for `player` and `www-data`; `player` is never in the `sudo`
  group; the stack test asserts `sudo -n -l` as `player` lists only the
  wrapper. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#85-the-request-spool)
  8.5; [access model](versions/v1.1/access-model.md) 8; build plan
  chunk 8.
- **D685 (2026-11-24, the driver under the owner's delegation, "ok,
  i'll [let] you resolve these conflicts as you can"; delegated, the
  owner may revisit): v1.1's and v1.2's "behind the tools password"
  corrected to D675's open front:** the console and the panel are on
  the open front like every site; their write actions are the players'
  own, held to `write_policy` and the provider's checks; the master
  user's password is on the home's Access section. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#81-where-the-console-sits)
  7.2, 8.1; [v1.1 access model](versions/v1.1/access-model.md) 3, 5, 9;
  [planes-and-access.md](planes-and-access.md#fogbank-cloud-from-v11).
- **D686 (2026-11-24, the driver under the owner's delegation, as D685;
  delegated, the owner may revisit): O329 closed with its default:**
  anyone reaching the bastion's ports acts as a `player`, before the
  hand-over too, accepted on the trust line (D13); the ports are reached
  from the playground's network only, never published beyond it.
  Closes O329. Now in:
  [planes-and-access.md](planes-and-access.md#credentials-and-the-way-in-d31);
  [v1.0 page](versions/v1.0/README.md#access-at-the-release).
- **D687 (2026-11-24, the driver under the owner's delegation, "ok,
  i'll [let] you resolve these conflicts as you can"; delegated, the
  owner may revisit; found by chunk 2): the bill's formulas stand**
  (the calendar-month period, the price per 730-hour month); 1 014 € is
  the example's monthly bill, and its forecast at hand-over is 9.3's,
  1 000.11 € in November with the hand-over on the 24th at 14:00
  (spend 786.20 €). G5 checks that figure. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#12-the-example-scenario)
  12, 14 item 7; [build plan](versions/v1.1/build-plan.md) measurements;
  the example's `gm/notes.md`.
- **D688 (2026-11-24, spec-writer under the owner's delegation, "ok,
  i'll [let] you resolve these conflicts as you can"; delegated, the
  owner may revisit; found by chunk 3): `fogbank_admin_password` only
  in a game with a `managed-db` server,** through a brick secret's
  condition `only_with_provider_kind`, as `only_with_role`; the
  `postgres` and `bastion` bricks declare it. It stays handed over: it
  is `admin`'s, the players' master user (7.2, D685), not the
  provider's. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#72-the-managed-mode)
  7.2, 11; [build plan](versions/v1.1/build-plan.md) chunks 4, 6, W2.
- **D689 (2026-11-24, spec-writer, delegated as D688; chunk 3's
  measurement): `pg_cron` off the extension allowlist in v1.1,** with
  its preload and `cron.*` settings: `admin` can schedule into a
  database it doesn't own. No v1.1 scenario relies on it. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#75-extensions) 7.2,
  7.4, 7.5, 7.8, 14 item 5; build plan chunk 7.
- **D690 (2026-11-24, spec-writer, delegated as D688):
  `cron.enable_superuser_jobs` never modifiable,** with
  `cron.database_name` and `cron.use_background_workers`, should
  `pg_cron` return: superuser jobs are the provider's. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#74-the-parameter-set)
  7.4; build plan chunk 7 (`model.py`'s `NEVER_MODIFIABLE`).
- **D691 (2026-11-24, spec-writer, delegated as D688): how `admin` owns
  the application databases:** `load-data` on a `managed-db` server
  alters each of `data.databases` to `OWNER TO admin` and grants it the
  data files' roles `WITH ADMIN OPTION`, as their creator. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#72-the-managed-mode)
  7.2; access model 3; build plan chunk 7; the example's background.
- **D692 (2026-11-24, spec-writer, delegated as D688): a managed
  server's roles checked at `load-data`,** which stops, naming the
  node, when `admin` or `fogbank_admin` is missing; the loader and
  `fit` cannot see a volume. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#72-the-managed-mode)
  7.2; build plan chunk 7.
- **D693 (2026-11-24, spec-writer, delegated as D688): `admin` taking
  the GM's two reserved slots is a known limit of v1.1;** removing
  `pg_use_reserved_connections` would rebuild `postgres` 0.6.0 for a
  rare case. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#73-the-roles) 7.3.
- **D694 (2026-11-24, the driver under the owner's delegation, as
  D688; delegated, the owner may revisit): the fill on a `managed-db`
  server** writes its `ALTER SYSTEM` settings as GM-marked lines of the
  provider's include through `managed.py`'s writer, removed before the
  hand-over. Closes O330; clears G6. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging)
  6.9; [build plan](versions/v1.1/build-plan.md) chunk 7, G6.
- **D699 (2026-11-25, spec-writer, capture W2, delegated as D688): the
  bastion's initial state is the state file itself,** rendered to
  `local/<playground>/fogbank-state.json`, mounted as a config at
  `/opt/gm/fogbank/initial-state.json` and copied into `/run/fogbank/`
  at each bastion start; the price list is its `types` and `storage`,
  no other file. Now in:
  [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) 2, 4.1.
- **D700 (2026-11-25, spec-writer, capture W2, delegated as D688): the
  GM's requests go through a GM-side spool** in the local
  implementation, claimed by the running provider as the players' are
  (`origin: gm`), so one loop applies every change to a server;
  `gmctl provider params` is the GM-only verb `params`, built by chunk
  5 through the registry to chunk 7's handler. Rejected: `gmctl
  provider apply` changing services itself, a second applier racing
  the loop. Now in:
  [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) 6.1, 6.2,
  7; [build plan](versions/v1.1/build-plan.md) chunk 5.
- **D701 (2026-11-25, spec-writer, capture W2, delegated as D688): the
  action registry is two tables, `ACTIONS` (verbs) and `HOOKS`
  (moments),** of `module:function` names imported at first use;
  chunk 5 writes chunk 7's entries ahead, refused as "not available"
  until `managed.py` exists, so chunk 7 changes no `provider.py`. Now
  in: [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) 7;
  [build plan](versions/v1.1/build-plan.md) chunks 5, 7.
- **D702 (2026-11-25, spec-writer, capture W2, delegated as D688): a
  request is never applied twice.** One claimed but left without an
  outcome by a provider stop fails as "interrupted" at the next start;
  one unclaimed when the bastion restarts is lost (its spool is on the
  `run` volume, the root filesystem being read-only). A resubmission
  costs less than a second reboot or resize. Now in:
  [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) 6.2, 6.3.
- **D703 (2026-11-25, the owner, during wave 2: "from now on, one chunk
  at a time"): κ = 1 for the rest of v1.1,** replacing κ = 2; a wave's
  chunks run one after another in the waves table's order, membership,
  edges and captures unchanged. Now in:
  [build plan](versions/v1.1/build-plan.md) v5, waves and workflow
  deltas.
- **D704 (2026-11-26, spec-writer, wave 2's notes, delegated as D688):
  a game restart sets the usage file aside with the events file,** same
  stamp, so the new game's use starts from its `use_since`, as its bill
  does; chunk 5 built it so. Now in: [master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging)
  6.9; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) 5.2,
  5.3; [build plan](versions/v1.1/build-plan.md) chunk 9.
- **D705 (2026-11-26, spec-writer, wave 2's notes, delegated as D688):
  `gmctl provider` as chunk 5 built it, on D700:** `apply` and `params`
  refused, nothing submitted, while the loop is down (never queued);
  `stop` leaves the unit installed; no GM `reboot`, intended (planting
  needs none; tests use the library). 8.5's wording corrected. Now in:
  [master spec](versions/v1.1/master-spec.md#611-how-the-gm-sets-it-up-and-runs-it) 6.11, 8.5.
- **D706 (2026-11-26, spec-writer, wave 2's notes, delegated as D688):
  the provider's unit as chunk 5 built it:** `run` exits 0 off a
  deployed game or on another game's unit, and ends when the stage
  leaves the deployed ones (`failed` included); with no user systemd
  manager, deploy and restart refused, clean-restart done with a note.
  Now in: [master spec](versions/v1.1/master-spec.md#611-how-the-gm-sets-it-up-and-runs-it) 6.11.
- **D707 (2026-11-26, spec-writer, wave 2's notes, delegated as D688):
  events and messages as chunk 5 built them:** the final status event
  after the outcome; an origin a verb does not admit refused as `<verb>
  is not a verb of fogbank`, the wrapper's text too; the resize's two
  messages; origin `gm` only on the GM side. Now in: [fogbank interfaces](versions/v1.1/fogbank-interfaces.md)
  5.1, 6.3, 7; [build plan](versions/v1.1/build-plan.md) chunk 8.
- **D708 (2026-11-26, spec-writer, wave 2's notes, delegated as D688):
  the console as chunk 6 built it:** the Events page and `fogbank
  events` list status changes too (W2 already put them in the events;
  a cloud's event log shows them); `/console/index` answering 200 with
  the Servers page is acceptable. Now in:
  [master spec](versions/v1.1/master-spec.md#82-pages) 8.2.
- **D709 (2026-11-26, spec-writer, wave 2's notes, delegated as D688):
  the bastion's `brick.yaml` gets no `report_tools`.** `report:<tool>`
  evidence is checked against the fault's target brick, and a managed
  server's is `postgres`, which lists `pgbadger`; that players run it
  on the bastion is the evidence's `how`. The format is unchanged.
- **D710 (2026-11-26, spec-writer, wave 2's gate, delegated as D688):
  the rollback timeout stays 120 s, and a resize's downtime is about 9
  s:** a clean restart at the example's size took 12 s; three resizes
  were down 8.83 to 9.03 s, not research P2's 4 s. Now in: [master spec](versions/v1.1/master-spec.md#68-what-a-resize-does)
  6.8, 19; [build plan](versions/v1.1/build-plan.md) measurements.
- **D712 (2026-11-26, the driver under the owner's delegation, "i'll
  let you adjudicate on the rest"; form by spec-writer): the GM's
  requests look like the customer's own.** A player must not tell a
  planted change from the customer's history, by a label or its
  absence; the state file is player-readable, so it, not only the
  pages, holds a GM request as a console one (`params` of one setting
  as `set-param`). Closes O331. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#82-pages)
  6.11, 8.1, 8.2; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) 4.1, 5.1, 7; [build plan](versions/v1.1/build-plan.md) chunks 7, 8, 10.
- **D713 (2026-11-26, the driver under the owner's delegation for G4;
  form by spec-writer): no `systemd` on the bastion, by naming
  `systemd-standalone-sysusers` in its install.** G4's chunk 8 preflight
  found `systemd` already in 0.9.0 (openssh-server's `systemd |
  systemd-standalone-sysusers | systemd-sysusers`), so 8.3's assert would
  fail as built; option (b) keeps `systemd` and `libsystemd-shared` out and
  the assert as written. Fallback: if sshd or the stack test breaks under
  (b), chunk 8 stops, and (a), keeping `systemd` and rewording the assert,
  comes to spec-writer. With it: the build's floors and `visudo -c`, and the
  bastion's `brick.yaml` and `docs/gm.md` in chunk 8's Files. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#83-forms) 8.3;
  [build plan](versions/v1.1/build-plan.md) chunk 8.
- **D714 (2026-11-27, spec-writer under the owner's delegation, capture
  W3 item 1): a provider fault's sealed check gets figures, not the
  provider's files.** `gmctl check` reads the label and the current
  events and usage files on the GM side and hands the check the figures;
  the checks are POSIX shell, ill-suited to parse JSON lines, and the
  lines outgrow an environment variable. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#103-a-fault-planted-by-the-provider)
  10.3; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#10-a-provider-faults-sealed-check-capture-w3)
  10.1, 10.2; [build plan](versions/v1.1/build-plan.md) chunk 9.
- **D715 (2026-11-27, spec-writer under the owner's delegation, capture
  W3 item 2): the capacity check runs where the job runs, through
  `sealed_check.on`,** as a script's `on` (D459); its judged moment is
  raised to the type's change, and a completed run is "without an
  out-of-memory kill". This keeps 10.5's `postgres` servers, whose job
  runs on a scheduler node. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#103-a-fault-planted-by-the-provider)
  10.3; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#10-a-provider-faults-sealed-check-capture-w3)
  10.4, 10.6; [build plan](versions/v1.1/build-plan.md) chunks 9, 11.
- **D716 (2026-11-27, spec-writer under the owner's delegation, capture
  W3 item 3): types compare by CPU and memory, and the oversized check
  waits for one closed hour at the new type.** Peak CPU and memory under
  90% with no kill, else present; too soon before an hour closes. The
  target is the instance's `target` parameter, as the format has it.
  Now in: [v1.1 master spec](versions/v1.1/master-spec.md#105-the-five-new-faults)
  10.2, 10.5; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#10-a-provider-faults-sealed-check-capture-w3)
  10.3, 10.5.
- **D717 (2026-11-27, spec-writer under the owner's delegation, capture
  W3 item 4): the capacity signature needs no new history kind.** A
  `counter_per_call` on the node-health companion's
  `node_health_memory_oom_kills_total`, one per run of the job's key,
  already scraped wherever a Prometheus watches the server. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#105-the-five-new-faults) 10.5;
  [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#10-a-provider-faults-sealed-check-capture-w3) 10.7.
- **D718 (2026-11-27, spec-writer under the owner's delegation, wave 3's
  notes, chunk 9's finding): a server has no swap.** Docker gives a Swarm
  service as much swap as its memory, so a job died only near twice its
  type's memory, on a host with swap alone: the figures stopped being the
  cgroup's own, and a fault's fix depended on the host. Swap 0 on servers
  only, set after a zero-replica deploy (a stack file can't), built by
  inserted chunk 12. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#63-types)
  6.3, 6.8, 6.9, 12; [build plan](versions/v1.1/build-plan.md) chunks 11, 12.
  **Amended by D724**: the mechanism (`service update` cannot set it).
- **D719 (2026-11-27, spec-writer under the owner's delegation, wave 3's
  notes): a fake game refuses a `managed-db` server that archives or
  preloads `pg_cron`,** at the deployment's hold, with the fill's
  message, before any `ALTER SYSTEM` reaches it. No v1.1 scenario has
  one; the hold has no other means there. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging)
  6.9; [build plan](versions/v1.1/build-plan.md) chunk 12.
- **D720 (2026-11-27, spec-writer under the owner's delegation, wave 3's
  notes): 7.6 lists files only when the seed turns file logging on,** and
  the example's `bookings` seed carries the brick's logging block
  (`fixture-fogbank`'s has the collector off). Now in: [v1.1 master spec](versions/v1.1/master-spec.md#76-logs)
  7.6, 12; [build plan](versions/v1.1/build-plan.md) chunk 11.
- **D721 (2026-11-27, spec-writer under the owner's delegation, wave 3's
  notes): chunk 8's console and CLI choices confirmed as built:** a
  fifth form, download a log file (access model 5 already allows it);
  the forms in a "Requests" section before the events; resize offering
  the ladder but the current type; a 3 s refresh with no limit; exits
  0/1/2. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#83-forms) 8.3, 8.4.
- **D722 (2026-11-27, the driver's ruling at chunk 9's resume; form by
  spec-writer): `capacity-undersized-server` fixes its job at 02:00,**
  `tail_covers` being a literal `"HH:MM"` in a fault definition, as
  `scheduler-batch-at-peak` fixes 12:00. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#105-the-five-new-faults)
  10.5, 12, 19; [build plan](versions/v1.1/build-plan.md) chunk 11.
- **D723 (2026-11-27, spec-writer under the owner's delegation, wave 3's
  notes): the capacity fault's `runner` stays checked against
  `applies_to` only (W3 §10.6 as written); its check tests the runner
  first,** so a `postgres` runner fails the setup's early check, not the
  evaluation after the players' fix. No new loader rule for one fault.
  Now in: [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#104-the-capacity-check-capacity-undersized-server)
  10.4; [build plan](versions/v1.1/build-plan.md) chunk 12.
- **D724 (2026-11-27, spec-writer under the owner's delegation, chunk
  12's stop): a server's swap is set through the Engine API, gmctl's one
  direct call.** `docker service update` drops `--memory-swap`, so
  `start_servers` sends each server's spec back with `SwapBytes` 0 and
  its replicas over `docker system dial-stdio`, then reads it back; the
  CLI's resize, rollback and scale keep it. It needs Engine 29.0 (API
  1.52) on the manager and the servers' hosts, else the game is refused.
  Rejected: creating servers with `docker service create`, which would
  repeat the stack's networks, configs, secrets and namespace label as
  flags. Now in: [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#11-a-servers-swap)
  §11; [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging) 6.9;
  [build plan](versions/v1.1/build-plan.md) chunk 12.
- **D726 (2026-11-28, the owner; form by spec-writer): push both.**
  `dev` is pushed to the public remote as well as `main` (published from
  `dev` through `publish-main`), its answers public: "true game will be
  spawned by the end users, these here are test subjects". Reverses
  D575's last clause (`dev` off the public remote); pushes still run
  only on the owner's word. Now in: [v0.7 master spec](versions/v0.7/master-spec.md#16-deferred-items-open-questions-and-points-left-to-the-build)
  16.
- **D727 (2026-11-28, the owner, "optional, the GM's choice by the
  game's security risk"; form by spec-writer under the owner's
  delegation): the request limits are one game option,** set at `fit`,
  `off` by default: the wrapper's pending limit (16), the provider's
  per-server limit (3), nginx's rate limit and the form's origin check,
  as security-advisor proposed at wave 3's gate. A game choice, not a
  scenario key: the risk is the host's, not the story's. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#87-request-limits-a-game-option)
  8.7, 14 item 13; [access model](versions/v1.1/access-model.md#7-denial-behaviour)
  7; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#13-the-request-limits-option) §13.
- **D728 (2026-12-02, spec-writer under the owner's delegation): chunk
  13 inserted into wave 4, first,** building D727 (13a the GM side, 13b
  the bastion); wave 4 runs 13, 10, 11. 13 shares no file with 10 or 11
  and depends on neither; 10 names the flag from interfaces §13, so no
  chain of three forms. Now in: [build plan](versions/v1.1/build-plan.md#chunk-13--the-request-limits-a-game-option)
  chunk 13, waves.
- **D729 (2026-12-02, spec-writer under the owner's delegation): capture
  W4, the scenario document's Fogbank Cloud section,** in section 3
  after the nodes; the bill priced by `fogbank.py`, never by hand; after
  the expected changes, a capacity instance priced at its first
  expected type (the example's 393 €). Now in: [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#12-the-scenario-documents-fogbank-cloud-section-capture-w4)
  §12; [build plan](versions/v1.1/build-plan.md) chunks 10, 11.
- **D730 (2026-12-02, spec-writer under the owner's delegation, chunk
  11's differences): the example as built stands.** The settlement
  script holds the season's payments to check the night's captures for
  duplicates (a night's are far below 256 MiB); killed at `std.s`,
  completes at `std.m`, so D718 holds. `bookings` about 0.27 GB; `f1`
  gains `runner`, `key`, `aging_minimum: 5h`; `f4` has no `target`, not
  a parameter of its fault. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#12-the-example-scenario)
  12; [build plan](versions/v1.1/build-plan.md) chunk 11.
- **D731 (2026-12-02, spec-writer under the owner's delegation, chunk
  11's differences): `bookings`' `shared_buffers` is `{memory}/8`,** as
  `{memory}/4` computes 512MB at `mem.l`, past the brick's 256MB
  envelope, which the loader refuses; 10.1's example brought inside it.
  A resize's recomputed formula is held to shared memory only, not the
  envelope, as built; whether that should change is O335, after v1.1.
  The bill (types and storage only) is unchanged. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#68-what-a-resize-does)
  6.8, 10.1, 12, 19.
- **D732 (2026-12-02, spec-writer under the owner's delegation, a plan
  gap): the example's measured figures are measured at wave 4's gate,
  before G5,** by a short real run as v0.6's run A (no aging run, under
  30 minutes): `calibrate.py`'s WAL marks and key lines, `settlement`
  resized to `std.m` so its job logs a line, `bookings`' rate scaled to
  the day's mean shape. Without them `fill` and `clean-restart` refuse.
  Now in: [build plan](versions/v1.1/build-plan.md#measurements-and-hand-checks)
  measurements, G5; [v1.1 master spec](versions/v1.1/master-spec.md#12-the-example-scenario) 12.
- **D733 (2026-12-02, spec-writer under the owner's delegation, chunk
  10's template): section 6's judges line names a job's runs as such,
  and the template's Fogbank lines are the snippet's output** (amounts
  `850.00 €`, no gloss in the text). Fixed at wave 4's gate. Now in:
  [fogbank interfaces](versions/v1.1/fogbank-interfaces.md#12-the-scenario-documents-fogbank-cloud-section-capture-w4)
  §12.3, §12.4.
- **D751 (2026-12-02, spec-writer under the owner's delegation, G5's
  second attempt): a server's storage use is its volume's own bytes,**
  `du -skx` on the volume's mount path in the container, never `df`,
  which reads the host's filesystem behind a local volume (80.2 GiB
  shown for `bookings`). Chunk 5's sampler, fixed at the gate. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#64-storage) 6.4, 6.10;
  [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) §4.5.
- **D752 (2026-12-02, spec-writer under the owner's delegation, G5's
  second attempt): `f1` stays in the short play** through `render`'s
  harness flag `--test-hand-run`: planted and checked, its `tail_covers`
  no longer sizing the tail, its job run once by hand in the tail.
  Leaving it out would leave G5 nothing on the fault. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md) 19;
  [build plan](versions/v1.1/build-plan.md#before-g5s-third-attempt-the-gates-fixes) gate fixes.
- **D753 (2026-12-02, spec-writer under the owner's delegation, G5's
  second attempt): a fill's own refusal inside a script fails the
  fill,** never a line in a log players read: an in-world wording would
  hide a night the fill never made. Amends v0.6 master spec 9.4 step 5;
  built GM-side now, the scheduler side at its next version (O354). Now
  in: [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging) 6.9.
- **D754 (2026-12-02, spec-writer under the owner's delegation, found
  settling D753): the capacity fault's job is left out of the fill,** as
  the fill's raised limits would let it complete and write the night
  `f1` says is missing; `settle.py`'s positional-parameter error had
  hidden it. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging)
  6.9, 10.5.
- **D755 (2026-12-02, spec-writer under the owner's delegation, G5's
  second attempt): `f3`'s and `f4`'s `shows` become bounds now,** peak
  memory under 20% of `mem.l` and under 1 GB used: a short tail reads a
  cold cache, and D751's reading adds WAL and logs. `f3` reads
  oversized either way (the check's bar is 90% of `mem.m`). Now in:
  [build plan](versions/v1.1/build-plan.md#before-g5s-third-attempt-the-gates-fixes) gate fixes.
- **D760 (2026-12-02, spec-writer under the owner's delegation, G5's
  third attempt): a new game's `fit` sets the previous game's provider
  files aside,** as a restart does: its provider took the torn-down
  game's "pending reboot" event and never wrote f5's own, its console
  showed the old rows. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging)
  6.9; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) §5.2.
- **D761 (2026-12-02, spec-writer under the owner's delegation, G5's
  third attempt): the capacity fault is fixed by a change to the job as
  well as by a resize,** judged by a completed run since the hand-over
  and the type's change, not raised to the runner's reload; a real DBA
  fixes the script, and the starter pack's put-back reload hid the run.
  Now in: [v1.1 master spec](versions/v1.1/master-spec.md#105-the-five-new-faults) 10.5; [fogbank interfaces](versions/v1.1/fogbank-interfaces.md) §10.4.
- **D762 (2026-12-02, spec-writer under the owner's delegation, G5's
  third attempt): the example's key follows what G5 read:** `f3`'s peak
  memory "at most 25% of `mem.l`" (20.0% read; the check's bar is 45%),
  `f1`'s log a start with no end then the scheduler's restart (a killed
  program writes nothing), its settlements read as `admin` through a
  role it administers. Now in: [build plan](versions/v1.1/build-plan.md#after-g5-the-gates-fixes) fix 3.
- **D763 (2026-12-02, spec-writer under the owner's delegation, G5's
  fix 7): the WAL padding's figures stand, no change.** `padded_bytes`
  is read after two `pg_switch_wal()`, so it runs up to two segments
  past the target (24 MB and 25 MB over, both nodes); `pg_wal` keeps
  recycled segments up to `max_wal_size`. v0.6's 98 to 100% was its
  games' reading, not a rule; the `pg-wal` tell reads the state's own
  figure. Now in: [build plan](versions/v1.1/build-plan.md#measurements-and-hand-checks) measurements.
- **D764 (2026-12-02, spec-writer under the owner's delegation, G5's
  third attempt): a finished change refreshes a managed server's
  parameter state in the same round,** not at the next minute's sample
  (`params` read "pending" after a done reboot), and the GM quotes only
  figures read at the evaluation. Now in: [build plan](versions/v1.1/build-plan.md#after-g5-the-gates-fixes) fixes 4, 5.
- **D765 (2026-12-02, spec-writer under the owner's delegation): G5 is
  cleared by its third attempt;** no fourth: the example played and
  evaluated as 14 item 10 asks, the harness's steps recorded; its fixes
  are checked by unit tests, `f1`'s on G5's own log. No change, with why:
  the 415 names the form's type; no shrink or retire request is 10.5's
  design; the `gm` paths are the game's open tooling; the hour buckets,
  the hand run before the hand-over and the busy hours past the session
  are the 25-minute harness tail's; teardown after feedback is already
  unconditional (the GM's brief named the gate). Now in: [build plan](versions/v1.1/build-plan.md#gates) G5.
- **D766 (2026-12-03, spec-writer under D679's delegation; the owner
  may revisit): v1.2's overlaps re-read against v1.1 as built.** Items
  2–5, 7–16 stand or are done; 1 stands with changes (D768, D769); 6
  changed (D767); new: the request limits (D770), the loop's lifecycle
  (D771), domain ranges (D772), O354 for the owner, v1.1's release as
  a gate. Now in: [v1.2 README](versions/v1.2/README.md#the-overlaps-against-v11-as-built-2026-12-03).
- **D767 (2026-12-03, as D766): the press log is written by
  `requests.py`, in its event form** (`seq`, `at` in game time;
  `request` and `outcome` the library's, `press`, `action`, `state`
  the panel's), not 6.7's separate UTC and scenario times: the library
  appends every event, and a second format would be a second writer.
  Now in: [v1.2 master spec](versions/v1.2/master-spec.md#67-the-press-log-and-the-state-file) 6.7;
  [control-panel-author.md](versions/v1.2/control-panel-author.md) 6.
- **D768 (2026-12-03, as D766): the panel kind on v1.1's layout:**
  `/var/spool/panel` linked to `/run/spool/panel` (the root filesystem
  is read-only), `/run/panel/state.json`, origins `cli` and `console`
  (`requests.py`'s fixed set), never `gm`. Now in:
  [v1.2 master spec](versions/v1.2/master-spec.md#66-fixed-behaviour-and-look) 6.6, 6.7.
- **D769 (2026-12-03, as D766): `bastion` 0.10.0 makes v1.1's request
  front serve every kind:** the form handler, its `fcgiwrap` gate, the
  spools, the sudoers lines and the limits file were Fogbank-only in
  the code. Still one handler, so "no web handler of its own" holds.
  Now in: [v1.2 master spec](versions/v1.2/master-spec.md#66-fixed-behaviour-and-look) 6.6.
- **D770 (2026-12-03, as D766): v1.1's request limits option covers the
  panel kind,** and `fit --request-limits on` is accepted in a game
  with a panel and no servers: the same front and the same risk.
  Now in: [v1.2 master spec](versions/v1.2/master-spec.md#66-fixed-behaviour-and-look) 6.6;
  [v1.2 access model](versions/v1.2/access-model.md#7-denial-behaviour) 7.
- **D771 (2026-12-03, as D766): the panel's unit lives as the
  provider's** (installed at deployment, presses refused before the
  hand-over), not started at the hand-over, a hook the code doesn't
  have; **and it delivers scheduled handouts and releases,** so it
  runs in any game that has either. Rejected: the scheduler delivering
  them, as it cannot write on the bastion. Now in:
  [v1.2 master spec](versions/v1.2/master-spec.md#66-fixed-behaviour-and-look) 6.6, 7.5.
- **D772 (2026-12-03, as D766): a domain gets an optional engine
  range,** checked by the loader as a fault's; `shop`'s `GRANT
  MAINTAIN` (17) would otherwise fail on a 13 node at `load-data`, not
  at the loader. Now in: [v1.2 master spec](versions/v1.2/master-spec.md#54-faults-and-engines) 5.4, 9.
- **D773 (2026-12-03, the owner: "approved"): v1.2's build plan v1 is
  approved as written (G1); O354 settled yes, `scheduler` 0.5.0
  re-raises the fill's own refusal (G6, chunk 3); D766–D772 kept, D770
  and D771 included.** All three as recommended. Resolves O354. Now in:
  [v1.2 build plan](versions/v1.2/build-plan.md#gates) G1, G6, chunk 3.
- **D774 (2026-12-03, capture W1, chunk 1): the engine pin.** A node's
  `Definition` carries `engine` (the default filled in) and `pair`;
  `implementation.yaml` records `{id, version, engine}`, `pair` when
  set; a brick without `engines:` has one implicit engine, its
  `technology.version`, so wave 1 loads every scenario as before; ranges
  are lists or comma-joined comparisons. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#1-the-engine-pin-chunk-1) §1.
- **D775 (2026-12-03, capture W1, chunk 2): images and the major.** One
  image key per pin, bare for the current engine; an engine's build
  passes `ENGINE`, `ENGINE_SOURCE` and its `source.packages` as build
  arguments; the image sets `PG_MAJOR`; the volume path takes an
  `{engine}` token the loader resolves, so the data stays at
  `/var/lib/postgresql/<major>/data` and a 19 node is unchanged. Generic
  argument names keep the tools free of `postgres`'s. Rejected: one
  volume at `/var/lib/postgresql` for every image, which would move a 19
  node's data. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#2-images-and-the-major-chunk-2) §2.
- **D776 (2026-12-03, capture W1, chunk 1): the panel, the answer key's
  `panel:` and `changes:`, and scheduled deliveries as loaded,** through
  `panelspec.expand` (every default filled in), with computed choices'
  tokens and the `cutover` template's expansion; release folders per
  node, mounted at `/opt/gm/releases/<release>/`. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#3-the-panel-as-loaded-chunk-1) §3–§5.
- **D777 (2026-12-03, capture W1, chunk 3): the scheduler's control
  commands,** `gm-scheduler-control <operation>`, root only through
  exec, idempotent, exits 0 to 3, one `control` log line each, the live
  state kept in the state directory, and `error_seconds` on the minute
  lines. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#6-the-schedulers-control-commands-chunk-3) §6.
- **D778 (2026-12-03, capture W1): in-play times are offsets from the
  hand-over,** `handover+<N>m`, for scheduled handouts and releases and
  a change's window, as v0.3's timeline writes `handover-<N>h`. A
  clock time would depend on when each game is handed over. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#51-in-scenarioyaml-as-loaded) §5.1, §4.
- **D779 (2026-12-03, chunk 1 as built): capture W1's loader interfaces
  amended.** `choice_values(choice, today, scenario=None)`, the `jobs`
  tokens needing the scenario (capture W2 says who passes it);
  `Scenario.scheduled` and `model.scheduled_deliveries(data)`, the raw
  data left as written; the answer key's `panel:` and `changes:`
  normalised only when present. `formats.md` stays chunk 13's. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#31-where) §3.1, §4, §5.1;
  [build plan](versions/v1.2/build-plan.md#chunk-5--the-panels-loop) chunks 5, 13.
- **D780 (2026-12-03, the owner, during chunk 1): the format's details
  the spec left open,** as chunk 1 checks them: an engine entry's
  `minor`, `built`, `knobs`; handouts' files; `queries.yaml` in a
  release folder; `gm/` paths, downtime in seconds, `data_loss: none`
  by default, `mapping/v<n>.yaml` with no gap. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#11-a-bricks-engines-as-loaded) §1.1, §4, §5.1, §5.2.
- **D781 (2026-12-03, chunk 1 as built): the `cutover` expansion's
  conditions.** Roll back's actions follow Start's "when there is one"
  and "when it is another node"; no held jobs, no `pause-jobs` or
  `resume-jobs`; states no button names are removed, which is how a
  blue/green declaration keeps Freeze and Close only (6.5). Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#35-the-cutover-templates-expansion) §3.5.
- **D782 (2026-12-03, chunk 1 as built): the domain range check reads
  `domains:` entries with `at:` only.** The one-domain form is a
  design-time source the GM copies and adapts, on no node of its own
  (formats.md, "Domain"); the GM's copy must suit the node's engine.
  Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#12-the-node-pin-and-the-pair-pin) §1.2.
- **D783 (2026-12-03, chunk 3 as built): capture W1's control channel
  and `status`.** A Unix socket, `/run/scheduler/control.sock`
  (`scheduler`, `0600`), its path derived from the status file's, so
  `scheduler.yaml` is unchanged; the live state in
  `/var/lib/scheduler/control.json`; `status` not logged, so chunk 5
  polls it freely. Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#61-the-wrapper) §6.1–§6.4.
- **D784 (2026-12-03, chunk 3 as built): runs on request and the
  maintenance gate.** A hold or a maintenance stops no run on request,
  so a migration job runs inside a maintenance window; the maintenance
  gates stream calls only. A scheduled run already going at
  `maintenance-on` writes on: O362, for the owner. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#62-the-operations) §6.2, §6.4.
- **D785 (2026-12-03, chunk 3 as built): `deploy-release` and
  `repoint`.** The deploy writes through directory handles, removing a
  planted symlink, keeps the previous files in memory only (a killed
  wrapper can leave them half-replaced on disk), exits 2 on an unknown
  release; `repoint` is saved and reapplied at start, ended by pointing
  back, stated for SQL only. Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#62-the-operations) §6.2.
- **D786 (2026-12-03, chunk 3 as built): the per-second count is taken
  as is.** `error_seconds` counts every second touched, up to about
  1.5 s over (10.9 s read 12, 50.7 s read 52), and only seconds a call
  ended in; chunk 11 reads it as is and states the rounding. Tolerance
  at the budget: O363. Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#64-the-log) §6.4;
  [build plan](versions/v1.2/build-plan.md#chunk-11--change-checks-and-the-downtime-measure) chunk 11, measurements.
- **D787 (2026-12-03, chunk 3 as built): O354's re-raise built.**
  `scripts.call(reraise=…)`, `fill.py` passing `FillError`; `gmctl
  fill`'s v1.1 check for the old line stays, for `scheduler` 0.4.0. Now
  in: [build plan](versions/v1.2/build-plan.md#chunk-3--scheduler-050-live-operations-the-per-second-count) chunk 3.
- **D788 (2026-12-03, chunk 3 as built): the READMEs' re-pin by sed
  stands until chunk 13.** No game deploys from `dev` meanwhile, but
  the skill says regenerate, never edit, and nobody checked the sed's
  text against a regeneration; chunk 13a regenerates every scenario and
  fixture README through the updated `scenario-document`. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-13--the-gms-skills-the-specs-and-the-game-assistant) chunk 13.
- **D789 (2026-12-03, wave 2 preflight, capture W2): the panel kind,
  its request, state file and front.** A choice travels as an object
  argument `{<choice name>: <value>}` (the library's value check), so
  `requests.py` stays unchanged; the state file carries a `history`
  the front and CLI wait on; the form handler keeps its path; the
  request limits move to a top-level `request_limits`; the choice date
  is the planned hand-over's, fixed for the game. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#8-the-panel-kind-and-a-press-chunks-5-6) §8, §9, §12.1.
- **D790 (2026-12-03, wave 2 preflight): wave 2 runs 4, 6, 7, 5, with
  the edges 6 → 5 and 7 → 5.** Chunk 5's stack test presses through
  `bastion` 0.10.0's wrapper (6 tests on a hand-written state), and 5
  amends `model.py`'s `valid_when` (W2 §11) after 7's checks there:
  two chains of two, W2 fixing 6 → 5. Now in:
  [build plan](versions/v1.2/build-plan.md#waves) waves, chunks 5 to 7.
- **D791 (2026-12-03, capture W2): `valid_when` runs as root on a
  named node**, as a sealed check, before the actions, 20 s each,
  recorded never blocking; `{script, on}` or a bare path defaulting to
  the change's `to.node`, else the only `postgres` node, else refused.
  Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#11-valid_when-checks-spec-d791) §11, §4;
  [control-panel-author.md](versions/v1.2/control-panel-author.md#11-example-the-cutover-template-and-a-report-run) 1.1.
- **D792 (2026-12-03, capture W2): `repoint-apps` moves an app's
  database connections**, those on the host its first stream (else
  job) uses, as seeded; `run-report`'s `on=` points the job's
  `connection:` or a script's `source`. The loader refuses an app with
  none and a cutover whose apps are not on its source. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#104-the-actions-on-the-nodes) §10.4.
- **D793 (2026-12-03, capture W2): a press's course.** Presses only at
  stage `handed-over`; `delay` after the last action; a failed action
  ends the press; a non-repeatable button is used by its accepted
  press; outage marks on the `done` events; a `complete` event added;
  deliveries count from the first hand-over. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#103-a-presss-course) §10.3–§10.6, §13.1.
- **D794 (2026-12-03, after chunk 7): Freeze's held jobs are a
  player field.** The expansion gives every button `holds` (default
  `[]`; the `cutover` Freeze button: its `held_jobs`, as written), the
  page prints it after the label, the lint checks it: the generator
  still reads the expanded panel alone. Built by chunk 5. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#32-the-expanded-panel) §3.2;
  [control-panel-player.md](versions/v1.2/control-panel-player.md#part-3--example-of-a-generated-game-page) Part 3.
- **D795 (2026-12-03, capture W3): the pair node.** Build arguments
  `PAIR`, `PAIR_SOURCE`, `PAIR_<NAME>`; one volume at `pair_path`
  `/var/lib/postgresql`; the active major in `gmstate`'s `pg-active`,
  exported as `PG_MAJOR` before s6 so every script follows it; the
  wrappers' verbs and allow-lists; the snapshot rooted at the volume.
  Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#14-the-pair-image-chunk-10) §14.
- **D796 (2026-12-03, capture W3, under D679's delegation): one
  configuration for both majors, and no pair standby in v1.2.** Per-major
  configuration directories would touch every script reading
  `/etc/postgresql`; no v1.2 mission uses the pair (chunk 15 upgrades
  by logical replication), so a pair with a standby is refused until a
  mission needs it. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#142-the-volume) §14.2.
- **D797 (2026-12-03, capture W3): change checks, downtime, mapping.**
  `check` runs `end_state` with `CHANGE_*` figures; downtime read per
  minute, planned by overlap with the outage marks, handed over in
  `downtime-<id>.yaml`; new optional `downtime.consumers` and
  `degraded_p99_ms`; mapping GM keys (`databases`, `key`, `sql`,
  `added_tables`), the digest line, one checksum SQL, `reference-<id>.yaml`.
  Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#15-change-checks-and-the-downtime-chunk-11) §15, §16.
- **D798 (2026-12-03, wave 3's preflight): wave 3's order and scopes.**
  Runs 8, 10, 12, 11, 9 (edges 8 → 9, 10 → 12 → 11); chunk 9 built on
  `dev` now, v1.1's known fill fixes being in, G2 a re-check; its 13
  run on a shop copy (`fixture-engines` never deploys); the five
  provider faults ranged `">=17"`; chunk 5's partial-deploy risk left
  a documented limit (no wave 3 chunk touches `panel.py`). Now in:
  [build plan](versions/v1.2/build-plan.md#waves) waves, chunks 8 to 13.
- **D799 (2026-12-04, chunk 8's pause): load-data's sourced runs on a
  source below 14.** Before each derivation, history or coherence check,
  a source node below 14 gives `gm_check` its read rights through the
  brick's `check-psql` (one definition of 13's read rights, already
  unseen and incremental); nothing on 14 and later. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-8--faults-and-domains-per-engine) chunk 8.
- **D800 (2026-12-04, chunk 8's pause): vet-core on 13 and the 30-minute
  runs.** A same-output speed-up of vet-core's key-function load
  (proved by hashed rows) and the runner's runs split; no domain range
  (it would move six faults), no JIT change (measured no gain), no
  longer test: a run still over 30 minutes stops the chunk for the
  owner. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-8--faults-and-domains-per-engine) chunk 8.
- **D801 (2026-12-04, chunk 8's pause): the runner's harness steps.**
  Commented unknown settings, `scram-sha-256` written in, +1G disk, the
  host-hygiene WARN, `too-soon`/`error` as `smoke-scenario.sh`: test
  detail, each logged; `tools/tests/legacy-faults/` (dev-only) keeps the
  shipped `bookshop-new-server` free of legacy overlays. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-8--faults-and-domains-per-engine) chunk 8.
- **D802 (2026-12-04, chunk 8 merged): chunk 8's deviations accepted.**
  13's `extract(epoch …)` returns double precision, so the `::numeric`
  fix had to reach the vet-working-time purpose and its copies;
  D799's tests sit with the sourced runs in `test_coherence.py`;
  `reports` stays one game (1135 s on 13), D800's limit being 30
  minutes, not a split. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-8--faults-and-domains-per-engine) chunk 8.
- **D803 (2026-12-04, chunk 10 merged): `pg_stat_statements` created on
  a temporary server.** Single-user mode gave it an OID below 16384 and
  no array type, which `pg_dump` and `pg_upgrade` read as built in;
  every engine. No repair of older clusters: no game outlives its image
  and none before 0.7.0 is upgraded or dumped by a mission. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#144-the-wrappers) §14.4.
- **D804 (2026-12-04, chunk 10 merged): `gm-pg-upgrade` as built.** Its
  choices within §14.4 (output and scripts in the players' log
  directory, sockets, ports, initdb's clean environment as a trap) are
  interface; four files outside Files accepted; the 03:30 UTC base
  backup a gate timing rule, not a fix in v1.2. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#144-the-wrappers) §14.4,
  [build plan](versions/v1.2/build-plan.md#workflow-deltas) workflow deltas, chunk 10.
- **D805 (2026-12-04, chunk 12 merged): the mapping's seed file is
  chunk 17's, in wave 3.** `bastion` 0.10.0 lacks W3 §16.2's
  `mapping-v1.md`; no later chunk touches the bastion, and wave 3's gate
  then tests it before chunk 16 deploys on it. It keeps 0.10.0
  (unreleased, no re-pin); run last, after 11 and 9, with a peek. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-17--bastion-0100-the-schema-missions-handouts) chunk 17, waves.
- **D806 (2026-12-04, chunk 12 merged): the schema handouts with it.**
  Master spec 8.3 hands the players `legacy-schema.sql` and
  `target-schema.sql` on the bastion; nothing built them either. Chunk 17
  makes them optional seed files, home only. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-17--bastion-0100-the-schema-missions-handouts) chunk 17, chunk 16.
- **D807 (2026-12-04, chunk 12 merged): the reference at setup is the
  GM's step.** `game-master-setup` runs `gmctl mapping reference` after
  the hand-over check, before the snapshot, as it runs the snapshot;
  `gmctl check` reruns it (O366's default). `scenario-format` gains a
  mapping template. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-13--the-gms-skills-the-specs-and-the-game-assistant) chunks 13a, 16.
- **D808 (2026-12-04, chunk 12 merged): `test_aging.py` accepted.** Its
  verb list had to name `mapping`. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-12--the-mapping-and-the-reference-migration) chunk 12.
- **D809 (2026-12-04, chunk 11 merged): the expected figures carry
  each table's `key`.** A mapping `key` other than the primary key (a
  natural key over a generated one) is kept, so `rows-match.sh` must
  order as the reference did; built at wave 3's gate. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#152-a-change-checks-inputs) §15.2, §16.4;
  [build plan](versions/v1.2/build-plan.md#workflow-deltas) wave gate.
- **D810 (2026-12-04, chunk 11 merged): D786's bound, both ways.** Live,
  a 65 s cutover read 63 s and a ~10.2 s stop 9 s: the maintenance acts
  before its `done` mark and only seconds a call ended in count. The
  count reads from about 1.5 s above to about 2 s below. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#64-the-log) §6.4, §15.3;
  [build plan](versions/v1.2/build-plan.md#chunk-11--change-checks-and-the-downtime-measure) chunk 11; O363.
- **D811 (2026-12-04, chunk 11 merged): fixture-panel fixed at wave 3's
  gate.** Its releases lack `builders/revenue.py`, and its `data/db.sql`
  (fixture-change's too) creates no producer role and no `orders.id`
  default. A coding-executor on the wave branch, before the gate's runs;
  no later chunk owns the fixtures. Now in:
  [build plan](versions/v1.2/build-plan.md#workflow-deltas) wave gate.
- **D812 (2026-12-04, chunk 11 merged): the standard checks' limits are
  interface.** A scenario's answer key must set `on:` for the old-node
  check and design around the rest; chunk 13a writes them and the two
  downtime keys into `scenario-format`. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#152-a-change-checks-inputs) §15.2;
  [build plan](versions/v1.2/build-plan.md#chunk-13--the-gms-skills-the-specs-and-the-game-assistant) chunk 13a.
- **D813 (2026-12-04, chunk 9's gap): `gmctl check` gives `gm_check`
  its read rights below 14.** Once per run, before any check, on every
  non-standby database node below 14, through D799's `check-psql` call,
  so a check reading 13 over the network (a scheduler's `check-sql`,
  `check-psql --node`) finds what a local one does; one site covers the
  early and hand-over checks. Placed in wave 3's gate fix, not a new
  chunk: one call site, the 13 smoke already its gate rerun. Rejected:
  granting in `check-sql` (a scheduler node has no root on the database).
  Now in: [master spec](versions/v1.2/master-spec.md#55-postgresql-13) 5.5;
  [build plan](versions/v1.2/build-plan.md#workflow-deltas) wave gate, chunk 9.
- **D814 (2026-12-04, wave 3's gate, the 13 smoke's one FAIL): the
  autovacuum tell without run R allows twice a table's dirtied rows
  over its threshold, plus one;** the ×1 ceiling (v0.6's implementer's
  choice) is no bound a real server keeps: R made 216 runs on
  `products` against about 206, the 13 copy 129 and 143 against 128
  and 129 while its per-update rate matched R's (×1.06, ×1.16). ×2 is
  the rule with R's own tolerance. Rejected: R's rate on 13 (chunk 9
  keeps R's comparisons unjudged there); the ceiling a FIGURE on 13
  (it would lose the over-eager-fill check). Technical, not the owner's.
  Now in: [build plan](versions/v1.2/build-plan.md#workflow-deltas) wave gate, chunk 9.
- **D815 (2026-12-04, wave 4's preflight): capture W4, the scenario
  document's `## Changes` and `## Control panel`,** unnumbered, after
  section 7 and before "Fake aging", each present only when the
  scenario has changes, or a panel or scheduled deliveries; filled by a
  snippet from the loader, `panelspec.expand` and `mapping.revision`;
  the node table shows the engine. Unnumbered so no anchor of sections
  1 to 7 moves. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#17-the-scenario-documents-changes-and-control-panel-chunk-13a) §17.
- **D816 (2026-12-04, wave 4's preflight): chunk 13b also brings the
  GM agent to v1.2:** `control-panel` among its helpers in both
  dialects and in `tools/play` (a game session switched it off, though
  setup runs it), and its "No load control" bullet in 6.10's wording.
  The assistant's live 13 reading moves to G5 (chunk 13 has no
  Docker). G7 unruled at 13a's start: the words stay, a later "move"
  is a gate fix. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-13--the-gms-skills-the-specs-and-the-game-assistant) chunk 13, G5, G7.
- **D817 (2026-12-04, the owner may not have time to play): G5's
  plays have a player agent in the players' seat,** a fresh session
  outside the repository, denied its paths, given only the GM's
  hand-over; the GM agent sets up and evaluates; the driver relays
  verbatim. Not the game assistant: it never presses and never acts on
  the system (master spec 11). Now in:
  [build plan](versions/v1.2/build-plan.md#gates) G5.
- **D818 (2026-12-04, the owner's OpenSSL ruling of the day):
  `postgres`' `LIBSSL_FLOOR` to 3.5.10-1~deb13u1 as wave 4's gate's
  first item,** no bump (0.7.0 unreleased), then 19, 13 and the pair
  rebuilt `--no-cache --pull` and stack-tested before G5. No wave 4
  chunk rebuilds the brick. Now in:
  [build plan](versions/v1.2/build-plan.md#workflow-deltas) wave gate,
  release gate item 4.
- **D819 (2026-12-04, wave 4's preflight): wave 4 runs 13, 15, 16,
  then 14, which waits for O369 (G8);** no wrapper lets the players
  turn an empty node into a standby, and the player docs forbid
  `COPY ... TO PROGRAM`. 15 bounded by chunks 8, 9 and 11's figures,
  16 by chunk 12's risks (no writes to the mapped tables in play, no
  enum or domain columns, small tables); 14's `standby-streams.sh` on
  the primary. Now in:
  [build plan](versions/v1.2/build-plan.md#chunk-14--mission-setting-up-replication) chunks 14 to 16, waves.
- **D820 (2026-12-04, the owner's ruling on O369, G8): the players
  build a standby through a wrapper,** chunk 18, inserted in wave 4
  before chunk 14, in `postgres` 0.7.0 with no bump: on a node the
  scenario marks, it stops the server, empties the data directory, runs
  `pg_basebackup` as `postgres` with allow-listed options and starts it.
  Closes O369. Now in: [access model](versions/v1.2/access-model.md) 4 to 7;
  [build plan](versions/v1.2/build-plan.md#chunk-18--postgres-070-the-players-standby-build) chunk 18, G8, waves.
- **D821 (2026-12-04, chunk 18's peek): the marker is the brick option
  `standby_build`, the wrapper `gm-pg-basebackup`,** refusing on a pair
  image and a GM standby; the options and the order of its steps fixed
  before any code. No package: `pg_basebackup` is in the image already
  (`clone-standby`'s), so no G3 preflight. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#18-the-players-standby-build-chunk-18) §18.
- **D822 (2026-12-04, the owner's ruling on O365, G7): the spoiler
  words stay in `game-mode/spoiler-words`;** on `main` the page's lint
  keeps its fault-instance half. Closes O365. Now in:
  [build plan](versions/v1.2/build-plan.md#gates) G7, chunk 13, wave gate.
- **D823 (2026-12-04, the owner's ruling): v1.1 and v1.2 share one
  release test, this weekend, after wave 4 merges,** from a
  `--no-cache --pull` rebuild of every brick, played by D817's player
  agent, the GM agent setting up and evaluating. Real aging of at most
  8 hours on an idle host is allowed for this one test, an exception
  to both plans' "no real aging" and "tests under 30 minutes"; aged runs
  stay one-off, never a standing release item. Now in:
  [build plan](versions/v1.2/build-plan.md#release-gate) release gate.
- **D824 (2026-12-04, chunk 13's deviation): the engine is on the
  network overview's Applications line** ("PostgreSQL 13", the pin's
  major), not its System line, which stays the node's OS as every
  overview has it; master spec 5.6 meant the version the players read,
  and the minor is the node's (the assistant reads it). No overview
  regenerated. Now in: [master spec](versions/v1.2/master-spec.md#56-what-players-and-agents-see) 5.6.
- **D825 (2026-12-04, with D823): G2 folded into the joint release
  test;** v1.1's release gate runs as part of v1.2's, on one branch,
  with both release notes and one `publish-main`; v1.1's plan points
  there, and chunk 9's re-check against v1.1's gate is its 13 smoke.
  Now in: [build plan](versions/v1.2/build-plan.md#release-gate) release gate, G2;
  [v1.1's build plan](versions/v1.1/build-plan.md#release-gate).
- **D826 (2026-12-05, chunk 15's finding): the `cutover` template's
  delays bound the outage at Stop's delay only,** as master spec 6.5
  and W2 §10.3 already have it (a delay is slept after the actions);
  Start's and Roll back's run after the maintenance is lifted. Stated,
  no behaviour changed; whether the defaults should change is O372.
  Now in: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#35-the-cutover-templates-expansion) §3.5.
- **D827 (2026-12-05, chunk 16's finding): 8.3's release folder is in
  the topology only when the mission has a cutover through the panel,**
  which 8.3 makes optional; `wrayholme-allotments-migration` has none.
  Now in: [master spec](versions/v1.2/master-spec.md#83-schema-to-schema-migration-with-a-mapping) 8.3.
- **D828 (2026-12-05, chunk 18 as built): `standby_build` brings
  `{secrets: [], roles: []}`; `-d` refuses a URI, short options go one
  per argument (values attached accepted), and the wrapper exits 0 and
  says so when the server runs but refuses connections after 60 s.**
  Readings the peek left open, kept. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#18-the-players-standby-build-chunk-18) §18.1, §18.2.
- **D829 (2026-12-05, chunk 14's findings): 8.1's monitoring is a
  change check only with a monitoring node, else judged in the report;
  a standby seeded below its primary's `max_*` settings is a teaching
  point, not a fault,** as `kilnworth-playhouse-standby` has both.
  Now in: [master spec](versions/v1.2/master-spec.md#81-setting-up-replication) 8.1.
- **D830 (2026-12-05, chunk 14 outside its Files): the fake-aging
  assessments of `pg-abandoned-replication-slot` and
  `pg-hba-trust-remote` kept** (`supported`, `plant_in: any`, history
  `none`, versions unchanged), as v0.6 9.5 requires of a fault a fake
  game uses. The slot's exporter series would be flat where real
  retained WAL grows: a scenario pairing it with an exporter on its
  node reassesses it first. Now in: the two `fault.yaml` files.
- **D831 (2026-12-05, wave 4's gate, G5's assistant check): the game
  assistant learns a node's version from the handouts or the players,
  never from the node;** item 10's check, G5 and the release gate's
  player agent say so. v0.7's trust line (no `psql`, no `ssh` to a
  node, v0.7 master spec 6.3) still holds and the definitions follow
  it; master spec 11's "`SELECT version()`" was the query it gives the
  players. G5's play met the check. Owner may overturn. Now in:
  [master spec](versions/v1.2/master-spec.md#11-the-game-assistant) 2, 5.6, 11, 15 item 10;
  [build plan](versions/v1.2/build-plan.md) v18, G5, chunk 13, release gate.
- **D832 (2026-12-05, the owner's ruling on O370, "approved release
  test draft"): the joint v1.1 + v1.2 release test approved with its
  defaults;** no longer a draft. Closes O370. Now in:
  [build plan](versions/v1.2/build-plan.md#release-gate) release gate.
- **D833 (2026-12-05, the owner's ruling on O371, "we ship both
  version as one (although both will be tagged independently)"): one
  release, tagged `v1.1` and `v1.2` on the one `main` commit;** being
  one release, a failing half holds both: fix, replay that half short,
  one `publish-main`. Closes O371. Now in:
  [build plan](versions/v1.2/build-plan.md#release-gate) release gate.
- **D834 (2026-12-05, the owner's ruling on O372, "ok for O372"): the
  `cutover` template's delays kept as built** (D826's default). Closes
  O372. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#35-the-cutover-templates-expansion) §3.5.
- **D835 (2026-12-05, the owner: "I had expected that the openssl cve
  would be fixed when building for the test"): the release gate's
  `--no-cache --pull` rebuild is the fix for the DSA-6682-1 CVEs still
  in images not rebuilt since,** and its post-change check proves it
  in every rebuilt image before step 2. Now in:
  [build plan](versions/v1.2/build-plan.md#release-gate) step 1, pass.
- **D836 (2026-12-05, the owner: "Postgresql is at the end of its life,
  true, so we will endure the security risk inherent to it (this should
  carry on with any older version of any tool we may use)"): an engine
  or tool the game runs old or end-of-life on purpose carries its
  inherent risk, accepted,** as a real case DBAs meet; PostgreSQL 13
  first. Answers security-advisor's question of wave 2's G3 (does D648
  cover a deliberate EOL engine): yes, within D648's internal class;
  its limits are spec-writer's reading. Now in:
  [master spec](versions/v1.2/master-spec.md#10-security) 10.
- **D838 (2026-12-07, the owner, "drop the v1.0 gating list"): v1.0's
  gating list dropped; no later gate owes it.** The stance check-list,
  the two-host sessions, v0.4's rehearsal, the long-running tests
  (D311–D314, v0.6's and v0.7's additions) and OpenCode's live rerun,
  carried to v1.1's release gate by D674 and not run there, with the
  junior week's gating rows. Amends D674's carry. Closes O305, O306 and
  O310–O312; O232, O249 and O270 stay open on their own triggers. Now
  in: [roadmap](versions/README.md#v10-gating); [v1.1's notes](versions/v1.1/README.md#known-limits).
- **D839 (2026-12-07, the owner, accepting the recommendation on O373):
  a change's `constraints.window` counts from the planned hand-over
  fixed at render (`timeline.planned_handover`), else the first
  hand-over;** scheduled handouts and releases stay on the first
  hand-over. Amends D778 for the window only, so a story's clock times
  hold however late the hand-over. Closes O373. Now in:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#153-the-downtime-measure) §15.3, §15.4;
  [master spec](versions/v1.2/master-spec.md#74-downtime-the-objective-measured) 7.4.
- **D840 (2026-12-08, the owner, "ok follow your recomendations i
  agree", on PM-Q1): v1.3 is opened as provider moves, framing C: both
  directions executed,** the plan-only form included, none of the server
  lifecycle. The research record `research/provider-moves/` is closed.
  Now in: [v1.3 master spec](versions/v1.3/master-spec.md) 1, 2;
  [v1.3's page](versions/v1.3/README.md).
- **D841 (2026-12-08, the owner, PM-Q2 as recommended): a move is
  between self-managed PostgreSQL (no provider, or a `vm` server) and a
  Fogbank managed server, either way;** managed to managed and a second
  provider out. Now in: [master spec](versions/v1.3/master-spec.md) 5.1.
- **D842 (2026-12-08, the owner, PM-Q3 as recommended): the target is
  pre-provisioned by the scenario,** resizable by the players; no
  server creation. Now in: [master spec](versions/v1.3/master-spec.md) 9.4.
- **D843 (2026-12-08, the owner, PM-Q4 as recommended): the source is
  retired by a report with its saving,** judged as a cost finding; no
  delete action. Now in: [master spec](versions/v1.3/master-spec.md) 9.1, 9.3.
- **D844 (2026-12-08, the owner, PM-Q5 as recommended): logical
  replication is opened out of a managed server,** behind a static
  switch and a replication grant, physical replication kept out; D853
  rules the form after the prototype. Now in:
  [master spec](versions/v1.3/master-spec.md) 6.
- **D845 (2026-12-08, the owner, PM-Q6 as recommended): a panel action
  through which the application team takes a new password,**
  `set-app-password`; the applications' passwords are never handed to
  the players. Now in: [master spec](versions/v1.3/master-spec.md) 7.
- **D846 (2026-12-08, the owner, PM-Q7 as recommended): egress is a
  data-transfer-out rate on the price list and budget page, a planning
  figure, not metered,** with an exit waiver in Fogbank's documentation.
  Now in: [master spec](versions/v1.3/master-spec.md) 8.
- **D847 (2026-12-08, the owner, PM-Q8 as recommended): no migration
  tool beyond PostgreSQL's own** (no DMS-like service, no pgcopydb).
  Now in: [master spec](versions/v1.3/master-spec.md) 2.
- **D848 (2026-12-08, the owner, PM-Q9 as recommended): no endpoint or
  DNS alias;** `repoint-apps` and the players' pooler cover the cutover.
  Now in: [master spec](versions/v1.3/master-spec.md) 2.
- **D849 (2026-12-08, the owner, PM-Q10 as recommended): the location
  trap is a catalogue row,** judged as a governance finding; no regions
  in the provider. Now in: [trap catalogue](versions/v1.3/trap-catalogue.md) 3.
- **D850 (2026-12-08, the owner, PM-Q11 as recommended): the example
  scenario is played out of managed, in skerrow-ferries-cloud's world;
  into managed is a short fixture.** Now in:
  [master spec](versions/v1.3/master-spec.md) 11.
- **D851 (2026-12-08, the owner, "v1.3 first, then 1.4 and 1.5", on
  PM-Q12): the build order is v1.3, then v1.4, then v1.5.** Replaces the
  research's "whichever is approved first builds first". v1.4 and v1.5
  rebase on v1.3; v1.3 writes the shared logical-slot fault that v1.5
  reuses. Now in: [roadmap](versions/README.md);
  [master spec](versions/v1.3/master-spec.md) 10, 17.
- **D852 (2026-12-08, the owner, PM-Q13 as recommended): server
  lifecycle is a later version of its own, not numbered,** with a report
  on a spawned instance and a managed major upgrade. Now in:
  [master spec](versions/v1.3/master-spec.md) 19.
- **D853 (2026-12-08, the owner's top-level session under the owner's
  delegation, on the PM-Q5 prototype): logical replication out stays, with seven
  mitigations:** `REPLICATION` only on a provider-made role; `pg_hba`
  pinning it to one database and the destination, physical `reject`;
  the SQL slot functions revoked, a drop-slot action; slot bounds;
  `log_replication_commands` on, a physical command out of bounds and
  checked at evaluation; the role revoked at the move's end; the
  residual `BASE_BACKUP` path a known limit, no `.tech` entry. Why: the
  prototype showed `pg_hba.conf` closes physical connections but not
  physical commands on an open logical walsender. Closes O380. Now in:
  [master spec](versions/v1.3/master-spec.md) 6.2–6.4;
  [access model](versions/v1.3/access-model.md) 11.
- **D855 (2026-12-08, the owner's top-level session under the owner's
  delegation, on the independent review's REJECT of the v1.3 master
  spec): four blocking points and five notes settled.** The managed
  `pg_hba.conf` rule refuses network `replication` lines only, the local
  `postgres` line kept for the snapshot; the out-of-bounds check counts
  only physical commands after the hand-over, by a role other than
  `postgres`, off the local socket, with `log_line_prefix` kept to a
  timestamp and `%u` by refusal; `log_min_messages` bounded at `log`
  and taken from `admin` while the switch is on, changing v1.1's
  envelope (`log`, the exact bound, amended from `error` the same day),
  a value above it found in force reported out of bounds; the assistant
  denied both password files. Notes: the staged
  password's storage the build's, under a constraint; the role set by a
  SCRAM verifier; the walsender's reach narrowed; Give the password
  valid when stopped; the switch's lines' placement the build's. Now in:
  [v1.3 master spec](versions/v1.3/master-spec.md) 6.2, 6.4, 6.6, 7, 9.2, 12–14, 18, 19;
  [access model](versions/v1.3/access-model.md) 5, 7, 8, 11, 12.
- **D856 (2026-12-08, the owner's top-level session as wave driver,
  under the owner's delegation "you're allowed to run the waves without
  interruption"; not the owner's own approval): v1.3's master spec,
  access model and trap catalogue approved as they stand at `516ccc2e`,**
  after the independent re-review's OKAY, with the five points v1.3's
  page put for approval: D853 and D855, the password drop, the example
  `skerrow-ferries-repatriation`, the names and figures chosen. The
  owner may revisit any of them. Now in:
  [v1.3 master spec](versions/v1.3/master-spec.md) status;
  [v1.3's page](versions/v1.3/README.md).
- **D857 (2026-12-08, the wave driver under the owner's delegation, on
  the re-review's three notes): a restart's loss of the walsender log
  before it is an accepted limit; the provider's default
  `log_line_prefix` sits in the parameter set's file, included last;
  the out-of-bounds check counts from the game's first hand-over.** Now
  in: [master spec](versions/v1.3/master-spec.md) 6.4;
  [access model](versions/v1.3/access-model.md) 11.
- **D858 (2026-12-08, the owner's top-level session as wave driver,
  under the owner's delegation "you're allowed to run the waves without
  interruption"; not the owner's own approval): v1.3's build plan v1
  approved as written,** with its three choices confirmed: chunk 7's
  proposed traps for the fixture, the pick left to the chunk owner; the
  example's `aging.minimum` at most 8 hours; no intent or data
  preflight. Clears G1. The owner may revisit it. Now in:
  [build plan](versions/v1.3/build-plan.md) gates.
- **D859 (2026-12-08, spec-writer for the wave driver, capture W1):
  what the spec left to the loader and the panel's template is fixed.**
  A `provider-move` carries a `direction`, its methods are the three
  named, `egress` and `retirement` only where the source is Fogbank's;
  `keep`'s words `backups` and `monitoring`; chunk 1 owns the
  replication settings' list, envelopes and log rules, which chunk 3
  calls; `cutover-password` sits after Stop, is refused in place, and a
  failed drop names its file in the history. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §1.1–§1.5;
  [build plan](versions/v1.3/build-plan.md) chunks 1, 3.
- **D860 (2026-12-08, spec-writer for the wave driver, capture W1): the
  staged password lives in the scheduler program's memory, and for a
  restart of the program in a root-only file on the node's `/run`, fed
  back on its standard input;** a repoint takes the password staged for
  the node, else the one last used there, else the current one. Chosen
  over the GM's side, which a press-to-repoint gap and a loop restart
  would have to bridge. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §1.6.
- **D861 (2026-12-08, spec-writer for the wave driver, capture W1):
  `postgres` 0.8.0's managed mode** sets `log_replication_commands` in
  the provider's trailer, opens `pg_hba.conf` with the provider's empty
  marked block, and revokes the slot functions by name at initdb; the
  provider's default prefix is the seeds' usual one with `%m`. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §1.3, §1.7.
- **D862 (2026-12-08, spec-writer for the wave driver, capture W2): a
  `managed-db` server's service renders `endpoint_mode: dnsrr`; the
  provider writes the destination's task address `/32`; players and
  subscriptions connect to `<server>`.** Through a VIP swarm shows every
  client on a host as the load balancer (measured), so master spec
  6.2's intent holds only without it. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.1.
- **D870 (2026-12-08, spec-writer for the wave driver, capture W2):
  wave 1's three departures the driver accepted are written into W1:**
  the `credentials` prefix `panel.use[cutover]`, the revocations in
  `postgres`, `template1` and `template0`, the slot fault without an
  `engines` range. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §1.4, §1.7, §1.8, §2.11.
- **D871 (2026-12-08, the owner: "you're allowed to work up to 3 chunk
  at a time"): κ = 3 for v1.3 from wave 2,** replacing D703's one at a
  time; Docker stays serialised by the lock. Wave 2 runs 3, then 4 and
  6; wave 3 runs 8, then 9 and 10. Now in:
  [build plan](versions/v1.3/build-plan.md) v3, waves and workflow deltas.
- **D872 (2026-12-08, spec-writer for the wave driver, capture W2): the
  switch's settings and the defaults (slot bounds, prefix) are the
  provider's own lines in the include, before the set's;** the switch is
  pending while they are; `admin`'s `SET` on `log_min_messages` is
  revoked and granted back in the edit that turns the switch, not at
  the reboot. Now in: [v1.3 interfaces](versions/v1.3/interfaces.md) §2.2, §2.3.
- **D873 (2026-12-08, spec-writer for the wave driver, capture W2):
  turning the switch off is refused while a replication role exists**
  ("replication roles exist on `<server>`: drop them first"), a refusal
  master spec 6.5 lacks: a role's walsender outlives the switch, and the
  log's bound with it. The owner may revisit it. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.2.
- **D874 (2026-12-08, spec-writer for the wave driver, capture W2): the
  requests' mechanics:** three more refusals (a role name over 63
  bytes, the destination the server itself, the destination not
  running); the block records each destination and is refreshed by a
  hook between changes; the credentials file is libpq keywords; a drop
  runs `DROP OWNED` and leaves the file. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.4–§2.6.
- **D875 (2026-12-08, spec-writer for the wave driver, capture W2): the
  state's `replication` block shows the switch, the bounds in force,
  roles and slots, never an address; the transfer-out rate is a
  top-level `transfer_out` key,** and `fogbank.bill` is unchanged:
  nothing is metered. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.7, §2.9.
- **D876 (2026-12-08, spec-writer for the wave driver, capture W2): a
  move check reads what the answer key lists from its own `end_state`
  entry's `expect:`,** with the direction, `keep`, the hand-over, the
  switch's spans and the prefixes as variables; eleven standard
  `move-*.sh` scripts; chunk 6 takes `model.py` for it. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.10.
- **D877 (2026-12-08, the owner, resuming after the pause: "limit
  number of parallel chunk to 2"): κ = 2 for v1.3 from now on, wave 2
  and wave 3,** superseding D871's κ = 3; Docker stays serialised by the
  lock. The run orders are unchanged: wave 2 runs 3, then 4 and 6; wave
  3 runs 8, then 9 and 10. Now in:
  [build plan](versions/v1.3/build-plan.md) v4, waves and workflow deltas.
- **D878 (2026-12-08, the wave driver under the owner's delegation,
  chunk 6, 85110f34): three readings of the move's checks.** Within
  bounds counts `BASE_BACKUP` and any `START_REPLICATION` or
  `CREATE_REPLICATION_SLOT` without `LOGICAL` (`pg_receivewal` names no
  `PHYSICAL`); move-ownership takes `public` left to `pg_database_owner`
  as owned, array and row types following their base object;
  move-within-bounds exits 2 on an unreadable physical-command line, a
  move into managed, or an empty `CHANGE_HANDOVER_AT`; two known limits
  noted. Now in: [v1.3 master spec](versions/v1.3/master-spec.md) 6.4, 9.2;
  [v1.3 interfaces](versions/v1.3/interfaces.md) §2.10.
- **D879 (2026-12-09, spec-writer for the wave driver, capture W3): the
  scenario document's `## Changes` shows a `provider-move`'s move
  fields** (direction and ends, the switch at hand-over, egress with the
  rate's figure and the servers staying, the retirement's saving), each
  check's `expect:`, and a **Missing** line for §3.2's rules; a
  scenario without a move keeps its document byte for byte. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §3.1.
- **D880 (2026-12-09, spec-writer for the wave driver, capture W3): the
  retirement's judged saving is the source's monthly bill at its
  planted type, computed by `fogbank.price`;** no answer-key key holds
  it, as wave 1 built none. The egress `estimate` is the volume times
  the listed rate, and the story keeps the change stream under a fifth
  of the size so every accepted method lies within ±25%. Now in:
  [v1.3 interfaces](versions/v1.3/interfaces.md) §3.1, §3.2 steps 6, 7.
- **D881 (2026-12-09, spec-writer for the wave driver, capture W3):
  `pg-logical-slot-retained` and the switch-off trap exclude each other
  on one managed source,** since the planted slot needs the switch on in
  `set` (§1.8). Chunk 10 keeps the switch off (master spec 9.4's
  default, and the version's headline mechanic played in G4); its
  slot-left-behind trap is the players' own, judged by
  `move-no-slot.sh`. DoD item 9 is already met by chunk 7. The GM's
  pick: the owner may reverse it. Now in:
  [build plan](versions/v1.3/build-plan.md) v5, chunk 10;
  [v1.3 interfaces](versions/v1.3/interfaces.md) §3.2 step 8.
- **D882 (2026-12-09, spec-writer for the wave driver, capture W3): a
  move's preparation rules:** out of managed, `keep` names `backups` and
  `monitoring`, the end state carries the five out-of-managed checks,
  `cutover` takes `credentials: true` and the panel path
  `cutover-password`; into managed, `credentials` stays off unless the
  story rotates a password; the location row needs a scenario-only
  fault definition. Held by the skills and the document, not the
  loader. Now in: [v1.3 interfaces](versions/v1.3/interfaces.md) §3.2.
- **D884 (2026-12-09, spec-writer for the wave driver, from chunk 9's
  finding): the panel lint masks the scenario's node names in a player
  field before matching fault parameter values;** a node's name is on
  the network overview, so the move faults' `target` may be named.
  Spoiler words, fault ids and titles still match the unmasked field.
  Chunk 11 builds it. Now in: [v1.3 interfaces](versions/v1.3/interfaces.md)
  §3.4; [build plan](versions/v1.3/build-plan.md) v6, chunk 11.
- **D734 (2026-12-02, the owner, "add plsql capabilities (both in usage,
  and failure points)", relayed by the top-level session): v1.4 is
  PL/pgSQL,** read as PL/pgSQL plus the other server-side languages where
  they share failure points (plpython3u, plperl), Oracle-heritage code
  as a usage pattern. Proposed for v1.3, moved since v1.3 holds provider
  moves (D677). Now in: [versions/README.md](versions/README.md) (roadmap); [research/plpgsql/](research/plpgsql/README.md) (O336).
- **D735 (2026-12-02, the owner, relayed by the top-level session): v1.5
  is other databases and data-pipeline tools:** MySQL (placing D672's
  "version not set"), TimescaleDB and columnar databases (out of D47's
  "beyond v1.0" list), Kafka and the like, dbt and the like. Research on
  branch `research/v1.5-engines`. Now in: [versions/README.md](versions/README.md) (roadmap).
- **D736 (2026-12-02, the owner, "this is an optionnal module (at the
  discretion of both the GM and the initiator ...)"): PL/pgSQL is an
  optional module** of a game: present at the GM's discretion, or when
  the initiator's brief asks for that tech. Not every scenario's
  baseline; the code the domains carry today stays. A full scenario
  built around it comes in a later version, not v1.4. Now in:
  [research/plpgsql/usage-draft.md](research/plpgsql/usage-draft.md) 1, 4 (PL-Q9 open: the opt-in's form).
- **D737 (2026-12-02, the owner, "we will keep to trusted pl (pl pgsql,
  mostly)"): trusted languages only,** narrowing D734: no plpython3u or
  plperl(u) in the brick (PL-Q3 closed). Oracle heritage kept only in
  its trusted forms (package schemas, package variables); orafce and
  dblink later. Now in: [research/plpgsql/trap-catalogue.md](research/plpgsql/trap-catalogue.md) 5, 9; [versions/README.md](versions/README.md).
- **D738 (2026-12-02, the owner): the players may report the fault,
  edit an existing function or procedure, or create a new one** (PL-Q2
  closed, creation included). Sealed checks judge behaviour, never the
  code's text. Now in: [research/plpgsql/usage-draft.md](research/plpgsql/usage-draft.md) 5.
- **D739 (2026-12-02, the owner, "Keep the test short and to the
  point"): v1.4's tests use the short traps only** (aging class S);
  tail and real-load traps stay in the catalogue, untested in v1.4
  (PL-Q1 closed). Now in: [research/plpgsql/trap-catalogue.md](research/plpgsql/trap-catalogue.md) intro, 8.
- **D885 (2026-12-02, the owner, "have the spec writer consolidate these
  new versions"): v1.4 is consolidated** into its master spec, access
  model and trap catalogue, on branch `v1.4-spec`, awaiting approval;
  the research record closes. Now in: [versions/v1.4/](versions/v1.4/README.md).
- **D886 (2026-12-02, the owner, "i'll bow to your recomendations"):
  the players' tool is plpgsql_check 2.11.1, not preloaded;** no
  plprofiler or pldebugger (PL-Q4; O336). Read with the options model:
  in every image, inert until created. Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 7.1, 5.2, 18.
- **D887 (2026-12-02, the owner, as recommended): the module's code
  lives in the existing domains and purposes,** landing only with the
  option through `module_material:` (PL-Q5; O336). Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 6.2, 6.3.
- **D888 (2026-12-02, the owner, as recommended): v1.4 uses v1.2's
  control panel `run-job` for short tests, and leaves the version traps
  to upgrade missions;** it needs no v1.2 engine (PL-Q6; O336). Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 13.
- **D756 (2026-12-02, the owner, as recommended): Fogbank's managed
  lists gain `track_functions` and plpgsql_check** (allowlist and
  preload); event-trigger traps self-hosted only. An amendment of
  [v1.1 master spec](versions/v1.1/master-spec.md) 7.4, 7.5 by v1.4,
  not applied on v1.1's branches (PL-Q7; O336). Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 9.
- **D757 (2026-12-02, the owner, as recommended): an exporter query for
  function statistics and subtransaction waits, and a Grafana panel;**
  the seeds keep the defaults, so the panel stays empty until players
  turn statistics on (PL-Q8; O336). Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 10.
- **D758 (2026-12-02, the owner, as recommended): the opt-in is a
  `postgres` brick option, `options: [plpgsql]`;** the module's faults
  declare `option_present: plpgsql` (PL-Q9; O336 closed with D886–D888, D756, D757).
  Now in: [v1.4 master spec](versions/v1.4/master-spec.md) 5.2.
- **D889 (2026-12-09, spec-writer, at `dev`'s merge into `v1.4-spec`,
  v1.3 built first by D851): v1.4 takes the `postgres` brick version
  after v1.3's 0.8.0 (0.9.0), adds to the managed mode's lists beside
  v1.3's without touching its log rules, and revises v1.3's access
  model;** the grounding re-read at `dev` `999183aa`. Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 7.1, 9, 16, 17;
  [v1.4 access model](versions/v1.4/access-model.md) header.
- **D890 (2026-12-09, spec-writer, same merge): v1.4 adds no move or
  move trap; a move of a database carrying the module meets v1.3's
  rows as they stand** (owners under `--no-owner`, event triggers,
  plpgsql_check as a preload library once allowlisted, triggers not
  firing for replicated rows, a move's restore as a restore drill).
  Replaces "v1.3 is unrelated". Now in: [v1.4 master spec](versions/v1.4/master-spec.md)
  13; [trap catalogue](versions/v1.4/trap-catalogue.md) intro, 5;
  [access model](versions/v1.4/access-model.md) 9.
- **D891 (2026-12-09, spec-writer, same merge): the game assistant in
  v1.4 reaches no database and its deny rules stay as they are;** it
  writes the SQL that reads the code and reads only what players show
  it, under its minimisation rules. The consolidation's "reads the code
  as the players do" contradicted its v0.7 stance (`psql` denied). Now
  in: [v1.4 master spec](versions/v1.4/master-spec.md) 3, 8.1, 12, 15,
  17 item 8; [access model](versions/v1.4/access-model.md) 1, 5, 9.
- **D892 (2026-12-09, spec-writer, after the independent review of
  v1.4's revision): a purpose's module material takes the purpose's
  per-part form,** `module_material: {plpgsql: {<part>: <file>}}`, SQL
  for a database part, module jobs for the runner, copied by the GM as
  the rest of its material; the database part's node's option governs.
  Purposes have no loader, so the domain form could not apply. Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 6.2, 6.3, 15, 16.
- **D900 (2026-12-09, the owner, "specs are approved"): v1.4 is
  approved,** its master spec, access model and trap catalogue,
  D885–D892 with them and master spec 18's three readings; the extra
  trap row offered with it (audit triggers on a logical-replication
  target's unpublished tables) is not taken. Read by the wave driver as
  settling O381 and O382 as recommended (D901, D902). Now in:
  [versions/v1.4/](versions/v1.4/README.md); [v1.4 master spec](versions/v1.4/master-spec.md) 18.
- **D901 (2026-12-09, the owner, with the approval, as recommended):
  the module's faults declare the existing `requires_option: plpgsql`;
  no `option_present` field** (supersedes that part of D758). Closes
  O381. Now in: [v1.4 master spec](versions/v1.4/master-spec.md) 5.2,
  11.2, 17 item 1, 18.
- **D902 (2026-12-09, the owner, with the approval, as recommended):
  plpgsql_check and the `plpgsql` option on engine 19 only;** the
  loader refuses the option on another engine, the 13 and 13-19 images
  carry no plpgsql_check. Closes O382. Now in:
  [v1.4 master spec](versions/v1.4/master-spec.md) 5.2, 7.1, 17 items 1, 2, 18.
- **D903 (2026-12-09, the wave driver, from the security-advisor's
  preflight): plpgsql_check is pinned at 2.12.1 if the trixie index
  carries it when the build installs it, else at 2.11.1-1.pgdg13+1,**
  found clear with no new package; 2.12.1 (a crash fix) was in PGDG's
  pool, not the index. 7.1's "newer than 19.0-1" was wrong: 19.0-1
  meets the dependency. Now in: [v1.4 master spec](versions/v1.4/master-spec.md) 7.1, 14.
- **D904 (2026-12-17, the owner): aldermoor-centre gains a seventeenth
  purpose, vet-noshow-calls, as the reference pipeline for an external
  data-governance course file.** It has no fault and is outside v1.3's
  scope. v1.3's release must be published from a commit that does not
  contain it. Now in: [purposes/vet-noshow-calls/gm.md](../purposes/vet-noshow-calls/gm.md);
  [aldermoor-centre's scenario.yaml](../scenarios/aldermoor-centre/scenario.yaml)
  `purposes:`.
- **D905 (2026-12-21, spec-writer for the wave driver, capture W1):
  what the spec left to the option, the loader and the player page is
  fixed.** `plpgsql` declared as `standby_build` is (brings nothing);
  its engine rule a loader table, not an option field (no format addition
  beyond `module_material:`); a domain's module file one `.sql`, refused
  with `databases:`, creating no role, run after the derivations and
  before the histories; module jobs only in the purpose's runner file;
  marked player-doc sections served from a rendered copy. Now in:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §1.1–§1.4.
- **D906 (2026-12-21, spec-writer for the wave driver, capture W1):
  the exporter's carrier is postgres_exporter's custom-query file,
  switched by `FUNCTION_STATS` (default off), drawn in two panels.**
  0.21.1 still lists `--extend.query-path` (deprecated), so no
  dependency is added and G3's chunk-4 part does not arise; two panels,
  as the series have three units. Now in:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §1.5.
- **D915 (2026-12-21, the owner): a version right after v1.4, provisionally
  v1.4.1, for a repeatable procedure to add supported versions of a
  brick's tool, reachable by the GM.** A procedure, not a one-off
  addition of PostgreSQL 15 and 17; for any brick, `bastion`, `api` and
  `scheduler` possibly excepted. Its design is not ruled (O386–O393).
  Now in: [versions/v1.4.1/](versions/v1.4.1/README.md).
- **D918 (2026-12-22, the owner): security does not limit added
  versions.** "security within the game isn't much of an issue: the game
  by itself isn't exposed to internet and is temporary." Reading: any
  version of any brick, web-front tools included (widens D836). Closes
  O387. Now in: [proof.md](versions/v1.4.1/proof.md#security-d918).
- **D919 (2026-12-22, the owner): contributing added versions comes
  later.** "maybe we should push request to gather new versions later."
  Reading: the record stays in the clone with a copy in the scenario, and
  can later be sent upstream (O396). Closes O388. **Reading replaced by
  D929.**
- **D920 (2026-12-22, the owner): v1.4.1 ships no new version, tools for
  PostgreSQL 13 excepted.** "we won't add new version in this setup
  except ... tooling adapted to pg13 if that's not already done." Closes
  O389; which bricks get a recipe is O394. Now in:
  [proof.md](versions/v1.4.1/proof.md#tools-on-postgresql-13).
- **D921 (2026-12-22, the owner): a tool that does not fit the database's
  version is never offered.** "if the tool isn't adaptable to the db
  version then it can't be proposed." Handwritten substitutes go to a
  later version (O395). Closes O390. Now in:
  [proof.md](versions/v1.4.1/proof.md#tools-against-databases-d921).
- **D922 (2026-12-22, the owner): the PL/pgSQL module on added versions,
  the cloud later.** "pl/sql yes, cloud ... in a later version. but
  expect cloud version to be selectable as well." Reading: from 13,
  widening D902; the formats leave room for the managed mode. Closes
  O391. Now in: [master spec](versions/v1.4.1/master-spec.md#2-scope).
- **D923 (2026-12-22, the owner): upgrade missions between added versions
  are allowed.** "of course they are allowed." Reading: between two
  servers and in place. Closes O392. Now in:
  [proof.md](versions/v1.4.1/proof.md#upgrades-between-added-versions-d923).
- **D924 (2026-12-22, the owner): the version is v1.4.1, and its goal is
  the streamlining.** "1.4.1: really the major objective for this version
  is to streamline 'adding a version' to a brick." Its scope is tested
  against that. Closes O393. Now in:
  [versions/v1.4.1/](versions/v1.4.1/README.md#the-goal-the-owner-d924).
- **D925 (2026-12-22, the owner: "otherwise agreed"): what passes before a
  hand-over on an added version.** The brick's own test at the addition,
  then the scenario's faults by the hand-over check every game runs; no
  catalogue run at each addition. Closes O386 (a). Now in:
  [proof.md](versions/v1.4.1/proof.md#three-levels).
- **D926 (2026-12-22, the owner: "otherwise agreed"): four bricks get a
  recipe in v1.4.1:** `postgres`, `postgres-exporter`, `pgwatch` and
  `prometheus`, the last as data only, to test the goal; the others give
  their reason. Closes O394 (a). Now in:
  [grounding.md](versions/v1.4.1/grounding.md#brick-by-brick).
- **D927 (2026-12-22, the owner: "otherwise agreed"): the readings of
  D918 to D923 are confirmed,** the PL/pgSQL module on 13 by name, which
  widens D902. Now in:
  [v1.4.1's page](versions/v1.4.1/README.md#the-owners-answers-2026-12-21-and-22).
- **D928 (2026-12-22, the owner): faults and tests work on every version
  unless a range says otherwise.** "Unless specify we will expect those to
  work for all, but add appropriate field in the scheme to handle that."
  The field is v1.2's `engines:`; how it is carried out is `(proposed)`.
  Now in: [ranges.md](versions/v1.4.1/ranges.md).
- **D929 (2026-12-22, the owner): an added version is filed in the brick,
  in the repository.** "when a new version is being added to our system,
  it get filed appropriately in the repos, and eventually pushed with a
  merge request"; ours "land in the dev". The restated model, nothing
  sent without the person's word: "yes that's exactly what i meant".
  Replaces D919's reading. Now in:
  [master spec](versions/v1.4.1/master-spec.md#4-a-version-in-the-brick).
- **D930 (2026-12-22, the owner: "otherwise i agree with your
  propositions"): the architect's ten recommendations,** in the form the
  reworked design gives them (releases compared, sources in the brick,
  one inspection script, ranges naming their tool, pins in one place, the
  loader's version code moved out, and the rest). Now in:
  [design.md](versions/v1.4.1/design.md#agreed-checked-against-the-new-model).
- **D931 (2026-12-22, coordinator): pgwatch 4.2 is used under D918's
  words, not by an acceptance of its own.** Its bundled libraries have
  known vulnerabilities and no fixed release reads 13. The owner was told
  and may object. Web interface off and asserted, no route, no port;
  review on 2027-06-01. Now in: [master spec](versions/v1.4.1/master-spec.md#9-postgresql-13s-tools).
- **D932 (2026-12-22, spec-writer; approved by the owner, D933): four
  working choices.** No brick version raise for a pure addition; a
  scenario names an added version's release; one commit into `dev`,
  completed by us; fully supported once a release tested it. Now in:
  [master spec](versions/v1.4.1/master-spec.md#16-settled-at-the-approval).
- **D933 (2026-12-22, the owner): v1.4.1's master spec and access model
  approved,** at `80f34f15`, D932's four choices included. "agreed with
  your recomendations. i approve the specs". Now in:
  [master spec](versions/v1.4.1/master-spec.md).
- **D934 (2026-12-22, the owner, as recommended; closes O397): PostgreSQL
  19 is pinned to an exact release.** Every machine builds the same 19; a
  minor update becomes a change made on purpose. Who notices and how it is
  applied: [master spec](versions/v1.4.1/master-spec.md#46-postgresql-19-is-pinned-and-updated-on-purpose).
- **D935 (2026-12-22, the owner): a new brick is accepted by `engine
  add`.** "i expect that when we add mysql or other tools, they'll be
  added to the engine add acceptable list". A recipe is what makes a brick
  accepted, so an outside tool's needs one; the guard's form is ours. Now
  in: [master spec](versions/v1.4.1/master-spec.md#47-a-new-brick-comes-with-its-recipe).
- **D936 (2026-12-22, spec-writer; approved by the owner, D937): six
  precisions made while planning,** among them how a tool blind
  on purpose is declared, `list --newer`, and an updated 19 staying "by
  release" until the next gate. Now in:
  [master spec](versions/v1.4.1/master-spec.md#16-settled-at-the-approval).
- **D937 (2026-12-22, the owner): v1.4.1's build plan approved,** with
  D936's six precisions: "approved." It clears G2. The next step is G1:
  v1.4 released, the branch merged on the owner's word, the plan re-read
  against `dev` as released. Now in:
  [build plan](versions/v1.4.1/build-plan.md#gates).
- **D938 (2026-12-22, the owner; closes O398): no written coding rules.**
  "we don't quite write code here, it's mostly documents", answering
  whether to leave them for v1.5. Read as: none wanted, and the question
  is not carried to v1.5.
