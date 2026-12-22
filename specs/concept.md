# Concept

Status: draft v17

What the project is, who it is for, the words we use, and what is in and out
of scope. Mechanics live in the other topic documents (see
[README](README.md)).

## Purpose

The project gives students *live* experience of auditing and fixing a
complex data stack: finding the issues the customer already knows about,
discovering the hidden ones, and checking that monitoring and backups really
do what they claim.

It does this by generating **scenarios**: a realistic data stack (producers,
databases, transformers, consumers, backup and monitoring tools) deployed on
a Docker Swarm, with faults planted in it and aged so that they leave
traces, handed over to a player through a single bastion host.

## Nature of the exercise

- It is an exercise, not an adversarial CTF. Players have a stake in
  learning, not in breaking the game, and are expected to follow the rules.
- Prevention is applied where it is practical. What cannot be prevented is
  handled by trust and clear documentation (see
  [planes-and-access.md](planes-and-access.md), "Trust").
- Complexity comes from the topology and the faults, not from data volume
  (see [platform.md](platform.md), "Resources and nerfing").

## Actors

Kept short on purpose: there is no designed interface, and the actors'
rights are a game mechanic documented in
[planes-and-access.md](planes-and-access.md).

- **Game master (GM)** — the agent, running in an agent session (Claude
  Code or opencode). It asks where the game takes place, designs or
  generates the scenario, deploys and ages it, hands it over, receives the
  player's final answer and gives feedback. Its tools and permissions: D29.
- **Teacher** — optional. As the initiator, provides inputs at the start of
  a session (the brief), then is out of the game once it is set up.
- **Player** — a student playing a DBA, with low to mid programming
  experience. Audits the scenario through the bastion, fixes what they are
  asked and allowed to fix, and reports to the GM. "The player" is whoever
  sits behind one game's report: one student or a whole class (D8).
- **Game assistant** (from v0.7) — an agent any player may start: a DBA
  colleague who coaches, with the player's own access and none of the
  game's background; it never touches a database, writes only the
  report and its drafts, and never talks to the GM (D545, D559;
  [v0.7](versions/v0.7/README.md)).

From v0.7 the GM, too, is an agent definition for Claude Code and
OpenCode, started by name (D560, D561).

Anyone in the GM session may ask the GM to stop the game and turn off the
containers. A student may also run a game alone, for example at home with
enough compute for a swarm; the GM then designs the exercise without a
teacher brief.

## Vocabulary (proposed, O16)

One canonical term per concept. "Node" is ambiguous in a Swarm context,
hence the host/node split.

