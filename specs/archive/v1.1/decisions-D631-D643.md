> **Archived 2026-12-23.** v1.1 was released on 2026-12-07 with v1.2 (`main` `60bad1f8`, tags `v1.1` and `v1.2`); entries D631 to D643 of the decisions log, verbatim. Live summary: [where it now lives](README.md#where-it-now-lives). Relative links were written from `specs/`. Links to a file archived in the same pass were repaired to its archived path (`archive/v1.1/`), still written from `specs/`.

- **D631 (2026-11-24, the owner, "ok for all"): the types' names and
  wording as proposed.** Families `std` and `mem`, sizes `s` to
  `2xl`, written `std.m`, "Standard, size M" in the console. Closes
  O314. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#63-types) 6.3.
- **D632 (2026-11-24, the owner, "ok for all"): the price list and the
  scoring of cost findings as proposed,** `price_scale` and the ±25%
  saving tolerance included. Closes O315. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#91-prices) 9.1,
  [9.5](versions/v1.1/master-spec.md#95-how-evaluation-judges-capacity-and-cost-findings).
- **D633 (2026-11-24, the owner, "ok for all"): the billing period is
  the game month holding the hand-over, and the bill is computed, never
  sampled.** Closes O316. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#92-accrual) 9.2.
- **D634 (2026-11-24, the owner, "ok for all"): no automatic advice on
  the budget page.** Closes O317. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#94-the-budget-page) 9.4.
- **D635 (2026-11-24, the owner, "ok for all"): in a fake-aged game the
  use figures read "use since the tail's start".** Closes O318. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#69-drift-restarts-fake-aging) 6.9.
- **D636 (2026-11-24, the owner, "ok for all"): the console's forms
  and the CLI both, the CLI built first, one request spool.** Closes
  O319. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#83-forms) 8.3–8.5.
- **D637 (2026-11-24, the owner, "ok for all"): opt-in per scenario;
  never the bastion nor a third party's node; report-only servers
  read-only; hosts as zones.** Closes O320. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#66-which-nodes-are-servers-and-who-may-act) 6.5, 6.6.
- **D638 (2026-11-24, the owner, "ok for all"): resizes apply now, no
  maintenance window; player-caused downtime noted, not penalised.**
  Closes O321. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#68-what-a-resize-does)
  6.8, 9.5.
- **D639 (2026-11-24, the owner, "ok for all"): the managed database's
  details as proposed:** the master user `admin`, the allowlist, the
  modifiable lists, the extension action (`pg_cron` after its test),
  log download, no customer `pg_hba`. Closes O322. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#73-the-roles) 7.3–7.7.
- **D640 (2026-11-24, the owner, "ok for all"): use figures from the
  provider's cgroup sampling only, for the console and the budget
  page.** Closes O323. Now in:
  [v1.1 master spec](versions/v1.1/master-spec.md#610-usage-sampling) 6.10.
- **D641 (2026-11-24, the owner, "ok for all"): out of the first cut:**
  burst, a storage cap and I/O classes, maintenance windows, systemd
  timers, creating to snapshotting servers, networking. Closes O324.
  Now in: [v1.1 master spec](versions/v1.1/master-spec.md#out-of-scope) 2.
- **D642 (2026-11-24, the owner, "ok for all"): the assistant runs the
  CLI's read verbs, never a write verb; a Fogbank node is a "server".**
  Closes O325. Now in: [v1.1 master spec](versions/v1.1/master-spec.md#86-the-game-assistant)
  8.6, [4](versions/v1.1/master-spec.md#4-glossary-additions).
- **D643 (2026-11-24, the owner, "v1.1, its own version"): Fogbank
  Cloud is v1.1, its own version, after v1.0; v1.0 ships without it.**
  This amends D625's placement: D625's sentence "this will be bundled
  into v1.0 once this week is done" stays its record. Asked to confirm,
  the owner chose its own version, with its own master spec and build
  plan ("Prepare a proper v1.1 spec content with this, prepare the
  plan"). Building starts once v1.0 is released. Now in:
  [v1.1 page](versions/v1.1/README.md);
  [roadmap](versions/README.md#in-v11-fogbank-cloud-the-fictional-cloud-provider-d205-d625-d643).
