> **Archived 2026-11-22.** v0.7 closed (its release gate passed on 2026-11-21 with the owner's rulings D612 to D615, `v0.7-rg` merged into `dev` as `8877a20`); entries D603 to D615 of the decisions log, verbatim. D602 is v0.6's, archived with it. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`; links to the build plan and the three drafts archived in the same pass were repaired to their archived paths (`archive/v0.7/`), still written from `specs/`.

- **D603 (2026-11-20, the wave driver's routing, ruling mid-wave, plan
  v4, from chunk 7's `publish.py --check-only`): chunk 9 also rewrites
  the two `fault.yaml` comments naming `tools/fake_aging/calibrate.py`**
  (`pg-join-index-missing`, `scheduler-query-error`; v0.6 wave 4, after
  chunk 3's starting state) as plain provenance. As D576: 8.2 already
  makes such mentions provenance, so 8.3's check stands. Now in:
  [build plan](archive/v0.7/build-plan.md) chunk 9.
- **D604 (2026-11-20, spec-writer, plan v4, from the wave 2 log): v0.7's
  master spec says PostgreSQL 19 in 6.2 and 6.7,** amended in wave 2.
  The consolidation carried the drafts' "PostgreSQL 18" against v0.6's
  D587, which v0.7 keeps; the bricks and both agent definitions already
  say 19. Now in:
  [master spec](versions/v0.7/master-spec.md#62-knowledge) 6.2, 6.7.
- **D605 (2026-11-20, spec-writer, plan v5, from G6): chunk 8 builds the
  GM's refusal of a session holding the assistant's work, in both
  dialects.** G6 found OpenCode switches agents (c3); 6.11 already states
  both agents' refusal, but chunk 4's scope didn't name it, so the GM's
  definitions lack it. G6's a, b, c1 and c2 need nothing, so chunk 8's
  other conditional items go; what the owner adopts of O300 and O301 is
  its half 8b, behind G7. Now in: [build plan](archive/v0.7/build-plan.md) chunk 8.
- **D606 (2026-11-20, spec-writer, from G6's observations beyond 7.7):**
  the OpenCode agents' global MCP tools and the OpenCode GM's `task`
  raise O300; a root `AGENTS.md`, which OpenCode would read instead of
  `CLAUDE.md`, raises O301; the user's own `~/.claude/CLAUDE.md` in both
  agents' sessions and Claude Code's bundled `plugin-authoring` skill
  raise O302. OpenCode's unknown-skill error naming every installed skill
  needs nothing: 7.7 asks OpenCode only to refuse, and the names reach the
  GM alone. Now in: [open-questions.md](open-questions.md) O300–O302.
- **D607 (2026-11-21, owner ruling, relayed by the wave driver; plan v6):
  both OpenCode definitions start from `"*": deny`, as recommended.** The
  assistant re-allows 7.4's list unchanged; the GM its Claude Code tools'
  match (`read`, `glob`, `grep`, `list`, `edit`, `bash`) and its eight
  skills by name. One rule closes MCP, `task` and the GM's web tools, and
  the dialects agree (7.1). Closes O300; with D608, G7's rulings. Now in:
  [master spec](versions/v0.7/master-spec.md#74-the-assistants-definition) 7.4, 7.5;
  [access model](versions/v0.7/access-model.md) 5, 8; [build plan](archive/v0.7/build-plan.md) chunk 8b.
- **D608 (2026-11-21, owner ruling, same relay; plan v6): a root
  `AGENTS.md` is dev-only, as recommended,** listed in 8.2,
  `game-mode/paths` and `publish.py`'s 8.2 constant, as D577 did for
  `SECURITY_TODO.md`, with a fixture test: OpenCode reads it instead of
  `CLAUDE.md`. Closes O301. Now in:
  [master spec](versions/v0.7/master-spec.md#82-what-main-carries) 8.2, 10;
  [build plan](archive/v0.7/build-plan.md) chunk 8b.
- **D609 (2026-11-21, owner ruling, same relay): G6's two other facts
  recorded as known gaps, as recommended, spec text only:** the machine
  user's own `~/.claude/CLAUDE.md` in both agents' sessions, and Claude
  Code's bundled `plugin-authoring`, beyond `disableBundledSkills` and
  the launcher's warning, both on the machine owner's trust line. Closes
  O302. Now in: [access model](versions/v0.7/access-model.md) 9;
  [master spec](versions/v0.7/master-spec.md#77-the-empirical-check) 7.7.
- **D610 (2026-11-21, spec-writer, from chunk 8b's side effects of
  D607's base): OpenCode's `external_directory` and `doom_loop` asks,
  now refusals, recorded as known behaviour,** amended in wave 3: no GM
  procedure touches a local path outside the clone, none repeats a call.
  The `*.env` read ask lifted and the `invalid` tool off need nothing:
  7.4 and 7.5 allow `read` as Claude Code does, and an unknown call still
  gets its error. The assistant's folder outside the clone raises O304;
  D611 then re-allows the assistant's `external_directory` ask.
  Now in: [master spec](versions/v0.7/master-spec.md#75-the-gms-definition)
  7.4, 7.5; [access model](versions/v0.7/access-model.md) 9.
- **D611 (2026-11-21, owner ruling, wave 3's answers; plan v7): the
  OpenCode assistant re-allows `external_directory: ask`, as
  recommended,** right after its `"*": deny` base: a folder the players
  name outside the clone (6.8, D554) is written after their answer, as
  Claude Code asks; a read outside the clone asks too, the stance
  unchanged. The GM keeps the refusal. Closes O304. Now in:
  [master spec](versions/v0.7/master-spec.md#74-the-assistants-definition) 7.4, 7.5;
  [access model](versions/v0.7/access-model.md) 9; [build plan](archive/v0.7/build-plan.md) chunk 10.
- **D612 (2026-11-21, owner ruling, the release gate; plan v8): O291
  closed, as recommended: the carried domain notes suffice** (the
  format's "GM notes" rule: the traps, each with its class); no chunk
  carries the clinic's trap witnesses to `main`, and the first publish
  no longer waits on it. Closes O291. Now in:
  [build plan](archive/v0.7/build-plan.md#release-gate) "Release gate".
- **D613 (2026-11-21, owner, the release gate): O299 done.** The owner
  let the driver amend his grid: its header names the sampling block as
  the one exception to the read-only session, the block opens with a
  comment saying why, and v0.6 chunk 17c's PostgreSQL 19 lines are
  carried back into the original; the copy refreshed (de21e0a). Closes
  O299 (ruled by D601). Now in:
  [master spec](versions/v0.7/master-spec.md#615-the-audit-grid) 6.15.
- **D614 (2026-11-21, owner ruling, the release gate: "Defer the
  OpenCode live run"; plan v8): v0.7 releases with 7.7 rerun live in
  Claude Code only.** LLMWard, OpenCode's default provider, is down and
  no other is enabled. Deferred with it: 7.7 in OpenCode on a live
  model, and 6.11's refusals after a real agent switch (OpenCode's,
  G6 c3); G6's OpenCode answers stay the stand-in's; DoD item 4 met so,
  by a dated note. Raises O305. Now in:
  [master spec](versions/v0.7/master-spec.md#11-definition-of-done) 7.7, 11, 12, 16;
  [build plan](archive/v0.7/build-plan.md#release-gate) "Measurements and hand checks", "Release gate".
- **D615 (2026-11-21, owner ruling, the release gate): master spec 10's
  Claude Code load check amended in place,** as v0.6's "amended in wave"
  did: the headless `claude -p --agent <name> [--settings <file>]
  --max-turns 1` run, since Claude Code 2.1.328's `claude agents` lists
  background sessions, not definitions (wave log, chunk 1's Deviation
  1), as the plan's deltas already say. Now in:
  [master spec](versions/v0.7/master-spec.md#10-testing-in-v07) 10.
