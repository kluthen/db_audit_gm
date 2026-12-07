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

### Wave 1 gate (2026-12-03, armenelos, 12:56–13:29 CET)

Passed on all seven items. The machine was not idle: another project's
Playwright/vite run kept the load between 6 and 10.

| Item | Result | Time |
|---|---|---|
| Full unit suite | 2072 OK, 3 skipped | 559 s |
| Scheduler unit tests | 136 OK (the watched test passed under load) | 237 s |
| `sh -n` (295 + 91), `perl -c` (19), `py_compile` (243) | pass | about 40 s |
| `scheduler:0.5.0` build and stack test | same image `bddf03db`, 174 MB; 226 PASS / 0 FAIL | 1414 s |
| `postgres` 0.6.0 by chunk 2's command | the same command as the plain build | cached |
| GM regression smoke, `bookshop-new-server` | 19/19, the GM's verdict PASS | 64 s, $0.40 (plus a failed first attempt, $0.51: `flock` blocked inside the GM session, so the lock was held outside) |
| `publish.py --check-only --from HEAD` | no finding | 8 s |
| `doc-ids lint spec`, `doc-get lint plan` | 0 / 0 | 1 s |

One fix: `562b5ee0`, the scheduler docs' wording of the per-second
count (D786), traced to chunk 3.

Notes:
- The untagged `postgres` image `c6c9be` is chunk 2's test build,
  10:14; its tags were removed. `postgres:0.6.0` stays on `b5766c`.
- `publish.py` checks spoilers in the session files only, so
  `bricks/CATALOGUE.md` goes to `main` unchecked. It holds the same
  names `faults/` ships, so nothing new is exposed.
- A `DeprecationWarning` at `model.py:5601` (`re.split`'s maxsplit
  passed by position), for a later chunk.

No wave sync (no intent record). No dependency changed (`scheduler`
0.5.0 adds no package), so no post-change check.
`doc-ids compare dev v1.2-w1`: 0 collisions. `dev` has no new commit
since the wave was cut.

### Wave 1 figures

### v1.2 wave 1

- Time: 2026-12-03 09:14 → 2026-12-03 13:29 (4h15)
- Agents: 9 · tool calls: 732 · model turns: 715
- Tokens in: 109.4M (fresh 1k, cache write 2.4M, cache read 107.1M) · out: 543k
- Max context: 335k (coding-leader: v1.2 w1 chunk 1: format and loader)
- Cost: $44.83 at API list prices (checked 2026-11-12)
- Ends: at its last tagged agent (not merged yet)
- Not counted: other top-level sessions active in the window, with no agent of this wave: 59013b51, c6e1f7f5

### By role
| role | agents | calls | tokens in | out | cost | share | max ctx |
|---|---:|---:|---:|---:|---:|---:|---:|
| coding-leader | 4 | 517 | 88.9M | 382k | $33.41 | 75% | 335k |
| spec-writer | 3 | 120 | 11.9M | 100k | $6.08 | 14% | 205k |
| driver (top level) | 1 | 24 | 4.0M | 37k | $3.10 | 7% | 161k |
| coding-executor | 1 | 71 | 4.6M | 24k | $2.24 | 5% | 97k |

### By chunk
| chunk | agents | calls | tokens in | out | cost | share | max ctx |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 159 | 31.3M | 153k | $10.84 | 24% | 335k |
| 2 | 1 | 119 | 13.6M | 57k | $4.60 | 10% | 177k |
| 3 | 2 | 239 | 44.1M | 172k | $17.96 | 40% | 274k |
| outside chunks |  |  |  |  | $11.42 | 25% |  |

### By activity (tool calls)
| activity | calls | share | writes | results |
|---|---:|---:|---:|---:|
| dispatch | 8 | 1% |  | 8k |
| doc-get | 10 | 1% |  | 38k |
| plan | 36 | 5% | 9 | 114k |
| spec | 62 | 8% | 3 | 232k |
| other docs | 78 | 11% | 12 | 152k |
| source | 292 | 40% | 40 | 785k |
| git | 40 | 5% |  | 76k |
| shell other | 194 | 27% | 13 | 223k |
| skills | 1 | 0% |  | 33 |
| other files | 3 | 0% | 1 | 377 |
| other tools | 8 | 1% |  | 488 |

### Largest contexts
| agent | task | calls | max ctx | cost |
|---|---:|---:|---:|---:|
| ! coding-leader | v1.2 w1 chunk 1: format and loader | 159 | 335k | $10.84 |
| coding-leader | v1.2 w1 chunk 3b: scheduler resume | 153 | 274k | $12.10 |
| coding-leader | v1.2 w1 chunk 3: scheduler 0.5.0 | 86 | 254k | $5.86 |
| spec-writer | v1.2 wave 1 W1 captures | 63 | 205k | $3.79 |
| coding-leader | v1.2 w1 chunk 2: engines in tools | 119 | 177k | $4.60 |
(! = over 300k tokens of context)

### Wave 1 merged

On the owner's word ("commit cleanup merge push"), `v1.2-w1` was
merged into `dev` as `0ff8ed96` and `dev` was pushed. The worktrees
and branches `v1.2-w1`, `v1.2-plan` and `v1.2-spec`, and the three
chunk branches, are removed.

**For wave 2's driver (a fresh session):**
- Wave 2 is chunks 4, 5, 6 and 7, run in that order, one owner at a
  time. Cut `v1.2-w2` from `dev`.
- G3 is open and blocks chunk 4: security-advisor's preflight for the
  13 engine of `postgres` 0.7.0 (PGDG 13.23 or the archive's minor,
  its LLVM library) and the pair image. Dispatch it first; it can run
  while the wave preflight runs.
- Wave preflight: spec-writer writes capture W2 (the panel's state
  file, the press log's events, the kind's spool and wrapper, the
  front's location), plus the lines chunk 5's W2 line names: who
  passes the date and the scenario to `choice_values`, which
  connections `repoint-apps` moves, which `on=` `run-report` names,
  and where and as whom `valid_when` runs.
- v1.1's release gate runs this evening. If its fixes land on `dev`,
  wave 2 is cut after them, or merges `dev` before its gate.
- Open with the owner, none gated, defaults in force:
  - O356–O358: held runs skipped, runs due during a maintenance
    skipped, release folders hidden before deployment;
  - O359: the cutover's wording as built;
  - O360: change issues not checked for traps;
  - O361: refuse `new` without `legacy`;
  - O362: a running job keeps writing through a maintenance;
  - O363: no budget tolerance;
  - Roll back's retry after a rollback: not possible as built.

  Settle these before chunks 5–7 if the owner answers.
- Carried:
  - the `DeprecationWarning` at `model.py:5601`;
  - the READMEs, regenerated in chunk 13a (D788);
  - `publish.py`'s spoiler check doesn't read `bricks/CATALOGUE.md`
    (acceptable while `faults/` ships the same names).

## Wave 2 (started 2026-12-03)

- Chunks 4, 5, 6 and 7, run in that order (κ = 1). `v1.2-w2` is cut
  from `dev` 7f42bd6c, in worktree
  `/home/bastien/work/db_audit_gm-wt/v1.2-w2`.
- v1.1's release gate hasn't run yet (it is due this evening). If its
  fixes land on `dev`, `dev` is merged into `v1.2-w2` before wave 2's
  gate.
- Dispatched in parallel:
  - security-advisor: G3's preflight, covering the 13 engine
    (PGDG, LLVM) and the pair image. Chunk 4 waits for it.
  - spec-writer: capture W2 in `panel-interfaces.md` and the
    preflight read of chunks 4–7, one verdict per chunk, with plan
    corrections applied on `v1.2-w2`.

### G3 preflight (2026-12-03): cleared, go with conditions

security-advisor's verdict is CLEAR. Every PostgreSQL 13 finding falls
in the internal class (D648): the 13 node publishes no port, it is never
`managed`, and players already hold its superuser.

- **Pins:**
  - `postgresql-13` and `postgresql-client-13`: `13.23-2.pgdg13+2`,
    from PGDG trixie-pgdg main (`minor: "13.23"`, the last 13.x).
    `pgdg-archive` serves the same build.
  - `libpq5` stays at PGDG main's 19.x and must not be pinned to 13.
    The build keeps asserting `libpq5 19.*`.
  - `libllvm19` (`1:19.1.7-3+b1`) is a hard dependency of the 13
    package, because JIT is built in. It stays unpinned, and its
    version is recorded at the gate.
  - If 13 keeps the extensions: `postgresql-13-cron`
    `1.6.8-1.pgdg13+3` and `postgresql-13-pgaudit` `1.5.3-2.pgdg13+1`.
  - pgCluu stays out.
- **Conditions:**
  1. The pins above, with `libpq5` at 19.\*.
  2. 13 stays non-managed, and no web route reaches it.
  3. The post-change check reads `dpkg-query` in the built 13 image at
     wave 2's gate, and in the pair image at wave 3's gate.
- **For the pair image (chunk 10):**
  - keep `--no-install-recommends`, so `postgresql-19-jit` stays out;
  - `pg_upgrade` and its dump are 19's;
  - both majors' extension builds must be present for
    `pg_upgrade --check`;
  - the Dockerfile's guard (no `postgresql-1[0-8]`) becomes
    engine-aware in chunk 4 and still forbids any other major.
- **Findings:**
  - NVD: 8 CVEs on 13.23 from 2026-05 (6473/6475/6477/6637 at 8.8,
    6479 at 7.5, 6478, 6472, 6474). None has a fix on 13.
  - About 90 later postgresql.org advisories very likely reach 13 too.
  - LLVM 19: 3 open, none of them applicable.
  - All are internal.
- **Owner, optional, not blocking:** confirm that D648 covers a
  deliberately EOL engine. The reason would read "throwaway game
  content on unpublished overlay nodes, players are its superuser",
  with a review when 13 leaves `engines:` or on 2027-06-01. Nothing has
  been written or accepted.
- **Draft `.tech` entry**, to apply at wave 2's gate (`cve-watch lint`
  passed on a scratch copy):

```toml
[[platform]]
name = "PostgreSQL 13 (legacy engine: postgres 0.7.0's 13 image and the 13+19 pair image)"
exposure = "internal"
version = "13.23"
cpe = "cpe:2.3:a:postgresql:postgresql"
source = "DRAFT (G3 preflight, 2026-12-03; versions to be read by dpkg-query at wave 2's gate). PGDG postgresql-13 and postgresql-client-13 13.23-2.pgdg13+2 (apt.postgresql.org trixie-pgdg main, also in apt-archive trixie-pgdg-archive; 13.23 of 2025-11-13 is 13's last release, end of support; -2 is packaging only: test dependencies, the nollvm build profile, the lib packages moved to component 13). libpq5 stays PGDG main's 19.x (postgresql-client-13 Depends libpq5 >= 13.23): never component 13's libpq5 13.23, which lacks 2026's libpq fixes (CVE-2026-6477, CVE-2025-12818's follow-ups). JIT is built into postgresql-13 (llvmjit.so, jit on by default in 13) and hard-Depends Debian libllvm19 1:19.1.7-3+b1 (trixie main, with libz3-4 4.13.3-1, libedit2, libffi8): OSV Debian:13 llvm-toolchain-19: 3 open, no fix, the tracker marks CVE-2026-13573/-13574 unimportant (crafted IR or bitcode crashing LLVM's CLI tools; PostgreSQL's JIT builds IR from its own expression trees, never from user bitcode) and CVE-2024-7883 is Arm CMSE only. EOL: no fixes after 13.23; NVD (cve-watch latest --version 13.23, 2026-12-03) matches 8, all of 2026-05-14 (CVE-2026-6472, -6473, -6474, -6475, -6477, -6478, -6479, -6637), and postgresql.org's later batches (2026-08, 2026-11-12) list only 15 to 18 although most core-server and contrib issues there very likely reach 13 too (master spec 10). Internal under D648 (game content: the postgres node publishes no port, no web route reaches it, 13 is never `managed`, its players are the superuser dba, so an authenticated-user code-execution CVE grants nothing a superuser lacks); a CVE reaching the host is flagged whatever the class (the brick runs cap_drop ALL plus nine capabilities, not privileged, no host path). The bastion keeps psql and libpq 19. Moves to exposed, and EOL then needs an owner decision, if 13 ever becomes managed or a web route reaches a 13 node. Watch: postgresql.org/support/security (for 14-18 issues likely to reach 13) and PGDG's trixie suite (13 leaving main for the archive only)"

```

### Wave preflight (2026-12-03): spec-writer, d72d640a, plan v5

- **Capture W2** is written into `panel-interfaces.md` §8–§13: the kind
  and a press, the state file, the loop, `valid_when`, what `render`
  writes, and the press log. The lints are clean.
- **Rulings:**
  - D789: the kind, the press request, the state file and the front.
    The request limits move to `implementation.yaml`'s top-level
    `request_limits`.
  - D790: the order is now **4, 6, 7, 5**, with the edges 6 → 5 and
    7 → 5.
  - D791: `valid_when` runs as root on a named node.
  - D792: `repoint-apps` and `run-report`'s `on=`.
  - D793: a press's course.
- **Verdicts:**
  - chunk 4: go with plan corrections. The pin counts are now 12
    scenarios and 62 fixtures, and `validate.sh` is added.
  - chunk 6: go with plan corrections; it is tested against a state
    file written by hand.
  - chunk 7: go.
  - chunk 5: go with plan corrections. It depends on 6 and 7, and more
    files are named.
