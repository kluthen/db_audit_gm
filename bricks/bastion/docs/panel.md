# The control panel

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

## How buttons behave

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

## Leaving a password for a team

Some requests hand a team a password you chose, such as the
application team's new password for a database they move to. The panel
never asks you for it and never shows it: you leave it in your home on
the bastion, where the team takes it when you press the button.

- One file per target node and role:
  `~/panel/app-passwords/<target>/<role>`, `<target>` the node the
  application will connect to, `<role>` the database role it connects
  as. `~/panel/app-passwords/` is there already; make `<target>/`
  yourself.
- The file holds the password on one line: 8 to 100 printable
  characters, without spaces, `:` or `\`.
- It is yours alone: mode `600`
  (`chmod 600 ~/panel/app-passwords/<target>/<role>`), a plain file,
  not a link.
- Set the same password on the role yourself, on the target, before the
  team uses it.

For example, for a role `app_rw` on a node `db-new`:

```
umask 077
mkdir -p ~/panel/app-passwords/db-new
printf '%s\n' 'Choose-Your-Own-1' > ~/panel/app-passwords/db-new/app_rw
```

When a file is missing, readable by others, or not one such password,
the request fails and the history says which file and why:

| The history says | Do |
|---|---|
| `<file> is missing` | write the file |
| `<file> is not a file of player's` | make it a plain file of yours, not a link |
| `<file> is readable by others than player (chmod 600)` | `chmod 600 <file>` |
| `<file>: the password must be one line of 8 to 100 printable characters, without whitespace, ':' or '\'` | write one such password |

Nothing is handed over then; fix the file and press again. The
password is never written in the panel's page, its history or its log.

## What the panel does not do

- It doesn't check your work. The team does what you ask, when you ask.
  If you ask too early, it happens too early.
- It doesn't tell you whether the result is right. It tells you that
  the team has finished. Check the result yourself: the logs, the data,
  the dashboards.
- It doesn't do your part. Anything you can do with your own access,
  you do yourself.

## Good practice

- Read what a button does before pressing it, and know why you need it.
- Plan the requests that disturb the customer, such as a stop or a run
  during business hours, and keep them short.
- After each request, check its effect before the next one.
- Write in your report what you asked, when, and what you saw. The
  history helps.
