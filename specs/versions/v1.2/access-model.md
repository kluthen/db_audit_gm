# db_audit_gm v1.2 — Access model

Status: companion of the [master spec](master-spec.md), consolidated
2026-11-24, approved by the owner with it the same day ("it's
approved"). Amended the same day by the settlement of v1.2's overlaps
with v1.1 (spec D679, under the owner's delegation): it revises v1.1's
access model; its machine actor is `panel`, named in v1.1's style; the
`panel` CLI and the `gm-panel-press` wrapper; the press through v1.1's
request machinery. The front's open access since `bastion` 0.8.0 is
written in (spec D675, D685), and the ports' reach (spec D686).
Amended on 2026-12-03 against v1.1 as built (spec D770): the request
limits option covers presses (7). Amended on 2026-12-04 by the
owner's ruling on O369 (spec D820): the players' standby build (1, 4
to 7, 12).

It revises [v1.1's access model](../v1.1/access-model.md), the access
model in force before v1.2, itself a delta on the access in force at
v1.0's release (v0.7's model, changed by D675 and D676). That stays in
force for v1.2 games in everything this document does not change. This
document states only what v1.2 adds or changes. Where they disagree,
this one wins.

## 1. Purpose and scope

v1.2 changes three things about who may do what in a game:

- **The players' control panel**: players may ask the customer's teams
  for actions, which the game's machinery carries out.
- **Change missions**: players may carry out changes on the customer's
  databases, within the rights they already had. In an in-place
  upgrade, two new wrappers let them run the upgrade as the database
  server's own account. On a node the scenario marks for it, a third
  lets them rebuild the node as a copy of another server, a standby
  (spec D820).
- **The game assistant** reads the panel and never acts through it.

Not covered here:

- the fiction's own staff and roles inside the customer's data;
- the repository's branches;
- the playground's infrastructure. Those stay as earlier versions set
  them.

## 2. Actors

The earlier actors stand: `initiator`, `player`, `session-participant`,
`gm`, `assistant`, `network-visitor`, and v1.1's `provider`. One
machine actor is added, named in v1.1's style:

| Actor | Definition | How acquired | Stacks? |
|---|---|---|---|
| `player` (changed) | Whoever plays the game, on the bastion and its web front | Given the bastion's address and ports at hand-over; no password, every credential the tools need on the home's Access section (spec D675) | No change |
| `assistant` (changed) | The game assistant agent, acting with the player's access within its stance | Started by a player | No: exclusive |
| `gm` (unchanged) | The GM agent; during play its only action is stopping the game | Started by the initiator | No: exclusive |
| `network-visitor` (unchanged) | Anyone outside the playground's network. The bastion's ports are never published beyond it; whoever reaches them acts as a `player`, a known gap accepted on the trust line (spec D686) | Default | No: exclusive |
| `panel` (new, non-human) | The panel: game machinery on the GM's side like v1.1's `provider`, the loop that claims the panel's requests and runs the scenario's declared actions | Started at the hand-over, as a systemd user unit of its own, for a game whose scenario declares a panel; stopped at teardown | No: exclusive; it is not the `gm` agent |

**The customer's teams** named on the panel (the application team, a
reporting team) are not actors. They are in-world labels on the
`panel`'s actions.

Roles are **scoped to one game**.

## 3. Role assignment and lifecycle

- **`panel`** exists only in a game whose scenario declares a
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
| The `panel` CLI's `state` and `history` | `run` |
| A panel button (the page's form, or `panel press`, both through `gm-panel-press`) | `press` |
| The panel's spool on the bastion (`/var/spool/panel/requests/`) | write a press (only through `gm-panel-press`); claim and remove (`panel`) |
| The panel's documentation (`/docs/panel`, `/docs/panel-game`) | `view` |
| The press log (GM-side) | `read` |
| The scenario's declared actions | `run` |
| The pair image's wrappers (`gm-pg-switch`, `gm-pg-upgrade`) on a pair-image node | `run` |
| The standby build's wrapper (`gm-pg-basebackup`) on a node marked for it | `run` |
| The change handouts (schemas, the mapping and its revision, as Markdown files) on the bastion | `read` |
| The scheduler nodes' live operations (job run, producer pause, maintenance, release switch, repoint) | `invoke` |

## 5. Permission matrix

**The control panel's page and state file**

| Operation | `player` | `assistant` | `gm` | `panel` | `network-visitor` |
|---|---|---|---|---|---|
| `view` the page | `on-front` | deny (by stance) | allow | deny | deny |
| `view` the state file | `on-bastion` | `on-bastion` | allow | allow (writes it) | deny |
| `run` `panel state`, `panel history` | `on-bastion` | `on-bastion` | allow | — | deny |

**A panel button**

| Operation | `player` | `assistant` | `gm` | `panel` | `network-visitor` |
|---|---|---|---|---|---|
| `press` | `available` | deny (by stance) | deny (by stance) | deny | deny |

**The panel's documentation**

| Operation | `player` | `assistant` | `gm` | `panel` | `network-visitor` |
|---|---|---|---|---|---|
| `view` | `on-front` | `on-bastion` | allow | deny | deny |

**The press log**

| Operation | `player` | `assistant` | `gm` | `panel` | `network-visitor` |
|---|---|---|---|---|---|
| `read` | deny | deny | allow | allow (writes it) | deny |

**The scenario's declared actions**

| Operation | `player` | `assistant` | `gm` | `panel` | `network-visitor` |
|---|---|---|---|---|---|
| `run` | deny (only by pressing) | deny | deny during play | `declared` | deny |

**The scheduler nodes' live operations**

| Operation | `player` | `assistant` | `gm` | `panel` | `network-visitor` |
|---|---|---|---|---|---|
| `invoke` | deny | deny | `not-in-play` | `declared` | deny |

**The pair image's wrappers**

| Operation | `player` | `assistant` | `gm` | `panel` | `network-visitor` |
|---|---|---|---|---|---|
| `run` | `fixable-node` | deny (by stance) | allow | deny | deny |

**The standby build's wrapper**

| Operation | `player` | `assistant` | `gm` | `panel` | `network-visitor` |
|---|---|---|---|---|---|
| `run` | `marked-node` | deny (by stance) | allow | deny | deny |

**The change handouts**

| Operation | `player` | `assistant` | `gm` | `panel` | `network-visitor` |
|---|---|---|---|---|---|
| `read` | `on-bastion` | `on-bastion` | allow | deny | deny |

## 6. Conditions

| Condition | Holds when |
|---|---|
| `on-front` | The request reaches the bastion's web front, which has no login since `bastion` 0.8.0 (spec D675); its ports are reached only from the playground's network (spec D686) |
| `on-bastion` | The reader is logged in to the bastion as `player`, directly or through the player's shared connection; the state file and handouts are readable by `player` |
| `available` | The button is not greyed: its `valid_in` holds for the panel's current state; it is repeatable or not yet pressed; no action of its team is running; the final answer has not been handed in |
| `declared` | The action is one the scenario's `panel:` declares for the button just pressed, with those arguments, from the game-wide catalogue |
| `not-in-play` | Before the hand-over (setup, planting and aging) or after the final answer (evaluation, teardown) |
| `fixable-node` | The node runs the pair image and its write policy is fixable; the wrappers act only within the fixed pair of data directories |
| `marked-node` | The node's scenario chooses its option `standby_build`, its write policy is fixable, it carries one engine and it is no standby the GM built; the wrapper stops the server, empties the node's own data directory, copies another server into it with `pg_basebackup` as the database server's account, options from an allow-list, and starts it |

## 7. Denial behaviour

| Operation class | Behaviour | Rationale |
|---|---|---|
| A press on a greyed button | **Visible but blocked**: the button is shown greyed with its label and description. A stale or simultaneous press is refused with "not available", the reason ("the panel is now in state X", "the team is busy", "already done") and the refusal logged | Players must see what the teams offer, and what order a procedure takes |
| A press after the final answer | Visible but blocked, every button greyed, the history kept | The game is over; the record stays readable |
| The panel page in a game without a panel | **Hidden**: no Control panel entry under Sites on the home page; `/panel/` answers "not found"; the `panel` CLI says the game has no panel | A game without a panel shows nothing of it |
| A malformed press (an unknown button, a choice off its list) | `gm-panel-press` refuses it before the spool: the CLI prints the reason, the form shows it | As v1.1's wrapper refuses a malformed request |
| The assistant asked to press | It declines in one sentence: a request to a customer's team is the players' decision. It offers what it can do: explain the button, check the state, suggest the timing | Its stance: it never acts for the players |
| A player asking the GM, during play, to run an action | The GM declines: during the game it only stops it. It points to the panel if one exists | The GM's stance |
| The pair image's wrappers outside the pair's directories | The wrapper refuses, naming the allowed directories | The players get no general `postgres` shell |
| The standby build's wrapper on a node not marked for it, or with an option off its list | The wrapper refuses before stopping anything, naming why, or the allowed options and the fixed directory | As the pair's wrappers: no general `postgres` shell, and only the node the scenario meant |

Refusals are logged in the press log, and are never rate-limited: a
retry is harmless. The one exception is the game option of v1.1's
request limits (v1.1 access model 7), which covers presses too when the
GM sets it (spec D770): over its pending limit `gm-panel-press` refuses
"too many requests waiting", the front's rate limit answers 429, and a
press from another origin is refused 403; nothing is written to the
spool or the log.

## 8. Elevation, delegation and non-human actors

- **`panel`** is a non-human actor of the infrastructure plane, beside
  v1.1's `provider`, with a unit of its own; both use v1.1's claim
  protocol and claim-and-state library.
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

- Fogbank Cloud's console, CLI and their access: v1.1's access model,
  which stands.
- MySQL nodes' access: with MySQL, in a later version.
- The customer's in-world roles and data access: the scenarios'
  governance and data register, as before.

## 11. Known gaps

- **The assistant's restraint is its stance.** Through the player's
  access it could run `panel press`, or reach the page with a browser
  a player gave it. Nothing in the system stops it. This is accepted on
  the same trust line as its other limits.
- **Players could repoint applications by hand** where their own write
  rights reach (a pooler they administer), bypassing the panel. This is
  allowed and part of play: a cutover done outside the panel is judged,
  not prevented.
- **The panel's presses ride v1.1's write path on the front** (v1.1's
  form handler, the second kind after Fogbank's requests). The wrapper
  accepts only a button id and a choice from the declared list.
- **The GM's connection reserve on PostgreSQL 13** is provided by the
  means the build chooses. Until it is built and tested, that the
  players cannot take the GM's last connections on a 13 node is a
  requirement, not yet a fact.

## 12. Changes from v1.1's access model

- New non-human actor: `panel`.
- New resources: the `panel` CLI, the `gm-panel-press` wrapper and the
  panel's spool.
- Players: `press` on the panel's buttons; `run` the pair image's
  wrappers; `run` the standby build's wrapper on a marked node (spec
  D820).
- The assistant: `view` the panel's state and documentation, never
  `press`.
- The GM: no new right during play; the scheduler's live operations
  outside play only.
