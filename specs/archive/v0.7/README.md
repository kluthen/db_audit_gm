# v0.7 — archive

Status: archived 2026-11-22. v0.7 released on 2026-11-22: its release
gate passed on 2026-11-21 on `v0.7-rg`, cut from `dev` at `f86a6fe`
with plan v8 and the owner's rulings D612–D615 (items 1 to 4 passed,
item 4 as its dated note says, D614), and `v0.7-rg` was merged into
`dev` (`8877a20`). The release gate's item 5, the first `publish-main`
run producing the first game-mode `main` (master spec 11 item 6), ran
after this archive, on the owner's word: `main` `530ca24` from `dev`
`1463c44`, pushed to origin (D616, live in
[decisions.md](../../decisions.md)). Live summary: the [v0.7 page](../../versions/v0.7/README.md)
and its release notes, the
[v0.7 master spec](../../versions/v0.7/master-spec.md) and its
[access model](../../versions/v0.7/access-model.md).

## Archived files

Kept verbatim; never edited after this pass. The build plan and the
three drafts keep their names and depth (`specs/versions/v0.7/` to
`specs/archive/v0.7/`); the plan's links to `master-spec.md` and
`access-model.md`, which stay in `specs/versions/v0.7/`, no longer
resolve from here, as its notice says; the drafts' links all still
resolve. The decision and question files' links were written from
`specs/`; their links to the build plan and the drafts were repaired to
their archived paths.

| File | Purpose |
|---|---|
| [build-plan.md](build-plan.md) | The v0.7 build plan, v8: ten chunks (8 as 8a and 8b) in four waves, the gates G1 to G7, the release gate. Fully executed; its item 5, the first publish, run after the archive (`main` `530ca24`, D616) |
| [game-assistant.md](game-assistant.md) | The game assistant's draft v4 (GA1…GA27); consolidated into master spec 6 (D573) |
| [agents.md](agents.md) | The agents' draft v3 (AG1–AG6), the GM and the assistant for Claude Code and OpenCode; consolidated into master spec 7 (D573) |
| [game-mode.md](game-mode.md) | Game mode's draft v3 (MD1…MD9), dev mode and game mode, memory, the skills' listing; consolidated into master spec 8 (D573) |
| [decisions-D545-D547.md](decisions-D545-D547.md) | The game assistant's first draft, opened outside v0.6: a player-side helper, a skill on trust, the fixed read set (all three later amended) |
| [decisions-D549-D577.md](decisions-D549-D577.md) | v0.7's drafting (the owner's rulings of 2026-11-19: the version, the assistant's access and stance, game mode, the agents, web access, `main` the game branch, every pending proposal), the review's closures, consolidation and approval, `main`'s history, and wave 1's plan v3 |
| [decisions-D603-D615.md](decisions-D603-D615.md) | v0.7's build from wave 2 (the carried comments, PostgreSQL 19, G6 and its observations, the OpenCode permission bases, `AGENTS.md`, the known gaps, OpenCode's own asks) and the release gate's rulings |
| [open-questions-resolved.md](open-questions-resolved.md) | The register's paragraphs on v0.6's release and v0.7's questions, its closed entry O299, and its section "The game assistant" with every closed entry (O274–O291, O300–O302, O304) |

The decision ranges stop around D601, v0.6's last, left live (below);
D548, D578–D600 and D602 are v0.6's, archived with it. D616 (v0.7
released) and D617 (ISS-009 to v0.8), written after this pass, are
live in [decisions.md](../../decisions.md): these files stay verbatim.

## Where it now lives

Every archived decision is stated as fact in a live document, or marked
as history or a build record. Paths are relative to `specs/`. "MS" is
`versions/v0.7/master-spec.md` and "AM" `versions/v0.7/access-model.md`,
followed by their section numbers; "page" is `versions/v0.7/README.md`;
"roadmap" is `versions/README.md`; "register" is `open-questions.md`;
"build plan (archived)" is `archive/v0.7/build-plan.md` and "wave log"
`versions/v0.7/wave-log.md`. "History" marks a process or
build-sequencing ruling with no standing content, or a ruling a later
one replaced; "build record" points to the archived plan and the wave
log, and through them to the code or skill that now carries a build
ruling. Where the drafts and the master spec disagree, the master spec
is current.

