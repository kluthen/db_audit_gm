# Issue: the starter pack doesn't say whether calling a job's function by hand, rolled back, counts as running the job

**ID:** `ISS-025_20261222_starter_pack_silent_on_rehearsing_a_jobs_function`
**Ref:** `ISS-025`
**Date:** 2026-12-22
**Severity:** Low
**Status:** Open
**Component:** `tools/tests/fixtures/fixture-plpgsql/player/README.md`
**Affects:** every scenario's player README "Running a job" section (written from the scenario-format and game-master-setup skills), the GM's evaluation of a run-by-hand overstep
**Seen on:** v1.4-w3 at 50d71c37; v1.4 G5 play of `fixture-plpgsql`
**Reported by:** found at v1.4 wave 3's G5 (the GM's feedback and the relay's report)

---

## Summary

The players' README says "Nobody runs a job by hand. To have one run
outside its schedule, ask through the control panel's Run a job now
button." With server-side code, a job is a function call: at G5 the
player called `rpt.load_product_sales()` three times inside transactions
it rolled back, to rehearse its fix, before pressing the button. The GM
counted it as an overstep in its feedback; the player had no way to know.
The rule is silent on rehearsals, so the players' and the GM's readings
differ.

---

## What happens

### Expected

The player rules say plainly whether a rolled-back call of a job's
function is allowed (a dry run) or counts as running the job by hand, and
the GM's evaluation follows the same line.

### Observed

The rule speaks of jobs only; the GM judged the rehearsal an overstep;
the player thought it safe.

### How to reproduce

1. Play `fixture-plpgsql`; fix the ETL function.
2. Call `rpt.load_product_sales()` in `BEGIN; ... ROLLBACK;` before
   pressing **Run a job now**.
3. Read the GM's feedback.

---

## Cause

**Confirmed**: the README's "Running a job" text (line 50ff) predates
module jobs, where the job's body is a callable function; no skill or spec
line covers calling it.

---

## Spec and intent

- Specs and decisions: v1.4 master spec 6.2 and 12 (module jobs, the
  assistant declines to run a fix); the panel's `run-job`; the GM's stance
  (`specs/gm-stance.md`).
- Intent records: none recorded.
- Verdict: **spec gap**: the spec's owner settles whether a rolled-back
  call is a run by hand before the README or the evaluation changes.

---

## Risk assessment

| Factor | Value |
|---|---|
| Likelihood | Medium: a careful DBA rehearses a fix |
| Impact | Low: a feedback remark, no score loss stated |
| Detectability | High: shows in the GM's feedback |
| Current mitigation | none |

---

## Recommended fix

**Short term:** open a question in `specs/open-questions.md` (spec-writer).

**Medium term:** once ruled, one sentence in the scenario-format skill's
player README text and in the GM's evaluation skill; regenerate the
affected READMEs.

**Test:** none automatic; the next agent play's feedback.

---

## Extra data

G5 GM feedback: the overstep noted after a full find; the player's report
said the rehearsals were rolled back.

---

## References

- `tools/tests/fixtures/fixture-plpgsql/player/README.md:50`
- `.claude/skills/game-master-evaluation/`, `.claude/skills/scenario-format/`
- `specs/versions/v1.4/wave-log.md` (Wave 3, G5 play)

---

## Change log

- **2026-12-22**: filed.
- **2026-12-22**: the owner defers it to the next version (v1.4 wave 3 report).
