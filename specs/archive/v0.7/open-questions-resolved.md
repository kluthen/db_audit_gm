> **Archived 2026-11-22.** v0.7 closed (its release gate passed on 2026-11-21 with the owner's rulings D612 to D615, `v0.7-rg` merged into `dev` as `8877a20`); the open-questions register's two paragraphs on v0.6's release and v0.7's questions, its closed entry O299 (done at v0.7's release gate, D613), and its section "The game assistant" with every closed entry (O274 to O291, O300 to O302 and O304), verbatim at this pass. The `##` headings marked "(from ...)" are this pass's, naming where each block stood in the register. Only resolved IDs are here; every question still open, O298 and O305 among them, stays in the live register. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`; links to the build plan and the three drafts archived in the same pass were repaired to their archived paths (`archive/v0.7/`), still written from `specs/`.

## v0.6's release and v0.7's questions (from the register's introduction)

v0.6 was released on 2026-11-20 (D599). How its questions were raised
and closed is archived with them; O251 and O269 closed once built
(D602). O298 and O299, raised in its wave 4 and ruled at G11 (D601),
stay open until done (below); O299 done at v0.7's release gate (D613).

On 2026-11-19 the game assistant's draft opened (D545–D547), outside
v0.6, raising O274–O285; the owner's rulings the same day placed it in
v0.7 (D549) and closed O274–O281 and O283–O285 (D549–D554, D558),
widened O282 into the repository's game mode (D555–D557), and raised
O286–O288; the GM and the assistant made agents (D559–D561) raised O289,
closed by D562, then by D563, which reversed it. The owner then closed
O282 and O286–O288 (D564–D570) and the game branch raised O290, closed
at v0.7's approval (D575). Wave 1's chunk 3 raised O291 (D576), closed
at the release gate (D612).
Wave 2's empirical check (G6) raised O300–O302 (D606), closed by the
owner's rulings of 2026-11-21 (D607–D609). Chunk 8b's side effects of
the base raised O304 (D610), closed by the owner's ruling the same day
(D611). The release gate's deferral of OpenCode's live run raised O305
(D614), open.

## v0.6: game content found in wave 4, its closed entry (from the register)

- **O299** (**closed**, D613: the owner's amended grid copied in,
  de21e0a; raised at G10.4 from chunk 17c; ruled, D601, as
  recommended) — The
  owner's audit grid ([references/grille-audit-pg.md](../references/grille-audit-pg.md),
  a verbatim copy, D558) says every query is read-only and to run them
  in a `SET default_transaction_read_only = on;` session, but its
  sampling block ("Qui émet une requête") starts with `CREATE TEMP TABLE
  echantillons`, which PostgreSQL refuses in a read-only transaction
  (every `CREATE` is; only writes to a temporary table are allowed). A
  player or the game assistant following the grid as written gets an
  error. Default (proposed): the owner amends the grid (the sampling
  run in its own session without the read-only setting, or the note
  naming the exception), the copy refreshed; the alternative is the
  copy left verbatim and the game assistant's notes pointing it out.
  Refs: [v0.7 master spec](versions/v0.7/master-spec.md#615-the-audit-grid) 6.15.
  Ruled so: the owner amends his grid, and the copy is refreshed. Done
  (D613): the header names the sampling block as the one exception, the
  block's opening comment says why.

## The game assistant (from the register)

Raised on 2026-11-19 by the game assistant's draft, now
[archive/v0.7/game-assistant.md](archive/v0.7/game-assistant.md)
(D545–D547), and its sibling
[archive/v0.7/game-mode.md](archive/v0.7/game-mode.md), then
[archive/v0.7/agents.md](archive/v0.7/agents.md). The owner ruled the
same day: O274–O281 and O283–O285 closed (D549–D554, D558); the GM and
the assistant made agents for Claude Code and OpenCode (D559–D561),
raising O289, closed by D562, then by D563 (web access allowed). The
closed entries are kept here until
v0.7's archive. The
drafts' proposals are labelled GA1…, MD1… and AG1….

- **O274** (**closed**, D549) — Which version builds it? v0.7, the game
  assistant its subject. Recommended had been v1.0.
- **O275** (**closed**, D550, against the recommendation) — How it
  reaches the bastion. The player's own access, on trust; no door, no
  `gmctl` verb, no key. Recommended had been a forced-command door.
- **O276** (**closed**, D550) — The read set's content. No read set: a
  stance on its purview; `~/.pgpass` and `~/.psql_history` outside it.
- **O277** (**closed**, D551, as recommended) — How much it helps: a
  coach.
- **O278** (**closed**, D552, beyond the recommendation) — Database
  snippets. Reminders graded by criticality, schemas and other medium
  items included; its own SQL minimised by design.
- **O279** (**closed**, D553) — Does a game always allow it? Always
  available; no initiator switch. Recommended had been an initiator
  switch.
- **O280** (**closed**, D554, as recommended) — Does the GM learn that
  it helped? No; no communication between them.
- **O281** (**closed**, D554) — Where its files live. Anywhere the
  players like; `play/<game>/` a default only, the report reaching the GM
  however the players hand it in.
- **O282** (**closed**, D570, as recommended) — The GM helpers'
  descriptions in the assistant's listing. Invocation closed by its
  agent definitions (D559); the listing hidden on Claude Code by its
  session-only `skillOverrides`; the build's empirical check in both
  tools settles it, the helpers' descriptions rewritten neutral if it
  still leaks.
- **O283** (**closed**, D558) — The owner's audit grid as the
  assistant's method? An example it may draw on, not its method.
- **O284** (**closed**, D558) — Cutting the grid to the game's scope:
  not enforced; the draft's table kept as informative notes.
- **O285** (**closed**, D558) — Where it lives: a verbatim copy at
  [references/grille-audit-pg.md](../references/grille-audit-pg.md); a
  game-scoped English rewrite optional and later.
- **O286** (**closed**, D564, against the recommendation) — How game
  mode is produced. `main` is the game branch, a side dev branch the
  development environment, a dedicated skill the only way `main` is
  updated. Recommended had been the tracked files as game mode (MD1).
- **O287** (**closed**, D565, as recommended) — The GM's memory: the
  local implementation; `autoMemoryEnabled: false` committed in game
  mode.
- **O288** (**closed**, D566, as recommended) — v1.0 gating runs after
  v0.7, with the assistant's stance items.
- **O289** (**closed**, D563: web access allowed, against the
  recommendation; D562's denial superseded) — May the
  assistant use the web (Claude Code's
  `WebFetch` and `WebSearch`, OpenCode's `webfetch` and `websearch`)?
  Recommended: no: its PostgreSQL and tool knowledge is the model's, a
  web tool is one more way for what the players paste to leave, and
  looking things up is the players' own work; its `Bash` can still reach
  the web front with `curl`, on trust. Alternative: allowed, for the
  tools' upstream documentation only. Refs:
  [archive/v0.7/agents.md](archive/v0.7/agents.md) 5.
- **O290** (**closed**, D575, as recommended) — `main`'s history and
  `dev`'s remote (D564).
  `main` can't take a plain merge of `dev` (it would carry the dev-only
  paths). Recommended (MD9): each publish one new commit on `main`
  holding the filtered snapshot, history continuous, nothing rewritten,
  past commits keeping the development material already public; `dev`
  not pushed to the public `origin` (D556), a private remote if a backup
  is wanted. The alternative, rewriting `main`'s history to strip that
  material, needs a force-push that breaks every clone. Refs:
  [archive/v0.7/game-mode.md](archive/v0.7/game-mode.md) 3.
- **O291** (**closed**, D612, as recommended; raised by plan v3, D576)
  — Is the clinic's trap catalogue GM material `main`
  must carry? The carried domain notes list each trap by number with a
  gloss and defer its witness and where it is fixed to v0.5's
  `clinic-traps.md` and the domain specs, which stay in `specs/`. A GM
  composing a clinic scenario on `main`, or judging a report naming a
  trap, has the gloss only. Default (proposed): the notes suffice, as
  the format's "GM notes" rule intends (the traps, each with its class);
  the alternative is a chunk carrying each trap's witness into its
  domain's `docs/gm.md`. Chunk 9 doesn't wait on it. Refs:
  [versions/v0.7/master-spec.md](versions/v0.7/master-spec.md#82-what-main-carries)
  8.2; [archive/v0.7/build-plan.md](archive/v0.7/build-plan.md) chunk 9.
  Closed so: the notes suffice; no chunk carries the witnesses, and the
  first publish no longer waits on it.
- **O300** (**closed**, D607, as recommended) — Do both OpenCode
  definitions start from `"*": deny`? Yes, both: the assistant's 7.4 list
  after it unchanged, the GM's Claude Code tools' match and its eight
  skills by name, closing MCP, `task` and the GM's web tools. The
  alternative (the base for the assistant only, `task: deny` for the GM)
  was not taken. Refs:
  [versions/v0.7/master-spec.md](versions/v0.7/master-spec.md#74-the-assistants-definition)
  7.4, 7.5; [archive/v0.7/build-plan.md](archive/v0.7/build-plan.md) chunk 8.
- **O301** (**closed**, D608, as recommended) — Is a root `AGENTS.md`
  dev-only? Yes, checked: in 8.2, `game-mode/paths` and `publish.py`'s
  8.2 constant, with a fixture test. The alternative (a rule in the
  developer's `CLAUDE.md` only) was not taken. Refs:
  [versions/v0.7/master-spec.md](versions/v0.7/master-spec.md#82-what-main-carries)
  8.2; [archive/v0.7/build-plan.md](archive/v0.7/build-plan.md) chunk 8.
- **O302** (**closed**, D609, as recommended) — G6's two facts beyond
  the known gaps (the machine user's own `~/.claude/CLAUDE.md` in both
  agents' sessions; Claude Code's bundled `plugin-authoring` shown to the
  GM and loading): both recorded as known gaps on the machine owner's
  trust line, 7.7 saying "a bundled or plugin skill"; spec text only. The
  alternative for the second (a hand-kept list of bundled names set
  `"off"`) was not taken. Refs:
  [versions/v0.7/access-model.md](versions/v0.7/access-model.md) 9;
  [versions/v0.7/master-spec.md](versions/v0.7/master-spec.md#77-the-empirical-check) 7.7.
- **O304** (**closed**, D611, as recommended) — The OpenCode
  assistant's folder outside the clone, refused by its `"*": deny` base
  (D610)? Re-allowed: `external_directory: ask` right after the base,
  restoring 6.8 and D554's "anywhere the players like" and matching
  Claude Code's ask; a read outside the clone asks too, the stance
  unchanged; the GM keeps the refusal. The alternatives (narrow 6.8 to a
  folder in the clone; record OpenCode's narrower reach as a dialect
  difference) were not taken. Refs:
  [versions/v0.7/master-spec.md](versions/v0.7/master-spec.md#74-the-assistants-definition)
  7.4, 6.8; [archive/v0.7/build-plan.md](archive/v0.7/build-plan.md) chunk 10.
