# v0.7 — the game assistant

Status: draft v5. **Released** on 2026-11-22: the first `publish-main`
run, from `dev` `1463c44` on the owner's word, made `main` `530ca24`,
the first game-mode `main`, pushed to origin (D616). **Release gate
passed** on 2026-11-21 on `v0.7-rg` (D612–D615), merged into `dev`
(`8877a20`). **Archived** on 2026-11-22: the
build plan, the three drafts, the decisions and the resolved questions
in [archive/v0.7/](../../archive/v0.7/README.md); this page, the
master spec, the access model and the [wave log](wave-log.md) stay.
**Consolidated** on 2026-11-19 into the
[master spec](master-spec.md) and its [access model](access-model.md)
(D573), after an independent review of the drafts (REJECT, ten
findings, all closed: D572); the [build plan](../../archive/v0.7/build-plan.md) v1 written
the same day; all three **approved** by the owner the same day,
`main`'s history settled (D574, D575). Where the drafts (archived) and
the master spec differ, the master spec wins. Opened on 2026-11-19
(D549), after v0.6 and before v1.0.

## Goal

A player-side helper for the game, the **game assistant**: a DBA
colleague who coaches the players, with the player's access and none of
the game's background (D545, D546, D550–D554). The GM and the assistant
both become agent definitions, for Claude Code and OpenCode (D559–D561);
the assistant may use the web to check versions and the tools'
behaviour, under its stance (D563).
And, raised with it, the
repository played from in **game mode**, its memory kept clean of game
data (D555–D557).

## Documents

| Document | What |
|---|---|
| [master-spec.md](master-spec.md), [access-model.md](access-model.md) | The consolidated deliverable and its companion, as amended through the build and at the release gate |
| [wave-log.md](wave-log.md) | The execution record: every wave, capture, gate and the release gate run; kept live, as code and skills cite it |
| [archive/v0.7/](../../archive/v0.7/README.md) | Archived: the [build plan](../../archive/v0.7/build-plan.md) (v8, four waves, ten chunks), the drafts [game-assistant.md](../../archive/v0.7/game-assistant.md), [game-mode.md](../../archive/v0.7/game-mode.md) and [agents.md](../../archive/v0.7/agents.md), the decisions and the resolved questions |

Source kept in the tree: the owner's audit grid,
[references/grille-audit-pg.md](../../../references/grille-audit-pg.md),
informative (D558).

## Open

