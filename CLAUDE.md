# db_audit_gm: the developer's checkout

This is `dev`, the development branch: specs, issues, tests and the
build's tools live here, beside the game. `main` is the game branch,
played from a fresh clone. It changes only through the `publish-main`
skill (`game-mode/publish.py`), which builds `main`'s tree from a `dev`
commit minus the dev-only paths of `game-mode/paths`, with this file,
`README.md` and `.claude/settings.json` replaced by game mode's
(`game-mode/CLAUDE.md`, `game-mode/README.md`, `game-mode/settings.json`).
Never push without the owner's word.

The specification starts at `specs/README.md`; the open issues are in
`issues/`.

## Two dialects, kept by hand

Each agent (the game master, the game assistant) has one definition per
tool: `.claude/agents/<agent>.md` for Claude Code and
`.opencode/agents/<agent>.md` for OpenCode. **A change to one is carried
to the other by hand, in the same commit**; there is no automated sync,
and no note sits among the agent files, where a tool would read it as an
agent (v0.7 master spec 7.1). The game assistant's Claude Code session
settings, `.claude/game-assistant.settings.json`, have no OpenCode file:
OpenCode's definition carries its permissions itself.

A skill holds one workflow's procedure, pulled in on demand; stance that
runs across an agent's workflows stays in its core file, the agent
definition.

## Game mode

- `game-mode/README.md` and `game-mode/CLAUDE.md` load into every
  session of a game clone, the assistant's included: they hold no
  development matter and no spoiler (`game-mode/spoiler-words`, the fault
  names), and `publish.py --check-only` refuses them otherwise.
- A game is never played from this checkout: `tools/play` refuses to
  start on `dev` without `--dev`, which only the build's tests and gates
  use.

## Dependency security

This project lists the technologies it runs on in `.tech` (platforms,
versions, accepted risks); package dependencies are read from the
lockfiles. Known vulnerabilities land in `SECURITY_TODO.md` from the daily
`cve-watch` sweep. `security-advisor` keeps both; leaders call it before
and after any dependency change.
