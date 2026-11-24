# The players' control panel: draft

Status: draft v2 (research, 2026-11-24). This is a game tool of its own.
Migration missions are one of its uses
([migrations-draft.md](migrations-draft.md) §6).

The owner's rulings on the panel, all 2026-11-24:

- VM-Q15: a control panel replaces the scripted mailbox, with "distinct
  button[s] to notify our readiness, execution and end of procedure
  from our side, and triggering whatever procedure need to be done on
  the backend side".
- On the first button set: "buttons (number and value) need to be
  polished a bit, these were just propositions. the usage of this
  command pannel need to be well documented as well."
- On the polished set: "honest for the button, i'd leave that to the GM
  to decide. depending on the mission/fault we may need more or less
  interactions. (i clearly see starting batch processing for report
  manually, etc) So maybe that could become a tool in itself for some
  specific game purposes."

**What is settled by those rulings:**

- The GM decides a scenario's buttons when designing it, as it decides
  its faults (the specs give catalogues, the GM picks).
- The panel is a general tool on the bastion, not only a migration's.
- Its usage must be documented.

Everything else here is proposed. The owner's questions are VM-Q24 to
VM-Q27 in [open-questions.md](open-questions.md).

**Terms.**

- In the game, the players address **the customer's teams**: the
  application team (the dev team in the owner's words), a reporting
  team, an operations team, as the scenario names them.
- A **button** is one request to one team.
- An **action** is what the game does when a button is pressed, from a
  fixed catalogue.
- A **template** is a ready-made group of buttons. The first is
  `cutover`.

## 1. What the panel is for

Players sometimes need a customer's team to do something they may not
do themselves: run a job outside its schedule, hold a release, switch
an application to another database. Today they can only write it in
their report. The panel lets them ask during the game and see the
consequences, without the GM agent taking any part: the panel is game
machinery, like the scheduler.

Uses, all optional, all the GM's choice per scenario:

| Use | A button such as | Builds on |
|---|---|---|
| **A report run on demand** | "Run a monthly report now" (for a month chosen from a list) | v0.5's periodic reports, past periods planted (D265). D269 wanted it on an instance spawned for the occasion, so the live setup is barely disturbed. That stays the target once the fake cloud can spawn one. Until then it runs where the scenario says, and disturbing the live setup is part of what players weigh |
| **Rerun a failed job** | "Rerun last night's export" | the scheduler's jobs and their logs |
| **Pause or resume a producer** | "Pause the shop's imports" | a producer's streams, for a maintenance the players need |
| **Hold or request a release** | "Freeze releases", "Deploy the new release" | the application's scheduled releases (§3) |
| **A cutover** | the `cutover` template (§4) | migration missions (migrations-draft §6) |

The panel is in an audit scenario's toolbox too. An audit whose report
is wrong can let the players rerun it after their fix and show the
corrected figures. A stuck queue can be drained by asking for a job to
run.

## 2. Declaring a panel

### 2.1 Two places: the system as designed, and the GM's judgement

- **`scenario.yaml`, top-level `panel:`**: the customer's teams and
  buttons as the customer's organisation offers them. This is the
  system as designed, like the topology. The player documentation is
  generated from it (§6.2). It never names a fault.
- **`gm/answer-key.yaml`, `panel:`**: the GM's side, keyed by button id.
  It holds each button's `valid_when` checks, what the answer expects
  (presses, order, timing) and how a press is judged. A `change` entry
  (migrations-draft §4) refers to it for its cutover.

A fault never lives in the button. It lives in what the action finds
when it runs: a broken release folder, a job script with a bug, a
report run that reveals planted data. The fault's own injection plants
it, as any fault is planted (§7.4).

### 2.2 `scenario.yaml`

```yaml
panel:
  teams:                                   # in-world names, as players see them
    app:       "Application team"
    reporting: "Reporting team"
  states:                                  # optional: a state machine shared by stateful buttons
    initial: not-started
    names: {not-started: "Not started", frozen: "Frozen", stopped: "Application stopped",
            on-target: "Running on records-new", closed: "Closed"}
  use:                                     # templates, expanded by the loader (§4)
    - template: cutover
      apps: [shop-orders, shop-web, reports]
      source: {node: records, label: "records"}
      target: {node: records-new, label: "records-new"}
      maintenance: refuse
      releases: {legacy: releases/legacy/, new: releases/pg19/}
      held_jobs: [reports/nightly-report]
      # any default may be overridden here, button by button (§4)
  buttons:
    - id: run-monthly-report
      team: reporting
      label: "Run a monthly report now"
      description: >-
        Asks the reporting team to run the monthly activity report for a
        month you choose, outside its schedule. It runs on the reporting
        server and posts as the scheduled run does.
      choice:                              # optional; a closed list, never free text (VM-Q24)
        name: month
        label: "Month"
        values: last-12-months             # or an explicit list
      valid_in: any                        # any | a list of states
      moves_to: null                       # stateless
      repeatable: true                     # may be pressed again once the last run completed
      confirm: "This runs the report now, during business hours. Continue?"
      actions:
        - run-report reports/monthly-activity period={month}
      delay: 0m                            # the action's own run time comes on top
      ack:
        running:  "Running the {month} report since {time}"
        done:     "The {month} report completed at {time}"
        failed:   "The {month} report failed at {time}; see its log"
```

### 2.3 `gm/answer-key.yaml`

```yaml
panel:
  run-monthly-report:
    valid_when: [checks/feeder-fixed.sh]   # recorded at the press, never blocking (§5)
    expected: {press: after-fix, choice: {month: "2026-03"}}
    judged: >-
      a rerun for March after the feeder's fix shows the corrected
      census; a rerun before the fix reproduces the error
  cutover-start:                           # template buttons are named <template>-<button>
    valid_when: [checks/rows-match.sh, checks/sequences-ahead.sh]
```

### 2.4 A button's fields

| Field | Required | Meaning | Players see it |
|---|---|---|---|
| `id` | yes | unique in the scenario; the log's key | no |
| `team` | yes | one of `teams` | yes |
| `label` | yes | short, imperative, one meaning | yes |
| `description` | yes | one or two sentences in the team's words: what the team will do | yes |
| `choice` | no | one closed list (a period, a node, a release name), no free text (VM-Q24) | yes |
| `valid_in` | no | `any` (default) or the states it may be pressed in | as greyed or not |
| `moves_to` | no | the state after its actions complete; null: stateless | the state shown |
| `repeatable` | no | false (default): once in the game; true: again after completion | yes |
| `confirm` | no | a confirmation text, shown once before the press | yes |
| `actions` | yes | one or more actions from the catalogue (§3), in order, with arguments | no: only the description and ack |
| `delay` | no | game time added before completion ("the rollout takes two minutes") | as the running state |
| `ack` | no | texts for `running`, `done`, `failed`, with `{time}`, `{choice}` placeholders; defaults generic | yes |

## 3. The action catalogue (fixed game-wide, extensible by a build)

An action is code in the panel's GM-side loop, run through the exec
verb on scheduler nodes, as the fake cloud's provider applies a resize.
A new action means a build: code, tests, and a catalogue entry with its
documentation. It never comes from a scenario. That keeps the panel
safe (no arbitrary command behind a button) and documentable.

| Action | Does | Changes the load | Notes |
|---|---|---|---|
| `run-job <node>/<job> [args]` | runs a scheduler job now, outside its schedule, as its fixed-time operation would | yes | rerun a failed job; drain a queue |
| `run-report <node>/<report> period=<p> [on=<node>\|spawned]` | runs a periodic report (D265) for a past period | yes | `on=spawned` needs the fake cloud's spawn (D269), so it comes later; until then a scenario names the node |
| `pause-producer` / `resume-producer <node> [stream]` | stops and restarts a producer's streams | yes | a pause shows as the producer's own idle minutes, not as errors |
| `pause-jobs` / `resume-jobs <node>/<job>...` | holds and releases scheduled jobs | yes | the freeze's companion |
| `freeze-releases` / `unfreeze-releases <apps>` | holds the apps' scheduled releases and schema changes during play | yes | a scenario may schedule a release (§7.2) |
| `deploy-release <apps> <release>` | switches apps to a named release (query repository, jobs, scripts) | yes | the release folders are the scenario's |
| `repoint-apps <apps> <node>` | points the apps' database connection at a node | yes | |
| `maintenance-on` / `maintenance-off <apps> [refuse\|hold]` | the apps' streams stop (calls fail, or wait up to a timeout) | yes | marks an outage start and end for the downtime measure |

Every action writes its start and end, and its result, to the press log
(§5). Except where noted, each needs the scheduler to accept live
operations it does not accept today (log.md L1): a job run on request,
a release switch, a connection switch, a maintenance mode. That
scheduler work is the panel's main build cost.

## 4. Templates: `cutover`

A template is a named group of buttons, states and defaults. A scenario
expands it with `use:` and may override any part. The GM keeps the last
word (owner ruling). `cutover` is the recommended default for a
`change` mission's cutover (migrations-draft §6). It comes from the
steps of a real production cutover where the DBA asks the application
team to act:

| Step of a real cutover | Whose | In the template |
|---|---|---|
| Change freeze: no release, no schema change, jobs held | application team, on the DBA's word | **Freeze changes** |
| Pre-checks, rehearsal, initial copy or sync | DBA | no button: the players' own work |
| Go/no-go | both | Stop is the go; Close from Frozen is the no-go |
| The application stopped or drained | application team | **Stop the application** |
| Final sync, data moved, validation | DBA | no button |
| Hand back: the application on the migrated database | application team | **Start the application on `<target>`** |
| Roll back | application team, on the DBA's word | **Roll back to `<source>`** |
| End: freeze lifted, held jobs released | application team | **Close the change** |

| Button (`cutover-…`) | Label | Valid in | Actions (defaults) | Moves to |
|---|---|---|---|---|
| `freeze` | Freeze changes | not-started | `freeze-releases`, `pause-jobs <held_jobs>` | frozen |
| `stop` | Stop the application | frozen | `maintenance-on <apps> <maintenance>`; delay 1m | stopped |
| `start` | Start the application on `<target>` | stopped | `deploy-release <apps> new` (when `releases` has one), `repoint-apps <apps> <target>` (when it is another node), `maintenance-off`; delay 2m | on-target |
| `rollback` | Roll back to `<source>` | stopped, on-target | `deploy-release <apps> legacy`, `repoint-apps <apps> <source>`, `maintenance-off`; delay 1m | frozen |
| `close` | Close the change | frozen, on-target | `resume-jobs`, `unfreeze-releases` | closed |

Template defaults, which the GM may change per scenario:

- **Roll back stays available after Start, until Close**: a real team
  can roll back for a while after the hand-back. Writes made on the
  target are then the players' problem. An override can limit it to
  `stopped`.
- **The application team acknowledges completion only**, "Running on
  records-new since 14:09", never a verdict such as "smoke test
  passed". Whether the application works is read in its logs and
  dashboards. An override can add a verdict, for an easier game.
- **Confirmation** on Stop, Start and Roll back.
- **Every button present**. A mission may drop one: a blue/green
  cutover through the players' own pooler may need only Freeze and
  Close. Dropping one can itself say something, so §7.4's guidance
  applies.

The earlier VM-Q20 (this set), VM-Q21 (roll back after Start) and VM-Q23
(completion only) are these defaults now, not owner questions
(open-questions.md).

## 5. Fixed game-wide: behaviour, look, log, stance

What every panel does, whatever its buttons:

- **Look**: a **Control panel** section on the bastion's home, beside
  Access, Sites and Documents, only in a game whose scenario declares a
  panel. The page is `/panel/`, so `panel` joins `docs`, `reports` and
  `status` among the front's reserved paths. The tools password covers
  it, as it covers the whole front. One card per team holds its
  buttons, each with its label and description. Above them sits the
  state, when there is one, and since when. Below them, the history.
  Times are in the customer's time zone (D129).
- **Greyed buttons**: a button outside its `valid_in` states, a
  non-repeatable one already pressed, and every button while an action
  of the same team is running.
- **Running actions**: the button's `ack.running` text, its start time,
  and a spinner. The other teams' buttons stay available. An action is
  never interrupted.
- **Presses**: the first press wins. A duplicate or stale press (two
  players, an old page) is refused, logged, and answered "not
  available: <reason>". A `confirm` is asked once.
- **Early presses**: accepted. The panel checks order (states), never
  readiness. `valid_when` results are recorded GM-side and judged at
  the end, never shown and never blocking.
- **What comes back**: the `ack` texts and the times, nothing else.
- **The press log**, GM-side, in the game's local implementation
  (`panel.log`), one JSON object per line:

  ```json
  {"at":"2026-12-02T14:02:03Z","scenario":"14:02","event":"press","button":"cutover-stop","team":"app","from":"frozen","choice":null,"valid_when":[{"check":"subscription-caught-up","exit":0,"reason":"lag 0 bytes"}]}
  {"at":"2026-12-02T14:02:03Z","scenario":"14:02","event":"action","button":"cutover-stop","action":"maintenance-on","status":"started","outage":"start"}
  {"at":"2026-12-02T14:03:03Z","scenario":"14:03","event":"state","state":"stopped"}
  {"at":"2026-12-02T15:10:44Z","scenario":"15:10","event":"press","button":"run-monthly-report","team":"reporting","choice":{"month":"2026-03"},"valid_when":[{"check":"feeder-fixed","exit":1,"reason":"the census still counts at 00:30"}]}
  {"at":"2026-12-02T15:10:50Z","scenario":"15:10","event":"refused","button":"cutover-close","from":"stopped","reason":"not valid in stopped"}
  ```

- **The state file**, on the bastion (`/run/gm/panel/state.json`,
  player-readable): the state and since when, each button's
  availability, the running actions with their `ack.running` text, and
  the history of presses and completions. It never holds `valid_when`,
  `expected` or action names. The page renders from it; the game
  assistant reads it.
- **How a press travels**: the fake cloud's console path (fake-cloud
  draft §2, §8). A small handler behind nginx writes the press to a
  spool on the bastion, and the GM-side loop pulls it through exec,
  runs the actions and writes the state back. It is built once for
  both. There is no new door into the infrastructure plane.
