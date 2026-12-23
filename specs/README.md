# Spec tree — index and status

The living specification of db_audit_gm, and the only expression of its
intent (D1). To resume cold: read this page, then
[open-questions.md](open-questions.md); look up decisions in
[decisions.md](decisions.md) by ID only.

Phase: **v0.1 released** on 2026-10-21 and merged into `main`
(3c852e1); its working record is archived in
[archive/v0.1/](archive/v0.1/README.md) (master spec approved under the
owner's delegation to the lead, D44). **v0.2 released** on 2026-10-22: built from its [build plan](archive/v0.2/build-plan.md) (D99) in four waves, release gate passed, G10 and G11 cleared (D109), release notes in [versions/v0.2/README.md](versions/v0.2/README.md); merged into `main` (eedaa0d); its working record is archived in [archive/v0.2/](archive/v0.2/README.md). **v0.3 released** on 2026-10-30 and merged into `main` (cba7be3); its working record is archived in [archive/v0.3/](archive/v0.3/README.md). Its drafting opened on 2026-10-22 on branch `v0.3-spec`: the owner's rulings D114–D146, every question answered and the [review list](archive/v0.3/review-list.md) accepted; **consolidated** the same day into the [v0.3 master spec](versions/v0.3/master-spec.md) and its [access model](versions/v0.3/access-model.md), then revised after the independent review (REJECT, all seven blocking issues fixed, D151) and the owner's answers (D147–D150); **spec approved** on 2026-10-22 with the re-review's corrections (D152–D155); the eight drafts kept as the working record until the archive; the [build plan](archive/v0.3/build-plan.md) **approved** on 2026-10-22 (D156), with the owner's ruling that only a scenario with scheduler nodes ages (D157, D158) and the VPS rule (D159); wave 1 started on 2026-10-23, with the owner's confirmation of three readings (D160–D162); built in four waves; **release gate passed** on 2026-10-30 on `v0.3-w4` (items 1 to 15, G9 and G10 cleared), release notes in [versions/v0.3/README.md](versions/v0.3/README.md#release-notes). **v0.4 released** on 2026-11-03: built from its [build plan](archive/v0.4/build-plan.md) (D216) in four waves, release gate passed on `v0.4-w4`, G11 cleared and the smoke run's end-of-run checks left a known limit (D313), its two-host runs, rehearsal, stance check-list and long-running tests moved to v1.0 gating (D311, D312), release notes in [versions/v0.4/README.md](versions/v0.4/README.md#release-notes); merged into `main`; its working record is archived in [archive/v0.4/](archive/v0.4/README.md). **v0.5 released** on 2026-11-14: its [master spec](versions/v0.5/master-spec.md) and [access model](versions/v0.5/access-model.md) approved on 2026-11-03 (D339, D340); built from its [build plan](archive/v0.5/build-plan.md) (D342) in five waves and 38 chunks, short tests only (D314); release gate passed on 2026-11-13, the whole clinic deployed once on armenelos plus the VPS (G13), G15 cleared by the owner (D475), G13's findings 1 and 4 known limits (D476, O269, O270), release notes in [versions/v0.5/README.md](versions/v0.5/README.md#release-notes); merged into `main` (`a56e5ac`); its build plan, decisions and resolved questions are archived in [archive/v0.5/](archive/v0.5/README.md). **v0.6 released** on 2026-11-20: its [master spec](versions/v0.6/master-spec.md) and [access model](versions/v0.6/access-model.md) approved on 2026-11-16 (D517); built from its [build plan](archive/v0.6/build-plan.md) (D518) in four waves and 22 chunks, short tests only, PostgreSQL 19 everywhere (D587); release gate passed on 2026-11-20, G11 cleared by the owner (D599–D601), release notes in [versions/v0.6/README.md](versions/v0.6/README.md#release-notes); merged into `main` (`fceda75`); its build plan, two drafts, decisions and resolved questions are archived in [archive/v0.6/](archive/v0.6/README.md). **v0.7 released** on 2026-11-22: its [master spec](versions/v0.7/master-spec.md) and [access model](versions/v0.7/access-model.md) approved on 2026-11-19 (D574); built from its [build plan](archive/v0.7/build-plan.md) in four waves and ten chunks, `dev` created at the switch; release gate passed on `v0.7-rg` with the owner's rulings D612–D615, OpenCode's live rerun deferred (D614, O305), release notes in [versions/v0.7/README.md](versions/v0.7/README.md#release-notes); merged into `dev` (`8877a20`); the first `publish-main` run, from `dev` `1463c44` on the owner's word, made `main` `530ca24`, the first game-mode `main`, pushed to origin (D616); its build plan, three drafts, decisions and resolved questions are archived in [archive/v0.7/](archive/v0.7/README.md). **v1.0 released** on 2026-11-24 on the owner's word, with no master spec, build plan or gate of its own: the tag `v1.0` on `main` `2a310a4`, published from `dev` `1dae627`, v0.1 to v0.7 plus the bastion's open access, `bastion` 0.8.0 (D675), and the game assistant's direct reads and quieter coaching (D676); its gating list and the junior week's unjudged rows carried to v1.1's release gate (D674), then dropped on 2026-12-07 (D838); its working record is archived in [archive/v1.0/](archive/v1.0/README.md); [release notes](versions/v1.0/README.md#release-notes). v0.4's history: recast on 2026-10-28 as purposes, "bricks of why and bits of hows" (D190), with a first cut of data governance (D191); business domains set for v0.5 the same day, the shop first, in v0.4 (D192). On 2026-10-29, after v0.3's release-gate aged run passed, aged runs made a one-off check, none planned before v1.0 (D193). On 2026-10-30 v0.4 was worked into draft documents: no other engine (D194), no mail sink (D195); the owner's veterinary clinic placed in v0.5 (D196); then the owner ruled: four purposes, one a pushed obligation (D197), the reporting database an instance of its own (D198), realistic cadences under real time (D199), the release gate's purpose cycle (D200); then the owner's technology direction: several PostgreSQL instances, data moved mainly by Python transformer scripts the scheduler runs, `postgres_fdw` one method among others (D202), `scheduler` 0.2.0 (D203), nodes sized by role (D204); and, after v1.0, a fictional cloud provider (D205); then jobs on a database node, `pg_cron` and a cron daemon in `postgres` 0.4.0, systemd timers later (D206); the placement guideline (D207); the first scenario given a crontab fault (D208) and a real out-of-memory incident (D209). On the owner's word that v0.4 was ready, its **master spec was drafted** the same day, [master-spec.md](versions/v0.4/master-spec.md) with its [access model](versions/v0.4/access-model.md): every draft proposal carried as written for review in context (its "Owner review" list, A1–A13), with the consolidation's corrections (B1–B15) and two new questions (O132, O133), which the owner ruled the same day: the agency's database report-only by the story alone, no brick policy (D211); the scenario's ten faults only (D212); f10 calibrated early on armenelos (D213); the gateway's lost acknowledgements (D214). The **master spec and access model were approved** the same day, every owner-review item as written, the list removed, closing O104, O108, O115–O117, O119, O122, O124, O125 and O111's v0.4 part (D215); its [build plan](archive/v0.4/build-plan.md) was drafted and **approved** the same day, κ = 3, with the owner's rulings on the judged moment before the hand-over and on f10's measurement without swap (D216–D218). Conventions:
settled items are stated as fact, tentative ones are tagged `(proposed)`,
and every open point cites an `O` ID. Every `(proposed)` item awaits the
owner's confirmation; the register lists the ones with real alternatives.

## Documents

| Document | Purpose | Status |
|---|---|---|
| [concept.md](concept.md) | Purpose, actors, vocabulary, scope, versions, prior art | draft v17 (v0.7: the game assistant among the actors) |
| [versions/](versions/README.md) | The roadmap: v0.1 to v0.7, v1.0 and beyond, one page per version; v0.1's [master spec](versions/v0.1/master-spec.md), [access model](versions/v0.1/access-model.md) and [wave log](versions/v0.1/wave-log.md) | v0.1 released and archived; v0.2 released 2026-10-22 and archived: [master spec](versions/v0.2/master-spec.md), [access model](versions/v0.2/access-model.md), [wave log](versions/v0.2/wave-log.md), build plan archived; v0.3 to v0.7 released and archived (below); v1.0 released 2026-11-24 (D674–D676), its gating carried to v1.1's release gate, then dropped on 2026-12-07 (D838; O305, O306, O310–O312 closed), archived 2026-12-23 ([archive/v1.0/](archive/v1.0/README.md)) with its [junior-week gating plan](archive/v1.0/gating-junior-week.md) (D621–D624), dropped with it; [v1.1](versions/v1.1/README.md) (Fogbank Cloud) approved 2026-11-24 (D678), released 2026-12-07 with v1.2 and archived ([archive/v1.1/](archive/v1.1/README.md)); [v1.2](versions/v1.2/README.md) (engines, the players' control panel, change missions) approved 2026-11-24 (D670), built after v1.1, its build plan written and approved 2026-12-03 (D766–D773; wave 1 started the same day, capture W1 in its [interfaces](versions/v1.2/panel-interfaces.md) (D774–D778), chunk 1's deviations recorded (D779–D782; O359–O361 open), chunk 3's (D783–D788; O362, O363 open); O354 closed; wave 1 merged; wave 2's preflight, capture W2 (D789–D793; O364 open), wave 2 run 4, 6, 7, 5 (D790); wave 2 merged; wave 3's preflight, capture W3 (D795–D798; O366 open), wave 3 run 8, 10, 12, 11, 9; chunk 8's engine-13 blockers settled (D799–D801); chunks 8 and 10's deviations recorded (D802–D804); wave 3 merged (D805–D814); wave 4's preflight, capture W4 (D815–D819); chunk 18 inserted, O365 and O369 closed, a joint release test with v1.1 drafted (D820–D825; O370, O371 open); wave 4's chunks as built recorded, plan v17 (D826–D830; O372 open); at wave 4's gate, the assistant's version reading kept to v0.7's trust line, plan v18 (D831); after wave 4's merge the owner approved the joint release test, ruled one release tagged `v1.1` and `v1.2` (a failing half holding both), kept the cutover delays, named the release gate's rebuild the OpenSSL fix and accepted the risk of an engine or tool run old or end-of-life on purpose, within limits, plan v19 (D832–D836; O370–O372 closed); the joint release test run on `v1.2-rg` 2026-12-05/06, its findings O373 (the owner's) and O374–O379 (later), release notes drafted on [v1.2's](versions/v1.2/README.md#release-notes) and [v1.1's](versions/v1.1/README.md#release-notes) pages for the owner (2026-12-06); released with v1.1 on 2026-12-07, `main` 60bad1f8; after the release, O373 settled: a change's window counts from the planned hand-over, built since on `dev` (D839)); working record archived in [archive/v1.2/](archive/v1.2/README.md), the build plan left in place (D644–D673, D677; O326–O328 closed), its overlaps with v1.1 settled and its documents amended (D679), from the closed research [research/versions-migrations/](research/versions-migrations/README.md) |
| [versions/v0.3/](versions/v0.3/README.md) | v0.3's page and release notes, [master spec](versions/v0.3/master-spec.md), [access model](versions/v0.3/access-model.md) and [wave log](versions/v0.3/wave-log.md) | released 2026-10-30, merged into `main` (cba7be3); spec approved 2026-10-22 (D154), amended by D157 and D158; built from the [build plan](archive/v0.3/build-plan.md) v15 (D156); release gate passed, items 1 to 15, G9 and G10 cleared; [release notes](versions/v0.3/README.md#release-notes); the build plan, the eight drafts and the review list archived in [archive/v0.3/](archive/v0.3/README.md); page draft v11 |
| [versions/v0.4/](versions/v0.4/README.md) | v0.4's page and release notes, [master spec](versions/v0.4/master-spec.md), [access model](versions/v0.4/access-model.md) and [wave log](versions/v0.4/wave-log.md); four drafts kept: [purpose catalogue](versions/v0.4/purpose-catalogue.md), [shop domain](versions/v0.4/shop-domain.md), [governance](versions/v0.4/governance.md), [candidate faults](versions/v0.4/candidate-faults.md) | released 2026-11-03, merged into `main` (56b7471); spec approved 2026-10-30 (D215), amended through the build (its status note); built from the [build plan](archive/v0.4/build-plan.md) v16 (D216); release gate passed 2026-11-03, G11 cleared, the smoke run's end-of-run checks a known limit (D313); the two-host runs, the rehearsal, the stance check-list and the long-running tests moved to [v1.0 gating](versions/README.md#v10-gating) (D311, D312); [release notes](versions/v0.4/README.md#release-notes); the build plan and four drafts archived in [archive/v0.4/](archive/v0.4/README.md); page v13 |
| [versions/v0.5/](versions/v0.5/README.md) | v0.5's page and release notes, centred on domain definition and the veterinary clinic (D233); its [master spec](versions/v0.5/master-spec.md), [access model](versions/v0.5/access-model.md) and [wave log](versions/v0.5/wave-log.md); the approved [domain procedure](versions/v0.5/domain-procedure.md) and the six domain documents ([`vet-core`](versions/v0.5/vet-core-domain.md), [`vet-lab`](versions/v0.5/vet-lab-domain.md), [`vet-scheduling`](versions/v0.5/vet-scheduling-domain.md), [`vet-housing`](versions/v0.5/vet-housing-domain.md), [`vet-machinery`](versions/v0.5/vet-machinery-domain.md), [`vet-portal`](versions/v0.5/vet-portal-domain.md)); the drafts kept: [purposes](versions/v0.5/clinic-purposes.md), [traps](versions/v0.5/clinic-traps.md), [test selection](versions/v0.5/clinic-test-selection.md), [capacity](versions/v0.5/clinic-capacity.md), [data register](versions/v0.5/data-register-handout.md), [producer profiles](versions/v0.5/producer-profiles.md), [third parties](versions/v0.5/third-parties.md), [one centre](versions/v0.5/one-centre.md), [cold storage](versions/v0.5/cold-storage.md), [replication](versions/v0.5/replication.md), [brick options review](versions/v0.5/brick-options-review.md) | released 2026-11-14, merged into `main` (`a56e5ac`); spec approved 2026-11-03 (D339, D340), amended through the build (its status note), last by D474; built from the [build plan](archive/v0.5/build-plan.md) v21 (D342) in five waves and 38 chunks, short tests only (D314); release gate passed 2026-11-13, the whole clinic deployed once on armenelos plus the VPS (G13), G15 cleared (D475); known limits named, G13's findings 1 and 4 among them (D476; O269, O270), the long-running checks [v1.0 gating](versions/README.md#v10-gating); [release notes](versions/v0.5/README.md#release-notes); the build plan, decisions and resolved questions archived in [archive/v0.5/](archive/v0.5/README.md); page v2 |
| [versions/v0.6/](versions/v0.6/README.md) | v0.6's page and release notes: one game's web front and its home page, the documentation website, general-use tooling, the network overview handout, fake aging, a second aging mode; its [master spec](versions/v0.6/master-spec.md), [access model](versions/v0.6/access-model.md) (a delta on v0.5's) and [wave log](versions/v0.6/wave-log.md) | released 2026-11-20, merged into `main` (`fceda75`); drafting opened 2026-11-13 (D480–D486); spec consolidated and approved 2026-11-16 (D514–D517), amended through the build (its status note); built from the [build plan](archive/v0.6/build-plan.md) v21 (D518) in four waves and 22 chunks, short tests only, PostgreSQL 19 everywhere (D587); release gate passed 2026-11-20, G11 cleared (D599), OpenSSL's CVEs open and nginx's matches ignored (D600), wave 4's items ruled, O298 and O299 open until done, ISS-009 in v0.7 (D601); the long-running checks [v1.0 gating](versions/README.md#v10-gating); O251 and O269 closed once built (D602); [release notes](versions/v0.6/README.md#release-notes); the build plan, the two drafts, the decisions and the resolved questions archived in [archive/v0.6/](archive/v0.6/README.md); page v13 |
| [gm-stance.md](gm-stance.md) | How the GM behaves and speaks: setup questions (whether the initiator plays, from v0.6), issues, report-only interaction, no reveals, stop only, restarts, the two aging modes and never speaking of the aging in play, no events outside the schedule, final answer, the feedback in two parts, future ideas; from v0.7 the GM an agent, the game assistant beside it | draft v17 (v1.0: the assistant's revision, D676) |
| [scenario-lifecycle.md](scenario-lifecycle.md) | The game from setup to teardown: setup inputs, scenario, local implementation, deploy, aging (real time from v0.3; fake aging beside it from v0.6, D489), hand-over (the handouts static, which may be wrong, English; from v1.0 no password, the home's Access section, D675), end of the game | draft v15 |
| [formats.md](formats.md) | What a scenario folder, a brick (with its companion material and GM documentation) and a fault definition must contain; versions and pins; the local implementation; the skills and templates; where a job runs (D207); from v0.4, the purpose, the domain, governance and the new fields; a test-only brick change bumps nothing (D229); an outbound flow's `fields` are its outbox's payload keys (D231); `separation: instance` refused with `locations: any` (D253); a `state` fault's `seed_changes` (D254); from v0.5, the domain format, composing domains, the data register and the purpose format's extensions (D338, closing O111); a domain's producer folders per node (D344), the `api` node's `api.yaml` (D345), the `api` role (D349); wave 2's format items as built (D364): loading a composed domain from the catalogue (the database convention and `:"DBNAME"`, `load_epoch`, a core's `keys.sql`, a partner's `data.sql`, `coherence.yaml`, a check reading `partners` on its node, D383), the `partners/` catalogue folder, the owners' traffic in `producers/partners/owners/` (D369); the merge's scenario layer `compose/<node>/` in the layout | draft v42, v0.6's format items at its consolidation (v34), a `seed_changes` item's declared `lines:` from wave 1 (v35, D521), waves 1 and 2's forms as built (v36, D534: the true overview's form, `service-times.yaml` and `wal-rate.yaml`, a fake game's records, the status file, the brick pages), v0.7's consolidation (v37: the agents, the GM's skills, `tools/play`, the game branch), `suppressed_by` from the hiding instance's planting (v38, D543) and wave 3's forms as built (v39, D580–D583: the history import, the record's `history`, `history_import`, the seam's findings, a fake game's restart, `# measured:` comments, a signature's optional parameters, the exporter's reach, the `**Fake aging.**` note, the calibration files) and the owner's ruling on O292 (v40, D585: a `gauge_before` adds its `value` to the drawn level) and wave 4's forms as built (v41, D597: the short fake game's record and the "Fake aging" section's sources, the fill's `fill_transactions`, the exporter 0.21.1's reach) and ISS-009's fix (v42, D619, D620: the scenario document's reads beyond the scenario and the answer key, the fifth exception's files, the derived Weekdays row, the measured figures from the folder listing) and v1.0's release (v43, D675: `bastion` 0.8.0, no password) (the network overview, `admitted:`, `aging.fake`, `history:`, the restart record, `base:`, two loader refusals); amended in v0.5's build (v32: wave 4's format items as built, G18; v33: wave 5's, G19) |
| [bricks-and-faults.md](bricks-and-faults.md) | Catalog, v0.2's monitoring bricks, per-brick checks, proportionate tooling, solvability probe, fault interactions and families, difficulty, future backup-tooling faults | draft v11 |
| [versions/v0.7/](versions/v0.7/README.md) | v0.7's page and release notes: the game assistant, a player-side helper with the player's access and no background, a coach (D545–D554); the GM and the assistant as agents for Claude Code and OpenCode, the assistant with web access (D559–D561, D563); the repository's game mode, the GM's memory kept clean (D555–D557); its [master spec](versions/v0.7/master-spec.md), [access model](versions/v0.7/access-model.md) (a delta on v0.6's) and [wave log](versions/v0.7/wave-log.md) | released 2026-11-22: `main` `530ca24`, the first game-mode `main`, published from `dev` `1463c44` and pushed (D616); release gate passed 2026-11-21 on `v0.7-rg`, merged into `dev` (`8877a20`); drafting opened 2026-11-19 (D549); game assistant draft v4, agents draft v3, game mode draft v3; every pending proposal accepted and `main` made the game branch (D564–D571); the drafts' review (REJECT, ten findings) closed (D572); **consolidated** 2026-11-19 into the [master spec](versions/v0.7/master-spec.md) and [access model](versions/v0.7/access-model.md) (D573), formats.md v37, gm-stance.md v16, planes-and-access.md v20, concept.md v17; [build plan](archive/v0.7/build-plan.md) v1 (three waves, wave 1 buildable now); **approved** 2026-11-19 with the build plan (D574), `main`'s history settled (D575); plan v3 in wave 1: chunk 9 inserted in wave 2 for the carried GM docs' links into `specs/` (D576), `SECURITY_TODO.md` dev-only, the master spec amended (D577); built in four waves, the master spec and access model amended in waves (D604, D607–D611); at the release gate (plan v8): O291 closed, the notes suffice (D612), O299 done, the grid refreshed (D613), OpenCode's live rerun of 7.7 deferred, the gate's rerun live in Claude Code only, DoD item 4 met by a dated note (D614, O305 open), master spec 10's Claude Code load check the headless `claude -p --agent` run (D615); [release notes](versions/v0.7/README.md#release-notes); the build plan (v8), the three drafts, the decisions and the resolved questions archived in [archive/v0.7/](archive/v0.7/README.md); ISS-009 retargeted to v0.8 (D617), then fixed on 2026-11-22 before the junior week, its remaining gaps ISS-010 for v0.8 (D618–D620); page draft v5 |
| [versions/v1.0/](versions/v1.0/README.md) | v1.0's page: the first release, its release notes and its access at the release; the junior week's [raw notes](versions/v1.0/junior-week-notes.md) | released 2026-11-24 (D674), archived in [archive/v1.0/](archive/v1.0/README.md); the notes not parsed yet, so live |
| [versions/v1.1/](versions/v1.1/README.md) | v1.1's page: Fogbank Cloud, the fictional cloud provider; its [master spec](versions/v1.1/master-spec.md), [access model](versions/v1.1/access-model.md) (a delta on the model in force at v1.0's release) and [build plan](versions/v1.1/build-plan.md); its four drafts (provider, managed database, console and budget, formats and faults) archived; the build's [interfaces](versions/v1.1/fogbank-interfaces.md) (captures W2, W3, W4); the example scenario `skerrow-ferries-cloud`, drafted here and moved to `scenarios/` by chunk 11 | **released 2026-12-07** with v1.2: `main` `60bad1f8`, tag `v1.1`, published from `dev` `5c698b7a` and pushed ([release notes](versions/v1.1/README.md#release-notes)); working record archived in [archive/v1.1/](archive/v1.1/README.md), the build plan left in place; master spec, access model and plan approved 2026-11-24 (D625–D643, D678); wave 1 started 2026-11-24; amended in wave 1: generic request machinery (D680), the exposure class (D681), G4's decisions (D682–D684), the console on the open front (D685), the example's forecast (D687); chunk 3's findings (D688–D694, O330 closed); capture W2 recorded 2026-11-25 (D699–D702); wave 2's notes (D704–D710); the GM's requests in the players' form (D712, O331 closed); capture W3, a provider fault's sealed check (D714–D717); wave 3's notes, servers with no swap and chunk 12 inserted (D718–D723), the swap's mechanism (D724); after wave 3: `dev` pushed too (D726), the request limits a game option, chunk 13 inserted into wave 4 (D727, D728), capture W4 (D729); chunk 11's differences settled (D730, D731; O335 open, after v1.1), the example's measured figures at wave 4's gate (D732), chunk 10's template lines (D733); G5's second attempt (D751–D755; O354, after v1.1, closed by v1.2's D773); G5's third attempt triaged, G5 cleared (D760–D765; O355 open, after v1.1, ISS-013); plan v17 |
| [versions/v1.3/](versions/v1.3/README.md) | v1.3's page: provider moves, between self-managed PostgreSQL and Fogbank's managed database, either way; its [master spec](versions/v1.3/master-spec.md), [access model](versions/v1.3/access-model.md) (a delta on v1.2's) and [trap catalogue](versions/v1.3/trap-catalogue.md); from the closed research [research/provider-moves/](research/provider-moves/README.md) | opened and consolidated 2026-12-08 on the owner's ruling (D840–D852) and the prototype's mitigations (D853, O380 closed), revised after an independent review (D855), approved under the owner's delegation (D856, D857); its [build plan](archive/v1.3/build-plan.md) approved under the owner's delegation (D858), built in three waves; release gate passed; **released 2026-12-20**: `main` `0d35d0df`, tag `v1.3`, published from `dev` `bd4abfe8` and pushed; [release notes](versions/v1.3/README.md#release-notes); working record archived in [archive/v1.3/](archive/v1.3/README.md) |
| [versions/v1.4/](versions/v1.4/README.md) | v1.4's page: the PL/pgSQL module; its [master spec](versions/v1.4/master-spec.md), [access model](versions/v1.4/access-model.md) (a delta on v1.3's) and [trap catalogue](versions/v1.4/trap-catalogue.md) | consolidated 2026-12-02 on the owner's word (D885): an optional module, `options: [plpgsql]` (D736, D758), trusted languages only (D737), players report, edit or create code (D738), short traps tested only (D739), plpgsql_check in the image (D886), code in the existing domains (D887), v1.2's run-now (D888), Fogbank's lists amended (D756), the exporter query and panel (D757); O336 closed; revised 2026-12-09 for v1.3 as built, which builds first (D851): the brick version after 0.8.0 (D889), moves meeting the module (D890), the assistant reaching no database (D891), a purpose's module material per part (D892, after review); approved by the owner 2026-12-09 (D900), O381 and O382 settled as recommended (D901: `requires_option`; D902: engine 19 only); plpgsql_check's pin (D903); its [build plan](archive/v1.4/build-plan.md) approved 2026-12-21, built in three waves; release gate passed; **released 2026-12-23**: `main` `30ba0add`, tag `v1.4`, published from `dev` `6b0048f3` and pushed; [release notes](versions/v1.4/README.md#release-notes); working record archived in [archive/v1.4/](archive/v1.4/README.md) (D945) |
| [versions/v1.4.1/](versions/v1.4.1/README.md) | v1.4.1's page: a procedure to add a version of a brick's tool, reachable by the GM; its [master spec](versions/v1.4.1/master-spec.md) and [access model](versions/v1.4.1/access-model.md), the architect's [design](versions/v1.4.1/design.md) and [map](versions/v1.4.1/map.md), [proof](versions/v1.4.1/proof.md), [version ranges](versions/v1.4.1/ranges.md), [grounding](versions/v1.4.1/grounding.md), [build plan](versions/v1.4.1/build-plan.md), [interfaces](versions/v1.4.1/interfaces.md) | master spec and build plan approved 2026-12-22 (D933, D937); merged into `dev` 2026-12-23, v1.4 being released, and the plan re-read against it (D948); wave 1 started, its capture recorded (D949–D951); O402 for the owner before wave 4's gate |
| [versions/v1.5/](versions/v1.5/README.md) | v1.5's page: data pipelines around PostgreSQL, dbt, Kafka and Debezium CDC, TimescaleDB; its [master spec](versions/v1.5/master-spec.md), [access model](versions/v1.5/access-model.md) and [trap catalogues](versions/v1.5/trap-catalogues.md) | consolidated 2026-12-02 (D740, D745, D747–D750), approved and merged into `dev` 2026-12-23 (D946); no build plan yet, O400 and O401 first; builds after v1.4.1 |
| [versions/v1.6/](versions/v1.6/README.md) | v1.6's page: other engines beside PostgreSQL, MySQL in coexistence (migrations both ways, recommendation missions) and ClickHouse; its [master spec](versions/v1.6/master-spec.md), [access model](versions/v1.6/access-model.md) and [trap catalogues](versions/v1.6/trap-catalogues.md) | consolidated 2026-12-02 (D740–D746, D750), approved and merged into `dev` 2026-12-23 (D946, O352 and O353 closed); no build plan yet |
| [research/v1.5-engines/](research/v1.5-engines/README.md) | Research for v1.5 and v1.6 (D735): MySQL, TimescaleDB, ClickHouse, Kafka and Debezium, dbt, with a sourced report verbatim | closed 2026-12-02, consolidated into v1.5 and v1.6; O337–O353 closed (D740–D750, D946) |
| [research/plpgsql/](research/plpgsql/README.md) | Research for v1.4 (D734): server-side code in the customer's systems, its usage and a trap catalogue, two sourced reports verbatim | closed 2026-12-02, consolidated into v1.4 (D885); PL-Q1–PL-Q9 answered (D736–D739, D886–D888, D756–D758) |
| [../references/grille-audit-pg.md](../references/grille-audit-pg.md) | The owner's PostgreSQL audit grid, a verbatim copy (French), informative only (D558); moved from `specs/references/` to the clone's root by v0.7's build ([master spec](versions/v0.7/master-spec.md#615-the-audit-grid) 6.15) | reference |
| [planes-and-access.md](planes-and-access.md) | Bastion-only rule (the bastion publishes the web interfaces), planes, the GM session, trust, write policies, the scheduler nodes, the customer's data policy kept apart from the game's access, hardening, validators; from v0.7 the game assistant on the player's side, two trust lines; from v1.0 the bastion's open access (D675), its reach accepted (D686); from v1.1 Fogbank Cloud's access, in brief (the [v1.1 access model](versions/v1.1/access-model.md) states it), the console on the open front, the handler as `www-data` (D683–D685) | draft v24 |
| [platform.md](platform.md) | Hosting, resources and nerfing, scenario content delivery, portability, Swarm facts and pitfalls, the shared VPS | draft v19 |
| [open-questions.md](open-questions.md) | Open-questions register | live |
| [decisions.md](decisions.md) | Decisions log: every entry through D615 archived but D601, one file per range, mapped in each milestone's README (D1–D54 with v0.1, D55–D106 with v0.2, D108–D112 and D114–D189 with v0.3, D190–D313's v0.4 entries with v0.4, D107, D113 and D192–D476's v0.5 entries with v0.5, D480–D544, D548, D578–D600 and D602 with v0.6, D545–D547, D549–D577 and D603–D615 with v0.7), then v1.0's to v1.4's, D616 to D944, with their versions (the ranges are in the log's header); live: D601, until O298 is done (O299 done, D613; ISS-009 resolved, D618), D726 (`dev` pushed too, on the owner's word), D851 (the build order, until v1.5 is built), D735, D740 to D750 and D759 (v1.5 and v1.6), D904, D915 and D918 to D938 (v1.4.1), D945 (v1.4's release), D946 (v1.5 and v1.6 approved), D947 (the archive of v1.0 to v1.3) and D948 (v1.4.1's plan re-read); take the next number from `doc-ids` | live |
| [archive/](archive/README.md) | Closed milestones' working records, kept verbatim: v0.1's to v0.7's build plans, v0.3's drafts and review list, four of v0.4's drafts, v0.6's two drafts, v0.7's three drafts, v1.0's junior-week gating plan, v1.1's four drafts, v1.3's and v1.4's build plans (v1.1's and v1.2's left in place), the released versions' decisions but D601, D726 and D851, resolved questions | archive |

History: the tree was seeded on 2026-10-20 from the owner's pre-spec notes,
which are no longer a reference (D1).

Tree shape (D3): actors are a section of [concept.md](concept.md)
("Actors") rather than a personas document, since there is no interface
to design; who reaches what is a game mechanic, stated in
[planes-and-access.md](planes-and-access.md), which feeds each version's
access model.

## Status snapshot — what is settled

- Purpose: live audit-and-fix practice on a complex data stack; an
  exercise, not a CTF; players are expected to follow the rules.
- The GM is an agent in a Claude Code or opencode session. The teacher only
  gives inputs at the start; anyone may ask the GM to stop the game; a
  student may play alone with the GM designing the exercise (D6).
- GM stance: no reveals before the final answer; no action on request but
  stopping; issues carry an expected resolution (report, fix, improve); an
  explicit final answer; positive teacher-style feedback (D9, D13;
  [gm-stance.md](gm-stance.md)).
- One game, one report; who sits behind it is not the project's concern
  (D8).
- v0.1 settles the GM stance on one simple scenario: a static PostgreSQL
  database investigated for defects in itself and its configuration; no
  load producer, no monitoring; the report is the players' only interaction
  with the GM; no hints, resets or extra time (D4, D14, D15, D17–D19).
  v1.0: producer -> database -> transformation -> database -> consumer,
  with monitoring and the bastion (D4).
- Swarm is the starting platform; Kubernetes portability is a requirement;
  multi-host swarms use Linux hosts only. The GM uses an existing swarm or
  sets one up (or guides the user), and reaches hosts over SSH (D12, D22,
  D26, D27).
- The only required setup input is the playground: the swarm, its hosts and
  the capacity available (CPU, RAM, disk). Topology, story, data schema and
  the like are optional and may be sketched or left out; the GM fills the
  blanks and sizes the setup to fit (D7, D16).
- Scenario content: generic brick images, scenario files as Swarm configs
  seeded once into pinned volumes, state faults planted by the GM (D11).
- Scenario format, brick and fault definitions are specified in
  [formats.md](formats.md) and will be enforced by one skill plus templates
  (D5). A scenario is a self-sufficient folder, the source of truth: with
  the full repository and the GM's skills it is enough to start the
  exercise, and it records the host
  topology it was designed for. Its readable scenario document follows the
  GM's own template and carries a prominent "do not read" warning, nothing
  heavier (D13, D20, D23). To deploy, the GM generates a local
  implementation fitting the scenario to the real playground, or says the
  capacity is insufficient (D23). Initial versions of the skills and
  templates are in v0.1 and expected to evolve (D21). From v0.2 every
  brick's GM documentation has required sections, placement and wiring
  among them, and the format skill refuses a brick without them (D56).
- Versions: any change to a brick bumps its version, documentation
  included (`postgres` and `bastion` are at 0.1.1, released; their v0.2
  changes take 0.2.0, new bricks start at 0.1.0); faults and scenarios
  never bump; a fault's `applies_to` alone says which faults a brick
  hosts, listing versions one by one, catalog faults only in its GM
  documentation; changes to an unreleased brick version fold into it
  (D57–D62, D72, D75, D86).
- Players reach everything through the bastion only; read access to every
  node, write access on some; limited `sudo` wrappers, so no
  `no-new-privileges` where they are needed (D25).
- Shared bricks and faults live in the catalog, referenced by id and pinned
  version; scenario-only ones may live in the scenario folder (D24).
  Machine checks are per brick, shipped as companion material (D28).
- Validators may be red from the start; they are not monitoring tools; an
  unfixable red validator is a defect to report (D10).
- Every scenario fits the playground's CPU, memory and disk; databases are
  nerfed;
  schemas simple, tables small; sessions up to 4 hours.
- Roadmap (D47, D71): v0.2 monitoring, v0.3 producers and consumers,
  v0.4 purposes (side usage and transformations, recast by D190) with a
  first cut of data governance (D191) and the shop as the first business
  domain, v0.5 domain definition with the veterinary clinic as its
  worked example (D192, D233), v0.6 the bastion as the players' main
  activity point, one game's web front with a home page (D233, D480),
  then v1.0; beyond v1.0,
  other databases and tools, customer role-play and hints (D48), a
  fictional cloud provider with capacity management and a console (D205),
  built as v1.1, Fogbank Cloud, once v1.0 is released (D625, D643;
  [v1.1's page](versions/v1.1/README.md)). Gaps and
  risks: O48, O49, O52–O54 (O46 resolved by D128, O121 by D200, O47 by
  D248). Brick options are a v0.5
  topic, for `postgres` only unless a clinic part calls for another
  brick; v0.2 stays as built (D107, D262; O79).
- Release gates (D193, 2026-10-29): an aged run, a full aging to the
  hand-over then a play-through, is a one-off check, not a standing
  gate item; v0.3's gate ran one and it passed, none is planned before
  v1.0, and v1.0's gate decides its own. Later gates rely on the smoke
  tests, the rehearsal and the timer-fired early check; v0.4's adds
  every purpose fault's full cycle in a smoke run and names what no gate
  shows as known limits (D200; [versions/](versions/README.md#release-gates)).
  On 2026-11-03 v0.4's two-host runs, rehearsal and stance check-list
  became v1.0 gating, run once before the v1.0 tag, with no full-game
  testing until then (D311), then its long-running tests (D312) and its
  smoke run's unreached end-of-run checks (D313;
  [v1.0 gating](versions/README.md#v10-gating)). v0.4 released on
  2026-11-03.
- v0.2, ruled on 2026-10-21 (D63–D70): the owner's `bluebox-lab` is the
  reference and per-node health the gap; free tools, one brick per need,
  chosen by footprint; monitoring optional and tooling proportionate, with
  under-tooling or overkill a finding but no fault kind; a health daemon
  script on every node, no Docker socket; Prometheus, `postgres_exporter`,
  Grafana with its alerting, PostgreSQL file logs read by pgBadger, no log
  aggregator; no load; the bastion publishes the web interfaces. Other
  tools and hand-made scripts in v0.5 (D70), as far as the clinic's
  setting needs them: pgwatch, pgCluu and Nagios-style health tools
  (D238); the rest sorted by D233.
- v0.2, ruled on the draft v2 (D72–D87): the node-health script and its
  s6 service mounted into each node as configs at deploy, on every node
  when there is a metrics store; every new brick a full node of its own;
  a web front on the bastion, with one per-game tools password; one new
  partly tooled scenario and `bookshop-new-server` re-pinned; four to six
  monitoring faults; tooling expectations as an answer-key list; evidence
  says where, all times UTC; one host and one network, no aging; a
  measured footprint in the definition of done. The node-health script
  is companion material of `prometheus`, versioned with it, which the GM
  mounts into the other nodes (D88, D89); no shared base image (D90).
  After the independent review (OKAY): Prometheus and Grafana on
  separate nodes, node-health faults on the `prometheus` node planted
  through a parameter, no default-password fault, Grafana's write policy
  a known gap, players running pgBadger, per-node disk, the node-health
  map explicit (D91–D97). The master spec and access model are approved
  (D98), and so is the [build plan](archive/v0.2/build-plan.md) (D99).
  The owner's rulings on the plan amend the spec: a brick version is
  released by its version's release gate, not by a wave's merge (D100);
  v0.1's evidence text moves to `source` (D101); `fit` reads image sizes
  from the engine (D102); no web front or tools password without a web
  interface (D103); `grafana` ships reference dashboards, the node-health
  view among them (D104); the `laptop` playground is declared on the
  build host (D105); one network enforced, unused bricks measured on the
  integration fixture, Prometheus' retention in a seed file (D106).
  After wave 3: the monitoring bricks are fixable only in v0.2, a known
  limit; report-only monitoring nodes proposed for v0.3 (D108).
- v0.2 release close (2026-10-22): the tooling and the feedback judged
  good (D109); a game restart, the whole stack rebuilt, allowed from
  v0.3 on the players' explicit confirmation only, v0.2 keeping no
  restarts (D110; O81); `bookshop-new-server`'s seed brought to
  `postgres` 0.2.0's logging requirement (D111); RG-2 and RG-3 accepted
  as known issues (D112); the `monitoring` role in every postgres game
  until v0.5 makes it conditional (D113).
- v0.3, ruled on 2026-10-22 as its drafting opened: aging in real time,
  no sped-up clock or forged history (D114; its two days amended to an
  eight-hour floor by D150, below); producers and consumers as scheduler nodes running a
  GM-written query repository, players reading it and editing it where
  the scenario allows, reading and moving only the fixed-time operations
  (D115, D116); no events outside the schedule (D117); SQL against
  PostgreSQL, other targets from v0.5 (D118); an optional PgBouncer brick
  (D119); difficulty a fault count, 5/10/20, scoring post-v1.0 (D120);
  `ALTER SYSTEM` on report-only databases on the trust line (D121, closes
  O45); capacity discussed with the initiator, Swarm the platform,
  Tailscale between armenelos and the VPS (D122); a restart rebuilds the
  game from scratch (D123). The owner's answers to O82–O97 (D124–D140):
  checks judge the cause first, a window otherwise, never pause the load
  (D124); always-on hosts (D125); a hand-over snapshot for restarts
  (D126); timeline changes during aging only (D127); multi-host in v0.3
  (D128); the schedule shifted by whole hours (D129); scheduler log
  visible, write policy per file (D130); nobody touches the load (D131);
  no time compression (D132); repository semantics (D133); one new normal
  scenario and six to eight faults (D134); a full aged run at v0.3's
  release gate (D135; v0.3's only, D193); seed, driver, `max_connections` (D136–D138); no PgBouncer
  metrics brick (D139); every carried item (D140). And on O81, O98–O101:
  any player confirms a restart once the GM has stated what is lost
  (D141); the snapshot taken online per brick (D142); `write_overrides`
  (D143); a GM connection reserve (D144); a fault's evidence locations
  (D145). The review list's 46 items accepted as proposed, v0.5 to adjust
  them after use (D146); the master spec and access model consolidated.
  After the independent review: Prometheus snapshotted by a brief stop,
  its admin API off (D147); a fixable builder's schedule leak on the
  trust line (D148); images copied between hosts, no registry (D149);
  the aging minimum an eight-hour floor, each scenario declaring its own
  and the GM judging feasibility per game, amending D114's two days
  (D150); the review applied, the open choices proposed (D151). Lost
  time up to thirty minutes does not move the earliest hand-over (D152);
  the second round of the review list accepted (D153); the master spec
  and access model approved with the re-review's corrections (D154,
  D155). The build plan approved with its nine recommendations (D156);
  only a scenario with scheduler nodes ages, a static one omitting
  `aging:`, amending D150 (D157, D158); the VPS shared, filetstudio.com
  never disturbed (D159). At wave 1's start: a static scenario's faults'
  own aging minima not counted (D160); the harness override capping each
  instance's minimum (D161); static games keep the hand-over check and
  the snapshot, brief stops included (D162). Wave 1's preflight on
  capture W1: `schedule.yaml` read in place (D163); the replication line
  in every `postgres` seed (D164); chunk 9 passes windows (D165); chunk
  1 first, 2, 4, 5 after its merge (D166); chunk 1 writes W1's brick
  values (D167); `timezone_offset` (D168); `check-psql` in chunk 4
  (D169); the scheduler's writable paths as directories (D170); the
  GM check role's own DO NOT TAMPER seed line, the owner's ruling on
  O102 (D171). Waves 2 to 4 ruled D172–D189 (O103 by D175); the release
  gate passed on 2026-10-30 and v0.3 was merged into `main` (cba7be3);
  its working record is archived in [archive/v0.3/](archive/v0.3/README.md).
- v0.5, centred on 2026-10-31 (D233–D238): domain definition, the
  veterinary clinic franchise its worked example; tools unrelated to it
  later ("probably v1.0+"), bastion-related items to v0.6; a
  [procedure](versions/v0.5/domain-procedure.md) for defining a domain,
  other domains deferred until its cost is known (D235; O112); brick
  options kept and reviewed against the clinic (D236); Bluebox and other
  datasets later, version not set (D237); pgwatch, pgCluu and monitoring
  breadth kept (D238); a post-mortem collection in `post_mortem/`, not
  bound to faults yet (D234). The owner then accepted every
  recommendation of the review the same day (D248–D251): the sorting as
  proposed, a clinic scenario in v0.5, scenario generation in v1.0
  (O137 and O47 closed); the clinic's seven-domain cut, the composition
  rules (O126 closed), the four format changes in one chunk, a skill
  after two or three domains; plain partitioned tables before
  TimescaleDB, replication a standby mode of the brick, TLS always
  available, only the `monitoring` role an option; the post-mortem
  handout after the final answer, summarising and linking its source.
  Then (D260–D262): the domain procedure approved as drafted (O139
  closed); pgaudit always available in `postgres`, as TLS is (O118
  closed), which leaves the options model to the `monitoring` role
  (O79); options for `postgres` only unless a clinic part calls for
  another brick (O80 closed). Still open: O79, O138. On 2026-11-01
  "size" became scale on three axes, with variants and tags, one
  variant per domain in v0.5 (D263, O114 closed); the producer-profile
  frictions were drafted (O113) and partly ruled: a `gmctl compose`
  merge script (D264), weekly, monthly and yearly reports with planted
  past periods (D265), the core the system of record with natural
  identifiers (D266), an `api` brick on FastAPI and an HTTP driver
  (D267), the external lab's round trip over APIs (D268, O128
  narrowed); then no report run on demand in v0.5 (D269), an `api` node
  only answering (D270), players editing only its database side
  (D271), and v1.0 to v2 leaning to DBA work with bits of devops
  (D272); a third party's nodes put out of the players' reach (D273),
  what a third party is ruled (D274, D275, O145 closed); O113's remaining
  points ruled (D276, D277); `vet-core`'s business sketch ruled (D278,
  O144 closed), the clinic's split confirmed with the history's growth
  (D279), `vet-core`'s data model current and its classification and
  governance ruled (D280). On 2026-11-02 the owner ruled one centre per
  scenario, the other centres and the franchise's systems third parties
  (D285, O127 closed), round trips a purpose kind with cascades judged
  end to end (D286, O128 closed), the housing displays behind a ward
  service (D287), heavy data kept a day on site and shipped to cold
  storage (D288), the options model (D289, O79 closed), the clinic's
  ten-fault budget with false alarms allowed (D290, O23 narrowed), the
  domain format finalised at consolidation (D291) and v0.5 clinic-only
  (D292, O112 closed); then one centre's parts, the portal the
  centre's and messaging the franchise's, the lab billing its outside
  customers, `vet-core` at a third of its first scale (D293–D295, O147
  closed), cold storage's design, the GM deciding what ships, use first
  (D296, D297, O148 closed), and friction 11's profile (D298, O113
  closed); then replication and the off-site copies (D299), and the
  reports' outputs in a back-office database, `office` (D300, O149
  closed); `vet-lab`'s business sketch ruled, every default accepted,
  the lab on a node of its own (D301, O151 closed), its data model and
  default policy ruled as drafted (D302, O152 closed); `vet-core`'s and
  `vet-lab`'s producer profiles ruled as drafted (D304, O153 closed),
  with what they need of the scheduler and the format (D303, O154
  closed); their ten purposes ruled as drafted (D306, O155 closed), with
  the purpose format's extensions (D307, O156 closed); the partners'
  stubs grouped on one `api` node (D308); fault selection the GM's at
  deploy, step 8 listing traps only (D309). On 2026-11-03: short tests
  only in v0.5, on a minimal environment, the whole clinic deployed once
  on two hosts the one exception, the rest to the major test before the
  v1.0 tag (D314, O158 closed). `vet-core` and `vet-lab` are through
  step 8 (84 traps, a test selection of ten, the node tally) and in step
  9's draft, ready for review; a sent request cancelled by the lab only
  (D315, O164 closed); v0.5 building the test selection's ten faults
  (D316, O165 closed). The same day the four remaining parts
  ([`vet-scheduling`](versions/v0.5/vet-scheduling-domain.md),
  [`vet-housing`](versions/v0.5/vet-housing-domain.md),
  [`vet-machinery`](versions/v0.5/vet-machinery-domain.md),
  [`vet-portal`](versions/v0.5/vet-portal-domain.md)) were drafted in
  parallel through step 9 and folded in, the owner accepting their
  recommendations as a whole (D317–D320, O168–O215 closed); no
  appointment reminders in v0.5 (D321); the initial load adjudicated by
  the GM for the whole system, D249's computed keys the default (D322,
  [procedure](versions/v0.5/domain-procedure.md#10-composing-domains-d322)
  10), the parts' format changes for O111 (D323), both confirmed as
  written (D326, O111 settled in substance, carried by the master
  spec); the overlaps settled (D324), the domestic vets eight so the
  imaging staff fit the 85 (D327), and the test selection's s5 and s9
  swapped for T270 and T150 (D325), no fault of the ten on an `api`
  node's `db/` side, the brick's own build checks covering it (D328).
  Steps 1 to 9 done for all six domains. Then the repository keeps no
  data register and v0.5 runs no data preflight, all data synthetic
  (D329); a scenario's data register is a player handout generated from
  the ground truth, which may carry a fault, T300–T308 (D330), by a GM
  sub-skill, `data-register` (D331,
  [data-register-handout.md](versions/v0.5/data-register-handout.md));
  the test selection's s6 is T307, the vault not declared (D332). The
  owner accepted the register's recommendations: a register fault
  resolved by *propose* (D333, O217 closed), its format additions into
  the master spec with O111's (D334, O218 closed), a register for every
  scenario listing `domains:`, v0.4's shop exempt until revised (D335,
  O219 closed), the page's other details as written (D336).
  Consolidated on the owner's word into the master spec and access
  model, O111 closed (D338), and **approved** the same day ("agreed"):
  the review's R1–R3 and R5–R20 as recommended, the domain documents
  corrected to the spec (D339); the monitoring breadth, R4, a `pgwatch`
  brick on its Prometheus sink, pgCluu in `postgres`, a `health-check`
  node, 25 nodes and 4.05 CPU in all (D340, O220 closed). Built in five
  waves and 38 chunks (D342–D473); the release gate passed on
  2026-11-13 and G15 was cleared on 2026-11-14, v0.5 released (D475);
  the partners' database admitting by role and password a verified
  access-model gap (D474); G13's findings 1 and 4 known limits, the
  loader's seed-file check for v0.6 (O269) and the clinic's setup for
  v1.0 gating (O270) (D476).
- v0.6 (drafted 2026-11-13 to 2026-11-16, D480–D517; released
  2026-11-20, D599): the bastion the players' main activity point, one
  game's web front with a home page of sites and documents, no front
  above several games, no reporting tool, no network map (D480–D482); a
  documentation site, `~/reports/` served sandboxed, a status page per
  partner (D501, D511, D513); the network overview, a static handout
  that may be wrong, it and the data register the only ones that may
  (D483–D488, D502); fake aging, a second mode for quick games beside
  real aging, its faults curated, fixable caveats fixed and the rest
  documented, never named to the players during the game, a reported
  tell explained once it is concluded (D489–D496); the GM's feedback in
  two parts (D497); player-facing material in English (D503);
  PostgreSQL 19 everywhere (D587); OpenSSL's CVEs accepted for the
  release, nginx's matches ignored (D600); O298 and O299 ruled, open
  until done (D601) ([v0.6](versions/v0.6/README.md),
  [master spec](versions/v0.6/master-spec.md)).
- v0.7 (2026-11-19, D549): the game assistant, an agent for Claude Code
  and OpenCode allowed no skill, as the GM becomes an agent allowed its
  helpers, the two dialects kept by hand (D559–D561, amending D546), with
  the player's access on trust (two trust
  lines: in the assistant, in the players), no background, never a
  database, writing only the report and its drafts wherever the players
  like, a coach, always available, no channel to the GM, graded
  reminders on what players paste and its own SQL minimised (D545,
  D546, D550–D554; D547 amended); the owner's audit grid an informative
  example (D558); the GM leaks no game data through memory, only game
  mode is pushed, a game played from a fresh clone (D555–D557); web
  access for the assistant, to check versions and the tools' behaviour
  (D563, superseding D562); `main` the game branch, a `dev` branch for
  development, a dedicated skill the only way `main` is updated (D564);
  memory off in game mode (D565); v1.0 gating after v0.7 (D566); every
  pending proposal accepted (D567–D571); consolidated (D572, D573) and
  approved with its build plan on 2026-11-19 (D574), `main`'s history
  never rewritten, one snapshot commit per publish, `dev` off the public
  remote (D575; that clause reversed on 2026-11-28, `dev` pushed too,
  D726); release gate passed on 2026-11-21: the clinic's trap
  notes suffice (D612), the grid's read-only exception (D613), the
  empirical check rerun live in Claude Code only, OpenCode's deferred
  (D614, O305), the headless load check (D615); merged into `dev`;
  released 2026-11-22, the first game-mode `main` (`530ca24`) pushed
  (D616); ISS-009 to v0.8 (D617), then fixed before the junior week,
  the rest ISS-010 for v0.8 (D618); the scenario document's fifth read
  exception (D619) and derived Weekdays row (D620)
  ([v0.7](versions/v0.7/README.md)).
- v1.0 (released 2026-11-24, D674): the tag `v1.0` on `main` `2a310a4`
  on the owner's word, no master spec, build plan or gate of its own;
  its gating list and the junior week's unjudged rows carried to v1.1's
  release gate, not waived, the week judged after Friday against it;
  the bastion's open access, `bastion` 0.8.0: no password by SSH (the
  `none` method) or on the web, the home's Access section listing every
  credential, `AUDIT_WRITE`, only the bastion's access changed (D675),
  anyone reaching its ports a player, a known gap accepted on the trust
  line, the ports reached from the playground's network only (D686,
  closing O329); the
  game assistant reading the bastion directly, one read-only command at
  a time, and coaching with less of its own analysis (D676)
  ([v1.0](versions/v1.0/README.md)).
- Small project: scripts and small apps, no ATD, no UI/UX tree (D2).
- v0.1 build: seven artifacts (three skills, a Python/POSIX-shell script
  set, PostgreSQL 18 on Debian 13 and bastion bricks, one scenario), one
  host, four expected resolutions (report, propose, fix, improve), players
  as `player` with a `dba` superuser role, testable stance check-list
  (D9, D33–D41); full detail in the
  [v0.1 master spec](versions/v0.1/master-spec.md).

## Next steps

1. v0.6 released on 2026-11-20 ([release notes](versions/v0.6/README.md#release-notes))
   and archived ([archive/v0.6/](archive/v0.6/README.md)); v1.0
   gating's list in the [roadmap](versions/README.md#v10-gating) was
   dropped on 2026-12-07 (D838); O249 and O270 before the clinic is
   first played, O298 before it is next played.
2. The roadmap's "soon" question, O49 (backup tooling's version), then
   v1.0's from the "later" ones.
3. v0.7 released on 2026-11-22 ([page](versions/v0.7/README.md)):
   `main` `530ca24`, the first game-mode `main`, pushed (D616); archived
   ([archive/v0.7/](archive/v0.7/README.md)); OpenCode's live rerun O305
   (D614), dropped with v1.0's gating (D838); ISS-009, placed in v0.7 by D601 and
   not built there, retargeted to v0.8 (D617), was fixed on 2026-11-22
   before the junior week (D618); its remaining gaps are ISS-010, target
   v0.8.
4. v1.0 to v1.4 are released and archived ([archive/](archive/README.md),
   D945, D947). Left from v1.0: the junior week's
   [raw notes](versions/v1.0/junior-week-notes.md) to parse into issues
   and decisions, and ISS-010 to retarget (no v0.8 will come).
5. Left from v1.1 to v1.4, for a later version: O335 and O355; v1.2's
   built defaults, the owner's to confirm (O356–O364, O366); the joint
   release test's findings (O374–O379); ISS-024 to ISS-028.
6. v1.4.1 builds next ([page](versions/v1.4.1/README.md)): its approved
   build plan is re-read against `dev` as released (D948), and wave 1 has
   started. O402 is wanted before wave 4's gate. After it,
   v1.5 ([page](versions/v1.5/README.md)): O400 and O401 answered, then
   its build plan. v1.6 ([page](versions/v1.6/README.md)) is approved
   too, its build plan not written.
