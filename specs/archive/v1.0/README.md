# v1.0 — archive

Status: archived 2026-12-23, on the owner's word ("archive older
versions"). v1.0, the first release, was released on 2026-11-24 on the
owner's word: tag `v1.0` on `main` `2a310a4`, published from `dev`
`1dae627` (D674). It had no master spec, build plan or gate of its own;
its gating list was dropped on 2026-12-07 (D838). Live summary: the
[v1.0 page](../../versions/v1.0/README.md), its release notes and its
access at the release.

## Archived files

Kept verbatim; never edited after this pass. The gating plan keeps its
name and depth (`specs/versions/v1.0/` to `specs/archive/v1.0/`); its
links to the version's other documents no longer resolve from here, as
its notice says. The decision and question files' links were written
from `specs/`; those to a file archived in this pass were repaired to
its archived path.

| File | Purpose |
|---|---|
| [gating-junior-week.md](gating-junior-week.md) | The plan for reading the junior week (2026-11-23 to 27) as v1.0's gate; dropped with the gating list, never judged |
| [decisions-D616-D624.md](decisions-D616-D624.md) | v0.7's release, written after its archive; ISS-009's fix; the junior week as a gating candidate |
| [decisions-D674-D676.md](decisions-D674-D676.md) | v1.0's release, the bastion's open access, the game assistant's revision |
| [decisions-D838.md](decisions-D838.md) | v1.0's gating list dropped |
| [open-questions-resolved.md](open-questions-resolved.md) | The register's paragraph on v0.7's release gate and its closed entries O305, O306, O310 to O312 and O329 |

## Where it now lives

Paths are relative to `specs/`. "History" marks a process ruling with no
standing content, or a ruling a later one replaced.

| ID | Ruling | Now lives in |
|---|---|---|
| D616 | v0.7 released | History: `versions/v0.7/README.md` "Release gate results" item 5; `versions/v0.7/wave-log.md` |
| D617 | ISS-009 targets v0.8 | History: overridden by D618 |
| D618 | "fix ISS-009 before the junior week" | History: ISS-009 (resolved), ISS-010 (open) |
| D619 | The scenario document's fifth read exception | `.claude/skills/scenario-document/SKILL.md` "Generating it" step 2; `formats.md` "The scenario document" |
| D620 | A scenario's weekday dependence derived from the schedulers' `schedule.yaml`, no new key | `.claude/skills/scenario-document/template.md` section 1; `.claude/skills/game-master-setup/SKILL.md` "Real aging"; `formats.md` |
| D621 | The junior week a candidate v1.0 gating run | History: dropped by D838; archived `gating-junior-week.md` |
| D622 | Monday is static | History: archived `gating-junior-week.md` 2 |
| D623 | The passive sampler runs, with no `pg_wal` read and no sudoers change | History: archived `gating-junior-week.md` 5 |
| D624 | The owner makes the deliberate requests of the plan's 4.2 | History: archived `gating-junior-week.md` 4.2 |
| D674 | v1.0 released on the owner's word | `versions/v1.0/README.md` release notes. Its carry of the gating list is history, dropped by D838 |
| D675 | The bastion's open access | `planes-and-access.md` "Credentials and the way in"; `versions/v1.0/README.md` "Access at the release" |
| D676 | The game assistant reads the bastion directly and coaches with less of its own analysis | `planes-and-access.md` "The game assistant"; `versions/v1.0/README.md` "Access at the release" |
| D838 | v1.0's gating list dropped; no later gate owes it | `versions/README.md` "v1.0 gating"; `versions/v1.1/README.md` "Known limits" |

Resolved questions, each living where its deciding decision lives:

| Question | Resolved by |
|---|---|
| O305, O306, O310, O311, O312 | D838 (dropped with the gating list) |
| O307 | D624; its entry left the register at the ruling |
| O308 | D623; its entry left the register at the ruling |
| O309 | D622; its entry left the register at the ruling |
| O329 | D686, archived with [v1.1](../v1.1/README.md) |

## Left in place

| Document | Role | Referrers |
|---|---|---|
| `specs/versions/v1.0/README.md` | The version's page, release notes and access at the release | both indexes, v1.1's master spec and access model |
| `specs/versions/v1.0/junior-week-notes.md` | The owner's raw notes of the junior week, **not parsed yet** into issues and decisions: pending, so live | the v1.0 page |

## Carried forward

- **The junior week's notes**: 22 items, all of Monday 2026-11-23.
  D675 and D676 settled some; the rest wait to be parsed into issues
  and decisions.
- **[ISS-010](../../../issues/ISS-010_20261122_scenario_document_template_remaining_gaps.md)**,
  open, still targets v0.8, a version that will not come.
- **D601** stays live until O298 is done (pgaudit loaded in the clinic).
- O232, O249 and O270, which the gating list named, stay open on their
  own triggers (D838), as does every other question of the live
  [register](../../open-questions.md).
