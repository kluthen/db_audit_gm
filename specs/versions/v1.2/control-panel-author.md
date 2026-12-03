# v1.2 — The control panel: the GM and author's documentation

Status: companion of the [master spec](master-spec.md) (section 6),
consolidated 2026-11-24, approved by the owner with it the same day.
Amended the same day (spec D679): the press log in the form of v1.1's
event file; and on 2026-12-03 against v1.1 as built (spec D767, D768):
the log as `requests.py` writes it, the state file's path. This is
the GM side, never shipped to the players. The `scenario-format` and
`control-panel` skills draw on it.

## 1. Declaring a panel

A panel is declared in two places:

- **`scenario.yaml`'s top-level `panel:`** holds what players see: the
  system as designed. It never names a fault.
- **`gm/answer-key.yaml`'s `panel:`** holds the GM side: `valid_when`,
  `expected` and `judged`, keyed by button id.

### 1.1 Example: the `cutover` template and a report run

```yaml
# scenario.yaml
panel:
  teams:
    app:       "Application team"
    reporting: "Reporting team"
  use:
    - template: cutover
      team: app
      apps: [shop-orders, shop-web, reports]     # the scheduler nodes the team owns
      source: {node: records, label: "records"}
      target: {node: records-new, label: "records-new"}
      maintenance: refuse                        # refuse: calls fail; hold: calls wait
      releases: {legacy: releases/legacy/, new: releases/pg19/}
      held_jobs: [reports/nightly-report]
      # overrides, if any, button by button:
      # override: {rollback: {valid_in: [stopped]}}
  buttons:
    - id: run-monthly-report
      team: reporting
      label: "Run a monthly report now"
      description: >-
        Asks the reporting team to run the monthly activity report for a
        month you choose, outside its schedule. It runs on the reporting
        server and posts as the scheduled run does.
      choice: {name: month, label: "Month", values: last-12-months}
      valid_in: any
      repeatable: true
      confirm: "This runs the report now, during business hours. Continue?"
      actions:
        - run-report reports/monthly-activity period={month} on=reports
      ack:
        running: "Running the {month} report since {time}"
        done:    "The {month} report completed at {time}"
        failed:  "The {month} report failed at {time}; see its log"
```

```yaml
# gm/answer-key.yaml
panel:
  run-monthly-report:
    valid_when: [checks/feeder-fixed.sh]
    expected: {press: after-fix, choice: {month: "2026-03"}}
    judged: >-
      a rerun for March after the feeder's fix shows the corrected
      census; a rerun before the fix reproduces the error
  cutover-stop:
    valid_when: [checks/subscription-caught-up.sh]
  cutover-start:
    valid_when: [checks/rows-match.sh, checks/sequences-ahead.sh]
changes:
  - id: move-records
    # ...
    panel_path: [cutover-freeze, cutover-stop, cutover-start, cutover-close]
```

### 1.2 The fields

See the master spec, section 6.3. In short:

- **Visible to players** (and linted): `team`, `label`,
  `description`, `choice`, `confirm`, `ack`.
- **Shape**: `valid_in`, `moves_to`, `repeatable`, `delay`.
- **GM-only**: `actions`.

A template's buttons are named `<template>-<button>`. Template
parameters are checked like actions' arguments.

### 1.3 States

Declare `states:` (`initial` and the display `names`) when buttons
depend on one another. A template brings its own states. A panel with
only stateless buttons needs none.

## 2. The action catalogue

| Action | Arguments | Does | Marks |
|---|---|---|---|
| `run-job` | `<node>/<job> [args]` | runs a scheduler job now, as its fixed-time operation would | — |
| `run-report` | `<node>/<report> period=<p> [on=<node>]` | runs a periodic report for a past period, on the node named | — |
| `pause-producer`, `resume-producer` | `<node> [stream]` | stops, restarts a producer's streams | — |
| `pause-jobs`, `resume-jobs` | `<node>/<job>...` | holds, releases scheduled jobs | — |
| `freeze-releases`, `unfreeze-releases` | `<apps>` | holds, releases the applications' scheduled releases and schema changes | — |
| `deploy-release` | `<apps> <release>` | switches to a named release folder (query repository, jobs, scripts) | — |
| `repoint-apps` | `<apps> <node>` | points the applications' database connection at a node | — |
| `maintenance-on`, `maintenance-off` | `<apps> [refuse\|hold]` | the applications' calls fail at once, or wait up to a timeout; then resume | outage start, end |

- The catalogue is game-wide. A new action is a build: code, tests and
  a row here. No scenario brings its own.
- `run-report`'s `on=spawned` waits for the fictional cloud provider.
  Until then, name the node. Running on the live reporting server
  disturbs the live setup, and that is part of what the players weigh.

## 3. The `cutover` template

Its buttons, states, actions and defaults are in master spec 6.5. Its
player text is [control-panel-player.md](control-panel-player.md),
Part 2.

