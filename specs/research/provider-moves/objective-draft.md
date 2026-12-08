# v1.3 provider moves: objective draft

Status: draft v1, 2026-12-08, for discussion with the owner. Nothing
here is decided; the recommendation is `(proposed)`. The research
behind it is [research-draft.md](research-draft.md) (R§), and the
questions are in [open-questions.md](open-questions.md).

## 1. The objective, crunched

The roadmap's line is "migrating a database from one provider to
another" (D677). Read against what the game has, it becomes:

> **v1.3 lets the players move a live database between self-managed
> PostgreSQL and Fogbank's managed database, in either direction, as a
> change mission: within a window and a downtime budget, with nothing
> lost, and with what the managed side refuses or keeps to itself
> found and handled, not discovered after the cutover.** (proposed)

Why this and not "a bigger cloud":

- **The teaching is the asymmetry.** A DBA moving into a managed
  service loses the superuser, the files and the shell; moving out,
  they find the service kept the password hashes, the WAL and the
  backups. Every real service works this way (R§2.1). Fogbank already
  models the restrictions (R§3.1); a move is where they bite.
- **The cutover machinery exists.** v1.2 built the `change`
  resolution, change checks, the downtime measure, the window and the
  `cutover` template, and none of it is tied to a database node
  (R§3.3). A move between two pre-deployed nodes, one of them managed,
  needs no change to any of it.
- **What is missing is narrow** (R§5): the managed side's way out
  (logical replication, credentials), a change kind with its checks,
  a trap catalogue, and egress as a cost.

## 2. Candidate framings

Sizes are against v1.1 (14 chunks in 4 waves) and v1.2 (19 chunks in
4 waves), counted the same way.

### A. A readiness assessment (plan-only)

- **The players**: audit a self-managed database for a move to Fogbank
  (or the reverse) and deliver a plan: what will not move (extensions,
  superuser roles, `postgres`-owned objects, server-side jobs,
  settings outside the parameter set), the method and its downtime
  estimate, the passwords, the egress estimate, the rollback. Nothing
  is executed.
- **The GM evaluates**: the report against the answer key's list of
  blockers and the change's constraints, as v1.2's plan-only missions
  are judged (`propose` on the change).
- **What gets built**: the `provider-move` change kind, a trap
  catalogue (R§6), two or three fault definitions planted on the
  source, an example scenario. No machinery.
- **Size**: about 3 to 4 chunks, one wave: a fifth of v1.1.
- **Risks**: thin for a version. It teaches the inventory but never
  the moment a trap bites, which is where the game is strongest. It
  also leaves "provider moves" open, since nothing moves.

### B. Into managed, executed

- **The players**: move a self-managed database (no provider, or a
  `vm` server) into a pre-provisioned Fogbank managed server, by dump
  and restore or by logical replication with the managed side
  subscribing, and cut over through the `cutover` template or their
  pooler. They carry roles without superuser attributes, objects
  re-owned, extensions requested or replaced, the tuning into the
  parameter set (a reboot inside the window), the jobs that needed a
  shell moved elsewhere. Then they report the old server for
  retirement.
- **The GM evaluates**: v1.2's change checks (rows and checksums at the
  freeze, sequences, applications on the target, no writes on the old
  node), the downtime against budget and window, plus new checks:
  roles and their logins, ownership, settings carried, extensions,
  jobs. The traps planted on the source; the cost of the source left
  running.
- **What gets built**: the change kind and its checks, the into-managed
  catalogue (R§6.1) with its first fault definitions, a check that the
  managed mode's subscription path works end to end (it is granted
  today, never played), one example scenario, docs and skills.
- **Size**: about 6 to 8 chunks, two or three waves: half of v1.1, a
  third of v1.2.
- **Risks**: it is v1.2's upgrade mission with a managed target, and
  the owner asked for moves between providers, not into one. The
  harder half, leaving, stays unplayable: a managed source can only be
  dumped today, and its applications fail at Start because their
  passwords did not come with it.

### C. Both directions, executed (recommended)

- **The players**: B, and the reverse: leave Fogbank for a
  self-managed server. Out of managed they meet what the provider kept:
  no password hashes (new passwords set, the application team given
  them through the panel before the stop), logical replication off
  until they turn the provider's switch on (a reboot inside the
  window, or dump and restore instead), the slot to drop on the source
  afterwards, backups and monitoring the provider did that they now
  set up, an egress line on the bill to estimate in the plan.
- **The GM evaluates**: B's checks both ways, plus on the way out:
  the applications log in with their new credentials, the source's
  slot gone, backups and monitoring on the target (a `keep`
  constraint), the egress estimate against the answer key's.
- **What gets built**:
  - B's items;
  - the managed side's way out: a provider switch for logical
    replication (static, a reboot) with `wal_level`,
    `max_replication_slots` and `max_wal_senders`, and a provider
    action giving a role `REPLICATION`, the provider's `pg_hba.conf`
    still keeping physical replication out (to prototype first);
  - a panel action through which the application team takes a new
    password;
  - egress: a data-transfer-out rate on the price list and the budget
    page, the figure for planning, not metered;
  - the out-of-managed catalogue (R§6.2);
  - the example scenario played in the harder direction, the other as
    a test fixture.
