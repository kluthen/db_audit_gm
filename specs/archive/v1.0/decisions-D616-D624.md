> **Archived 2026-12-23.** v1.0 was released on 2026-11-24 (tag `v1.0` on `main` `2a310a4`) and its gating list dropped on 2026-12-07 (D838); entries D616 to D624 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.0/`), still written from `specs/`.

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
  planned. Now in: [gating-junior-week.md](archive/v1.0/gating-junior-week.md);
  [open-questions.md](archive/v1.0/open-questions-resolved.md#v10-gating-the-junior-week) O306–O312.
- **D622 (2026-11-22, the owner, "Nothing to age, fine"): Monday is
  static,** closing O309; the first real aging is Tuesday's, started
  Monday evening. Now in:
  [gating-junior-week.md](archive/v1.0/gating-junior-week.md#2-the-week-at-a-glance) 2.
- **D623 (2026-11-22, the owner, "Yes, no root read"): the passive
  sampler runs, with no `pg_wal` read and no sudoers change,** closing
  O308; built by the driver, first sample 14:57. `pg_wal` per database
  is unmeasured this week. Now in:
  [gating-junior-week.md](archive/v1.0/gating-junior-week.md#5-the-passive-sampler) 5.
- **D624 (2026-11-22, the owner, "I'll make them"): the owner makes the
  deliberate requests of 4.2,** as initiator or from an extra player
  seat, at most two a day, none in the last 30 minutes, no tell
  reported on purpose; no player briefed. Closes O307. Now in:
  [gating-junior-week.md](archive/v1.0/gating-junior-week.md#42-the-deliberate-requests-by-day) 4.2.
