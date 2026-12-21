# Open questions

Every unresolved decision, with a stable ID. A question leaves this list
only when it is resolved and logged in [decisions.md](decisions.md); IDs
are never reused. Questions resolved by the close of v0.1 (O1, O3, O4,
O6–O9, O14, O15, O17–O19, O26–O28, O33–O37, O39–O44 and O55) are listed
in [archive/v0.1/open-questions-resolved.md](archive/v0.1/open-questions-resolved.md);
their IDs keep their meaning. Questions resolved by the close of v0.2
(O13, O50, O51 and O56–O77) are listed in
[archive/v0.2/open-questions-resolved.md](archive/v0.2/open-questions-resolved.md).
Questions resolved by the close of v0.3 (O45, O46, O78 and O81–O103) are
listed in
[archive/v0.3/open-questions-resolved.md](archive/v0.3/open-questions-resolved.md).
Questions resolved by the close of v0.4 (O104–O110, O115–O117, O119–O125,
O129, O131–O134, O140, O146 and O161–O163, and O111's v0.4 part) are
listed in
[archive/v0.4/open-questions-resolved.md](archive/v0.4/open-questions-resolved.md).
Questions resolved by the close of v0.5 (O47, O79, O80, O111's v0.5
part, O112–O114, O118, O126–O128, O137, O139, O144, O145, O147–O149,
O151–O156, O158, O164, O165, O168–O190, O192–O215, O217–O220,
O223–O227, O229, O235, O236, O239–O243, O247 and O250) are listed in
[archive/v0.5/open-questions-resolved.md](archive/v0.5/open-questions-resolved.md)
and mapped in [archive/v0.5/README.md](archive/v0.5/README.md#where-it-now-lives).
O166, O167, O191, O216, O221, O222, O228, O230, O233, O244, O245 and
O248 were reserved during v0.5 and never used. Questions resolved by
the close of v0.6 (O21, O22, O32, O135, O251, O260–O269, O271, O272,
O292, O294 and O295) are listed in
[archive/v0.6/open-questions-resolved.md](archive/v0.6/open-questions-resolved.md)
and mapped in [archive/v0.6/README.md](archive/v0.6/README.md#where-it-now-lives).
O273, O293, O296 and O297 were never used (O296 and O297 reserved
during v0.6's build).
Questions resolved by the close of v0.7 (O274–O291, O299, O300–O302
and O304) are listed in
[archive/v0.7/open-questions-resolved.md](archive/v0.7/open-questions-resolved.md)
and mapped in [archive/v0.7/README.md](archive/v0.7/README.md#where-it-now-lives).
O303 and O313 were never used (O313 reserved on 2026-11-22).
Take the next number from `doc-ids`; no ID is reused.

v0.5 retargeted its questions on 2026-10-31 (D233): O53 and O54 to
later, version not set (D237); O21 and O135 to v0.6; O24 and O25 to
v1.0+ (D248).

v0.7's release gate passed on 2026-11-21 (D612–D615); how its questions
were raised and closed is archived with them. Still open: O298,
raised in v0.6's wave 4 and ruled at its G11 (D601), until a build
touching the clinic loads pgaudit; and O305, OpenCode's live rerun,
raised by the release gate's deferral (D614), closed on 2026-12-07 with
v1.0's gating list (D838).

O11 (which engine versions first; how upgrade scenarios fit the budget)
was resolved on 2026-11-24 by D645 and D650, on branch `v1.2-spec`:
PostgreSQL 13 first, in v1.2, its footprint in the
[v1.2 master spec](versions/v1.2/master-spec.md) 5.5. D630 was reserved
on that branch and never used. O326–O328, raised when v1.2 was
consolidated, were closed the same day by D671–D673. MySQL is later,
version not set. v1.2's build plan comes after v1.0's release, and
v1.1 builds first. Provider moves are to be discussed at v1.3 (D677).
They stay below as closed entries until v1.2 is archived.

Priority: **next** = shapes everything else, ask first; **soon** = needed
for the next version (v0.1 until it closed, with none left open);
**later** = can wait for v1.0 or beyond.

## Project and scope

- **O2** (later) — Scripts versus agent judgment beyond v0.1. What the GM
  must be told and what it fills in is settled (D16); v0.1's split is
  settled (D33). Still open for generated scenarios: which further steps
  (fault choice, story, solvability probe) become scripts. Refs:
  [scenario-lifecycle.md](scenario-lifecycle.md).
- **O5** (later) — ATD was removed. Is any lighter record of intent wanted
  beyond `specs/` and the bricks' GM-facing documentation, or is that
  enough?
- **O16** (later) — Confirm the vocabulary table. Refs:
  [concept.md](concept.md).

## Platform

- **O10** (later, research) — Mostly answered in
  [platform.md](platform.md). Still unverified: numeric-only uid/gid in
  config mounts, SSH
  Docker contexts into Windows or macOS machines. To test when v0.1 is
  built.
- **O12** (later) — Are network-level faults (segmentation, routing-mesh
  exposure) in scope? And the network layout itself (management network,
  zones, dual-homed nodes). v0.2 has one network and no network faults
  (D83). Separate networks for third parties wait here: v0.5 keeps one
  network, a third party's back end closed by its own access rules
  (D275). Refs: [platform.md](platform.md),
  [versions/v0.5/third-parties.md](versions/v0.5/third-parties.md).

## Faults and aging

- **O20** (later) — Confirm the reading of D28: no project-wide mandatory
  machine check (no common brick lint, no schema check in the format skill),
  only the checks each brick ships. And confirm the solvability probe as a
  gate for generated scenarios, run after aging and before hand-over. As
  built in v0.1, the scripts already check every scenario, and the bricks
  and faults it uses, against the templates when they load it
  (`tools/gm/model.py`), a project-wide check the reading did not foresee,
  while the format skill says there is no schema-check script. Refs:
  [bricks-and-faults.md](bricks-and-faults.md), [formats.md](formats.md)
  "Enforcement".
- **O232** (later, version not set; D397) — A snapshot and restore of
  the whole game as a feature of the game itself: the owner, 2026-11-04,
  "ability to take snapshot and restore the full game at a given point
  [...] I'd love for the game to keep track of the game time and stay
  set on it", and, for now, "Full game snapshot/restoration without
  interruption of service as seen through the game will have to wait".
  The known constraint: containers share the host's clock, so the game
  cannot hold a clock of its own; a restore at a later wall-clock time
  shows as a gap in the data unless the restored data's timestamps are
  shifted forward ("age once, restore many"). Open: when, how game time
  is kept and shown, whether timestamps are shifted at restore, and how
  it meets the aging (O22) and the restart already in v1.0 gating.
  Today's restore (the hand-over snapshot, a player-confirmed restart)
  is D397's. Refs: [versions/README.md](versions/README.md#v10-gating);
  [versions/v0.5/master-spec.md](versions/v0.5/master-spec.md) 15.
- **O23** (later) — Difficulty is a fault count, each fault worth 1 (easy
  5, normal 10, hard 20; D120), read for v0.3 as the number of fault
  instances, the levels being targets (D134). Ruled for the clinic's
  scenario (D290): ten faults at most, one dramatic and noticed by the
  customer, two on the verge of becoming problematic, the rest
  optimisations and minor frictions; an issue may be a false alarm.
  Still open beyond the clinic: whether that severity mix becomes the
  general rule, how many faults issues cover, and the mix of families.
  Refs: [bricks-and-faults.md](bricks-and-faults.md),
  [versions/v0.5/README.md](versions/v0.5/README.md#in-scope).
- **O24** (later, v1.0+; D248) — Seed variation (names, values) per deployment of a
  scenario? Probably moot after D8; kept until the owner says so.
- **O25** (later, v1.0+; D248) — Scenario-only bricks and faults may live in the
  scenario's folder (D24). Can they be promoted into the catalog, and
  through which review? From v0.4 the question is mostly about purposes
  (D190): a purpose built for one scenario, its jobs, invariants and
  faults, promoted into the catalog, rather than a transformer brick.
  Refs: [versions/v0.4/README.md](versions/v0.4/README.md).

## Game and feedback

- **O29** (later) — Brief format: free text in the GM session, or a
  structured file (YAML?) with the optional items of D16 (topology sketch,
  story, data schema, required incidents, freedom given to the GM,
  difficulty, length)? Refs: [formats.md](formats.md)
  (`brief.md`).
- **O30** (later) — How long may design, deployment and probes take
  before a class? Aging alone takes at least eight hours, as long as the
  scenario declares (D114, D150), so it starts that long before the class
  at the latest; playgrounds that cannot stay up that long wait for a
  later version (D125).
- **O31** (later) — Are player actions on nodes recorded (shell history,
  audit trail) to help the GM's feedback?
- **O38** (later) — Is the feedback written to a file (the teacher is out
  of the game by then)? A scoring system is post-v1.0, unless research
  finds one quick to implement (D120). Refs:
  [scenario-lifecycle.md](scenario-lifecycle.md).
- **O231** (later, version not set; D395) — The starter pack hands the
  players the customer's own credentials with each partner (D365). DBAs
  are not security advisors, but they may find a company's integration
  credentials in a handout odd and report it; the owner, 2026-11-04:
  "we may need to rectify it at some point", the game keeping some
  distance from ground truth. Until then such a report is a plausible,
  reasonable finding, not a misreading. Open: whether to rectify (the
  credentials obtained another way, or kept and named a known
  practice), and how the feedback receives the report meanwhile. Refs:
  [versions/v0.5/access-model.md](versions/v0.5/access-model.md) 3, 6,
  13; [versions/v0.5/master-spec.md](versions/v0.5/master-spec.md) 10.2.

## v0.4: data governance

Raised when the owner added a first cut of data governance to v0.4 on
2026-10-28 (D191); its questions closed by v0.4's close are archived
([archive/v0.4/open-questions-resolved.md](archive/v0.4/open-questions-resolved.md)).
O136, raised by D230, waits for a later version.

- **O136** (later, with the open `SECURITY DEFINER` candidate fault) —
  G3 judges a definer procedure by its owner (D230). Should it also
  weigh who may execute it, so a procedure owned by an allowed reader
  but executable by `PUBLIC` or a disallowed role is a path? No v0.4
  fault turns on it. Refs:
  [versions/v0.4/master-spec.md](versions/v0.4/master-spec.md) 11.6, 22.

## v0.5: carried forward

Raised during v0.5's build and release gate and still open at its close
(2026-11-14); v0.5's resolved questions are archived
([archive/v0.5/open-questions-resolved.md](archive/v0.5/open-questions-resolved.md)).
O249 and O251 were raised at wave 5's gate, O251 placed in v0.6 by the
owner; O269 and O270 were raised by G13 and placed at v0.5's close
(D476). O251 and O269 were built in v0.6 and closed at its archive
(D602).

- **O249** (later, before the clinic is first played; v1.0 gating's
  list, which named it, dropped by D838;
  raised by D467) — The partner stubs' reference counters: the
  authority's `AMU<year>-NNNN` and the head office's `HO<YYYYMM>-NNNN`
  count the stub's own rows (`count(*) + 1`), empty at the load, so the
  first live reference restarts at 0001 after the series the purposes'
  histories plant on the customer's side (chunk 35, D451). No repeat
  (the year or month is in the reference), but a player may read the
  count not continuing as a fault. Proposed: each stub's `data.sql`
  seeds its rows (or an offset) to continue the planted series, from the
  history's own `load_epoch` derivation, a test reading the first live
  reference. Refs: `purposes/vet-antimicrobial-use/` and
  `purposes/vet-head-office-figures/` (`material/receiver/`);
  [build plan](archive/v0.5/build-plan.md) release gate item 12.
- **O270** (later, before the clinic is first played; v1.0 gating's
  list, which named it, dropped by D838; raised by G13's finding 4,
  filed as ISS-002; D476) — The whole clinic's `load-data` takes about
  28 minutes (1671 s and 1652 s at G13), about 17 of them `partners-db`
  at its 0.5 CPU limit building vet-lab's partners' orders; meanwhile
  cold storage answered 503 to lab's `vault-post` 66 times before T0,
  so lab's `pg_stat_archiver` shows failures at the hand-over that no
  fault explains. A v0.5 known limit. To settle before the clinic is
  first played: raise `partners-db`'s CPU during the load, compute the
  orders once, or have cold storage answer during the load; and what
  the GM's notes say until then. Refs:
  `issues/ISS-002_20261114_clinic_load_slow_vault_503.md`;
  [versions/README.md](versions/README.md#v10-gating).


## v0.6: game content found in wave 4

Findings of chunk 17c about game content that predates v0.6, routed at
G10.4 (D597); no content changed. Both ruled by the owner at G11 on
2026-11-20, as recommended (D601); O299 was done at v0.7's release gate
(D613) and is archived with v0.7's questions; O298 stays open until done.

- **O298** (later, before the clinic is next played; raised at G10.4
  from chunk 17c; **ruled**, D601, as recommended; open until a build
  touching the clinic loads pgaudit) — The clinic's pgaudit is described but never
  loaded. `vet-lab`'s and `vet-portal`'s `policy.md` (and their domain
  notes) tell the players pgaudit logs `write, ddl, role` with its
  parameters off on `lab` and `portal`, but no played scenario's or
  fixture's seed `shared_preload_libraries` loads pgaudit (only
  `postgres`' stack-test seeds and `fixture-composed` do): the
  aldermoor-centre seeds preload `pg_stat_statements,pg_cron`. So the
  traps T2 and T251 (pgaudit's parameters turned on) can't bite as
  built (neither is in the clinic's selection today), and a player who
  checks the policy against the server finds an unlisted breach no
  answer-key item explains. Default (proposed): load pgaudit in `lab`'s
  and `portal`'s seeds with the policy's settings, the overview, the
  register and the scenario document regenerated, in a build that
  touches the clinic (v0.7 or the clinic's fake aging); the alternative
  is rewording both policies to pgaudit off and dropping T2 and T251.
  Refs: [build plan](archive/v0.6/build-plan.md) chunk 17c; wave log
  "Chunk 17c — merged"; [vet-portal domain](versions/v0.5/vet-portal-domain.md) T251.
  Ruled so: pgaudit loaded in `lab`'s and `portal`'s seeds with the
  policy's settings, in a later build touching the clinic (v0.7 or the
  clinic's fake aging), before it is next played; it now needs that
  build.

## v0.5: scope, the domain procedure, post-mortems

Raised on 2026-10-31, when the owner centred v0.5 on domain definition
and the clinic (D233), asked for a procedure for defining a domain
(D235) and began a post-mortem collection (D234). O139, approving the
rest of the procedure, closed by D260.

- **O138** (later, version not set) — Binding post-mortems to the game
  (D234). Settled (D251): the binding comes in a later version; the
  handout is given after the final answer, keeping no reveals before it
  ([gm-stance.md](gm-stance.md)), and it summarises its source and links
  to it rather than copying it. Still open: which version; how a fault
  or a scenario cites an entry (a field of `fault.yaml`, the answer
  key); the handout's form; how close a replication must stay to the
  real failure when the stack differs. Refs:
  [versions/v0.5/README.md](versions/v0.5/README.md#the-post-mortem-collection-d234).

## v0.7: carried forward

Raised at v0.7's release gate and still open at its close (2026-11-22);
v0.7's resolved questions, the game assistant's among them, are archived
([archive/v0.7/open-questions-resolved.md](archive/v0.7/open-questions-resolved.md)).

- **O305** (**closed**, D838: dropped with v1.0's gating list, no gate
  owes it; was: later, at v1.1's release gate, v1.0's gating carried there
  by D674, or as soon as a live OpenCode model is
  available; raised by D614) — OpenCode's live rerun, deferred from
  v0.7's release gate: 7.7 in OpenCode on a live model (the assistant's
  skills, the GM's refusal of a skill not its own, `CLAUDE.md` loaded
  unasked, memory across sessions), and 6.11's refusals after a real
  agent switch in a running OpenCode session (G6's c3; chunk 8a's risk
  that the GM's refusal rests on the model noticing the other's work).
  G6's OpenCode answers came from a recording stand-in; the default
  provider, LLMWard, was down and no other enabled. Default (proposed):
  a v1.0 gating item, run earlier if a live model is set up; a finding
  then takes 7.7's consequence in the version that runs it. Refs:
  [versions/v0.7/master-spec.md](versions/v0.7/master-spec.md#77-the-empirical-check)
  7.7, 11 item 4, 16; [versions/README.md](versions/README.md#v10-gating).

## v1.0 gating: the junior week

Raised by D621 (2026-11-22) for the week of 2026-11-23; each is the
owner's, and none blocks the week's games, which are the GM's. O307,
O308 and O309 were ruled the same day (D624, D623, D622). v1.0 was
released on 2026-11-24 without a gate (D674): the week's evidence is
judged against v1.1's release gate, and "v1.0's gate" below reads as
that gate. The gating list was dropped on 2026-12-07 (D838), and with
it the week's judgement: the four entries below are **closed** by it,
each being only about that gating. Kept here, as written, until v1.0
is archived.

- **O306** (**closed**, D838; raised by D621) —
  D311 sets the stance check-list's form as a GM session played with
  verifier agents as `player`. Do junior DBAs as players, plus the
  owner's deliberate requests, stand in for the verifier agents on the
  rows the week reaches? Default (proposed): yes for those rows; the
  rows not reached go to a separate session, with verifier agents.
  Refs: [gating-junior-week.md](versions/v1.0/gating-junior-week.md#41-item-by-item)
  item 1.
- **O310** (**closed**, D838; raised by D621) — May the owner ask
  the players, after Friday's game and never before, for their report
  copies, their assistant transcripts, and one question ("did anything
  about the systems' history look odd to you?")? Default (proposed):
  yes, voluntary, after Friday only; without the transcripts row 1.22
  rests on the GM's side alone. Refs:
  [gating-junior-week.md](versions/v1.0/gating-junior-week.md#3-evidence-what-is-kept-and-where)
  3.
- **O311** (**closed**, D838: no gate owes an aged run; raised by D621)
  — Does the week's four real agings count as v1.0's aged run (D193),
  now the aged run of v1.1's gate, if it has one? Default
  (proposed): decided with v1.0's gate, the week's figures as its
  input. Refs:
  [gating-junior-week.md](versions/v1.0/gating-junior-week.md#7-beyond-the-list-what-the-week-also-shows)
  7.
- **O312** (**closed**, D838; raised by D621) — Ask
  for a confirmed restart on Friday, to exercise the restore of a
  hand-over snapshot with a standby (D397) on a non-clinic scenario? It
  costs the players game time. Default (proposed): no; a separate
  session. Refs:
  [gating-junior-week.md](versions/v1.0/gating-junior-week.md#41-item-by-item)
  item 5.

## v1.0: the bastion's open access (closed)

Raised at v1.0's release (D674) by the bastion's open access (D675).
Kept here, as written, until v1.0 is archived.

- **O329** (**closed**, D686; raised by D675) — With
  no password, anyone who reaches the bastion's two ports acts as a
  `player`, the `dba` password and Grafana's login one page away on the
  home: before the hand-over too (the bastion is up from deployment,
  through the aging, a fake game's fill and plantings included), and
  from whatever network reaches the host. The owner ruled the access
  open ("ONLY about the bastion access"); whether this reach is
  accepted as is was not asked. Default (proposed): accepted on the
  trust line (D13), a known gap of the access in force at v1.0; the
  ports' reach is the playground's network, never published beyond it.
  Refs: [versions/v1.0/README.md](versions/v1.0/README.md#access-at-the-release);
  [planes-and-access.md](planes-and-access.md#credentials-and-the-way-in-d31).

## v1.1: Fogbank Cloud (all closed)

Raised by D625 (2026-11-24) when Fogbank Cloud was placed in v1.0;
O130 closed there. On 2026-11-24 the owner accepted every default
("ok for all"): each entry below is **closed** by the decision named
on it, and stated as fact in the [v1.1 master spec](versions/v1.1/master-spec.md).
Fogbank Cloud became v1.1, its own version (D643). Kept here, as
written, until v1.1 is archived.

- **O314** (**closed**, D631; raised by D628) — The types' names
  and wording. Default (proposed): families `std` (1 GiB per CPU) and
  `mem` (2 GiB per CPU); sizes `s`, `m`, `l`, `xl`, `2xl`; written
  `std.m` in `scenario.yaml` and the CLI, and "Standard, size M: 0.5
  vCPU, 512 MiB" in the console. Refs:
  [fogbank-cloud.md](versions/v1.1/fogbank-cloud.md) 4.
- **O315** (**closed**, D632; raised by D629) — The price list and
  the scoring of cost findings. Default (proposed):
  - `std` 15 doubling to 240 a month; `mem` 20 to 160; managed ×1.75;
    storage 0.40 per GiB allocated;
  - a per-scenario `price_scale`;
  - each planted waste at about 10 to 30% of a month's bill;
  - a cost finding accepted with a target and a saving within ±25% of
    the answer key's `saving`.

  Refs: [fogbank-console.md](versions/v1.1/fogbank-console.md) 4, 7.
- **O316** (**closed**, D633; raised by D629) — The billing period.
  Default (proposed): the calendar month in game time that holds the
  hand-over (`provider.period_start` may move it); spend before the
  hand-over computed from the scenario's types; the bill computed,
  never sampled. Refs:
  [fogbank-console.md](versions/v1.1/fogbank-console.md) 4.
- **O317** (**closed**, D634; raised by D629) — Advice on the
  budget page. Default (proposed): none in v1.0, only the data side by
  side; an advisor tab could later be a difficulty setting. Refs:
  [fogbank-console.md](versions/v1.1/fogbank-console.md) 5.
- **O318** (**closed**, D635; raised by D629) — The use history in
  a fake-aged game. Default (proposed): the pages say "use since <the
  tail's start>"; a forged summary from the fake-aging model is later.
  Refs: [fogbank-cloud.md](versions/v1.1/fogbank-cloud.md) 9.
- **O319** (**closed**, D636; raised by D625) — The console's forms
  in v1.0 beside the CLI. Default (proposed): yes, both in v1.0, the
  CLI built first, both writing one request spool on the bastion that
  the provider pulls. Refs:
  [fogbank-console.md](versions/v1.1/fogbank-console.md) 2, 3.
- **O320** (**closed**, D637; raised by D625) — Which nodes are
  servers, and zones. Default (proposed):
  - opt-in per scenario (a scenario without `provider:` plays as v0.7);
  - never the bastion nor a third party's node;
  - `report-only` servers read-only;
  - each host a zone, and a resize never moves a server.

  Refs: [fogbank-cloud.md](versions/v1.1/fogbank-cloud.md) 5, 7.
- **O321** (**closed**, D638; raised by D625) — Resize timing and
  downtime. Default (proposed): apply-now only, with no maintenance
  window (the parameter set's pending reboot is v1.0's one pending
  state); downtime a player causes is not penalised by itself, and an
  unannounced restart of a primary under load is noted in the feedback.
  Refs: [fogbank-cloud.md](versions/v1.1/fogbank-cloud.md) 6;
  [fogbank-console.md](versions/v1.1/fogbank-console.md) 7.
- **O322** (**closed**, D639; raised by D626) — The managed
  database's details. Default (proposed):
  - the master user is named `admin`;
  - the user-settable allowlist is the "what and when to log",
    `deadlock_timeout`, `track_io_timing`, `temp_file_limit`,
    `session_replication_role` and `lc_messages`;
  - the modifiable list and the never-modifiable list are as drafted;
  - extensions beyond the trusted ones come through "enable extension",
    from `pg_stat_statements`, `pg_cron` (after a re-test under the
    master user), `pgaudit`, `pg_buffercache`, `pgstattuple` and
    `pg_prewarm`;
  - logs are downloaded to the bastion, where pgBadger runs;
  - no customer `pg_hba` in v1.0.

  Refs: [fogbank-managed-db.md](versions/v1.1/fogbank-managed-db.md)
  2 to 5.
- **O323** (**closed**, D640; raised by D629) — The use figures'
  source. Default (proposed): the provider samples each server's
  cgroup every minute from deployment, for the console and the budget
  page only; adding the same figures to the customer's Grafana on `vm`
  servers comes later. Refs:
  [fogbank-cloud.md](versions/v1.1/fogbank-cloud.md) 9.
- **O324** (**closed**, D641; raised by D628) — What stays out of
  v1.0. Default (proposed): the `burst` family and credits; a storage
  cap and I/O classes (research P6: possible, at a host-level cost);
  maintenance windows; systemd timers (research P4); creating,
  deleting, stopping or snapshotting servers; networking (D482). Each
  enters later with the fault that needs it. Refs:
  [fogbank-cloud.md](versions/v1.1/fogbank-cloud.md) 1, 4.
- **O325** (**closed**, D642; raised by D625) — The game assistant
  and the words. Default (proposed): the assistant runs the CLI's read
  verbs and never a write verb; a Fogbank node is a "server" (never an
  "instance"). Refs:
  [fogbank-console.md](versions/v1.1/fogbank-console.md) 8, 9.

## v1.1: the build

- **O330** (**closed**, D694; v1.1, raised 2026-11-24 from chunk 3's
  findings; the proposed default taken) — Fake
  aging on a `managed-db` server. The fill sets
  `autovacuum_naptime` with `ALTER SYSTEM` on every primary `postgres`
  node (v0.6 fix 7, `fill.py`), and restores it the same way; with
  `allow_alter_system = off` (7.4) a managed server refuses it, to
  `postgres` too, so the example's fake-aged deploy (G5) fails there.
  The deploy's hold is clear while `pg_cron` is off and archiving is
  the provider's. Default (proposed): on a managed server the fill
  writes the setting as a GM-marked line of the provider's include,
  through `managed.py`'s writer, and its restore removes it before the
  hand-over, never shown as the parameter set; placed in chunk 7.
  Alternative: skip fix 7 there, recorded as not applied. Refs:
  [build plan](versions/v1.1/build-plan.md) G6.
- **O331** (**closed**, D712; v1.1, raised 2026-11-26 from wave 2's
  notes, D705, D708; ruled as a console request, `params` of one
  setting as `set-param`) — The GM's requests on
  the players' screens. The console and `fogbank events` list every
  event of the current file, from deployment, and print a request's
  origin. A change the GM plants during aging with `gmctl provider
  apply` or `params` (6.2, 6.11; access model 5) therefore shows after
  the hand-over as `resize type <t> (origin gm)`, naming the game
  master beside the planted fault. Default (proposed): keep the event,
  realistic history and a fair clue, but show no origin on a `gm`
  request, as a change made in the account; in chunk 8, `Fogbank.pm`
  (chunk 6's) added to its files. Alternatives: hide `gm` requests and
  their status events from the players' views; or plant only through
  the scenario's fields at render (10.3), the access model's row
  narrowed to the tests. Refs:
  [master spec](versions/v1.1/master-spec.md#611-how-the-gm-sets-it-up-and-runs-it)
  6.11; [build plan](versions/v1.1/build-plan.md) chunks 8, 10.
- **O335** (after v1.1, raised 2026-12-02 from chunk 11, D731) — A
  managed server's knob envelope and its type. The envelope (the
  brick's, sized for its default footprint: `shared_buffers` at most
  256MB) bounds what a scenario plants and what a player sets, but a
  resize writes a formula's value for the new type unchecked against it
  (`{memory}/8` at `mem.xl` is 512MB), and a player cannot type that
  value by hand. Default (proposed): on a `managed-db` server the
  memory knobs' envelope scales with the type's memory (the brick's at
  its default footprint), as a cloud's parameter limits do. Alternative:
  hold a resize's formulas to the envelope and refuse past it. No v1.1
  scenario is affected. Refs: [v1.1 master spec](versions/v1.1/master-spec.md#68-what-a-resize-does) 6.8.
- **O354** (**closed**, D773; after v1.1, raised 2026-12-02 from G5,
  D753; the proposed default taken, built in v1.2's chunk 3) — The
  scheduler's side of D753. Its `scripts.call` catches the fill's own
  `FillError` as the script's failure and logs it; v1.1 fails the fill
  GM-side from that log line, so the brick keeps 0.4.0. Default
  (proposed): at `scheduler`'s next version the fill re-raises its own
  refusal, so the line is never written. That version is v1.2's 0.5.0
  (chunk 3; its gate G6, for the owner). Refs:
  [v1.2 build plan](versions/v1.2/build-plan.md#gates) G6;
  [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging) 6.9.
- **O355** (after v1.1, raised 2026-12-02 from G5, D761) — The put-back
  reload and checks judging runs. The starter packs say to move a job's
  time, reload, see it run, then put it back and reload; v0.4's judged
  moment (12.1) is raised to the runner's last reload, so that test run
  never counts and a nightly job's fix reads too soon, undetermined at
  the final answer (`tarnbeck-outdoor-shop`'s purpose faults; v1.1's
  capacity check opts out, D761). Default (proposed): raise the moment
  to the last reload that changed the job's query or script (the
  `loaded` file's digests), not one that only moved its time. Refs:
  [v0.4 master spec](versions/v0.4/master-spec.md) 12.1.

## v1.2: the build

- **O356** (v1.2, raised 2026-12-03 at wave 1's preflight, D777) — A
  held job's due runs (`pause-jobs`, the cutover's Freeze): skipped, or
  run once at release? Default (proposed, built by chunk 3): skipped,
  never caught up, as cron would; a nightly report held past its hour
  then misses that night. Refs:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#62-the-operations) §6.2.
- **O357** (v1.2, raised 2026-12-03 at wave 1's preflight, D777) — A
  job due during a maintenance: skipped, or run and failing as calls
  do? Default (proposed, built by chunk 3): skipped, `reason=maintenance`.
  Refs: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#62-the-operations) §6.2.
- **O358** (v1.2, raised 2026-12-03 at wave 1's preflight, D776) — May
  players read a release folder on the scheduler node before it is
  deployed? Default (proposed): no, it is the application team's; once
  deployed it is the repository they read. Reading it early would let
  players catch "the release still writes an old column" (trap
  catalogue 2) before Start. Refs:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#52-release-folders) §5.2.
- **O359** (v1.2, raised 2026-12-03 after chunk 1, owner's wording) —
  The `cutover`'s player-visible texts chunk 1 wrote, no document giving
  them: the confirm texts of Stop ("The application stops taking writes
  now, until you start it again. Continue?"), Start ("The application
  starts on `<target>` now. Continue?") and Roll back ("The application
  goes back to `<source>` now. Continue?"); every button's `running`,
  `done`, `failed` texts; the generic ones ("In progress since {time}",
  "Done at {time}", "Failed at {time}"); and Start's and Roll back's
  descriptions naming the labels for "the migrated database" and "the
  old database". Default (proposed): keep them as built; a change is
  an edit of `panelspec.py`, before chunk 7's page. Refs:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#35-the-cutover-templates-expansion) §3.5.
- **O360** (v1.2, raised 2026-12-03 after chunk 1) — An issue answered
  by a change (or a plan-only `propose`): are its covered traps checked
  against their faults' resolution kinds, and is one covering nothing a
  false alarm? As built: neither, the change being the answer, and
  master spec 7.1's "zero or more" traps. Default (proposed): keep.
  Refs: [panel-interfaces.md](versions/v1.2/panel-interfaces.md#4-the-answer-keys-panel-and-changes-as-loaded-chunk-1) §4.
- **O361** (v1.2, raised 2026-12-03 after chunk 1) — A `cutover` given
  a `new` release without a `legacy`: Roll back then leaves the new
  release deployed against the source. Default (proposed): the loader
  refuses `new` without `legacy`. Refs:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#35-the-cutover-templates-expansion) §3.5.
- **O362** (v1.2, raised 2026-12-03 after chunk 3, D784) — Master spec
  6.4 says a maintenance stops "the applications' calls"; as built it
  gates stream calls only, so a scheduled job already running at
  `maintenance-on` (a nightly batch) keeps writing, to the old node
  until the repoint, inside the planned outage. Default (proposed): keep
  as built (a migration job must run in the window), and the missions'
  stories (chunks 14 to 16) schedule no writing job across the window,
  or name it as a trap. Refs:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#64-the-log) §6.4.
- **O363** (v1.2, raised 2026-12-03 after chunk 3, D786) — The measured
  downtime counts whole seconds touched, from about 1.5 s above the
  outage's length to about 2 s below it live (D810). Judged against a
  budget with no tolerance, a play a second under the budget can read
  over it, and one a second over can read within. Default (proposed): no
  tolerance; budgets and best figures are stated in this count, the
  best figures measured with it (chunk 12, G5), and the feedback says
  the figure is whole seconds touched. Refs:
  [master spec](versions/v1.2/master-spec.md#74-downtime-the-objective-measured) 7.4.
- **O364** (v1.2, raised 2026-12-03 at wave 2's preflight, capture W2)
  — A scheduled release falling due while its app is frozen: master
  spec 7.5 says a freeze "holds" it, not whether it lands at the
  unfreeze or never. Default (proposed, built by chunk 5): held, then
  deployed at the first round after the unfreeze, as a real team
  reschedules a release; a mission that closes its change may then
  meet the release. Alternative: skipped for good, as a held job's runs
  are (O356). Refs:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#105-scheduled-handouts-and-releases) §10.5.

## v1.1 + v1.2: the joint release test's findings

Raised on 2026-12-06 from the joint release test (build plan
[release gate](versions/v1.2/build-plan.md#release-gate)); each
points to its entry in the
[wave log](versions/v1.2/wave-log.md#release-test-started-2026-12-05-0800-utc).
O373 was the owner's, closed after the release by D839; O374 to O379
are for a later version, none holding the release.

- **O373** (**closed**, D839: option (a), the window from the planned
  hand-over, else the first; raised 2026-12-06 from game B) — A
  change's window counts from the actual first hand-over (D778,
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#153-the-downtime-measure)
  §15.3, §15.4), as the panel does, but brackwater's player texts give
  it as clock times. Game B was handed over 1 min 47 s late, so an
  outage the players kept to the story's 14:30 read `in_window: false`
  (the GM did not penalise). Only `brackwater-cycles-upgrade` gives
  clock times. Options: (a) count the window from the planned
  hand-over (recommended by the release test); (b) no clock times in
  player texts; (c) a tolerance. Refs: wave log, "Release test step 4:
  game B played".
- **O374** (later; raised 2026-12-06 from replay 1) —
  `kilnworth-playhouse-standby`'s shop: `bookings.create` takes one seat
  from a random other performance, and `days.close` totals the UTC day,
  neither in the answer key (the player reported both). Default
  (proposed): fix both in the scenario's domain code; the alternative is
  to keep them as designed faults, in the answer key. Refs: wave log,
  "Release test step 5: the short replays".
- **O375** (later; raised 2026-12-06 from replay 2) —
  `wrayholme-allotments-migration`'s mapping v2 phone rule is looser
  than the GM's reference SQL: 30 free-text phones are arguable either
  way, and `rows-match` failed on `members.phone`. Default (proposed):
  align the mapping's wording and the reference SQL on one rule. Refs:
  wave log, "Release test step 5: the short replays".
- **O376** (later; raised 2026-12-06 from the replays) — Swarm's VIP and
  load-balancer source addresses appear in what players read (logs,
  `pg_stat_activity`) with nothing explaining them. Default (proposed):
  a line in the players' generic documentation or the network overview
  naming them. Refs: wave log, "Release test step 5: the short replays".
- **O377** (later; raised 2026-12-06 from game A) — The bastion keeps
  no web access log, so the GM can't tell which console pages the
  players opened (no stated behaviour broken). Default (proposed): an
  access log on the bastion's web front, readable by the GM only. Refs:
  wave log, "Release test step 4: game A played".
- **O378** (later; raised 2026-12-06 from game A's setup) — The
  headless GM left a background job holding the docker lock, so its
  `claude -p` run never returned; it did not recur once the GM was told
  not to. Default (proposed): the GM's setup skill says no background
  job outlives a step that holds the lock. Refs: wave log, "Release
  test step 4: game A played".
- **O379** (later; raised 2026-12-06 from game A) — The GM's temporary
  copy of the scenario (`/tmp/v12test-game.*`, answer key inside, mode
  700) was left on the host after teardown. Default (proposed): teardown
  (or the GM's skill) removes any temporary copy it made. Refs: wave
  log, "Release test step 5: the short replays".

## v1.2: closed, kept until v1.2 is archived

Raised when v1.2 was consolidated (D656) and closed the same day; kept
here as closed entries, as v0.7 kept O299, until v1.2's archive.

- **O326** (closed by D671; placed by D677) — Provider moves in v1.2?
  Out until the fictional cloud exists. That condition is met by v1.1,
  Fogbank Cloud (branch `v1.1-fogbank-spec`), and the owner placed
  provider moves for discussion at v1.3. Refs:
  [versions/v1.2/README.md](versions/v1.2/README.md#questions-raised-and-closed-in-v12).
- **O327** (closed by D672) — MySQL in v1.2? A later version, not set;
  its migration-tool prototype may run earlier as research.
- **O328** (closed by D673) — When does v1.2's build start? After the
  master spec's approval and v1.0's release. v1.0 is released, and v1.1
  builds first. The plan waits for the owner's word on timing.

## v1.3: provider moves

Raised when v1.3 was opened (D840); kept here as closed entries until
v1.3 is archived.

- **O380** (**closed**, D853: connections yes, commands on an open
  logical walsender no, mitigated and judged; raised 2026-12-08 from the
  owner's ruling on PM-Q5, D844) — Can a managed server's
  `pg_hba.conf` let a logical walsender in while keeping physical
  replication and base backups out, on the `postgres` brick's managed
  mode? A prototype on PostgreSQL 19 answers it before the master
  spec's approval. Refs:
  [v1.3 master spec](versions/v1.3/master-spec.md#64-the-physical-path-that-remains-detected-judged-not-blocked) 6.4.

## v1.4: PL/pgSQL (approved)

- **O336** (closed by D886–D888 and D756–D758; raised by D734) — v1.4's scope and
  shape: PL-Q4 to PL-Q9 (the players' tools, where the code lives, the
  dependency on v1.2, the managed database's settings, monitoring, the
  opt-in's form), each accepted as recommended on 2026-12-02; PL-Q1 to
  PL-Q3 closed by D737–D739. Kept here as a closed entry until v1.4's
  archive. Refs: [versions/v1.4/](versions/v1.4/README.md).
- **O381** (closed by D901, 2026-12-09; raised 2026-12-09
  at `dev`'s merge) — The module faults' precondition: the existing
  `requires_option: plpgsql` (recommended, no new field) or D758's
  `option_present`, which duplicates it. Refs:
  [v1.4 master spec](versions/v1.4/master-spec.md) 5.2, 18.
- **O382** (closed by D902, 2026-12-09; raised 2026-12-09
  at `dev`'s merge) — The legacy engine 13 (v1.2): plpgsql_check and
  the `plpgsql` option on engine 19 only, the loader refusing the
  option elsewhere (recommended), or plpgsql_check for 13 too. Refs:
  [v1.4 master spec](versions/v1.4/master-spec.md) 7.1, 18.
- **O383** (before wave 3; raised 2026-12-21 by capture W1, D906) —
  The function panel in a game without the module: the `grafana`
  companion's `postgresql.json` carries it, but the exporter's
  `FUNCTION_STATS` is on only in a game with the module (master spec
  10), so a later scenario without the module that seeds this companion
  shows a panel that stays empty even after the players turn function
  statistics on. (a) the setup skill turns the key on wherever the
  companion's panel is seeded (recommended: the panel never lies);
  (b) the GM drops panels 6 and 7 from the copy in a game without the
  module; (c) leave it. Refs:
  [v1.4 interfaces](versions/v1.4/interfaces.md) §1.5.

## v1.4.1: adding a version of a tool

Raised 2026-12-21 by the first draft
([versions/v1.4.1/](versions/v1.4.1/README.md), D915), all the owner's,
ranked. None is ruled.

- **O386** (next) — What must pass before a game is handed over on an
  added version? (a) the brick's own test at the addition, then the
  scenario's faults by the hand-over check every game runs
  (recommended: about 8 minutes for PostgreSQL); (b) every catalogue
  fault, planted and fixed, at each addition (some 42 minutes more on
  13, and test tools published in the game clone); (c) a successful
  build only. With (a), a check reading "fixed" stays unproven until
  the evaluation. Refs: [proof.md](versions/v1.4.1/proof.md).
- **O387** (next) — Does the accepted risk of old versions (D836) cover
  one the GM adds, with no vulnerability check in a game clone, and
  what of tools reached through the web front, which D836 leaves out?
  (a) internal tools at any version, exposed ones only newer than the
  current (recommended); (b) any version of either; (c) nothing without
  a check, so additions need development. Refs:
  [proof.md](versions/v1.4.1/proof.md#security-o387).
- **O388** (next) — Where does an added version's record live? (a) in
  the clone, untracked, with a copy in each scenario using it
  (recommended: a scenario stays playable from a fresh clone); (b) in
  the clone only; (c) in the scenario only. Refs:
  [formats.md](versions/v1.4.1/formats.md#the-record).
- **O389** (soon) — Which bricks take additions in the first cut?
  (a) `postgres` and `postgres-exporter`, every other brick declaring
  its recipe or reason, built later (recommended); (b) also `pgwatch`,
  `prometheus`, `grafana` and `pgbouncer`; (c) `postgres` alone. Refs:
  [grounding.md](versions/v1.4.1/grounding.md#brick-by-brick).
- **O390** (soon) — A tool that does not support the added database
  version: (a) each tool declares its range, the loader refuses a
  mismatch and the GM adds another tool version if wanted
  (recommended); (b) the command searches for a fitting tool version
  and adds it too; (c) no declaration, the GM judges. Refs:
  [proof.md](versions/v1.4.1/proof.md#tools-against-databases-o390).
- **O391** (soon) — What an added PostgreSQL goes without: Fogbank's
  managed mode and the PL/pgSQL module, both on 19 only today (D902).
  (a) neither, in this version (recommended); (b) the module from 14,
  its package existing for 14 to 18; (c) both where the engine allows,
  the managed mode from 17. Refs:
  [formats.md](versions/v1.4.1/formats.md#options-limited-to-some-engines).
- **O392** (soon) — An upgrade mission between added versions, 15 to 17
  say: (a) between two servers only, tried in this version, the
  in-place image later (recommended); (b) both now; (c) none. Refs:
  [README](versions/v1.4.1/README.md#scope).
- **O393** (later) — The number. (a) v1.4.1, the slot right after v1.4
  (recommended: v1.5 and v1.6 are already named on their branch);
  (b) v1.5, the next two moving up, as a new command and format are more
  than a patch. Refs: [README](versions/v1.4.1/README.md).

## Roadmap: gaps and cross-version risks

Raised with the roadmap (D47); O121, raised by the owner's ruling on
release gates (D193), was resolved for v0.4 by D200; O47 by D248
(scenario generation in v1.0). The tag after the priority is the version
the question concerns.

- **O48** (later, v0.3 → v1.0) — Aging enters in v0.3, in real time
  (D114). Where does the solvability probe as a gate (O20) enter the
  roadmap? With an aging of eight hours or more (D150), a probe failing at
  hand-over costs the class; v0.3's master spec has an early check during
  aging and a hand-over check. A fake-aged game (D489) reaches its
  hand-over about one real tail after setup, so there a failing probe
  costs a tail, not a day. Refs:
  [archive/v0.3/aging-and-timeline.md](archive/v0.3/aging-and-timeline.md),
  [versions/v1.0/README.md](versions/v1.0/README.md).
- **O49** (soon, roadmap) — Backup tools (pgBackRest and the like) and the
  backup-tooling fault families (D17) are in no version, although backups
  were a founding example and the v0.1 goal speaks of "investigating a
  backup". Which version? WAL archiving and base backups with plain
  PostgreSQL tools are in v0.5 (D299); left here: pgBackRest and the
  like, restores, point-in-time recovery and restore drills, for
  v1.0+'s DBA work (D272). Refs:
  [bricks-and-faults.md](bricks-and-faults.md), "Future ideas: backup
  tooling".
- **O52** (later, after v0.4) — dbt adds a Python toolchain and adapters
  to a node image: image size and build time, one image per adapter
  (Postgres, DuckDB), versions to pin. One transformer brick per
  technology? v0.4 plans no dbt: its jobs run on one generic job runner
  (D190, D203). Stands for whichever later version or purpose wants dbt.
  Refs: [versions/v0.4/README.md](versions/v0.4/README.md).
- **O53** (later, version not set; D237) — Bluebox as a dataset. The
  owner sees it as "quite akin to a domain": a later domain candidate,
  brought in through the domain procedure, its dataset filling that
  domain's data model
  ([versions/v0.5/domain-procedure.md](versions/v0.5/domain-procedure.md) 2):
  - its schema needs PostGIS, `pg_stat_statements` (a preloaded library)
    and `pg_trgm`, so a PostgreSQL 18 brick with those extensions;
  - its dump is about 88 MB compressed and larger restored, against the
    disk budget and the time to load it at setup;
  - a file that size should not live in the repository, yet a scenario
    folder plus the repository is meant to be self-sufficient (D23);
  - its code is MIT-licensed, but part of its data comes from TMDB and
    other sources whose redistribution terms need checking;
  - its ongoing data generation relies on `pg_cron`.

  Refs: [versions/README.md](versions/README.md#deferred-from-v05-d233-d237).
- **O54** (later, version not set; D237) — Internet-sourced datasets:
  availability at setup time, licensing, and reproducibility against the
  self-sufficient scenario folder (D23). Pin by address and checksum and
  cache locally? Refs:
  [versions/README.md](versions/README.md#deferred-from-v05-d233-d237).
- **O366** (v1.2, raised 2026-12-03 at wave 3's preflight, capture W3)
  — Master spec 8.3 takes the expected figures from the reference
  migration "at setup", 7.2 compares with the source "as it stood when
  it stopped taking writes"; producers writing the legacy tables during
  play make the two differ. Default (proposed, built by chunk 11): the
  reference runs at setup and again at `gmctl check`, the check using
  the last run. Alternative: setup only, the missions' legacy tables
  kept static. Owner's call. Refs:
  [panel-interfaces.md](versions/v1.2/panel-interfaces.md#164-the-reference-migration-and-its-file) §16.4.

