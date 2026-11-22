> **Archived 2026-11-22.** v0.7 closed (its release gate passed on 2026-11-21 with the owner's rulings D612 to D615, `v0.7-rg` merged into `dev` as `8877a20`); entries D545 to D547 of the decisions log, verbatim. D548 is v0.6's, archived with it. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`; links to the build plan and the three drafts archived in the same pass were repaired to their archived paths (`archive/v0.7/`), still written from `specs/`.

- **D545 (2026-11-19, owner request, relayed by the coordinator): a game
  assistant, a player-side helper distinct from the GM**, with no access
  to the game's background: player handouts and basic bastion activity
  only, never a database, no file beyond the report and its drafts
  (tracking only when asked), DBA and basic dev knowledge, SQL written
  unverified for the players to run, a reminder of the breach when a
  player hands it database snippets. Not in v0.6 (O274). Now in:
  [game-assistant.md](archive/v0.7/game-assistant.md) 1.
- **D546 (2026-11-19, owner ruling, same relay): the assistant is a skill
  in this repository, `/game-assistant`, on trust,** invoked at the
  repository root as `/game-master` is; its off-limits material is so by
  stance, as D13's light enforcement. Rejected: an exported player
  workspace with deny rules; Claude Code installed on the bastion. Now
  in: [game-assistant.md](archive/v0.7/game-assistant.md) 1, 3.
  *Amended by D559 (an agent, not a skill) (2026-11-19).*
- **D547 (2026-11-19, owner ruling, same relay): the bastion link is a
  fixed, read-only set of reads, never a shell; the assistant's files are
  local,** the players copying the report to `~/report.md`, where the GM
  fetches it. A shell as `player` reaches every database (`~/.pgpass`).
  Rejected: writing into the bastion's home; paste only. The mechanism is
  O275, the set O276. Now in: [game-assistant.md](archive/v0.7/game-assistant.md) 4, 6.
  *Amended by D550 (the player's access, no fixed read set) and D554 (the
  report's location free) (2026-11-19).*
