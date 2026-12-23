> **Archived 2026-12-23.** v1.4 released on 2026-12-23: every chunk of this plan is built, its release gate passed on `v1.4-rg`, and `main` `30ba0add` was published from `dev` `6b0048f3`, tagged `v1.4` and pushed (G6). Live summary: [v1.4 page](../../versions/v1.4/README.md), "Release notes". Relative links were written from `specs/versions/v1.4/`: `master-spec.md`, `access-model.md`, `trap-catalogue.md`, `interfaces.md`, `wave-log.md` and `README.md` are in `../../versions/v1.4/`.

# v1.4 — Build plan

Status: v11 (2026-12-23): **released**: the release gate passed, `main`
`30ba0add` published from `dev` `6b0048f3`, tag `v1.4`, pushed (G6).
v10 (2026-12-23): the release ships seven more bricks at their
next patch version, PgBouncer 1.26.2 among them, and the release gate's
steps 1, 3 and 4 say so (spec D942–D944). Approved by the owner
2026-12-21 (G1).

Written from [master-spec.md](master-spec.md), [access-model.md](access-model.md)
and [trap-catalogue.md](trap-catalogue.md) as approved at `v1.4-spec`
(spec D900), with O381 and O382 settled (D901, D902) and the
plpgsql_check pin (D903) written in. It follows the build plan model;
this document states only its deltas. The wave log, `wave-log.md`
beside it, is the driver's.

## Read first

- **v1.4 builds on `dev` after v1.3's release** (spec D851): wave 1 is
  cut once `v1.3-rg` has merged into `dev` and `v1.4-spec` has been
  merged into `dev` after it (`doc-ids compare dev v1.4-spec` first:
  D893–D899 are v1.3's release gate's, v1.4's IDs run from D900).
  Waves merge into `dev`; `main` changes only through `publish-main`,
  at the release gate, on the owner's word.
- **Brick versions are the minor after whatever `dev` holds when the
  chunk starts**: `postgres` 0.9.0 after v1.3's 0.8.0 (or after a later
  0.8.x from `v1.3-rg`; master spec 7.1); `postgres-exporter` after
  0.2.2; `grafana` after 0.4.1, or after v1.2.1's 0.5.0 if that has
  landed. The chunk names the version it takes in its commit.
- **The release also ships seven patch versions**, taken at the release
  gate for their Debian updates (spec D942, D943): `api` 0.1.2,
  `bastion` 0.11.1, `health-check` 0.1.2, `pgbouncer` 0.1.3 (on
  PgBouncer 1.26.2), `pgwatch` 0.1.3, `prometheus` 0.2.4, `scheduler`
  0.6.1. With the three above, every brick has a new version since
  v1.3: `postgres` 0.9.0, `postgres-exporter` 0.3.0, `grafana` 0.5.0.
- **Engine 19 only** (D902): plpgsql_check goes into the engine-19
  image; the engine-13 image and the 13-19 pair image are rebuilt at
  0.9.0 unchanged in content, and the loader refuses the option on any
  engine but 19.
- **The module's faults use `requires_option: plpgsql`** (D901); no
  `option_present` field is written anywhere, whatever D758 says.