- **The GM agent only stops the game.** It never presses, never runs an
  action, and never answers through the panel. The loop does all of
  it, from the scenario's declarations.

### 5.1 What the log feeds

- **Downtime** (migrations-draft §3): actions marked `outage: start`
  and `outage: end` (`maintenance-on` and `-off`) bound the planned
  outage. The measured outage comes from the producers' logs, and errors
  outside the planned outage are unplanned.
- **Evaluation**: the answer key's `panel:` entries name what is
  expected and how a press is judged. The GM reads the log at the final
  answer, and the feedback quotes press times. The scenario document
  shows the panel and, after the game, the log's summary.

## 6. Player documentation

### 6.1 The generic page (written once)

Served at `/docs/panel` in every game with a panel, listed under
**Tools**, and linked from the panel ("How the panel works"). It is part
of the bastion brick's player material. It names no button of any
scenario. Checked against `game-mode/spoiler-words`: no hit.

---

#### The control panel

Some things on the customer's systems are not yours to do. The
applications, their releases, their scheduled jobs and their reports
belong to the customer's teams. When you need one of those teams to act
(run a report now, hold a release, restart an application on another
database), you ask through the **control panel**: the home page's
**Control panel**, at `/panel/`.

The panel lists, team by team, what each team offers to do on request.
Each button says what the team will do. Below them, the history shows
every request, who acted, and when it started and completed, in the
customer's time zone. What this game's panel offers is described in
**This game's control panel** (`/docs/panel-game`).