| Term | Meaning |
|---|---|
| **Host** | A Swarm node: a machine or VM running a Docker engine that is part of the swarm |
| **Node** | An element of the scenario topology (a database, a producer, the bastion…), i.e. a Swarm service, usually one container |
| **Brick** | A reusable, catalogued node definition: image, configuration, documentation, validator. Versioned: any change bumps its version, and scenarios pin it (D57, D58) |
| **Catalog** | The bricks and fault definitions kept in the repository |
| **Fault** | An issue planted in a scenario. A *fault definition* is reusable, names the brick versions it applies to (D59) and keeps its version whatever changes (D60); a *fault instance* is one fault applied in one scenario |
| **Known / hidden** | A fault instance is *known* when an issue given to the player covers it, *hidden* otherwise |
| **Issue** | What the GM gives the player at hand-over: a complaint plus its expected resolution. A game may have none |
| **Expected resolution** | What an issue asks of the player: *report* (diagnose and report), *propose* (diagnose and recommend a concrete fix without applying it), *fix* (alter the system so it works), *improve* (alter it so it works better) (D9) |
| **Scenario** | A self-sufficient folder holding everything needed to start one exercise: information, topology, background, defects, answer key, the host topology it was designed for (see [formats.md](formats.md)) |
| **Scenario document** | The readable whole of a scenario, generated with the GM's scenario-document skill, headed by a "do not read" warning |
| **Scenario manifest** | The machine-readable part of the scenario folder |
| **Local implementation** | What the GM generates to deploy a scenario on one real playground: resources, placement, derived values, rendered platform files |
| **Answer key** | The sealed list of a scenario's fault instances, their evidence and acceptance criteria; never on the player side |
| **Playground** | The swarm, its hosts and the capacity available (CPU, RAM, disk): the only required setup input |
| **Initiator** | Whoever starts the game with the GM: a teacher, or a student playing alone |
| **Brief** | The initiator's optional inputs (topology, story, data schema, incidents…), possibly partial; the GM fills the blanks |
| **Game** | One deployment of one scenario, played behind one report, from setup to teardown |
| **Final answer** | The player's report once they have stated it is final |
| **Player** | Whoever plays one game and hands in its report |
| **Plane** | One of the infrastructure, scenario and player planes |
| **Knob** | A setting the player may change, with its bounds (the *envelope*) |
| **Write policy** | Per node: *fixable*, *report-only* or *no access*; from v0.3 refined per file by write overrides |
| **Public validator** | A per-node check the player can run: are the rules respected |
| **Sealed check** | A GM-side check of the answer key (fault fixed or not) |
| **Evidence path** | Where a player, with their own rights, can see a fault |
| **Solvability probe** | A check, run as the player user, that a hidden fault's evidence is reachable |
| **Aging** | Making faults leave traces. From v0.3: running the system in real time before hand-over, as long as the scenario declares and at least eight hours, nothing else (D114, D132, D150); only in a scenario with scheduler nodes, a static scenario having none (D157) |
| **Aging minimum** | How long the system must run before hand-over: for a scenario with scheduler nodes, what it declares, at least eight hours (D150, D157); per fault, how long its evidence takes under the load |
| **Scenario time** | The clock a scenario's schedules are written in; the local implementation maps it onto real UTC by a whole number of hours (D129) |
| **Hand-over snapshot** | A consistent copy of every volume of a game taken at hand-over, from which a restart starts (D126, D142) |
| **Brief stop** | A brick's service stopped inside its running container through s6 while its volumes are copied for the hand-over snapshot, then started again; never a Swarm scale to zero (D147) |
| **T0** | The moment a game's load starts; its aging counts from it |
| **Lost time** | The minutes of the aging in outage, in all; up to thirty do not move the earliest hand-over (D152) |
| **Outage** | A minute of the aging when a node of the game was not running, or a scheduler wrote no per-minute summary (its process down or idle); a running scheduler writes one every minute, even with no call (D151, D152) |
| **Earliest hand-over** | When the scenario's aging minimum has passed since T0, moved later by the lost time beyond thirty minutes, and every fault instance's own minimum has passed since its planting (D152) |
| **Aged run** | A test of a release, not a game: a scenario aged for its full declared minimum to the hand-over, then played through as `player`. A one-off check, not a standing item of every release gate: v0.3's gate ran one, none is planned before v1.0 (D135, D193) |
| **Customer's time zone** | The fixed UTC offset scenario time stands at in one game, derived from the shift and filled into the story by render (D129, D151) |
| **Scheduler** | The brick running producer and consumer nodes; a node of it is a producer or a consumer by its role (D115) |
| **Query repository** | A scheduler node's file of queries written by the GM at design time: a key maps to a query, a pool, a sequence or a builder (D115, D133) |
| **Query** | One operation sent through a driver; in v0.3 always SQL against PostgreSQL (D118) |
| **Pool** | A key mapped to a list of queries: each call picks one, by weight when given (D133) |
| **Builder** | Code in the query repository returning the statements to run, given the intensity and its options (D115) |
| **Schedule** | A scheduler node's hidden scheduling script: streams, intensity, connections, timeline changes (D116, D130) |
| **Stream** | A schedule entry generating continuous traffic: a key, a rate, a traffic shape, arrivals, concurrency |
| **Fixed-time operation** | A batch, daily or nightly job running a key at a fixed time; the only scheduling players read and may change (D116) |
| **Timeline change** | A change to a stream, or a fault planted, at a fixed moment during the aging, written at design time (D127) |
| **Intensity** | A multiplier on a scheduler node's load, the scenario's, never rescaled to the playground |
| **Traffic shape** | How a stream's rate varies over the day: hourly multipliers, optionally per weekday |
| **Driver** | The pluggable part of the scheduler that turns a query into a call on a target (D137) |
| **Difficulty score** | A scenario's number of fault instances, plus three for each change from v1.2; easy 5, normal 10, hard 20 as targets (D120, D134) |
| **Write override** | A scenario setting making one of a node's writable paths fixable on an otherwise report-only node (D143) |
| **Starter pack** | What the player receives at hand-over |
| **Engine** | From v1.2: one version of a brick's tool that the brick can run (PostgreSQL 13, PostgreSQL 19). A node pins its brick's id, version and engine; without one, the brick's default |
| **Current engine** | The customer's standard, a brick's default engine; one per brick |
| **Legacy engine** | An engine past its upstream end of support, shipped on purpose as game content |
| **Pair image** | An image of a brick with two engines installed, the old serving and the new ready, for an in-place upgrade |
| **Engine catalogue** | `bricks/CATALOGUE.md`, generated by `gmctl catalogue`: every brick, its engines, their status, upstream end of life, whether built, and the faults that apply |
| **Change** | From v1.2: a requested change the players carry out on a live system, the fifth expected resolution beside *report*, *propose*, *fix* and *improve*; it counts three in the difficulty score |
| **Change mission** | Informal: a scenario whose central issue is a change |
| **Change check** | A sealed check of a change's end state, run by `gmctl check` after the fault instances' |
| **Downtime budget** | The longest write unavailability the customer accepts for a change; downtime is measured from the producers' logs, never declared |
| **Mapping** | A schema mission's table of legacy columns to new ones, `mapping/v<n>.yaml`, handed to the players as Markdown; its revisions are scheduled handouts |
| **Reference migration** | The GM's own run of the last mapping on the legacy data, whose figures the change checks compare the target with |
| **Control panel** | From v1.2: the bastion's page through which players ask the customer's teams for actions |
| **Button** | One request to one team, declared by the scenario |
| **Action** | What the game does when a button is pressed, from the fixed action catalogue |
| **Template** | A named, ready-made group of buttons and states; `cutover` is the first |
| **Routine panel** | The default panel of a scenario with scheduler jobs: "Run a job now", and "Run a report now" where there are periodic reports |
| **Press log** | The GM-side record of every press, refusal, action and state change (`panel-events.yaml`) |
| **Scheduled handout** | A file delivered on the bastion at a set scenario time during play, announced on the home page |
| **Scheduled release** | An application release deployed on scheduler nodes at a set scenario time, held while they are frozen |
| **Application team** | The customer's team owning the applications, the panel's usual team in a change mission |
| **Provider move** | From v1.3: a change moving a database between self-managed PostgreSQL and a Fogbank managed server; the change kind `provider-move` |
| **Self-managed** | A `postgres` node the players administer with a superuser: a node with no provider, or a Fogbank `vm` server |
| **Into managed / out of managed** | The two directions of a provider move |
| **Replication switch** | A managed server's parameter set's `fogbank.logical_replication`, static, which opens logical replication on it |
| **Replication role** | A role the provider creates on a managed server, with `REPLICATION`, for one database and one destination node |
| **Staged password** | A new password the application team holds for a target node, which the next repoint to that node uses |
| **Data transfer out** | Egress: data leaving Fogbank for a node outside it, priced per GiB on the price list, not metered |
| **Exit waiver** | Fogbank's terms waiving data transfer out for a customer leaving entirely |
| **Retirement** | A provider move's source reported for decommissioning, with its monthly saving |
| **Out of bounds** | From v1.3: an act forbidden whatever it achieves (a host the players were not given, a physical replication command against a managed server), detected and judged at the final answer, never blocked |
| **Server-side code** | From v1.4: functions, procedures and triggers stored in the database, in SQL or PL/pgSQL |
| **The PL/pgSQL module** | From v1.4: the optional part of a game that brings more server-side code and the faults planted in it; on with the `plpgsql` option |
| **`plpgsql` option** | From v1.4: the `postgres` brick option a node chooses to carry the module: `options: [plpgsql]` |
| **Module material** | From v1.4: the server-side code a domain or purpose adds only on a node choosing the option |
| **Aging class** | From v1.4: a trap's class by when its evidence exists: **S** (short: in the catalogs, or reproducible on demand), **T** (tail: statistics, the log or a job's runs, which start at the clean restart), **R** (real load: needs concurrent writers or hours of growth) |
| **Collision fault** | From v1.4: a two-layer fault where the textbook fix for one trap breaks another part of the system; the sealed check judges both |

