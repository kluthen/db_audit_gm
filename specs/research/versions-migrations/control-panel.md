# The application team's control panel: draft

Status: draft v1 (research, 2026-11-24). The owner ruled on VM-Q15 on
2026-11-24: a control panel, with one button per step, replaces the
draft's mailbox. The owner then said, the same day: "buttons (number
and value) need to be polished a bit, these were just propositions. the
usage of this command pannel need to be well documented as well." This
document holds the polished set (§1–§5), which is proposed, VM-Q20 to
VM-Q23. It also holds the usage documentation in two parts: the
players' page (§6) and the GM and scenario author's side (§7).
[migrations-draft.md](migrations-draft.md) §6 places the panel in the
missions.

**Terms.** "The dev team" is the owner's name and the specs' name. In
the game, the players call it **the application team**: the customer's
team that owns the applications (the producers and consumers, their
queries, the jobs and the transformer scripts). Everything a player
reads says "application team".

## 1. Where the set comes from

A production cutover between a DBA and an application team runs
through these steps. Only the steps where the DBA asks the application
team to act become buttons. The rest are the DBA's own work, written in
the plan and the report.

| Step of a real cutover | Whose | A button? |
|---|---|---|
| Change freeze: no release, no schema change, scheduled jobs held | application team, on the DBA's word | **Freeze** |
| Pre-checks, rehearsal, initial copy or sync | DBA | no: the players' own work |
| Go/no-go | both | **Stop** is the go. **Close** from the frozen state is the no-go |
| Start of the cutover window: the application stopped or drained | application team | **Stop the application** |
| Final sync, data moved, sequences set | DBA | no |
| Validation of the data | DBA | no: done before handing back |
| Hand back: the application started against the migrated database | application team | **Start the application** |
| Roll back: the application back on the old database | application team, on the DBA's word | **Roll back** |
| End of the change: the freeze lifted, held jobs released | application team | **Close the change** |

That gives **five buttons**. Each one asks the application team to do
one thing, and each has a backend procedure behind it. A step with
nothing to trigger has no button: a "pre-checks done" or "data
validated" button would only declare something, and a declaration
belongs in the report.

## 2. The buttons (proposed, VM-Q20)

The labels are as players see them. `<source>` and `<target>` are
filled from the mission (§5), for example "records-new", or "records
(PostgreSQL 19)" for an in-place upgrade.