##### How buttons behave

- A button is greyed when it isn't available: the team is busy with
  your previous request, the request makes no sense in the current
  state, or it can only be asked once and already was.
- Some requests ask you to confirm first, and some let you choose an
  option from a list (a month, a release).
- Some requests change a **state** the panel shows: for example "Frozen"
  or "Application stopped". Buttons are available in the order the
  state allows.
- While a team is working, the panel says what it is doing and since
  when. Its buttons wait until it has finished. Requests are never
  interrupted.
- If two of you press at once, the first request counts. The second is
  refused with the reason.

##### What the panel does not do

- It doesn't check your work. The team does what you ask, when you ask.
  If you ask too early, it happens too early.
- It doesn't tell you whether the result is right. It tells you that
  the team has finished. Check the result yourself: the logs, the data,
  the dashboards.
- It doesn't do your part. Anything you can do with your own access,
  you do yourself.

##### Good practice

- Read what a button does before pressing it, and know why you need it.
- Plan the requests that disturb the customer (a stop, a run during
  business hours) and keep them short.
- After each request, check its effect before the next one.
- Write in your report what you asked, when, and what you saw. The
  history helps.

---

### 6.2 The game's page (generated per scenario)

`player/panel.md`, served at `/docs/panel-game`, is generated by a GM
skill (`control-panel`) from `scenario.yaml`'s `panel:` alone, after the
template expansion. It works like the `data-register` and
`network-overview` skills: never edited by hand, regenerated rather
than reconciled, and opening with `generated_from:` digests that the
loader checks for staleness.

