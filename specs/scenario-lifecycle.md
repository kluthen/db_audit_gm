# Game lifecycle

Status: draft v15 (v1.0: the bastion's open access at the hand-over, D675)

From setup to teardown, as run by the GM in its agent session: the
scenario, its local implementation, checks, deployment, aging, hand-over,
the game, the final answer and the feedback. What the scenario files contain is in
[formats.md](formats.md); who may touch what is in
[planes-and-access.md](planes-and-access.md).

A **game** is one deployment of one scenario, played behind one report
(D8). Whether one student or a whole class sits behind that report is
outside the project's concern.

## Stages

1. **Setup** — among its first questions, the GM asks for the playground:
   the swarm, its hosts and access keys, and the capacity available (D7,
   D16; see [platform.md](platform.md)). It takes the initiator's brief if
   there is one.
2. **Scenario** — either an existing scenario folder is chosen (a
   hand-written one in v0.1, or one kept in the repository), or the GM
   designs a new one: it starts from whatever the initiator gave (see
   "Setup inputs and the brief"), fills in every blank (topology,
   background story, data schema, defects, issues), and picks bricks and
   faults from the catalog or builds new ones. A new scenario is written as
   a self-sufficient scenario folder ([formats.md](formats.md), D23).
3. **Local implementation** — the GM maps the real playground onto the
   scenario: resource limits, placement, host count, the game id, and the
   rendered platform files (in v0.1 it checks the fit without recomputing
   anything, D32). It adapts the scenario to the
   playground as long as capacity is sufficient; if it isn't, it says so
   and does not deploy (D16, D23).
4. **Pre-deployment checks** — the GM runs the checks each brick ships, if
   any (D28).
5. **Deployment** on the playground, from the local implementation. When
   the topology has a metrics store, the node-health script and its s6
   service are mounted into every node as configs, each with that node's
   entry of the `prometheus` node's service map, rendered at deploy (D66,
   D89, D97).
6. **Data and aging** — restored-backup data is loaded, then state faults
   are planted; the system runs so that faults leave traces (see
   "Aging"). v0.1 and v0.2 have no aging: they load the data and plant
   their state faults right after deployment (D39, D83). From v0.3 a
   scenario with scheduler nodes runs in real time for as long as it
   declares, at least eight hours (D114, D150); a scenario with none has
   no aging, as in v0.2 (D157). From v0.6 the GM ages a game in one of
   two modes, real or fake (D489; "Aging" below).
7. **Solvability probes** — every hidden fault's evidence is confirmed
   reachable as the player user (proposed for generated scenarios; not in
   v0.1, where a manual play-through stands in, D38; see
   [bricks-and-faults.md](bricks-and-faults.md)).
8. **Hand-over** — the player receives the starter pack and the issues.
9. **The game** — up to 4 hours.
10. **Final answer and feedback** — see "End of the game" and
    [gm-stance.md](gm-stance.md).
11. **Teardown** — everything carrying the game's stack label is removed:
    services, networks, configs, secrets and volumes. Images and the swarm
    stay (D36).

Every volume, config, secret and network is named after the game id, so a
redeploy never reuses a player-edited volume (D36).

Anyone in the GM session may ask the GM to stop the game at any stage; the
GM then tears the game down. If setup fails (deployment, data load or
injection, a health check that never passes) or is stopped, the GM reports
it, tears down what it deployed, and records the stage reached in the
local implementation (D36). How long stages 2 to 7 may take before a
class: O30 (from v0.3 the aging alone takes at least eight hours, as long
as the scenario declares, D150, for a scenario with scheduler nodes,
D157). Which stages
are scripts and which agent judgment: O2.

## Setup inputs and the brief

The only required input is the **playground**: the swarm and its hosts
(with access keys), and the capacity available on them: CPU, RAM and disk
(D16). The GM needs it to size the setup.

Everything else is the **brief**, optional, given by the initiator (the
teacher, or a student playing alone). It may broach any of: the topology,
the background story (the customer, the context), the data schema, the
incidents that must be planted and whether the GM may add more, difficulty,
session length, number of players. Each may be fully stated, only sketched,
or left out; the GM fills in the blanks (D16). Once the game is set up the
teacher is out of it (D6). Format of the brief: O29. What "difficulty"
means: O23.

## The scenario and its local implementations

The GM is non-deterministic, so a scenario is written down once as a
self-sufficient folder: the source of truth, enough with the GM persona and
skills to start the exercise again, after a session restart or on another
playground (D20, D23). Switching playgrounds does not break it: the GM
generates a new local implementation for each playground, as long as
capacity is sufficient. See [formats.md](formats.md). Whether variation
(names, values) is seeded per deployment: O24.

## Aging

Some aging is required: many faults (e.g. "a daily script never runs") have
no visible symptom on a freshly deployed system.

**From v0.3, aging is real time** (D114): after deployment the stack runs
in the background, its producers and consumers following their schedules,
for as long as the scenario declares, at least eight hours, until
hand-over (D150): eight hours is a floor, and the GM judges per game
whether the aging the initiator can afford is enough for the scenario.
Every timestamp,
log line and metric the players see was produced by the system at the
time it says. No sped-up clock and no forged history in v0.3; the aging
research weighed them and found their caveats real: query durations
inflated by the speed-up, Go binaries that cannot be faked, a Prometheus
history that would have to be forged. The v0.3 timeline, what
what the aging must cover and the consequences (hosts up for the
aging, disk growth, Prometheus retention, failures during the aging,
restarts) are in the
[v0.3 master spec](versions/v0.3/master-spec.md), section 8.
v0.3 games run on always-on hosts, which stay up for the whole aging
(D125); the schedule is shifted by whole hours so the game window gets
the load it was designed for (D129).