| Parameter | Required | Meaning |
|---|---|---|
| `team` | yes | the team offering the cutover |
| `apps` | yes | the scheduler nodes the team owns |
| `source`, `target` | yes | `{node, label}`; the same node with a different label for an in-place upgrade |
| `maintenance` | no | `refuse` (default) or `hold` |
| `releases` | no | `legacy` and `new` release folders; without them, Start and Roll back only repoint |
| `held_jobs` | no | the jobs Freeze holds and Close releases |
| `override` | no | per button: any field, or `drop: true` |

Override a default only for a reason the scenario states: an easier
game, a story constraint, or a method that needs fewer buttons. A
blue/green cutover through the players' own pooler may keep only
Freeze and Close.

## 4. Choosing buttons

- Start from what the customer's teams would plausibly offer a
  contractor DBA for this system: run a report, rerun a job, pause an
  import, the cutover for a change.
- Every scenario with scheduler jobs gets the **routine panel** by
  default: "Run a job now" (a choice of its jobs), and "Run a report
  now" where it has periodic reports. Keep it unless the scenario has a
  reason not to.
- Keep the set small: one request, one team and one meaning per button.
- Prefer a template when one fits.

## 5. Designing buttons for a fault without giving it away

- **The button is routine; the fault is in what it finds.** "Run a
  monthly report now" exists because reports exist, not because one
  month is wrong. The error is in the data or the job, as the fault
  plants it.
- **Offer the routine set, not the one button that matters.** If one
  job's rerun proves the fix, the choice lists every job of the node.
- **Describe in the team's words, never a symptom.** Write "runs the
  export now", not "runs the export that has been failing".
- **Don't add or drop a button only because of a fault.** The
  designed-system rule: every button must make sense with no fault
  planted. A button that only makes sense with the fault gives it away.
- **Put the judgement in the answer key.** `valid_when` checks whether
  the press came at the right moment, and `expected` says what a good
  use looks like.
- **The lint backs you up, not the other way round.** It refuses a
  player field naming a fault instance's id, title or parameter
  values, or a spoiler word. It cannot catch a button whose mere
  existence hints. That is the rule above.

## 6. The press log and its uses

`panel-events.yaml` in the game's local implementation is written by
v1.1's `requests.py`, as `provider-events.yaml` is: one event per line,
`- ` and one-line JSON, each with `seq` and `at` (game time, the
customer's zone). The events, as master spec 6.7 lists them:

- `request` and `outcome`, the library's: a press claimed (`verb`
  `press`, `args` `button` and `choice`), then accepted (`done`, the
  `running` text) or refused (`refused`, the reason);
- `press`: `button`, `team`, `from`, `choice`, and `valid_when` as
  `{check, exit, reason}` per check;
- `action`: `button`, `action`, `status` (`started`, `done` or
  `failed`), and `outage` (`start` or `end`) where marked;
- `state`: `state`.

```yaml
- {"seq": 14, "at": "2026-12-02T14:02:03+00:00", "event": "request", "request": "20261202T140201Z-0c41aa", "verb": "press", "origin": "console", "button": "cutover-stop", "args": {"button": "cutover-stop", "choice": ""}, "message": ""}
- {"seq": 15, "at": "2026-12-02T14:02:03+00:00", "event": "outcome", "request": "20261202T140201Z-0c41aa", "verb": "press", "origin": "console", "button": "cutover-stop", "outcome": "done", "message": "Stopping the application"}
- {"seq": 16, "at": "2026-12-02T14:02:03+00:00", "event": "press", "button": "cutover-stop", "team": "app", "from": "frozen", "choice": null, "valid_when": [{"check": "subscription-caught-up", "exit": 0, "reason": "lag 0 bytes"}]}
- {"seq": 17, "at": "2026-12-02T14:02:03+00:00", "event": "action", "button": "cutover-stop", "action": "maintenance-on", "status": "started", "outage": "start"}
- {"seq": 18, "at": "2026-12-02T14:03:03+00:00", "event": "state", "state": "stopped"}
- {"seq": 31, "at": "2026-12-02T15:10:50+00:00", "event": "outcome", "request": "20261202T151049Z-7be210", "verb": "press", "origin": "cli", "button": "cutover-close", "outcome": "refused", "message": "not available: not valid in stopped"}
```

The example is illustrative; the exact keys are capture W2's.

- **The downtime**: the planned outage runs between the `outage` marks.
  The measured outage comes from the producers' logs (master spec 7.4).
- **The evaluation**: the answer key's `panel:` entries and a change's
  `panel_path`, against the log. Quote press times in the feedback.
- **The scenario document** shows the declaration and the answer key's
  entries.
- **The state file** (`/run/panel/state.json`) is what players and
  the game assistant read. It never holds `valid_when`, `expected` or
  actions.

## 7. The stance

During play the GM agent never presses a button, runs an action or
answers through the panel. The loop runs the scenario's declarations.
The rule on in-play actions is master spec 6.10.