| ID | Ruling | Now lives in |
|---|---|---|
| D545 | A game assistant, a player-side helper distinct from the GM, with no access to the game's background | MS 1, 6.1–6.9; AM 2; `concept.md` "Actors" |
| D546 | The assistant a skill, `/game-assistant`, on trust | History: amended by D559 (an agent); the trust kept, MS 6.3, 15 |
| D547 | A fixed read-only set of reads on the bastion; the assistant's files local | History: amended by D550 (the player's access, no read set) and D554 (the report's location free); MS 6.4, 6.8 |
| D549 | v0.7, the game assistant its subject, game mode joining it | roadmap; page "Goal" |
| D550 | The player's access, on trust; two trust lines | MS 6.3, 15; AM 2, 5; `planes-and-access.md` "The game assistant (from v0.7)" |
| D551 | The assistant a coach | MS 6.12 |
| D552 | Reminders graded by criticality; its own SQL minimised by design | MS 6.7, 6.9 |
| D553 | The assistant always available, no initiator switch | MS 6.1 |
| D554 | No communication between the assistant and the GM; the report's location free | MS 6.8, 6.11 |
| D555 | The GM leaks no game data through memory | MS 8.5; `gm-stance.md` (its opening) |
| D556 | Dev mode and game mode; only game mode is pushed | MS 8.1, 8.4, 16 |
| D557 | A game played from a fresh clone, never the development checkout | MS 7.6, 8.1; `gm-stance.md` (its opening) |
| D558 | The owner's audit grid informative, a verbatim copy; a rewrite optional and later | MS 2 "Out of scope", 6.15, 16; `../references/grille-audit-pg.md` |
| D559 | The assistant an agent allowed no skill, in both tools | MS 6.1, 7.4, 15; `formats.md` "The agents and the game branch (from v0.7)" |
| D560 | The GM an agent too, its skill split into a core file and workflow skills | MS 3, 7.5; `gm-stance.md` (its opening); `formats.md` "The agents and the game branch (from v0.7)" |
| D561 | Claude Code and OpenCode both supported, kept in step by hand | MS 7.1, 7.2 |
| D562 | The assistant has no web access | History: superseded by D563 |
| D563 | The assistant has web access, under its stance | MS 6.6, 7.4, 15 |
| D564 | `main` the game branch, a `dev` branch, one skill the only way `main` changes | MS 8.1, 8.3, 15 |
| D565 | Automatic memory off in game mode | MS 8.5 |
| D566 | v1.0 gating after v0.7, with the assistant's stance items | roadmap "v1.0 gating"; MS 11 item 10, 12 |
| D567 | The assistant's actor, knowledge and purview (GA1–GA8, GA23) | MS 3, 6.2, 6.4, 6.5 |
| D568 | Its SQL, reminders and bounds (GA9, GA10, GA13, GA22) | MS 6.7, 6.9, 6.13 |
| D569 | Its stance with the game and the GM, and on the web | MS 6.6, 6.10, 6.11, 6.14 |
| D570 | The skills' listing: session-only `skillOverrides`, settled by the empirical check | MS 7.4, 7.6, 7.7 |
| D571 | The agents' definitions (AG1–AG6) | MS 7.3–7.7 |
| D572 | The drafts' review closures | MS 6.3–6.5, 6.9, 6.10, 7.4, 7.7, 8.2, 8.3; AM 5, 9 |
| D573 | v0.7 consolidated into its master spec and access model | History (process): MS and AM status lines |
| D574 | The master spec, access model and build plan v1 approved | MS and AM status lines; build plan (archived) G1, G2 |
| D575 | `main`'s history never rewritten, one snapshot commit per publish; `dev` off the public remote | MS 16; build plan (archived) G5 |
| D576 | Chunk 9 inserted, rewriting the carried GM docs' links into `specs/` and `tools/tests/` | MS 8.2. History (build sequencing): build plan (archived) chunk 9 |
| D577 | `SECURITY_TODO.md` dev-only | MS 8.2; `game-mode/paths` |
| D603 | Chunk 9 also rewrites two `fault.yaml` comments naming `tools/fake_aging/calibrate.py` | MS 8.2. Build record: build plan (archived) chunk 9; wave log |
| D604 | The master spec says PostgreSQL 19 in 6.2 and 6.7 | MS 6.2, 6.7 |
| D605 | Chunk 8 builds the GM's refusal of a session holding the assistant's work | MS 6.11, 7.7. Build record: build plan (archived) chunk 8; wave log |
| D606 | G6's observations beyond 7.7 raise O300–O302 | History: O300–O302 closed by D607–D609 |
| D607 | Both OpenCode definitions start from `"*": deny` | MS 7.4, 7.5; AM 5, 8 |
| D608 | A root `AGENTS.md` dev-only | MS 8.2, 10; `game-mode/paths` |
| D609 | The machine user's `~/.claude/CLAUDE.md` and the bundled `plugin-authoring` known gaps | AM 9; MS 7.7; page "Known limits" |
| D610 | OpenCode's `external_directory` and `doom_loop` asks, refusals under the base, known behaviour | MS 7.4, 7.5; AM 9 |
| D611 | The OpenCode assistant re-allows `external_directory: ask` | MS 7.4, 7.5; AM 9 |
| D612 | O291 closed: the carried domain notes suffice | History: build plan (archived) "Release gate"; the domain notes as the format's GM notes describe them (`formats.md`) |
| D613 | O299 done: the owner's grid amended, the copy refreshed | MS 6.15; `../references/grille-audit-pg.md` |
| D614 | v0.7 releases with 7.7 rerun live in Claude Code only; OpenCode's live run deferred | MS 7.7, 11 item 4, 12, 16; page "Deferred"; roadmap "v1.0 gating"; register O305 |
| D615 | Master spec 10's Claude Code load check the headless `claude -p --agent` run | MS 10 |

Resolved questions, each living where its deciding decision lives (row
above):

| Questions | Resolved by |
|---|---|
| O274 | D549 |
| O275, O276 | D550 |
| O277 | D551 |
| O278 | D552 |
| O279 | D553 |
| O280, O281 | D554 |
| O282 | D570 |
| O283–O285 | D558 |
| O286 | D564 |
| O287 | D565 |
| O288 | D566 |
| O289 | D562, superseded by D563 |
| O290 | D575 |
| O291 | D612 |
| O299 | D601 (ruled), D613 (done) |
| O300 | D607 |
| O301 | D608 |
| O302 | D609 |
| O304 | D611 |

O303 was never used.

## Left in place

| Document | Role | Referrers |
|---|---|---|
| `specs/versions/v0.7/README.md` | The version's page: goal, release notes, what is deferred, known limits, the release (2026-11-22, `main` `530ca24`) | `specs/README.md`, `specs/versions/README.md`, the archived decisions |
| `specs/versions/v0.7/master-spec.md` | The contract for what v0.7 built, amended through the build and at the release gate; v1.0's baseline | `specs/versions/README.md`, `specs/open-questions.md` (O305), `specs/README.md`, the page, the archived plan, decisions and questions |
| `specs/versions/v0.7/access-model.md` | The master spec's companion, a delta on v0.6's; in force for v0.7 games | `specs/README.md`, the page, the master spec, the archived decisions and questions |
| `specs/versions/v0.7/wave-log.md` | Execution record, but code and a skill cite it: `game-mode/publish.py` and `.claude/skills/publish-main/SKILL.md` name its capture W1, items 2, 4 and 5 | `game-mode/publish.py`, `.claude/skills/publish-main/SKILL.md`, the page ("Release gate results"), the archived plan |

The wave log stays live, as v0.3's to v0.6's do: `publish-main`'s
script and skill cite it by path, and those are game-mode files the
first publish carried, so moving it would mean editing them in this
pass. Its line 3 link to the build plan was repaired to the archived
path; its later mentions of `build-plan.md` and the drafts by name
record what was true when written and are left as they are.

## Carried forward

- Every open question stays live in
  [open-questions.md](../../open-questions.md) with its ID: O2, O5, O10
  to O12, O16, O20, O23 to O25, O29 to O31, O38, O48, O49, O52 to O54,
  O130, O136, O138, O231, O232, O249, O270, O298 and O305. O305 is
  v0.7's: OpenCode's live rerun, a proposed v1.0 gating candidate (D614).
- D601 stays live in [decisions.md](../../decisions.md) until what it
  rules is done: O298 (pgaudit loaded in `lab` and `portal` in a later
  build touching the clinic) and ISS-009. O299, the third, was done at
  v0.7's release gate (D613).
- **ISS-009** (the scenario document template's gaps): D601 placed its
  fix in v0.7, but no v0.7 chunk built it; still open, the owner
  retargeted it to v0.8 on 2026-11-22 (D617).
- **The first publish**: the release gate's item 5, master spec 11 item
  6, done after this pass on 2026-11-22: `main` `530ca24` from `dev`
  `1463c44`, pushed (D616); on the
  [v0.7 page](../../versions/v0.7/README.md#release-gate-results).
- Open issues: ISS-002 (O270), ISS-006 (in progress), ISS-007, ISS-008,
  ISS-009.
- v1.0 gating, in the [roadmap](../../versions/README.md#v10-gating):
  v0.7's additions (D566): the stance check-list's game assistant items
  in each of Claude Code and OpenCode, the blind reads possibly run as
  the assistant; and the candidate O305 (D614).
- Known limits in the
  [v0.7 page](../../versions/v0.7/README.md#known-limits): the bundled
  `plugin-authoring` visible to the GM in Claude Code and the machine
  user's `~/.claude/CLAUDE.md` in both agents' sessions (D609); the
  assistant's limits its stance. Deferred (master spec 16): a
  game-scoped English rewrite of the audit grid, a fourth way of
  handing in the report, whether the blind reads run as the assistant.
