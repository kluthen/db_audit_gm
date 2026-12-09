# v1.2 — The control panel: players' documentation

Status: companion of the [master spec](master-spec.md) (section 6.8),
consolidated 2026-11-24, approved by the owner with it the same day.
Amended the same day (spec D679): the panel listed under Sites, and
the `panel` command. Amended 2026-12-03 (spec D794): Part 3's held
job as the generator prints it.

This document holds the text the players read:

- **Part 1**: the generic page, served at `/docs/panel` in every game
  with a panel and shipped with the bastion's player material.
- **Part 2**: the `cutover` template's player text, which the
  `control-panel` skill copies into a game's page.
- **Part 3**: an example of a generated game page, served at
  `/docs/panel-game`, for a game with the `cutover` template and a
  report button.

Parts 1 and 2 contain none of the game's spoiler words
(`game-mode/spoiler-words`), name no fault and describe no scenario.
Part 3 shows only what the generator would write from a scenario's
`panel:`.

---

## Part 1 — The generic page

### The control panel

Some things on the customer's systems are not yours to do. The
applications, their releases, their scheduled jobs and their reports
belong to the customer's teams. When you need one of those teams to act
(run a report now, hold a release, restart an application on another
database), you ask through the **control panel**: **Control panel**
under the home page's **Sites**, at `/panel/`, or the `panel` command
on the bastion.

The panel lists, team by team, what each team offers to do on request.
Each button says what the team will do. Below them, the history shows
every request, who acted, and when it started and completed, in the
customer's time zone. What this game's panel offers is described in
**This game's control panel** (`/docs/panel-game`).

On the bastion, `panel state` shows the panel's state and which
buttons are available, `panel history` the requests and completions,
and `panel press <button> [<choice>]` makes a request, as the page
does, and waits for the team's answer.

#### How buttons behave

- A button is greyed when it isn't available: the team is busy with
  your previous request, the request makes no sense in the current
  state, or it can only be asked once and already was.
- Some requests ask you to confirm first. Some let you choose one
  option from a list, such as a month or a job.
- Some requests change a **state** the panel shows, for example
  "Frozen" or "Application stopped". Buttons are available in the order
  the state allows.
- While a team is working, the panel says what it is doing and since
  when. That team's buttons wait until it has finished. Requests are
  never interrupted.
- If two of you press at once, the first request counts. The second is
  refused with the reason.

#### What the panel does not do

- It doesn't check your work. The team does what you ask, when you ask.
  If you ask too early, it happens too early.
- It doesn't tell you whether the result is right. It tells you that
  the team has finished. Check the result yourself: the logs, the data,
  the dashboards.
- It doesn't do your part. Anything you can do with your own access,
  you do yourself.

#### Good practice

- Read what a button does before pressing it, and know why you need it.
- Plan the requests that disturb the customer, such as a stop or a run
  during business hours, and keep them short.
- After each request, check its effect before the next one.
- Write in your report what you asked, when, and what you saw. The
  history helps.

---

## Part 2 — The `cutover` template's player text

Copied into a game's page under the team that offers the cutover. The
`<target>` and `<source>` placeholders are the scenario's labels.

> These buttons let you coordinate a change of database with the
> application team: they stop the application, switch it, and start it
> again when you say so.
>
> - **Freeze changes**: the team stops releasing, stops changing its
>   schemas, and holds the scheduled jobs the change could disturb.
>   Press it before you start copying or syncing data, so nothing moves
>   under you.
> - **Stop the application**: the go. The team puts the application in
>   maintenance and its writes stop. Your downtime starts here.
> - **Start the application on `<target>`**: your side is done and
>   checked. The team switches the application to the migrated
>   database, with its new release where there is one, and starts it.
>   Your downtime ends here.
> - **Roll back to `<source>`**: the no-go. The team puts the
>   application back on the old database and starts it there. The
>   freeze stays, so you can try again.
> - **Close the change**: you are finished, done or not. The team lifts
>   the freeze and releases the held jobs. After it, these buttons are
>   locked.
>
> A typical cutover:
>
> 1. Read the window and the downtime the customer accepts.
> 2. Plan the method, your checks and your rollback, in your report.
> 3. **Freeze changes**, then prepare: copy or sync your data.
> 4. When everything you can do in advance is done, **Stop the
>    application**.
> 5. Finish the move, and check the data.
> 6. **Start the application**.
> 7. Watch the application's logs and dashboards. If it is wrong and
>    you can't fix it quickly, **Roll back**.
> 8. **Close the change**.
>
> Common mistakes:
>
> - Stopping long before you are ready: the users wait the whole time.
> - Starting before checking the data.
> - Switching the application's side yourself, or doing the move
>   without telling the team: the application keeps talking to what it
>   knew.
> - Forgetting to close: the held jobs stay held.
> - Acting outside the window.
> - Pushing on when your checks fail, when Roll back was the step.

---

## Part 3 — Example of a generated game page

For a scenario declaring the `cutover` template (from `records` to
`records-new`, the job `reports/nightly-report` held) and a "Run a monthly report
now" button for the reporting team.

### This game's control panel

**Application team**

*(the `cutover` template's player text, Part 2, with `<target>` =
records-new and `<source>` = records)*

| Button | Available | Confirms | Again? |
|---|---|---|---|
| Freeze changes (holds: reports/nightly-report) | Not started | no | no |
| Stop the application | Frozen | yes | no |
| Start the application on records-new | Application stopped | yes | no |
| Roll back to records | Application stopped; Running on records-new | yes | after a new Stop |
| Close the change | Frozen; Running on records-new | no | no |

States: Not started → Frozen → Application stopped → Running on
records-new → Closed. Roll back returns to Frozen. Close from Frozen
ends the change without carrying it out.

**Reporting team**

- **Run a monthly report now**: the team runs the monthly activity
  report for a month you choose (the last twelve), outside its schedule.
  It runs on the reporting server and posts as the scheduled run does.
  Asks to confirm. Can be asked again once the last run has finished.
