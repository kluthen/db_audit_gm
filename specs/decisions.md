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
owner's first answers on it; D625 to D643, Fogbank Cloud: placed in
v1.0, then made v1.1, its own version (D643), and its rulings;
D674 to D676, v1.0's release, the bastion's open access and the
game assistant's revision;
all archived with the next milestone, v1.0's, after the junior week.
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