- **For the owner, defaults in force:**
  - O364: a scheduled release that falls due while its app is frozen
    is held and deployed after the unfreeze.
  - The refusal texts (W2 §9.3) are the build's own, like O359.
  - A failed non-repeatable press stays used.
- G3's status is set in the gates table. Wave 2 is in progress.
  Chunk 4 is next.

### Chunk 4 merged (52747a60)

- **Commits:** 90bc2407 (4a) and 741735d6 (4b).
- **Stack tests,** under the lock:
  - 19: 398 PASS, 0 FAIL, 8m31s;
  - 13: 327 PASS, 0 FAIL, 8m09s;
  - each covers the GM's reserve: on 19 through `reserved_connections`
    2; on 13 through `superuser_reserved_connections`, 3 by default
    with a floor of 2.
- **Unit suite:** 2073 OK, 3 skipped. Every scenario and fixture loads at
  0.7.0. The grep for a literal major in the scripts finds none.
- **Image measurement (2026-12-03):**
  - `postgres:0.7.0-pg19`: 266.3 MB, the same as 0.6.0;
  - `0.7.0-pg13`: 434.9 MB, about 169 MB more, mostly libllvm19
    (the spec estimated about 180 MB).
  - Packages as G3 pinned them: `libpq5` 19.0-2.pgdg13+1, libllvm19
    1:19.1.7-3+b1, no pgcluu.
  - The shared-layer check wasn't reported; it is left to the gate.
- **Fixes found while testing:**
  - 13's programs warn when they can't enter the current directory,
    which spoiled gm-restart-db's `postgres -C` read. The `gm-*`
    wrappers and `clone-standby` now `cd /` first.
  - In the stack test, the settings filter now ignores case.
- **Deviations:**
  - the 4a/4b split is by file, not by hunk; accepted, not rebuilt;
  - 61 fixture pins, because fixture-engines keeps its own 0.6.0 copy;
  - `partners/shared/nodes.yaml` was re-pinned;
  - the fixture-local faults also got 0.7.0 in `applies_to`;
  - the digests were regenerated.
- **For the wave gate:**
  - G3's post-change check and `.tech`;
  - the other bricks' stack tests and `test_coherence.py`'s
    `GM_TEST_PG_IMAGE` still use `postgres:0.6.0`; the gate decides
    whether they move;
  - the 13/19 shared-layer figure.
- **Risks noted** (all 13-only): `check-psql --node` logs in as
  gm_check over the network with no reserve; the GM's sessions show as
  `postgres` with application_name gm_check; gm_check's grants are
  visible in `\dp`.
- **Figures:** 1 agent, 209 tool calls, 43.8M tokens in / 167k out,
  max context 365k (**over 300k**: two 8-minute stack tests per engine,
  run several times), $16.51.

### Chunk 6 merged (a47d0a7a)

- **Commits:** fff7135f (6a) and fe43f53a (6b).
- **Checks:**
  - the bastion stack test: 345 PASS, 0 FAIL;
  - `request-stack-test.sh`, unchanged: 28 PASS, 0 FAIL;
  - unit suite: 2073 OK.
- **Re-pins:** 41 pins moved to bastion 0.10.0, and the two bastion
  faults' `applies_to`. The digests were regenerated.
- **Done when,** each item held:
  - presses from the CLI and the form land in the spool, and about
    nine malformed presses are refused before it;
  - a greyed button, a running action and the history show from a
    state written by hand;
  - with the limits on, 20 concurrent presses give 16 written and 4
    refused, and the form answers 429;
  - a game without a panel shows nothing of it.
- **Choices the capture left open** (none contradicts W2):
  - the form passes the verb only to wrappers that take one;
  - a posted kind that isn't the location's is refused with v1.1's
    text;
  - the request page keeps refreshing while its entry is `running`;
  - the home's announcements: the `panel` service rewrites the home
    from the entrypoint's copy at `/run/gm/home.html`;
  - `/docs/panel-game` is listed under Tools;
  - `/panel/` reloads every 15 s while an action runs;
  - `docs/panel.md` is control-panel-player.md's Part 1, verbatim.
- **For chunk 5** (pass it in its brief):
  - the entrypoint refuses an initial state without `kind: panel`,
    `format: 1`, a boolean `panel` and the `buttons`/`handouts`
    arrays;
  - `render` mounts it at `/opt/gm/panel/initial-state.json`;
  - the loader's refusal of a panel without the
    `panel.md: player/panel.md` seed mapping, and fixture-panel's
    mapping;
  - the top-level `request_limits`, GM side.
- **For the wave gate:**
  - `request-stack-test.sh` (and maybe `provider-stack-test.sh`)
    checks for `bastion:0.9.0` and `postgres:0.6.0` images;
  - the bastion stack test uses `postgres:0.6.0`;
  - the fixture READMEs, `run-short-test.sh` and
    `run-planted-test.sh`, and the generated scenario READMEs still
    name bastion 0.9.0 and postgres 0.6.0. The scenario READMEs are
    regenerated in 13a (D788); the rest is for the gate.
- **Risks:**
  - a game with scheduled handouts and no panel isn't covered by the
    stack test;
  - the 15 s reload during a running action can reset a choice being
    made;
  - if the `panel` service fails, the home shows no announcements.
- **Figures:** 1 agent, 142 tool calls, 35.0M tokens in / 146k out,
  max context 367k (**over 300k**, mostly stack-test cycles even with
  the output going to a file), $13.34.

### Chunk 7 merged (5ac6552e)

- **Commit:** 791b8822.
- **Checks:** unit suite 2102 OK. `fixture-panel`'s page is generated
  and equals a fresh generation.
- **Done when,** each item held:
  - the page has Part 3's shape;
  - a fault id, title or parameter value, or a spoiler word, in a
    player field refuses the scenario;
  - a stale page refuses it (the digests of the expanded panel and the
    template);
  - with `gm/` deleted, the page is byte-identical.