| Label | Pressing it declares | Valid from | Usually triggers (the mission defines it) | Players see |
|---|---|---|---|---|
| **Freeze changes** | "we are preparing a cutover: no release, no schema change, hold the listed jobs" | Not started | releases frozen (the application's scheduled releases during play are held); the listed jobs paused | state **Frozen** at once; the acknowledgement "Freeze in place since 13:05; held: nightly-report" |
| **Stop the application** | "go: the cutover starts now; stop writing" | Frozen | the application in maintenance: its writes refused or held, as the mission says | **Stopping…** for the stop's delay (draining, say a minute), then **Application stopped since 14:02** |
| **Start the application on `<target>`** | "our side is done and checked; start the application on the migrated database" | Application stopped | the application's release deployed, its connection pointed at `<target>`, maintenance off | **Starting…** for the rollout's delay, then **Running on `<target>` since 14:09** |
| **Roll back to `<source>`** | "no-go: put the application back on the old database" | Application stopped; Running on `<target>` (VM-Q21) | the old release and the old connection restored, maintenance off; the freeze stays | **Rolling back…**, then **Frozen: running on `<source>` since 14:15** |
| **Close the change** | "we are finished: lift the freeze" | Frozen; Running on `<target>` | the freeze lifted, held jobs released | **Closed at 14:40** (completed on `<target>`, or not carried out); every button greyed |

- **Roll back** settles VM-Q19 (the earlier "Abort"). It exists for the
  same reason, and it is now named for what the application team does.
  It leaves the panel Frozen, not Not started, because a real team keeps
  the freeze while a retry is planned. Closing from Frozen then lifts
  the freeze ("not carried out").
- **Close** has one meaning, "we are finished", whether the change was
  completed or abandoned. The evaluation reads which from the system,
  not from the button.
- **Each button triggers something.** A mission whose application has
  no jobs to hold still freezes its releases. A mission where the
  players hold traffic at their own pooler may never press Stop or
  Start (§5).

## 3. States

```
                Freeze changes
  Not started ─────────────────▶ Frozen ◀──────────────────────────┐
                                  │  │                              │
                 Close the change │  │ Stop the application         │ Roll back
                 (not carried out)│  ▼                              │ to <source>
                                  │ Application stopped ────────────┤
                                  │  │                              │
                                  │  │ Start the application        │
                                  │  ▼ on <target>                  │
                                  │ Running on <target> ────────────┘
                                  │  │
                                  │  │ Close the change (completed)
                                  ▼  ▼
                                 Closed
```

- **Transient states**: each press whose action takes time shows
  **Stopping…**, **Starting…**, **Rolling back…** or **Closing…** with
  the time it started and a one-line description in the application
  team's words ("deploying the release"). Every button is greyed until
  the action completes. An action cannot be interrupted; Roll back
  becomes available once Start has completed.
- **Closed** is final: nothing can be pressed, and the history stays on
  the page.

## 4. Presses (proposed)

- **Out of order**: impossible from the page, since a button that is not
  valid from the current state is greyed. The handler also refuses an
  invalid transition (a stale page, two players pressing at once). It
  records the refusal in the press log and the page says "not
  available: the panel is now in state X". The first press wins.
- **Early, but in order**: accepted. The panel never checks whether the
  players' side is ready. Stopping the application before the copy is
  in sync, or starting it before the data is checked, has its
  consequences in the system (failed writes, missing rows). The GM side
  records how ready the system was at the press (§7.3) and judges it
  afterwards.
- **Confirmation**: Stop, Start and Roll back ask once, "This will
  [stop the application's writes]. Continue?", naming the effect. Freeze
  and Close do not.
- **What comes back**: only that the action completed and when, in the
  customer's time zone (D129). There is no verdict from the application
  team ("smoke test passed") (VM-Q23). Whether the application works is
  read in its logs and in Grafana, as everything else is.
- **Who may press**: any player on the web front (the tools password).
  The game assistant never presses (§8).

## 5. One set for every `change` mission (proposed, VM-Q22)

| Mission | Freeze changes | Stop the application | Start the application on `<target>` | Roll back to `<source>` | Close the change |
|---|---|---|---|---|---|
| PostgreSQL upgrade, in place | releases, jobs | maintenance on | maintenance off (same node, `<target>` = "records (PostgreSQL 19)") | maintenance off on the old release | lift |
| PostgreSQL upgrade onto a new node | releases, jobs | maintenance on | connection to the new node, maintenance off | connection back, maintenance off | lift |
| Blue/green through the players' pooler | releases, jobs (no schema change during the sync) | not needed: the players hold traffic at the pooler | not needed | not needed | lift |
| Schema-to-schema | releases, jobs | maintenance on | the new-schema release, its connection, maintenance off | the old release and connection | lift |
| MySQL to PostgreSQL | releases, jobs | maintenance on | the PostgreSQL release, its connection, maintenance off | the MySQL release and connection | lift |
| Provider move | releases, jobs | maintenance on | connection to the managed database, maintenance off | connection back | lift |
| Setting up a standby; plan-only | no panel | | | | |

**Recommended: one fixed set.**
- Five buttons, fixed labels and fixed meanings in every mission. The
  mission supplies only the node names in the labels and the actions
  behind each button.
- A mission may neither rename nor omit a button. One page of player
  documentation, learnt once, then holds everywhere, and the game
  assistant coaches one panel.
- A button a mission's best path doesn't need (Stop and Start under
  blue/green) is still there. Choosing not to press it is part of the
  play.

## 6. Player documentation (draft of the page)

Served as `/docs/change-panel` on the bastion's documentation site. It
is listed under **Tools** on the home page, and linked from the panel
itself ("How to use this panel"), only in a game that has a panel. It
uses the bastion's player-doc style and holds nothing from the GM's
side. Checked against `game-mode/spoiler-words`: none of those words
appears below.

---

### The change panel

When the customer asks you to carry out a change on a live database (an
upgrade, a migration, a move), you don't work alone. The customer's
**application team** owns the applications that use the database: their
code, their connections, their scheduled jobs and their releases. You
own the database work. The **change panel** is how you tell the
application team what to do and when, so the applications and the
database change in step.

Open it from the home page: **Change**, at `/change/`. It shows:

- the change it is for (from your issues), with the old database and
  the new one;
- the current state, and since when;
- five buttons, greyed out when they are not available;
- the history: every press, who acted, when it started and when it
  completed, in the customer's time zone.

#### The buttons

Press each one when your side is ready for it. The application team
does what it says and nothing else.

- **Freeze changes**: "We are preparing the change." The application
  team stops releasing, stops changing its schemas and holds the
  scheduled jobs the change could disturb. Press it before you start
  copying or syncing data, so nothing moves under you. The panel shows
  what is held.
- **Stop the application**: "Go: the cutover starts now." The
  application team puts the application in maintenance and its writes
  stop. From this moment the customer's users are waiting, so this is
  where your downtime starts. Stopping takes a short while; the panel
  says when the application has stopped.
- **Start the application on …**: "Our side is done and checked." The
  application team switches the application to the new database (its
  connection and, where needed, its new release) and starts it again.
  This is where your downtime ends. Starting takes a short while.
- **Roll back to …**: "No-go: put things back." The application team
  puts the application back on the old database and starts it there.
  The freeze stays, so you can try again later. Use it when your checks
  fail, before or after the start.
- **Close the change**: "We are finished." The application team lifts
  the freeze and releases the held jobs. Press it when the change is
  done and you are satisfied, or when you give up for today. After
  Close, the panel is locked.

Stop, Start and Roll back ask you to confirm. Buttons are available in
this order only: Freeze, then Stop, then Start, then Close; Roll back
after Stop. While the application team is working, the panel shows
what it is doing ("Starting… deploying the release, since 14:07") and
all buttons wait.

#### What the panel does not do

- It doesn't check your work. It trusts you: if you press Start before
  your data is complete, the application starts on incomplete data.
- It doesn't tell you whether the application is healthy afterwards.
  Look at its logs and the dashboards, as you would after any change.
- It doesn't touch the databases. Copying, syncing, upgrading and
  checking the data are yours.
- It doesn't change anything you can change yourself. Your tools stay
  yours, a connection pooler you administer included.

#### A typical cutover

1. Read the issue: the window the customer allows, how much downtime it
   accepts, what must keep working.
2. Plan: the method, the checks before and after, how you would roll
   back. Write it in your report.
3. **Freeze changes.** Then prepare: copy or sync the data, rehearse if
   you can.
4. At the agreed time, when everything you can do in advance is done:
   **Stop the application.** Wait for "Application stopped".
5. Finish the move: the last sync, the sequences, anything that needed
   the writes stopped.
6. Check the data on the new database.
7. **Start the application on …** and wait for "Running on …".
8. Watch the application's logs and dashboards for a while. If it is
   wrong and you can't fix it quickly: **Roll back to …**.
9. When it holds: **Close the change.** Write down in your report what
   happened and when; the panel's history helps.

#### Common mistakes

- Stopping the application long before you are ready to finish: the
  customer's users wait the whole time.
- Starting the application before checking the data.
- Changing the application's side yourself, or doing the move without
  telling the application team: the application keeps talking to what
  it knew.
- Forgetting to close: the held jobs stay held.
- Acting outside the window the customer gave.
- Pushing on when your checks fail, when **Roll back** was the step.

---

## 7. GM and scenario author's side

### 7.1 Declaring the panel

A `change` entry of the answer key carries `panel:` when the mission
coordinates with an application team (migrations-draft §4). Without it,
the game has no panel and the home has no Change section.

```yaml
panel:
  apps: [shop-orders, shop-web, reports]     # the scheduler nodes the application team owns
  source: {node: records, label: "records"}
  target: {node: records-new, label: "records-new"}   # in place: {node: records, label: "records (PostgreSQL 19)"}
  maintenance: refuse                        # refuse: calls fail (errors); hold: calls wait (latency)
  releases:                                  # named releases of the apps, folders in the scenario
    legacy: releases/legacy/                 #   (each a query repository, jobs and scripts)
    new:    releases/pg19/
  held_jobs: [reports/nightly-report]        # paused by Freeze, released by Close
  buttons:
    freeze:   {actions: [freeze-releases, pause-jobs]}
    stop:     {actions: [maintenance-on], delay: 1m,
               valid_when: [checks/subscription-caught-up.sh]}
    start:    {actions: [deploy-release new, repoint-apps target, maintenance-off], delay: 2m,
               valid_when: [checks/rows-match.sh, checks/sequences-ahead.sh]}
    rollback: {actions: [deploy-release legacy, repoint-apps source, maintenance-off], delay: 1m}
    close:    {actions: [resume-jobs, unfreeze-releases]}
  expected: [freeze, stop, start, close]     # the path the answer expects; any other is judged, not refused
```

- The loader checks that every button is declared (VM-Q22: the set is
  fixed), that each action is in §7.2's set, that every node and release
  named exists, and that each `valid_when` script exists.
- **`delay`** is game time from the press to the action's completion,
  shown on the panel as the transient state. The actions run in order.

### 7.2 The action set

The panel's loop knows these and nothing else:

| Action | What it does | On |
|---|---|---|
| `freeze-releases` / `unfreeze-releases` | holds the apps' scheduled releases and schema changes during play (a scenario may schedule one, "the 14:30 release", which then happens unless frozen) | `apps` |
| `pause-jobs` / `resume-jobs` | pauses and releases `held_jobs` | the jobs' nodes |
| `maintenance-on` / `maintenance-off` | the apps' streams to the database stop (`refuse`: each call fails at once with a maintenance error; `hold`: calls wait, up to a timeout) | `apps` |
| `deploy-release <name>` | switches the apps to a named release: query repository, jobs, scripts | `apps` |
| `repoint-apps <source\|target>` | points the apps' connections to the migrated database at that node | `apps` |

Each action is a GM-side operation on the scheduler nodes through the
exec verb, as the fake cloud's provider applies a resize. It needs a
scheduler change to make maintenance, releases and connection switches
live operations without a restart (to build; not in the scheduler
today, log.md L1).

### 7.3 `valid_when`

- Scripts with sealed checks' delivery and exit codes (D43, D124), run
  GM-side at the press, before the actions. Typical ones: the
  subscription has caught up; the target's row counts match; the
  sequences are ahead; the target runs the target engine.
- **They never block a press.** Their results are recorded in the press
  log and judged at the end: "Start was pressed while 312 rows of
  `orders` were missing on the target".
- They never appear on the players' side.

### 7.4 The press log

GM-side, one JSON object per line, in the game's local implementation
(`panel.log`), written by the loop:

```json
{"at":"2026-12-02T13:05:11Z","scenario":"13:05","event":"press","button":"freeze","from":"not-started"}
{"at":"2026-12-02T13:05:12Z","scenario":"13:05","event":"action","action":"pause-jobs","status":"done"}
{"at":"2026-12-02T14:02:03Z","scenario":"14:02","event":"press","button":"stop","from":"frozen","valid_when":[{"check":"subscription-caught-up","exit":0,"reason":"lag 0 bytes"}]}
{"at":"2026-12-02T14:02:03Z","scenario":"14:02","event":"action","action":"maintenance-on","status":"started"}
{"at":"2026-12-02T14:03:03Z","scenario":"14:03","event":"state","state":"stopped"}
{"at":"2026-12-02T14:05:40Z","scenario":"14:05","event":"refused","button":"close","from":"stopped","reason":"not valid from stopped"}
```

The players' view is a separate file on the bastion
(`/run/gm/panel/state.json`, player-readable). It holds the state,
since when, the transient action's description and the history of
presses and completions, never `valid_when` and never `expected`. The
page renders from it, and the game assistant reads it.

### 7.5 What the log feeds

- **The downtime measure** (migrations-draft §3):
  - the **planned outage** runs from Stop's `maintenance-on` to Start's
    `maintenance-off`, or to Roll back's;
  - the **measured outage** is read from the producers' logs, as
    before;
  - the evaluation sets one against the other. Errors outside the
    planned outage are unplanned: a desync, a cutover done without the
    panel, or a release that fails after Start.
- **Lost writes**: writes the source accepted after Stop's completion
  (maintenance not effective, an app outside `apps`). Writes the
  source accepted after Start, when the apps should have been on the
  target.
- **The evaluation**, from the change entry:
  - the path against `expected`;
  - the window against Stop's press time;
  - the `valid_when` results at Stop and Start;
  - Close pressed or not, so whether the held jobs ran;
  - Roll back used, and whether it was needed.

  The coordination failure modes are in migrations-draft §6.5.
- **The scenario document** shows the `panel:` declaration in its
  "Changes" section. The GM's feedback quotes the press times from the
  log.

## 8. The game assistant

- **It learns the panel from the players' page.** It reads the
  documentation site's sources over SSH as the player (the bastion's
  `/opt/gm/docs/` pages, or `~/` copies), so it reads the same text as
  §6 and nothing from §7. Its two definitions gain one line pointing it
  at the page when a game has a panel (both dialects, CLAUDE.md "Two
  dialects").
- **It reads the panel's state** from `/run/gm/panel/state.json`, so it
  can coach on timing: "you are frozen, your sync is caught up; when
  you're ready, Stop is next".
- **It never presses a button.** It has no web access to the front by
  its stance, and a press is the players' decision, as any change to
  the system is. Its stance already says it writes only the report, its
  drafts and the tracking files. The panel adds one explicit line: "the
  change panel's buttons are the players' to press, never yours".