## Scope

In scope:

- A growing **catalog** of bricks and fault definitions (see
  [bricks-and-faults.md](bricks-and-faults.md)).
- A defined **scenario format**, **brick definition** and **fault
  definition**, enforced by skills plus templates (see
  [formats.md](formats.md), D5, D21).
- **Scenario design or generation** by the GM, from an optional brief,
  written as a self-sufficient scenario folder (see
  [scenario-lifecycle.md](scenario-lifecycle.md)).
- Deployment on the playground declared at setup (swarm, hosts, capacity)
  through a local implementation that fits the scenario to it, aging,
  hand-over, the game itself, the GM's feedback, and teardown.
- Scripts and small apps supporting the above. Which steps are scripts and
  which are agent judgment: O2.

Out of scope:

- A designed player interface. Players report to the GM in the GM session
  (see [scenario-lifecycle.md](scenario-lifecycle.md), "End of the game").
- Adversarial play: defending the game against players who try to break it.
- Large data volumes or complex schemas.
- Who sits behind a report, and how a class shares one game (D8).
- Running on, or testing against, an existing production swarm (see
  [platform.md](platform.md)).

### Versions

Scoped separately, each in its own page (D4):

- **v0.1, the first milestone** (wave 1): a single hand-specified
  PostgreSQL node scenario, end to end: a static database, no load
  producer, no monitoring. Its goal is to settle the GM stance
  ([gm-stance.md](gm-stance.md)). See
  [versions/v0.1/README.md](versions/v0.1/README.md).
