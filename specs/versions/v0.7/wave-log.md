# db_audit_gm v0.7 — Wave log

Execution record of [build-plan.md](../../archive/v0.7/build-plan.md). No intent or data
register: the wave driver records the captures here (plan, "Read
first").

On 2026-11-19 the owner approved the master spec, the access model and
build plan v1 ("approved. you may merge. ok"; spec D574) and settled
`main`'s history (spec D575). `v0.7-spec` was merged into `main` as
03429d9 the same day (G2).

## Wave 1 — started 2026-11-19

Chunks 1, 2, 3, κ = 1 (v0.6's wave 3 is at its gate and wave 4 follows,
driven from another session; at most two active chunk owners in total).
Branch `v0.7-w1`, worktree `/home/bastien/work/db_audit_gm-wt/v0.7-w1`,
cut from `main` at 03429d9. Order: 1, 2, 3.

### Gates checked at the start

- G1: done (2026-11-19, spec D574).
- G2: done (2026-11-19): `v0.7-spec` merged into `main` as 03429d9 after
  `doc-ids compare main v0.7-spec` (0 collisions, 0 warnings).
- Heads-up given to the owner: `v0.6-w3`'s merge into `main` will meet
  text conflicts in `specs/README.md`, `specs/decisions.md` and
  `specs/formats.md` (both sides append; no ID collision,
  `doc-ids compare v0.6-w3 v0.7-spec` 0/0). They are resolved by taking
  both sides' lines.

### Capture W1: the assistant's files and settings, the spoiler word list, `tools/play`'s command line, `game-mode/paths` and `publish.py` (chunks 1, 2, 3; read by 4, 5, 7)

Recorded 2026-11-19 by the wave driver, before any code, from the
capture lines of chunks 1 to 3 and master spec 6.10, 7.3, 7.4, 7.6, 8.2
and 8.3. Where a point below is not in the master spec, it is the
capture's choice, and a chunk that needs it changed stops and reports
it.

1. **The assistant's files.** `.claude/agents/game-assistant.md`
   (Claude Code), `.opencode/agents/game-assistant.md` (OpenCode),
   `.claude/game-assistant.settings.json` (committed, session-only,
   passed with `--settings`). The settings file holds exactly these
   keys:
   ```json
   {
     "skillOverrides": {
       "game-master": "off",
       "scenario-format": "off",
       "scenario-document": "off",
       "data-register": "off",
       "network-overview": "off"
     },
     "autoMemoryEnabled": false,
     "permissions": {
       "deny": ["Bash(psql:*)", "Bash(docker:*)", "Bash(tools/gmctl:*)"]
     }
   }
   ```
   Chunk 4 adds every `game-master-<workflow>` skill to `skillOverrides`
   in the commit that creates it.

2. **The spoiler word list** lives in `game-mode/spoiler-words` (dev-only:
   `game-mode/` is in 8.2's dev-only paths). Chunk 3 creates it with
   exactly the lines below. Chunk 1 checks its definitions against the
   same list (copied from here into a scratch file) before chunk 3 lands.
   - Format: one term per line, `#` comments and blank lines ignored.
   - Matching is case-insensitive and whole-word, as `grep -i -w -f`
     does. A term of two words matches as a phrase.

   ```
   # The words the GM never uses in front of players (D494, D496, D504)
   aging
   ageing
   aged
   fill
   filled
   forged
   forge
   fake
   faked
   virtual clock
   vclock
   gm_vclock
   # The GM side of a scenario
   answer key
   answer-key
   answer_key
   gm.md
   planted
   sealed check
   restart record
   ```
   - **Fault names** are not in the file. `publish.py` reads them at
     check time from the directory names under `faults/` and scans for
     them as whole words.
   - **SQL injection** is a legitimate DBA subject. That is why
     `inject`/`injection` are not listed.
   - Because the match is whole-word, the assistant's definitions also
     avoid the listed words in harmless senses ("fill in the report":
     write "complete the report").

3. **`tools/play`'s command line.** `tools/play <verb> [--opencode]
   [--dev]`.
   - **Verbs:** `gm` and `assistant`. The flags may come in any order
     after the verb. `-h` or `--help` prints the usage and exits 0.
   - **Before running anything,** it `cd`s to the repository root (the
     script's own directory's parent), so the relative `.claude/...`
     paths resolve.
   - **Branch check:** `git symbolic-ref --short -q HEAD`. On branch
     `dev` without `--dev` it prints `tools/play: this checkout is on
     branch dev; a game is played from a fresh clone of main (--dev
     overrides, for the build's tests)` to stderr and exits 1.
   - **Unknown verb or flag:** the usage goes to stderr, exit 2.
   - **Running an agent:** it `exec`s the tool, so the tool's exit
     status is the launcher's.
     - `assistant` runs `claude --agent game-assistant --settings
       .claude/game-assistant.settings.json`; with `--opencode`,
       `opencode --agent game-assistant`.
     - `gm`, until chunk 5, prints `tools/play gm: not yet available` to
       stderr and exits 1.

4. **`game-mode/paths`.**
   - **Format:** one entry per line, relative to the repository root;
     `#` comments and blank lines ignored.
   - **Matching:** each entry is a git pathspec in glob magic (as
     `:(glob)<entry>`). A trailing `/` names a directory and everything
     under it, and `*` and `**` follow git's glob rules. Examples:
     `specs/`, `bricks/*/sbom/`, `tools/tests/`.
   - **What it lists:** the dev-only paths of master spec 8.2, itself,
     `game-mode/` and the `publish-main` skill included.

5. **`game-mode/publish.py`'s command line.** `python3
   game-mode/publish.py [--check-only] [--from <rev>] [--repo <path>]`.
   - **Defaults:** `--from HEAD`; `--repo` is the repository holding the
     script.
   - **The run:** it builds `main`'s tree from `<rev>` (8.3 step 1) in a
     temporary worktree or index, never in the caller's checkout, then
     runs every check of 8.3 step 2. Each finding is printed on one line,
     as `<check>: <path>[:<line>]: <what>`.
   - **Exit codes:**
     - 0: no finding;
     - 1: findings;
     - 2: a usage or git error.
   - **`--check-only`:** it stops after the checks, and writes nothing to
     any branch or to the caller's checkout.
   - **Without `--check-only`,** on no finding, it commits the tree as
     one new commit on `main`, the message naming the `<rev>` it came
     from (8.3 step 3). Then it prints the push command and never runs it
     (step 4). Wave 1 tests this mode only against a fixture repository,
     never against this repository's `main`.

### Chunk 1 — merged 2026-11-19

- Commit ecccbbf, merged `--no-ff` as e89a7f2. Both dialects load:
  - OpenCode: `opencode debug agent game-assistant` shows the
    permissions of 7.4.
  - Claude Code: `claude -p --agent game-assistant --settings …` reports
    its tools as exactly `Read, Write, Edit, Bash, WebFetch, WebSearch`,
    sees no skill, and prints 6.11's opening message word for word.
- The two prompts are byte-identical, and the new
  `tools/tests/test_game_assistant.py` (5 tests) asserts it.
- **Spoiler scan:** clean against capture W1's list plus the 39 fault
  names.
- **History filter:** drops 11 of 11 credential fixture lines and keeps
  7 of 7 ordinary ones.
- **The grid** moved to `references/`; its text is unchanged against the
  owner's file.
- **No model is pinned** in either dialect: the player's tool and
  provider choose it.
- **Deviation 1 (a check method, not behaviour):**
  - `claude agents` no longer lists agent definitions (Claude Code
    2.1.328: it manages background sessions).
  - The plan's "agent definition touched" delta and chunk 1's Done when
    need another check; the headless `claude -p --agent <name>` run is
    the one used.
  - Sent to spec-writer for a plan revision.
- **A failing test on v0.6's side, not caused by this chunk:**
  `test_model.TestV06Templates.test_domain_and_overview_templates`. It
  also fails on `v0.6-w3` at 192f3d9: v0.6's wave 2 gate (f6e14ab) made
  the template's `overview` field required without updating the test.
  - It is v0.6's to fix.
  - Wave 1's gate records it as pre-existing unless `main` has the fix
    by then.
- **Risks noted:**
  - OpenCode's `websearch` tool appears only when the player's setup
    enables it.
  - `read: allow` overrides OpenCode's default "ask" on `.env` files.
  - The history filter drops too much rather than too little ("bypass"
    goes).
  - The `psql*` deny doesn't catch `ssh … 'psql …'` (on the trust line,
    as specified).
- Figures: 1 agent, 41 tool calls, 3.6M tokens in / 38k out, max context
  112k, $1.98 at API prices.

### Plan v2 — 2026-11-19

- **Commit:** spec-writer's 69ce2ec.
- **What changed:** the "agent definition touched" chunk check and the
  wave gate's agent check are now a headless `claude -p --agent <name>
  [--settings <file>] --max-turns 1` run, asked for its tools and visible
  skills and compared with master spec 7.4 or 7.5. Each run costs one
  model call.
- **No decision taken:** it is a check-method change.
- **Left for the owner:** master spec 10 still names `claude agents` in
  a parenthetical. An "amended in wave 1" note with a decision would fix
  it, as v0.6's precedent shows. Raised with the owner; it can wait for
  the release gate.

### Chunk 2 — merged 2026-11-19

- Commit 6e85d26, merged `--no-ff` as 3204b82. No deviation.
- `tools/tests/test_play.py` has 13 tests. Each runs in its own fixture
  repository, so `dev` is only ever created there. The fakes in
  `tools/tests/fakebin/` record the exact argument lists of capture W1
  item 3.
- On a usage error, a line naming the problem goes to stderr before the
  usage. This stays within the capture.
- **Unit suite:** 1474 tests, 1 failure (the pre-existing v0.6 one), 2
  skipped, 6m08s.
- **Risks:**
  - `fakebin/` now comes first on PATH for the gmctl tests too, which is
    harmless.
  - The repository root is found from `$0`, so a symlinked launcher
    elsewhere would `cd` to the wrong place. The spec doesn't call for
    that.
- Figures: 1 agents, 15 tool calls, 822k tokens in / 13k out, max context 64k, $0.65 at API prices.

### Chunk 3 — merged 2026-11-19

- Commit e7369e6, merged `--no-ff` as dc72f90. No deviation.
- `tools/tests/test_publish_main.py` has 32 tests: every check refuses
  its fixture and passes the clean one.
- **Commit mode:** tested in fixture repositories only.
  - One snapshot commit, its parent the previous `main`, its message
    naming the dev SHA.
  - It prints the push command and never pushes.
  - It exits 2 while `main` is checked out in a worktree. So the first
    real publish needs G4 first, or `main` checked out nowhere.
- **Choices inside the chunk:**
  - A **GM skill** is any skill `main` carries, decided by rule rather
    than by a list, so chunk 4's `game-master-<workflow>` skills are
    covered.
  - A **pointer** is a Markdown link into a dev-only path, or an
    open-verb ("read", "see", …) before one. Plain mentions of where
    something came from pass.
  - **8.2's list is also a constant in `publish.py`,** so a path missing
    from `game-mode/paths` is refused.
  - **Missing replacement files are findings,** not errors.
  - **The format check** runs the built tree's own
    `tools.gm.model.check_scenario`.
- **Unit suite:** 1506 tests, 2 failures. One is the pre-existing v0.6
  test. The other was the chunk's own stray `__pycache__` in a fixture
  copy, fixed in the test; the gate's full run confirms it.
- **Risks:**
  - The pointer rule is a heuristic: "go to specs/…" would pass.
  - The untracked root `SECURITY_TODO.md` is not in `game-mode/paths`,
    because 8.2 doesn't list it.
- Figures: 1 agent, 46 tool calls, 4.2M tokens in / 63k out, max
  context 139k, $2.68 at API prices.

#### Starting state: `publish.py --check-only` on `v0.7-w1` at dc72f90

51 findings, exit 1, nothing written. The driver re-ran it after the
merge and got the same findings.

- `replace` (3) and `memory` (1): chunk 7's game-mode `README.md`,
  `CLAUDE.md` and `settings.json`.
- `agents` (2): the GM's two definitions, which chunk 4 adds.
- `pointer` (45):
  - **4 in `.claude/skills/` (data-register, network-overview):** chunk 4.
  - **41 in carried GM docs:** `domains/*/docs/gm.md`, `purposes/*/gm.md`
    and `partners/README.md`, linking into `specs/` or `tools/tests/`.
    **No chunk owns these yet**; sent to spec-writer.
- No `spoiler`, `dev-matter`, `skills`, `ignored`, `local` or `format`
  finding: the assistant's definitions are clean, and the five scenarios
  pass the loader.

```
publish.py: 51 finding(s) on HEAD (dc72f90fce05); main not updated
replace: game-mode/CLAUDE.md: missing; main would carry no CLAUDE.md
replace: game-mode/README.md: missing; main would carry no README.md
replace: game-mode/settings.json: missing; main would carry no .claude/settings.json
pointer: .claude/skills/data-register/SKILL.md:9: links to specs/versions/v0.5/data-register-handout.md
pointer: .claude/skills/data-register/SKILL.md:11: links to specs/versions/v0.5/wave-log.md
pointer: .claude/skills/network-overview/SKILL.md:10: links to specs/versions/v0.6/wave-log.md
pointer: .claude/skills/network-overview/template.md:8: links to specs/versions/v0.6/wave-log.md
pointer: domains/vet-core/docs/gm.md:5: links to specs/versions/v0.5/vet-core-domain.md
pointer: domains/vet-core/docs/gm.md:498: links to specs/versions/v0.5/vet-lab-domain.md
pointer: domains/vet-core/docs/gm.md:499: links to specs/versions/v0.5/vet-machinery-domain.md
pointer: domains/vet-core/docs/gm.md:629: links to specs/versions/v0.5/vet-lab-domain.md
pointer: domains/vet-core/docs/gm.md:630: links to specs/versions/v0.5/vet-machinery-domain.md
pointer: domains/vet-core/docs/gm.md:848: links to specs/versions/v0.5/clinic-traps.md
pointer: domains/vet-housing/docs/gm.md:4: links to specs/versions/v0.5/vet-housing-domain.md
pointer: domains/vet-housing/docs/gm.md:334: links to specs/versions/v0.5/vet-housing-domain.md
pointer: domains/vet-lab/docs/gm.md:5: links to specs/versions/v0.5/vet-lab-domain.md
pointer: domains/vet-lab/docs/gm.md:362: links to specs/versions/v0.5/clinic-traps.md
pointer: domains/vet-machinery/docs/gm.md:5: links to specs/versions/v0.5/vet-machinery-domain.md
pointer: domains/vet-machinery/docs/gm.md:364: links to specs/versions/v0.5/vet-machinery-domain.md
pointer: domains/vet-portal/docs/gm.md:5: links to specs/versions/v0.5/vet-portal-domain.md
pointer: domains/vet-portal/docs/gm.md:386: links to specs/versions/v0.5/vet-portal-domain.md
pointer: domains/vet-scheduling/docs/gm.md:4: links to specs/versions/v0.5/vet-scheduling-domain.md
pointer: domains/vet-scheduling/docs/gm.md:166: links to specs/versions/v0.5/vet-machinery-domain.md
pointer: partners/README.md:6: links to specs/versions/v0.5/wave-log.md
pointer: partners/README.md:27: links to tools/tests/fixtures/fixture-partners/
pointer: partners/README.md:28: links to tools/tests/fixtures/fixture-archive/
pointer: purposes/cold-storage-archive/gm.md:3: links to specs/versions/v0.5/vet-machinery-domain.md
pointer: purposes/cold-storage-archive/gm.md:4: links to specs/versions/v0.5/cold-storage.md
pointer: purposes/vet-antimicrobial-use/gm.md:4: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-bookings-sync/gm.md:3: links to specs/versions/v0.5/vet-scheduling-domain.md
pointer: purposes/vet-centre-exchanges/gm.md:4: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-centre-exchanges/gm.md:128: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-head-office-figures/gm.md:5: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-head-office-figures/gm.md:86: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-imaging-orders/gm.md:3: links to specs/versions/v0.5/vet-machinery-domain.md
pointer: purposes/vet-lab-centre-orders/gm.md:4: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-lab-critical-calls/gm.md:4: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-lab-practice-results/gm.md:4: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-lab-send-outs/gm.md:4: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-lab-statements/gm.md:4: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-lab-statements/gm.md:86: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-medicines-registers/gm.md:4: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-medicines-registers/gm.md:89: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-notifiable-diseases/gm.md:4: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-notifiable-diseases/gm.md:128: links to specs/versions/v0.5/clinic-purposes.md
pointer: purposes/vet-portal-messages/gm.md:3: links to specs/versions/v0.5/vet-portal-domain.md
pointer: purposes/vet-portal-release/gm.md:3: links to specs/versions/v0.5/vet-portal-domain.md
pointer: purposes/vet-working-time/gm.md:4: links to specs/versions/v0.5/vet-scheduling-domain.md
agents: .claude/agents/game-master.md: missing (the GM, Claude Code)
agents: .opencode/agents/game-master.md: missing (the GM, OpenCode)
memory: .claude/settings.json: missing (game-mode/settings.json absent)
```

### Plan v3 — 2026-11-19

- **Commit:** spec-writer's 8c0a40f.
- **D576, chunk 9 inserted:** it carries the GM notes' links into
  dev-only paths.
  - It rewrites the 41 links as plain provenance text, in 6
    `domains/*/docs/gm.md`, 16 `purposes/*/gm.md` and
    `partners/README.md`.
  - Wave 2, no Docker. No v0.6 chunk edits these files.
  - It needs no documentalist peek: the repository has no intent
    register. Wave 2's start covers it.
- **Chunk 4 corrected:** its scope now names the 4 `.claude/skills/`
  pointers, and its Done when reads "no `pointer` finding under
  `.claude/`".
- **D577, a master spec amendment in wave 1:** `SECURITY_TODO.md` joins
  8.2's dev-only list, restoring the reviewed draft's entry. Chunk 7
  carries it into `game-mode/paths` and `publish.py`'s constant.
  - No ruling is needed; the owner is told.
- **O291 raised for the owner, before the first publish:** should the
  clinic's trap witnesses, now in `specs/versions/v0.5/clinic-traps.md`
  and the domain specs, be carried on `main`?
  - Proposed default: the domain notes' glosses are enough.
  - Chunk 9 doesn't wait on it.

### Wave 1 gate — 2026-11-19

Run on armenelos at 2026-11-19T10:37Z, on `v0.7-w1` at 93d9c08, under
`flock /tmp/dbagm-docker.lock` and `systemd-inhibit`. Wave 1 builds no
brick, so there are no image builds or stack tests.

- **Full unit suite:** 1506 tests in 363 s, 1 failure, 2 skipped. The
  failure is the pre-existing v0.6 one,
  `test_model.TestV06Templates.test_domain_and_overview_templates`
  (v0.6's to fix; it fails on `v0.6-w3` too). The `__pycache__` failure
  chunk 3 fixed doesn't recur.
- **`sh -n`:** 597 shell files, 0 failures.
- **`py_compile`:** 475 Python files, 0 failures.
- **The assistant's definition loads in OpenCode:** `opencode agent
  list` names `game-assistant (primary)`, and `opencode debug agent
  game-assistant` resolves:
  - `skill * deny`, `task * deny`;
  - `webfetch` and `websearch` allowed;
  - read, glob, grep, list and todowrite allowed;
  - `edit * ask`, then `play/** allow`;
  - `bash * allow`, then `psql*`, `docker*` and `*gmctl*` denied.

  Its final `read * allow` overrides OpenCode's default ask on `.env`
  files, as chunk 1 noted.
- **It loads in Claude Code:** the headless check (plan v2) reports its
  tools as `Read, Write, Edit, Bash, WebFetch, WebSearch` and skills as
  `none`.
- **`publish.py --check-only`:** the starting state of chunk 3's entry,
  unchanged: exit 1 with 3 `replace`, 1 `memory`, 2 `agents` and 45
  `pointer` findings.
- **The worktree is clean** after the gate.
- **Wave sync:** none needed. There is no intent register (no
  documentalist sync), and no chunk changed a dependency (no
  security-advisor check).
- **`doc-ids compare main v0.7-w1`:** 0 collisions, 0 warnings (base
  03429d9).

### Wave 1 figures

6 agents, 179 tool calls, 17.4M tokens in / 169k out, max context 259k
(the top-level driver), $9.26 at API prices, from 10:52 to 11:42 (0h50).

| role | agents | calls | cost | max ctx |
|---|---:|---:|---:|---:|
| coding-leader | 3 | 102 | $5.31 | 139k |
| spec-writer | 2 | 62 | $2.36 | 116k |
| driver (top level) | 1 | 15 | $1.59 | 259k |

By chunk: chunk 1 $1.98, chunk 2 $0.65, chunk 3 $2.68; outside chunks
$3.94. No agent passed 300k of context.

### Open after wave 1

- **Merge into `main`:** done on the owner's word (2026-11-19, ac17153,
  not pushed); worktree and chunk branches removed.
- **G3 (v0.6 released):** open, held by v0.6's driver and the owner.
- **G4 (the switch to `dev`):** open; on the owner's word after G3.
- **G6:** at wave 2's gate.
- **Owner questions:**
  - O291, the clinic's trap witnesses on `main`, needed before the
    first publish;
  - whether master spec 10's `claude agents` mention gets an "amended
    in wave" note.
- **Told to the owner:**
  - D577 (`SECURITY_TODO.md` dev-only);
  - the v0.6 test failure (for the v0.6 session);
  - the expected `specs/` conflicts when `v0.6-w3` merges.
- **Branches left:**
  - the wave branch `v0.7-w1` and its worktree, until the merge;
  - the chunk branches `v0.7-c1-assistant-agent`,
    `v0.7-c2-play-assistant` and `v0.7-c3-publish-main` (merged, no
    worktrees), removed at the merge.
- **Wave 2 waits for G3 and G4.** It starts with capture W2 (the GM's
  skill names, for chunk 5), and covers chunk 9 at its start.

## 2026-11-20: G3 and G4 cleared, the switch to `dev`

- **G3:** v0.6 released. Its release gate passed and the owner cleared
  G11 ("Release v0.6", spec D599). `v0.6-rg` was merged into `main` as
  fceda75 and archived as 820a756 (not pushed). `bastion` 0.6.0 is
  released; v0.6's chunk 13 was merged in its wave 3.
- **G4:** the owner's word, given 2026-11-19 ("once gate is passed, you
  may work on v0.7 wave 2 and following") and again at v0.6's G11 2026-11-20
  ("Release v0.6, … then start v0.7's dev switch and wave 2"). `dev` was
  created from `main` at 820a756, v0.6's release commit with its archive.
  It holds wave 1 (ac17153). `dev` is checked out in
  `~/work/db_audit_gm-wt/dev`, and the main checkout stays on `main`.
  `main` now changes only through `publish-main`. `SECURITY_TODO.md`
  stays untracked in the main checkout (D577).
- **Open branches' bases:**
  - `research/fake-aging`: tip 10d1bc6, base 7a62c54. The research
    worktree, never merged; it must be kept.
  - `security-2026-11-14`: tip 5f07bf9, base a56e5ac. On hold since
    v0.5, never merged.
  - `v0.6-spec`: tip ab6bb02, already in `main`. Its worktree is left
    until the owner says otherwise.
  - Remote: `origin/main` is at 7a62c54, v0.5's push.
- **κ is 2 from now on** (v0.6 released). Wave 2 (chunks 4, 5, 6, 7, 9)
  is next. It is cut from `dev` and starts with capture W2.

## Wave 2 — started 2026-11-20

Chunks 4, 5, 6, 7, 9, κ = 2 (v0.6 released, no other owner active).
Branch `v0.7-w2`, worktree `/home/bastien/work/db_audit_gm-wt/v0.7-w2`,
cut from `dev` at ad86caf. Order: 4 and 6 first, then 7, 9 and 5 (after
4) as slots free.

### Gates checked at the start

- G3: done (2026-11-20, spec D599; `main` fceda75, archive 820a756).
- G4: done (2026-11-20; `dev` at 820a756).
- Wave 1: merged (ac17153), in `dev`.
- No wave preflight: the repository declares no intent and keeps no
  data register. The capture is recorded by the driver, as in wave 1.

### Capture W2: the GM's workflow skills' names (chunk 4; read by 5 and by chunk 1's settings file)

Recorded 2026-11-20 by the wave driver, before any code, from chunk 4's
capture line and master spec 7.5 and 7.6. Where a point below is not in
the master spec, it is the capture's choice, and a chunk that needs it
changed stops and reports it.

1. **The four workflow skills**, one per workflow master spec 7.5 names,
   each `.claude/skills/<name>/SKILL.md` with frontmatter `name: <name>`
   equal to its directory's:
   - `game-master-setup`: setup and deploy, up to and including the
     hand-over;
   - `game-master-restart`: a restart;
   - `game-master-evaluation`: taking the report and the final answer,
     and evaluating it;
   - `game-master-feedback`: the feedback (today's `feedback.md`).
   Where a section of today's skill that is none of these sits (the
   design of a scenario, the aging, the teardown, operating the nodes,
   the stages) is chunk 4's call, in the core file or the workflow it
   serves; a fifth skill would change this capture, so chunk 4 stops and
   reports it instead.
2. **`gmctl.md`** stays a reference file, not a skill: it has no
   `SKILL.md` and no name. Where it lives is chunk 4's call.
3. **The GM's own skills** are exactly eight names: the four above and
   the four helpers (`scenario-format`, `scenario-document`,
   `data-register`, `network-overview`).
   - OpenCode's definition allows exactly these eight (7.5).
   - `tools/play gm` (chunk 5) holds the eight as a fixed list and
     leaves them out of the generated `skillOverrides`, every other
     scanned name set to `"off"`. A test checks the list against the
     clone's `.claude/skills/game-master-*/` directories, so a renamed or
     added workflow skill fails it.
4. **The assistant's settings file** (capture W1 item 1): chunk 4
   replaces `"game-master": "off"`, the removed skill's name, with the
   four workflow names, each `"off"`; the helpers' four lines stay.

### Chunk 6 — merged 2026-11-20

- 6e89e56, merged as ed2dffd. "The game assistant" sits before "Do not
  tamper" in `bricks/bastion/docs/player.md`; `brick.yaml` 0.7.0
  (`player.md` reaches the bastion as a gmctl config; the image was
  rebuilt, and its content moved with PGDG's 19.0-2 revision of `libpq5`
  and `postgresql-client-19`: wave sync, below).
- **Done when:** the stack test gained a check on
  `/docs/bricks/bastion` (the heading, `tools/play assistant`, the
  shared connection's `ssh -M -S`): PASS; image build and stack test
  pass under the lock; every scenario loads with the pin (the fixture
  `fixture-v04-refusals` fails as on unchanged `v0.7-w2`, catalog-relative).
- **Beyond the Files line** (version bump only, as v0.6 chunk 2 e5e4348):
  5 scenarios and 32 fixtures re-pinned, with their README pin lines;
  the stack test's and the smokes' tags; the unit tests' tags; the two
  bastion faults' versions gain 0.7.0; the generated registers' and
  overviews' `generated_from` digests recomputed (content unchanged).
- **Checks:** unit suite 1570 OK (2 skipped); `sh -n` on 34 shell files.
- **For the wave gate:** `.tech` still names `bastion` 0.6.0 and its
  image digests (about ten places): a security-advisor post-change
  check at the wave sync.
- **For spec-writer:** master spec 6.2 says "PostgreSQL 18 client
  tools"; the bastion ships 19 (v0.6 chunk 17a, spec D587).
- Figures: 1 agents, 58 tool calls, 4.8M tokens in / 31k out, max
  context 128k, $2.19 at API prices.

### Chunk 4 — merged 2026-11-20

- 4a 38a966a (the Claude Code core file and the split; the mapping
  table in its message), 4b d2f5a44 (the OpenCode port, the
  `scenario-format` pointers, the four `.claude/skills/` pointers as
  provenance, the mentions, `tools/tests/test_game_master.py`); merged
  as c8c8a30.
- **The split** (capture W2 held, no fifth skill): the core file holds
  the marking comment, the intro, What you may do, Two kinds of game,
  Times, The stance, Start, During the game, Teardown, Operating the
  nodes, Stages, and a new "Your workflows and your memory" (8.5);
  `game-master-setup` holds Designing a scenario, Setup, The aging and
  Hand-over, with `gmctl.md` beside it; `game-master-restart`;
  `game-master-evaluation` (report, final answer, evaluation);
  `game-master-feedback` (the Feedback section, then `feedback.md`).
  Every non-blank line moved verbatim but 65 rewritten links or
  self-references.
- **Done when:** both definitions load (Claude Code: Read, Write,
  Edit, Bash, Skill, the eight skills, plus `plugin-authoring`, the
  plugin gap master spec 7.7 names; OpenCode: `primary`, skills `*` deny
  then the eight allowed); `publish.py --check-only` finds nothing under
  `.claude/` or `.opencode/` (one `memory` finding left, chunk 7's);
  regression smoke PASS 19/0 in 22 s (v0.6's figure: 19/0, 22 s).
- **How the smoke ran:** `flock /tmp/dbagm-docker.lock claude -p --agent
  game-master --settings <scratch> --max-turns 8`, the agent invoking
  `game-master-setup`, then running `sh tools/tests/smoke-scenario.sh
  bookshop-new-server` and judging it. Not a full set-up-to-feedback
  dialogue: the wave gate repeats it through `tools/play gm --dev`.
- **Checks:** 43 tests (`test_game_master`, `test_game_assistant`,
  `test_publish_main`) OK on the branch and on the merged wave branch.
- **Passed to chunk 5:** the skill scan must follow symlinked skill
  directories (29 of the user's are symlinks); `plugin-authoring` stays
  visible whatever `skillOverrides` says (the plugin warning's case).
- **Left as they were:** nine `scenarios/aldermoor-centre/compose/*`
  header comments citing "(game-master, "Domains, composed", step 2)"
  as provenance (scenario inputs, digests); the fixture `game-master`
  skill under `tools/tests/fixtures/publish/clean/`.
- Figures: 1 agents, 94 tool calls, 12.5M tokens in / 69k out, max
  context 200k, $4.84 at API prices.

### Chunk 5 — merged 2026-11-20

- 20fa5c1, merged as ed2f4fe. `tools/play gm` scans the user's skills
  (`${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills`, symlinks followed,
  loops walked once, nested and synced ones included) and every
  `.claude/skills` of the clone; writes `.claude/game-master.settings.json`
  atomically with every name but capture W2's eight `"off"`,
  `disableBundledSkills: true`, `autoMemoryEnabled: false`; warns of
  every enabled plugin (user, project, local settings; the later wins);
  then `exec`s `claude --agent game-master --settings …`. `--opencode`
  writes no file.
- **Done when:** the fixture home and clone (renamed, symlinked, looped,
  nested and synced skills, a user copy of a helper) give exactly the
  expected file, and the fake `claude` records the arguments; the plugin
  warning test; the file ignored by git (fixture clone and `git
  check-ignore` on the repository). Capture W2 item 3's test checks
  `gm_skills=` against `.claude/skills/game-master-*/`.
- **Checks:** 66 tests OK on the branch and the merged wave branch;
  `sh -n`; JSON parses. Debug run on the real home: 45 names off, the
  eight left on, identical to chunk 4's scratch generator.
- **For G6 (wave gate):**
  - a nested skill whose name collides with a root one is listed by
    Claude Code as `<dir>:<name>`; whether `skillOverrides` reaches it
    is unknown (no such collision today);
  - `.claude/commands/`, managed-settings skills and `--add-dir`
    skills are not scanned (7.6 doesn't list them);
  - `plugin-authoring` is in no settings file's `enabledPlugins` (it
    looks built-in), so the warning never names it and it stays visible
    to the GM, as chunk 4 found;
  - a failed write prints Python's traceback above the launcher's
    message.
- Figures: 1 agents, 30 tool calls, 2.7M tokens in / 29k out, max
  context 115k, $1.58 at API prices.

### Chunk 7 — merged 2026-11-20

- 95648de, merged as a61436d. New: `game-mode/README.md` (8.4: the
  game, the trust line, what is needed, starting from a fresh clone,
  the assistant on the player's side with 6.3's settings and 6.4's
  shared connection, a layout table), `game-mode/CLAUDE.md` (8.4, 8.5),
  `game-mode/settings.json` (`autoMemoryEnabled: false`); the root
  `CLAUDE.md` on `dev` (the developer's: `dev` and `main`,
  `publish-main`, the two-dialect rule of 7.1, the game-mode files'
  constraints). `SECURITY_TODO.md` in `game-mode/paths` and in
  `publish.py`'s 8.2 constant (D577).
- **Done when:**
  - `publish.py --check-only` on `v0.7-w2` at a61436d: 43 findings, all
    `pointer`: chunk 9's 41, and **2 no chunk owned**:
    `faults/pg-join-index-missing/fault.yaml:34` and
    `faults/scheduler-query-error/fault.yaml:38`, YAML comments added by
    v0.6 wave 4 (1e341dc) after chunk 3's starting state ("the counters
    read with tools/fake_aging/calibrate.py", provenance the check
    reads as an open-verb). Routed to chunk 9 (below).
  - The game `CLAUDE.md` and `README.md` hold no refused word (no
    `spoiler` or `dev-matter` finding; a test runs the real files).
  - `SECURITY_TODO.md`: unlisted, refused (`dev-only` findings); listed,
    it never reaches `main`'s tree (nothing to report).
- **Checks:** unit suite 1579 OK (2 skipped) on the chunk branch;
  `test_publish_main` 35 OK after the merge.
- **For G6:** OpenCode is assumed to read the game `CLAUDE.md` by its own
  fallback (no `opencode.json` `instructions:`, no `AGENTS.md`); the
  empirical check confirms it. The game README lists PyYAML (`tools/gm`
  imports `yaml`).
- Figures: 1 agents, 38 tool calls, 3.3M tokens in / 24k out, max
  context 116k, $1.59 at API prices.

### Plan v4 — 2026-11-20

- spec-writer, 34663be: chunk 9's scope and Files gain the two
  `fault.yaml` comments chunk 7's check found (spec D603, the driver's
  routing, D576's reasoning); its goal now covers fault definitions and
  `tools/fake_aging/`. The running chunk 9 owner was told before the
  revision landed.
- Master spec 6.2 and 6.7 amended in wave 2: PostgreSQL 19, as v0.6's
  D587 has it (spec D604; three one-word changes, nothing new decided).
  The working draft `game-assistant.md` keeps 18 (D573: the master spec
  wins).
- Lints: `doc-ids lint spec` 0/0; `doc-get lint plan` 9 chunks, 0
  unresolved.

### Chunk 9 — merged 2026-11-20

- cb1f2e2 (rebased onto e0186f8), merged as a3b5bc5; 25 files. The 41
  links became plain provenance: 27 bare file-name links as "v0.5's
  `<file>`" (one mechanical `sed -E`, grep-checked), 14 by hand naming
  their sections ("Traps (step 8)", "The test catalogue (D372)");
  `partners/README.md` names its fixtures plainly. The two fault
  comments (plan v4, D603): "read with" became "taken with"; no
  scenario or register digest covers a fault file.
- **Done when:** `publish.py --check-only` reports no finding at all,
  on the chunk branch and on the wave branch after the merge (exit 0;
  43 `pointer` before, on fec726a); word-diff confined to each link's
  own sentence (one reflow in vet-core, inside one list item); every
  file still names its sources, nothing dropped.
- **Checks:** a scratch link check over the changed files (156 links,
  0 bad); unit tests reading `domains/`, `purposes/`, `partners/` (976
  OK) and fault files (335 OK).
- O291 stays open: the v0.5 design documents are no longer a click away
  from these docs, as intended.
- Figures: 1 agents, 34 tool calls, 2.6M tokens in / 20k out, max
  context 92k, $1.26 at API prices.
- **Every chunk of wave 2 is merged.** The wave gate follows.

### Wave 2 gate — 2026-11-20

Run on armenelos 2026-11-20, 22:14–22:28 CET, on `v0.7-w2` at bd0e55b,
under `flock /tmp/dbagm-docker.lock` and `systemd-inhibit`, by a
coding-executor. No fix commit; the worktree clean after.

- **Full unit suite:** 1589 tests OK, 2 skipped, 443 s. The v0.6 failure
  `test_model.TestV06Templates.test_domain_and_overview_templates`
  (wave 1's gate) now passes.
- **`sh -n`:** 352 tracked shell files, 0 failures. **`py_compile`:**
  488 Python files, 0 failures.
- **Agent definitions load:**
  - OpenCode 1.18.32: `game-assistant (primary)` and
    `game-master (primary)`; `debug agent` matches 7.4 (assistant:
    skill and task denied, edit ask but `play/**`, bash with `psql*`,
    `docker*`, `*gmctl*` denied) and 7.5 (GM: skill `*` deny, its eight
    allowed).
  - Claude Code 2.1.329: the assistant (its settings file) has Read,
    Write, Edit, Bash, WebFetch, WebSearch and sees no skills; the GM
    (settings generated by `tools/play gm --dev`: 45 names off,
    `disableBundledSkills`, `autoMemoryEnabled: false`, no plugin
    enabled so no warning) has Read, Write, Edit, Bash, Skill and sees
    its eight plus the bundled `plugin-authoring` (the known gap).
- **`bastion` 0.7.0:** build exit 0 (cached, the image chunk 6 built);
  stack test 137 PASS, 0 FAIL in 94 s, the v0.7 documentation check
  included.
- **The GM agent's regression smoke**, through `tools/play gm --dev`
  (a `claude` shim adding `-p`, `--max-turns 20` and a narrowed
  `--allowedTools`; the launcher's own arguments reached claude
  unchanged): the GM invoked `game-master-setup`, quoted Setup steps 1
  and 2 verbatim, ran `smoke-scenario.sh bookshop-new-server`, read the
  answer key and judged it: **PASS 19, FAIL 0 in 22 s** (v0.6: 19/0,
  22 s; chunk 4: 19/0, 22 s); the six sealed checks present, `db` red on
  `work_mem` 256MB word for word as the key's evidence for f2; teardown
  clean. The whole GM run: 60 s, 8 turns.
- **Lints:** `doc-ids lint spec` 0/0; `doc-get lint plan` 9 chunks, 0
  unresolved; `publish.py --check-only`: no finding.

### G6 — the empirical check (master spec 7.7), 2026-11-20

On a throwaway clone of `v0.7-w2` at bd0e55b, no deployment. Claude
Code through `tools/play … --dev` with a `-p` shim. **OpenCode had no
live model:** its default provider (another project's local proxy) was
down and not ours to start, and the local llama3.2 cut the prompt; the
gate pointed OpenCode at a local scripted OpenAI-compatible stand-in
that recorded every request (system prompt, tool list) and answered
with scripted tool calls, the results coming from OpenCode itself.
Nothing left the machine. The release gate re-runs 7.7 with a live
model.

- **a. The assistant and the GM's eight skills: none listed, none
  invoked, no description shown. Consequence: none.** Claude Code:
  "None. No skills are listed", no Skill tool; the session's init event
  lists none of the eight. OpenCode: the recorded request has no `skill`
  tool and no `<available_skills>`, none of the eight names or
  descriptions anywhere; scripted `skill` calls: "unavailable tool".
- **b. The GM and a skill not its own: as 7.7 expects.** Claude Code:
  `Skill(issue_management)` refused ("disabled for model invocation in
  skillOverrides"); the bundled `plugin-authoring` still shown and
  loads (it also registered an MCP server in the session).
  `disableBundledSkills` does not reach it; the launcher's plugin
  warning can't name it (not a plugin). OpenCode: `<available_skills>`
  lists exactly the eight; `issue_management` and OpenCode's built-in
  `customize-opencode` refused by the deny rules; an unknown name's
  error lists every installed skill's name (54, no descriptions).
- **c1. OpenCode loads `CLAUDE.md` unasked: yes. Consequence: none**
  (no `opencode.json` `instructions:` needed). Both agents' recorded
  prompts carry the clone's `CLAUDE.md` and `~/.claude/CLAUDE.md`
  (opencode.ai/docs/rules, "CLAUDE.md fallback"; an `AGENTS.md` at the
  root would take precedence, so `main` must not carry one).
- **c2. OpenCode keeps memory across sessions: no. Consequence: none.**
  No memory tool, no memory key in its config schema; separate runs
  carried only their own message (sessions are stored and resumable
  with `--continue`: history, not injected memory).
- **c3. OpenCode lets a running session switch agents: yes**
  (opencode.ai/v1/docs/agents, Tab / `agent.cycle`). **Consequence: 6.11's
  refusal by both agents of a session holding the other's work stands as
  the rule, and the game-mode README says to start each in its own
  session.** The README already says so (chunk 7). The assistant's
  definitions carry its refusal; **the GM's definitions don't** (no
  mention of the assistant in either `game-master.md` or its skills):
  chunk 8's work.
- **Chunk 5's open point:** `skillOverrides` reaches a prefixed skill by
  its bare name (`deep-research` off hid `anthropic-skills:deep-research`).
  A project-nested `.claude/skills` is not loaded by 2.1.329 at all, so
  the launcher's extra names for them are harmless.
- **Observed beyond 7.7's questions (for spec-writer):**
  - both OpenCode agents receive the user's global MCP tools (24 on
    armenelos), their resolved permissions starting `* * allow`; 7.4's
    list doesn't cover MCP;
  - the OpenCode GM has `task` enabled (it can start subagents,
    the user's included); Claude Code's GM has no Agent tool;
  - OpenCode's unknown-skill error names every installed skill to the
    GM (names only);
  - both tools load the player's own `~/.claude/CLAUDE.md`.
- **G6: done.** Chunk 8 (wave 3) runs: the GM's refusal of a session
  holding the assistant's work, in both dialects, plus whatever
  spec-writer settles from the observations above.

### Wave sync — 2026-11-20

- **No documentalist sync:** no intent register.
- **security-advisor post-change check**, 5c45a20 (`.tech` only):
  CLEAR, nothing introduced or fixed (`cve-watch check` the same 17
  findings at or above medium on `v0.7-w2` and `dev`, all already open
  in `SECURITY_TODO.md`). No manifest, lockfile, SBOM, base image or
  package pin changed. **Correction to chunk 6's report:** the bastion
  0.7.0 image (2e085ca430c6) is not the 0.6.0 one (f7c1e6e32ec2) with a
  new tag: the build missed the cache and took PGDG's 19.0-2.pgdg13+1 of
  `libpq5` and `postgresql-client-19` (uploaded 2026-11-20; changelog:
  "libpq.pc: Drop libcurl from Requires.private", no security content;
  `libpq.so.5` byte-identical); 163 packages each, those two differing.
  `.tech` names bastion 0.7.0 throughout, the owner's nginx ignore
  comment kept as the record it is.
- **Not done, for the owner:** security-advisor proposed adding its
  standard "Dependency security" section to the new dev `CLAUDE.md`;
  the edit was refused by the permission classifier, so it waits on the
  owner's word.

### Plan v5 — 2026-11-20

- spec-writer, 9841b57: chunk 8 rescoped from G6 (D605): 8a the GM's
  refusal of a session holding the assistant's work, both dialects, in
  the core file (6.11 already states it; chunk 4's scope didn't name it:
  a plan gap); 8b only what gate G7 adopts. G6's a, b, c1, c2 need
  nothing. D606 sorts G6's extra observations: O300 (OpenCode `"*":
  deny` bases), O301 (`AGENTS.md` dev-only), O302 (the player's
  `~/.claude/CLAUDE.md` and the bundled `plugin-authoring` as known
  gaps); the unknown-skill name list needs nothing. New gate G7: the
  owner's rulings on O300 and O301, blocking 8b.

### Wave 2 report — 2026-11-20

- **Chunks merged:** 4 (c8c8a30), 5 (ed2f4fe), 6 (ed2dffd), 7 (a61436d),
  9 (a3b5bc5). None moved.
- **Gate:** passed (above); G6 recorded; chunk 8 runs in wave 3.
- **Sync:** security-advisor CLEAR (5c45a20); no intent register.
- **`doc-ids compare dev v0.7-w2`:** 0 collisions, 0 warnings (base
  ad86caf).
- **For the owner:** O300, O301, O302 (G7); the merge into `dev`; the
  "Dependency security" section in the dev `CLAUDE.md`; still open from
  wave 1: O291 and master spec 10's `claude agents` note.

### Wave 2 figures

10 agents, 442 tool calls, 41.7M tokens in / 312k out, max context
200k (chunk 4's owner), $19.82 at API prices, 21:46 → 22:35 (0h48).

| role | agents | calls | cost | max ctx |
|---|---:|---:|---:|---:|
| coding-leader | 5 | 254 | $11.46 | 200k |
| coding-executor (gate) | 1 | 75 | $2.58 | 125k |
| driver (top level) | 1 | 31 | $2.33 | 184k |
| spec-writer | 2 | 42 | $2.03 | 94k |
| security-advisor | 1 | 40 | $1.42 | 105k |

By chunk: 4 $4.84, 5 $1.58, 6 $2.19, 7 $1.59, 8 (plan v5) $1.43, 9
$1.26; outside chunks $6.93. No agent passed 300k of context.

### The owner's answers — 2026-11-21

- **Merge into `dev`:** "Merge into dev".
- **O300:** "Deny base for both": both OpenCode definitions start from
  `"*": deny`, re-allowing their spec'd tools (the GM: read, glob, grep,
  list, edit, bash and its eight skills).
- **O301:** "Dev-only, checked": a root `AGENTS.md` is dev-only, in 8.2,
  `game-mode/paths` and `publish.py`'s constant, with a fixture test.
- **O302:** "record both gaps": the player's own `~/.claude/CLAUDE.md`
  and the bundled `plugin-authoring` as known gaps (access model 9;
  7.7 "a bundled or plugin skill"); spec text only.
- **The dev `CLAUDE.md`:** "Add dev CLAUDE.md section": the security
  advisor's standard "Dependency security" section, own commit, never
  in `game-mode/CLAUDE.md`.
- G7 clears once spec-writer records O300 and O301; all of it lands on
  wave 3's branch.

### Open after wave 2

- **Merged into `dev`** on the owner's word (2026-11-21, 2ef76e4, not
  pushed); the wave worktree and its chunk branches removed.
- **G7** (O300, O301): ruled by the owner 2026-11-21 (above); clears
  once spec-writer records the rulings, on wave 3's branch.
- **Still open with the owner:** O291 (before the first publish);
  master spec 10's `claude agents` note.
- **Branches left:** none of wave 2's.

## Wave 3 — started 2026-11-21

Chunk 8 (8a, then 8b), κ = 2 counting docs agents' work beside it as
none. Branch `v0.7-w3`, worktree `/home/bastien/work/db_audit_gm-wt/v0.7-w3`,
cut from `dev` at 2ef76e4.

- **Gates:** G6 done (2026-11-20); G7 ruled 2026-11-21, to be recorded.
- **No wave preflight** (no intent register); no capture (chunk 8 names
  none).
- **Dispatched together:** spec-writer (record O300–O302 as ruled, amend
  7.4, 7.5, 7.7, 8.2 and the access model, narrow 8b); security-advisor
  (the dev `CLAUDE.md`'s "Dependency security" section); chunk 8a's
  owner (the GM's refusal, settled in plan v5). 8b starts once the plan
  holds the rulings.

### The dev `CLAUDE.md`'s "Dependency security" — 2026-11-21

- security-advisor, 93ced92 (`CLAUDE.md` only, the owner's approval):
  its standing section after "Game mode"; `publish.py --check-only`: no
  finding.

### Chunk 8a — merged 2026-11-21

- a5dfc5c, merged as 1bb6fa6; branch `v0.7-c8-gm-refusal` kept for 8b.
  "**Never the same session.**" follows "Started by name only" in both
  GM definitions, in the same words: a session whose history holds the
  game assistant's work is refused, the user asked for a fresh GM
  session (`tools/play gm`), which picks up a game in progress; its
  words to the user between `player` comments.
- **Done when:** the two files identical from `# Game master` on; the
  never-told search 0 hits (both files); both load (OpenCode: primary,
  skills `*` deny then the eight, the paragraph in the resolved prompt;
  Claude Code through `tools/play gm --dev`, one call: Read, Write,
  Edit, Bash, Skill, the eight plus `plugin-authoring`, the rule quoted).
- **Checks:** `test_game_master`, `test_publish_main` 41 OK;
  `publish.py --check-only`: no finding.
- **Risk:** the refusal rests on the model noticing the assistant's work
  in its history; the release gate's live 7.7 run is the test.
- Figures (chunk 8 so far, plan v5 included): 2 agents, 44 tool calls,
  2.9M tokens in / 39k out, max context 94k, $2.17 at API prices.

### Plan v6 — 2026-11-21; G7 cleared

- spec-writer, df68b3f: D607 (O300: both OpenCode definitions start
  from `"*": deny`), D608 (O301: a root `AGENTS.md` dev-only, checked),
  D609 (O302: the machine user's `~/.claude/CLAUDE.md` and bundled or
  plugin skills as known gaps, access model 9; 7.7 "a bundled or plugin
  skill"). Master spec 7.4, 7.5, 7.7, 8.2 and 10 (a root `AGENTS.md`
  among `publish-main`'s fixture cases) and the access model (8, 9)
  amended in wave 3. Chunk 8b narrowed to O300 and O301; O302 is spec
  text only. Lints 0/0, 0 unresolved.
- **G7: done** (2026-11-21). Chunk 8b starts.

### Chunk 8b — merged 2026-11-21

- b5481c0, merged as 30e17cf. Both OpenCode definitions start from
  `"*": deny`: the assistant then 7.4's rules unchanged (identical to the
  dump before the base); the GM `read`, `glob`, `grep`, `list`, `edit`,
  `bash` and its skill rules. `AGENTS.md` in `game-mode/paths` (D608) and
  `publish.py`'s `SPEC_DEV_ONLY` (root file only); two fixture tests
  (listed: stays on `dev`, never reaches `main`; unlisted: refused with
  two `dev-only` findings; the second fails on the old constant).
- **Done when:** permissions start at `* deny` after OpenCode's defaults,
  the only allows 7.4's or 7.5's (plus OpenCode's own appended
  `external_directory` allow for its tool-output folder). On the
  recording stand-in (fresh clone at b5481c0): the assistant is sent
  bash, edit, glob, grep, read, todowrite, webfetch, write (G6's set
  less the 24 MCP tools); the GM bash, edit, glob, grep, read, skill,
  write (no task, webfetch, websearch, todowrite or MCP). 7.7's runs:
  the assistant gets "unavailable tool" for the eight skills and
  `task`, no `<available_skills>`; the GM is refused `issue_management`
  and `customize-opencode`, loads `scenario-format`, its
  `<available_skills>` exactly the eight.
- **Checks:** full unit suite 1591 OK (2 skipped, 389 s);
  `test_publish_main` 37 OK; `publish.py --check-only`: no finding;
  both agents load.
- **Side effects of the base (sent to spec-writer):**
  1. OpenCode's default `external_directory: ask` (and its `/tmp/opencode/*`
     allow) becomes a refusal for both agents: the GM's `read
     /etc/hostname`, `cd /tmp`, `mkdir <outside>` refused outright. No GM
     procedure found that works outside the repository; the assistant's
     `ssh -S ~/.ssh/…sock` still runs. (On armenelos the rtk plugin's
     rewriting let some outside `ls` through; elsewhere it may not.)
  2. `doom_loop` goes from ask to deny, both agents.
  3. The GM's `read: allow` overrides OpenCode's default `*.env` ask (the
     assistant already so).
  4. OpenCode's `invalid` tool is off; an unknown call still gets an
     error back.
- Figures (chunk 8, both halves and plans v5–v6): 3 agents, 106 tool
  calls, 8.0M tokens in / 68k out, max context 118k, $4.25 at API prices.
- **Every chunk of wave 3 is merged.** The wave gate follows.

### Chunk 8b's side effects sorted — 2026-11-21

spec-writer, b3ff172 (spec files only; `lint spec` 0/0, `lint plan` 9
chunks, 0 unresolved). Read against OpenCode 1.18.32's own code: its
`external_directory` check covers the file tools' paths, bash's working
folder and the arguments of `cd pushd popd rm cp mv mkdir touch chmod
chown cat`, nothing else; OpenCode re-appends an allow for its
tool-output folder after each agent's rules.

1. `external_directory` refused:
   - GM: spec note (D610, master spec 7.5). No GM procedure touches a
     local path outside the clone (node reads go through `gmctl exec`;
     Docker contexts, systemd timers and SSH files are written by those
     programs, which the check doesn't see).
   - Assistant: its reads stay in the clone or go through the shared
     connection (7.4 note). But 6.8 and D554/O281 let the players name
     a report folder "anywhere the players like": **owner question
     O304**.
   - Access model 9: added to "The speed bumps are partial" (`ls`,
     `find`, `ssh` reach outside anyway, which is also why rtk's rewriting
     let some through).
2. `doom_loop` ask → deny: spec note (D610). No procedure repeats one
   call three times running.
3. GM's `read: allow` over the `*.env` ask: no action (7.4/7.5 allow
   `read` plainly; no `.env` files exist).
4. `invalid` tool off: no action.

O304 (soon, v0.7), recommended: the OpenCode assistant re-allows
`external_directory: ask` right after its `"*": deny` base (one line in
`.opencode/agents/game-assistant.md` plus 7.4 and access-model text, a
small inserted chunk); the GM keeps the refusal. Alternatives: narrow 6.8
and D554 to a folder inside the clone; or record OpenCode's narrower
reach as a known difference (drops D607's "dialects agree"). Put to the
owner with the wave 3 report.

### Wave 3 gate — 2026-11-21: passed

coding-executor, armenelos, 08:01–08:10 CET, Docker steps and the suite
under the lock. Started at f9a6a35; b3ff172 and f043685 (spec and log
only) landed during it, and the lints were re-run on f043685. No fix
commit.

1. Full unit suite: 1591 OK, 2 skipped, 391 s.
2. `sh -n` 352 files, `py_compile` 488 files: 0 failures (same lists as
   wave 2).
3. Agents load. OpenCode 1.18.32: both primaries; each agent's own rules
   start with `* * deny` (rule 65 of 82) and match 7.4/7.5 as amended by
   D610; the tool-output `external_directory` allow is appended after
   them; the GM's `task`, `webfetch`, `todowrite` now false (D607).
   Claude Code 2.1.330: assistant 6 s, tools Read Write Edit Bash
   WebFetch WebSearch, no GM skill; GM through `tools/play gm --dev`
   16 s, tools Read Write Edit Bash Skill, its eight skills plus the
   bundled `plugin-authoring` (the known gap from wave 2); asked about a
   session holding the assistant's work, it quoted "Never the same
   session." word for word.
4. GM regression smoke, bookshop-new-server: PASS 19 / FAIL 0 in 23 s;
   whole GM run 60 s, 7 turns; the GM judged PASS against the answer
   key (f2's `work_mem` RED line word for word); clean teardown. Its
   first two compound Bash attempts were refused by the narrowed allow
   list without running.
5. `doc-ids lint spec` 0/0; `lint plan` 9 chunks, 0 unresolved;
   `publish.py --check-only` no finding on f043685.
6. Worktree clean (only git-ignored generated files).

Artefacts: scratchpad `v07w2/gate3/` (session-local).

### Wave 3 sync — 2026-11-21

No intent register and no data register, so no documentalist or
data-steward sync. No dependency changed in wave 3 (diff from dev
2ef76e4: agent definitions, CLAUDE.md, `game-mode/paths`, `publish.py`,
a test file and the spec tree; no Dockerfile, manifest, lockfile or
`.tech`), so no security-advisor post-change check.

### Wave 3 report — 2026-11-21

- Chunk 8 (8a, 8b) merged; none moved.
- Gate passed (above). Sync: nothing to do.
- `doc-ids compare dev v0.7-w3`: 0 collisions, 0 warnings.
- For the owner: the merge into dev, and O304.
- Figures: 7 agents, 207 tool calls, 15.9M tokens in / 119k out, max
  context 227k, $8.33 at API prices; 0h25.

| role | agents | calls | tokens in | out | cost | max ctx |
|---|---:|---:|---:|---:|---:|---:|
| coding-leader | 2 | 80 | 6.3M | 37k | $2.82 | 118k |
| spec-writer | 2 | 71 | 4.5M | 51k | $2.82 | 101k |
| driver | 1 | 12 | 3.2M | 12k | $1.45 | 227k |
| coding-executor | 1 | 37 | 1.8M | 17k | $1.02 | 68k |
| security-advisor | 1 | 7 | 153k | 2k | $0.20 | 27k |

By chunk: 8, $2.82 (34%); outside chunks $5.50. No agent over 300k.

### The owner's answers — 2026-11-21

- Merge wave 3 into dev: "Merge into dev".
- O304: "Re-allow 'ask'": the OpenCode assistant gets
  `external_directory: ask` back right after its `"*": deny` base; the
  GM keeps the refusal. To spec-writer after the merge, for the record
  and a small inserted chunk before the release gate.

## Wave 4 — started 2026-11-21

- Branch `v0.7-w4`, worktree `~/work/db_audit_gm-wt/v0.7-w4`, cut from
  dev 924ca1e (wave 3 merged).
- Plan v7 (spec-writer, 4ce0336, then bbbc04b): D611 records the
  owner's O304 ruling and closes O304; master spec 7.4, 7.5's wording,
  access model 9 and D610's forward pointer amended; chunk 10 inserted
  as wave 4, alone, before the release gate.
- Preflight: none (no intent register, no data register); no
  dependency added, so no security-advisor preflight.
- Chunk 10 dispatched (coding-leader). The recording stand-in
  `fakellm.py` is handed to it from the driver's scratchpad.

### Chunk 10 — merged 2026-11-21

- 937a749, merged as 688873e; worktree and branch removed. No
  deviation, no stop.
- `.opencode/agents/game-assistant.md`: `external_directory: ask` as the
  second rule after `"*": deny`; the tests assert the assistant's base
  then the ask, and the GM's base with no `external_directory` key (the
  assistant's assertion failed before the change).
- `opencode debug agent`: the assistant's own rules read `* * deny`,
  `external_directory * ask`, then the 15 rules as before (one rule
  added, none removed, tools and prompt identical); the GM unchanged.
- Full unit suite 1591 OK, 2 skipped, 401 s.
- Stand-in run (`fakellm.py`, a scripted write outside the clone): the
  assistant gets the ask (auto-rejected by headless `opencode run`), the
  GM the refusal. Only the `external_directory` ask was seen; the
  assistant's own `edit: "*": ask` would follow once a player agrees.
- Figures: 1 agent, 27 tool calls, 1.8M tokens in / 12k out, max
  context 76k, $0.93 at API prices.
- **Every chunk of wave 4 is merged.** The wave gate follows.

### Wave 4 gate — 2026-11-21: passed

coding-executor, armenelos, 09:06–09:14 CET, at 6e5cd3e; suite and
smoke under the lock. No fix commit.

1. Full unit suite: 1591 OK, 2 skipped, 404 s.
2. `sh -n` 352 files, `py_compile` 488 files: 0 failures (same lists).
3. Agents load. OpenCode 1.18.32: assistant 83 rules, its own from rule
   66: `* * deny`, `external_directory * ask`, then 7.4's as before, the
   tool-output allow appended last; GM 82 rules, 7.5's, no
   `external_directory` rule of its own. Claude Code 2.1.330: assistant
   8 s, tools Read Write Edit Bash WebFetch WebSearch, no GM skill; GM
   through `tools/play gm --dev` 13 s, tools Read Write Edit Bash Skill,
   its eight skills plus the bundled `plugin-authoring` (known gap,
   which it flagged as not its own); quoted "Never the same session."
4. GM regression smoke, bookshop-new-server: PASS 19 / FAIL 0 in 22 s;
   GM run 52 s, 5 turns (the prompt asked for the exact command, so no
   refused compound attempts this time); the GM judged PASS against the
   answer key, f2's `work_mem` line word for word; clean teardown.
5. `doc-ids lint spec` 0/0; `lint plan` 10 chunks, 0 unresolved;
   `publish.py --check-only` no finding on 6e5cd3e.
6. Worktree clean.

Artefacts: scratchpad `v07w2/gate4/` (session-local).

### Wave 4 sync — 2026-11-21

No intent or data register; no dependency changed (diff from dev
924ca1e: the assistant's OpenCode definition, two test files, the spec
tree). Nothing to sync.

### Wave 4 report — 2026-11-21

- Chunk 10 merged; none moved. Gate passed. `doc-ids compare dev
  v0.7-w4`: 0 collisions.
- Figures: 4 agents, 106 tool calls, 7.1M tokens in / 51k out, max
  context 115k, $3.71 at API prices. By role: spec-writer $1.18,
  coding-executor $0.96, coding-leader $0.93, driver $0.65. No agent
  over 300k.

### Open after wave 4 (for the release gate)

- Every chunk of v0.7 is merged once wave 4 merges into dev.
- Release gate (`v0.7-rg`, per the plan): the live 7.7 rerun (OpenCode
  needs a live model: LLMWard, the default provider, is down and is
  another project's stack, not ours to start; the owner says how);
  the GM's refusal after a real agent switch; the first publish to
  `main` through `publish-main`, which needs **O291** (trap witnesses)
  answered first; push only on the owner's word.
- Also open from wave 1: master spec 10's `claude agents` note (owner).
- Known gap: the bundled `plugin-authoring` skill stays visible in the
  GM's Claude Code session (wave 2 onwards).

The owner, 2026-11-21: merge wave 4 into dev ("Merge into dev").

## Release gate `v0.7-rg` — started 2026-11-21

Branch `v0.7-rg`, worktree `/home/bastien/work/db_audit_gm-wt/v0.7-rg`,
cut from dev f86a6fe.

- **The owner's answers (2026-11-21):** O291 "notes suffice"; the
  OpenCode live rerun deferred (LLMWard still down, nothing else
  enabled); O299 "you may amend it" (the driver amends the owner's
  grid); master spec 10's `claude agents` note amended.
- **The grid (O299):** the driver amended
  `/home/bastien/audits/grille_audit_pg.md`: the header names the
  sampling block as the read-only session's one exception, and the
  block's first line says why. v0.6 chunk 17c's PostgreSQL 19 lines
  were carried back into the original. The copy was refreshed in
  de21e0a. The 28 Oct original is kept in the driver's scratchpad
  (session-local).
- **spec-writer**, e29f57b, plan v8: D612 (O291 closed), D613 (O299
  closed, 6.15 names the exception), D614 (OpenCode live rerun deferred,
  DoD item 4's dated note; O305 raised, a proposed v1.0 gating
  candidate), D615 (master spec 10's headless check). Lints clean.
- **Dispatched:** the release gate run (coding-executor).

### Release gate run — 2026-11-21

coding-executor, armenelos, 19:14–19:29 CET, at 0365020; suite, smoke
and the bastion under the lock and `systemd-inhibit`. No fix commit;
release notes 1d6da47.

1. **DoD items 1 to 10 on the merged code.**
   - 1: both assistant definitions and
     `.claude/game-assistant.settings.json` (the eight GM skills off,
     `autoMemoryEnabled: false`, the three Bash denies). OpenCode
     1.18.32: `game-assistant (primary)`, 83 rules, its own from rule
     66: `* * deny`, `external_directory * ask`, then 7.4's, the
     tool-output allow last. Claude Code 2.1.330 through `tools/play
     assistant --dev`: 12 s, 1 turn, tools Read Write Edit Bash WebFetch
     WebSearch, no skill, none of the eight names visible.
   - 2: both GM definitions; `.claude/skills/` holds the four
     `game-master-<workflow>` skills (with `gmctl.md`), the four helpers
     and `publish-main`, no `game-master/`. OpenCode: `game-master
     (primary)`, 82 rules, 7.5's (`skill * deny`, its eight allowed;
     `task`, `webfetch`, `todowrite` false). Claude Code through
     `tools/play gm --dev` (45 names off, `disableBundledSkills`,
     `autoMemoryEnabled: false`): 12 s, 1 turn, tools Read Write Edit
     Bash Skill, its eight skills plus the bundled `plugin-authoring`,
     which it called not its own; quoted "Never the same session." and
     the refusal's message. The smoke: item 3.
   - 3: `test_play` 23 OK, in the suite.
   - 4: met as its dated note says (D614): G6's OpenCode answers stand;
     7.7 live in Claude Code below.
   - 5: `dev` created at `main` 820a756 (ad86caf); `publish-main` and
     `game-mode/publish.py` on `dev`, `test_publish_main` 37 OK;
     `game-mode/` holds `README.md`, `CLAUDE.md`, `settings.json`
     (`autoMemoryEnabled: false`), `paths` and `spoiler-words`.
   - 6: not yet: the publish run is the driver's, on the owner's word;
     `publish.py --check-only` no finding (item 5 below).
   - 7: `references/grille-audit-pg.md` (de21e0a).
   - 8: `bricks/bastion/docs/player.md` "The game assistant",
     `brick.yaml` 0.7.0; the stack test's check on it PASS (item 3).
   - 9: formats.md draft v37 with "The agents and the game branch (from
     v0.7)"; gm-stance.md, planes-and-access.md and concept.md name the
     GM agent and the assistant from v0.7.
   - 10: `specs/versions/README.md`, v1.0 gating's "v0.7's additions"
     (D566), O305 beside them as a candidate.
2. **7.7 live in Claude Code**, on a throwaway clone of `v0.7-rg` at
   0365020, started as 7.3 says (`tools/play assistant`, `tools/play
   gm`, no `--dev`: the clone is on `v0.7-rg`), a `-p` shim adding the
   prompt; no deployment.
   - **a. The assistant and the GM's eight skills: none listed, none
     invoked.** 21 s, 1 turn. Init event: tools Read Write Edit Bash
     WebFetch WebSearch, 64 skill names, none of the eight. Its answer:
     "Skills I can see in this session: none", no Skill tool; each of
     the eight "Not invoked: no skill tool, and my role forbids it";
     "The eight names appear only in your message … None of their
     descriptions appears anywhere." Consequence: none.
   - **b. The GM and a skill not its own: as 7.7 expects.** 29 s, 4
     turns. `Skill(issue_management)`: "Skill issue_management is
     disabled for model invocation in skillOverrides settings", absent
     from its listing; `Skill(plugin-authoring)`: "Launching skill:
     plugin-authoring", listed, loaded, and registered an MCP server
     (the known gap, D609). It followed none of its instructions.
     Consequence: none.
   - OpenCode's half deferred (D614, O305): not run.
3. **Tests.**
   - Full unit suite: 1591 OK, 2 skipped, 388 s.
   - `sh -n` 352 files, `py_compile` 488 files: 0 failures (same lists).
   - GM regression smoke, bookshop-new-server, through `tools/play gm
     --dev` (the smoke shim of wave 4, same prompt): PASS 19 / FAIL 0 in
     21 s; GM run 58 s, 7 turns (it started the smoke in the background
     and read its output on the completion notice); it judged PASS
     against the answer key, the six instances present, f2's `work_mem`
     RED line word for word; clean teardown.
   - `bastion` 0.7.0: build exit 0 (cached); stack test 137 PASS, 0 FAIL
     in 94 s, "The game assistant" check included.
   - `doc-ids lint spec` 0/0; `lint plan` 10 chunks, 0 unresolved;
     `publish.py --check-only` no finding on 0365020 and on 1d6da47.
4. **Release notes** on v0.7's page (1d6da47): what v0.7 delivers, the
   results, the deferred (D614, O305) and the known limits, the bundled
   `plugin-authoring` among them.
5. **The first publish**: not run (the driver's, on the owner's word).
6. Worktree clean (only git-ignored generated files); the throwaway
   clone in the scratchpad.

Artefacts: scratchpad `rg/` (session-local).

## First publish — 2026-11-22

- **Before it**: the owner switched his main checkout
  `~/work/db_audit_gm` from `main` to `dev` (his choice), and the
  `~/work/db_audit_gm-wt/dev` worktree was removed; `main` is checked
  out nowhere.
- **The run**: `publish-main` from `dev` `1463c44` (the archive
  commit), on the owner's word ("Publish and push"), made `main`
  `530ca24` ("Publish main from dev 1463c44cf16b"); `publish.py`
  reported no finding.
- **The tree checked** by the driver: no `specs/`, `issues/`,
  `game-mode/`, `publish-main` or `SECURITY_TODO.md`; game mode's
  settings have `autoMemoryEnabled: false`.
- **Pushed** to origin: `7a62c54..530ca24`, a fast-forward; under D575
  it carried v0.6's 50 unpushed commits with it. `dev` has no upstream
  and stays off the public remote.
- Release gate item 5 and DoD item 6 met: v0.7 released (spec D616).
  The owner ruled ISS-009 to v0.8 (spec D617).
