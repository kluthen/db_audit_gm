# db_audit_gm — Database Audit Game Master

A game of **live database audits**. An agent, the *game master*, builds a
realistic data stack on a Docker Swarm: databases, the applications and
jobs around them, backups, monitoring. It hands the stack over to the
players through a single bastion host, as a customer would hand its
systems over to a team of auditors.

The players do the auditor's job: map the system, check what the
monitoring says against what is really happening, find the issues the
customer already knows about and the ones nobody has noticed, fix what
they are allowed to fix, and write an audit report. The game master takes
the report and the players' final answer, evaluates them against the live
system, and gives feedback.

A game lasts up to about four hours, usually one scenario for a class,
sometimes one per student.

## The trust line

**This repository holds the game's answers.** Everything the game master
needs to set a game up and judge it is here, the game master's side of
every scenario included. Players don't read it: a player reads only what
the game hands over on the bastion, and what the game master gives them.
Some tampering can't be prevented in practice; what can't be enforced is
marked `DO NOT TAMPER`, and the players are trusted not to break the game.

## What you need

- Docker, with Swarm mode, on the machine or machines that run the game;
- Python 3 with PyYAML, and git;
- [Claude Code](https://claude.com/claude-code) or
  [OpenCode](https://opencode.ai), for the game master and the players'
  assistant.

## Starting a game

From a fresh clone of this repository, never from a checkout used for
anything else, start the game master by name, in a session of its own,
at the repository root:

```sh
git clone <this repository> db_audit_gm
cd db_audit_gm
tools/play gm
```

`tools/play gm` runs Claude Code as the game master; with OpenCode, run
`tools/play gm --opencode`, or `opencode --agent game-master`. The game
master picks or designs a scenario with you, sets the game up through
`tools/gmctl`, hands it over, keeps its stance during play, evaluates the
players' final answer, gives feedback and tears the game down.

A session started plainly is neither the game master nor the assistant:
each is started by name, and never handed work by another session.

## The players' assistant

The game assistant is an agent a player may run beside them: a
PostgreSQL DBA colleague who coaches the players through their audit,
with no knowledge of the game's answers. It never connects to a
database: it writes the SQL and the commands, and the players run them.
It never talks to the game master; the players' report reaches the game
master as ever.

**It runs on the player's side.** Each player runs it on their own
machine, from their own clone of this repository:

```sh
tools/play assistant
```

(`tools/play assistant --opencode`, or `opencode --agent game-assistant`,
with OpenCode). It runs in a session of its own, never the game
master's.

- A student playing alone runs it on their own machine, which also runs
  the game master.
- When one machine is run for the players (a teacher's), the assistant
  never runs there: each player runs it on their own machine and reaches
  the bastion over the network.
- On a classroom swarm of student laptops, each student runs it on their
  own laptop.

**Reaching the bastion.** The bastion asks for no password, so the
assistant reaches it directly, one read at a time, with the address and
port the player gives it:

```sh
ssh -p <port> player@<address> '<read>'
```

A shared connection stays possible, and optional: the player may open
one in their own terminal (`<game>` is a label of their choice), and the
assistant then runs its reads through it:

```sh
ssh -M -S ~/.ssh/dbagm-<game>.sock -fN -p <port> player@<address>
```

The assistant writes the players' report, its drafts and the tracking
files they ask for in the clone, under `play/` by default, never on the
bastion. The bastion's own documentation has a page on the assistant.

## What the game offers

Everything below is in the game today, built release by release since
v0.1.

### The customers' systems

- **Ten scenarios**, from a first audit of a single restored PostgreSQL
  server to a multi-site veterinary clinic: an online bookshop, outdoor
  shops and their marketing campaigns, a monitoring audit, a theatre's
  standby, a cycle shop's upgrade, an allotment society's migration,
  and a ferry company's moves to and from the cloud.
- **Businesses with real data**: an online shop and a veterinary
  clinic's six domains (records, lab, scheduling, housing, machinery and
  the clients' portal), loaded with realistic data and kept busy by
  their applications.
- **What the business does with its data**: twenty-two side uses of it
  (reporting, mailing, customs declarations, lab results exchanges,
  regulatory registers, head-office figures and more), each with its own
  jobs, pipelines and obligations.
- **Third parties**: partner systems, a mail provider, a customs gateway
  and an off-site archive, reached the way a real customer reaches them.
- **Systems with a past**: the stack arrives with days or weeks of
  history behind it: its logs, statistics, dashboards, backups and
  scheduled jobs show what happened before the hand-over.
- **PostgreSQL 19 and 13**, with pgaudit, pg_cron, TLS, pgBadger,
  backups and readable standbys, and the stack around them:
  PgBouncer, an application API, scheduled producers and consumers, and
  health checks.
- **Monitoring as the customer runs it**: Prometheus, postgres_exporter,
  Grafana with its dashboards and alerts, pgwatch, and node health on
  every server.
- **Governance**: the customer's data register and classification, and
  a network overview of their systems, handed to the players as the
  customer wrote them.
- **Fogbank Cloud**, a fictional cloud provider: managed PostgreSQL,
  servers, a web console and a CLI, prices and a bill that runs on the
  game's clock.
- **Missions**: upgrades between PostgreSQL versions, migrations, and
  moves of a database into or out of Fogbank's managed service, with the
  application's cutover, its credentials and a downtime budget.

### The players' side

- **One bastion**, the players' single way in: a home page of the
  customer's sites and documents, the documentation site, the handouts,
  and the report tools. No password to reach it.
- **A control panel** with the buttons the customer allows: maintenance
  windows, cutovers, running a job.
- **The game assistant**, a PostgreSQL DBA colleague who coaches the
  players, writes their SQL and commands, and helps them write their
  report.
- **An audit grid** (`references/`) to work from, and **post-mortems**
  of public database incidents, handed out after a game.

### The game master

- Designs or picks a scenario with you, sets the game up and hands it
  over, keeps its role during play, evaluates the players' report and
  final answer against the live system, and gives feedback both as the
  customer and as a teacher.
- Runs a game on one machine or across several (a classroom swarm of
  laptops, a server), restarts a game on request, and tears it down.
- Runs in Claude Code or OpenCode, as does the assistant.

## Layout

| Path | What |
|---|---|
| `.claude/agents/`, `.opencode/agents/` | The game master and the game assistant, one definition per tool |
| `.claude/skills/` | The game master's workflow skills and helpers |
| `tools/play` | Starts the game master or the assistant |
| `tools/gmctl` | The game master's command line (code in `tools/gm/`) |
| `bricks/` | The nodes a game is built from, with their players' and game master's documentation |
| `domains/`, `purposes/`, `partners/` | The customers' businesses, the side uses of their data, and the third parties they deal with |
| `faults/` | The game master's catalogue |
| `scenarios/` | The playable scenarios, the game master's side included |
| `post_mortem/` | Summaries of public database incident reports, handed out after a game |
| `references/` | The audit grid |
