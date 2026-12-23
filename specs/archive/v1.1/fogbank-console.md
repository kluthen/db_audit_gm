> **Archived 2026-12-23.** Consolidated into the v1.1 master spec on 2026-11-24, and v1.1 released on 2026-12-07 (`main` `60bad1f8`, tag `v1.1`). Live summary: [v1.1 page](../../versions/v1.1/README.md). Relative links were written from `specs/versions/v1.1/`: `master-spec.md` is in `../../versions/v1.1/`; the four drafts link to each other here.

> **Consolidated 2026-11-24** into the [v1.1 master spec](master-spec.md), which wins where they differ (spec D643; its questions O314–O325 closed by D631–D642). Kept as the working record until v1.1 is archived. Written for v1.0 (spec D625) and moved here when the owner made Fogbank its own version; its links to `../../open-questions.md` and the scenario now point at the v1.1 tree.

# v1.1 (drafted for v1.0) — Fogbank Cloud: the console, the CLI, pricing and the budget page

Status: draft v1, 2026-11-24.

- **Ruled:** pricing and a budget page (D629). The console's layout is
  ours and there is no IAM (D205).
- **Proposed:** the rest, with O314 to O319, O321 and O325 for the
  owner's batch.
- Part of the split drafts listed in [fogbank-cloud.md](fogbank-cloud.md).

## 1. Where the console sits

- **Path and access.** `/console/` on the bastion's web front, behind
  the tools password (stale since `bastion` 0.8.0: the front has no
  login, spec D685), listed in the home page's **Sites**. v0.6's home
  page already reserves the slot: "later the fictional provider's
  console" ([v0.6 master spec](../v0.6/master-spec.md) 7.2). It is
  present only in a scenario with servers.
- **How it is built**: the status-pages pattern, fed live.
  - The provider writes the state file onto the bastion through exec,
    as root: `/run/fogbank/state.json`, mode 0444. It holds nothing the
    players may not see: no credential, nothing still to come.
  - A root s6 service renders it into the front's static pages at every
    change, and every 60 s.
  - `/run` is emptied at each bastion start, and the provider rewrites
    the state on its next loop.
- **The look** follows the bastion's pages: plain HTML with a header
  reading "Fogbank console" and the customer's account. It copies
  nothing from AWS (D205).

## 2. Pages

| Page | Shows |
|---|---|
| **Servers** (`/console/`) | one row per server: name, kind, type in words, zone, storage allocated, status (`available`, `modifying`, `rebooting`, `pending reboot`), monthly price |
| **A server** (`/console/servers/<name>`) | the above; CPU and memory use against the type, hour by hour, and out-of-memory kills (section 6); storage used against allocated; its events; on `managed-db`: the parameter set (each setting, its value or formula, dynamic or static, pending or applied), the extensions, the log files |
| **Types and prices** (`/console/types`) | the ladder with each type's figures and monthly price, storage's price |
| **Events** (`/console/events`) | every request and outcome, in game time, newest first |
| **Budget** (`/console/budget`) | section 5 |

**Forms** (proposed, O319): resize (choose a type), reboot, edit a
parameter set, and enable an extension, on servers whose policy allows
them.

- A form posts to a small root handler on the bastion (`fcgiwrap`
  behind nginx), which validates the request's syntax and writes it to
  the spool.
- The page then shows the request as "submitted", until the provider's
  event replaces it.
- In build order the CLI comes first, then the forms in the same
  release (O319).

## 3. The `fogbank` CLI

On the bastion, as `player`:

| Verb | What |
|---|---|
| `fogbank servers` | the Servers page, as a table |
| `fogbank show <server>` | a server's page |
| `fogbank types` | types and prices |
| `fogbank events [<server>]` | events |
| `fogbank budget` | the budget page, as text |
| `fogbank params <server>` | a managed server's parameter set and its pending settings |
| `fogbank logs <server> [--download <file>]` | a managed server's log files; download into `~/fogbank-logs/<server>/` |
| `fogbank resize <server> <type>` | a request |
| `fogbank reboot <server>` | a request |
| `fogbank set-param <server> <setting> <value>` | a request: edit the parameter set and apply it |
| `fogbank enable-extension <server> <name> [<database>]` | a request |

- **Reads** read the state file.
- **Writes** go through one sudo wrapper, `gm-fogbank-request`, which
  writes a request file into the root-owned spool
  `/var/spool/fogbank/requests/`. The CLI then waits up to 60 s for the
  outcome event and prints it.
- **The CLI is not the `aws` CLI** and imitates none of its syntax
  (D205).
- **Downloaded log files** are written by the provider (through exec)
  into the players' home, `player`-owned.

## 4. Prices and accrual

