# v1.1 — Wave log

The execution record of the [build plan](build-plan.md): preflights,
gates, what moved and why, reports to the owner, cost figures.

## Wave 1 (started 2026-11-24)

**Chunks**: 1 (format, loader), 2 (`fogbank.py`), 3 (`postgres` 0.6.0).
Branch `v1.1-w1`, worktree `/home/bastien/work/db_audit_gm-wt/v1.1-w1`,
cut from `dev` `573b8ae` (after G2's merge `e009486` and v1.2-spec's
merge, both on the owner's word).

**Gates at the start**: G1 and G2 done (D678); G3 done on the owner's
word, v1.0 tagged without a gate of its own (D674); v1.0's carried
gating list joins v1.1's release gate.

**Preflight**: no intent record and no data register (plan, "Read
first"), so no documentalist or data-steward pass. Capture W1 is the
interface the plan's chunk texts state (chunk 1's keys, chunk 2's
functions, chunk 3's `GM_PROVIDER_KIND`); nothing else is recorded.

**G4 preflight** (security-advisor, 2026-11-24, lookups only):
- Chunk 3, `postgres` 0.6.0: clear. PostgreSQL 19.0, PGDG
  `19.0-2.pgdg13+1` (packaging revision); the existing exact pins
  (`pg_cron`, `pgaudit`, `pgcluu`) still hold. Condition: build from a
  freshly pulled `debian:13-slim` (13.8 since 2026-11-23) with `--pull
  --no-cache`, else the cached 13.7 layer keeps glibc deb13u4 and OpenSSL
  3.5.7.
- Chunk 6, pgBadger on the bastion: **owner decision**. pgBadger 13.3
  (PGDG) hard-depends on `libjson-xs-perl` (7 open, 4 critical) and
  `libtext-csv-xs-perl` (8 open, `no-dsa` in trixie); fixes in
  forky/sid only. Already in `postgres` since pgBadger came in,
  untracked. Reachability read in the source: JSON::XS encode only;
  three Text::CSV_XS issues (CPU, leak, a stray byte) on crafted
  csvlogs, run as `player`, no privilege boundary. Proposed: accept
  until a trixie fix or 2027-02-01, recorded as a `.tech` note.
- Chunk 6/8, `fcgiwrap` 1.1.0-16 (libfcgi 2.4.5-0.1, spawn-fcgi
  1.6.6-1): clear, with conditions: install `spawn-fcgi` with it and
  assert no `systemd` pulled in; a unix socket mode 0660 root:www-data in
  a directory `player` cannot reach, never TCP; nginx sets a fixed
  `SCRIPT_FILENAME`. Design point for spec-writer: spec 8.3 runs it as
  root; www-data plus the sudo wrapper would remove the root CGI.
- Chunk 8, a new `sudo` on the bastion (1.9.16p2-3+deb13u5): clear, but
  with 0.8.0's empty `player` password Debian's PAM `nullok` accepts it:
  the sudoers file holds only the NOPASSWD wrapper line, and `player` is
  never in the `sudo` group. Any helper written in Python (not on the
  bastion) is a new runtime and needs its own check.
- `.tech` and `SECURITY_TODO.md` untouched; post-change updates at the
  wave gates.

**Host**: junior-week games and their overnight agings run on this
host until 2026-11-27. Owner, 2026-11-24: Docker runs in the afternoons
only, and "ensure that this afternoon's session don't drop current
game" (Tuesday's stack, maybe played this afternoon or Wednesday
morning). The driver holds `/tmp/dbagm-docker.lock` while a game is
played or ages.

**Open with the owner**: v1.2's overlaps with v1.1 (v1.2's page, 16
items; items 1, 3 and 14 bear on v1.1's waves 2 and 3); the stale
"console behind the tools password" in v1.1's spec since D675; the G4
decisions above.

**Chunk 2 merged** (da9e174; 3288d48): W1 signatures kept; 47 tests.
Found: the forecast at hand-over is 1 000.11 € in the example's
November (9.3 over a 720-h calendar month), not the 1 014 € the draft's
notes and item 7 call the forecast; ruled (delegated) to keep the
formulas and fix the wording, sent to spec-writer. For chunk 5 / W2:
`bill` reads an event's `type:` from `at` on, written only for an applied
change. Figures: 1 agent, 23 tool calls, 2.0M tokens in / 43k out, max
context 115k, $1.71 at API prices.

**Delegated rulings** (the owner, 2026-11-24: "ok, i'll [let] you resolve
these conflicts as you can"; spec-writer, a44ee99..a66cbc1): D679 v1.2's
16 overlaps accepted as proposed (the panel its own unit, a second
request kind); D680 v1.1's request machinery generic, one kind
(`fogbank`) built; D681 the exposure class from v1.1's checks on; D682
pgBadger's Perl XS accepted to a Debian 13 fix or 2027-02-01; D683
fcgiwrap as `www-data`, the handler through the sudo wrapper; D684
sudoers wrapper lines only, `player` never in `sudo`; D685 the console on
the open front; D686 O329 closed (default); D687 the forecast wording
(1 000.11 € at the example's hand-over). Plan v2: chunks 4 (capture W2),
5, 7, 8 revised; 1–3, 6, 9–11 unchanged. Names the spec-writer chose,
accepted by the driver under the same delegation: `tools/gm/requests.py`,
kind `fogbank`, `/var/spool/panel/requests/`, unit `dbagm-<game>_panel`,
`panel-events.yaml`. `.tech` (exposure class, pgBadger note) is
security-advisor's at waves 1 and 2's gates.

**Chunk 3 dispatched** (Docker heavy, under the lock; `--pull
--no-cache` per G4).

**Chunk 1 merged** (a9724c7; 2767abe, 8be6051): 705 tests green
(test_model, test_fogbank); `test_fit`/`test_render` left to the gate
(they call docker). Interpretations, none against the spec: parameter
values checked against the node's knob envelope; a managed-db node with
`write_overrides` refused (7.2); provider-fault parameters matched by
name; console pages `servers`, `servers/<server>`, `types`, `events`,
`budget`. New public names in `model` (`server_types`,
`server_resources`, `is_server`, `MODIFIABLE_SETTINGS`,
`STATIC_SETTINGS` unchecked against PG 19, `EXTENSION_ALLOWLIST`...),
which chunk 5 imports. Derived `resources` are written into the loaded
data, never back to `scenario.yaml`. Open for chunk 9: whether a fault's
own `evidence` may read `console:`. `fixture-fogbank` carries a local
`postgres` 0.6.0 copy until chunk 3 merges (sent to chunk 3, with the
`STATIC_SETTINGS` check). Figures: 1 agents, 112 tool calls, 19.8M tokens in / 93k out, max context 265k, $7.00 at API prices.

**Chunk 3 merged** (b532259; 112c014, ff5ec1f): stack test 391 checks
green, 1003 related unit tests; built `--pull --no-cache` (Debian 13.8,
`postgresql-19` 19.0-2.pgdg13+1, OpenSSL 3.5.9-1~deb13u1, glibc
2.41-12+deb13u5), no package added; three `v11test-pg` runs under the
lock, nothing left behind. 35 scenarios and fixtures load at 0.6.0.
- **Measurement, 7.3 lists**: every closed path refused to `admin`
  (COPY program/file, `pg_read_file`, `pg_ls_dir`, server `lo_*`, the
  `pg_*_server_*` roles, SUPERUSER/REPLICATION/BYPASSRLS, SET ROLE /
  SESSION AUTHORIZATION postgres, C functions, untrusted extensions,
  event triggers, terminating a superuser backend, `pg_hba_file_rules`,
  ALTER SYSTEM, also to `postgres`); every open path allowed (user-level
  SET and the ten allowlisted parameters, ALTER ROLE/DATABASE SET,
  `session_replication_role`, `pgcrypto` by the owner, CREATE
  SUBSCRIPTION with a password, CHECKPOINT, `pg_ls_logdir()`).
- **Measurement, `pg_cron` (7.5): not allowlisted as 7.5 reads it.**
  Never as another role, never in a database it can't connect to; yes in
  a database it doesn't own but may connect to (with
  `schedule_in_database`/`alter_job` granted, into any database open to
  PUBLIC); the job always runs as `admin`. pg_cron's install revokes
  those two from PUBLIC. Chunk 7 takes it.
- `STATIC_SETTINGS` checked against `pg_settings`: one miss,
  `cron.enable_superuser_jobs` (postmaster, modifiable), added to
  `model.py`; spec-writer may prefer the never-modifiable list.
- **Routed**: `fogbank_admin_password` is generated and handed over in
  every game with a `postgres` node (render mounts every declared
  secret, deploy hands over every handed-over password); six test
  expectations marked "until v1.1 chunk 4". Restricting it is an
  uncaptured decision, for chunk 4 via spec-writer. Also unbuilt: 7.2's
  "application databases owned by `admin`" (a later loading step), and
  no check that a managed node is new (`pgdata` given to a managed node
  creates no roles). `pg_use_reserved_connections` lets `admin` take the
  GM's two reserved slots (documented in the brick's `docs/gm.md`).
- Figures: 1 agent, 123 tool calls, 28.9M tokens in / 141k out, max
  context **331k** (over 300k: a heavy brick, three stack-test rounds,
  and the 3b re-pin across 35 scenarios in one owner), $10.11 at API
  prices.

**Plan v3** (spec-writer, 7937755, 9ac161b; delegated): D688 the
`only_with_provider_kind` secret key (the master user's password reaches
only games with a managed-db server, handed over to the players, its
Access row in chunk 6); D689 `pg_cron` off the allowlist for v1.1; D690
`cron.enable_superuser_jobs` never modifiable; D691 `admin` owns the
application databases (chunk 7's `load-data`); D692 the managed roles
checked at `load-data`; D693 the reserved-slots known limit; D694 (O330
closed, G6 cleared) fake aging's `ALTER SYSTEM` on a managed server goes
through the provider's include as GM-marked lines, removed before
hand-over (chunk 7).

**G4 post-change** (security-advisor, 36d1296): clear, nothing
introduced or fixed. `.tech` at postgres 0.6.0, Debian 13.8, D682's
acceptance as a note, D681's exposure class on all 26 entries (cve-watch
ignores the key so far: applied by hand at triage). For the owner: three
OpenSSL CVEs of 2026-11-18 outside the G11 acceptance (QUIC
RETIRE_CONNECTION_ID, CMS/PKCS#7 CRL quadratic CPU, EVP_EncodeBlock near
INT_MAX), not reachable, proposed folded into it; whether cve-watch
should honour `exposure`; 0.6.0's dpkg list against 0.5.1's left to a
gate that runs docker.

**Wave gate** (coding-executor, armenelos, 2026-11-24 13:55–14:18):
1. Full unit suite: 1694 tests; 3 failures at a551b72, all
   `fogbank_admin_password` reaching every game (`test_state`,
   `test_teardown`), traced to chunk 3b, fixed fb3d88a (expectations
   only, "until chunk 4"); rerun at 9ac161b OK (2 skipped), 6m38s.
2. `sh -n` (356 files) and `py_compile` (490): clean, 13 s.
3. `postgres` 0.6.0: `--pull --no-cache` build 21 s (image
   `6db801b0a337`); stack test 391 PASS, 7m34s; managed node at rest
   36 MiB of 512 MiB, CPU 0%.
4. **GM regression smoke: blocked, not run.** Its bastion publishes host
   ports 2222 and 8080, held by the live junior-week game's bastion; the
   script has no port setting. Master spec 14 item 11 is not yet shown:
   carried to the first window with the ports free, or wave 2's gate.
- Noted: a `DeprecationWarning` at `tools/gm/model.py` (`re.split`
  maxsplit positional); chunk 3's first 0.6.0 image `ff0f07e24a6b` left
  untagged.
- No wave sync: no intent record, no data register.

**Figures, wave 1**: 9 agents, 614 tool calls, 95.2M tokens in / 542k
out, max context 331k (chunk 3's owner), $37.88 at API prices.

**Merged** into `dev` as `a5ecacb` on the owner's word ("merge"),
2026-11-24. Carried: the GM regression smoke (item 4); the owner's
answer on the three OpenSSL CVEs. The owner allowed teaching cve-watch
the exposure class ("you may teach cve watch"), a dev_team change.
Next: wave 2 (chunks 4, 5, 6), in a fresh session; its preflight reads
plan v3.

## Wave 2 (started 2026-11-25)

**Chunks**: 4 (`fit` and `render`), 5 (the provider), 6 (`bastion`
0.9.0, read side). Branch `v1.1-w2`, worktree
`/home/bastien/work/db_audit_gm-wt/v1.1-w2`, cut from `dev` `ba097ed`
(after wave 1's merge `a5ecacb`). Order: 4, then 5 and 6 side by side
(κ = 2).

**Gates at the start**: G1–G3 done; G4's preflight cleared chunk 6
(D682–D684); G6 done (D694).

**Preflight**: no intent record and no data register, so no
documentalist or data-steward pass.

**Capture W2** (spec-writer, `b8d765a`): recorded concretely, since
5 and 6 run side by side on 4's interfaces, in
[fogbank-interfaces.md](fogbank-interfaces.md): labels, the `provider:`
block, the state file's JSON (with an example from `fogbank.py`),
events, requests and `requests.py`'s interface, the action registry,
`only_with_provider_kind`. Rulings, delegated: D699 the initial state
is the state file itself, a config copied into `/run` at each start;
D700 the GM's requests go through a GM-side spool claimed by the
running provider (`gmctl provider params` a GM-only verb); D701 the
registry as `module:function` tables, chunk 7's entries listed ahead
("not available" until it merges); D702 a request never applied twice
(interrupted ones fail, ones unclaimed at a bastion restart are lost).
Plan v4: chunks 4–8 cite W2; 5 gains `params` and the GM-side spool;
6 copies the initial state and reads managed servers from it; 7 leaves
`provider.py` unchanged; 8's spool on the `run` volume. D695–D698 were
skipped by `doc-ids next` (reserved elsewhere, nothing defined on any
branch): a gap, not a loss.

**For the owner, player-visible** (D702): a request in flight when the
provider stops comes back "failed: interrupted, submit it again"; one
submitted just before a bastion restart is lost and its CLI wait times
out.

**Host**: junior-week game `corrin-hall-box-office` live (bastion on
2222/8080); Docker afternoons only, under the lock, never touching it.

**Chunk 4 dispatched** (Docker none).

**Chunk 4 merged** (0ff28fa; 9c1fc00, 082fc3c): 1723 tests green, 8
skipped (Docker hidden in the morning). No spec or W2 deviation.
- Outside its Files, all needed: `localimpl.load_game_scenario`, used by
  every command after fit (aging, checks, cleanrestart, deploy, fill,
  history, inject, restart, snapshot), so the recorded ratio reaches
  `designed_for`; `restart.new_implementation` keeps it; the CLI option
  in `__init__.py`; chunk 3's "until chunk 4" expectations reverted in
  `test_state`/`test_teardown` too; `aldermoor-centre`'s network-overview
  digest recomputed (the catalog `postgres/brick.yaml` changed).
- The chunk owner's choices: a refit without `--reservation-ratio` goes back to
  0.5; the expected-fixes check is CPU and memory only, reported as a
  capacity shortfall ("does not fit; nothing deployed"), not a refusal.
  Render now refuses a game whose servers or bastion state config
  changed since fit ("fit again").
- For the gate: the six `docker stack config` tests (1 `test_deploy`, 5
  `test_render`) skipped; `postgres`'s build and stack test.
- For chunk 6: the bastion's own `fogbank_admin_password` declaration
  must match `postgres`'s (`kind: password`, `handed_over: true`) or
  `game_secrets` refuses the topology.
- Figures: 1 agent, 127 tool calls, 25.1M tokens in / 88k out, max
  context 286k, $8.11 at API prices.

**Chunks 5 and 6 dispatched** side by side (κ = 2), each told to do its
Docker-free work first and pause with a WIP commit if it reaches a
Docker step before 13:00.

**Paused** on the owner's word ("ok pause for now", 2026-11-25
morning), both chunks at a WIP commit, worktrees kept, nothing merged,
no Docker step run. Then the owner: "from now on, one chunk at a time"
and "update the plan so that it's only one at a time from now on as
well": **plan v5, κ = 1 for the rest of v1.1** (spec D703, spec-writer
`5605e0a`). Wave 2 resumes with chunk 5 alone; chunk 6 resumes only
once 5 is merged. Each resumes with a fresh owner on the original
brief plus its WIP report below.

**Chunk 5 paused**: WIP `e5ee5d4` on `v1.1-c5-provider`, worktree
`/home/bastien/work/db_audit_gm-wt/v1.1-c5-provider`. New files only.
- Done: `tools/gm/requests.py` (W2 §6.3, names no kind; claim is one
  exec of a shell script moving `requests/<id>.json` into
  `processing/`, base64 back; D702 recovery on a Spool's first claim;
  exec failure moves nothing; events `- {json}` under a lock); 
  `tools/tests/test_requests.py`, 17 tests green (a test-only kind
  `test-panel` beside `fogbank`; wrong kind refused; no Fogbank word in
  `requests.py`). `tools/gm/provider.py` drafted whole (registry per W2
  §7, chunk 7's verbs "not available"; dispatcher checks 1–6; resize
  stop-first with rollback at `HEALTH_TIMEOUT` = 120 s; reboot; the loop,
  sampling, drift, usage, state write-back; unit helpers
  `dbagm-<gid>_provider.service`), compiles and imports, **no unit tests
  yet**. Full suite not run.
- Next: the `provider` subparser in `__init__.py`; `test_provider.py`
  against a recorded Docker (every action, refusal, rollback, queueing,
  claim; the state's keys exactly W2 §4.7); the unit in `deploy.py`
  (with a `systemd=` parameter; `TestFogbankDeploy` must pass a fake),
  `teardown.py` (`provider.remove_unit` before
  `aging.remove_game_timers`), `restart.py`, `cleanrestart.py`;
  `state.py`'s status lines; `provider-stack-test.sh` from 13:00 under
  the lock, on a `v11test-` copy of `fixture-fogbank` **with its bastion
  ports changed** (never 2222/8080); the clean-restart measurement
  (~1.5 GB at `mem.l`, dirty buffers, against 120 s).
- The chunk owner's choices (not W2 deviations): a node-side request with
  origin `gm`, or a GM-side one without, is malformed; check 1's
  message is `<verb> is not a verb of fogbank` (chunk 8 to know); resize
  to the current type refused `<server> is already <type>`, unknown type
  `<type> is not a type (<ladder>)`; `params`' `set` keys checked as
  names, values as `value`.
- Open: how the stack test makes a resize fail its healthcheck while
  the old type stays healthy (check research P2's method first).
- Figures: 1 agent, 48 tool calls, 6.7M tokens in / 85k out, max
  context 244k, $4.12 at API prices.

**Chunk 6 paused**: WIP `395a65f` on `v1.1-c6-bastion-read`, worktree
`/home/bastien/work/db_audit_gm-wt/v1.1-c6-bastion-read`. All in
`bricks/bastion/`, checked on the host.
- Done: `rootfs/usr/local/lib/gm/Fogbank.pm` (shared reader and
  wording, JSON::PP); `render-console` (six pages into
  `/run/web-front/www/console/`, root:www-data 0440, `--loop` on change
  and every 60 s; budget sorting by a small inline script); s6 service
  `console` (stops itself without an initial state); `fogbank` CLI read
  verbs (W2 §5.1 wording; exit 1 unknown server or state, 2 usage;
  `logs --download` and write verbs refused until chunk 8);
  `pages.sh`'s `page_open` optional CSS (callers byte-identical);
  `gm-entrypoint` (copy into `/run/fogbank/state.json`, Sites and
  `/docs/fogbank`, nginx `location /console/`, the Access row and
  `~/.pgpass` `admin` lines; nothing of it without the config or the
  secret); `docs/fogbank.md`; `tests/fixtures/fogbank-state.json` (W2
  §4.7's example). `sh -n`, `perl -c`, the renderer and every read verb
  run on the host; suite baseline 1723 OK before changes.
- Next: Dockerfile (pgbadger, the doc, `/opt/gm/fogbank`, modes, build
  checks, 0.9.0 with `--pull`); `brick.yaml` (0.9.0, the secret's
  declaration identical to `postgres` 0.6.0's, `/run/fogbank`
  protected); `docs/player.md`, `docs/gm.md`; the stack test's Fogbank
  phase (fixture config and secret with `:`, `\`, `'`; pages, Access,
  `.pgpass` 0600 player only, read verbs over SSH, re-render, `/run`
  after restart, pgBadger on a fixture log still to write; cleanup;
  ports 22222/28080, stack `gmtest-bastion`); the "exactly as 0.8.0"
  comparison in `v11test-*` containers; 6b re-pins as chunk 3b did (5
  scenarios, 34 fixtures; `applies_to` of
  `docs-overview-backup-claimed` and `governance-register-flow-undeclared`;
  README pins; overview and register digests; test expectations); then
  chunk checks, build and stack test under the lock, 6a/6b commits,
  merge.
- The chunk owner's choices: the Events page and `fogbank events` show status
  events too; the inline sort script is the front's first.
- Figures: 1 agent, 59 tool calls, 9.2M tokens in / 77k out, max
  context 238k, $4.43 at API prices.

**Where the wave stands**: 4 merged; 5 then 6 to resume, Docker from
13:00 only; the corrin-hall junior-week game still live (2222/8080).

**Resumed** 2026-11-26 09:58 (fresh driver session): chunk 5 alone
(κ = 1), a fresh owner on the original brief plus its WIP report,
from `e5ee5d4`. Docker from 13:00, under the lock, never on 2222/8080;
Docker-free 5b work first. Chunk 6 waits for 5's merge.

**Chunk 5 paused again** (10:20, only Docker left): `278e324` (5a),
`ef8b456` (5b) on `v1.1-c5-provider`, WIP `e5ee5d4` folded in; not
merged, worktree kept. Suite 1813 OK, 2 skipped; `test_provider.py`
63 tests against a recorded Docker. Done when 1, 2, 3, 5, 6 met; 4
(the stack test, `provider-stack-test.sh`, bastion on 22622/28680,
~10 min) not run.
- The chunk owner's choices: the usage file renamed aside with the events
  file at a restart (W2 §5.2 names only events: a W2 note for
  spec-writer); `apply`/`params` refused while the loop is down;
  `provider stop` leaves the unit installed; `provider run` exits 0
  when not deployed or the unit is another game's; no systemd manager
  refuses deploy/restart of a game with servers; D700 followed over
  master spec 8.5's "straight to the provider" (8.5's wording to fix).
- Risks: the stack test's rollback (via `wal_buffers` 700MB on
  `std.m`) unproven; the bastion's spool can't be claimed live until
  chunk 8 (0.8.0's read-only root); no GM reboot verb, the stack test
  uses `provider.request` directly; managed-db resize params wait for
  chunk 7's hooks.
- Figures so far (both owners): 2 agents, 153 tool calls, 28.9M
  tokens in / 194k out, max context 308k (over 300k: the resumed
  owner read the WIP whole and wrote 63 tests in one context), $12.21.

**Docker window lifted** 2026-11-26 10:25, owner: "no more game will
run this week so, you're free to do whatever". Docker any time, still
under the lock, `v11test-*` only, never prune. Chunk 5 resumes for its
stack test now.

**Chunk 5 merged** (`29d3c03`; 278e324, 005130b): the stack test
passed on its third run (game `v11test-provider-59qlfn`). Fixes, test
only: SSH alone moved (22622), the web front kept on 8080 since the
format fixes it (the test exits 2 if 22622 or 8080 is taken); the
rollback's `wal_buffers` raised to 1500MB (the host's swap let 700MB
fit `std.m`); the state file re-read for up to six 5 s rounds.
**Measurement**: clean restart of `archive` at `mem.l`,
`shared_buffers` 1GB, 823 MB table written: 12 s from rebooting to
available, against the 120 s health timeout (no `pg_buffercache`, so
dirty pages not counted). Post-merge: 340 tests of the touched
modules OK; full suite 1813 OK before (no Python changed since).
Nothing left: no `v11test-*` object, no provider unit.
- For the gate: the provider stack test needs 22622 and 8080 free.
- For spec-writer at the gate: W2 §5.2's usage file at a restart;
  master spec 8.5's "straight to the provider" against D700.
- Figures: 3 agents, 195 tool calls, 31.4M tokens in / 212k out, max
  context 308k (the first resumed owner; over 300k), $13.48.

**Chunk 6 resumes** next, from WIP `395a65f`.

**Chunk 6 merged** (`dcf603c`; b428095 6a, 52b0b2f 6b): stack test
186 checks (stack `gmtest-bastion`, 22222/28080), suite 1814 OK, 2
skipped; image built with `--pull`, local only.
- Done when all met: every page from W2 §4.7's fixture; every read
  verb over SSH; the secret (`:`, `\`, `'`, `&`) in Access and
  `~/.pgpass` (600 player, managed server only); 0.8.0 vs 0.9.0
  without Fogbank inputs byte-identical (`index.html`, `/docs`, served
  files, `nginx.conf`, `.pgpass`); pgBadger 13.3 (PGDG) on
  `tests/fixtures/pgbadger-sample.log`; 37 scenarios/fixtures load at
  0.9.0 (`fixture-v04-refusals` keeps 0.4.0 on purpose).
- Fixed in the WIP: `/console/` answered 404 (nginx `try_files`).
- The chunk owner's choices: split 6a/6b as the whole brick then the re-pins;
  Events show status events (spec 8.2: requests and outcomes; for
  spec-writer); `/console/index` answers 200; `report_tools:
  [pgbadger]` not added (for spec-writer: needed or not).
- Risks: the budget's sort is the front's first inline script, no CSP
  on `/console/` (as on the home and docs); the console only shows
  `fogbank.bill`'s figures.
- For the gate: G4 post-change (pgBadger 13.3-1.pgdg13+1, Perl
  5.40.1, libjson-xs-perl; D682's `.tech` note); the provider stack
  test now on `bastion:0.9.0`.
- Figures: 2 agents, 176 tool calls, 30.8M tokens in / 155k out, max
  context 263k, $11.49.

**Wave 2 gate** (2026-11-26, armenelos, on `3c31e08`, coding-executor,
no fix needed, no commit):
- Unit suite: 1814 OK, 2 skipped (`TestComposedLoad`, needs
  `GM_TEST_COMPOSED_LOAD=1`, as at wave 1), 6m59s. Chunk 4's six
  `docker stack config` tests now run and pass.
- `sh -n` on 358 shell files, `py_compile` on 494 Python files: clean.
- `postgres` 0.6.0: build (`--pull --no-cache`) 25 s; stack test 391
  PASS in 481 s; `mdb` at rest 36 MiB of 512 MiB.
- `bastion` 0.9.0: build cached (chunk 6's image); stack test 186 PASS
  in 127 s.
- Provider stack test: 37 PASS in 256 s; clean restart again 12 s
  against 120 s.
- **GM regression smoke** on `bookshop-new-server` through `tools/play
  gm --dev` (v0.7's shim method): script 19 PASS in 22 s, the GM's
  "VERDICT: PASS" in 5 turns, $0.52. Master spec 14 item 11, carried
  from wave 1, shown.
- `doc-ids lint spec`, `doc-get lint plan`: clean.
- Seen: the GM session lists skills `design` and `doctor` besides
  `plugin-authoring` (v0.7's known gap): new, a `tools/play` matter.
  Wave 1's `postgres` image left dangling by the rebuild (nothing
  pruned). Compose containers `ignition-lab-*` appeared at 11:43,
  not ours, left alone.
- Missing from the brief: the resize's downtime as a client sees it
  (Measurements table); sent back to the gate agent. G4's post-change
  check dispatched to security-advisor.
- **Measurement, a resize's downtime as a client sees it**
  (armenelos, 2026-11-26 10:47–10:51Z, throwaway `v11test-resize`,
  `archive` std.s ⇄ std.m through `gmctl provider apply`, three runs):
  **8.83 s, 8.99 s, 9.03 s**, from the first failed to the first OK
  `pg_isready` probe (every ~0.18 s, from the bastion as `player`).
  Research P2 saw 3.8 s on a bare `postgres:19`; the brick's entrypoint
  likely takes the difference (not profiled). Every failed probe was "no
  answer" (stop-first). The request waits up to one 5 s loop round
  before it starts; not counted. Script kept in the driver's scratchpad
  only.

**G4 post-change** (security-advisor, `7f1dede`, `.tech`): CLEAR for
wave 2. Bastion 0.9.0 (Debian 13.8) adds five packages: pgbadger
13.3-1.pgdg13+1, libjson-xs-perl, libtext-csv-xs-perl,
libcommon-sense-perl, libtypes-serialiser-perl (Perl itself was there
since 0.7.0). No sudo, fcgiwrap or spawn-fcgi slipped in. pgBadger is
**exposed** under D681 (its reports served at `/reports/`); the 7
JSON::XS CVEs have no path (encode only), Text::CSV_XS's 8 cross no
privilege boundary; D682's bastion half written. The 13.8 rebuild fixes
14 glibc advisories, krb5's DSA-6650-1, nghttp2 CVE-2026-58055; postgres
0.6.0 gets sudo deb13u5 (CVE-2026-96512). No new third-party Python.
- For the owner (open since wave 1): fold the OpenSSL CVEs that G11's
  acceptance doesn't name into it (same review: first trixie DSA or
  2027-02-01)? Now four: CVE-2026-107494, -121482, -121481 and the new
  -84785 (QUIC; a player's own `curl --http3` only). 0.9.0 doesn't
  change the picture. Optional: Perl as its own CPE'd platform
  (advisor: no, 5 backport false positives).
- For chunk 8's preflight: sudo ≥ 1.9.16p2-3+deb13u5 (build with
  `--pull`), no `intercept` in sudoers (CVE-2026-82474), no
  NOTBEFORE/NOTAFTER; fcgiwrap/spawn-fcgi 0 advisories, resolved
  versions still to vet. The other eight bricks are still on 13.7, a
  refresh for later or the release gate.

**Spec notes** (spec-writer, `f86a4a0`, plan v6, W2 v2): D704 usage
file set aside with events at a restart; D705 `gmctl provider` as
built (`apply`/`params` refused while the loop is down, `stop` keeps
the unit, no GM reboot verb; 8.5 aligned with D700); D706 the unit's
life as built; D707 events order and messages (chunk 8's wrapper uses
`<verb> is not a verb of fogbank`); D708 status events on the Events
page confirmed, `/console/index` 200 acceptable; D709 no
`report_tools` on the bastion (evidence checks the target brick);
D710 timeout 120 s stands, resize downtime ~9 s (6.8 corrected).
D711/O332 reserved, unused. Plan v6: chunk 8 gains the wrapper's verb
list and its message; chunk 9 reads only the current events and
usage files.
- **For the owner, O331**: the GM's planting (`gmctl provider
  apply`/`params` during aging) shows to players as `(origin gm)` in
  the console and `fogbank events`. Spec-writer's default: keep the
  event, print no origin on a `gm` request (chunk 8, adds `Fogbank.pm`
  to its files). Alternatives: hide `gm` requests; or plant only
  through render (10.3).
- No documentalist sync (no intent record); no data-steward (no
  register). `doc-ids compare dev v1.1-w2`: 0 collisions.

**Wave 2 report** to the owner, 2026-11-26. Figures (`agent-stats
wave 2`): 13 agents, 791 tool calls, 116.9M tokens in / 712k out, max
context 308k, $48.72 at API prices; by role coding-leader $33.09 (68%),
spec-writer $6.93, driver $4.15, security-advisor $2.66,
coding-executor $1.89; by chunk 4 $8.11, 5 $13.48, 6 $11.49, outside
chunks $15.64. Over 300k: chunk 5's first resumed owner (308k, 105
calls: it read the WIP whole and wrote 63 tests in one context).
Waiting on the owner: the merge into `dev`; O331; the OpenSSL fold
(four CVEs, open since wave 1). Seen at the gate, not filed: the GM
session lists skills `design` and `doctor` (a `tools/play` matter).

**Merged** into `dev` as `834c2c4` on the owner's word ("merge"),
2026-11-26; worktree and branches `v1.1-w2`, `v1.1-c4-fit-render`
removed. The owner: "i'll let you adjudicate on the rest" (O331, the
OpenSSL fold, the GM's extra skills) and "we won't work on wave 3 now
though": **wave 3 held**. The driver's rulings follow on `dev`.

**The driver's rulings after the merge** (owner's delegation,
2026-11-26):
- **O331 → D712** (spec-writer `f0e71a4`, plan v7, W2 v3): in the
  players' state file a GM request appears as the customer's own
  console request (`origin: console`; a one-setting `params` as
  `set-param`); the events file and the GM's views keep `gm`. Built in
  wave 3's chunk 8, in `Provider.build_state` (the state file is
  player-readable, so not in the renderer); chunk 7's `set_params`
  must match `set_param`; chunk 10's setup skill: one setting per
  `params`.
- **OpenSSL** (security-advisor `fbecbb9`, `.tech`): CVE-2026-107494,
  -121482, -121481, -84785 folded into G11's acceptance, same review
  (first trixie openssl DSA, or 2027-02-01).
- **ISS-012** filed (`069c3e7`, Low): the GM's session shows the
  bundled `design` and `doctor` skills.

**Where v1.1 stands**: waves 1, 2 merged into `dev`; wave 3 (7, 8, 9)
held by the owner, plan v7. When it starts: a fresh session reads the
model, the plan's header, gates, waves and deltas, and this entry.
Chunk 8's G4 preflight has security-advisor's notes in the G4
post-change entry above (sudo ≥ deb13u5 with `--pull`, no `intercept`,
no NOTBEFORE/NOTAFTER; fcgiwrap/spawn-fcgi versions to vet). Leftover:
worktree `~/work/db_audit_gm-wt/v1.0-fogbank-spec` (branch
`v1.1-fogbank-spec`, merged at G2), not this wave's.

## Wave 3 (started 2026-11-26)

The owner released the hold ("you may work on next wave", 2026-11-26).
Branch `v1.1-w3` cut from `dev` `9f4d1d0`, worktree
`~/work/db_audit_gm-wt/v1.1-w3`. Chunks 7, 8, 9, in that order (κ = 1).
- **No wave preflight, no captures**: the repository keeps no intent
  record (plan, Read first); chunk 7 names none, 8 and 9 use W2.
- G4 for chunk 8: cleared at the preflight (D682–D684); its open notes
  (sudo ≥ deb13u5 with `--pull`, no `intercept`, no NOTBEFORE/NOTAFTER;
  `fcgiwrap`/`spawn-fcgi` resolved versions to vet) go to security-advisor
  before chunk 8 is briefed.
- Docker: compose containers `ignition-lab-*` running, not ours, left
  alone.

**Chunk 7 dispatched** (coding-leader, chunk mode).

**G4 preflight for chunk 8** (security-advisor, 2026-11-26, report only,
nothing committed): **CLEAR with conditions**, nothing for the owner.
- Resolved on Debian 13.8 (`debian:13-slim` re-pulled): `sudo`
  1.9.16p2-3+deb13u5, `fcgiwrap` 1.1.0-16, `spawn-fcgi` 1.6.6-1, and one
  new transitive package, `libfcgi0t64` 2.4.5-0.1. sudo: 2 Debian
  advisories, both unimportant and unreachable under the sudoers rules
  (CVE-2026-82474 needs intercept; CVE-2005-1119 visudo); the upstream
  three backported. fcgiwrap, spawn-fcgi, libfcgi: 0 (libfcgi 2.4.5 fixes
  CVE-2025-23016, a heap overflow through the socket: why the socket stays
  out of `player`'s reach).
- **Correction**: `systemd` is already in bastion 0.9.0 (openssh-server's
  `systemd | systemd-standalone-sysusers | systemd-sysusers`), so the
  "no `systemd`" assert (master spec 8.3, chunk 8's Done when) would fail,
  and systemd also satisfies fcgiwrap's `systemd | spawn-fcgi`.
  **Driver's ruling: option (b)**, name `systemd-standalone-sysusers` in
  the bastion's install: no `systemd` nor `libsystemd-shared` then, the
  spec's assert holds as written, and a later package needing systemd
  fails the build loudly. If sshd or the stack test breaks under it, the
  chunk owner stops and reports; (a), keeping systemd and rewording the
  assert, would go to spec-writer.
- Conditions for chunk 8's brief: `--pull`; floors `SUDO_FLOOR`
  deb13u5 (required), `LIBFCGI_FLOOR` 2.4.5-0.1 (recommended), asserted
  with `dpkg --compare-versions`, no exact pins; `visudo -c`; the sudoers
  rules (only NOPASSWD absolute paths, no SETENV/sudoedit/CHROOT/CWD/
  NOTBEFORE/NOTAFTER/INTERCEPT, the postgres brick's Defaults, 0440
  root:root, no group membership); spawn-fcgi under s6 on a unix socket;
  nginx's fixed `SCRIPT_FILENAME`, `HTTP_PROXY ""`, small body size; the
  handler execs the wrapper as a list, not a bash CGI; `brick.yaml` keeps
  `SETUID`/`SETGID`/`AUDIT_WRITE`, no `no-new-privileges`.
- **Plan gap**: `bricks/bastion/brick.yaml` (`sudo_wrappers: []  # no
  sudo on the bastion`, the capability comments) and
  `bricks/bastion/docs/gm.md` ("no `sudo` and no wrappers") are not in
  chunk 8's Files: sent to spec-writer, with the ruling above.
- For the wave gate's post-change check: bastion 0.9.0 into `.tech`'s
  `sudo` source (deb13u5); fcgiwrap, spawn-fcgi, libfcgi in the
  bastion's notes. When NVD analyses CVE-2026-82474 the sweep will raise
  a high on `sudo`: proposed triage, not reachable.

**Plan v8** (spec-writer `6013f38`, spec D713): the systemd ruling,
option (b), with its fallback; the floors and `visudo -c` in chunk 8's
scope; `bricks/bastion/brick.yaml` and `docs/gm.md` (its three "no
`sudo`" places) in chunk 8's Files; master spec 8.3 gains how the assert
is met, the assert unchanged. Lints clean. Chunk 7 untouched by it.

**Chunk 7 paused** (WIP, context heavy at ~100 calls, no blocker):
`29de7bc` 7a (parameter set, extensions, lists), `a5797b2` 7b (logs,
`load-data`'s managed step, the fill's managed branch) on
`v1.1-c7-managed-actions`, not merged. 281 tests of the touched modules
OK, `test_model` 661 OK. Every Done when has unit evidence; the live
checks (a throwaway managed server, `load-data` on it, the fake-aged
managed game) are still to run.
- Outside the Files line: a one-line test-only change to
  `test_provider.py` (`TestSampling` picks the `sh` exec, `initialize` now
  reads status first).
- For spec-writer at the gate: the deploy's hold (`deploy.py`) would send
  `ALTER SYSTEM` to a managed-db server that archives or preloads
  `pg_cron`; the fill now refuses that case; no v1.1 scenario does it.
- The owner's choices: extension default database `postgres`; pending
  settings planted at `injected` (real game) or after the clean restart
  (fake); `initialize` restarts only when the set holds a static setting
  the server lacks; `pgaudit` created after its reboot from
  `server_state`; a rolled-back resize's formulas recomputed after two
  sampling rounds.
- Risks: the PG 19 SQL unproven live (`status_sql()`'s `pg_read_file` on
  the include's symlink, `pg_ls_dir`/`pg_stat_file`, `GRANT … WITH ADMIN
  OPTION, INHERIT FALSE, SET FALSE`); `server_state` execs on every
  managed server each minute.
- Figures so far: 1 agent, 104 tool calls, 21.7M tokens in / 111k out,
  max context 334k (over 300k: wrote both halves and 35+ tests in one
  context), $8.15.

**Chunk 7 resumes** (fresh coding-leader) for the live checks and the
merge.

**Chunk 7 merged** (`c0f89c0`; `ef32cc7` 7a, `8420d30` 7b, rebased
with the live checks' fixes, all in the test scripts; no code bug
found live). Live, on `v11test-` games, under the lock:
`managed-stack-test.sh` 59/59 PASS (copy of `fixture-fogbank`, db with
`appdb` and its log collector on); `managed-fill-test.sh` all PASS in
1524 s (copy of `fixture-fill`, db `managed-db` `std.l`, `pg_cron` out
of its seed and data). Nothing left behind; worktree removed, branch
kept until the wave merges.
- Done when all met, live where the item says so: dynamic change
  (`work_mem` 8MB); static pending until reboot (`max_connections`
  150; f4's pending planted by `initialize` at `injected`); refusals
  with the include's md5 unchanged; `cron.*` refused (provider live,
  loader unit); downsize refused at a fixed 256MB, formulas recomputed
  `mem.m` ⇄ `mem.s`; `pgstattuple` enabled, `pg_cron` refused as
  extension and preload; a log in `/home/player/fogbank-logs/db/`,
  `player player` 644, size and first line matching; `load-data` stops
  naming db without `admin`, then `admin` owns `appdb`, holds the data
  roles (admin option, inherit false, set false), `GRANT`+`SET ROLE`
  work; the fill with no `ALTER SYSTEM` (`allow_alter_system` off, no
  log line, `auto.conf` unchanged), the `# gm:` naptime never in the
  state's set and gone after the hand-over; D712's one-setting
  `params`; `requests.py`/`provider.py` diff empty. Unit suites of the
  touched modules OK.
- For spec-writer at the gate: the `deploy.py` hold gap (above);
  `fixture-fogbank`'s db seed has `logging_collector` off, so 7.6 has
  nothing to list unless a scenario sets the brick's logging values
  (chunk 11's example should).
- Not seen live: `initialize`'s restart when seed and set disagree;
  `server_state`'s per-minute cost not measured. The players' CLI and
  console paths for the managed verbs wait for chunk 8.
- `managed-fill-test.sh` only starts between about :35 and :45 past an
  hour (render's whole-hour hand-over); exits 2 otherwise.
- Figures: 2 agents, 224 tool calls, 35.8M tokens in / 177k out, max
  context 334k (the first owner; over 300k), $16.40.

**Chunk 8 dispatched** (coding-leader), with G4's conditions and D713.

**Chunk 8 merged** (`52a6c96`; `8284e7b`). Bastion image built with
`--pull`; stack test 255 PASS; new live game test
`tools/tests/request-stack-test.sh` 28/28 PASS (every CLI write verb and
form against the provider: resize, reboot, set-param done and refused,
form set-param and enable-extension, `logs --download`). Unit suites
of the touched modules OK. `cve-watch check` counts unchanged from
`v1.1-w3`. An independent reviewer pass on the root-reachable path:
OKAY. Nothing left behind; worktree removed, branch kept.
- Done when all met: ~30 malformed cases refused (exit 2, spool empty),
  as `player` and `www-data`, the wrapper refuses outside sudo; one
  root 0600 file per request, parsed by `requests.parse`; the form's
  file `origin: console`; `kind=panel` 400 with no sudo call; spool root
  0700 under `/run/spool`, unreachable; only `fcgiwrap` as `www-data`, no
  caps, socket 0660 `root:www-data` in `/run/fcgiwrap` (0750), TCP only
  22 and 8080; image: sudo deb13u5, fcgiwrap 1.1.0-16, spawn-fcgi
  1.6.6-1, libfcgi0t64 2.4.5-0.1, systemd-standalone-sysusers
  257.13-1~deb13u1, no `systemd`/`libsystemd-shared`, sshd fine (D713's
  option (b) holds); `sudo -n -l` lists only the wrapper, `sudo` group
  empty, ten other uses refused; CLI resize prints `done: resized from
  std.m to std.s`; D712's two new `test_provider` tests red then green;
  a GM apply reads as a console resize in state, `fogbank events` and the
  Events page.
- **Deviation from G4's condition 10** (not the spec): `spawn-fcgi -U
  root` fails ("I will not set uid to 0"); built as `spawn-fcgi -n -s
  /run/fcgiwrap/fcgiwrap.sock -M 0660 -G www-data -- /command/s6-setuidgid
  www-data /usr/sbin/fcgiwrap`. For security-advisor to confirm at the
  gate.
- Outside the Files line, accepted by the driver (needed by the chunk's
  own scope): `render-console`, `docs/fogbank.md`, `brick.yaml`'s
  `protected_files`, `tools/tests/request-stack-test.sh`.
- The owner's choices (no `ui_ux/` tree): the forms are a "Requests"
  section before Events on a fixable server's page; resize offers the
  ladder minus the current type; a `download-log` form too (W2 §6.1 and
  access model 5 allow it; master spec 8.3 lists four forms: for
  spec-writer); the request's page refreshes every 3 s, no limit; CLI
  exits 0 done, 1 refused/failed/timed out, 2 malformed. The live test
  writes the hand-over stage straight into `state.yaml`. The bastion
  stack test keeps its stack name `gmtest-bastion`.
- For the gate: `.tech` (sudo's entry says no sudo on the bastion;
  fcgiwrap, spawn-fcgi, libfcgi0t64 missing). **No rate limit on
  `/console/request`** (reviewer's note): a flood on the open front makes
  spool files, sudo log lines on the `run` volume and queued actions; an
  nginx `limit_req` would close it: for security-advisor's verdict.
- Risk: a request in the spool at a bastion restart is lost (D702): the
  CLI times out, the form's page stays "submitted".
- Figures: 2 agents, 156 tool calls, 29.3M tokens in / 156k out, max
  context 339k (over 300k: one owner built the brick, the stack test and
  the live test in one context), $10.98.

**Chunk 9 dispatched** (coding-leader).

**Chunk 9 stopped** (WIP `9bd1ef6` on `v1.1-c9-five-faults`, worktree
kept) on an **architectural decision nobody captured**: `gmctl check`
(`tools/gm/checks.py`, outside the chunk's Files) runs a sealed check
inside the node with only `FAULT_*`, `CHECK_WINDOW_SECONDS`,
`CHECK_THRESHOLD` and `CHECK_SINCE`; nothing carries the host-side
events and usage files, the server's current type or the answer key's
`expected_types` into it, which master spec 10.3 and the chunk say the
checks read. The owner's four points:
1. what a provider fault's check receives (proposal: `CHECK_SERVER_TYPE`,
   `CHECK_EXPECTED_TYPES` with the ladder's order, the server's current
   events and usage lines as one-line JSON; or figures computed GM-side);
2. where the capacity check judges "the named job's next run" (the job
   runs on a scheduler node; sealed checks have no `on:`);
3. `cost-oversized-server`'s "peak use since stays under 90%" right
   after a downsize, when no game hour has closed (e.g. exit 3 "too
   soon");
4. the capacity history signature "an out-of-memory kill per run": no
   `HISTORY_KINDS` kind, no OOM series scraped.
- Built, live on `v11test-c9-4d4wnv` (14 PASS): `managed-pending-reboot`
  (present while pending, fixed after a reboot), `cost-idle-server`,
  `cost-storage-over-allocated` (present throughout). 706 unit tests
  OK. Not started: `capacity-undersized-server`, `cost-oversized-server`.
  Nothing left behind. The live script is in the driver's scratchpad
  only.
- Note: the pending-reboot check compares other settings' values as
  text (blanks and case aside); `8MB` against `8192kB` would read
  present (`gm.md` says so).
- Figures so far: see the chunk's line at merge.

**Routed to spec-writer** for the capture (and any master spec 10.3 /
10.5 change), under the owner's delegation; anything that changes the
players' or the GM's stated game goes to the owner.

**Capture W3** (spec-writer `cdea12e`, plan v9, D714–D717;
`fogbank-interfaces.md` §10, v4): D714 `gmctl check` hands a provider
fault's check GM-side figures (`CHECK_SERVER_TYPE`, `_SINCE`,
`CHECK_LADDER`, `CHECK_EXPECTED_TYPES`, `CHECK_USE_HOURS`/`_CPU_PEAK`/
`_MEMORY_PEAK`/`_OOM_KILLS`/`_NEXT_SECONDS`), not the files' lines
(POSIX checks; the 128 KiB variable limit; the hours rule written once in
Python); D715 `sealed_check.on: <parameter>` as a script's `on` (D459),
the capacity fault's `runner`, `job`, `key`, `CHECK_SINCE` raised to the
type change; D716 "larger" = at least CPU and memory, the oversized
verdict with exit 3 "too soon" until one closed hour at the new type
(10.5's "answer key's target" a slip: the fault's own `target`); D717
the capacity signature a `counter_per_call` on the node-health
companion's `node_health_memory_oom_kills_total`, no new kind. Master
spec 10.2, 10.3, 10.5 brought to it. Chunk 9 split now: 9a W3 §10.1–10.3,
§10.6 with the three built faults rechecked; 9b the capacity and
oversized faults. Chunk 10 (too soon in evaluation) and 11 (`f1`'s
`runner: settlement`, `key`) touched. Lints clean. No owner question;
three interpretations of 10.5 relayed to the owner in the report: peak
use is CPU and memory (memory with page cache, as the console shows);
one closed hour is enough; a completed run is "without an OOM kill".
- No documentalist capture (no intent record): W3 lives in the spec.

**Chunk 9 resumes** (fresh coding-leader) from WIP `9bd1ef6`, rebased
onto `v1.1-w3` for W3.

**Chunk 9 paused** again (WIP, ~100 calls; a usage-limit stop in
between, resumed by message): rebased onto `v1.1-w3`; **9a committed**
`cd6a85f` (W3 §10.1–10.3, §10.6 in `checks.py` and `model.py`, the
`scenario-format` lines, the three faults; live on `v11test-c9-9oulp4`
14 PASS; 852 unit tests OK); **9b WIP** `ef020cf` (both faults complete
as files; `cost-oversized-server` loads in f3's slot; the capacity fault
passes the loader, not yet in a `scheduler` copy; neither run live).
Extra in 9a: the loader refuses an unquoted `on:` (YAML `true`).
- Driver's rulings for the resume:
  - `tail_covers` is a literal `"HH:MM"` in a fault definition, so the
    capacity fault fixes `"02:00"` and its preconditions require the job
    at 02:00 scenario time (as `scheduler-batch-at-peak` fixes
    `"12:00"`). Accepted; for spec-writer at the gate: master spec 10.5
    and 19 read "the job's time", and chunk 11's `settle-payments` must
    run at 02:00.
  - The capacity fault's live check runs the job by hand through the
    GM's exec as a recorded test-harness step, as master spec 19 says the
    short play does; the throwaway game may take the loader's minimum
    fake aging; the signature is proven by the unit test.

**Chunk 9 merged** (`baee239`; `cd6a85f` 9a, `9f35bd2` 9b, the WIP
squashed). 763 unit tests of the touched modules OK. Live game
`v11test-provider-faults-wmg7yr`, all PASS in 1499 s: f3
`cost-oversized-server` db `mem.m` → `mem.s`, too soon ("1453 s of the
window remain") then fixed after the hour ("peaks CPU 4%, memory 8%, no
out-of-memory kill, over 1 closed game hour"); f2
`capacity-undersized-server` on a `scheduler` 0.4.0 `export` at `std.s`:
the job by hand through `gmctl exec` killed (exit 137, `oom_kill` up,
only the run's process, the container stayed), present; resized to
`std.m`, too soon; the job again completed, fixed; its check ran on
`export` with `CHECK_SINCE` raised to the resize. D717's signature by
unit test (0 kills before the planting, 1 per run after). Nothing left
behind; worktree removed, branch kept.
- Outside the Files line (under `tools/tests/`, dev-only):
  `fixtures/fogbank-export/`, `provider-faults-test.sh` (starts only
  between :35 and :48 UTC, ~25 min, under the lock).
- **Finding, for spec-writer: swap doubles a server's memory.** On a host
  with swap Docker gives a service as much swap as its memory
  (`memory.swap.max` = `memory.max`): a job is killed only above about
  twice the type's memory (320 MiB completed at `std.s`; the fixture's
  job sized at 640 MiB). Touches master spec 10.5 and the example's
  `settle-payments` ("passes 256 MiB, well under 512 MiB"), and maybe
  the provider's service spec.
- The loader checks `runner` only against `applies_to`, so a postgres
  runner passes and the check says it cannot judge (as W3 §10.6).
- Figures: 4 agents, 384 tool calls, 52.9M tokens in / 226k out, max
  context 238k, $23.95.

**Every chunk of wave 3 merged.** Before the gate: the spec notes go to
spec-writer (a swap ruling may change code under test).

**Wave 3's spec notes** (spec-writer `c285b62`, plan v10, D718–D723, no
owner question): D718 a server has no swap (`memory.swap.max` 0; others
keep Docker's default), brought back to 6.3's "the cgroup's own"
figures; D719 the deploy's hold refuses a `managed-db` server archiving
or preloading `pg_cron` in a fake game; D720 7.6 lists log files only
with the seed's file logging on (the example's `bookings` seed carries
it); D721 chunk 8's choices confirmed (a fifth form, download a log; the
Requests section; resize's ladder; 3 s refresh; CLI exit codes in 8.4);
D722 `tail_covers: "02:00"` written in (10.5, 12, 19); D723 the loader's
`runner` check stays, the capacity check tests its runner first. Swarm
behaviour tested by spec-writer on throwaway services (`--memory-swap 0`
survives update and rollback; `stack deploy` refuses `memswap_limit`).
Chunks 10 and 11 revised (11 depends on 12; `booking-app`'s jobs must fit
`std.s` with no swap, unmeasured).

**Chunk 12 inserted** ("Servers with no swap", D718, D719, D723), after
9, before the gate. Its peek: no documentalist (no intent record), no
data-steward (no register), no security-advisor (no new dependency).
In-wave edges: it follows 9, 7, 5, 4 (κ = 1). **Chunk 12 dispatched**.

**Chunk 12 stopped** (WIP `05f0039` on `v1.1-c12-no-swap`, worktree
kept): **`docker service update` silently drops `--memory-swap`** on
Docker 29.10.0 (API 1.57, this host), in every form tried
(`v11test-swapprobe`): `SwapBytes` stays nil, `memory.swap.max` =
`memory.max`. `service create --memory-swap 0` works, and a later CLI
`update --limit-memory` and a `rollback` keep it (spec-writer's test was
likely a create). The Engine API works on an existing service: POST
`/services/<id>/update` (unversioned path; `/v1.47/` answers 200 and
drops the field) with the inspected spec plus `SwapBytes: 0`, through
`docker system dial-stdio`; survives a CLI resize, a rollback, a scale
to 0 and back; prototype ~25 lines in the driver's scratchpad.
- The owner proposes: keep render's zero replicas and `start_servers`'
  call sites, `start_servers` sends the API update; `update_args`'
  `--memory-swap 0` dropped (a CLI resize keeps `SwapBytes`). A new
  Docker transport beside `tools/gm/docker.py`: an architectural
  decision, **routed to spec-writer** (D718's rationale to correct).
- Live on `v11test-noswap-y5uqjm`: servers at 0 replicas in the stack
  file, deploy healthy, the bastion at Docker's default; db and archive
  still with swap (the update's swap ignored). D719's hold refusal and
  D723's runner test met by unit tests; a game without servers renders
  and deploys as before. 751 unit tests OK. Nothing left behind.
- Found: `TestFogbankRestart.test_the_unit_is_carried_to_the_new_game_
  and_the_types_revert` already failing on `v1.1-w3` (its
  `ScriptedDocker` answered "done" to `inject.managed_roles`' read):
  fixed in the WIP's test. `provider-stack-test.sh`'s header comment on
  swap now stale (for the gate).

**Swap mechanism ruled** (spec-writer `1a9b92e`, plan v11, D724; D718
amended): interfaces §11 (v6). `docker.set_service_swap` in
`tools/gm/docker.py`, gmctl's one direct Engine API call: GET the
service, set only `SwapBytes` and replicas, POST the update on the
unversioned path with `Version.Index`, read back, raise naming the
service and engine if `SwapBytes` isn't kept; over `docker system
dial-stdio` through `Docker.run` (ssh hosts, contexts, the test stub
apply). `provider.start_servers` calls it after `stack_deploy`, before
the health wait; `update_args` unchanged. **Engine floor API 1.52 /
Docker 29.0**, checked at deploy and restart for a game with servers
(manager client and server, each server's host); below it the game is
refused naming the host. armenelos 29.10.0, the VPS worker 29.9.2 per
`.tech`: both above. `fill.py` unchanged (§11.4). Master spec 6.9
names the floor. Not seen live yet: a reboot's `update --force`
keeping `SwapBytes` (the chunk's live check covers it).

**Chunk 12 resumes** (fresh coding-leader) from WIP `05f0039`.

**Chunk 12 merged** (`a4e8006`; `07a76ca`, the WIP squashed). Live
throwaway game 42 PASS: db and archive `memory.swap.max` 0 and
`MemorySwap` = `Memory` after deploy, resize, rollback, more resizes, a
reboot, a scale to 0 and back, and the game restart; namespace label
kept; the bastion at Docker's default. `provider-faults-test.sh` all
PASS in 1522 s (the job killed at `std.s`, completed at `std.m`, swap 0
at both). 822 unit tests of the touched modules OK (`TestEngineFloor` 6,
`test_docker` 11). Nothing left behind; worktree removed, branch kept.
- Within D724, confirmed by the driver: dial-stdio answers 499 if its
  input closes first, so `docker.dial` feeds the request from a thread
  and holds the pipe open; `Docker.run(binary=)`. A reboot's
  `update --force` keeps the swap (live).
- Outside the Files line: the test doubles (`tools/tests/__init__.py`,
  `test_inject.py`, `test_aging.py`).
- Risks: dial-stdio over `ssh://` or a remote context not tried (no
  VPS); a non-JSON 2xx would fail raw.
- Figures: 2 agents, 199 tool calls, 26.1M tokens in / 129k out, max
  context 204k, $11.35.

**Every chunk of wave 3 merged** (7, 8, 9, 12). **Wave 3 gate**
dispatched (coding-executor, verification level wave gate).

**Wave 3 gate** (2026-11-27 05:06–07:12 CET, armenelos, on `bef20a5`,
coding-executor; two usage-limit stops, resumed by message): **passes
after one fix**.
- **Fix `d703564`** (docs only): `test_brick_docs`'s
  `test_supported_faults_agree_with_applies_to` failed for `postgres` and
  `scheduler` (spec D59): chunk 9's five faults name `postgres` 0.6.0
  (and four `scheduler` 0.4.0) but the bricks' `docs/gm.md` "Supported
  faults" tables didn't list them; a gap in chunk 9's Files line. Rows
  and notes added; no image content changes.
- Unit suite: 1912 OK, 3 skipped, 433 s (`TestComposedLoad` as before;
  chunk 5a's `test_chunk_7s_verbs_are_not_available_until_it_merges` now
  skips for good).
- `sh -n` on 368 shell files, `py_compile` on 498 Python files: clean.
  The suite itself leaves
  `tools/tests/fixtures/fixture-archive/planted/__pycache__/` (from
  `test_partners.py`, v0.5); removed.
- `bastion` 0.9.0: build `--pull --no-cache` 20 s (sha256:6c80e73da137,
  190 MB); stack test 255 PASS in 167 s.
- GM regression smoke on `bookshop-new-server`: script 19 PASS in 22 s;
  the GM's "VERDICT: PASS" in 6 turns, 54 s, $0.53 (one Bash call
  refused by the allowlist and rerun). Master spec 14 item 11 shown.
- Provider stack test: 37 PASS in 255 s; clean restart 13 s against
  120 s.
- `doc-ids lint spec`, `doc-get lint plan`: clean. The stale swap
  comment was already fixed by chunk 12.
- Seen, not fixed: a `DeprecationWarning` in `model.py` `_uri_host`
  (`re.split` positional `maxsplit`, v0.4); the forever-skipping chunk 5a
  test; ISS-012. The previous `bastion:0.9.0` image dangling; nothing
  pruned. Nothing of ours left behind.

**G4 post-change** dispatched (security-advisor), with chunk 8's
`spawn-fcgi` invocation and `/console/request`'s rate limit.

**G4 post-change** (security-advisor, `15e6f47`, `.tech`): **CLEAR**.
Bastion 0.9.0 (168 → 171 packages): adds sudo deb13u5, fcgiwrap
1.1.0-16, spawn-fcgi 1.6.6-1, libfcgi0t64 2.4.5-0.1,
systemd-standalone-sysusers; removes systemd, libsystemd-shared (D713
works). sudo's 2 Debian findings unreachable (when NVD analyses
CVE-2026-82474 the sweep raises it high: triage not reachable); the rest
0. `.tech`: sudo's entry gains the bastion; new exposed entries `libfcgi`
and `spawn-fcgi`; Docker Engine re-read (armenelos 29.10.0, VPS 29.9.2,
both above D724's floor). `cve-watch check` counts unchanged (19 / 23 /
124).
- **Chunk 8's `spawn-fcgi` deviation confirmed**: root only to bind the
  socket, then `s6-setuidgid www-data`; nothing runs as root longer than
  it should.
- **Chunk 12's Engine API call**: no privilege boundary crossed.
- **Flood cap needed before the release** (not a wave-3 blocker: 0.9.0
  unreleased, availability not privilege): `player`'s SSH has no password
  either (D675), so an nginx limit alone doesn't close it; each request
  now makes work outside the bastion (the provider's unbounded per-server
  queue, events, real resizes and reboots, spool and sudo log on the
  `run` volume), internet-reachable on a VPS game. Proposed: the wrapper
  refuses at 16 pending ("too many requests waiting"), the provider
  refuses a change at 3 queued for a server ("busy"); nginx `limit_req`
  on POST `/console/request` (12 r/m, burst 6, 429) as defence in depth;
  a CSRF check (Sec-Fetch-Site / Origin) in `fogbank-form`. Behaviour the
  players see: for the owner and spec-writer.
- For the owner: containerd and runc as their own `.tech` host entries
  (now only in the Docker entries' notes).
- `doc-ids compare dev v1.1-w3`: 0 collisions.

**Wave 3 report** to the owner, 2026-11-27. Figures (`agent-stats wave
3`, 2026-11-26 21:00 → 2026-11-27 07:23): 18 agents, 1 335 tool calls,
184.2M tokens in / 1.0M out, max context 339k, $87.87 at API prices; by
role coding-leader $59.12 (67%), driver $9.62, spec-writer $9.07,
security-advisor $3.99, coding-executor $2.52, codebase-explorer $2.33,
reviewer $1.22; by chunk 7 $16.40, 8 $10.98, 9 $23.95, 12 $11.35,
outside chunks $25.20. Over 300k: chunk 8's owner (339k: brick, stack
test and live test in one context) and chunk 7's first owner (334k: both
halves and their tests in one context). Two usage-limit stops (chunk 9,
the gate), both resumed by message. Waiting on the owner: the merge into
`dev`; the flood cap and CSRF check (placement and wording); the nginx
limit now or with them; containerd/runc entries.

**Merged** into `dev` as `f917956` on the owner's word ("merge both and
push"), 2026-11-28; worktree `v1.1-w3` and branches `v1.1-w3`,
`v1.1-c7-managed-actions`, `v1.1-c8-request-path`,
`v1.1-c9-five-faults`, `v1.1-c12-no-swap` removed.

**The owner's rulings after the merge** (2026-11-28):
- **containerd and runc** as their own `.tech` host entries: done
  (security-advisor `160b323`). Found: the VPS's runc 1.5.2 has
  CVE-2026-119101 (high 7.9, `runc restore` via CRIU; not reachable: no
  `criu`, daemon not experimental, nothing checkpoints containers);
  `containerd.io` 2.4.2-3 → 2.4.2-4 on the VPS carries runc 1.5.3: the
  owner's call (restarts dockerd beside filetstudio.com). The kernel
  as its own `.tech` entry: proposed, the owner's call.
- **Push both**: `dev` to the public remote and `main` published from
  `dev`, the owner accepting that the answers become public ("true game
  will be spawned by the end users, these here are test subjects"). This
  reverses the 2026-11-19 rule that `dev` stays off the public remote
  (spec D575's last clause): for spec-writer to record.
- **The request flood cap is optional, the GM's choice by the game's
  security risk** (a VPS-hosted game, say): in wave 4. For spec-writer:
  the cap (the wrapper's pending limit, the provider's per-server queue
  limit), the nginx rate limit and the CSRF check, as a game option the
  GM sets at setup; its placement in wave 4.

**Where v1.1 stands**: waves 1, 2, 3 merged into `dev`; wave 4 (10, 11,
plus the flood cap option) next, in a fresh session: read the model, the
plan's header, gates, waves and deltas, and this entry.

## Wave 4 (started 2026-12-02)

Branch `v1.1-w4` cut from `dev` `6578d4b`, worktree
`~/work/db_audit_gm-wt/v1.1-w4`. Chunks 10, 11 (κ = 1), plus the
request flood cap option once spec-writer places it.
- **No wave preflight**: the repository keeps no intent record (plan,
  Read first). Capture W4 (the scenario document's "Fogbank Cloud"
  section) is recorded by spec-writer in
  [fogbank-interfaces.md](fogbank-interfaces.md), as W2 and W3 were,
  before chunk 10 is briefed.
- Sent to spec-writer: the owner's 2026-11-28 rulings (push both,
  reversing D575's last clause; the flood cap, the nginx rate limit and
  the CSRF check as an optional game option the GM sets at setup),
  their placement in wave 4, and capture W4.

**Plan v12** (spec-writer `4747022`, spec D726–D729): D726 push both
(reverses D575's last clause; v0.7 master spec §16 amended); D727 the
request limits as one game option, `gmctl fit --request-limits on|off`,
default `off` (master spec 8.7, interfaces §13, definition of done item
13); D728 chunk 13 inserted, wave 4 runs 13 → 10 → 11 (13a GM side,
Docker none; 13b the bastion, Docker heavy; no new dependency, nginx's
`limit_req` built in); D729 capture W4 (interfaces §12). Lints clean.
- Inserted chunk's documentalist peek: not applicable, no intent record.
  No data register. No security-advisor preflight: no new dependency.
- Driver: `publish-main`'s skill brought to D726 (its two "`dev` off
  the public remote" lines).
- For the owner: the option's default `off` (spec-writer's reading of
  "optional, the GM's choice"); behind Swarm's ingress the nginx limit
  is per game, not per player (recorded as accepted, defence in depth).
- Left: master spec §16's "at most two chunk owners" predates D703;
  the draft `scenario.yaml` header's "chunk 12" (chunk 11 rewrites it).

**Chunk 13 dispatched** (coding-leader, chunk mode; split 13a, 13b).

**Chunk 13 merged** (`df7dd0c`; 13a `a168bc9`, 13b `188f28b`). Every
Done when met:
- unit: `fit` both ways, `on` refused without servers, nothing written;
  `render`'s `GM_REQUEST_LIMITS=on` on the bastion alone; the provider's
  busy refusal on the 4th waiting players' change, never `gm` nor
  `download-log`, none when off; games without servers unchanged.
  test_provider/fit/render/restart 370 OK; related suites 290 OK.
- bastion stack test, 276 PASS: off, 17 pending written, a foreign
  Origin posts, 25 POSTs no 429; on, 20 concurrent wrapper calls give
  16 written and 4 exit 3, the CLI exits 2, the form 429; foreign/null
  Origin and cross-/same-site Sec-Fetch-Site 403 before sudo; a burst of
  25 POSTs, 19 nginx 429s; GETs never.
- Outside the Files line: `tools/gm/restart.py`, so a restart keeps the
  option (master spec 8.7). Within §13.2: three headers passed to
  `/console/request` when on (`if_not_empty`); the 429 page outside the
  console's `www/console/`; `GM_REQUEST_LIMITS=on` without a Fogbank
  state stops the start (`fit` already refuses it).
- Risk: the stack test's burst check is timing-based (30 s pause, ≥ 10
  of 25 refused).
- Figures: 1 agent, 79 tool calls, 7.8M tokens in / 45k out, max
  context 212k, $3.45.

**Chunk 10 dispatched** (coding-leader, chunk mode; split 10a, 10b).

**Chunk 10 merged** (`3942e7e`; 10a `212eb72`, 10b `4f89b52`). Every
Done when met:
- the assistant: `opencode debug agent game-assistant` shows the deny
  rules (`fogbank resize|reboot|set-param|enable-extension`,
  `logs --download`, `gm-fogbank-request`); a headless Claude Code run
  from the clone runs `fogbank servers` and `logs`, and the permission
  layer denies `resize`, `logs --download` and `set-param`;
  `test_game_assistant.py` models both tools' matching over 8 read and
  6 write forms. No live OpenCode session (its model API unreachable
  from here).
- the skills: setup's fit (`--request-limits`, when to turn it on,
  the ratio), deploy (engine floor, zero replicas, swap 0, the provider
  unit), planting by `provider apply`/`params`, the hand-over (console,
  `/docs/fogbank`, `fogbank`, `admin`); `gmctl.md`'s rows and files;
  evaluation (events, `expected_types`, `saving`, too-soon readings,
  9.5); network-overview's sizing line.
- the template: every W4 line inside a provider-only block (diff
  removes no line; the old resources table wrapped in "no provider").
- W4's snippet on the draft: 1 014.00 €, "over" by 164.00 €,
  1 000.11 € for 30 days, 393.00 € after the changes.
- `publish.py --check-only`: no finding on both commits. Unit: 73 OK.
- Choices within the spec: the server's sizing line replaces the
  reserved figures (kind, type, vCPU, memory, storage), since the
  ratio is the playground's (a one-line change if spec-writer wants
  them back); the assistant also denies `gm-fogbank-request` (defence
  in depth).
- For chunk 11: the example's `f1` still lacks `runner` (its scope).
- Figures: 1 agent, 107 tool calls, 15.2M tokens in / 59k out, max
  context 221k, $5.88.

**Chunk 11 dispatched** (coding-leader, chunk mode; split 11a, 11b).

**Chunk 11 merged** (`6d3bd2b`; 11a `da3e1a2`, 11b `a8772dc`). Every
Done when met:
- `test_repo_scenarios_load` OK with it (`test_model` 666 OK).
- README generated by the skill: 1 014.00 € a month, "over" by
  164.00 €, 1 000.11 € for 30 days, 393.00 € after the changes.
- `fit` (`--cpu 4 --memory 4G --disk 20G` on armenelos): fits, both
  `f1` expected types; `render --handover 2026-12-03T14:00Z` rendered.
- Data into a throwaway `postgres` 0.6.0 (plain initdb, load-data's
  psql call): `bookings` 267 MB (120 000 bookings), `old-bookings`
  31 MB.
- Settlement script, scheduler 0.4.0, no swap: killed at 256 MiB (137,
  oom_kill 1), completes at 512 MiB (peak 356 MiB, 3.3 s); the other
  jobs peak 21 MiB at 256 MiB, 0.25 CPU.
- `settle-payments` at `0 2 * * *` (shift 0; `0 21` at +5); `bookings`'
  seed (not re-rendered) has `logging_collector = on`.
- Lints clean; three links into the moved draft fixed
  (`specs/versions/v1.1/README.md`, `fogbank-cloud.md`,
  `fogbank-formats.md`).
- **Differs from the spec** (the chunk owner changed them rather than
  stopping; sent to spec-writer to record): the script holds the
  season's payments, not "a night's" (a night is far below 256 MiB);
  `bookings`' `shared_buffers` `{memory}/8`, since `{memory}/4` is
  512MB at `mem.l`, past the brick's 256MB envelope, which the loader
  refuses (master spec 10.1's own example has the same flaw); the data
  about 0.27 GB, not 1.5 GB (the background reworded); `f4`'s `target`
  dropped (not a parameter of its fault); `f1` gains `runner`, `key`
  `settlement.settle`, `aging_minimum: 5h`.
- **Not made, needed by G5**: the measured figures
  (`nodes/{booking-app,settlement}/service-times.yaml`,
  `nodes/{bookings,old-bookings}/wal-rate.yaml`): without them `gmctl
  fill` and `clean-restart` refuse, so the fake deploy can't run. No
  chunk or gate holds them: a plan gap, sent to spec-writer.
- Left: `specs/README.md` and master spec's plain-text mentions of the
  draft under `specs/`; the template's "Judges: the purpose's runs" for
  a scenario with no purpose and its budget wording against the
  snippet's (chunk 10's files).
- Figures: 2 agents, 145 tool calls, 21.8M tokens in / 108k out, max
  context 253k, $8.29.

**Every chunk of wave 4 merged** (13, 10, 11).

**Plan v13** (spec-writer `d03809d`, spec D730–D733, O335): D730 the
example stands as built (master spec 12 brought to it: the season's
payments, 0.27 GB, `f1`'s keys, `f4` without `target`); D731
`shared_buffers` `{memory}/8` (10.1's example too; the bill unchanged;
`f3`'s and `f4`'s live readings checked at G5, a new measurements row);
D732 the example's measured figures, a short real run as the gate's
first step ("How the example's figures are measured"); D733 the
template's "Judges" line and budget wording (interfaces §12.3, §12.4),
fixed at the gate. O335 after v1.1: a resize's formula is not checked
against the knob envelope. Lints clean.

**Wave 4 gate, part 1** dispatched (coding-executor, verification
level wave gate): D733's template fix, the measured figures (D732), the
full quality command. G5 after it. Docker: `ignition-lab-*` and
`ollama` running, not ours, left alone.

**Wave 4 gate, part 1** (2026-12-02, armenelos, coding-executor):
**passes after one fix**.
- D733 `7c31250`: the template's "Judges" line by `applies_to.purposes`
  (purpose's / its job's); the account, budget and forecast lines as
  the snippet prints them, glosses in comments; `scenario-format`'s
  "a purpose's runs" (and its templates' comments) adds a job's runs.
- Fix `43759bd` (chunk 11): `publish.py --check-only` found
  `scenarios/skerrow-ferries-cloud/gm/notes.md` linking a dev-only
  `specs/` path; the citation kept as plain text.
- D732 `b26f48a`, the example's measured figures: a real run of
  1 233 s (10:39:40–11:00:13 UTC), game `skerrow-ferries-cloud-ct5ra5`
  on playground `v11test-cal`, the copy's only change the manifest at
  22:58; phase 1 15.6 min of load (22:40–22:55 company time, shape
  0.2), phase 2 `settlement` at `std.m`, its two jobs moved in. Nothing
  refused on the managed `bookings`.
  - `booking-app`: `sailings.search` 0.0012/0.093, `bookings.create`
    0.015/0 (its 2 s hold subtracted), `bookings.lookup` 0.0015/0.16,
    `release-holds` 0.017/0, `sailings.manifest` 0.011/0;
    `settlement`: `settle` 6.5/0, `summary` 0.014/0.
  - WAL: `bookings` 2 177 484 B/h measured, × 0.479 ÷ 0.2 = 5 215 074;
    `old-bookings` 1 962 257 B/h unscaled, **with no client at all**
    (nearly `bookings`' loaded rate): for spec-writer to look at.
  - Records `tools/fake_aging/calibration/skerrow-ferries-cloud-*`
    (wal ×2, keys ×2, run-a); README regenerated: four files present,
    figures unchanged (1 014.00 €, "over" by 164.00 €, 1 000.11 €,
    393.00 €).
- Full quality command, all pass: unit 1928 OK, 3 skipped, 439 s;
  `sh -n` 368 files, `py_compile` 499: clean; `bastion` 0.9.0 build
  22 s (sha256:f55e002c86b1, 190 MB), stack test 276 PASS in 247 s; GM
  regression smoke on `bookshop-new-server` 19 PASS, the GM's "VERDICT:
  PASS" in 38 s; provider stack test 37 PASS in 260 s, clean restart
  12 s against 120 s; lints clean.
- Notes: the calibration game's id isn't `v11test-*` (the scenario's
  own id); the README's Saving lines still "240 €" (outside D733);
  the previous `bastion:0.9.0` image dangling, nothing pruned; nothing
  of ours left.
- G5 (the short play) next.

**The owner's answers** (2026-12-02): the request limits stay off by
default (D727 as recorded); the nginx rate limit per game, not per
player, accepted; G5's player seat taken by an agent.

**G5** in three steps: (A) the GM agent (`tools/play gm --dev`,
headless) sets the example up fake-aged on armenelos and hands it over,
the console's `f3`/`f4` readings taken; (B) a player agent, given only
the hand-over and the starter pack, plays as `player` through the
console and the CLI and writes the report and final answer; (C) the GM
takes the answer, evaluates, gives feedback, tears down. Step A
dispatched (coding-executor).

**G5 step A, first attempt** (2026-12-02 12:44–14:01 UTC, GM session
`f9e5bb07`, $1.96): **failed at `clean-restart`**, game torn down by the
GM, no hand-over.
- The GM's fit (4 CPU / 3G / 40G, the host shared), render (T0 11:00Z,
  anchor 14:00Z, the selection f1–f5 and I1–I3, nothing refused),
  deploy (9 s), load-data, inject, fill (8 s, 751 calls, 0 errors) all
  passed; the bill at deploy 1 014 €/month, forecast 1 033.45 € for
  this game's own period.
- **Defect** (`tools/gm/cleanrestart.py`, `STATEMENTS_RESET_SQL`):
  `pg_stat_statements_reset()` runs whenever the extension exists, but
  `f5` plants the extension with `shared_preload_libraries` pending:
  "pg_stat_statements must be loaded via shared_preload_libraries".
  Every fake game of the example with `f5` fails there. Not caught by
  any test: none ran a clean restart with `f5` planted. WAL padding had
  worked on both databases.
- **The tail**: `f1`'s `tail_covers: ["02:00"]` makes the GM's tail
  13 h (hand-over 03:00 UTC next day), past the 30-minute test rule.
  Master spec 19 already settles it: "the tests' short play runs the
  job once by hand inside the tail, through the GM's exec, as a
  recorded test-harness step". **Driver's ruling**: G5 runs that way
  (render's harness flags `--test-tail-floor`/`--test-leave-out` as
  the harness needs, the job run once by hand inside the tail as a
  recorded step), the GM agent then picking the game up from its local
  implementation for the hand-over and, at step C, the evaluation.
- Lock: held around the whole GM session (the GM's commands don't
  take it); a 13 h tail would hold it about 14 h, another reason for
  the short route.

**Gate fix and G5 step A, second attempt** dispatched
(coding-executor).

**Gate fix `f107411`** (chunk 9's `f5` against v0.6's clean restart):
`pg_stat_statements_reset()` inside its own block catching only
`object_not_in_prerequisite_state`; checked both ways on a local
PostgreSQL 18; a unit test and a check in `managed-stack-test.sh`
(61 PASS); unit suite 1929 OK, 3 skipped.

**G5 step A, second attempt** (2026-12-02 14:16–15:01 UTC, the harness
route; lock held 44 min): clean restart passed with `f5`; **the GM
did not hand over**; game torn down.
- Harness: render `--test-tail-floor 25m --test-leave-out f1` (a
  floor can't shorten a tail `tail_covers` sets: `f1` had to be left
  out to stay short, against master spec 19's intent); deploy to fill
  34 s; clean restart 21 s; `settle-payments` moved into the tail by
  `gmctl exec` and put back byte for byte: killed (console "Out-of-memory
  kills 1"). GM session `19a76f0c` (17 turns, $0.85): early check and
  hand-over check pass, `f2`–`f5` present.
- **Why the GM stopped**: `settlement`'s `scheduler.log`, which the
  players' README points at, holds the fill's own error: `FillError: a
  statement with positional parameters reads the database's clock: the
  fill binds the virtual instant…`. Two defects: chunk 11's `settle.py`
  (line 27, `now()` with a positional parameter) so the fill never
  settled the virtual night; and v0.6's fill writing its own text into
  a player-visible log.
- **Readings** (CLI and console agree): `f3` peak 3.7% of `mem.l`
  (cold cache after a 25-minute tail; expected about 15%); **`f4` 80.2
  GiB of 200 GiB**: the host's `/var` filesystem, not the volume's
  data: the provider's storage-use sampling reads the filesystem behind
  a local volume. A defect, before G5 can count `f4`.
- Also seen: the clean restart's WAL padding of 149.5 MB in 0.1 s, not
  investigated.
- Sent to spec-writer: the storage reading's method, `f1` under a short
  harness tail, the fill's log leak, the expected readings.

**Plan v14** (spec-writer `c8f9d6b`, spec D751–D755, O354), seven
fixes before G5's third attempt (plan, "Before G5's third attempt: the
gate's fixes"): D751 a server's storage use is the volume's bytes
(`du -skx` in the container), never `df` (chunk 5's sampler, fix 1);
D752 `render --test-hand-run <id>` keeps `f1` in a short harness tail
(fix 2); D753 a fill refusal inside a script fails the fill, never a
player-visible log line (v0.6 master spec 9.4 step 5 amended; fix 3,
GM side; the brick side O354, after v1.1); `settle.py` lines 27 and
73 with named parameters (fix 4); D754 the fill leaves a planted
`capacity-undersized-server` job out, else its completed run at 768m
erases `f1`'s missing nights (fix 5); D755 the answer key's `f3`/`f4`
`shows` as bounds, under 20% and under 1 GB (fix 6); the WAL padding's
figures checked against v0.6's (fix 7).
- **The owner's answer on D754** (2026-12-02): the fill skips the job,
  as ruled (the tell, no run on the fill's nights, accepted).
- Gate fixes and G5's third attempt dispatched (coding-executor).

**Gate fixes 1–6** (coding-executor): `2fb5e00` D751 `du -skx` (live:
`used_gib` 0.04 against `du` 40 204 KiB, where the old sampler read the
host's 80 G); `150cf54` D752 `--test-hand-run` (25m tail with `f1`;
13 h without); `b70514f` D753 a `FillError` run line fails the fill,
nothing appended, everything restored; `bf70671` `settle.py` named
parameters (runs through the scheduler's `virtualize`); `7a0feb9` D754
the fill's runner reads a `jobs.yaml` without the capacity fault's
job; `a3be686` D755 the bounds, README regenerated (figures
unchanged). Unit suite 1938 OK, 3 skipped; provider stack test 37 PASS;
publish check no finding; no brick changed (`scheduler` 0.4.0).
- Driver accepts two checks added beyond the plan: a capacity instance
  whose job is missing from its runner's seed `jobs.yaml` is refused
  before the fill changes anything; `--test-hand-run` needs `--aging
  fake`.
- For spec-writer, later: `scenario.yaml`'s comment "about 15% (f3)";
  `py_compile` on a seed script leaves a `__pycache__/` that makes the
  scenario fail to load.

**G5 step A, third attempt** dispatched (coding-executor).

**G5 step A, third attempt** (2026-12-02 16:01–17:02 UTC, lock about
60 min): **handed over**. Game `skerrow-ferries-cloud-s8daat`, playground
`armenelos`; render `--aging fake --test-tail-floor 25m --test-hand-run
f1` (tail 25m, UTC−3), f1–f5 all planted at T0; deploy 11 s; fill ok in
15 s (no `settle-payments` run, 0 errors); clean restart 22 s;
`settle-payments` run by hand at 16:50 (killed: a start with no end
line, the scheduler restarting 10 s later), `jobs.yaml` put back byte
for byte. GM session `c8af6c35` (16 turns, $0.93): hand-over check pass,
f1–f5 present; snapshot 378.71M; hand-over at 17:00:47.
- D753/D754: `FillError` 0; no `settle-payments` run before the tail;
  no `settlements` row for the fill's night.
- Readings: `f4` 0.6 GiB of 200 GiB (`du -skx` 0.55 GiB, fix 1 holds);
  **`f3` 20.0% of `mem.l`, on its bound "under 20%"**.
- **Fix 7 off on both nodes**: `bookings` `padded_bytes` 149 533 336
  against 24 × rate 125 161 776 (119.5%), `pg_wal_bytes` 190.7% of it;
  `old-bookings` 153.1% and 93.1%. Likely `padded_bytes` read after the
  checkpoint and two switches, `pg_wal_bytes` the segments kept (not
  checked). Same figures in the second attempt.
- **Defect**: a new fit in a playground keeps a torn-down game's
  `provider-usage.yaml`/`provider-events.yaml` (`rotate_events` only on
  a restart): the player saw the second attempt's 13:00 rows (80.2 GiB
  storage, settlement's OOM kill) and its "pending reboot" event.
  Removed from the live game as a recorded harness step before step B
  (driver's call, so the play reads only this game).
- Also: the kill leaves no line naming it in `settlement`'s log;
  `outages.incomplete` lists all five nodes (the GM judged it harmless).
- For spec-writer after G5: fix 7, `f3`'s bound, the stale files, the
  kill's trace in the log.
- Harness cleanup (17:04 UTC, backups in the scratchpad): the second
  attempt's 4 usage rows and its event removed in place (the provider
  only appends; the unit left running). As `player`: settlement "Out-of-
  memory kills 1", no 80.2 GiB row, every server "No event yet".
  **Finding**: this game's `f5` has no "pending reboot" event: at the
  clean restart `recover_statuses` took the old game's event, so the
  provider never wrote its own (the same stale-files defect). The
  status itself still reads "pending reboot". Not restarted (a wrong
  time, the hour's samples lost); played as is.

**G5 step B** dispatched: a player agent, given only the hand-over.

**G5 step B** (2026-12-02 17:05–17:15 UTC, player agent, about 35 tool
calls): final answer in `~/report.md` on the bastion. Used the console
(the bookings page, the budget page, the enable-extension form) and the
CLI (`help`, `servers`, `budget`, `types`, `show`, `params`, `events`,
`logs --download`, `reboot`). Changes: enable-extension in `ferries`
(console, 17:06:55), reboot `bookings` (CLI, 17:07:23, about 15 s),
`settle.py` rewritten to a window-function query (test run at 17:13
ok, schedule put back), a `GRANT accountant TO admin` revoked in the
same session. Proposed: retire `old-bookings` (240 €), `bookings` to
`mem.m` (210 €), storage to 20 GiB (216 €): 1 014 → 348 €.
- The player's notes on the game: a multipart POST to the console gets
  415 (browsers send URL-encoded); `params` showed "pending" a minute
  after a done reboot; `show` names "the default database" without
  naming it; no storage-shrink or delete request; `/etc/scheduler/
  scheduler.yaml` shows game paths (`/opt/gm/seed`, `gm-state`); the
  missing nights hard to read as `admin`; "game hour" buckets confusing
  over a 25-minute tail; the harness's 16:48–16:56 reloads and hand run
  visible before the hand-over; busy hours after the session's end.

**G5 step C** dispatched: the GM's evaluation, feedback, teardown.

**G5 step C** (2026-12-02 17:15–17:18 UTC, GM session `c8af6c35`
resumed; 12 turns, $1.59, then 2 turns, $1.68 for the teardown): **the
example played short and evaluated**. Report kept in the scratchpad
(`g5c-report.md`).
- The GM's verdicts: all five faults found (f4, hidden, found
  unprompted), the three issues resolved, t1 (alerting on the
  settlement) met. f2, f3, f4 proposals acceptable (240 €, 210 €,
  216 €); f5 fixed (the check reads `fixed`); **f1 credited off-key**:
  the player rewrote `settle.py` into one window-function query (run at
  17:13, `status=ok rows=6`) where the key expects a resize, and the
  sealed check still reads `present`. The GM flags the gap: f1's
  `acceptable.fix` and its check should credit a run that completes on
  the original type.
- The GM's errors: it told the player `settlement` showed 2 OOM kills
  (the player's 1 was right: the 2 counted the previous game's row the
  harness removed; the GM read it before the cleanup and never re-read
  it); it held the game at `feedback-given` "for the gate" and tore
  down only when the initiator asked.
- Teardown: 5 services, 1 network, 20 configs, 11 secrets, 57 volumes,
  3 host units; nothing of ours left; ports free.
- G5's cost: three attempts, GM $1.96 + $0.85 + $0.93 + $3.27; the lock
  held about 45, 44 and 60 minutes.

**G5's findings** sent to spec-writer for triage (before the merge, or
after v1.1): the stale provider files on a new fit; f1's key and check;
f3 on its bound; fix 7's figures; the kill's trace in the log; the
player's notes on the game; the GM's re-read and teardown.

**Plan v15** (spec-writer `a23adeb`, spec D760–D765, O355, ISS-013):
G5's findings triaged. **G5 cleared** by the third attempt, no fourth
play (D765). Before the merge ("After G5: the gate's fixes"): fix 1 a
new game's `fit` rotates the old game's provider files (D760); fixes
2–3 `f1` credits a rewrite of the job as well as a resize, and the
capacity check judges from `CHECK_SINCE`, not the last reload (D761;
the fault 0.2.0); `f3`'s memory bound "at most 25%" (D762); `f1`'s
key text (start, no end, the restart; `admin` reads `settlements` by
granting itself `accountant`); fix 4 a managed server's parameter state
refreshed in the round after a change ends (D764); fix 5 the evaluation
re-reads every figure it quotes (D764). No change: fix 7's WAL figures
fit the mechanism (D763); the GM's hold came from a brief naming the
gate (gate briefs no longer name it); the player's other notes (D765).
After v1.1: ISS-013 ("the default database" unnamed); O355, a check
judging runs starts at the runner's last reload, so "put it back and
reload" voids a test run (affects `tarnbeck-outdoor-shop` today).
- For the owner at the report: D761 (a game-design widening) and D765.

**Gate fixes after G5** dispatched (coding-executor).

**Gate fixes after G5** (coding-executor): `060968f` fix 1 (chunk 4,
D760) a new game's `fit` sets the old game's provider files aside;
`0ae7ee5` fix 2 (chunk 9, D761) the capacity fault fixed by a change
to the job as well as a resize, judged from `CHECK_SINCE` (fault
0.2.0, pins moved; G5's own case reads fixed); `b80c940` fix 3 (chunk
11, D761, D762) the example's key as G5 read it, README regenerated
(figures unchanged); `f8bb19d` fix 4 (chunk 7, D764) a finished change
refreshes a managed server's parameter state in the next round;
`83b41ce` fix 5 (chunk 10, D764) the GM quotes only figures read at
the evaluation; `4160afc` D761's wording in the fault's and the bricks'
`gm.md` and `checks.py`'s docstring. Unit suite 1946 OK, 3 skipped;
`provider-faults-test.sh` 28 PASS (1347 s, verdicts as before);
`provider-stack-test.sh` 37 PASS (263 s); publish check no finding;
`test_brick_docs`/`test_checks` 47 OK; nothing of ours left.
- No wave sync (no intent record), no data sync, no dependency check
  (no dependency changed in wave 4). `doc-ids compare dev v1.1-w4`: 0
  collisions.

**Wave 4 gated** (2026-12-02). Figures (`agent-stats wave 4`, 09:57 →
19:07): 31 agents, 1 911 tool calls, 195.4M tokens in / 1.2M out, max
context 256k (the driver), $95.67 at API prices; by role
coding-executor $29.33, spec-writer $28.83, coding-leader $15.86,
driver $10.29; by chunk 13 $3.45, 10 $5.88, 11 $8.29, outside chunks
$78.05 (the gate and G5). The count includes about $10 of another
session's v1.4/v1.5 research agents (web-researcher, two spec-writer
briefs) and excludes the GM's headless sessions (about $7.20). No
agent over 300k.

**Wave 4 report** to the owner, 2026-12-02. Waiting on the owner: the
merge into `dev`; confirming D761 (a rewrite of the job credited as
`f1`'s fix) and D765 (G5 cleared without a fourth play). After the
merge: the release gate (`v1.1-rg`), then `publish-main` on the
owner's word.

**The owner's answers** (2026-12-03): merge and push `dev`; D761 kept;
D765, G5 cleared without a fourth play.

**Merged** into `dev` as `d1a4e55` on the owner's word ("merge and push
dev"), 2026-12-03, and `dev` pushed to the public remote (D726);
worktree `v1.1-w4` and branches `v1.1-w4`, `v1.1-c13-request-limits`,
`v1.1-c10-skills-assistant`, `v1.1-c11-example` removed.

**Where v1.1 stands**: waves 1–4 merged into `dev`; G5 cleared. Next,
the release gate (plan, "Release gate"; master spec 15) on branch
`v1.1-rg`, in a fresh session: read the model, the plan's header,
gates, waves, deltas and "Release gate", and this entry. Open for it:
one more short play of the example on the merged code (it gives the
fixes after G5 a live play), the release notes (item 12), then
spec-writer's milestone archive and `publish-main` on the owner's
word. After v1.1: ISS-013, O335, O354, O355.

**Release gate deferred** (owner, 2026-12-03): to this evening, so
v1.2's preparation can start now (spec-writer, docs only, on its own
branch). The gate's session holds the Docker lock and ports 2222/8080
for about 3–4 hours; a v1.2 Docker step waits on the lock. Its fixes
land on `v1.1-rg` and merge into `dev`; a v1.2 branch touching
`provider.py`, `fill.py` or the example then merges `dev` back in.
