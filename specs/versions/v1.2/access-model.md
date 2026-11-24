# db_audit_gm v1.2 — Access model

Status: companion of the [master spec](master-spec.md), consolidated
2026-11-24, approved by the owner with it the same day ("it's
approved").

It revises the access model of the earlier versions, the latest being
[v0.7's](../v0.7/access-model.md), which stays in force for v1.2 games
in everything this document does not change. This document states only
what v1.2 adds or changes. Where the two disagree, this one wins.

## 1. Purpose and scope

v1.2 changes three things about who may do what in a game:

- **The players' control panel**: players may ask the customer's teams
  for actions, which the game's machinery carries out.
- **Change missions**: players may carry out changes on the customer's
  databases, within the rights they already had. In an in-place
  upgrade, two new wrappers let them run the upgrade as the database
  server's own account.
- **The game assistant** reads the panel and never acts through it.

Not covered here:

- the fiction's own staff and roles inside the customer's data;
- the repository's branches;
- the playground's infrastructure. Those stay as earlier versions set
  them.

## 2. Actors

The earlier actors stand: `initiator`, `player`, `session-participant`,
`gm`, `assistant` and `network-visitor`. One machine actor is added:

| Actor | Definition | How acquired | Stacks? |
|---|---|---|---|
| `player` (changed) | Whoever plays the game, on the bastion and its web front | Given the bastion's address and the tools password at hand-over | No change |
| `assistant` (changed) | The game assistant agent, acting with the player's access within its stance | Started by a player | No: exclusive |
| `gm` (unchanged) | The GM agent; during play its only action is stopping the game | Started by the initiator | No: exclusive |
| `network-visitor` (unchanged) | Anyone reaching the bastion's published ports without the game's credentials | Default | No: exclusive |
| `panel-loop` (new, non-human) | The game's machinery: the GM-side loop that pulls the panel's requests and runs the scenario's declared actions | Started at the hand-over for a game whose scenario declares a panel; stopped at teardown | No: exclusive; it is not the `gm` agent |

**The customer's teams** named on the panel (the application team, a
reporting team) are not actors. They are in-world labels on the
`panel-loop`'s actions.

Roles are **scoped to one game**.

## 3. Role assignment and lifecycle

- **`panel-loop`** exists only in a game whose scenario declares a
  panel, and only from the hand-over to the teardown. A game restart
  stops it and starts a new one with the restarted game. The panel
  returns to its initial state, and the press log of the abandoned
  game is kept beside the restart's record.
- **Nobody grants or revokes the panel's use during a game.** Every
  `player` may press, from the hand-over to the final answer. Once the
  final answer is handed in, the panel is locked: every button is
  greyed and the history stays.
- **An action already running** when the game is stopped is abandoned
  where it stands, and the log records it as failed. Stopping the game
  is the `gm`'s one action and is never blocked by the panel.

## 4. Resources and operations (new or changed)

| Resource | Operations |
|---|---|
| The control panel's page (`/panel/`) and its state file | `view` |
| A panel button | `press` |
| The panel's documentation (`/docs/panel`, `/docs/panel-game`) | `view` |
| The press log (GM-side) | `read` |
| The scenario's declared actions | `run` |
| The pair image's wrappers (`gm-pg-switch`, `gm-pg-upgrade`) on a pair-image node | `run` |
| The change handouts (schemas, the mapping and its revision, as Markdown files) on the bastion | `read` |
| The scheduler nodes' live operations (job run, producer pause, maintenance, release switch, repoint) | `invoke` |

## 5. Permission matrix

**The control panel's page and state file**

| Operation | `player` | `assistant` | `gm` | `panel-loop` | `network-visitor` |
|---|---|---|---|---|---|
| `view` the page | `tools-password` | deny (by stance) | allow | deny | deny |
| `view` the state file | `on-bastion` | `on-bastion` | allow | allow (writes it) | deny |

**A panel button**

| Operation | `player` | `assistant` | `gm` | `panel-loop` | `network-visitor` |
|---|---|---|---|---|---|
| `press` | `available` | deny (by stance) | deny (by stance) | deny | deny |

**The panel's documentation**

| Operation | `player` | `assistant` | `gm` | `panel-loop` | `network-visitor` |
|---|---|---|---|---|---|
| `view` | `tools-password` | `on-bastion` | allow | deny | deny |

**The press log**

| Operation | `player` | `assistant` | `gm` | `panel-loop` | `network-visitor` |
|---|---|---|---|---|---|
| `read` | deny | deny | allow | allow (writes it) | deny |

**The scenario's declared actions**

| Operation | `player` | `assistant` | `gm` | `panel-loop` | `network-visitor` |
|---|---|---|---|---|---|
| `run` | deny (only by pressing) | deny | deny during play | `declared` | deny |

**The scheduler nodes' live operations**

| Operation | `player` | `assistant` | `gm` | `panel-loop` | `network-visitor` |
|---|---|---|---|---|---|
| `invoke` | deny | deny | `not-in-play` | `declared` | deny |

**The pair image's wrappers**

| Operation | `player` | `assistant` | `gm` | `panel-loop` | `network-visitor` |
|---|---|---|---|---|---|
| `run` | `fixable-node` | deny (by stance) | allow | deny | deny |

**The change handouts**

| Operation | `player` | `assistant` | `gm` | `panel-loop` | `network-visitor` |
|---|---|---|---|---|---|
| `read` | `on-bastion` | `on-bastion` | allow | deny | deny |

## 6. Conditions

| Condition | Holds when |
|---|---|
| `tools-password` | The request carries the game's tools password, as every page of the bastion's web front requires |
| `on-bastion` | The reader is logged in to the bastion as `player`, directly or through the player's shared connection; the state file and handouts are readable by `player` |
| `available` | The button is not greyed: its `valid_in` holds for the panel's current state; it is repeatable or not yet pressed; no action of its team is running; the final answer has not been handed in |
| `declared` | The action is one the scenario's `panel:` declares for the button just pressed, with those arguments, from the game-wide catalogue |
| `not-in-play` | Before the hand-over (setup, planting and aging) or after the final answer (evaluation, teardown) |
| `fixable-node` | The node runs the pair image and its write policy is fixable; the wrappers act only within the fixed pair of data directories |

## 7. Denial behaviour

| Operation class | Behaviour | Rationale |
|---|---|---|
| A press on a greyed button | **Visible but blocked**: the button is shown greyed with its label and description. A stale or simultaneous press is refused with "not available", the reason ("the panel is now in state X", "the team is busy", "already done") and the refusal logged | Players must see what the teams offer, and what order a procedure takes |
| A press after the final answer | Visible but blocked, every button greyed, the history kept | The game is over; the record stays readable |
| The panel page without the tools password | The web front's usual authentication prompt | As every page of the front |
| The panel page in a game without a panel | **Hidden**: no Control panel section on the home page; `/panel/` answers "not found" | A game without a panel shows nothing of it |
| The assistant asked to press | It declines in one sentence: a request to a customer's team is the players' decision. It offers what it can do: explain the button, check the state, suggest the timing | Its stance: it never acts for the players |
| A player asking the GM, during play, to run an action | The GM declines: during the game it only stops it. It points to the panel if one exists | The GM's stance |
| The pair image's wrappers outside the pair's directories | The wrapper refuses, naming the allowed directories | The players get no general `postgres` shell |

Refusals are logged in the press log, and are never rate-limited: a
retry is harmless.

## 8. Elevation, delegation and non-human actors

- **`panel-loop`** is a non-human actor of the infrastructure plane.
  - It acts on scheduler nodes through the platform's exec verb, as the
    GM's tools do.
  - It runs only declared actions from the catalogue.
  - It holds no credential the players gave, and no player can reach
    it except through the spool on the bastion, which carries a
    button's id and choice only.
  - It never edits the scenario or the answer key.
- **The `assistant`** acts with the player's access. It holds no
  credential of its own and does not delegate.
- **The `gm`** delegates nothing to the loop during play. The loop
  carries out what the scenario declared at design time, not the GM's
  wishes.
- **No break-glass**: no one may run an undeclared action during a
  game. Stopping the game stays available to anyone in the GM's
  session.

## 9. Audited and step-up operations

- **Audited**: every press, refusal, action start, end and result, and
  state change, in the press log, with UTC and scenario times. The log
  is evidence for the evaluation.
- **Step-up**: a button with a `confirm` asks once before the press,
  within the same session; the `cutover` template's Stop, Start and
  Roll back do. No re-authentication.

## 10. Out of scope

- The fictional cloud provider's console and its own access: its own
  research and version.
- MySQL nodes' access: with MySQL, in a later version.
- The customer's in-world roles and data access: the scenarios'
  governance and data register, as before.

## 11. Known gaps

- **The assistant's restraint is its stance.** Through the player's
  access it could reach the panel's page and press, if a player gave it
  the tools password and a browser. Nothing in the system stops it.
  This is accepted on the same trust line as its other limits.
- **Players could repoint applications by hand** where their own write
  rights reach (a pooler they administer), bypassing the panel. This is
  allowed and part of play: a cutover done outside the panel is judged,
  not prevented.
- **The panel's handler is the web front's first write path.** It
  accepts only a button id and a choice from the declared list. Its
  technology is chosen at the build, subject to the dependency check.
- **The GM's connection reserve on PostgreSQL 13** is provided by the
  means the build chooses. Until it is built and tested, that the
  players cannot take the GM's last connections on a 13 node is a
  requirement, not yet a fact.

## 12. Changes from v0.7

- New non-human actor: `panel-loop`.
- Players: `press` on the panel's buttons; `run` the pair image's
  wrappers.
- The assistant: `view` the panel's state and documentation, never
  `press`.
- The GM: no new right during play; the scheduler's live operations
  outside play only.