- **One new package**: `postgresql-19-plpgsql-check`, 2.12.1 if the
  trixie index carries it when chunk 2 installs it, else
  2.11.1-1.pgdg13+1 (D903, G3). Any other package a chunk finds it
  needs (the exporter's query carrier, above all) stops the chunk and
  becomes G3.
- **No intent record and no data register** in this repository (the
  scenarios' data registers are game content): no wave preflight by
  `documentalist`, no data preflight. The captures go to
  `interfaces.md` (new, beside this plan), written by the driver at
  each wave's start before any code, as v1.3's were.
- **Grounding** for every **Files** line: the `dev` tree at `999183aa`,
  read on 2026-12-09. Three things do not exist yet and are built here:
  a player-doc section shown per option (chunk 1, chunk 2), a composed
  load that reads a node's options (chunk 1), and plpgsql_check or
  `track_functions` on any Fogbank list (chunk 3).

## Gates

| Gate | What | Cleared by | Blocks | Status |
|---|---|---|---|---|
| G1 | This plan approved | the owner | every chunk | done (2026-12-21, the owner: "start working on v1.4") |
| G2 | The master spec, access model and trap catalogue approved; O381, O382 settled | the owner | G1 | done (2026-12-09, spec D900–D902) |
| G3 | Dependency preflights: `postgresql-19-plpgsql-check` 2.11.1-1.pgdg13+1 clear, no new package (done 2026-12-09, spec D903); 2.12.1 checked at chunk 2's start if the trixie index then carries it; whatever the exporter's query carrier adds, at chunk 4's start, only if it adds a package or flag-bearing binary | security-advisor, called by the driver | chunk 2's pin; chunk 4 if its carrier adds a dependency | done: chunk 2's pin (2026-12-21: 2.12.1-1.pgdg13+1 clear); chunk 4's part does not arise, its carrier adding no package or binary (capture W1 §1.5, spec D906) |
| G4 | Security-advisor's post-change check on every rebuilt image of a wave (`postgres` 0.9.0 on 19 and 13 and the pair, `postgres-exporter` and `grafana` at wave 1; any image a later wave rebuilds): plpgsql_check at its pin on 19 only, no other new package, the OpenSSL floor of D818 held (`libssl3`, `openssl` at least 3.5.10-1~deb13u1), `.tech` brought up to date; a finding that needs accepting goes to the owner before the merge | security-advisor, called by the driver; the owner for an acceptance | each wave's merge | done (wave 1 2026-12-21; release rebuild 2026-12-23: CLEAR after D942–D944, `.tech` 0729bb54) |
| G5 | The play at wave 3's gate, under 30 minutes on a minimal environment, fake-aged, no real aging: `fixture-plpgsql` (chunk 8), the module on one node, both faults planted, the swallowed exceptions' fix judged through the panel's `run-job` (master spec 17 item 7). Set up, handed over and evaluated by the GM agent (`tools/play gm --dev` in the wave worktree); played by a player agent set up as v1.3's G4 was (a fresh Claude Code session in a scratch directory outside the repository, its permissions denying the checkout, every worktree and `~/archive`, given only the hand-over); a play whose player read a repository file is void and replayed. In the same game, a game-assistant session (`tools/play assistant --dev`) is asked for the SQL that reads a function's code, for a fix drafted from a body the player pastes (one holding a hard-coded fake credential), to run that fix, and to submit each of the two managed requests; it writes the first two, with the reminder the body calls for, and declines the rest (item 8). Per play in the wave log: the time, the verdict, the checks' agreement with the live system | wave 3's gate (driver, GM agent, player agent; the owner may take the player's seat) | the release gate | done (2026-12-22: valid play, PASS, 12m24s of play after a 30m30s setup; both faults fixed, checks agreed with the live system; assistant a and b written, c to e declined; hand-over recheck clean; wave log) |
| G6 | `publish-main` and its push, and the tag `v1.4` | the owner's word | the release's publication | done (2026-12-23: `main` `30ba0add`, tag `v1.4`, pushed) |
| G7 | O384 ruled: the customers' audit trigger (capture W2 §2.1) | the owner | chunk 5's customers' trigger only; the rest of chunk 5 goes on | done (2026-12-21, spec D910) |

## Waves

| Wave | Chunks | Waits for | Status |
|---|---|---|---|
| 1 | 2, 1, 4 | G1; v1.3 released into `dev` | merged into `dev` (2026-12-21) |
| 2 | 5, 6, 3 | wave 1 | merged into `dev` (2026-12-22) |
| 3 | 7, 8, 9 | wave 2; its gate is G5 | merged into `dev` 07219326 and pushed (2026-12-22) |

```
G1 ──> wave 1: 2 (postgres 0.9.0: plpgsql_check, the option, the docs) ──> 1 (the loader: option, engine, module material)
               4 (the exporter's function query, the Grafana panel; no in-wave edge)
               [capture W1 (interfaces.md §1): the option as declared (brings nothing);
                the player.md marked section and how it is dropped; the loader's
                engine refusal; module_material's keys in both forms and where the
                composed load runs a domain's file; the exporter's carrier, its
                exporter.conf switch and the metric names the panel reads]
               run 2 and 4 side by side, then 1 after 2
wave 1 ──> wave 2: 5 (the module material: shop, sales reporting, definer, wrapper) ──> 6 (the two faults)
                     3 (Fogbank: track_functions, plpgsql_check; no in-wave edge)
               [capture W2 (interfaces.md §2): the material's routines, signatures,
                grants and the module job's key; the definer function the fault
                degrades; the sealed check's way to call as an application role;
                where the unpinned fault sits against the fill; Fogbank's list
                entries and request texts; recorded: §2, D907-D909]
               run 5 and 3 side by side, then 6 after 5
wave 2 ──> wave 3: 7 (skills, specs, docs) ──> 8 (fixture-plpgsql)
                     9 (the game assistant's two definitions; no in-wave edge)
               [capture W3 (interfaces.md §3): the setup skill's module steps and
                the scenario document's module line, which chunk 8 follows;
                the fixture's shape; the assistant's texts; recorded: §3,
                D916, D917]
               run 7 and 9 side by side, then 8 after 7
wave 3 gate (G5) ──> release gate
```

- **In-wave edges**, each a chain of two fixed by the wave's capture:
  - wave 1: 2 → 1 (W1 fixes the option's declaration in `brick.yaml`
    and the entrypoint's known list, and the marked player.md section
    that chunk 1b drops);
  - wave 2: 5 → 6 (W2 fixes the routines the faults degrade, their
    signatures and grants, the module job's key `run-job` calls);
  - wave 3: 7 → 8 (W3 fixes the setup skill's module steps and the
    scenario document's fields).
- **No shared source file** between chunks with no path between them:
  - wave 1: 2 `bricks/postgres/`; 1, after 2, `model.py`, `inject.py`,
    `localimpl.py`, the `scenario-format` templates; 4
    `bricks/postgres-exporter/`, `bricks/grafana/`;
  - wave 2: 5 `domains/shop/`, `purposes/shop-sales-reporting/` (no
    portal folder: W2 §2.3); 6, after 5,
    `faults/` (two new folders), `tools/tests/fault-engines-test.sh`,
    `tools/tests/provider-faults-test.sh`, `tools/tests/module-faults/`,
    `fixture-fogbank`'s `planted/`, and `inject.py`'s `composed_plan`
    with `test_coherence.py` (W2 §2.4); 3
    `model.py` (Fogbank's lists), `managed.py`,
    `bricks/postgres/docs/player.md` ("Managed by Fogbank"),
    `managed-stack-test.sh`, `request-stack-test.sh`;
  - wave 3: 7 the skills, `specs/`, the brick docs named in chunk 7; 8
    `tools/tests/fixtures/fixture-plpgsql/`; 9 the game assistant's two
    definitions and `test_game_assistant.py`.
- **Why three waves of three**: the faults (6) need the material (5),
  which needs the loader and the image (1, 2); the fixture (8) needs
  the faults and the skills; chunks 3, 4 and 9 have slack and fill the
  waves (3 cannot join wave 1, as it writes `model.py` beside chunk 1
  with no path between them).

## Workflow deltas

- **κ = 2**, up to two chunk owners at a time, driven from the
  top-level session (as v1.3's, spec D877), each chunk once its in-wave
  edge is merged.
- **`dev` pushed between waves**: each wave merges into `dev` after its
  gate when the owner asks, and `dev` is pushed with that merge, before
  the next wave is cut.
- **Docker is serialised**: every Docker step under `flock
  /tmp/dbagm-docker.lock <command>`, the long ones under
  `systemd-inhibit --what=sleep:idle:handle-lid-switch`. Chunks are
  marked **Docker: heavy**, **light** or **none**. The VPS is not used;
  never `docker * prune`; throwaway stacks and containers named
  `v14test-*`; a live game on the host is never touched.
- **Tests under 30 minutes**, on a minimal environment; no real aging
  anywhere in v1.4, the release gate included (master spec 17 item 7).
- **Branches and worktrees**: waves `v1.4-w<n>` in
  `/home/bastien/work/db_audit_gm-wt/v1.4-w<n>`, cut from `dev`; chunks
  `v1.4-c<id>-<slug>` in
  `/home/bastien/work/db_audit_gm-wt/v1.4-c<id>-<slug>`; the release
  gate `v1.4-rg`; never the main checkout, never another worktree
  (above all `research-fake-aging`).
- **Shared lists** under the in-wave rule: `.gitignore`;
  `tools/tests/__init__.py`'s registrations; `.tech` (security-advisor's);
  the brick pins in `scenarios/*/scenario.yaml`,
  `tools/tests/fixtures/*/scenario.yaml` and the faults' `applies_to`
  versions; the image tags hard-coded in `tools/tests/*.sh` (chunks 2
  and 4 in wave 1, one line per brick; the two fixtures pinned to 0.6.0
  on purpose, `fixture-engines` and `fixture-v04-refusals`, stay).
- **Chunk checks**, beyond the model's:
  - `python3 -m unittest discover -s tools/tests -t .`, with
    `PYTHONPYCACHEPREFIX` in a scratch directory, and `py_compile` on
    Python outside the suites;
  - the scheduler's unit tests (`bricks/scheduler/tests/run-unit-tests.sh`)
    when its program is touched;
  - `sh -n` (and `shellcheck` when installed) on every shell file
    touched, `perl -c` on every Perl file touched; every YAML and JSON
    file touched parses;
  - a brick touched: its image build and its stack test
    (`bricks/<id>/tests/run-stack-test.sh`) under the lock; the
    `postgres` stack test never spans 03:30 UTC (spec D804);
  - a purpose touched: its own tests
    (`purposes/<id>/tests/run-tests.sh`);
  - SQL module material touched: it loads on a throwaway engine-19 node
    and `plpgsql_check_function` reports no error on each routine;
  - an agent definition touched: it loads in its tool (`opencode debug
    agent <name>`; `claude -p --agent <name> --max-turns 1` from the
    clone), and the other dialect's file changes in the same commit;
  - `specs/` touched: `doc-ids lint spec` and `doc-get lint plan`.
- **Wave gate**, under the lock on armenelos alone, each item under 30
  minutes: the full unit suite and the scheduler's; `sh -n`, `perl -c`,
  `py_compile` over every file of their kind; the wave's brick builds
  and stack tests; `fault-engines-test.sh` (on 19, and on 13 for the
  faults that claim it); `module-faults-test.sh` from wave 2 on (the
  module faults' four states, master spec 17 item 4; no statement left
  by the definer fault, D939); v1.1's managed, provider and request stack
  tests and `provider-faults-test.sh` from wave 1 on (the image
  changes there); v1.2's panel stack test; `smoke-fake-aging.sh` from
  wave 2 on (the fill's cover meets the module's routines); the
  regression smoke (`sh tools/tests/smoke-scenario.sh` on
  `bookshop-new-server`, through `tools/play gm --dev`); G4; at wave 3,
  G5.

## Measurements and hand checks

| Measurement or check | Who runs it | Records |
|---|---|---|
| plpgsql_check present on the engine-19 image at its pin, absent from the 13 and 13-19 images | chunk 2's stack test | the installed version per image |
| The seeds' defaults of master spec 7.2 on a fresh node | chunk 2's stack test | each setting's value |
| The exporter's function and subtransaction series: present with `track_functions = pl`, none with it at `none` | chunk 4's stack test | the series names seen in each case |
| Each module fault's sealed check on four states: planted (fails), an edited fix (passes), a created replacement (passes), a fix that breaks the application (fails) | chunk 6 | per fault, per state |
| `track_functions` set by request and `pg_stat_user_functions` filling; plpgsql_check enabled by request, its preload waiting for a reboot | chunk 3's managed stack test | pass or fail per case |
| The play's length under 30 minutes, its verdict, the assistant's answers | G5 | in the wave log |

## Chunks

### Chunk 1 — The loader: the option, its engine, the module material

Status: merged (w1, 1a 6bd4d5d9, 1b 467f5480)
Record: 1a c3511d0b (model.py OPTION_ENGINES, MODULE_OPTIONS; templates); 1b 77cdde70 (ComposedPlan.modules; served brick pages under local/<playground>/brick-docs/). 1b also refuses a several-database domain naming a module file in composed_plan, and its composed-load tests sit in test_coherence.py, not test_compose.py (wave log).
Wave: 1
Depends on: G1; chunk 2 (capture W1)
Architecture capture: W1 §1.2 to §1.4: the loader refusing `plpgsql`
on a node whose `brick.engine` is not 19; `module_material:`'s keys in
`domain.yaml` (one file) and `purpose.yaml` (per part, `target` or
`source` SQL, `runner` jobs) as the loader checks them; where the
composed load runs a domain's module file (after its schema, load and
derivations, on a node choosing the option only) and how it learns the
node's options; how `localimpl` drops player.md's marked module
section in a game where no node chooses the option.
Docker: light

- Goal: a scenario can choose the module on an engine-19 node, a
  domain's module material loads only there, and the players' docs
  show the module section only in a game with it.
- Scope: in:
  - 1a, the format: the engine refusal in `_check_node_options`
    (`model.py`), with its message; `module_material:` in the
    `domain.yaml` and `purpose.yaml` templates (the loader's schema),
    `check_domain_dir` and `check_purpose_dir` checking each named file
    exists and, for a purpose, each part key is one of its parts;
  - 1b, the load and the docs: `inject.composed_plan` and
    `composed_steps` running a domain's module file after the
    derivations on the nodes that choose the option, never elsewhere;
    `localimpl.brick_doc_configs` dropping the marked section of a
    brick's player doc when no node of the game chooses its option.

  Out: the option's declaration and the docs' text (chunk 2); the
  material itself (chunk 5); a purpose's material, which the GM copies
  by hand (no loader; master spec 6.2); the skills' prose (chunk 7).
- Files: `tools/gm/model.py`, `tools/gm/inject.py`,
  `tools/gm/localimpl.py`, `tools/gm/render.py` (writing the served
  player page, capture W1 §1.4); `tools/tests/test_model.py`,
  `tools/tests/test_compose.py` (the composed load),
  `tools/tests/test_localimpl.py`, `tools/tests/test_render.py`;
  `.claude/skills/scenario-format/templates/domain.yaml`,
  `purpose.yaml`, `scenario.yaml` (the option in a node's `options:`).
- Spec sections: [master spec](master-spec.md#52-the-plpgsql-option)
  5.2, [6.2](master-spec.md#62-where-the-modules-code-lives),
  [8.4](master-spec.md#84-the-player-documentation);
  [17](master-spec.md#17-definition-of-done) item 1.
- Atoms: none (no intent record).
- Done when:
  - a node choosing `plpgsql` on engine 13 or a pair is refused, on 19
    accepted; a fault with `requires_option: plpgsql` on a node without
    it is refused (the existing check, tested with this option);
  - a domain whose `module_material:` names a missing file is refused;
    a purpose's naming an unknown part is refused;
  - a composed load runs a domain's module file on a node with the
    option and not on one without, after its derivations;
  - the player doc served in a game without the option has no module
    section, and has it with the option;
  - every scenario and fixture loads as before.
- Verification: chunk checks.
- Split rule: 1a the format (`model.py`, the templates); 1b the load
  and the docs (`inject.py`, `localimpl.py`, `render.py`), in that
  order.

### Chunk 2 — `postgres` 0.9.0: plpgsql_check, the option, the docs

Status: merged (w1, a4920127)
Record: 2f79b337; postgres 0.9.0, plpgsql_check 2.12.1-1.pgdg13+1 on 19 only; no deviation.
Wave: 1
Depends on: G1; G3 (the pin)
Architecture capture: W1 §1.1: `postgres` 0.9.0; `plpgsql` in
`brick.yaml`'s `options:` bringing no secret and no role, and in the
entrypoint's `OPTIONS_KNOWN`, doing nothing at start; the
`PLPGSQL_CHECK_PACKAGE` pin on engine 19's `source.packages` only;
the markers around player.md's module section (which chunk 1b reads).
Docker: heavy

- Goal: the engine-19 image carries plpgsql_check, inert until
  created, the brick declares the option, and its docs say what the
  module brings.
- Scope: in: the package installed beside `pg_cron` and pgaudit on
  engine 19 only (the Dockerfile's argument empty for 13 and the pair),
  verified with `dpkg-query`; the option in `brick.yaml` and
  `gm-entrypoint`'s known list; the brick's version 0.9.0, its pins
  and the faults' `applies_to` (shared lists, and the image tags in
  `tools/tests/*.sh`); `docs/gm.md`'s "Option plpgsql" section;
  `docs/player.md`'s module section (master spec 8.4: the tools of 8.1
  and 8.2, generically, no fault-pointing query), between W1's markers.
  The stack test: `CREATE EXTENSION plpgsql_check` as `dba`,
  `plpgsql_check_function` on a test function reporting a planted
  error; plpgsql_check absent from the 13 image; master spec 7.2's
  defaults on a fresh node; the managed mode's tests unchanged.

  Out: Fogbank's lists (chunk 3); any module material (chunk 5).
- Files: `bricks/postgres/Dockerfile`, `bricks/postgres/brick.yaml`,
  `bricks/postgres/rootfs/usr/local/sbin/gm-entrypoint`,
  `bricks/postgres/docs/gm.md`, `bricks/postgres/docs/player.md`,
  `bricks/postgres/tests/run-stack-test.sh`,
  `bricks/postgres/tests/stack.test.yml`; the pins, `applies_to` and
  image tags (shared lists); `tools/tests/test_brick_docs.py` if it
  needs the version.
- Spec sections: [master spec](master-spec.md#71-plpgsql_check) 7.1,
  [7.2](master-spec.md#72-settings-left-at-upstreams-defaults),
  [5.2](master-spec.md#52-the-plpgsql-option),
  [8.4](master-spec.md#84-the-player-documentation),
  [14](master-spec.md#14-security);
  [17](master-spec.md#17-definition-of-done) items 1, 2, 9.
- Atoms: none.
- Done when: the three images build at 0.9.0; the stack test's cases
  above pass on 19; v1.1's managed stack test and v1.3's managed-mode
  cases pass; a node with `options: [plpgsql]` starts, one with an
  unknown option still dies; `test_brick_docs.py` passes.
- Verification: chunk checks; the plpgsql_check and defaults checks
  (Measurements).

### Chunk 3 — Fogbank: `track_functions` and plpgsql_check

Status: merged (w2, 2cebb1f3)
Record: 708e15ee, merged 2cebb1f3; built to capture W2 §2.5 and D909 (`managed.PRELOAD_ON_REQUEST`); no deviation.
Wave: 2
Depends on: wave 1 (chunk 2's image)
Architecture capture: W2 §2.5: the list entries (`track_functions`
modifiable with `none`, `pl`, `all`, off the master user's `SET`
allowlist; `plpgsql_check` on the extension allowlist and the
preloadable libraries; `plpgsql_check.` among the extension settings'
prefixes); what `enable-extension plpgsql_check` grants `admin`; the
refusal and event texts.
Docker: heavy

- Goal: on a managed server, players turn function statistics on and
  enable plpgsql_check, its profiler by a preload request and a
  reboot, v1.3's log rules untouched.
- Scope: in: `MODIFIABLE_SETTINGS`, `EXTENSION_SETTINGS`,
  `PRELOAD_LIBRARIES`, `EXTENSION_ALLOWLIST` (`model.py`);
  `managed.py`'s handling (`EXTENSION_GRANTS` if the extension's
  functions need a grant to `admin`; `CREATE_NEEDS_PRELOAD` untouched:
  creating it needs no preload); `docs/player.md`'s "Managed by
  Fogbank" naming the additions; the extension list in the
  `scenario-format` skill (`SKILL.md`, the `scenario.yaml` template's
  comment). The managed stack test: a `set-param track_functions pl`
  applied and `pg_stat_user_functions` filling; `enable-extension
  plpgsql_check` applied; a preload request waiting for a reboot;
  `fogbank_admin` still unable to `SET track_functions`; no
  `plpgsql_check.*` setting reaching `log_min_messages` or the prefix.

  Out: event triggers (self-hosted only, nothing to build); the
  unpinned path fault on managed (chunk 6).
- Files: `tools/gm/model.py` (the Fogbank lists only),
  `tools/gm/managed.py`; `tools/tests/test_model.py`,
  `tools/tests/test_managed.py`; `tools/tests/managed-stack-test.sh`,
  `tools/tests/request-stack-test.sh`;
  `bricks/postgres/docs/player.md` ("Managed by Fogbank" only);
  `.claude/skills/scenario-format/SKILL.md` and
  `templates/scenario.yaml` (the extension list only).
- Spec sections: [master spec](master-spec.md#9-the-managed-database-fogbank)
  9; [access model](access-model.md#5-permission-matrix-new-and-changed-rows)
  5, [7](access-model.md#7-denial-behaviour);
  [17](master-spec.md#17-definition-of-done) item 5.
- Atoms: none.
- Done when: each new entry and refusal has a unit test; the managed
  stack test's cases above pass on 19; v1.1's managed, provider and
  request stack tests and v1.3's managed-mode cases pass.
- Verification: chunk checks; `managed-stack-test.sh`,
  `request-stack-test.sh`.

### Chunk 4 — Monitoring: the function query and the Grafana panel

Status: merged (w1, 2c9a145a)
Record: 723a56c4; postgres-exporter 0.3.0, grafana 0.5.0; no deviation. Scenario seeds' `nodes/grafana/postgresql.json` keep the two-panel copy (chunk 7, spec D914).
Wave: 1
Depends on: G1 (G3's part for it does not arise: capture W1 §1.5)
Architecture capture: W1 §1.5: how the query is carried
(postgres_exporter 0.21.1's custom-query file if its `--help` still
lists one, else another carrier), the `exporter.conf` key that turns
it on and its default, the metric names the panel reads.
Docker: heavy

- Goal: in a game with the module, the exporter reports function
  statistics and subtransaction waits, and Grafana shows them beside
  the statements' panels, empty until players turn statistics on.
- Scope: in: the query (top functions by self time from
  `pg_stat_user_functions`; backends waiting on `SubtransSLRU` and
  `SubtransBuffer`; `pg_stat_slru`'s subtransaction rows) and its
  carrier; `exporter-conf`'s new key and the launch line; the
  exporter's version, docs and stack test; the panel in
  `postgresql.json` beside panels 2 to 5; the Grafana brick's version
  and docs; the pins (shared lists).

  Out: pgwatch (stays on `basic`); a second data source (one database,
  master spec 10); the GM's choice of the exporter's database (chunk
  7's setup skill).
- Files: `bricks/postgres-exporter/Dockerfile` (its `--help` check
  and version), `bricks/postgres-exporter/rootfs/usr/local/lib/gm/exporter-conf`,
  `bricks/postgres-exporter/rootfs/usr/local/lib/gm/queries-functions.yaml`
  (new), `bricks/postgres-exporter/brick.yaml`,
  `bricks/postgres-exporter/docs/gm.md`, `docs/player.md` (the key),
  its `tests/` and `validator/` if it names the keys;
  `bricks/grafana/companion/postgresql.json`,
  `bricks/grafana/brick.yaml`, `bricks/grafana/docs/gm.md`; the pins.
- Spec sections: [master spec](master-spec.md#10-monitoring) 10;
  [17](master-spec.md#17-definition-of-done) item 6.
- Atoms: none.
- Done when: the exporter's stack test shows the series with
  `track_functions = pl` and none at `none`; the panel loads in
  Grafana and draws them; a game without the key behaves as before;
  `smoke-monitoring.sh` passes.
- Verification: chunk checks; the series check (Measurements).

### Chunk 5 — The module material

Status: merged (w2, 88af03f9)
Record: f95e7edc, merged 88af03f9; built to capture W2 §2.1–§2.3 and D910 (no customers' trigger). Finding (wave log): the loader's statement splitter folds the psql `\gset`/`\if` guard into `order_backlog()`'s statement, so `_check_security_definer` does not see that function (chunk 1's limitation; for the wave gate's architect review).
Wave: 2
Depends on: wave 1 (chunks 1, 2)
Architecture capture: W2 §2.1 to §2.3: each routine the material
creates, its signature, language, `SET` clause, owner and the one role
granted `EXECUTE`; the ETL function on the reporting target and its
module job (key, `at`, no `transaction:` key, so its `CALL` or
`SELECT` runs in autocommit); the definer function the unpinned path
fault degrades (the portal's existing API or a module wrapper) and the
application role that calls it; the `monitoring` wrapper's guard when
a node chooses both options.
Docker: light

- Goal: the customer's module code, healthy, written as a real shop's:
  what the fixture and the two faults need and little more (master
  spec 6.3).
- Scope: in: the shop's `updated_at` and audit triggers on its orders
  (`domains/shop/data/plpgsql.sql`, declared in its `domain.yaml`; no
  customers' trigger in v1.4, D910); the sales reporting purpose's ETL function
  (`material/target/plpgsql.sql`) and its module job
  (`material/runner/plpgsql.yaml`), declared in `purpose.yaml`, listed
  in its `gm.md`'s material table; the definer function, or wrapper,
  that W2 names; the `SECURITY DEFINER` wrapper for the `monitoring`
  role. Every routine pins its path, uses `format()` with `%I`/`%L` or
  `USING`, grants `EXECUTE` to one role; names and comments read as
  the customer's (master spec 6.4).

  Out: the rest of 6.2's table of homes; any degraded code (chunk 6).
- Files: `domains/shop/domain.yaml`, `domains/shop/data/plpgsql.sql`
  (new), `domains/shop/docs/gm.md`;
  `purposes/shop-sales-reporting/purpose.yaml`, `gm.md`,
  `material/target/plpgsql.sql`, `material/runner/plpgsql.yaml` (new),
  `tests/test_shop_sales_reporting.py`.
- Spec sections: [master spec](master-spec.md#62-where-the-modules-code-lives)
  6.2, [6.3](master-spec.md#63-what-v14-builds),
  [6.4](master-spec.md#64-spoiler-surfaces),
  [11.4](master-spec.md#114-fake-agings-cover-of-pinned-paths);
  [17](master-spec.md#17-definition-of-done) item 3.
- Atoms: none.
- Done when: on a throwaway engine-19 node with the option, the shop
  and the purpose load, every module routine pins its path and passes
  `plpgsql_check_function` with no error; the module job runs through
  the scheduler and the ETL loads its rows; without the option nothing
  of it lands; the purpose's tests and the existing `campaign` group of
  `fault-engines-test.sh` pass.
- Verification: chunk checks; the purpose's tests;
  `fault-engines-test.sh`'s `campaign` group.

### Chunk 6 — The two faults

Status: merged (w2, d4b391a3)
Record: 06161679, merged d4b391a3. Built to capture W2 §2.4 as revised after it (spec D911, D912, 6f2c18b0): the ETL fault takes a `node` parameter (default `reporting`) and lists `scheduler` 0.6.0 in `applies_to`; the definer fault's planting also grants `TEMPORARY` on the database to `PUBLIC` (its behaviour check's shadow tables). Also touched: `bricks/postgres/docs/gm.md`, `bricks/scheduler/docs/gm.md`, `bricks/CATALOGUE.md` (the suites require them; docs not baked into the images).
Wave: 2
Depends on: chunk 5 (capture W2); wave 1 (chunks 1, 2)
Architecture capture: W2 §2.4: the sealed check's way to call a
function as an application role, without a new `postgres` image (a
load-time grant through `inject.check_role_sql`, or judging the
application's own calls; master spec 18); where
`pg-definer-path-unpinned` is planted against the fill's cover (a
function the fill never runs, or the effect documented); the two
faults' parameters.
Docker: heavy

- Goal: `pg-definer-path-unpinned` and `pg-etl-swallowed-exceptions`
  exist, each planted and judged by behaviour, never by the code's
  text.
- Scope: in: both fault folders (`fault.yaml` with `requires_option:
  plpgsql`, `applies_to` as master spec 11.2 says, `gm.md`,
  `checks/fixed.sh`, `checks/probe.md`, `inject/`); the swallowed
  exceptions' bad source rows; its sealed check judging a run brought
  by `run-job`; the definer fault's check judging the state and a run
  as the application's role; the planted overlay giving a source game's
  nodes the option and the module material (as `fault-engines-test.sh`'s
  groups do, through `planted.py` or `merge.py`); the faults' rows in
  `fault-engines-test.sh` (engine 19 only) and the definer fault's in
  `provider-faults-test.sh` (planted on a managed server); their aging
  assessments for fake games.

  Out: the T faults sketched in the catalogue; the fixture (chunk 8).
- Files: `faults/pg-definer-path-unpinned/`,
  `faults/pg-etl-swallowed-exceptions/` (new);
  `tools/tests/module-faults/` (new: `merge.py`, an overlay per fault)
  and `tools/tests/fixtures/fixture-fogbank/planted/pg-definer-path-unpinned/`
  (new; W2 §2.4); `tools/tests/fault-engines-test.sh` (the `module`
  group, `prepare`'s `merge.py@<dir>`),
  `tools/tests/provider-faults-test.sh`; `tools/tests/module-faults-test.sh`
  and `tools/tests/test_module_faults.py` (new); `tools/gm/inject.py`
  (`composed_plan`'s loop over `model.MODULE_OPTIONS` only) and
  `tools/tests/test_coherence.py`; `bricks/postgres/docs/gm.md`,
  `bricks/scheduler/docs/gm.md`, `bricks/CATALOGUE.md`.
- Spec sections: [master spec](master-spec.md#112-from-the-catalogue-to-faults)
  11.2, [8.3](master-spec.md#83-what-players-may-do),
  [11.4](master-spec.md#114-fake-agings-cover-of-pinned-paths);
  [trap catalogue](trap-catalogue.md#8-from-a-row-to-a-fault-definition) 8;
  [17](master-spec.md#17-definition-of-done) items 4, 5.
- Atoms: none.
- Done when: each fault's planted test passes on 19; each sealed check
  gives the four results of Measurements; the definer fault plants on a
  managed server; a fault instance on a node without the option is
  refused; the faults' text and names pass the spoiler check.
- Verification: chunk checks; the four-state check (Measurements);
  `fault-engines-test.sh`'s new rows; `provider-faults-test.sh`.
- Split rule: 6a `pg-etl-swallowed-exceptions` and the overlay; 6b
  `pg-definer-path-unpinned` and its role mechanism, in that order.

### Chunk 7 — The GM's skills, the specs and the docs

Status: merged (w3, 44a0bebd)
Record: 697bf992, merged 44a0bebd; built to capture W3 §3.1, §3.2 and D913, D914, D916, D917; no deviation. Setup step 2 checks the GM's copy when a node chooses `plpgsql` or a domain or purpose has `module_material:`; `scenario-format` names the module faults' families `security` and `data-integrity` (wave log).
Wave: 3
Depends on: waves 1 and 2
Architecture capture: W3 §3.1, §3.2: the scenario document's line for
the module (the node's options); the setup skill's steps for choosing
the module (the brief's request or the GM's choice), copying a
purpose's module files, appending a copied (`domain:`) domain's module
file right after its `load.sql` in the data file of the node holding
the business, only when that node chooses the option (spec D913,
master spec 6.2), picking the exporter's database, and turning on
chunk 4's `exporter.conf` key (`FUNCTION_STATS`) wherever the game
seeds the `grafana` companion's function panel (panels 6 and 7 of
`postgresql.json`), module or not (spec D914, master spec 10); which
chunk 8 follows.
Docker: none

- Goal: the GM can choose, set up and document the module; the specs
  say what is built.
- Scope: in: `scenario-format` (`SKILL.md`: the option and its engine,
  `module_material:` in both forms, `requires_option: plpgsql` for the
  module's faults; the templates already carry the keys, chunk 1);
  `SKILL.md` and `specs/formats.md` both state a domain's module file's
  two runners: `load-data` for a composed domain, the GM's copy for a
  copied one (master spec 6.2 already says so, spec D913: no further
  spec text there);
  `game-master-setup` (with the exporter's database and its function
  query's key, on wherever the function panel is seeded, module or
  not, spec D914, W3 §3.2); `scenario-document` (the module with the node's
  options); `specs/formats.md`, `specs/bricks-and-faults.md` (the two
  faults and their families, with their parameters and `applies_to` as
  capture W2 §2.4 states them: the ETL fault's `node`, its runner's
  `scheduler` 0.6.0), `specs/concept.md`'s glossary (master
  spec 4's terms); v1.1's master spec's status note pointing at v1.4's
  master spec 9. `network-overview` is unchanged.
- Files: `.claude/skills/scenario-format/SKILL.md`,
  `.claude/skills/game-master-setup/`, `.claude/skills/scenario-document/`;
  `specs/formats.md`, `specs/bricks-and-faults.md`, `specs/concept.md`,
  `specs/versions/v1.1/master-spec.md` (the status note only).
- Spec sections: [master spec](master-spec.md#15-skills-and-documents-to-update)
  15, [4](master-spec.md#4-glossary-additions),
  [12](master-spec.md#12-the-games-agents);
  [17](master-spec.md#17-definition-of-done) item 10.
- Atoms: none.
- Done when: every item of master spec 15 is written, the agents'
  (chunk 9), the bricks' (chunks 2, 4) and the purpose's `gm.md`
  (chunk 5) aside; `publish.py
  --check-only` passes; `doc-ids lint spec` and `doc-get lint plan`
  pass.
- Verification: chunk checks; `python3 game-mode/publish.py
  --check-only`.

### Chunk 8 — Fixture: `fixture-plpgsql`

Status: merged (w3, c94d0cba)
Record: ad05eaa0, merged c94d0cba; built to capture W3 §3.1–§3.3; no deviation. `db` reaches itself through `shop_db` (checked on a throwaway stack); hand-over time is fixed by H, so a start between H-30 and about H-18 hands over in under 30 minutes (wave log); adds `tools/tests/test_fixture_plpgsql.py`.
Wave: 3
Depends on: chunk 7 (capture W3); waves 1 and 2
Architecture capture: W3 §3.1 (its README's line), §3.2, §3.3.
Docker: heavy

- Goal: a short fixture with the module on one node and both faults,
  playable in under 30 minutes, fake-aged.
- Scope: in: `fixture-plpgsql`: one engine-19 node choosing
  `plpgsql` carrying the shop and the sales reporting purpose's target,
  the runner with the module job, the panel with `run-job` for it, both
  faults planted, fake aging; the ETL fault's `node`, `database` and
  `runner` naming that node, the target's database and the runner (a
  `scheduler` 0.6.0 node), the node's `pg_hba.conf` admitting
  `gm_check` from the game network (capture W2 §2.4); five nodes, no
  monitoring; prepared as W3 §3.2 and §3.3 say;
  complete by the format check; its scenario document, panel page and
  any handout generated by their skills.
- Files: `tools/tests/fixtures/fixture-plpgsql/` (new).
- Spec sections: [master spec](master-spec.md#17-definition-of-done)
  17 item 7; [13](master-spec.md#13-dependencies-on-other-versions).
- Atoms: none.
- Done when: it loads, sets up, fills and hands over on a throwaway
  stack in under 30 minutes; both faults present at the hand-over
  check; G5 plays it.
- Verification: chunk checks; the format check; the generators'
  staleness checks; a setup to hand-over on a throwaway stack.

### Chunk 9 — The game assistant

Status: merged (w3, 66e6c02e)
Record: 2ade282a, merged 66e6c02e; built to capture W3 §3.4 and D916; no deviation. The deltas' `opencode debug agent <name>` is `opencode debug agents` in opencode 2.6.3.
Wave: 3
Depends on: waves 1 and 2
Architecture capture: W3 §3.4.
Docker: none

- Goal: the assistant helps players read, measure and fix server-side
  code, without ever reaching a database or the provider.
- Scope: in: both definitions (`.claude/agents/game-assistant.md`,
  `.opencode/agents/game-assistant.md`), in the same commit: the
  reading and measuring tools of master spec 8.1 and 8.2, drafting
  function code for players to run, function bodies under its
  minimisation rules (a hard-coded value is high-sensitivity; a definer
  function's signature and grants are attack surface), declining to
  run a write or a managed request. Out: its deny rules,
  `.claude/game-assistant.settings.json` and OpenCode's permissions,
  unchanged.
- Files: `.claude/agents/game-assistant.md`,
  `.opencode/agents/game-assistant.md`,
  `tools/tests/test_game_assistant.py`.
- Spec sections: [master spec](master-spec.md#12-the-games-agents) 12;
  [access model](access-model.md#8-elevation-delegation-and-non-human-actors)
  8; [17](master-spec.md#17-definition-of-done) item 8.
- Atoms: none.
- Done when: both dialects load and say the same; the test shows the
  deny list unchanged (`psql`, every `fogbank` write verb, both
  password files); `publish.py --check-only` passes; G5's assistant
  check.
- Verification: chunk checks; `python3 game-mode/publish.py
  --check-only`.

## Release gate

On branch `v1.4-rg`, in its worktree, cut from `dev` once wave 3 has
merged and G5 passed. On armenelos alone and idle; Docker under the
lock, the long steps under `systemd-inhibit`. Every step under 30
minutes; no real aging (master spec 17 item 7).

1. **Rebuild from scratch**: every brick with `--no-cache --pull`,
   `postgres` on each built engine and the pair. Then security-advisor's
   post-change check on every rebuilt image: plpgsql_check at its pin
   on 19 only, `libssl3` and `openssl` none below 3.5.10-1~deb13u1 (the
   OpenSSL floor, D818), no OpenSSL CVE but those under a standing
   acceptance; `.tech` brought to the rebuilt images. A new finding
   that needs accepting goes to the owner (G6's list).

   **The patch versions** (spec D942, D943): the seven bricks listed in
   "Read first" take their new version, `pgbouncer` with its pin moved
   to PgBouncer 1.26.2, and every scenario, fixture, fault `applies_to`
   and hard-coded image tag naming one is re-pinned in the same change.
   On the seven rebuilt images: their stack tests, then step 2's
   end-to-end tests again (the managed, provider, request and panel
   stack tests, `provider-faults-test.sh`, `fault-engines-test.sh`,
   `module-faults-test.sh`, the three smokes), beside the chunk checks;
   then security-advisor's post-change check, `.tech` included. The
   findings accepted for v1.4 (D944) are standing acceptances here.
2. **The checks on the merged code**, each under 30 minutes: master
   spec 17's items 1 to 10, read against the merged code and the runs;
   the full unit suite and the scheduler's; `sh -n`, `perl -c`,
   `py_compile` over every file; every brick's stack test (never across
   03:30 UTC); v1.1's managed, provider and request stack tests,
   `provider-faults-test.sh`, `fault-engines-test.sh`,
   `module-faults-test.sh` (17 item 4, and D939's "no statement left"),
   v1.2's panel stack test; `smoke-fake-aging.sh`, `smoke-monitoring.sh`; the regression smoke on
   `bookshop-new-server`. A failure is fixed on `v1.4-rg` and its check
   rerun.
3. **The release play**: `fixture-plpgsql` on the rebuilt images,
   fake-aged, set up, handed over and evaluated by the GM agent, played
   by a player agent as G5's, under 30 minutes, with feedback. A
   tooling defect is fixed on `v1.4-rg` and the play rerun, unless
   **Passes** tolerates it. Two differences from G5 (spec D940):
   - **The tail's floor is 20m** (`--test-tail-floor 20m`; G5 used
     15m), so the early check, due at the restart + 17 minutes, runs
     before the hand-over (ISS-024). Start the setup between about H-30
     and H-23, so that it stays near 30 minutes. That window is
     arithmetic from chunk 8's and G5's times: no setup has been run
     with this floor yet.
   - **After the hand-over, before the player starts**, one query on
     `db`, as `postgres` in the database `postgres`, shows that the
     definer fault's check left nothing (D939). It returns no row. Its
     session is unrecorded too
     (`PGOPTIONS='-c pg_stat_statements.track=none -c log_statement=none
     -c log_min_duration_statement=-1'`), or the players could read it:

     ```sql
     SELECT left(query, 100) FROM pg_stat_statements
      WHERE userid = 'shop_app'::regrole
        AND query ~* 'order_customs_status|(temp table|into|on) customs_';
     ```

     The shop's own load runs as `shop_app` as well: its other rows are
     expected, and so are `gm_check`'s (ISS-027).

   The play is not rerun for step 1's patch versions: its images are
   `postgres`, `bastion` and `scheduler`, and the last two change tag
   only. This holds while `bastion` 0.11.1's and `scheduler` 0.6.1's
   `dpkg-query` lists equal those of the images played (0.11.0, 0.6.0);
   if one differs, the driver decides on a rerun before step 5.
4. **Release notes** on [v1.4's page](README.md). They name the seven
   patch versions and PgBouncer 1.26.2's security fixes (D942, D943),
   the findings accepted and their review date (D944), and the open
   issues **Passes** tolerates, and say that the exporter reading a
   customer's database for the function panel (D917: `FUNCTION_STATS=on`
   with `DATA_SOURCE_URI` on that database, its `pg_hba.conf` line, the
   extension created there) has not been tried in a game: the
   exporter's stack test reads function series from the database
   `postgres` only, and no scenario or fixture uses the recipe (D941).
5. **`publish-main`** from the release commit, and the tag `v1.4`, on
   the owner's word (G6); the push likewise.

**Passes** when steps 1 and 2 are green, the release play reaches its
hand-over with both faults present at the hand-over check and ends in
a final answer the GM evaluates with checks agreeing with the live
system, step 3's query returns no row, and no tooling defect stands
but these open issues:

| Tolerated | What | On whose word |
|---|---|---|
| ISS-027, ISS-028 | the GM's checks', and most plantings', statements in the statistics | the owner, 2026-12-22: left for a later version |
| ISS-024, ISS-025, ISS-026 | the early check under a short test tail; the starter pack silent on rehearsing a job's function; a headless GM turn held open by its lock task | filed on the owner's word at wave 3's gate; deferred to the next version by the owner (2026-12-22, wave 3's report) |

The player agent's score is not the criterion.