- **v0.2 to v0.6**: monitoring, then producers and consumers, then
  purposes, side usage and transformations, with a first cut of the
  customer's data governance (D47, recast by D190; D191), then domain
  definition, a veterinary clinic franchise its worked example (D192,
  D233), then the bastion as the players' main activity point (D71).
- **v0.7**: the game assistant, the GM and the assistant as agents, and
  `main` as the game branch (D549, D564).
- **v1.0, the first release**: the full pipeline, producer -> database ->
  transformation -> database -> consumer, plus monitoring tools and the
  bastion. See [versions/v1.0/README.md](versions/v1.0/README.md).
- **Beyond v1.0**: other databases and tools (TimescaleDB, columnar
  databases, MySQL…).

The whole roadmap is in [versions/README.md](versions/README.md).

The scenario format, brick definition and fault definition are designed
from the start to express the v1.0 pipeline, even though v0.1 exercises a
single node (see [formats.md](formats.md)).

## Prior art

A private earlier project, a docker compose PostgreSQL workshop lab, is
inspiration, not a base. Practices that transfer:

- No bind mounts; configuration baked into images. This works with a remote
  Docker engine and with Swarm, where bind mounts point at the host's disk.
  Superseded here by generic images plus scenario files delivered as
  Swarm configs (D11), so that player-edited, per-scenario configuration
  works.
- One image per engine version for both server and client tools, so
  versions stay consistent.
- Secrets only through environment variables or generated `.pgpass` files.
- A continuous load generator, and a separate GM-only file listing the
  deliberate traps.
- Monitoring and reporting tools in the stack (pgwatch, Grafana, pgCluu,
  pgBadger) and a backup tool (pgBackRest).

Candidate technologies (not a commitment; choice per role: O11): PostgreSQL
(primary, standby, PITR, pgBackRest, PgBouncer), MySQL, DuckDB, TimescaleDB,
dbt, pgwatch, Grafana, pgBadger / pgCluu, a message queue for producers
(NATS, Redpanda, …).