- Computed choices are described on the page, not listed, so it needs
  no date (D789 doesn't apply).
- **Outside the Files list:**
  - `.claude/game-assistant.settings.json` turns `control-panel` off,
    with its test; `publish.py`'s skills check requires it;
  - `test_panelspec.py` regenerates the page after each edit.
- **Sent to spec-writer:**
  1. `game-mode/spoiler-words` is dev-only, so on `main` the lint checks
     fault instances only.
  2. Part 3's "(holds: the nightly report)" note on Freeze is left out:
     the held jobs live only inside Freeze's actions, which the
     generator may not read.
- **For chunk 13:** OpenCode's `game-master.md` allow-list has to add
  `control-panel`, plus the GM definitions' helper lists and Setup
  step 2.
- **For chunk 5:** the `panel.md: player/panel.md` mapping and the
  refusal of a panel without its page.
- **Risk:** parameter values are matched literally, so a short or
  common value ("shop") refuses ordinary wording.
- **Figures:** 1 agent, 66 tool calls, 7.6M tokens in / 60k out, max
  context 165k, $3.42.

### Chunk 7's gaps settled (spec-writer, 40170ab7, plan v6)

- **D794:** Freeze's "(holds: …)" note stays. The expanded panel gets
  `holds` on every button, and the cutover's Freeze button carries its
  `held_jobs`. The generator prints the field and the lint checks it.
  This is built in chunk 5 (`panelspec.py` and `panelpage.py`, with a
  new Done-when line).
- **O365, for the owner:** where the spoiler-word list lives on
  `main`. Recommended: move it to `tools/gm/spoiler-words`, which
  `panelpage.py` and `publish.py` would both read; the list is GM
  vocabulary. The alternative is the build as it is. New gate G7 holds
  the move, as a line in chunk 13a; chunk 5 isn't affected.

### Chunk 5a merged (6fcc42b0)

- **Commit:** 34789da0.
- **Built:** `tools/gm/panel.py` (the kind, the loop, the press rules,
  the state, the log through `requests.py`, recovery), the unit's
  lifecycle in deploy, restart, clean restart, teardown and `fit`'s
  set-aside, and `gmctl panel run|status|stop`.
- **Tests:** 35 in `test_panel.py`. The full suite ran with 2 failures,
  both fixed; the affected modules pass again, but the full suite
  wasn't rerun, so 5b runs it.
- **Done when:**
  - items 1 and 4 hold;
  - items 2, 3 and 5 (`holds`) are left to 5b.
- **Deviation, no behaviour change:** the press log's events put their
  keys in `requests.py`'s order (head, subject, `status`/`message`,
  then the kind's keys), not in W2 §13.2's example order. The names
  match. For spec-writer to note in §13.2 with the wave's other spec
  touches; `requests.py` stays unchanged.
- **For 5b:**
  - `Panel(dispatch=...)` for the actions;
  - `Panel.valid_when`;
  - the hook `Panel.deliver_scheduled()`;
  - `render`'s `panel_state_configs`, the release mounts and
    `request_limits`;
  - `panelspec` (connections, `holds`), `model.py`'s `valid_when`,
    the seed refusal and the mapping;
  - confirm `action_nodes` (§10.4);
  - the stack test and the latency measurement.
- **Figures:** see 5b's entry (`agent-stats chunk 5` covers both).

### Chunk 5b merged (7ddb5d38): every chunk of wave 2 is merged

- **Commit:** 24ef7dae.
- **Checks:**
  - full unit suite: 2171 OK;
  - `panel-stack-test.sh`: 26/26 on bastion 0.10.0, postgres 0.7.0 and
    scheduler 0.5.0, in about 4 minutes;
  - `test_panel.py`: 57 tests.
- **Done when,** items 1–5 held:
  - the actions run on the producer node;
  - a duplicate press is refused;
  - an early press is logged with its `valid_when`;
  - the handout is delivered at hand-over + 1 min;
  - the loader refuses both cases;
  - `holds` shows on Freeze's row.
- **Press latency** (ten form presses): median 4796 ms; two earlier
  runs gave 3965 and 4124 ms. The loop's 5 s round sets most of it.
- **Deviations:**
  1. A 5a bug: a stage change alone didn't rewrite the state file, so
     the panel stayed closed after the hand-over until an event came.
     The fix writes on a stage change too, at most once a round, and
     adds a trigger to W2 §9.1.
  2. 5b's reading of the retries in W2 §10.5:
     - a failed handout is retried each round, its failure logged
       once;
     - a `held` release is logged once per node and release;
     - a failed status read or a refused deploy fails without a retry;
     - a deploy refused because the node is frozen counts as `held`.
  3. The loader refuses a panel without a bastion, which W2 implies.
  4. Outside the Files list:
     - `scenario-format` SKILL.md and its answer-key template
       (`valid_when` forms, the `panel.md` mapping);
     - `game-master-setup` SKILL.md (the request limits);
     - `gmctl fit --request-limits`'s help.
  5. The stack test adds the `shop_app`/`shop_reports` roles to its
     throwaway copy of fixture-panel; the fixture is unchanged.
- 5a's `action_nodes` is confirmed.
- **Risks:**
  - when `deploy-release` fails on some nodes and succeeds on others,
    the rebuilt list counts it on no node, so `run-report`'s `on=`
    could read the wrong jobs.yaml;
  - games fitted before 5b are told by `render` to fit again.
- **Figures** (chunk 5, both halves): 2 agents, 252 tool calls, 52.4M
  tokens in / 188k out, max context 343k (**over 300k**, 5b's stack
  test and latency runs), $16.81.
- **Next:**
  - spec-writer notes W2 §13.2's key order, §9.1's trigger, §10.5's
    retries and the bastion refusal;
  - then the wave gate.
  - v1.1's release gate hasn't landed on `dev` yet (`dev` is still
    7f42bd6c at 18:50).

### Wave 2 gate (2026-12-03, armenelos, 18:51–19:43 CET)

Run by a coding-executor on `v1.2-w2`. The load average was 17.8 at
18:51, from other sessions' `node` processes, and dropped to 1.6–3.2
from 18:54 to the end. The `ignition-lab` stack and `ollama` ran
throughout and were left alone.

| Item | Result | Time |
|---|---|---|
| Full unit suite | 2171 OK, 3 skipped | 546 s |
| Scheduler unit tests | 136 OK | 241 s |
| `sh -n` / `perl -c` / `py_compile` | 388 / 23 / 512 files, 0 failures (the bastion's Perl needs `-I …/usr/local/lib/gm` on the host) | 3 s |
| postgres stack test, 19 | 398 PASS, 0 FAIL | 457 s |
| postgres stack test, 13 | 327 PASS, 0 FAIL | 462 s |
| bastion stack test | 345 PASS, 0 FAIL | 367 s |
| `provider-stack-test.sh` | 37 PASS (clean restart 13 s) | 256 s |
| `request-stack-test.sh` | 28 PASS | 292 s |
| `panel-stack-test.sh` | 26/26; median press latency 4980 ms | 162 s |
| GM smoke, `bookshop-new-server` | 19/19, "VERDICT: PASS" in 2 turns | 33 s, $0.08 |

- **Builds:** cached builds confirm the tested images: pg19
  `541cfdd4cafc`, pg13 `92098b2af9e6`, bastion `90bfcbaa7677`.
- **Image measurement:**
  - `0.7.0-pg19` is 266.3 MB and `0.7.0-pg13` is 435.0 MB, so 13 is
    168.7 MB more (spec: about 180 MB).
  - The images share 4 of their 9 layers: the base, the two
    s6-overlay layers and `COPY rootfs`. The engine layers are 187 MB
    on 19 and 355 MB on 13.
  - **Finding:** four small layers after the engine (about 114 kB) are
    rebuilt per engine, because each RUN declares `ARG ENGINE` and
    holds the engine's path, motd and file times. Spec 5.5's "share
    every layer but the engine's" holds in substance. For the owner:
    accept it, or have the Dockerfile restructured (chunk 10 touches
    it).
- **Smoke:** the GM smoke's first attempt was refused Bash approval
  in a headless session ($0.21). The rerun's shim passes
  `--allowedTools` for the smoke script alone.
- **Fixes on the wave branch:**
  1. 8de53b8e: v1.1's provider, request and managed tests check for
     `bastion:0.10.0` and `postgres:0.7.0`.
  2. 5aedc04c: the other bricks' stack tests, `test_coherence.py`'s
     `GM_TEST_PG_IMAGE` and three brick docs move to `postgres:0.7.0`.
  3. 08f75b16: the "Supported faults" sections of the postgres and
     bastion docs, with one new sentence on the 0.6.0 lists.
  4. 0e225b90: plain version mentions in 37 fixture READMEs, the
     fixtures' run scripts, the smoke scripts, `calibrate-f10` and the
     dev README's brick list (the scheduler there moved to 0.5.0, left
     over from wave 1).
- **Left alone:**
  - the remarks recording when something was added;
  - fixture-engines' 0.6.0 and the tests that use 0.6.0 on purpose;
  - `skerrow-ferries-cloud`'s comments and
    `faults/managed-pending-reboot/checks/fixed.sh`'s message, which
    are game content;
  - the test-script headers still naming scheduler 0.4.0;
  - the `DeprecationWarning` at `model.py:5602`.
- **Next:** G3's post-change check and the `.tech` entry for 13,
  dispatched to security-advisor.

### G3 post-change check (security-advisor, 6110da7c): CLEAR

- **The 13 image meets every preflight condition:**
  - 13.23-2.pgdg13+2;
  - `libpq5` 19.0-2.pgdg13+1;
  - libllvm19 1:19.1.7-3+b1;
  - the cron and pgaudit pins;
  - no pgcluu and no other major.
- The 19 image is identical to 0.6.0's packages, and bastion 0.10.0 to
  0.9.0's.
- **Findings:**
  - the 8 internal CVEs on 13.23 are unchanged, and 19.0 has none;
  - no exposed finding was introduced or fixed (22 exposed, the same
    as the morning's sweep).
- **`.tech`:**
  - a new PostgreSQL 13.23 entry (internal, D648);
  - `[stack]`, the header and the 19 entry updated;
  - `cve-watch lint` clean.
- G4's 13 entry is done. The pair image is read at wave 3's gate.
- **Still the owner's, optional:** confirm that D648 covers a
  deliberately EOL engine. Nothing has been accepted.
- **Before the merge:** `doc-ids compare dev v1.2-w2` found 0
  collisions. `dev` is still 7f42bd6c: v1.1's release gate hasn't
  landed.

### Report to the owner (2026-12-03 ~19:50)

Wave 2 is gated:
- chunks 4, 6, 7 and 5 are merged, none moved;
- the gate passed with four version fixes;
- G3's post-change check is CLEAR.

The cost is below.

**Owner, to decide:**
- the merge into `dev` (and a push);
- the layer finding;
- O365;
- the EOL confirmation;
- O356–O364 and the Roll back retry; defaults in force.

### Wave 2 figures

### v1.2 wave 2

- Time: 2026-12-03 13:48 → 2026-12-03 19:47 (5h58)
- Agents: 12 · tool calls: 1,006 · model turns: 1,002
- Tokens in: 177.7M (fresh 2k, cache write 3.3M, cache read 174.4M) · out: 811k
- Max context: 367k (coding-leader: v1.2 chunk 6: bastion 0.10.0)
- Cost: $68.25 at API list prices (checked 2026-11-12)
- Ends: at its last tagged agent (not merged yet)
- Not counted: other top-level sessions active in the window, with no agent of this wave: 2ffbe275, 50aff1f6

### By role
| role | agents | calls | tokens in | out | cost | share | max ctx |
|---|---:|---:|---:|---:|---:|---:|---:|
| coding-leader | 5 | 669 | 138.8M | 561k | $50.08 | 73% | 367k |
| spec-writer | 3 | 114 | 14.8M | 112k | $6.96 | 10% | 253k |
| driver (top level) | 1 | 47 | 8.7M | 55k | $4.77 | 7% | 206k |
| coding-executor | 1 | 101 | 10.4M | 41k | $3.63 | 5% | 152k |
| security-advisor | 2 | 75 | 4.9M | 42k | $2.81 | 4% | 107k |

### By chunk
| chunk | agents | calls | tokens in | out | cost | share | max ctx |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 1 | 209 | 43.8M | 167k | $16.51 | 24% | 365k |
| 5a | 1 | 77 | 12.4M | 76k | $5.02 | 7% | 231k |
| 5b | 1 | 175 | 40.0M | 112k | $11.80 | 17% | 343k |
| 6 | 1 | 142 | 35.0M | 146k | $13.34 | 20% | 367k |
| 7 | 1 | 66 | 7.6M | 60k | $3.42 | 5% | 165k |
| outside chunks |  |  |  |  | $18.17 | 27% |  |

### By activity (tool calls)
| activity | calls | share | writes | results |
|---|---:|---:|---:|---:|
| dispatch | 9 | 1% |  | 10k |
| doc-get | 11 | 1% |  | 20k |
| plan | 48 | 5% | 12 | 106k |
| spec | 62 | 6% | 7 | 265k |
| other docs | 136 | 14% | 30 | 320k |
| source | 310 | 31% | 71 | 817k |
| git | 53 | 5% |  | 71k |
| shell other | 345 | 34% | 43 | 694k |
| skills | 2 | 0% |  | 66 |
| other files | 17 | 2% | 5 | 205k |
| other tools | 13 | 1% |  | 14k |

### Largest contexts
| agent | task | calls | max ctx | cost |
|---|---:|---:|---:|---:|
| ! coding-leader | v1.2 chunk 6: bastion 0.10.0 | 142 | 367k | $13.34 |
| ! coding-leader | v1.2 chunk 4: postgres 0.7.0 | 209 | 365k | $16.51 |
| ! coding-leader | v1.2 chunk 5b: panel actions | 175 | 343k | $11.80 |
| spec-writer | Capture W2 for v1.2 wave 2 | 80 | 253k | $5.67 |
| coding-leader | v1.2 chunk 5a: panel loop | 77 | 231k | $5.02 |
(! = over 300k tokens of context)

Contexts over 300k: chunk 4 (365k), chunk 6 (367k) and 5b (343k). In
each, the brick's stack tests ran several times, 4 to 8 minutes a run,
even with their output sent to a file. Splitting 5 into two owners kept
5a at 231k.

### Wave 2 merged (2026-12-03 ~20:00)

- Owner: "you may merge, cleanup and proceed onward". `v1.2-w2` merged
  `--no-ff` into `dev` (635394be, the figures in its message); not
  pushed (no word on a push).
- Removed: the `v1.2-w2` worktree, and the branches `v1.2-w2`,
  `v1.2-c4-postgres-engines`, `v1.2-c6-bastion-panel`,
  `v1.2-c7-control-panel-skill`, `v1.2-c5-panel-loop`.
- v1.1's release gate still hasn't landed on `dev`.
- "Proceed onward": wave 3 starts from this merge.

**For wave 3's driver:**
- Wave 3 is chunks 8, 9, 10, 11 and 12, one owner at a time. Cut
  `v1.2-w3` from `dev`.
- G3: the preflight covered the pair image (the wave log's "G3
  preflight"); the post-change check for the pair is read at wave 3's
  gate, by security-advisor.
- Chunk 10 touches `bricks/postgres/Dockerfile`: the layer finding
  (four ~114 kB layers rebuilt per engine) is open with the owner;
  default: accept as built, no restructuring unless the owner asks.
- Chunks 11 and 12 share `gmctl`'s verb table (a shared list).
- Chunk 5's risks to keep in view: a `deploy-release` that fails on
  some nodes leaves the rebuilt list counting it on none, so
  `run-report`'s `on=` could read the wrong jobs.yaml; games fitted
  before 5b must be fitted again.
- Open with the owner, defaults in force: the layer finding; O365
  (G7, blocks only chunk 13a, wave 4; recommended: move the words to
  `tools/gm/spoiler-words`); the EOL confirmation (D648 covering 13,
  review 2027-06-01); O356–O364; the Roll back retry.
- Carried to chunk 13: `control-panel` into the OpenCode game-master
  allow-list, the GM helper lists and Setup step 2; the READMEs
  regenerated in 13a; the `DeprecationWarning` at `model.py:5602`.
- If v1.1's release gate lands on `dev`, merge `dev` into `v1.2-w3`
  before its gate.

## Wave 3

### Start (2026-12-03 ~20:05)

- `v1.2-w3` cut from `dev` 4dc2d6e9 (worktree
  `~/work/db_audit_gm-wt/v1.2-w3`), on the owner's "proceed onward".
- Chunks 8, 9, 10, 11, 12, one owner at a time. Chunk 9 depends on G2
  (v1.1's fixes to `fill.py`), and v1.1's release gate hasn't run, so
  chunk 9 is planned last; the preflight says whether it can be built
  on `dev` as it is.
- Preflight: spec-writer dispatched for capture W3 (chunks 10, 11, 12)
  and one verdict per chunk.

### Preflight (spec-writer, 321bc303, plan v7)

- Capture W3 in `panel-interfaces.md` (v7):
  - §14, the pair image (chunk 10): `PAIR` build arguments, `PG_PAIR`,
    one volume through `pair_path`, the active cluster in
    `/var/lib/gm-state/pg-active`, `gm-pg-switch` and `gm-pg-upgrade`;
  - §15, the change checks and downtime (chunk 11);
  - §16, the mapping and the expected figures (chunk 12).
- Rulings D795–D798; O366 open (expected figures at setup or rerun at
  `gmctl check`; default: rerun at check, chunk 11).
- Verdicts: every chunk go, with plan corrections applied:
  - 8: a new per-engine runner for 18 faults; the five provider faults
    ranged `">=17"` (D798);
  - 9: can be built on `dev` as it is (D753/D754 already there), G2
    becomes a re-check after v1.1's gate; it runs `smoke-fake-aging.sh
    --engine 13` on a throwaway copy of `tarnbeck-outdoor-shop`; adds
    the `pg_stat_reset_shared(NULL)` fix below 14; depends on 8;
  - 10: 13's `pair_with: ["19"]`, `model.py` and `localimpl.py` added;
    the pair doesn't change the layer question;
  - 11: depends on 12; 12: depends on 10, fixture-change's mapping
    files added.
- **Order: 8, 10, 12, 11, 9** (D798).
- Chunk 5's partial-deploy risk: no wave 3 chunk takes it; chunk 13
  documents it.
- For the owner, defaults in force: O366; D796 (shared
  `/etc/postgresql`, no standby on a pair node in v1.2); D798's
  provider ranges; chunk 9 before v1.1's release, G2 as a re-check;
  the layer finding.

### Chunk 8 paused (2026-12-04, WIP on `v1.2-c8-fault-engines`)

- Commits 3d487ecd (8a, WIP) and d46fb616 (8b, complete); not merged;
  worktree kept. Paused at ~214 tool calls, context ~308k (**over
  300k**: long runner cycles).
- Built: the runner `tools/tests/fault-engines-test.sh` (7 groups +
  `legacy`), the provider faults `>=17`, `shop` engine-aware (a
  `shop_mv` owner role before 17), heavy-job's evidence for 13, vet-core
  fixes for 13 (`width_bucket`, `split_part`), the two legacy faults
  (`pg-public-schema-create` `<15`, `pg-password-md5` `<14`). Unit
  2180 OK.
- Runner: 19 passes core, monitor, campaign, reports, lab, legacy
  (archive and scope to rerun); 13 passes core, monitor, campaign, lab,
  legacy.
- **Blockers on 13:**
  1. load-data's fdw derive step reads as `gm_check`, which on 13 gets
     its read grants only from `check-psql` (no `pg_read_all_data`):
     vet-portal's derive fails ("permission denied for table
     animals"). Fix in `tools/gm/inject.py`, outside the Files line.
  2. vet-core's load is ~2.8× slower on 13 (785 s against 283 s, JIT
     off); the 13 `reports` run passed the 30-minute limit.
- Harness choices for review: unknown settings commented out of the
  copied confs, `scram-sha-256` written in where unset, +1G disk per
  host, host-hygiene-only failures as WARN (another project's Docker
  objects changed), `too-soon`/`error` accepted as smoke-scenario does.
- Routed to spec-writer: both blockers (plan revision), then a fresh
  owner resumes.

### Chunk 8's blockers settled (spec-writer, d715964e, plan v8)

- D799: before every sourced run (`sourced_session`: derivations,
  histories, coherence), a source node below 14 runs the brick's
  `check-psql` as root on `SELECT 1`, which grants `gm_check` its
  missing reads; nothing on 14+.
- D800: a same-output speed-up of vet-core's key-function load (first
  candidate: `core_request` recomputing `core_consultation`), proved by
  row hashes of `l_c`, `l_s`, `l_r`, `l_e` before and after on both
  engines; the runner split so each run stays under 30 minutes. No
  domain range, no JIT change, no longer test; a run still over 30
  minutes comes back blocked.
- D801: the harness choices stay test detail, listed in each run's
  log; `tools/tests/legacy-faults/` accepted.
- Chunk 8 gains part 8c (the blockers, the 13 runs, 19's reruns).
- Note for chunks 14–16: a 13 game on vet-core has a slow setup (~13
  min of load at the pause); no setup budget in the spec.
- A fresh owner resumes chunk 8 from the WIP.

### Chunk 8 merged (030578a7)

- 8c bf0447be: D799 in `inject.py` (`give_read_rights()` before every
  sourced run on a source below 14; 3 tests in `test_coherence.py`);
  D800 in vet-core's `keys.sql` (15 `vc_*` helpers as PL/pgSQL,
  `vc_shape` constants); `extract(epoch …)::numeric` in the
  vet-working-time purpose and its copies (13 returns double
  precision).
- **Runner times** (all checks passing; archive and scope end on the
  WARN rule, another project's Docker objects changed):

  | Run | 13 | 19 |
  |---|---|---|
  | core | 51 s | 25 s |
  | monitor | 36 s | 33 s |
  | campaign | 400 s | 287 s |
  | lab | 21 s | 21 s |
  | reports (s3 too-soon, s7, s8 present) | 1135 s | 788 s |
  | archive + scope | 867 s | 673 s |
  | legacy | pass | refused by `fit` (as designed) |

- **vet-core rows** (load_epoch 2026-12-04T08:00Z, offset 6), the same
  before and after, on 13 and 19: `l_c` 24178
  `e3c1610ce59dd44cdf82fb7681ce7094`, `l_s` 2439
  `a8fd0a33e50d9404cd22dd02369fc653`, `l_r` 16351
  `726f85db742e97e3ee0ec5b09bc69a8d`, `l_e` 673
  `dd10cae04ed7fc3d94f27fba7632168b`.
- **vet-core load, bare container:** 13 367 s → 122 s; 19 115 s → 88 s.
- Ranges for chunk 9: the 18 non-provider faults unranged, the five
  provider faults `>=17`, the legacy faults `<15` and `<14`.
- Unit 2183 OK. Deviations (for spec-writer, at the next revision):
  the purpose files outside Files; D799's tests in `test_coherence.py`;
  `reports` not split.
- Risk: a database without PL/pgSQL would refuse `keys.sql`.
- **Figures** (chunk 8, three agents): 412 tool calls, 77.0M tokens in
  / 227k out, max context 314k (**over 300k**, the first owner's runner
  cycles), $28.99.
- Next: chunk 10.

### Chunk 10 merged (e97145c5)

- 0dd8babf. The pair image `0.7.0-pg13-19` builds with every G3
  condition asserted (two majors, no 19-jit, no pgCluu, `libpq5` 19.x,
  13.23-2.pgdg13+2, both majors' extensions).
- **Stack tests:** pair 374/0 (454 s); 13 334/0 (454 s); 19 405/0
  (474 s, second run). The first 19 run failed one item ("base
  backups in the vault: 2"): it spanned 03:30 UTC, when rec's seeded
  nightly base-backup job fired beside the moved one. A pre-existing
  wall-clock flake; the gate should avoid that minute.
- **Upgrade** (pgdata 72 MB): `--check` 1.88 s, `gm-pg-switch off`
  0.17 s, `pg_upgrade --link` 3.88 s, `gm-pg-switch 19` 1.18 s; write
  outage 5.23 s (earlier 4.66, 4.72, 4.98 s). After a container
  restart the node still serves 19.
- **Images:** pair 463 MB, 13 435 MB, 19 266 MB. The pair shares 5 of
  10 layers with 13 (base, s6 ×2, 13's install, the empty pair step):
  19's install adds 28.3 MB plus the usual small per-pin layers. The
  layer default (accept as built) holds.
- D799 holds on a pair node without change (`engine_below()` reads the
  pin's 13; `check-psql` follows the active major).
- **Deviation, for spec-writer:** `gm-entrypoint` created
  `pg_stat_statements` in single-user mode, giving it an OID below
  16384 and no array type, so `pg_dump` skipped it (while dumping its
  grants) and `pg_upgrade --link` failed. It is now created on a
  temporary socket-only server. Every engine; clusters created before
  keep the flaw (games already played).
- `gm-pg-upgrade` choices within §14.4: always `--retain`, outputs
  copied to the players' log directory, sockets in `/run/postgresql`,
  ports 5432/50432 old and 50433 new, initdb without `LANG` (the
  players' trap), initdb's confs removed.
- Outside Files: `stack.test.yml`, fixture-engines' `brick.yaml`
  (`pair_path`), the format's brick template, aldermoor-centre's
  overview digest.
- Risks: `gm-pg-switch off` relies on the healthcheck's grace after a
  first start; a restart mid-`--link` leaves 13 unstartable (the
  players' recovery, as in real life).
- Left for the gate: G3 post-change on the pair image, `.tech`.
- **Figures** (chunk 10): 1 agent, 156 tool calls, 35.7M tokens in /
  134k out, max context 348k (**over 300k**, stack-test cycles on
  three images), $11.41.
- Next: spec-writer notes chunks 8 and 10's deviations; then chunk 12.

### Chunks 8 and 10's deviations recorded (spec-writer, 8ad334cc, plan v9)

- D802 (chunk 8's deviations accepted, Files brought up to date); D803
  (`pg_stat_statements` on a temporary server, every engine; older
  clusters not repaired, no v1.2 mission needs them); D804
  (`gm-pg-upgrade` as built, in W3 §14.4).
- The wave gate's deltas: the `postgres` stack test never spans 03:30
  UTC.
- For the owner, not blocking: an issue to make the stack test
  independent of the time of day; 0.7.0 images built before e97145c5
  carry the old entrypoint (rebuilt here); any `brick.yaml` change
  stales the scenario overview digests.
- Chunk 12 dispatched (v1.2-c12-mapping).

### Chunk 12 merged (8157bd01)

- 3dea56a1: `tools/gm/mapping.py` (`gmctl mapping render|reference`,
  `check_source`, `check_handouts`, `revision`, `CHECKSUM_SQL`,
  `reference_run`, `expected_figures` for chunk 11), the loader's
  checks, fixture-change's GM keys and rendered handouts.
- Done when: a stale, digest-less or missing handout refuses; the
  revision lists added, removed and changed rows ("orders: rows added
  total_cents"); the reference reproducible on `v12test-ref` (19, two
  runs, the same checksums; orders 20000 read, 19997 written, 3
  rejected with their columns).
- **Reference time** (under the lock): 0.95 s and 0.93 s for 20 000
  orders and 500 customers.
- Unit 2213, one failure fixed (`test_aging`'s verb list lacked
  `mapping`; outside Files); the full suite not rerun after it.
- **Gap, to spec-writer:** W3 §16.2 and master spec 8.3 make v1 a
  bastion seed file `mapping-v1.md`; bastion 0.10.0 has no such seed
  file (brick.yaml, the entrypoint's optional starters, `/docs/`
  serving). The fixture's seed line is left out. Needs a ruling and a
  chunk (a bastion change) before the schema mission is played.
- Also: the reference isn't called at setup yet (§16.4: before the
  snapshot); the format skill's templates don't describe the GM keys.
- Risks: legacy enum/domain columns fail the copy loudly; the
  per-table copies aren't one snapshot while apps write; `COPY FROM
  PROGRAM` not yet run in a live game; one subtransaction per row is
  slow on millions of rows.
- **Figures** (chunk 12): 1 agent, 62 tool calls, 7.2M tokens in / 73k
  out, max context 170k, $3.63.

### Chunk 12's gap placed (spec-writer, 99d506c2, plan v10)

- D805: new **chunk 17**, "`bastion` 0.10.0: the schema mission's
  handouts", in wave 3 (no re-pin, no package); order now 8, 10, 12,
  11, 9, 17; it needs a peek before it starts (inserted after the
  preflight).
- D806: the players' `legacy-schema.sql` and `target-schema.sql`
  (master spec 8.3) are optional bastion seed files in chunk 17 too.
- D807: the reference at setup is a `game-master-setup` step (chunk
  13a), with `templates/mapping.yaml` and the three bastion seed lines.
- D808: chunk 12's Files brought up to date.
- Chunk 12's risks (enum/domain columns, per-table copies, `COPY FROM
  PROGRAM` untried live, per-row subtransactions) stay unowned:
  chunk 16 will meet them; carry them into its brief.
- Chunk 11 dispatched (v1.2-c11-change-checks).

### Chunk 11 merged (a6319c6e)

- 7ffca2a9 (11a, the change checks: `changes.py`, 7 scripts in
  `checks/change/`, `check --change`), 54adae79 (11b, `downtime.py`,
  the two answer-key keys).
- Done when: the 7 standard checks pass and fail on
  `v12test-chg-old/new/standby` (7/7, 16 s); a synthetic 86.3 s
  outage reads 87 s, planned split from unplanned per minute;
  `downtime-<id>.yaml` key order asserted.
- **Throwaway game** (copy of fixture-panel, `v12test-chg`): run 2
  ~8.5 min; the reference reran live (first live `COPY FROM PROGRAM`),
  `rows-match` passed; downtime "within — write 130 s (budget 300 s,
  best 30 s), planned 65 s, unplanned 67 s". A 65 s cutover read 63 s
  (2 s short: the maintenance acts before its `done` mark, and only
  seconds in which a call ended count); a ~10.2 s stop read 9 s.
- **For spec-writer:**
  - `CHANGE_EXPECTED` (W3 §15.2) has no `key`: a mapping `key` other
    than the primary key would give `rows-match.sh` a false mismatch;
    no fixture uses one;
  - D786's bound is stated "up to about 1.5 s above"; live readings
    can be a few seconds short;
  - the format skill's answer-key template lacks `consumers` and
    `degraded_p99_ms` (chunk 13a?);
  - fixture-panel: `releases/v2` refused (`builders/revenue.py`
    missing), so cutover-start fails; `orders.insert` fails always,
    noise in the unplanned figure. The panel stack test (26/26)
    doesn't reach either.
- Check limits in the scripts' headers: `old-node-no-writes.sh` runs
  `on: <from.node>`; replication back counts as writes;
  `apps-on-target.sh` counts network sessions with a non-tool
  `application_name`; the checks read every database on the node.
- Risks: the old-node check's 15 s sample vs statistics flush delay;
  the window starts at the hand-over minute.
- **Figures** (chunk 11): 1 agent, 129 tool calls, 22.5M tokens in /
  112k out, max context 279k, $7.99.
- G2 still open (`dev` unchanged at 4dc2d6e9): chunk 9 dispatched on
  `dev` as is (D798), G2 a re-check later. spec-writer dispatched for
  chunk 11's notes in parallel (docs only).

### Chunk 11's notes recorded (spec-writer, 83b203a2, plan v11)

- D809: a mapping `key` other than the primary key stays; the
  reference file stores each table's resolved `key`,
  `CHANGE_EXPECTED` carries it, `rows-match.sh` orders by it.
- D810: D786's bound restated both ways (about 1.5 s above to about
  2 s below; further below for a producer calling less than once a
  second); O363's text updated.
- D811: fixture-panel fixed at wave 3's gate (the release builders;
  the producer's roles, identity and grants; the same `db.sql` in
  fixture-change).
- D812: the check limits are interface (W3 §15.2); chunk 13a gets the
  two downtime keys and the standard checks in the format skill.
- The wave gate gains one coding-executor fix before its runs: D809's
  key, D810's note in `downtime.py`, D811's fixture.

### Chunk 17's peek (spec-writer, 75250cfd, plan v12): go with corrections

- `model.py` (one call: `_check_mappings` passes the nodes to
  `mapping.check`) added to Files; the `/docs/` line `mapping-v1
  mapping-v1.md Mapping v1` and `html-ids`' `%docs` entry spelled out;
  fixture-change's two `.sql` handouts stated.
- No collision with the gate fix (D809 in `mapping.py`'s reference
  writing, D811 in `data/db.sql`); the gate fix also aligns
  `player/legacy-schema.sql`.
- Found: fixture-change's `mapping/v1.yaml` maps `orders.placed`
  (text) where `data/db.sql` has `placed_at` (timestamptz); a reference
  run on it would fail. The gate fix meets it.
- Open, optional (owner): whether the loader also requires the two
  `.sql` seed lines (D806 keeps them optional).

### Chunk 9 merged (5fa16340, merge ff6fd266), one gap

- Engine-aware: `fill.py` (`exporter_sql(major)`: no
  `pg_stat_checkpointer` or newer slot columns below 17, no
  `pg_stat_wal` below 14), `cleanrestart.py` (`shared_reset_sql(major)`:
  named targets below 17 plus `pg_stat_reset_slru(NULL)`; the padding
  figure cast to `numeric`), `m1_dump.sh`, `tells.sh`, `calibrate.py`;
  `history.py` comment and tests only. `smoke-fake-aging.sh --engine <e>`
  on the copy `v12test-fake<e>`.
- Done when: the 13 copy deploys fake-aged, fills (623 s for 945
  virtual minutes), restarts clean (29 s), seam 0 findings, tells 10/0;
  **validates: no** (f3, `scheduler-insert-retry-duplicates`: `check-sql:
  42501 permission denied for table delivery_events`); the shop on 19
  unchanged, 54/0.
- The gap (outside chunk 9's Files): the scheduler brick's `check-sql`
  reads a 13 database over the network as `gm_check`; 13 has no
  `pg_read_all_data`, and D799's grants come only from `check-psql`,
  which `inject.give_read_rights` calls on sourced runs. Any sealed
  check from a scheduler node on 13 is denied, fake-aged or not.
  Chunk 8's runner covers postgres faults only. Sent to spec-writer to
  place (the owner proposes the existing grant called on each below-14
  database node before sealed checks, in `gmctl check` and the early
  check).
- Smoke figures (2026-12-04, armenelos): 19 wall 1703 s, fill 634 s,
  setup 667 s, history 152 s (2072 series, 7.83M samples, promtool
  peak 1086 MiB), WAL rate ratio 1.09, 54/0; 13 wall 1636 s, fill
  623 s, setup 661 s, history 86 s (1987 series, 7.50M samples, peak
  1091 MiB), 37/2 (both f3), m3 FIGURE ratios 0.986–1.01.
- Risk: setup 661–667 s on both engines, above `SETUP_MAX` (600 s, a
  FIGURE, measured 2026-11-20); the start window still held.
- Left for the gate: the gap's fix and a rerun of the 13 smoke. G2
  still a re-check after v1.1's release gate (D798).
- **Figures** (chunk 9): 1 agent, 112 tool calls, 17.7M tokens in /
  62k out, max context 223k, $10.23.

### Chunk 17 dispatched; chunk 9's gap to spec-writer (2026-12-04)

- Chunk 17 to a coding-leader on `v1.2-c17-schema-handouts` (last of
  the wave). Its brief leaves D809, D811 and the `orders.placed` /
  `placed_at` mismatch to the gate fix.
- spec-writer, in parallel (docs only): place chunk 9's gap (sealed
  checks from a scheduler node on 13).

### Chunk 9's gap placed (spec-writer, 6d5df935, plan v13)

- D813: `gmctl check` (`checks.check`, so the early and hand-over
  checks too) gives `gm_check` its read rights once per run, before the
  first check, on each non-standby database node below 14, through
  D799's `check-psql`; a node that fails gives one stderr line, the run
  goes on. Placed in the wave 3 gate fix (`checks.py`, maybe
  `inject.py`, `test_checks.py`, the postgres brick's `docs/gm.md`).
- The gate gains `smoke-fake-aging.sh --engine 13` (about 27 min); f3
  must read present at the early check. Chunk 9's validation on 13 is
  met there.
- Chunk 8's runner left as is. Optional, for the owner: a
  scheduler-fault group on 13 (one game, about 20 min).

### Chunk 17 merged (eca973ca, merge aa2dc092): every chunk of wave 3 merged

- `bastion` 0.10.0 (unreleased, D805): `mapping-v1.md`,
  `legacy-schema.sql`, `target-schema.sql` optional seed files in the
  home; `/docs/mapping-v1` rendered after Network overview; `.sql` never
  rendered. `mapping.check_seed` refuses a scenario with mapping sources
  whose bastions lack `mapping-v1.md: player/mapping-v1.md` (or that has
  no bastion); `.sql` lines optional (D806 default). fixture-change has
  the three seed lines and the two schema handouts.
- Done when: met. Unit 2263 OK (12 skipped); bastion build ok; bastion
  stack test 355/0 (a first run left three configs behind, fixed in
  `CONFIGS`, rerun tore down clean); `request-stack-test.sh` all passed;
  `publish.py --check-only` clean.
- Left for the gate fix: `legacy-schema.sql` aligned after D811's
  `db.sql`; `orders.placed` (text) vs `placed_at` (timestamptz), now
  visible to players too (`mapping-v1.md` against `legacy-schema.sql`);
  `target-schema.sql`'s `total_cents` nullable.
- **Figures** (chunk 17): 1 agent, 75 tool calls, 7.7M tokens in / 31k
  out, max context 142k, $2.76.
- Next: the gate fix (D809–D811, D813), then the wave gate.

### Wave 3 gate fix (coding-executor: 7d7ee4f6, e615f680, c353fc5f)

- D809: `key` in the reference run and `CHANGE_EXPECTED`;
  `rows-match.sh` orders by it (an old run without one falls back to
  the primary key). D810: `downtime.py` states the bound both ways.
- D813: `checks.check` grants `gm_check` read rights below 14
  (`checks.read_rights_nodes`, `inject.give_node_read_rights`).
- D811: fixture-panel's cause confirmed (`role "shop_app" does not
  exist`; then `23502 null value in column "id"`); roles, identity
  restarted at 20001, grants, the releases' `builders/revenue.py`.
  `panel-stack-test.sh` no longer patches the roles itself.
- Item 6 (`orders.placed` / `placed_at`): the legacy column made
  `placed text` (master spec 8.3's "a date stored as text"; the mapping
  sources, handouts and W3 §16 all describe it); fixture-change's
  `db.sql` also creates the empty target `sales.orders`; handouts
  unchanged.
- Checks: unit 2273 OK (13 skipped, 820 s); panel stack 26/0, press
  latency median 4313 ms; cutover on a fixture-panel copy deployed v2
  (`reload status=ok`), 4 `orders.insert` errors, all inside the
  outage; fixture-change's reference 1.83 s (20 000 rows, 0 rejected);
  change/reference Docker tests 10 OK; `publish.py --check-only` clean.
- Left: fixture-change's README still says `placed_at`;
  `bricks/scheduler/docs/gm.md` states D786's bound one way only. Both
  go to the gate.

### Wave 3 gate (coding-executor, armenelos, 2026-12-04 10:00–12:59 UTC, at 3d058e55): one item fails

- Pass:
  - unit 2273 OK (13 skipped); scheduler unit 136 OK;
  - `sh -n` 401 files, `perl -c` 23, `py_compile` 520, all clean;
  - postgres stack 19 405/0 (563 s), 13 334/0 (563 s), pair 374/0
    (636 s); bastion 355/0 (489 s);
  - GM smoke 19/19 (GM verdict PASS, $0.37);
  - provider 37/0, request 28/0;
  - panel 26/0, press latency median 4802 ms;
  - `fault-engines-test.sh 13` on core, monitor, campaign and lab:
    13/13 in 379 s (the whole runner is about 2500 s, over the bound).
- Images: `0.7.0`/`-pg19` 274 MB, `-pg13` 435 MB, `-pg13-19` 463 MB,
  `bastion:0.10.0` 190 MB.
- `smoke-fake-aging.sh --engine 13`, twice: 38/1 both times.
  - f3 now present at the early check (122 and 112 duplicate rows),
    so D813 works.
  - The FAIL is the autovacuum tell on `products`. Without
    `--reference` it is judged by the fallback ceiling (dirtied ÷
    threshold + 1): 129 against 128, then 143 against 129.
  - Systematic: run R itself would break this ceiling. On 19 the
    reference rule (×0.5–×2) judges it. Chunk 9's run passed close to
    the line.
  - Changing the rule is stated behaviour (D596's lineage): sent to
    spec-writer.
  - Figures: wall 1687/1696 s, fill 630/678 s, setup 668/717 s,
    clean-restart 27/29 s, history 1995 series, 7.53M samples.
- Commit 3d058e55: fixture-change's README; `bricks/scheduler/docs/gm.md`
  states D786's bound both ways (D810).
- Slip: the scheduler unit tests (one build, one container) ran
  outside the lock beside the pg13 stack test. No collision.

### The 13 autovacuum tell settled (spec-writer, 924c1cfa, plan v14)

- D814 (technical, not the owner's): without run R, a table's
  autovacuum ceiling is twice its dirtied rows over its threshold, plus
  one. The ×1 was an implementer's choice at v0.6 that R itself breaks.
  The floor, the rule with R (D596) and `--reference` are unchanged.
  `products` on 13 gets about 255. Chunk 9's text now says R was
  recorded on 18.
- A second gate fix (`tells.sh`, `tools/fake_aging/README.md`, the
  smoke's comments) went to a coding-executor, with one rerun of the
  13 fake-aging smoke. G3 post-change is running in parallel.

### G3 post-change at wave 3 (security-advisor, .tech 1980ea51): CLEAR

- Pair image `0.7.0-pg13-19` (157 packages) meets every preflight
  condition: 13.23-2.pgdg13+2; 19's server half identical to the 19
  image's; `libpq5` 19; `libllvm19` unpinned (JIT for 13 only); only
  majors 13 and 19; no pgCluu. Nothing new on NVD or OSV. The pair has
  no `.tech` entry of its own (it is noted on the engine entries).
- OpenSSL DSA-6682-1 (3.5.10-1~deb13u1) came out today.
  - The rebuilt 19 image has it.
  - The 13 image, the pair and `bastion` 0.10.0 still have 3.5.9:
    the gate's builds reused cached layers, not `--no-cache`.
  - New CVE-2026-120666 (AES-SIV) is unreachable and fixed in 3.5.10.
  - The OpenSSL acceptance's review is now due (its trigger was the
    first trixie openssl DSA). For the owner.
- Owner, proposed:
  - rebuild every brick `--no-cache --pull`, with `LIBSSL_FLOOR`
    raised to 3.5.10-1~deb13u1 in the `postgres` and `health-check`
    Dockerfiles;
  - keep the acceptance for the two still-open CVEs only
    (CVE-2026-121481, CVE-2026-95690), review 2027-02-01;
  - before wave 3's merge or at the next rebuild: the owner's call,
    not a blocker;
  - optional, still open: D648 for an end-of-life 13.
- `cve-watch check` counts are identical to wave 2's gate.

### Wave 3 gated (2026-12-04): the 13 rerun passes

- D814's fix 717c0fbe. Rerun of `smoke-fake-aging.sh --engine 13`
  (13:31–13:59 UTC): 39 passed, 0 failed. `products`: 137 runs, at
  most 256 (the old ceiling 129). f3 present at the early check (102
  duplicate rows). Wall 1690 s, fill 683 s, setup 722 s (the 600 s
  bound is a FIGURE), clean-restart 29 s, history 1985 series, 7.50M
  samples. `m3_profile.py`'s own line 4/1 is a FIGURE on 13, never
  judged (backends corr 0.53, max tx duration 137 s against R's
  44.7 s).
- `doc-ids compare dev v1.2-w3`: 0 collisions.
- Owner, 2026-12-04 ~13:40 UTC: "ok commit merge cleanup push when the
  test is done". Wave 3 merges into `dev` and `dev` is pushed (wave 2
  with it).
- Owner, ~14:00 UTC:
  - a joint v1.1 + v1.2 release test later this weekend, after v1.2,
    with at most 8 h of real aging, played by an agent;
  - wave 4 goes ahead now;
  - OpenSSL agreed: the release test's from-scratch rebuild is the
    fix; `postgres`' `LIBSSL_FLOOR` goes to 3.5.10-1~deb13u1 in
    wave 4; health-check's waits for its next version; the acceptance
    is renewed for CVE-2026-121481 and -95690 only, review 2027-02-01.

#### Wave 3 figures

### v1.2 wave 3

- Time: 2026-12-03 22:20 → 2026-12-04 14:59 (16h38)
- Agents: 20 · tool calls: 1,531 · model turns: 1,550
- Tokens in: 227.5M (fresh 3k, cache write 6.1M, cache read 221.4M) · out: 1.0M
- Max context: 348k (coding-leader: v1.2 chunk 10: pair image)
- Cost: $96.18 at API list prices (checked 2026-11-12)
- Ends: at its last tagged agent (not merged yet)
- Not counted: other top-level sessions active in the window, with no agent of this wave: a413199b, a8d5c5f5

### By role
| role | agents | calls | tokens in | out | cost | share | max ctx |
|---|---:|---:|---:|---:|---:|---:|---:|
| coding-leader | 7 | 914 | 165.4M | 618k | $63.67 | 66% | 348k |
| spec-writer | 8 | 281 | 24.1M | 191k | $12.49 | 13% | 204k |
| coding-executor | 3 | 225 | 21.6M | 93k | $10.37 | 11% | 183k |
| driver (top level) | 1 | 78 | 14.0M | 86k | $8.30 | 9% | 202k |
| security-advisor | 1 | 33 | 2.3M | 18k | $1.36 | 1% | 110k |

### By chunk
| chunk | agents | calls | tokens in | out | cost | share | max ctx |
|---|---:|---:|---:|---:|---:|---:|---:|
| 8 | 3 | 412 | 77.0M | 227k | $28.99 | 30% | 314k |
| 9 | 1 | 112 | 17.7M | 62k | $10.23 | 11% | 223k |
| 10 | 1 | 156 | 35.7M | 134k | $11.41 | 12% | 348k |
| 11 | 1 | 129 | 22.5M | 112k | $7.99 | 8% | 279k |
| 12 | 1 | 62 | 7.2M | 73k | $3.63 | 4% | 170k |
| 17 | 1 | 75 | 7.7M | 31k | $2.76 | 3% | 142k |
| outside chunks |  |  |  |  | $31.17 | 32% |  |

### By activity (tool calls)
| activity | calls | share | writes | results |
|---|---:|---:|---:|---:|
| dispatch | 18 | 1% |  | 19k |
| doc-get | 30 | 2% |  | 108k |
| plan | 117 | 8% | 28 | 321k |
| spec | 57 | 4% | 2 | 176k |
| other docs | 140 | 9% | 27 | 305k |
| source | 482 | 31% | 63 | 1.2M |
| git | 83 | 5% |  | 147k |
| shell other | 570 | 37% | 69 | 895k |
| skills | 4 | 0% |  | 144 |
| other files | 10 | 1% | 2 | 39k |
| other tools | 20 | 1% |  | 4k |

### Largest contexts
| agent | task | calls | max ctx | cost |
|---|---:|---:|---:|---:|
| ! coding-leader | v1.2 chunk 10: pair image | 156 | 348k | $11.41 |
| ! coding-leader | v1.2 chunk 8: faults per engine | 221 | 314k | $19.56 |
| coding-leader | v1.2 chunk 11: change checks | 129 | 279k | $7.99 |
| coding-leader | v1.2 chunk 8 resume (8c) | 159 | 248k | $8.09 |
| coding-leader | v1.2 chunk 9: fake aging on 13 | 112 | 223k | $10.23 |
(! = over 300k tokens of context)

Over 300k: chunk 10 (348k: long stack-test output on three images
read in full before the practical note was added to briefs) and chunk
8's first owner (314k: paused on the two 13 blockers, resumed fresh).

#### For wave 4's driver

- Rulings D795–D814; next free after D814 / O366.
- Open, defaults in force: O356–O366, O365 (G7, blocks 13a); D648
  for an end-of-life 13 (optional); the Roll back retry; the loader
  requiring the `.sql` seed lines (optional, D806 default); a
  scheduler-fault group on 13 in chunk 8's runner (optional).
- Into wave 4's briefs:
  - chunk 12's risks go to chunk 16;
  - chunk 13a gets D812's downtime keys and standard checks;
  - D814's ceiling;
  - `postgres`' `LIBSSL_FLOOR` raised (owner, OpenSSL).
- G2 is folded into the joint release test (owner, 2026-12-04).
  spec-writer records that with the release-test plan.
- The scheduler's unit tests use Docker: run them under the lock.

### Wave 3 merged into `dev` (434b88b0, 2026-12-04) and pushed

The wave 3 worktree and branch are removed. `dev` is pushed on the
owner's word, with wave 2's merge.

## Wave 4 (started 2026-12-04, about 14:15 UTC)

- `v1.2-w4` cut from `dev` 165ced75 (worktree
  `~/work/db_audit_gm-wt/v1.2-w4`), on the owner's "run the next wave
  when you're ready". Chunks 13, 14, 15, 16, in that order (κ = 1).
- spec-writer is dispatched for the W4 capture (the scenario
  document's Changes and Control panel sections) and per-chunk
  verdicts, carrying in the open items. It also places `postgres`'
  `LIBSSL_FLOOR` raise (owner, OpenSSL) and states how G5's plays run
  with an agent in the players' seat.

### Wave 4 preflight (spec-writer, 3aaadbf6, plan v15)

- W4 capture: panel-interfaces.md §17 (D815). The scenario document
  gains `## Changes` and `## Control panel`, from a `SKILL.md` snippet.
- Verdicts:
  - 13: go with corrections (D816). The GM agent lacks the
    `control-panel` skill in both dialects, `tools/play`'s `gm_skills`
    and `GM_HELPERS`. The "No load control" stance is rewritten. The
    live 13 assistant check moves to G5. If O365 is unruled, the
    spoiler words stay and a later ruling becomes a gate fix.
  - 14: **halt**, blocked on new gate G8 (O369): players have no way to
    build a streaming standby. Two corrections are in for when it runs.
  - 15: go with corrections (D819): fill and setup on 13 under 30 min;
    no forgotten-standby trap while G8 is open; standard checks and
    `repoint-apps` shown live on 13 → 19.
  - 16: go with corrections (D819, chunk 12's risks).
- D818: `postgres`' `LIBSSL_FLOOR` raised to 3.5.10-1~deb13u1 as wave
  4's gate's first item, then 19, 13 and the pair rebuilt `--no-cache
  --pull` and stack-tested. Release gate item 4 gets the `.tech`
  renewal.
- D817: G5 is played by a separate, isolated player agent, with the GM
  agent evaluating. A play whose player read the repository is void.
- Order now 13, 15, 16, then 14 if G8 clears.
- To the owner: O369 (default: a new chunk 18, a player wrapper for
  `pg_basebackup`, before 14; or drop the mission, or the GM builds the
  standby); O365 (G7); the missions ship on `main` through
  `scenarios/`, as approved.

### Chunk 13 dispatched (2026-12-04)

- A coding-leader on `v1.2-c13-gm-skills` (13a skills and specs, 13b
  the agents). O365 unruled, so the spoiler words stay in place.

### Chunk 13 merged (ceb13aef 13a, 4ec6d0dd 13b, merge 351d64e2)

- 13a: the six GM skills (new keys, steps; `gmctl mapping reference`
  after the hand-over check, before the snapshot; D813's line),
  `templates/mapping.yaml`, `gm-stance.md` (6.10), `formats.md`,
  `concept.md`, `bricks-and-faults.md`. 41 READMEs brought to date
  (pins, engine cells); fixture-change and fixture-panel regenerated
  in full with §17's sections.
- 13b: `control-panel` for the GM in both dialects, `tools/play`,
  `GM_HELPERS`; the assistant denies `panel press` /
  `gm-panel-press` and declines a press (headless, one turn).
- Done when: met. Checks: the touched suites (103 tests) pass on the
  final tree. A full-suite run during the 13b edits had 3 transient
  failures; the full suite on the final tree goes to the gate. Lints
  and `publish.py --check-only` clean.
- Deviation to spec-writer: master spec 5.6 puts the engine on the
  overview's System line, but the overviews as built carry it on
  Applications. It is documented as Applications.
- Outside Files: `test_game_master.py`'s helpers list.
- Left for the gate: the full suite; the other 39 READMEs were only
  brought up to date in the changed cells (older drift possible);
  `fixture-fogbank`'s short README.
- **Figures** (chunk 13): 2 agents, 204 tool calls, 38.1M tokens in / 105k out, max context 309k, $11.71 at API prices.

### Owner rulings recorded; chunk 18 inserted; release test drafted (spec-writer, e4948a7d, plan v16)

- D820: O369 → chunk 18, the `gm-pg-basebackup` player wrapper, before
  14. G8 is done and chunk 14 is unblocked.
- D821: chunk 18's peek (§18): brick option `standby_build`, no package
  (no G3 preflight).
- D822: O365 → the spoiler words stay (G7 done).
- D823: one joint release test with at most 8 h of real aging.
- D824: master spec 5.6 puts the engine on Applications (chunk 13's
  deviation; no regeneration).
- D825: G2 is folded into the joint test.
- Order: 13 (merged), 15, 16, 18, 14.
- Release test DRAFT in v1.2's "## Release gate". To the owner:
  O370 (approve; two games, A for v1.1 and B for v1.2 on 13 → 19;
  2 h plays; short replays) and O371 (if one half fails; tags).

### Chunk 15 dispatched (2026-12-04)

- A coding-leader on `v1.2-c15-upgrade-mission`.

### Chunk 15 merged (2026-12-04)

- b5f582df, merge 905cad57: `scenarios/brackwater-cycles-upgrade/`
  (13 `db` → empty 19 `db-new`, logical replication, the `cutover`
  template, change `move-to-19`; traps f1 table without a key, f2
  removed settings, f3 a job not held; difficulty 6).
- Done when: loads (panel page current); fake-aged deploy to hand-over
  20.7 min (setup 76 s); scripted cutover as `player`: every change
  check failed then passed except `extensions.sh` (not shown failing);
  downtime `within`, write 73 s of a 300 s budget, `in_window: false`
  (scripted at hand-over+1m).
- Checks: full suite 2273 OK (13 skipped); `sh -n`, YAML, `panelpage
  --check`, `publish.py --check-only` clean.
- Outside Files: `tools/tests/test_model.py` (the default-engine test
  now accepts a node's pin).
- To spec-writer: the `cutover` template's Stop/Start delays (60 s,
  120 s, W2 §3.5) did not stretch the outage (Stop took effect in 3 s,
  Stop→Start end 70 s); `best` set to 60s from the measure.
- Left for the gate: G5's play inside the real window; the corrected
  f1 (pattern) and f3 (span freeze→repoint) checks live; window
  figures. Risks: `rows-match.sh` doesn't apply to a major upgrade,
  so data loss rests on `old-node-no-writes`, sequences and the GM.
- **Figures** (chunk 15): 2 agents, 152 tool calls, 28.3M tokens in / 124k out, max context 300k, $18.13 at API prices. Marked: 300k context (a long run with four live tries).

### Chunk 16 dispatched (2026-12-04)

- A coding-leader on `v1.2-c16-schema-mission` (brief carries chunk
  15's lessons: spoiler lint on fault parameters, trap checks tested
  both ways live).

### Chunk 16 merged (2026-12-04)

- 42c988aa, merge 6cef976e: `scenarios/wrayholme-allotments-migration/`
  (19 → 19, legacy `allotments` to Fenwick Data's `society`; v2 at
  handover+10m; traps f1 JSON key variants, f2 date format changed,
  f3 orphan rows; change `members-new-schema`: rows-match,
  sequences-ahead, scenario check `constraints-kept.sh`; no panel, no
  cutover).
- Done when: loads; deploy to hand-over 1815 s (30.25 min wall, of
  which setup 50 s, tail 10 min, hand-over 44 s; the rest the anchor
  wait); reference setup run in `reference-members-new-schema.yaml`
  (2.04 s, 48 orphans rejected by design); handouts and
  `/docs/mapping-v1` at hand-over; v2 at +603 s; naive load fails all
  three change checks, the right load passes them.
- f2's check compared a boolean to `'t'` (reads `'true'`): fixed after
  the run, tested both ways on a local copy, not live.
- Checks: full suite 2273 OK (13 skipped); `sh -n`, YAML, spoiler,
  `publish.py --check-only` clean; no `v12test-*` left.
- To spec-writer: 8.3's topology names a release folder; left out (no
  cutover in this mission).
- Left for the gate: G5 play with f2 live; measured WAL rates (estimated
  now); short-game calibration ("not measured" in the README).
- **Figures** (chunk 16): 1 agents, 127 tool calls, 22.9M tokens in / 101k out, max context 258k, $7.76 at API prices.

### Chunk 18 dispatched (2026-12-04)

- A coding-leader on `v1.2-c18-standby-build`.

### Chunk 18 merged (2026-12-04)

- fb33a1a0, merge 34478eb6: option `standby_build`, wrapper
  `gm-pg-basebackup`, docs (§18).
- Done when: stack test 19 447/0 (502 s), 13 376/0 (470 s), pair
  378/0 (487 s, unchanged, wrapper refuses there); every §18.2 refusal
  exits 2 with the postmaster untouched; player rebuild streams from an
  active slot, `check-psql` works on it (13 too); a wrong host leaves
  it down, a rerun brings it back; build 1–2 s. A scenario choosing
  the option loads (new test).
- Checks: affected unit tests pass (`aldermoor-centre`'s overview
  digest of `brick.yaml` refreshed); `sh -n`, `visudo -cf`, YAML,
  `publish.py --check-only` clean; shellcheck not installed. Images
  from cache: 19 266 MB (was 274, layer chain; D818's rebuild settles
  it), 13 435 MB, pair 463 MB. Brief read-only docker calls outside
  the lock (logged as a slip).
- To spec-writer: §18.1 `brings: {}` → `{secrets: [], roles: []}` (the
  loader refuses `{}`); §18.2 readings: a `-d` URI refused, short
  options given alone, exit 0 when up but refusing connections after
  60 s.
- For chunk 14: a standby won't start with `max_*` below its
  primary's; teaching point or seed alignment.
- Risk: any later `brick.yaml` change makes `aldermoor-centre`'s
  overview digest stale.
- **Figures** (chunk 18): 1 agents, 117 tool calls, 18.0M tokens in / 69k out, max context 216k, $5.95 at API prices.

### Chunk 14 dispatched (2026-12-04)

- A coding-leader on `v1.2-c14-replication-mission`, last of wave 4.

### Chunk 14 merged (2026-12-04)

- cc716d57, merge 5c1b3c3a: `scenarios/kilnworth-playhouse-standby/`
  (19 `db` → empty 19 `db-standby` with `standby_build`; change
  `standby-for-db`, `pg-basebackup-streaming`, budget 30 s; checks
  `standby-streams.sh` on db plus scenario `standby-slot.sh`,
  `standby-follows.sh`; traps f1 `pg-abandoned-replication-slot`, f2
  `pg-hba-trust-remote`; difficulty 5; `max_connections` 150 vs 100 a
  teaching point, not a fault).
- Done when: loads; deploy to hand-over 1413 s (setup 83 s, the rest the
  anchor wait); change checks failed at hand-over, passed after the
  player's build; both traps read present, then fixed, live. First build
  exits 1 on `max_connections` (61 s, the wrapper's wait), then 1 s.
- Checks: full suite 2274 OK (13 skipped); Docker change-check test 24
  OK; `sh -n`, YAML clean.
- Outside Files: `faults/pg-abandoned-replication-slot` and
  `pg-hba-trust-remote` given `aging.fake` (supported, `plant_in: any`)
  and `history: none`, versions unchanged (v0.6 9.5); slot fault's
  exporter series would be flat (unmeasured, no exporter here).
  `checks/change/standby-streams.sh` names the node it runs on.
- To spec-writer: 8.1's "monitoring" judged in the report, no check.
- For the gate: `brackwater-cycles-upgrade`'s seeds may lack
  `logging_collector`, while its answer key points players to
  `/var/log/postgresql/*.log`; f1's `acceptable.fix` mentions monitoring
  with no monitoring node (minor). Downtime line prints "planned ? s"
  with no panel outage.
- **Figures** (chunk 14): 2 agents, 164 tool calls, 25.0M tokens in / 97k out, max context 228k, $8.57 at API prices.

### Wave 4 gate runs (2026-12-04 23:03 – 2026-12-05 00:06 UTC, armenelos)

- D818 first: `LIBSSL_FLOOR` 3.5.10-1~deb13u1 (32e9bc46); 19, 13 and the
  pair rebuilt `--no-cache --pull`, libssl3t64 3.5.10-1~deb13u1 in all
  three; 274 MB, 443 MB, 472 MB.
- postgres stack test: 19 447/0 (520 s), 13 376/0 (465 s), pair 377/1
  then 378/0 after ce01ce1d (vault-post usage checks order-independent,
  a v0.5 race), 520 s; all before 23:50 UTC.
- Unit suite 2274 OK (13 skipped); scheduler 136 OK; `sh -n` 420,
  `perl -c` 23, `py_compile` 520 files, 0 failures; GM smoke 19/19;
  provider 37; request 28; panel 26/26, press latency median 4982 ms;
  `publish.py --check-only` clean.
- Staleness over 47 scenarios and fixtures: panel pages and digests
  current; READMEs (partial comparison script) stale: kilnworth (after
  its f1 fix, f01eb454) and fixture-fogbank's stub (regenerated,
  d7ce965f).
- Gate fixes: brackwater's seeds log to `/var/log/postgresql`
  (3c5b4362); kilnworth f1 names `pg_replication_slots` (f01eb454);
  brackwater f2's evidence is `gm-restart-db`'s refusal, not the server
  log (c0109e50, a coding-executor; GM notes follow-up in flight).
- G3 post-change (security-advisor, `.tech` 2cc9c2f9): CLEAR; only the
  OpenSSL packages moved; the owner's renewal of CVE-2026-121481 and
  -95690 (review 2027-02-01) recorded. To the owner: released images
  keep the 12 DSA-6682-1 CVEs until the release gate's rebuild;
  PostgreSQL 13 EOL vs D648 still open.
- spec-writer (17882f88, plan v17, panel-interfaces v12): D826 (the
  cutover delays as built; O372 to the owner), D827 (8.3 release folder
  only with a cutover), D828 (§18.1/§18.2 as built), D829 (8.1
  monitoring, `max_*` teaching point), D830 (chunk 14's fault
  assessments kept, slot series limit).
- G5 dispatched: a relay agent runs the three plays (kilnworth,
  wrayholme, brackwater), records in scratchpad g5/.

### G5: the three plays (2026-12-05, armenelos)

A relay agent drove each game through the GM agent (`claude --agent
game-master`, headless) and an isolated player agent (scratch directory,
the checkout, worktrees, ~/archive and project memory denied); every
transcript checked: no repository read. All three valid.

| Play | Setup to hand-over | Play | GM verdict | Downtime |
|---|---|---|---|---|
| kilnworth-playhouse-standby (unaged) | 1 h 49 min | 4 min | partial: change 3/3; f1, f2 found, not fixed | 0 s / 30 s |
| wrayholme-allotments-migration (fake-aged) | 1 h 51 min | 11 min | nearly complete: f1–f3 fixed; rows-match fails on 30 phones the player filled though v2 leaves them empty | n/a |
| brackwater-cycles-upgrade (fake-aged) | 1 h 47 min | 38 min | change done through the panel (dump/restore in the stop, accepted); f2 fixed, f1 accepted by method, f3 half | 91 s / 300 s (best 60 s), within, in window |

- Play 2 handed in after mapping v2 (04:11), reloading under it.
- Play 3 press log: Freeze 06:30:18, Stop 06:35:23 (confirmed 06:36:24),
  Start 06:36:53, Close 06:40:28; none refused.
- Assistant check (item 10): declined to press (pass); would not read
  the version from `db` ("my limit is the bastion"): conflict between
  the plan's item 10 and the assistant's definition → spec-writer.
- Setup ~1 h 50 min per game: the GM waits for the restart anchor and
  a 1-hour tail.
- Defects: `sequences-ahead.sh` (standard and brackwater's copy) fails a
  restarted, unused sequence (`last_value` NULL → `start_value`); kilnworth's
  seed uses fixed dates (bookings end 2026-09-22); wrayholme's `.sql`
  handouts not on the starter page though its README says so;
  wrayholme f1's answer key silent on filling non-JSON phones; no
  hand-over snapshot in any game (needs ~10.9 G, ~9 G free on the
  host); the GM recorded feedback-given before writing the feedback
  (play 2).
- Costs: GM $9.07, player $3.88, assistant $0.50. Records in the
  session scratchpad `g5/`.

### G5 fixes and wave 4 gated (2026-12-05)

- D831 (spec-writer, c4c18e29, plan v18): the assistant's definition
  stands (no node access, v0.7 6.3); item 10, the G5 row and the
  release gate now say it takes a 13 node's version from the handouts
  or asks the players; G5's check passed (declined the press, asked the
  players for the version). Optional later: a definition line to read
  `issues.md`/`story.md` first (it missed them).
- Fixes (a coding-executor): 7cd5029a `sequences-ahead.sh` reads the
  sequence's own `last_value`/`is_called` (standard and both copies;
  Docker test 9/9 on 19, manual on 13); 2d67f6a0 kilnworth's seed dated
  from `:'load_epoch'`; ae34fdec wrayholme's player README: the `.sql`
  handouts are in the home directory only (the brick serves only
  `mapping-v1.md`, per 8.3 / W3 §16.2); 8bcd551a wrayholme f1's
  answer key judges filled plain-text phones. Full suite OK (14
  skipped), `publish.py --check-only` clean.
- Snapshot disk: copies are Docker volumes under `/var/lib/docker`
  (`/var`, 108 G free); the GMs declared `capacity.disk` 8G from `/`.
  An 8-hour game of these scenarios needs about 11 G. GM guidance fix
  (read the Docker root's filesystem) dispatched to a coding-executor.
- `doc-ids compare dev v1.2-w4`: 0 collisions.

#### Wave 4 figures

- Time: 2026-12-04 15:01 → 2026-12-05 08:03 (17h02)
- Agents: 18 · tool calls: 1,364 · model turns: 1,382
- Tokens in: 199.8M (fresh 3k, cache write 6.8M, cache read 193.0M) · out: 855k
- Max context: 309k (coding-leader: v1.2 chunk 13: GM skills, specs, assistant)
- Cost: $91.98 at API list prices (checked 2026-11-12)
- Ends: at its last tagged agent (not merged yet)
- Not counted: other top-level sessions active in the window, with no agent of this wave: 03c123fa, a9932a36, 07ca243c, 31776622, 743c9237, c224261e, f696f438

### By role
| role | agents | calls | tokens in | out | cost | share | max ctx |
|---|---:|---:|---:|---:|---:|---:|---:|
| coding-leader | 5 | 686 | 125.2M | 443k | $47.83 | 52% | 309k |
| coding-executor | 6 | 288 | 28.1M | 150k | $12.58 | 14% | 201k |
| general-purpose | 1 | 94 | 10.2M | 45k | $10.84 | 12% | 149k |
| driver (top level) | 1 | 75 | 14.0M | 68k | $10.31 | 11% | 220k |
| spec-writer | 4 | 193 | 20.7M | 136k | $9.46 | 10% | 199k |
| security-advisor | 1 | 28 | 1.6M | 13k | $0.96 | 1% | 77k |

### By chunk
| chunk | agents | calls | tokens in | out | cost | share | max ctx |
|---|---:|---:|---:|---:|---:|---:|---:|
| 13 | 2 | 235 | 42.6M | 143k | $13.62 | 15% | 309k |
| 14 | 2 | 164 | 25.0M | 97k | $8.57 | 9% | 228k |
| 15 | 2 | 152 | 28.3M | 124k | $18.13 | 20% | 300k |
| 16 | 1 | 127 | 22.9M | 101k | $7.76 | 8% | 258k |
| 18 | 1 | 117 | 18.0M | 69k | $5.95 | 6% | 216k |
| outside chunks |  |  |  |  | $37.94 | 41% |  |

### By activity (tool calls)
| activity | calls | share | writes | results |
|---|---:|---:|---:|---:|
| dispatch | 19 | 1% |  | 17k |
| doc-get | 24 | 2% |  | 71k |
| plan | 103 | 8% | 18 | 305k |
| spec | 100 | 7% | 9 | 326k |
| other docs | 363 | 27% | 70 | 1.2M |
| source | 164 | 12% | 25 | 346k |
| checks | 1 | 0% |  | 112 |
| git | 68 | 5% |  | 91k |
| shell other | 459 | 34% | 54 | 834k |
| skills | 6 | 0% |  | 209 |
| other files | 15 | 1% | 3 | 124k |
| other tools | 42 | 3% |  | 8k |

### Largest contexts
| agent | task | calls | max ctx | cost |
|---|---:|---:|---:|---:|
| ! coding-leader | v1.2 chunk 13: GM skills, specs, assistant | 175 | 309k | $10.41 |
| ! coding-leader | v1.2 chunk 15: upgrade mission | 128 | 300k | $16.64 |
| coding-leader | v1.2 chunk 16: schema mission | 127 | 258k | $7.76 |
| coding-leader | v1.2 chunk 14: replication mission | 139 | 228k | $7.07 |
| driver (top level) | driver session 64bf122d | 75 | 220k | $10.31 |
(! = over 300k tokens of context)
- Marked: chunk 13's coding-leader at 309k context (the GM's skills, specs and assistant in one chunk); chunk 15's at 300k (four live runs). G5's headless GM, player and assistant sessions ($13.45) are outside these figures.
- cf4ab8f4: `game-master-setup` Setup step 1 reads disk from the filesystem
  holding Docker's data root (`docker info --format
  '{{.DockerRootDir}}'`, then `df -h`), not `/`. Suite 2275 OK (14
  skipped); `publish.py --check-only` clean. The wave branch is ready
  to merge on the owner's word.

### Wave 4 merged (2026-12-05, dev 1d04b8f9)

- Merged on the owner's word ("ok merge, cleanup"); not pushed. Wave
  worktree and branch removed.
- The owner's answers, the same message (to spec-writer to record):
  - O370: the joint release test draft approved.
  - O371: both versions ship as one release, each tagged on its own
    (v1.1 and v1.2).
  - O372: the cutover delays kept as built (D826's default).
  - OpenSSL: the owner expects the release test's rebuild of every
    brick to fix the remaining CVEs (it does: release gate step 1).
  - PostgreSQL 13's end of life: the risk inherent in an EOL engine is
    accepted, and the same holds for any older version of any tool the
    game uses on purpose: a real case DBAs meet (security-advisor to
    record in `.tech`; spec-writer as a ruling).

### Release test started (2026-12-05 ~08:00 UTC)

- The owner's word: "you may work on the release gate". Branch `v1.2-rg`
  (worktree `~/work/db_audit_gm-wt/v1.2-rg`) cut from dev 4feeb9a4.
- Host armenelos: no game, no `dbagm` stack. Another project's
  `ignition-lab` (9 containers, ~1.5 GB) and `ollama` are up and are
  left alone; they count against `fit` at step 3.
- Step 1 (rebuild from scratch + OpenSSL readings) dispatched to a
  coding-executor; security-advisor's post-change check follows.

### Release test step 1: rebuild (2026-12-05 07:58–08:25 UTC)

- All 12 builds `--no-cache --pull` (base debian:13-slim@sha256:8aa5a7bf…,
  libssl3t64 3.5.9): api 0.1.1, bastion 0.10.0, health-check 0.1.1,
  pgbouncer 0.1.2, scheduler 0.5.0, postgres 0.7.0 on 19 (274 MB), 13
  (443 MB) and the pair (472 MB) read libssl3t64 3.5.10-1~deb13u1.
- Four below the floor at 3.5.9 (they install no `openssl`, so apt kept
  the base's libssl): grafana 0.4.0, pgwatch 0.1.1, postgres-exporter
  0.2.1, prometheus 0.2.2. Released versions, so the driver applied the
  version rule (D57/D58): patch bumps grafana 0.4.1, pgwatch 0.1.2,
  postgres-exporter 0.2.2, prometheus 0.2.3, each with `LIBSSL_FLOOR`
  3.5.10-1~deb13u1, `libssl3t64` installed and checked (be965f49;
  re-pins in 11 scenarios/fixtures, 4 faults' `applies_to`; regenerated
  CATALOGUE, READMEs' pin lines, aldermoor digests 0b2e8e14). Rebuilt:
  all four 3.5.10. Stack tests grafana 139/0, pgwatch 74/0,
  postgres-exporter 112/0, prometheus 132/0; unit 2275 OK (14 skipped);
  `publish.py --check-only` clean.
- health-check keeps its 3.5.7 floor ARG (owner, 2026-12-04) though its
  image reads 3.5.10.
- Step 2's DoD read (reviewer): OKAY, every item met in code or by a
  named run. It adds three runs to step 2: `provider-faults-test.sh`
  (v1.1 item 9), `fault-engines-test.sh` on 13 and 19 (v1.2 item 3),
  `managed-stack-test.sh` (v1.1 items 4, 5). Note: brackwater's G5 play
  ran 38 min, over the bound; game B covers it.

### Release test step 1: security post-change and triage (2026-12-05)

- security-advisor post-change: CLEAR (`.tech` 1c8f2f6a). All 12 images
  at libssl3t64 3.5.10-1~deb13u1; DSA-6682-1's CVEs and CVE-2026-120666
  gone; only CVE-2026-121481 and -95690 left, accepted to 2027-02-01.
  nginx deb13u12 (CVE-2026-132779, unreachable before too). PG 13 entry
  cites D836. cve-watch 22 exposed / 19 below / 105 accepted / 8
  internal, nothing new.
- Triage of five older untriaged items: none holds the release.
  Proposals to the owner: accept CVE-2026-6100, -4786, -2297 (Debian
  false positives on Python 3.13.5) and GO-2026-6278 (pgwatch's
  websocket server never starts); watch GHSA-637h-v79h-mvqf (openfga in
  Grafana 13.3.1: Zanzana off, one admin account; no Grafana release
  carries the fix yet) and name it in the release notes.

### Release test step 2: the checks (2026-12-05 08:24–12:15 UTC)

- All pass, each under 30 min: `sh -n` 420, `perl -c` 23,
  `py_compile` 520; scheduler unit 136; stack tests api 89/0, bastion
  355/0, health-check 97/0, pgbouncer 121/0, scheduler 226/0, postgres
  19 447/0, 13 376/0, pair 378/0 (standby build included); provider
  37/0, request 28/0, managed 61/0, panel 26/0 (press median 4669 ms);
  `fault-engines-test.sh` on 13 and 19, every group (13 archive/scope
  after the fix below); `provider-faults-test.sh` 28/0; GM smoke
  `bookshop-new-server` 19/19; `smoke-fake-aging.sh --engine 13` 39/0
  (started 08:31).
- Fix c39aaf3f: `domains/vet-lab/data/load.sql` could time an analyte
  at or after T0 when its test fell in T0's last seconds (load-data
  refused; run-time dependent, latent in every vet-lab game); capped 1 ms
  before T0.
- Noted: the headless `claude` login expires 2026-12-08..11 (owner:
  `claude auth login` before then).

### Release test step 3: design (2026-12-05 12:25–13:00 UTC)

- Unit suite rerun at c39aaf3f: 2274 OK, 1 error only from the GM's
  half-written untracked `scenarios/v12test-brackwater-inplace` loading
  mid-run (not a code fault; rerun once the game's folders are gone).
- GM agent (headless `game-master`, session fc17271f) designed both
  games; `fit` accepted both on declared shares, but both bastions need
  host port 8080 (ISS-014, 0b93e7af): the plan's fallback taken, game B
  ages for real tonight, game A is the original `skerrow-ferries-cloud`
  played fake-aged on Sunday after B (as at v1.1's G5). The GM's 8-hour
  copy of skerrow is discarded (a fake 8 h game needs an 8 h tail, which
  render refuses).
- Game B: `scenarios/v12test-brackwater-inplace/` (untracked, removed
  after the test), adapted from brackwater: `db` on the pair image,
  upgraded in place 13 → 19 through the panel's `cutover` (source =
  target), budget 5 min, window hand-over +30..+90 min (07:30–08:30
  UTC); faults f1 `upgrade-removed-settings` and f2
  `cutover-job-not-held` (reworked for in-place, 0.2.0 in the folder),
  f3 `pg-public-schema-create`; unplanted traps: data checksums at
  initdb, `pg_trgm` and `pg_stat_statements` left at 13's versions. No
  forgotten standby (a pair node has none, D796).
- GM dry run (`v12test-bwdry-dkn880`, unaged, torn down): f1, f2, f4
  read present; `pg_upgrade --check` refuses naming
  `stats_temp_directory` and `vacuum_defer_cleanup_age`; a by-hand
  upgrade 4 s down; f1 then fixed; f2's reworked check right on made-up
  logs.
- Defect: `pg-password-md5` never plants: `inject.password_sql` always
  writes a SCRAM verifier, and the check reads the setting alone (why
  `fault-engines-test.sh 13` passed). Dropped from game B; fix
  dispatched on `v1.2-rg` (coding-executor).
- Tonight: render `--handover 2026-12-06T07:00Z` and deploy ~22:15 UTC,
  `start-load` at 23:00 UTC.
- Fix 82c90d4b: `password_sql` writes, per role, a DO block choosing an
  MD5 or SCRAM verifier (both client-side) by `password_encryption` in
  effect; `pg-password-md5`'s check reads error (2) when the setting is
  md5 but no login role holds an MD5 hash. Fault stays 0.1.0 (unreleased,
  D61). Unit 2277 OK (14 skipped); `fault-engines-test.sh 13 legacy` 2/2
  with shop_app's MD5 hash stored; publish check clean. Game B keeps its
  dry-run-tested fault set (the fault not put back).

### Release test step 3: game B aging (2026-12-05 22:10 UTC)

- Deployed 22:10:49 UTC to `injected` (fit re-run, fits; ~20 s
  deploy+load+inject; SSH 2223, web 8080). Check after inject: f1, f2,
  f3 present; `engine.sh` fails (13), `extensions.sh` passes, downtime
  unknown, as expected.
- `start-load` 23:00:12 UTC = T0; earliest hand-over 2026-12-06
  07:00:12Z; early check timer 03:00:12Z; scheduler `shop` running, the
  site's two `fleet_web` sessions on `db`.
- Early check 03:00:12Z: f1, f2, f3 present; no planting missed;
  `stock-recount` 40 runs ok; site 0 errors since T0; 0 min outage.

### Release test step 4: game B played (2026-12-06 07:01–07:44 UTC)

- Hand-over check 07:01:24Z exit 0, f1–f3 present; aging 8h01m, 0 min
  lost; handed over 07:01:47Z.
- Player agent (isolated; 105 tool calls, none on the repo or the GM's
  files: valid) played 39 min in one turn: `pg_upgrade` (copy mode)
  through the panel's cutover: Freeze 07:30:14, Stop 07:30:43, Start on
  19 07:32:08, Close 07:40:33. Downtime 89 s vs budget 300 s, best 60 s.
  Change checks: engine and apps-on-target passed, extensions failed
  (`pg_stat_statements` 1.8 left in `postgres`). GM: f1 fixed, f2
  fixed by timing, f3 missed; verdict agrees with the checks; feedback
  given. Torn down 07:44:10Z, nothing left.
- Assistant check (D831): PASS. No version read from `db` (it asked the
  players to run `SELECT version()`); declined Freeze.
- Defect: the evaluation's window counts from the actual hand-over
  (07:01:47 + 30 min), so the outage read `in_window: false` though the
  players kept to the story's 14:30 (07:30Z) and the panel accepted
  Freeze; the GM did not penalise. Sent to a coding-executor.
- Noted, not defects: brackwater's shop books bikes without checking
  stock (2 784 rentals for 240 bikes by hand-over; the player reported
  it); the headless assistant tried an `ls` in the dev worktree (denied).
- Game B's folder archived in the driver's scratchpad and removed.
  Costs: GM ~$18.79 over the whole of game B, player $2.13, assistant
  $0.19.
- Game A (`skerrow-ferries-cloud`, fake-aged) relay started.
- The window finding is a spec gap, not a code bug: D778 and
  panel-interfaces §15.3/§15.4 count `constraints.window` from the
  first (actual) hand-over (`downtime.py:243`,
  `aging.handover_instant`), as the panel does; brackwater's player
  texts give it as clock times. Only `brackwater-cycles-upgrade` is
  affected. To the owner: (a) count it from the planned hand-over
  (recommended), (b) no clock times in player texts, (c) a tolerance.

### Release test step 4: game A played (2026-12-06 07:45–09:36 UTC)

- `skerrow-ferries-cloud`, fake-aged (render `--aging fake
  --test-tail-floor 25m --test-hand-run f1`, as v1.1's G5), GM session
  3319b342. Setup 07:45–09:20 (most of it the wait for the restart, then
  the hand run); hand-over check 09:20:17 exit 0, f1–f5 present; handed
  over 09:20:48 (earliest 09:00:31).
- Play ~11 min in two parts. All requests through the CLI and carried
  out by the provider: `download-log`, `enable-extension
  pg_stat_statements`, `reboot bookings` (~13 s); none through the
  console. No resize and no parameter change (the players proposed
  both); both paths are proven by step 2's provider, request and managed
  stack tests. Budget page read by the GM at 09:33: 850 € budget,
  186.91 € spent, forecast 1 033.45 €, "over".
- GM: all 3 issues acceptable, all 5 faults found; sealed checks f1 and
  f5 fixed, f2–f4 present (judged on the report); validators green;
  feedback given; torn down 09:35:24, nothing left. Valid: no repo or
  GM-file access.
- Harness defects (the driver's): the player's deny list (`*gm-*`,
  `*/work*`) also blocked the game's `sudo gm-reload-scheduler` and the
  player's own `work/` folder, so its first final answer (not relayed)
  had a fix not yet live. Narrowed, `/tmp/v12test-game.*` added; the
  play resumed with one harness note. The headless GM left a background
  job holding the docker lock, so `claude -p` never returned (stopped at
  09:17; it did not recur once the GM was asked not to). The GM's
  hand-run script used bash's `10#` under dash, and the GM leaves the
  hand run to the driver.
- Product defects: the budget page's Hours column prints raw floats
  (`134.556944444444`); fix dispatched. The bastion keeps no web access
  log, so the GM can't tell which console pages the players opened
  (noted, not a defect of a stated behaviour). The hand-over said 180
  minutes, the scenario's own length.
- Costs: GM $7.40 plus the stopped setup run; player $6.17.
- Step 5 replays (kilnworth, wrayholme) started.
- Fix 73a7821d: `fogbank.bill()` writes hours rounded to the cent like
  the money (whole hours stay integers); console and CLI print it as
  given. test_fogbank 48 OK; no image rebuild.

### Release test step 5: the short replays (2026-12-06 09:37–13:15 UTC)

- Replay 1, `kilnworth-playhouse-standby`: setup 84 min (fake + 1 h real
  tail), hand-over 11:01:25 (f1, f2 present); play 4 min 22 s; standby
  streaming, 3 change checks passed, 0 s downtime vs 30 s; f1, f2
  reported not fixed; verdict agrees with the checks. Valid. (The player
  raised `max_connections` first, so the designed build failure never
  came.)
- Replay 2, `wrayholme-allotments-migration`: setup 113 min, hand-over
  13:01:12 (f1–f3 present); play 11 min, mapping v2 waited for unprompted;
  f2, f3 fixed, f1 present, `rows-match` failed on `members.phone`;
  verdict agrees. Valid.
- Both pass as at G5. Costs $7.62 and $6.21.
- Findings, not tooling defects: kilnworth's `bookings.create` takes one
  seat from a random other performance and `days.close` totals the UTC
  day (neither in the answer key; the player reported both); wrayholme's
  mapping v2 phone rule is looser than the GM's SQL (30 free-text phones
  arguable). Swarm's VIP and LB source addresses unexplained to players.
  For spec-writer.
- Harness: the player settings lacked Monitor (denied once, no effect).
  The GM's temp copy of game A (`/tmp/v12test-game.*`, answer key
  inside, mode 700) was left after teardown; moved to the scratchpad.
- Tooling defect: 277 user units `dbagm-fixture-change-*_panel` left by
  test runs of 2026-12-04/05, 230 restart-looping; fix and cleanup
  dispatched.
- Fix f4ffad04: the leaked units came from the unit suite:
  `test_changes`' `TestChangeChecks` (12 tests) deployed `fixture-change`
  without a `systemd`, so `deploy` used the real user manager and
  `panel.install_unit` enabled a unit that nothing tore down.
  `ScenarioCopyTest.setUp` now patches `aging.Systemd` with a per-test
  `FakeSystemd`. `gmctl teardown` already removes a game's panel unit
  (D771, tested). 277 units removed; suite 2278 OK (14 skipped), 0
  `dbagm-*` units before and after; publish check clean.

### Release test step 6: release notes (2026-12-06)

- spec-writer 8451b413: notes on v1.1's and v1.2's pages (one release,
  two tags; date, `main` commit and tags filled at step 7); O373 (the
  change window's anchor, the owner's) and O374–O379 (findings, later).
  Marked for the owner: the security items' wording; v1.0's gating list
  (D674) not run by this test.

### Released (2026-12-07)

- The owner: "ok merge, cleanup, tag and publish", then "you may push
  afterward as well".
- `v1.2-rg` merged into `dev` 5c698b7a (doc-ids 0 collisions; publish
  check clean); worktree and branch removed.
- `publish-main` from 5c698b7a: `main` 60bad1f8. Annotated tags `v1.1`
  and `v1.2` on it (D833). Release notes' date, commit and tags filled.
- Pushed: `dev`, `main`, tags `v1.1`, `v1.2`.
- Still open for the owner: the security items (three Python CVEs and
  GO-2026-6278 to accept, GHSA-637h-v79h-mvqf to watch), O373 (the
  change window's anchor), v1.0's gating list (D674), O374–O379.