It holds:

- the teams;
- one entry per button: its label, team, description, choice (its
  label and values), whether it asks to confirm, whether it can be
  asked again, and the states it is available in;
- the states and their order, drawn as a diagram when there are any;
- for a template, the template's own player text (the cutover's
  walkthrough below).

**Spoiler-safe by construction:**

1. **Its only input is `scenario.yaml`'s `panel:`** and the templates'
   player texts. It never reads the answer key, `valid_when`, `expected`,
   the action names or their arguments.
2. **The loader lints the player fields** (`label`, `description`,
   `choice` labels, `confirm`, `ack`):
   - against `game-mode/spoiler-words`;
   - against every fault instance's fault id, its title and its
     parameter values in the answer key.

   A match refuses the scenario.
3. **The designed-system rule**: a button must make sense in the
   scenario with no fault planted, as the network overview describes the
   system as designed (D483). The loader cannot check this; the GM
   skill states it and the GM applies it (§7.4).

Example, generated for the `cutover` template plus the report button
above:

---

#### This game's control panel

**Application team**

- **Freeze changes**: the team stops releasing and changing its
  schemas, and holds its scheduled jobs (here: the nightly report).
  Available at the start.
- **Stop the application**: the team puts the application in
  maintenance, and its writes stop until you start it again. Asks to
  confirm. Available once frozen.