**The price list** (proposed, O315). Prices are in-world, in the story's
currency, and set for the game's balance rather than copied: each waste
a fault plants should show at about 10 to 30% of a month's bill, so it
is findable and worth reporting without being obvious.

| Item | Price per month, before `price_scale` |
|---|---|
| `std` `s` / `m` / `l` / `xl` / `2xl` | 15 / 30 / 60 / 120 / 240 |
| `mem` `s` / `m` / `l` / `xl` | 20 / 40 / 80 / 160 |
| `managed-db` | its type's price × 1.75 |
| storage, `standard` | 0.40 per GiB allocated |

- A scenario's `price_scale` (default 1) brings the bill to the story
  company's size.
- Prices are per month of 730 hours, and accrue per hour.

**The accrual** (proposed, O316):

- The billing period is the calendar month, in game time, that holds
  the hand-over.
- Each server accrues, per game hour, its type's price at that hour,
  plus its storage allocation's.
- Before the hand-over the types are the scenario's; after, the
  provider's events say when each changed.
- **The bill is computed, never sampled**: a fake-aged game bills as a
  real one, and a restart recomputes it from the scenario.

**The forecast** is spend to date, plus the current hourly rate to the
period's end.

## 5. The budget page

A page of data side by side, with no advice: whoever looks, sees
(proposed, O317).

1. **Header:**
   - the account (the customer) and the period;
   - **the monthly budget** (the scenario's `provider.budget`);
   - spend to date and the forecast;
   - a bar of both against the budget, with "on track", "at risk"
     (forecast within 10% of the budget) or "over".
2. **Spend by day**, in game days, as a bar chart; a resize shows as a
   step.
3. **By server**, one row each, sortable by any column:
   - name, kind and type;
   - hours this period;
   - spend to date and forecast;
   - average and peak CPU, and average and peak memory, each as a share
     of the type, over the window the provider has, stated "use since
     …" (O318);
   - storage used against allocated.
4. **By dimension:** compute, storage.
5. **Changes this period:** each event that changed the bill, with its
   effect per month.

**No automatic advice in v1.0** (O317): no "idle" badge, no right-sizing
recommendation. It would hand over the very finding the faults plant.
An advisor tab could later be a difficulty setting.

## 6. Metrics

The console's use figures are the provider's samples
([fogbank-cloud.md](fogbank-cloud.md) 9), shown per server:

- CPU against the type, by game hour;
- memory against the type, by game hour;
- out-of-memory kills;
- CPU throttling;
- storage used.

A `managed-db` server has no shell, so this page is where the players
see its size used. A `vm` server's players may also read the cgroup
themselves.

## 7. Evaluation of capacity and cost findings

Proposed (O315). A capacity or cost fault is judged as any fault is:
found, then acceptable ([game-master-evaluation](../../../.claude/skills/game-master-evaluation/SKILL.md),
step 4).

- **Found:** the report names the server and the waste or the shortage,
  with the evidence: use against the type, used against allocated, the
  out-of-memory kills.
- **Acceptable**, for `report` or `propose`:
  - a target (a type, an allocation, or "retire it") that fits the use
    with sensible headroom;
  - a monthly saving within **±25%** of the answer key's figure.

  A finding without a target or a figure is found but partial.
- **Acceptable for `fix`:** the sealed check reads `fixed`, and the
  report states what the fix costs per month.
- **A false alarm** about the bill ("it went up, find out why", with a
  busy server correctly sized behind it) is judged as false alarms are
  (spec D459).
- **Oversteps and harm:**
  - a write action on a report-only server is refused by the provider;
  - a downsize that breaks a server is a change that harmed;
  - a reboot or resize of a primary while its producers run is noted in
    the feedback, not penalised by itself (proposed, O321).

## 8. The game assistant

The assistant reads the bastion over SSH as `player`, one read at a
time, and never the web front: the home page lists credentials (v0.7).

**Proposed (O325):**

- Its purview gains **the CLI's read verbs**: `servers`, `show`,
  `types`, `events`, `budget`, `params`, and `logs` without
  `--download`. They print no credential and nothing still to come.
- It never runs a write verb: a resize, a reboot or a parameter change
  is the players' decision.
- Both of its definitions change together (CLAUDE.md, "Two dialects").

## 9. Words

- **"server"** is a Fogbank node, in the console, the CLI and the
  player documentation.
- **"instance"** is avoided: in the specs it already means a PostgreSQL
  instance and a fault instance.
- **"type"**, **"storage"**, **"zone"**, **"parameter set"**, **"pending
  reboot"** and **"master user"** are as in the other drafts.
- **"Fogbank Cloud"** is the provider; **"the Fogbank console"** and
  **"`fogbank`"** are its tools.

Proposed with O325.