- **Size**: about 9 to 11 chunks, three waves: two thirds of v1.1,
  half of v1.2. The new machinery is small; most of the work is the
  catalogue, the checks and a played scenario.
- **Risks**:
  - **Opening `REPLICATION` on a managed server** could open a physical
    base backup too. The provider's `pg_hba.conf` should stop it,
    because a logical walsender matches a database line and a physical
    one the `replication` keyword. That needs a prototype before the
    spec is approved.
  - **The `postgres` brick's managed mode changes again**, as v1.4's
    does (R§7); the second to build rebases on the first.
  - **One scenario cannot show both directions in one game** without
    doubling its length. Hence one direction played, the other a
    fixture.

### D. A provider lifecycle, and a move between clouds

- **The players**: C, but they provision the target themselves
  (create a server: kind, type, storage, zone), delete the source when
  done, move managed to managed by a snapshot restored into another
  zone, and possibly move between Fogbank and a second fictional
  provider with its own console and price list.
- **The GM evaluates**: C's checks, plus the target's sizing against
  its load and cost, the source actually deleted, snapshot and restore
  usage.
- **What gets built**: C, plus server create, delete, stop, start and
  snapshot in the provider: run-time capacity checks, bill events with
  creation and deletion dates, restart and snapshot semantics for
  servers that did not exist at the hand-over, teardown of created
  services, and generated handouts (the network overview, the register)
  that no longer match the scenario's topology. A second provider
  multiplies the console, the CLI and `provider:`.
- **Size**: 18 to 25 chunks, five or six waves: v1.1's size or more,
  without the second provider; well beyond with it.
- **Risks**: it breaks "the scenario's topology is the game's
  topology", which `fit`, `render`, restarts, snapshots, the coherence
  checks and every generated handout rely on. Most of the cost is
  devops plumbing, not DBA learning. It also unlocks v1.2's waiting
  items (a report on a spawned instance, D665; a managed major
  upgrade), which suggests server lifecycle is a version of its own,
  not part of moves.

## 3. Recommendation (proposed)

**Framing C**, with A's plan-only form available for free (any change
can be put as `propose`, R§4), and none of D:

- **The target is pre-provisioned**, as v1.2's targets are ("the new
  server has been racked"; on Fogbank, "ordered last week"). The
  players can still resize it, which is v1.1's action, so sizing stays
  their decision without a lifecycle.
- **The source is retired by a report**, with its saving, as
  `cost-idle-server` is judged today; no delete action.
- **Server lifecycle becomes its own later version**, bringing a
  player-created target, a report on a spawned instance (D665) and a
  managed major upgrade together.

Why: it delivers what the owner placed at v1.3 in both directions,
reuses v1.2 almost whole, and its only new mechanisms (a replication
switch, a credentials action, an egress line) are each something a
real provider or application team has. It stays about half of v1.2.

## 4. In and out (for framing C, proposed)

### In

- Moves **between self-managed PostgreSQL** (no provider, or a
  Fogbank `vm` server) **and a Fogbank managed server, both
  directions**, PostgreSQL 17 or later at both ends (managed mode's
  floor), same major or an upgrade in the same move.
- Methods: **dump and restore**, **logical replication**, and
  **blue/green through the players' pooler** where the scenario has
  one. Executed or plan-only.
- The change kind `provider-move`, its change checks (roles and
  logins, ownership, settings carried, extensions, jobs, slot cleanup,
  backups and monitoring on a self-managed target).
- The managed side: a logical replication switch (static) and a
  `REPLICATION` grant as a provider action; physical replication still
  closed.
- The panel: one new action, the application team taking a new
  password.
- Fogbank's price list and budget page: a data-transfer-out rate, a
  planning figure; Fogbank's exit-waiver terms as documentation.
- The trap catalogue, into and out of managed, and its first fault
  definitions.
- One example scenario, played; the other direction as a fixture.
- Documentation, the GM's skills, the game assistant, both dialects.

### Out

- **Players creating, deleting, stopping or snapshotting servers**: a
  later version (server lifecycle), with D665's spawned report instance
  and the managed major upgrade.
- **Managed to managed**, and **a second provider or account**.
- **An endpoint or DNS alias** to repoint, and its caching trap.
- **A DMS-like migration service**, and pgcopydb on the bastion (PM-Q8).
- **Metered egress**, and inter-zone transfer charges.
- **Physical replication or base backups out of a managed server**,
  which no real service offers.
- **Cross-engine moves** (v1.6, D672), **TimescaleDB** on a managed
  server (v1.5 keeps it off), **event triggers and untrusted languages**
  beyond naming them as traps (v1.4's ground).
- **The collation trap**, which needs older bases (v1.2's deferral
  stands).
