> **Archived 2026-12-23.** v1.1 was released on 2026-12-07 with v1.2 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); the register's section on Fogbank Cloud (O314 to O325) and the closed entries of "v1.1: the build" (O330, O331), whose heading stays live with O335 and O355, verbatim. Every question still open stays in the live register. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.1/`), still written from `specs/`.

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
  [fogbank-cloud.md](archive/v1.1/fogbank-cloud.md) 4.
- **O315** (**closed**, D632; raised by D629) — The price list and
  the scoring of cost findings. Default (proposed):
  - `std` 15 doubling to 240 a month; `mem` 20 to 160; managed ×1.75;
    storage 0.40 per GiB allocated;
  - a per-scenario `price_scale`;
  - each planted waste at about 10 to 30% of a month's bill;
  - a cost finding accepted with a target and a saving within ±25% of
    the answer key's `saving`.

  Refs: [fogbank-console.md](archive/v1.1/fogbank-console.md) 4, 7.
- **O316** (**closed**, D633; raised by D629) — The billing period.
  Default (proposed): the calendar month in game time that holds the
  hand-over (`provider.period_start` may move it); spend before the
  hand-over computed from the scenario's types; the bill computed,
  never sampled. Refs:
  [fogbank-console.md](archive/v1.1/fogbank-console.md) 4.
- **O317** (**closed**, D634; raised by D629) — Advice on the
  budget page. Default (proposed): none in v1.0, only the data side by
  side; an advisor tab could later be a difficulty setting. Refs:
  [fogbank-console.md](archive/v1.1/fogbank-console.md) 5.
- **O318** (**closed**, D635; raised by D629) — The use history in
  a fake-aged game. Default (proposed): the pages say "use since <the
  tail's start>"; a forged summary from the fake-aging model is later.
  Refs: [fogbank-cloud.md](archive/v1.1/fogbank-cloud.md) 9.
- **O319** (**closed**, D636; raised by D625) — The console's forms
  in v1.0 beside the CLI. Default (proposed): yes, both in v1.0, the
  CLI built first, both writing one request spool on the bastion that
  the provider pulls. Refs:
  [fogbank-console.md](archive/v1.1/fogbank-console.md) 2, 3.
- **O320** (**closed**, D637; raised by D625) — Which nodes are
  servers, and zones. Default (proposed):
  - opt-in per scenario (a scenario without `provider:` plays as v0.7);
  - never the bastion nor a third party's node;
  - `report-only` servers read-only;
  - each host a zone, and a resize never moves a server.

  Refs: [fogbank-cloud.md](archive/v1.1/fogbank-cloud.md) 5, 7.
- **O321** (**closed**, D638; raised by D625) — Resize timing and
  downtime. Default (proposed): apply-now only, with no maintenance
  window (the parameter set's pending reboot is v1.0's one pending
  state); downtime a player causes is not penalised by itself, and an
  unannounced restart of a primary under load is noted in the feedback.
  Refs: [fogbank-cloud.md](archive/v1.1/fogbank-cloud.md) 6;
  [fogbank-console.md](archive/v1.1/fogbank-console.md) 7.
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

  Refs: [fogbank-managed-db.md](archive/v1.1/fogbank-managed-db.md)
  2 to 5.
- **O323** (**closed**, D640; raised by D629) — The use figures'
  source. Default (proposed): the provider samples each server's
  cgroup every minute from deployment, for the console and the budget
  page only; adding the same figures to the customer's Grafana on `vm`
  servers comes later. Refs:
  [fogbank-cloud.md](archive/v1.1/fogbank-cloud.md) 9.
- **O324** (**closed**, D641; raised by D628) — What stays out of
  v1.0. Default (proposed): the `burst` family and credits; a storage
  cap and I/O classes (research P6: possible, at a host-level cost);
  maintenance windows; systemd timers (research P4); creating,
  deleting, stopping or snapshotting servers; networking (D482). Each
  enters later with the fault that needs it. Refs:
  [fogbank-cloud.md](archive/v1.1/fogbank-cloud.md) 1, 4.
- **O325** (**closed**, D642; raised by D625) — The game assistant
  and the words. Default (proposed): the assistant runs the CLI's read
  verbs and never a write verb; a Fogbank node is a "server" (never an
  "instance"). Refs:
  [fogbank-console.md](archive/v1.1/fogbank-console.md) 8, 9.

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