**From v0.6, a second mode, fake aging, for quick games** (D489–D493):
real aging stays for extended games; the GM chooses the mode per game
at setup ([gm-stance.md](gm-stance.md) "Aging feasibility"). A fake
game's timeline is computed from the planned hand-over H: its virtual
T0 is H minus the scenario's declared aging; `gmctl fill` runs the
producers, consumers and jobs from the virtual T0 to the anchor in
minutes, the database's time-of-day functions bound to the virtual
instant, statistics off and the real-clock actors (`pg_cron`, the
cron daemon, archiving) off; `gmctl clean-restart` pads the WAL, resets
the statement and shared statistics, removes the fill's logs, sets the
data files' modification times, and restarts every service of the game
at one instant, the monitoring included (the "maintenance restart",
the anchor, D507); a real tail of at least an hour runs to H;
`gmctl history` imports a forged Prometheus history about twelve
minutes into the tail; the early check runs halfway through the tail,
by H minus one hour, never before the import (D507). Each fault
declares whether fake aging can make its evidence (`supported`,
`tail-only`, `real-only`) and its Prometheus trail (`history:`), and a
fake game holds only eligible faults (D491). No sped-up or fake clock:
the fill compresses only the past, the game is played in real time.
The design, the fix list and the documented limits are in the
[v0.6 master spec](versions/v0.6/master-spec.md), section 9; the
game's own record is its restart record in the local implementation
([formats.md](formats.md) "Local implementation").

Each fault instance states how long its evidence takes to appear: its
aging minimum ([formats.md](formats.md)). v0.1 and v0.2 have no aging:
with no load, history builds during the game (D83). From v0.3 the same
holds for any scenario with no scheduler node, a static database
investigated as a restored backup: no aging, its faults' minima not
counted, hand-over once the faults are planted (D157, D158).

v0.3 has no time compression either (D132): players verify a fix to a
daily job by moving its time. Time compression is visible (a crontab
reading `*/5` for a "daily" backup is itself something an auditor would
flag) and collides with schedule faults. O22 is closed (D493): forged
Prometheus history and a compressed fill before the game return with
fake aging; a sped-up clock and time compression in play do not. A
quick game ages on the class's own hosts; copying aged volumes to them
is no longer planned, moving a real-aged game being O232's.

## Hand-over: the starter pack

The player gets:

- access to the bastion (credentials: D31); from `bastion` 0.8.0, its
  address and ports only, no password, the home page's Access section
  listing every credential the players' tools need (D675);
- legal access to every node of the topology, but not write access
  everywhere (see [planes-and-access.md](planes-and-access.md));
- access to every monitoring tool in the stack (Grafana, Prometheus, …),
  which may or may not be correctly configured, with the web interfaces
  published by the bastion's web front, opened with the per-game tools
  password until `bastion` 0.7.0 and with no login from 0.8.0, Grafana
  keeping its own (D68, D77, D79, D675). A topology may have no
  monitoring at all, and how well it is tooled can be a finding (D65).
  From v0.6 the front's home page links every site of the game and
  every document handed over, each a page of the documentation site,
  with the reports folder and a status page per partner (D480, D501);
- at the very least, a list of all node names;
- ideally, a short documentation of the topology and a rough description of
  what is going on in the system;
- zero or more **issues**, each stating its expected resolution: *report*
  (diagnose and report), *propose* (recommend a concrete fix without
  applying it), *fix* (alter the system so it works), *improve*
  (alter it so it works better).

- from v0.6, in a scenario listing `domains:`, the **network overview**:
  the customer's inventory of its nodes, a handout that may be
  incomplete or wrong but for its **Your access** column, the game's
  rule (D483–D485, D487).

Nodes are addressed by name, not IP: overlay IPs change on restart (see
[platform.md](platform.md)).

**Handouts are static snapshots** (D488): what the customer gave the
DBA at the mission's start, generated once at setup and never
re-rendered in play; they describe the system as designed, before any
planted fault; only the live tools they link to follow the system. A
fix that leaves one out of date is expected, never a fault.

**Which starter files may carry a planted inaccuracy** (D502, closing
O21): only the handouts describing the system, the data register and
the network overview. Never the README and the rules, the data policy
or `partners.md`. The story and the issues may be mistaken only as the
customer's belief, a false alarm.

**Language** (D503, closing O32): every player-facing material is in
English, the documentation site and the feedback included; a scenario
language option may come later.

## The game

Up to 4 hours. No hints, node resets or extra time for now (D19), and in
v0.1 the players' only interaction with the GM is the report (D18); see
[gm-stance.md](gm-stance.md). Whether player actions on nodes are
recorded (shell history, audit trail): O31.

## End of the game

Grading is left to the GM (D9). The players hand in a final answer, the GM
checks it against the answer key and the live system before teardown, and
gives feedback. The rules for all of this, and the tone, are in
[gm-stance.md](gm-stance.md).