- **Start the application on records-new**: the team switches the
  application to records-new, with its new release, and starts it.
  Asks to confirm. Available once the application is stopped.
- **Roll back to records**: the team puts the application back on
  records, with its previous release, and starts it. The freeze stays.
  Asks to confirm. Available once the application is stopped, and after
  the start until the change is closed.
- **Close the change**: the team lifts the freeze and releases the held
  jobs. Available when frozen, or once running on records-new. After
  it, the change's buttons are locked.

States: Not started → Frozen → Application stopped → Running on
records-new → Closed (Roll back returns to Frozen; Close from Frozen
ends the change without carrying it out).

A typical cutover:

1. Freeze.
2. Prepare: copy or sync your data.
3. At the agreed time, Stop.
4. Finish the move and check the data.
5. Start.
6. Watch the application.
7. Close, or Roll back if it is wrong.

Your downtime runs from Stop to Start.

**Reporting team**

- **Run a monthly report now**: the team runs the monthly activity
  report for a month you choose (the last twelve), outside its schedule.
  It runs on the reporting server and posts as the scheduled run does.
  Asks to confirm. Can be asked again once the last run has finished.

---

### 6.3 Where players find it

- **The home's Control panel section** links to `/panel/`,
  `/docs/panel` and `/docs/panel-game`.
- **Starter pack and README**: the README names the panel in one line
  when the scenario has one.
- **The issues**: a `change` issue tells the players to coordinate with
  the application team through the panel.

## 7. GM and scenario author's side

### 7.1 The schema

The fields are in §2.4, the two places in §2.1, and the loader's checks
below:

- every `team` is declared;
- every action is in the catalogue (§3), with valid arguments naming
  existing nodes, jobs, reports and release folders;