O305 (D614): OpenCode's live rerun of the empirical check, deferred
from the release gate for want of a live OpenCode model, a candidate
for [v1.0 gating](../README.md#v10-gating). Every other question of
v0.7 is closed (O291 by D612, O299 done by D613); all four waves are
merged into `dev`, and the release gate (`v0.7-rg`) ran on 2026-11-21
(below). The first `publish-main` run (master spec 11 item 6) made
`main` `530ca24` on 2026-11-22, pushed (D616).

Carried from v0.6 and still open at v0.7's release: O298 (D601), and
[ISS-009](../../../issues/ISS-009_20261120_scenario_document_template_gaps.md),
which D601 placed in v0.7 and which no v0.7 chunk built; the owner
retargeted it to v0.8 on 2026-11-22 (D617).

## Release notes

v0.7, released 2026-11-22 (`main` `530ca24`, pushed; D616); release
gate run on 2026-11-21 on `v0.7-rg`, cut from `dev` at
`f86a6fe` once wave 4 had merged, with plan v8 and the owner's rulings
D612–D615: on armenelos, every Docker run under the host lock and a
sleep inhibitor, each item under 30 minutes, no full game and no aging
run (master spec 10, 12). The bricks: `bastion` 0.7.0 (its player
documentation only); every other brick at its v0.6 version.

### What v0.7 delivers

- **The game assistant** (D545–D554, D563): a PostgreSQL DBA colleague
  any player may start, with the player's access and none of the game's
  background, coaching rather than solving; graded reminders on what
  players paste; the web for versions and the tools' behaviour; no
  channel to the GM (master spec 6). In Claude Code,
  `.claude/agents/game-assistant.md` and its session file
  `.claude/game-assistant.settings.json` (every GM skill off, the
  automatic memory off, `psql`, `docker` and `gmctl` denied as speed
  bumps); in OpenCode, `.opencode/agents/game-assistant.md` on a
  `"*": deny` base (7.4).
- **The GM as an agent** (D559–D561): `game-master.md` in both
  dialects; the `game-master` skill split into its core file and four
  workflow skills, `game-master-setup`, `game-master-restart`,
  `game-master-evaluation` and `game-master-feedback`, with `gmctl.md`
  as a reference, beside the four helpers; what the GM does is
  unchanged (7.5). Both agents refuse a session holding the other's work
  (6.11).
- **`tools/play`** (7.6): starts either agent by name, in Claude Code or
  with `--opencode`; writes the GM's session settings at each launch
  (every skill not its own off, bundled skills and the automatic memory
  off, a warning naming any enabled plugin); refuses a checkout on `dev`
  without `--dev`.
- **Game mode** (8): `main` the game branch, `dev` the development
  branch (created at `main` 820a756); the `publish-main` skill and
  `game-mode/publish.py` with its checks; the game-mode `README.md`,
  `CLAUDE.md` and `.claude/settings.json`, the dev-only path list and
  the spoiler word list.
- **The owner's audit grid** at `references/grille-audit-pg.md`,
  informative, the sampling block named as the read-only session's one
  exception (6.15, D613).
- **`bastion` 0.7.0**: "The game assistant" in the player
  documentation, how to start it and the shared connection.
- **The topic documents**: formats.md v37, gm-stance.md,
  planes-and-access.md and concept.md state v0.7; v1.0 gating's list
  gains the assistant's stance items (D566).
- **Tests**: the launcher's (23) and `publish-main`'s (37) unit tests;
  the unit suite 1591 OK, 2 skipped.

### Release gate results

1. **The definition of done, items 1 to 10, on the merged code: met,
   but item 6**, which is the release gate's last step (below), met on
   2026-11-22 (item 5). Every
   agent definition loads in its tool: OpenCode 1.18.32 lists
   `game-assistant (primary)` and `game-master (primary)`, and
   `opencode debug agent` resolves 7.4's and 7.5's rules; the headless
   Claude Code 2.1.330 runs answer with the assistant's six tools and no
   skill, and the GM's five tools, its eight skills and the bundled
   `plugin-authoring` (the known gap). Item 4 is met as its dated note
   says (D614): G6's OpenCode answers stand.
2. **The empirical check (7.7) live in Claude Code: as 7.7 expects.**
   The assistant lists none of the GM's eight skills and invokes none
   (no Skill tool); the GM hides and refuses the user-level
   `issue_management` and still shows and loads the bundled
   `plugin-authoring`. No consequence to apply.
3. **Tests: PASS.** The unit suite 1591 OK, 2 skipped (388 s); `sh -n`
   on 352 shell files and `py_compile` on 488 Python files, no failure;
   the GM agent's regression smoke through `tools/play gm --dev`, on
   `bookshop-new-server`, 19 PASS, 0 FAIL in 21 s, judged PASS by the GM
   against the answer key; `bastion` 0.7.0's image build and stack test,
   137 PASS, 0 FAIL in 94 s; `doc-ids lint spec`, `doc-get lint plan`
   and `publish.py --check-only` clean.
4. **Release notes**: these.
5. **The first publish** (DoD item 6): **done 2026-11-22** (D616).
   `publish.py --check-only` found nothing on the release commit; on
   the owner's word ("Publish and push") the driver ran `publish-main`
   from `dev` `1463c44`, making `main` `530ca24`, `publish.py`
   reporting no finding; its tree holds no `specs/`, `issues/`,
   `game-mode/`, `publish-main` or `SECURITY_TODO.md`, and game mode's
   settings have `autoMemoryEnabled: false`. Pushed to origin, a
   fast-forward (`7a62c54..530ca24`) carrying v0.6's 50 unpushed
   commits (D575); `dev` has no upstream.

Details in the [wave log](wave-log.md#release-gate-run--2026-11-21).

### Deferred

From the release gate, for want of a live OpenCode model (D614, O305,
a candidate for [v1.0 gating](../README.md#v10-gating)):

- the empirical check (7.7) rerun in OpenCode on a live model, its three
  bullets: the assistant and the GM's skills, the GM and a skill not its
  own, and the questions on `CLAUDE.md`, memory and switching agents;
  OpenCode's answers stay those of G6's run on a recording stand-in
  model;
- 6.11's refusals after a real switch of agents in a running OpenCode
  session, the GM's (chunk 8a's risk) among them.

Also deferred (master spec 16): a game-scoped English rewrite of the
audit grid; a fourth way of handing in the report; whether v1.0
gating's blind reads run as the assistant.

### Known limits

The access model's known gaps
([access model](access-model.md#9-known-gaps) 9), of which:

- **The bundled `plugin-authoring` skill stays visible in the GM's
  Claude Code session**, and loads when invoked, registering an MCP
  server: `disableBundledSkills` and `skillOverrides` don't reach it,
  and the launcher's warning names plugins only (D609). On the trust
  line of whoever owns the machine; the GM's definition says it uses no
  skill but its own, and at the gate it called `plugin-authoring` not
  its own.
- The machine user's own `~/.claude/CLAUDE.md` loads into both agents'
  sessions, in both tools (D609).
- The assistant's limits are its stance; its speed bumps are partial.
