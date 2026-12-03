# v1.2 — Wave log

The execution record of the [build plan](build-plan.md): preflights,
gates, what moved and why, reports to the owner, cost figures.

## Wave 1 (started 2026-12-03)

**Chunks**: 1 (format, loader), 2 (engines in the tools), 3
(`scheduler` 0.5.0). Branch `v1.2-w1`, worktree
`/home/bastien/work/db_audit_gm-wt/v1.2-w1`, cut from `dev` `52d5bdc`
(the merge of `v1.2-plan`; `doc-ids compare dev v1.2-plan`: 0
collisions).

**Gates at the start**: G1 and G6 done (spec D773). **G2 waived for
wave 1's start** by the owner (2026-12-03, morning: "let's work on
v1.2"; v1.1's release gate stays deferred to the evening). Risk taken:
fixes from v1.1's gate that land on `dev` (`provider.py`, `fill.py`,
the faults, the example) are merged into `v1.2-w1` before its gate.
G3 is not needed in wave 1 unless chunk 3 adds a package.

**Preflight**: no intent record, no data register (plan, "Read
first"). The W1 captures go to spec-writer, into the new
`specs/versions/v1.2/panel-interfaces.md`.

**Captures (W1)**: spec-writer, `8e2448ed`, plan v2.
`panel-interfaces.md` §1–§6, decisions D774–D778. The decisions cover
the engine pin, the image key and `PG_MAJOR`, the panel and answer key
as loaded, the scheduler's control commands, and in-play times as
`handover+<N>m`. Verdicts: 1 proceed; 2 proceed after 1 (chain, now
also `model.py` and `localimpl.py`); 3 proceed. New open questions
O356–O358 (held job's runs, a job due during maintenance, release
folders before deployment). None blocks: the chunks build their
defaults. Spec-writer's readings of 5.2, 5.5 and Roll back's
`repeatable` go to the owner with the wave's report.

**Chunk 1** dispatched (split 1a/1b, Docker none).

**Chunk 1 merged** `e2feb2ef` (1a `6132ea81`, 1b `af5d420b`): the
full discover passed, 2055 tests OK, 3 skipped; no conflict. Figures:
1 agent, 159 tool calls, 31.3M tokens in / 153k out, max context 335k
(over 300k: one owner ran both halves past the 100-call rotation
bound without stopping at the 1a commit), $10.84. Deviations routed to
spec-writer: `choice_values(choice, today, scenario)` (capture W2 to
say who passes the scenario); `Scenario.scheduled` is a property, and
`scenario.data` is left unrewritten; answer-key `panel:`/`changes:`
are normalised only when present; the format details the owner settled
(knobs map, `minor`, release folders' `queries.yaml`, downtime units,
`data_loss: none`, mapping numbering); the cutover expansion's
choices; issues answered by a change not checked per trap; the legacy
`domain:` key not range-checked; `specs/formats.md` not updated. The
cutover's player-visible confirm and ack texts were written by the
chunk owner, so they need a spec look (no design set). Next: chunk 2.

**Chunk 1's deviations recorded**: spec-writer, `2f69e7f7`, plan v3,
capture W1 v2. D779 (loader interfaces as built; `formats.md` stays
chunk 13's), D780 (format details), D781 (cutover expansion
conditions), D782 (domain range only on `domains:` with `at:`). For
the owner, none gated: O359 the cutover's player-visible confirm and
ack texts (default keep), O360 change issues not checked for traps or
false alarm (default keep), O361 `new` release without `legacy`
(default: the loader refuses it, a small chunk 1 follow-up). Chunk 2
in progress.

**Chunk 2 merged** `486b85df` (`1f9a488a`). A brick without engines
builds the same image id as before (real build under the lock,
`v12test-postgres:c2`, tags removed); a 13 pin asks for
`postgres:0.6.0-pg13` with `ENGINE`/`ENGINE_SOURCE` arguments; no
literal 19 left in `tools/gm/` outside comments; `gmctl catalogue
[--check]` and `bricks/CATALOGUE.md` with a staleness test. Full
discover: 2072 tests, 2 failures from the chunk (the catalogue taken
as a brick folder, the verb list), fixed and re-run by class. The full
run is repeated at the wave gate. Outside its file list: `fill.py`'s
`managed_settings_plan` takes the node's paths. For the wave gate:
`bricks/CATALOGUE.md` is published to `main` (it lists fault names by
brick, as `faults/` already does on `main`); run `publish.py
--check-only`. Figures: 1 agent, 119 tool calls, 13.6M tokens in /
57k out, max context 177k, $4.60.

**Chunk 3** dispatched (split 3a/3b, Docker heavy).

**Chunk 3 paused after 3a** (WIP `9c6c123a` on `v1.2-c3-scheduler`,
worktree kept, about 72 calls, as briefed). The control socket, the
root wrapper and every operation but `deploy-release` and `repoint`;
the O356 and O357 defaults; `error_seconds`; state in
`control.json`. Scheduler unit tests: 130 OK. Tools suite: 2072 tests,
with 4 stale-digest errors fixed (aldermoor-centre). The stack test and
its measurements are deferred to 3b at 0.5.0, so as not to overwrite
the `scheduler:0.4.0` tag. Interpretations for spec-writer at the
wave's end: `status` not logged; a run on request passes a hold or a
maintenance; the maintenance gate covers stream calls only;
`error_seconds` is appended last. A fresh owner resumes for 3b.

**Chunk 3 merged** `e80c4b8a` (3a `9c6c123a`, 3b `5e765006`, by a
second owner resumed from the WIP). The stack test passed on its 2nd
run, 226 PASS and 0 FAIL; run 1's four failures were test-script bugs.
Tools suite: 2072 OK. Scheduler unit tests: 135 of 136 OK, and
`test_running_summaries_metrics_and_a_resume_without_replay` timed out
once under load, then passed alone. It is re-run at the wave gate.
Re-pins: 57 pins to 0.5.0, `applies_to` in 20 catalogue faults and 9
fixture faults, 26 test scripts; the generated files were regenerated,
except the 26 READMEs, whose pin cells were changed by sed.

Measurements (stack run 2):

| Check | Set | Read | Note |
|---|---|---|---|
| `refuse`, 10 s | 10.9 s (12 whole seconds touched) | `error_seconds=12` | run 1: 11.0 s set, read 12 |
| `refuse`, 50 s | 50.7 s (52 whole seconds touched) | 52 | run 1: 50.5 s set, read 52 |
| `hold`, timeout 8 s | ended at 5 s | none failed, none lost | calls waited, p99 3002 ms |
| `hold`, timeout 3 s | — | 4 failed "(held 3s)" | that minute's `error_seconds=2` |

`error_seconds` counts every second touched, so a partial second at
either end counts, and it reads up to about 1.5 s over the set length.

Risks the owner named:
- a killed deploy can leave the files half-replaced (the backup is
  held in memory only);
- repointing an HTTP connection keeps its Host header.

Figures: 2 agents, 239 tool calls, 44.1M tokens in / 172k out, max
context 274k, $17.96.

Every chunk of wave 1 is merged; next, the wave gate. `dev` has no new
commit since the wave was cut: v1.1's gate hasn't run yet.

**Chunk 3's readings recorded**: spec-writer, `ce6f7c4a`, plan v4,
capture W1 v3.
- D783: the control socket and its live state.
- D784: a run on request passes a hold or a maintenance; the gate
  covers stream calls.
- D785: `deploy-release` and `repoint` as built.
- D786: the downtime measure takes `error_seconds` as it is; chunk 11's
  text says how it rounds and that slow producers read short.
- D787: O354 built.
- D788: the READMEs' sed re-pin stands; chunk 13a regenerates them.

For the owner, neither gated:
- O362: a job already running at `maintenance-on` keeps writing.
  Default: keep it as built, and missions schedule no writing job
  across the window, or make one a trap.
- O363: no tolerance on the budget. Default: none.

The scheduler docs' "reads 10/50" wording went to the gate executor.
