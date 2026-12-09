---
name: control-panel
description: Use whenever a db_audit_gm scenario's control panel page has to be generated or regenerated — the players' page player/panel.md, served on the bastion at /docs/panel-game — when a scenario with a panel: is designed, composed or revised, after any change to its panel: (teams, states, templates, buttons), and before deploying, at the game-master-setup skill's Setup step 2, before the scenario document. Also when designing a scenario with scheduler jobs, for its routine panel. Generated from the expanded panel: alone, never edited by hand, regenerated rather than reconciled.
---

# Control panel page

A scenario with a `panel:` gives its players a control panel: buttons
through which they ask the customer's teams to act (run a report now,
rerun a job, stop the application for a cutover). The players read
about it on two pages of the bastion:

- **the generic page**, `/docs/panel`, part of the bastion: what the
  panel is, how buttons behave, what it doesn't do, good practice. The
  same in every game; nothing to write.
- **the game's page**, `/docs/panel-game`, from the scenario's
  `player/panel.md`: this game's teams and buttons. **This skill
  generates it.**

The page is written by a generator, `tools/gm/panelpage.py`, from the
scenario's `panel:` after template expansion and from the templates'
player texts in this skill's [template](template.md): nothing else. It
never reads the answer key, a button's actions, `valid_when`,
`expected` or delay. It opens with the digests of its two inputs (the
expanded panel and `template.md`), and the loader refuses it when they
no longer match: never edit the page by hand; change `panel:` and
regenerate. This is its **v1.2 version**, with v1.3's password button,
expected to evolve as games are played.

## Which scenarios

- Every scenario with a `panel:` has a page, `player/panel.md`, mapped
  as the bastion's seed file `panel.md`:

  ```yaml
  seed_files:
    panel.md: player/panel.md
  ```

- A scenario without a `panel:` has none; the loader refuses a page
  left behind when the panel is removed.

## The routine panel (every scenario with scheduler jobs)

If only scenarios with a panel-related fault had a panel, its presence
alone would be a hint. So **every scenario with scheduler jobs gets a
routine panel by default**, offered here when you design the scenario:

- one **Run a job now** button, with a choice over the scenario's jobs;
- one **Run a report now** button where the scenario has periodic
  reports, with a choice of period.

```yaml
panel:
  teams:
    ops: <the team running the customer's jobs, its in-world name>
  buttons:
    - id: run-job
      team: ops
      label: Run a job now
      description: >-
        Asks <the team> to run one of <the application>'s scheduled jobs
        now, outside its schedule, as its scheduled run does.
      choice: {name: job, label: Job, values: jobs}
      repeatable: true
      actions:
        - run-job {job}
    - id: run-report                  # only where the scenario has periodic reports
      team: ops
      label: Run a report now
      description: >-
        Asks <the team> to run <the report> for a <period> you choose,
        on <the node>.
      choice: {name: month, label: Month, values: last-12-months}
      repeatable: true
      confirm: This runs the report now, during business hours. Continue?
      actions:
        - run-report <node>/<report job> period={month} on=<node>
```

- `jobs` lists every `<node>/<job>` of the scheduler nodes (`jobs:<node>`
  one node's); `last-<n>-months`, `-weeks` or `-years` the past periods.
  The schema and the action catalogue are the scenario-format skill's.
- Remove the routine panel or add to it when the scenario has a reason
  (its brief, the story, an easier game). A scenario with no jobs has
  none unless you declare one. A scenario written before v1.2 gains it
  the next time it is revised, not before.
- **Offer the routine set, not the one button that matters**: if one
  job's rerun proves the fix, the choice still lists every job.

## The designed-system rule

**Every button must make sense in the scenario with no fault planted**,
as the network overview describes the system as designed. A button that
only makes sense with the fault gives it away: don't add or drop a
button only because of a fault.

- Describe in the team's words, never a symptom: "runs the export
  now", not "runs the export that has been failing".
- The judgement goes in the answer key (`valid_when`, `expected`), never
  in a player field.

The loader backs you up, not the other way round: it **lints every
player field** (team and state names, labels, descriptions, choice
labels and listed values, confirmations, acknowledgements) against the
game's spoiler words and against every fault instance's fault id, title
and parameter values, whole words, any case. A node's name is no
spoiler, so the scenario's node names are masked in a field before the
parameter values are matched: a button may name a node even when the
name is a fault's parameter value (a move's `target`), while the value
on its own is still refused; spoiler words, fault ids and titles are
matched against the field as written. A match refuses the
scenario. It cannot catch a button whose mere existence hints: that is
the rule above, and yours to apply.

## When to generate or regenerate

- When the scenario's `panel:` is written, and after any change to it:
  the loader refuses a stale page ("stale page: regenerate with the
  control-panel skill").
- At the game-master-setup skill's **Setup step 2**, after the format
  check, before the scenario document.
- After this skill's template changes, for the scenarios about to be
  used: every page generated from the old template is stale.

## Generating it

1. **The panel**: write or revise `panel:` (the routine panel above,
   templates such as `cutover`, the scenario's own buttons), applying the
   designed-system rule.
2. **Generate**, from the repository root:

   ```sh
   python3 -m tools.gm.panelpage scenarios/<id>
   ```

   It writes `scenarios/<id>/player/panel.md` and prints its path; it
   refuses a panel that does not expand, listing the problems.
   `python3 -m tools.gm.panelpage --check scenarios/<id>` only says
   whether the page is current.
3. **Map it**: the bastion's `seed_files` carry `panel.md:
   player/panel.md`.
4. **Check**: the loader (`python3 -c 'from tools.gm import model;
   model.load_scenario("scenarios/<id>")'`, or any `gmctl` verb loading
   the scenario) must pass: the lint and the digests. A lint finding is
   fixed in `panel:` (reword the field), then the page regenerated.
5. Then the scenario document (scenario-document skill).

## What the page holds

[template.md](template.md), part 1, has its shape:

- the teams, in `panel.teams`' order, each a section;
- under a team offering a template (`cutover`), the template's player
  text ([template](template.md), part 2), its buttons' labels
  substituted, then a table of its buttons: when each is available,
  whether it asks to confirm, whether it can be asked again;
- the team's own buttons, one line each: label, description, choice,
  the states it is available in, confirmation, repeatability;
- the states as one line when the panel has any: the main path from the
  initial state, then every other move.

A computed choice is described ("one of the last 12 months", "one of
the scheduled jobs"), never listed: the page holds no value of the day.

## The `credentials` button (v1.3)

A `cutover` with **`credentials: true`** (v1.3 master spec 7; the
format skill's "The control panel") adds the button `cutover-password`,
"Give the application team the new password for <target label>", after
Stop: valid in *not started*, *frozen* and *stopped* as far as those
remain reached, repeatable, running `set-app-password <apps> <target>`.
Turn it on for a move out of a Fogbank managed server, where no password
leaves the source and the application team must take a new one (the
game-master-setup skill's "A provider move", step 3), or for any story
rotating an application's password; leave it off otherwise, and the
page is v1.2's.

- The page shows it as any template button: a row of the cutover's
  table, and in the template's player text a paragraph on **leaving a
  password** (the file `~/panel/app-passwords/<target>/<role>`, which
  the generic page's "Leaving a password for a team" details), present
  only when the button is.
- Start does not wait for it, and the page says nothing of the order:
  a Start before it sends the applications to the target with a
  password the target refuses, which the players read in the
  applications' logs (a coordination trap, judged at the evaluation).
- The page never names a password, a role's current password or the
  answer key's `panel_path`.