- every state named is declared, and every `moves_to` is reachable;
- every `valid_when` script exists;
- the player fields pass the lint (§6.2);
- the answer key's `panel:` names only declared buttons.

### 7.2 Scheduled releases and handouts

A scenario may schedule events during play that the panel interacts
with:

- **an application release** at a scenario time, which
  `freeze-releases` holds;
- **a handout** dropped on the bastion (migrations-draft §8.3), which
  needs no button.

Both are declared in `scenario.yaml` beside the panel. The amendment in
§8 covers them.

### 7.3 Choosing buttons

- Start from what the customer's teams would plausibly offer a DBA
  contractor for this system: run a report, rerun a job, pause an
  import, the cutover for a change.
- Prefer a template when one fits. Override its defaults only for a
  reason the scenario states (an easier game, a story constraint).
- Keep the set small. Every button is one request, one team, one
  meaning.

### 7.4 Designing buttons for a fault without giving it away

- **The button is routine; the fault is in what it finds.** "Run a
  monthly report now" exists because reports exist, not because March's
  is wrong. The planted error is in the data, or in the feeder, as the
  fault plants it.
- **Offer the routine set, not the one button that matters.** If one
  job's rerun is the fix's proof, offer "Rerun a job" for every job of
  that node (a `choice` of jobs), not only that job.
- **Describe in the team's words**, never a symptom: "runs the export
  now", not "runs the export that has been failing".
- **Don't add or drop a button only because of a fault.** Apply the
  designed-system rule (§6.2): a button that only makes sense when the
  fault is planted gives the fault away.
- **Put the judgement in the answer key**: `valid_when` checks whether
  the press came after the fix, and `expected` says what a good use
  looks like.

### 7.5 The scenario document

The `scenario-document` skill's template gains a "Control panel"
section with the declared teams and buttons, the template overrides and
the answer key's `panel:` entries.

## 8. The stance, and D117 and D131

Checked against [gm-stance.md](../../gm-stance.md), "During the game":

- **Stop only**: kept. The GM agent takes no action; the loop is
  machinery, like the scheduler.
- **The report is the only interaction with the GM**: kept. A press
  goes to a customer's team, and only fixed acknowledgements come back.
- **D48 (the GM in character)**: not engaged.
- **No events outside the schedule (D117, D131)**: changed, now for
  every scenario with a panel, not only `change` missions. Proposed
  wording:

  > In a scenario with a control panel, the actions its buttons run when
  > players press them, and the scenario's scheduled releases and
  > handouts, are part of the schedule. They are declared at design
  > time, drawn from the game's action catalogue, and run by the game's
  > machinery. Nobody else, GM or player, triggers, pauses or speeds up
  > the load, and the GM agent's only action during play stays stopping
  > the game.

- **D269** ("run March's report now" on a spawned instance, later):
  `run-report` is the panel's form of it. Running it on the live setup
  before the fake cloud can spawn an instance revises D269's "on an
  instance spawned for the occasion" (VM-Q26).

## 9. The game assistant

- **It learns the panel from the players' pages**: the generic one and
  the game's own, read as the player from the documentation site's
  sources on the bastion. Never the answer key.
- **It reads the state file**, so it can coach on timing ("you are
  frozen and your sync has caught up; Stop is next when you're ready").
- **It never presses a button.** A request to a customer's team is the
  players' decision. Both of its definitions gain the line "the control
  panel's buttons are the players' to press, never yours", in the same
  commit (CLAUDE.md, "Two dialects").

## 10. Build cost and place

- **The panel**: the handler and spool, shared with the fake cloud's
  console; the GM-side loop; the page; the generic doc; the generator
  skill and lint; the press log. Moderate.
- **The scheduler's live operations** the catalogue needs (a job run on
  request, maintenance, a release switch, a connection switch):
  moderate. This is the main cost.
- **Proposed place**: on its own, **before** the `change` resolution,
  since audit scenarios use it too (a report run, a rerun). The first
  catalogue would be `run-job`, `run-report`, `pause-producer` and
  `resume-producer`, with `cutover`'s actions arriving with the first
  `change` mission (VM-Q25).
