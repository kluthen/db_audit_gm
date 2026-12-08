"""`gmctl panel`: the control panel's loop, the second kind of request.

v1.2 master spec 6.4, 6.6, 6.7, 6.10 and 7.5; the interfaces are capture
W2 (`specs/versions/v1.2/panel-interfaces.md`): the kind (§8.1), a press
(§8.2), the state file (§9), the loop (§10) and the press log (§13).

- **The kind.** This module registers `panel` at import, beside
  `provider.py`'s `fogbank`: its spool `/var/spool/panel` and state file
  `/run/panel/state.json` on the bastion, its events in `panel-events.
  yaml`, its one verb `press`. The GM never presses (master spec 6.10): a
  `gm` request is refused.
- **The loop** (`gmctl panel run`, the unit `dbagm-<game>_panel`): every 5
  seconds it claims the presses through `requests.Spool`, judges each in id
  order (§9.3: the first press wins, a stale or duplicate one is refused
  with the reason), hands an accepted one to its team's worker, runs the
  scheduled deliveries due, and writes the bastion's state file when an
  event was appended, the bastion's container changed or the stage changed
  (the hand-over opens the panel, the final answer closes it), at most
  once a round. A game with no panel claims nothing; one with no panel and no
  scheduled handout writes no state.
- **A press's course** (§10.3), on its team's worker: the `valid_when`
  checks and the `press` event, the actions in order with their `action`
  events (a failed one ends the press), the button's `delay` after the
  last action, the `state` event on success, the `complete` event.
- **The actions** (§10.4) run `gm-scheduler-control` as root on each
  scheduler node they name, through the platform's exec verb, in the order
  written, every node even after one fails (`Panel.dispatch`). The
  `valid_when` checks (§11) run before them, as root on their node, 20 s
  each, recorded and never blocking (`Panel.valid_when`).
- **The scheduled deliveries** (§10.5), from the first hand-over: a
  handout written on the bastion, a release deployed on each app unless
  frozen, then tried each round until unfrozen (`Panel.deliver_scheduled`).
- **The state** is rebuilt from the press log at a start (`View.replay`)
  and kept by applying every event the loop appends (`View.apply`); the
  state file is §9.2's, and never holds `valid_when`, `expected`, an
  action's name or arguments, or a `gm` press.
- **`set-app-password <apps> <target>`** (v1.3 master spec 7; capture W1
  §1.5 of `specs/versions/v1.3/interfaces.md`): the application roles'
  files in the players' drop, `~/panel/app-passwords/<target>/<role>`,
  read and judged in one exec on the bastion, then staged on each app's
  connections through `gm-scheduler-control stage-password`, the password
  on standard input (`Panel.set_app_password`). No event, state file, page
  or message holds a password.
- **The unit** is installed by `deploy` in a game that `needs_loop`,
  removed by `teardown`, replaced by a game restart (a new game id, a new
  press log) and restarted by `clean-restart`, as the provider's (spec
  D771).
"""

import datetime
import json
import os
import queue
import re
import signal
import sys
import threading
import time
from pathlib import Path

from . import aging, localimpl, panelspec, render, requests
from .model import GmError, scheduled_deliveries

KIND = "panel"
SPOOL = "/var/spool/panel"
STATE_PATH = "/run/panel/state.json"
EVENTS_FILE = "panel-events.yaml"
STATUS_FILE = "panel-status.json"            # the GM side's view (W2 §10.1)
SUBJECT = "button"
VERB = "press"
FORMAT = 1
HOME = "/home/player"

LOOP_PERIOD = 5                 # seconds (W2 §10.2: the provider's period)
STOP_GRACE = 60                 # seconds the loop waits for an action in flight
EXEC_TIMEOUT = 60
RUNNING_WITHIN = 60             # seconds since its last round within which a loop runs
LAST_PRESSES = 5                # the presses `gmctl panel status` shows

PLAYER_ORIGINS = ("cli", "console")
GM_ORIGIN = requests.GM_ORIGIN
OPEN_STAGE = aging.HANDED_OVER
CLOSED_STAGES = ("final-answer", "feedback-given")

# The refusal texts (W2 §9.3; spec D789: the build's own).
NOT_AVAILABLE = "not available: {reason}"
GM_DOES_NOT_PRESS = "not available: the GM does not press"
NOT_OPEN = "the panel opens at the hand-over"
CLOSED = "the panel is closed"
BUSY = "{team} is busy"
ALREADY_PRESSED = "already pressed"
NOT_VALID_IN = "not valid in the state \"{state}\""
UNKNOWN_BUTTON = "{button} is not a button of this panel"
TAKES_A_CHOICE = "this button takes a choice"
TAKES_NO_CHOICE = "this button takes no choice"
NOT_A_CHOICE = "{value} is not a choice of this button"
INTERRUPTED_SHOWN = "interrupted before it was taken; press again"
INTERRUPTED = "interrupted"
NOT_BUILT = "action {action} is not built"
OUTCOME_UNKNOWN = "outcome unknown"
TIMED_OUT = "timed out after {seconds} s"
HELD_FROZEN = "the node's releases are frozen"

# The actions on the nodes (W2 §6, §10.4) and the checks (§11).
CONTROL = "/usr/local/sbin/gm-scheduler-control"
LONG_ACTIONS = ("run-job", "run-report")
LONG_TIMEOUT = 1800                 # seconds: run-job and run-report wait for the run's end
CHECK_TIMEOUT = 20                  # seconds a valid_when check is given
REASON_MAX = 200
PRODUCER_OPS = {"pause-producer": "pause-streams", "resume-producer": "resume-streams"}
JOBS_OPS = {"pause-jobs": "hold-jobs", "resume-jobs": "release-jobs"}
APPS_OPS = ("freeze-releases", "unfreeze-releases", "maintenance-off")
DELIVERED, HELD = "delivered", "held"

# The statuses (W2 §9.2, §13.1).
RUNNING, DONE, FAILED, REFUSED = "running", "done", "failed", "refused"
STARTED = "started"
OUTAGES = {"maintenance-on": "start", "maintenance-off": "end"}   # on the `done` event (§10.4)

# The application team's password drop (v1.3 capture W1 §1.5). PASSWORD_RE is
# the scheduler's (bricks/scheduler/program/gm_scheduler/control.py), the same.
SET_APP_PASSWORD = "set-app-password"
PASSWORD_RE = re.compile(r"^[\x21-\x39\x3b-\x5b\x5d-\x7e]{8,100}$")
DROP_FILE = "~/panel/app-passwords/{target}/{role}"
DROP_PROBLEMS = {
    "missing": "{file} is missing",
    "not-players": "{file} is not a file of player's",
    "open": "{file} is readable by others than player (chmod 600)",
    "malformed": "{file}: the password must be one line of 8 to 100 printable characters, "
                 "without whitespace, ':' or '\\'",
}
PASSWORD_STAGED = "the application team holds a new password for {target}"
DROP_UNREAD = "the password files could not be read on {node} ({detail})"
# Run as root on the bastion, `perl -e DROP_READER <target> <role>...`: one line a role,
# `ok <role> <hex>` or `<problem> <role>`. Walks down from /home/player, every
# component looked at without following a link; the file opened O_NOFOLLOW and
# checked again on its descriptor (a regular file of player's, nothing to group
# or others, at most 4096 bytes).
DROP_READER = r"""
use strict; use warnings;
use Fcntl qw(O_RDONLY O_NOFOLLOW O_NONBLOCK S_ISDIR S_ISREG);
my ($target, @roles) = @ARGV;
my ($home, $user) = ("/home/player", "player");
my $uid = (getpwnam($user))[2];
defined $uid or die "no user $user\n";
sub judge {
    my ($role) = @_;
    my $path = $home;
    for my $c ("panel", "app-passwords", $target) {
        $path .= "/$c";
        my @st = lstat $path or return "missing";
        S_ISDIR($st[2]) or return "not-players";
    }
    $path .= "/$role";
    my @st = lstat $path or return "missing";
    (S_ISREG($st[2]) && $st[4] == $uid) or return "not-players";
    sysopen(my $fh, $path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK) or return "not-players";
    my @f = stat $fh;
    (S_ISREG($f[2]) && $f[4] == $uid && $f[0] == $st[0] && $f[1] == $st[1]) or return "not-players";
    ($f[2] & 077) and return "open";
    $f[7] <= 4096 or return "malformed";
    my $data = "";
    my $n = sysread($fh, $data, 4097);
    (defined $n && length($data) <= 4096) or return "malformed";
    return "ok " . unpack("H*", $data);
}
for my $role (@roles) {
    my ($status, @rest) = split / /, judge($role), 2;
    print join(" ", $status, $role, @rest), "\n";
}
"""

# Patched by the tests: no real wait.
_monotonic = time.monotonic


def _wait(event, seconds):
    """Wait `seconds` or until `event` is set; whether it is set."""
    return event.wait(seconds)


def _real_now():
    return datetime.datetime.now(datetime.timezone.utc)


def game_now(impl, real=None):
    """Game time (W2 §8: v1.1's convention): the customer's zone, to the second."""
    real = (real or _real_now()).astimezone(datetime.timezone.utc).replace(microsecond=0)
    return real.astimezone(render.game_zone(impl))


def _iso(moment):
    return None if moment is None else moment.isoformat(timespec="seconds")


def _parse(text):
    try:
        return datetime.datetime.fromisoformat(text) if text else None
    except ValueError:
        return None


def _text(output):
    if isinstance(output, (bytes, bytearray)):
        return output.decode("utf-8", "replace")
    return output or ""


def _first_line(output):
    """The first non-empty line of a command's output, stripped, or ""."""
    return next((line.strip() for line in _text(output).splitlines() if line.strip()), "")


def _unique(items):
    out = []
    for item in items:
        if item not in out:
            out.append(item)
    return out


# --- Which games run the loop (W2 §10.1; spec D771) -----------------------------------

def needs_loop(scenario):
    """Whether a game runs the panel's loop: a `panel:`, or a scheduled
    handout or release. `scenario`: a loaded Scenario, or `scenario.yaml`'s
    data."""
    data = getattr(scenario, "data", scenario) or {}
    if data.get("panel"):
        return True
    return any(scheduled_deliveries(data).values())


def scenario_needs_loop(scenario_dir):
    """`needs_loop` on the scenario folder's `scenario.yaml`, as written."""
    return needs_loop(localimpl.read_yaml(Path(scenario_dir) / "scenario.yaml") or {})


def has_state(scenario):
    """Whether the game has a state file (W2 §9.1): a panel or a scheduled handout."""
    data = getattr(scenario, "data", scenario) or {}
    return bool(data.get("panel")) or bool(scheduled_deliveries(data)["handouts"])


# --- The customer's date and the initial state (W2 §12.1) ---------------------------

def choice_date(impl):
    """The customer's date for `panelspec.choice_values`: the planned
    hand-over in the game's zone, else the implementation's `created_at` in it."""
    zone = render.game_zone(impl)
    moment = aging.parse_instant((impl.get(localimpl.TIMELINE) or {}).get("planned_handover"))
    if moment is None:
        moment = aging.parse_instant(impl.get("created_at"))
    if moment is None:
        moment = _real_now()
    return moment.astimezone(zone).date()


def _state_button(button, impl, scenario):
    choice = button["choice"]
    if choice is not None:
        choice = {"name": choice["name"], "label": choice["label"],
                  "values": panelspec.choice_values(choice, choice_date(impl), scenario)}
    return {"id": button["id"], "team": button["team"], "label": button["label"],
            "description": button["description"], "choice": choice,
            "confirm": button["confirm"], "repeatable": button["repeatable"],
            "available": False, "reason": NOT_OPEN}


def initial_state(scenario, impl, now):
    """§9.2's render-time state: no press taken, every team free, the
    initial state, each button with its resolved choice values. `now`:
    the render's game time. The loop starts from it at every write."""
    expanded = panelspec.expand(scenario)
    teams, buttons, current = [], [], None
    if expanded is not None:
        teams = [{"id": tid, "name": name, "busy": False}
                 for tid, name in expanded["teams"].items()]
        buttons = [_state_button(b, impl, scenario) for b in expanded["buttons"]]
        initial = expanded["states"]["initial"]
        if initial is not None:
            current = {"id": initial, "name": expanded["states"]["names"].get(initial, initial),
                       "since": None}
    return {"format": FORMAT, "kind": KIND, "source": "render",
            "written_at": _real_now().strftime("%Y-%m-%dT%H:%M:%SZ"), "now": _iso(now),
            "panel": expanded is not None, "accepting": False, "teams": teams,
            "state": current, "buttons": buttons, "running": [], "history": [],
            "handouts": []}


# --- The view: what the press log says (W2 §9.2, §13) ---------------------------------

class View:
    """The panel's live view, built from the press log's events in order:
    the history, the running presses, the buttons used, the state, the
    handouts delivered, and each press's course for a start's recovery."""

    def __init__(self, expanded, handouts=None):
        self.buttons = {b["id"]: b for b in (expanded or {}).get("buttons") or []}
        self.teams = dict((expanded or {}).get("teams") or {})
        states = (expanded or {}).get("states") or {}
        self.state_names = dict(states.get("names") or {})
        self.state = states.get("initial")
        self.state_since = None
        self.handout_decl = {h.get("id"): h for h in handouts or []}
        self.history = {}           # request id -> history entry, in claim order
        self.running = {}           # request id -> running entry
        self.busy = {}              # team -> request id
        self.used = set()           # buttons with an accepted press
        self.courses = {}           # request id -> {press, actions: {i: status}, ...}
        self.handouts = []
        self.handouts_done = set()  # scheduled handouts delivered (W2 §10.5)
        self.handouts_failed = set()
        self.releases_done = set()  # (scheduled release, node) deployed or failed
        self.releases_held = set()  # (scheduled release, node) logged held

    def replay(self, events):
        for event in events:
            self.apply(event)
        return self

    def apply(self, event):
        kind = event.get("event")
        rid = event.get("request")
        if kind == "request":
            if event.get("origin") == GM_ORIGIN:
                return
            args = event.get("args") if isinstance(event.get("args"), dict) else {}
            button = self.buttons.get(event.get(SUBJECT))
            choice = args.get("choice") if isinstance(args.get("choice"), dict) else None
            self.history[rid] = {
                "request": rid, "at": event.get("at"), "button": event.get(SUBJECT),
                "team": button["team"] if button else None,
                "label": button["label"] if button else None, "choice": choice,
                "origin": event.get("origin"), "status": None, "text": "", "ended_at": None}
        elif kind == "outcome":
            self._outcome(event, rid)
        elif kind == "press":
            self.courses.setdefault(rid, {"log": []})["press"] = event
        elif kind == "action":
            course = self.courses.setdefault(rid, {"log": []})
            course["log"].append(event)
            if event.get("status") != STARTED:
                course["last_end"] = event.get("at")
        elif kind == "state":
            self.state = event.get("state")
            self.state_since = event.get("at")
        elif kind == "complete":
            entry = self.history.get(rid)
            if entry is not None:
                entry.update(status=event.get("status"), text=event.get("message") or "",
                             ended_at=event.get("at"))
            running = self.running.pop(rid, None)
            if running and self.busy.get(running["team"]) == rid:
                del self.busy[running["team"]]
            self.courses.setdefault(rid, {"log": []})["complete"] = event
        elif kind == "handout" and event.get("status") == DELIVERED:
            decl = self.handout_decl.get(event.get("scheduled")) or {}
            name = event.get("name")
            self.handouts.append({"name": name, "path": f"{HOME}/{name}",
                                  "announce": decl.get("announce"), "at": event.get("at")})
            self.handouts_done.add(event.get("scheduled"))
        elif kind == "handout":
            self.handouts_failed.add(event.get("scheduled"))
        elif kind == "release":
            key = (event.get("scheduled"), event.get("node"))
            if event.get("status") == HELD:
                self.releases_held.add(key)
            else:
                self.releases_done.add(key)

    def _outcome(self, event, rid):
        if event.get("origin") == GM_ORIGIN:
            return
        entry = self.history.get(rid)
        if entry is None:
            # a file the claim refused: no request event before it
            button = self.buttons.get(event.get(SUBJECT))
            entry = self.history[rid] = {
                "request": rid, "at": event.get("at"), "button": event.get(SUBJECT),
                "team": button["team"] if button else None,
                "label": button["label"] if button else None, "choice": None,
                "origin": event.get("origin"), "status": None, "text": "", "ended_at": None}
        outcome, message = event.get("outcome"), event.get("message") or ""
        if outcome == requests.DONE:
            entry.update(status=RUNNING, text=message)
            button = self.buttons.get(entry["button"]) or {}
            team = button.get("team")
            self.running[rid] = {"request": rid, "button": entry["button"], "team": team,
                                 "text": message, "since": event.get("at")}
            self.busy[team] = rid
            self.used.add(entry["button"])
        elif outcome == requests.REFUSED:
            entry.update(status=REFUSED, text=message)
        else:
            entry.update(status=FAILED, ended_at=event.get("at"),
                         text=INTERRUPTED_SHOWN if message == requests.INTERRUPTED else message)

    def state_name(self, state=None):
        state = self.state if state is None else state
        return self.state_names.get(state, state)

    def reason(self, button, stage):
        """Why `button` is not available now (W2 §9.3), or None."""
        if stage not in (OPEN_STAGE,) + CLOSED_STAGES:
            return NOT_OPEN
        if stage in CLOSED_STAGES:
            return CLOSED
        if button["team"] in self.busy:
            return BUSY.format(team=self.teams.get(button["team"], button["team"]))
        if not button["repeatable"] and button["id"] in self.used:
            return ALREADY_PRESSED
        if button["valid_in"] != "any" and self.state not in button["valid_in"]:
            return NOT_VALID_IN.format(state=self.state_name())
        return None


# --- One game's loop ----------------------------------------------------------------

class Press:
    """An accepted press, as its team's worker runs it."""

    def __init__(self, request, button, choice_value, accepted_at):
        self.request = request
        self.id = request.id
        self.button = button
        self.choice = request.args.get("choice") if button["choice"] else None
        self.choice_value = choice_value
        self.accepted_at = accepted_at
        self.from_state = None
        self.detail = None              # set-app-password's drop problems, for the failed ack

    def substitute(self, text, moment=None):
        """A text with `{time}` (`moment` as HH:MM) and `{<choice name>}` substituted."""
        if moment is not None:
            text = text.replace("{" + panelspec.TIME_PLACEHOLDER + "}", moment.strftime("%H:%M"))
        if self.button["choice"] is not None and self.choice_value is not None:
            text = text.replace("{" + self.button["choice"]["name"] + "}", self.choice_value)
        return text


def action_nodes(action, press):
    """The nodes an action runs on, in the order written (W2 §10.4): each
    `<node>/<job>`'s node, the apps of an action that takes `<apps>`, the
    target node and the release name and the maintenance form left out."""
    name, args = action["action"], [press.substitute(a) for a in action["args"]]
    if name in ("repoint-apps", "deploy-release", SET_APP_PASSWORD):
        args = args[:-1]
    elif name in ("maintenance-on", "maintenance-off"):
        args = [a for a in args if a not in panelspec.MAINTENANCE_FORMS]
    elif name in ("pause-producer", "resume-producer"):
        args = args[:1]
    nodes = []
    for arg in args:
        node = arg.partition("/")[0]
        if node and node not in nodes:
            nodes.append(node)
    return nodes


class Panel:
    """One game's panel loop. `runner` (the bastion's exec for the spool
    and the state file), `node_exec` (a node's exec for the actions, the
    checks and the handouts: `(node, argv, timeout, stdin, env) ->
    ExecResult`), `real_clock`, `dispatch` and `checks` (stubs replacing
    the actions' and the checks' runners) are the tests'."""

    def __init__(self, scenario_dir, playground, runner=None, real_clock=None, out=None,
                 dispatch=None, checks=None, docker=None, node_exec=None):
        self.scenario_dir = scenario_dir
        self.playground = playground
        self.ldir = localimpl.local_dir(scenario_dir, playground)
        self.impl = localimpl.read_implementation(self.ldir)
        self.game_id = self.impl["game_id"]
        self.scenario = localimpl.load_game_scenario(scenario_dir, self.ldir)
        self.expanded = panelspec.expand(self.scenario)
        self.scheduled = scheduled_deliveries(self.scenario.data)
        self.with_state = has_state(self.scenario)
        self.bastion = localimpl.bastion_node(self.scenario)
        if self.with_state and self.bastion is None:
            raise GmError("the scenario has a panel or a scheduled handout and no bastion: the "
                          "panel has no spool to claim and no state file to write")
        self.docker = docker
        self.real_clock = real_clock or _real_now
        self.out = out or (lambda text: print(text, file=sys.stderr, flush=True))
        self.spool = requests.Spool(KIND, self.ldir, self.bastion, self.now,
                                    runner or self._bastion_runner)
        self.dispatch_action = dispatch
        self.run_checks = checks
        self.node_exec = node_exec or self._node_exec
        self.deployed = {}              # node -> releases deployed on it, in order (W2 §10.4)
        self.st = localimpl.read_state(self.ldir) or {}
        self.lock = threading.RLock()
        self.view = View(self.expanded, self.scheduled["handouts"])
        self.applied = 0                # the last event's seq the view has applied
        self.queues = {}
        self.workers = {}
        self.stopping = threading.Event()
        self.bastion_container = None
        self.state_due = True
        self.written_stage = None       # the stage the last state written was built at
        self._choices = {}
        self._accepted = None           # the press `handle` accepted, for `route`

    # --- clocks, the node, the log ----------------------------------------

    def now(self):
        """The current game time."""
        return game_now(self.impl, self.real_clock())

    def _docker(self):
        if self.docker is None:
            from .docker import for_local_dir
            self.docker = for_local_dir(self.ldir)
        return self.docker

    def _bastion_runner(self, script, stdin):
        from .execnode import exec_node
        return exec_node(self.ldir, self.bastion, "root", stdin=stdin, docker=self._docker(),
                         impl=self.impl, timeout=EXEC_TIMEOUT, argv=("sh", "-c", script))

    def _node_exec(self, node, argv, timeout, stdin=None, env=None):
        """Run `argv` (None: `sh -s`, the script on stdin) as root on `node`."""
        from .execnode import exec_node
        return exec_node(self.ldir, node, "root", stdin=stdin, env=env, docker=self._docker(),
                         impl=self.impl, timeout=timeout, argv=argv)

    def sync(self):
        """Apply to the view the events appended since the last sync: the
        loop's own and the library's (the claim's `request` events and its
        refusals). Called under the lock."""
        with self.lock:
            for event in self.spool.events():
                if isinstance(event.get("seq"), int) and event["seq"] > self.applied:
                    self.view.apply(event)
                    self.applied = event["seq"]
                    self.state_due = True

    def record(self, event):
        """Append a panel event through the library and apply it to the view."""
        with self.lock:
            written = self.spool.append_event(event)
            self.sync()
        return written

    def stage(self):
        return self.st.get("stage")

    def accepting(self):
        return self.stage() == OPEN_STAGE

    def handover(self):
        """The first hand-over in game time, None before it."""
        moment = aging.handover_instant(self.st)
        return None if moment is None else moment.astimezone(render.game_zone(self.impl))

    # --- the press handler (W2 §9.3) ---------------------------------------

    def choice_values(self, button):
        if button["id"] not in self._choices:
            self._choices[button["id"]] = panelspec.choice_values(
                button["choice"], choice_date(self.impl), self.scenario)
        return self._choices[button["id"]]

    def judge(self, request):
        """The press's button and choice value, or `requests.Refusal` with
        the text: the GM's press, then the claim's checks, then availability."""
        if request.origin == GM_ORIGIN:
            raise requests.Refusal(GM_DOES_NOT_PRESS)
        bid = request.args.get(SUBJECT)
        button = self.view.buttons.get(bid)
        if button is None:
            raise requests.Refusal(UNKNOWN_BUTTON.format(button=bid))
        given = request.args.get("choice")
        value = None
        if button["choice"] is None:
            if given is not None:
                raise requests.Refusal(TAKES_NO_CHOICE)
        else:
            name = button["choice"]["name"]
            if not isinstance(given, dict) or list(given) != [name]:
                raise requests.Refusal(TAKES_A_CHOICE)
            value = given[name]
            if value not in self.choice_values(button):
                raise requests.Refusal(NOT_A_CHOICE.format(value=value))
        reason = self.view.reason(button, self.stage())
        if reason is not None:
            raise requests.Refusal(NOT_AVAILABLE.format(reason=reason))
        return button, value

    def handle(self, request):
        """`press`'s handler: judged, then accepted with its `running` text."""
        button, value = self.judge(request)
        now = self.now()
        press = Press(request, button, value, now)
        self._accepted = press
        return requests.done(press.substitute(button["ack"]["running"], now))

    def route(self, request):
        """A claimed press: refused, or accepted (its outcome event, the view
        updated) and handed to its team's worker."""
        with self.lock:
            self._accepted = None
            event = self.spool.run(request, self)
            self.sync()
            press, self._accepted = self._accepted, None
        if event.get("outcome") == requests.DONE and press is not None:
            self.queue(press.button["team"]).put(("run", press))

    # --- the workers (W2 §10.3) ----------------------------------------------

    def queue(self, team):
        if team not in self.queues:
            self.queues[team] = queue.Queue()
            worker = threading.Thread(target=self._work, args=(team,), daemon=True,
                                      name=f"{KIND}-{team}")
            self.workers[team] = worker
            worker.start()
        return self.queues[team]

    def _work(self, team):
        q = self.queues[team]
        while True:
            item = q.get()
            try:
                if item is None:
                    return
                if item[0] == "run":
                    self.run_press(item[1])
                else:
                    self.finish_delay(item[1], item[2:])
            except Exception:
                import traceback
                traceback.print_exc(file=sys.stderr)
            finally:
                q.task_done()

    def valid_when(self, press):
        """The press's `valid_when` results (W2 §11), recorded in its `press`
        event: each check of the answer key's `panel.<button>.valid_when`
        run as root on its node, `sh -s`, 20 s, one after another, with
        `PANEL_BUTTON`, `PANEL_CHOICE` and `PANEL_FROM`. Never blocking."""
        if self.run_checks is not None:
            return self.run_checks(self, press)
        entry = ((self.scenario.answer_key or {}).get("panel") or {}).get(press.button["id"])
        results = []
        for check in (entry or {}).get("valid_when") or []:
            env = {"PANEL_BUTTON": press.button["id"], "PANEL_CHOICE": press.choice_value or "",
                   "PANEL_FROM": press.from_state or ""}
            code, reason = None, ""
            try:
                text = (Path(self.scenario.dir) / "gm" / check["script"]).read_text(
                    encoding="utf-8")
                run = self.node_exec(check["on"], None, CHECK_TIMEOUT, stdin=text, env=env)
            except (GmError, OSError) as exc:
                reason = (TIMED_OUT.format(seconds=CHECK_TIMEOUT)
                          if "no answer within" in str(exc) else str(exc))
            else:
                code = run.returncode
                reason = _first_line(run.stdout) or _first_line(run.stderr)
            results.append({"check": check["script"], "on": check["on"], "exit": code,
                            "reason": reason[:REASON_MAX]})
        return results

    def dispatch(self, action, press):
        """Run one action of a press on its nodes: `(ok, message)` (W2
        §10.4): `gm-scheduler-control` on each node, in the order written,
        every node even after one fails; failed with the first error line,
        `<node>: <line>`."""
        if self.dispatch_action is not None:
            return self.dispatch_action(self, action, press)
        if action["action"] == SET_APP_PASSWORD:
            return self.set_app_password(action, press)
        try:
            plan = self.operations(action, press)
        except GmError as exc:
            return False, str(exc)
        timeout = LONG_TIMEOUT if action["action"] in LONG_ACTIONS else EXEC_TIMEOUT
        first = None
        for node, ops in plan:
            for op in ops:
                ok, message = self.control(node, op, timeout)
                if not ok:
                    first = first or message
                    break
            else:
                if action["action"] == "deploy-release":
                    self.deployed.setdefault(node, []).append(press.substitute(
                        action["args"][-1]))
        return first is None, first or ""

    def control(self, node, op, timeout=EXEC_TIMEOUT, stdin=None):
        """`gm-scheduler-control <op...>` as root on `node`: `(ok, message)`,
        the message `<node>: <its first error line>` on a failure (W2 §6.1)."""
        try:
            run = self.node_exec(node, (CONTROL, *op), timeout, stdin)
        except GmError as exc:
            return False, f"{node}: {exc}"
        if run.returncode == 0:
            return True, _text(run.stdout)
        if run.returncode == 3:
            return False, f"{node}: {OUTCOME_UNKNOWN}"
        line = _first_line(run.stderr) or _first_line(run.stdout) \
            or f"exit status {run.returncode}"
        return False, f"{node}: {line}"

    def operations(self, action, press):
        """`[(node, [op, ...])]`: the scheduler operations an action runs,
        node by node in the order written (W2 §6.5, §10.4). GmError for an
        action the catalogue does not have."""
        name = action["action"]
        args = [press.substitute(a) for a in action["args"]]
        options = [(k, press.substitute(v)) for k, v in action["options"].items()]
        if name in ("run-job", "run-report"):
            node, _, job = args[0].partition("/")
            words = [job]
            if name == "run-report" and dict(options).get("on"):
                words += ["--on", f"{self.report_connection(node, job)}={dict(options)['on']}"]
            words += [f"{k}={v}" for k, v in options if not (name == "run-report" and k == "on")]
            return [(node, [("run-job", *words)])]
        if name in PRODUCER_OPS:
            return [(args[0], [(PRODUCER_OPS[name], *args[1:2])])]
        if name in JOBS_OPS:
            grouped = {}
            for item in args:
                node, _, job = item.partition("/")
                grouped.setdefault(node, []).append(job)
            return [(node, [(JOBS_OPS[name], *jobs)]) for node, jobs in grouped.items()]
        forms = panelspec.MAINTENANCE_FORMS
        if name == "maintenance-on":
            form = args[-1] if args and args[-1] in forms else forms[0]
            return [(app, [(name, form)]) for app in _unique(a for a in args if a not in forms)]
        if name in APPS_OPS:
            return [(app, [(name,)]) for app in _unique(args)]
        if name == "deploy-release":
            return [(app, [(name, args[-1])]) for app in _unique(args[:-1])]
        if name == "repoint-apps":
            target = args[-1]
            return [(app, [("repoint", conn, target)
                           for conn in panelspec.app_database(self.scenario, app)[1]])
                    for app in _unique(args[:-1])]
        raise GmError(NOT_BUILT.format(action=name))

    # --- set-app-password (v1.3 capture W1 §1.5) -------------------------------

    def password_marks(self, action, press):
        """The `target` and `roles` an action event of set-app-password
        carries ({} for any other action): the roles of the apps'
        connections, in the apps' order, each once."""
        if action["action"] != SET_APP_PASSWORD:
            return {}
        args = [press.substitute(a) for a in action["args"]]
        roles = _unique(role for app in _unique(args[:-1])
                        for _, role in panelspec.app_connections(self.scenario, app) if role)
        return {"target": args[-1], "roles": roles}

    def read_drop(self, target, roles):
        """`(passwords {role: password}, problems [text])`: one exec on the
        bastion reads every role's file and judges it; GmError when it cannot
        run. A problem names the file, never its content."""
        run = self.node_exec(self.bastion, ("perl", "-e", DROP_READER, target, *roles),
                             EXEC_TIMEOUT)
        if run.returncode != 0:
            detail = _first_line(run.stderr) or f"exit status {run.returncode}"
            raise GmError(DROP_UNREAD.format(node=self.bastion, detail=detail))
        found = {}
        for line in _text(run.stdout).splitlines():
            status, _, rest = line.partition(" ")
            role, _, content = rest.partition(" ")
            found[role] = (status, content)
        passwords, problems = {}, []
        for role in roles:
            status, content = found.get(role, ("missing", ""))
            if status == "ok":
                try:
                    text = bytes.fromhex(content).decode("ascii")
                except (ValueError, UnicodeDecodeError):
                    text = ""
                text = text[:-1] if text.endswith("\n") else text
                if PASSWORD_RE.fullmatch(text):
                    passwords[role] = text
                    continue
                status = "malformed"
            problem = DROP_PROBLEMS.get(status, DROP_PROBLEMS["not-players"])
            problems.append(problem.format(file=DROP_FILE.format(target=target, role=role)))
        return passwords, problems

    def set_app_password(self, action, press):
        """`set-app-password <apps> <target>`: `(ok, message)`. Any problem
        with the drop fails it with every problem, stages nothing, and is
        kept on the press for its failed ack; otherwise each app's database
        connections get `stage-password <connection> <target>`, the password
        on standard input, every app even after one fails (W2 §10.4's
        first error line)."""
        args = [press.substitute(a) for a in action["args"]]
        apps, target = _unique(args[:-1]), args[-1]
        roles = self.password_marks(action, press)["roles"]
        try:
            passwords, problems = self.read_drop(target, roles)
        except GmError as exc:
            return False, f"{self.bastion}: {exc}"
        if problems:
            press.detail = "; ".join(problems)
            return False, press.detail
        first = None
        for app in apps:
            for conn, role in panelspec.app_connections(self.scenario, app):
                ok, message = self.control(app, ("stage-password", conn, target), EXEC_TIMEOUT,
                                           passwords[role] + "\n")
                if not ok:
                    first = first or message
                    break
        return first is None, first or PASSWORD_STAGED.format(target=target)

    def report_connection(self, node, job):
        """The connection `run-report`'s `on=` points (W2 §10.4): the job's
        `connection:`, or a script job's `source`, read from the jobs.yaml of
        the release last deployed on the node that has one, else as seeded."""
        text = None
        for release in reversed(self.deployed.get(node) or []):
            path = Path(self.scenario.dir) / panelspec.RELEASES_DIR / release / node / "jobs.yaml"
            if path.is_file():
                text = path.read_text(encoding="utf-8")
                break
        entry = panelspec.scheduler_job(self.scenario, node, job, text)
        if entry is None:
            raise GmError(f"{node}: {job} is not a job of its jobs.yaml")
        if "connections" in entry:
            conn = (entry.get("connections") or {}).get(panelspec.SCRIPT_SOURCE)
        else:
            conn = entry.get("connection")
        if not isinstance(conn, str):
            raise GmError(f"{node}: {job} has no connection for on= to point")
        return conn

    def _action_event(self, press, action, nodes, status, message="", marks=None):
        event = {"event": "action", "request": press.id, SUBJECT: press.button["id"],
                 "action": action["action"], "nodes": nodes, "status": status}
        if status == DONE and action["action"] in OUTAGES:
            event["outage"] = OUTAGES[action["action"]]
        event.update(marks or {})
        event["message"] = message
        return self.record(event)

    def run_press(self, press):
        """A press's course: the checks and the `press` event, the actions,
        the delay, the state, the completion."""
        press.from_state = self.view.state
        checks = self.valid_when(press)
        self.record({"event": "press", "request": press.id, SUBJECT: press.button["id"],
                     "team": press.button["team"], "from": press.from_state,
                     "choice": press.choice, "valid_when": checks})
        for action in press.button["actions"]:
            nodes = action_nodes(action, press)
            marks = self.password_marks(action, press)
            self._action_event(press, action, nodes, STARTED, "", marks)
            try:
                ok, message = self.dispatch(action, press)
            except Exception as exc:
                import traceback
                traceback.print_exc(file=sys.stderr)
                ok, message = False, f"{requests.INTERNAL_ERROR}: {exc}"
            if ok:
                message = PASSWORD_STAGED.format(target=marks["target"]) if marks else ""
            self._action_event(press, action, nodes, DONE if ok else FAILED, message, marks)
            if not ok:
                self.complete(press, False)
                return
        self.finish_delay(press, (_monotonic(), press.button["delay"]))

    def finish_delay(self, press, timing):
        """Sleep what is left of the button's delay, then complete; left for
        the next start when the loop stops meanwhile."""
        began, delay = timing
        left = delay - (_monotonic() - began)
        if left > 0 and _wait(self.stopping, left):
            return
        self.complete(press, True)

    def complete(self, press, ok):
        with self.lock:
            moves_to = press.button["moves_to"]
            if ok and moves_to is not None:
                self.record({"event": "state", "request": press.id, SUBJECT: press.button["id"],
                             "from": self.view.state, "state": moves_to})
            text = press.substitute(press.button["ack"][DONE if ok else FAILED], self.now())
            if not ok and press.detail:
                text = f"{text}: {press.detail}"
            self.record({"event": "complete", "request": press.id, SUBJECT: press.button["id"],
                         "status": DONE if ok else FAILED, "message": text})

    # --- a start after a stop (W2 §10.6) ---------------------------------------

    def recover(self):
        """The presses accepted and not complete: resumed in their delay when
        every action ended without failure, else failed, an action left
        started marked `failed`, `interrupted`. Nothing is re-run."""
        for rid, running in list(self.view.running.items()):
            button = self.view.buttons.get(running["button"])
            entry = self.view.history.get(rid) or {}
            request = requests.Request(KIND, rid, VERB,
                                       {SUBJECT: running["button"],
                                        **({"choice": entry["choice"]} if entry.get("choice")
                                           else {})},
                                       entry.get("origin"), "", requests.NODE)
            choice = entry.get("choice") or {}
            value = next(iter(choice.values()), None) if choice else None
            press = Press(request, button, value, _parse(running["since"]))
            course = self.view.courses.get(rid) or {}
            log = course.get("log") or []
            started = [e for e in log if e.get("status") == STARTED]
            ended = [e for e in log if e.get("status") in (DONE, FAILED)]
            failed_any = any(e.get("status") == FAILED for e in ended)
            all_done = (course.get("press") is not None and not failed_any
                        and len(ended) == len(button["actions"]))
            if all_done:
                last_end = _parse(course.get("last_end")) or self.now()
                spent = (self.now() - last_end).total_seconds()
                self.queue(button["team"]).put(
                    ("delay", press, _monotonic() - max(0.0, spent), button["delay"]))
                continue
            if len(started) > len(ended):
                # actions run one at a time: only the last started can be left without its end
                left = started[-1]
                self._action_event(press, {"action": left.get("action")},
                                   left.get("nodes") or [], FAILED, INTERRUPTED)
            self.complete(press, False)

    # --- the scheduled deliveries (W2 §10.5) -----------------------------------------

    def due(self, item, real):
        """Whether a scheduled item is due at the real instant `real`: the
        first hand-over plus its `at` minutes; never before the hand-over."""
        handover = aging.handover_instant(self.st)
        if handover is None or not isinstance(item.get("at"), int):
            return False
        return real >= handover + datetime.timedelta(minutes=item["at"])

    def deliver_scheduled(self):
        """The scheduled handouts and releases due (W2 §10.5), each done
        once per press log: a handout written on the bastion (retried each
        round after a failure, its `failed` event logged once); a release
        deployed on each app in turn, a frozen node `held` and tried again
        each round until unfrozen (O364)."""
        real = self.real_clock()
        for handout in self.scheduled["handouts"]:
            if handout.get("id") not in self.view.handouts_done and self.due(handout, real):
                self.deliver_handout(handout)
        for release in self.scheduled["releases"]:
            if not self.due(release, real):
                continue
            for app in release.get("apps") or []:
                if (release.get("id"), app) not in self.view.releases_done:
                    self.deliver_release(release, app)

    def deliver_handout(self, handout):
        name = handout["name"]
        script = ('set -e; umask 022; dest="/home/player/$1"; tmp="/home/player/.$1.gm-tmp"; '
                  'cat > "$tmp"; chown player:player "$tmp"; chmod 0644 "$tmp"; '
                  'mv -f "$tmp" "$dest"')
        message = ""
        try:
            content = (Path(self.scenario.dir) / handout["file"]).read_bytes()
            run = self.node_exec(self.bastion, ("sh", "-c", script, "sh", name), EXEC_TIMEOUT,
                                 stdin=content)
            if run.returncode != 0:
                message = (_first_line(run.stderr) or _first_line(run.stdout)
                           or f"exit status {run.returncode}")
        except (GmError, OSError) as exc:
            message = str(exc)
        if message and handout["id"] in self.view.handouts_failed:
            return
        self.record({"event": "handout", "request": None, "scheduled": handout["id"],
                     "name": name, "status": FAILED if message else DELIVERED,
                     "message": message})

    def deliver_release(self, release, app):
        key = (release["id"], app)
        ok, status = self.control(app, ("status",))
        if ok and "frozen yes" in status.splitlines():
            if key not in self.view.releases_held:
                self.record(self._release_event(release, app, HELD, HELD_FROZEN))
            return
        if ok:
            ok, message = self.control(app, ("deploy-release", release["release"], "--scheduled"))
        else:
            message = status
        if not ok and "frozen" in message:
            if key not in self.view.releases_held:
                self.record(self._release_event(release, app, HELD, HELD_FROZEN))
            return
        if ok:
            self.deployed.setdefault(app, []).append(release["release"])
        self.record(self._release_event(release, app, DONE if ok else FAILED,
                                        "" if ok else message))

    @staticmethod
    def _release_event(release, app, status, message):
        return {"event": "release", "request": None, "scheduled": release["id"],
                "release": release["release"], "node": app, "status": status,
                "message": message}

    def replay_deployed(self, events):
        """The releases deployed on each node, from the press log (W2 §10.4:
        `run-report`'s job is read from the last one's jobs.yaml): a press's
        `deploy-release` done (its release from the button's action, the
        actions run in order) and a scheduled release done."""
        deployed, started, choices = {}, {}, {}
        for event in events:
            kind, rid = event.get("event"), event.get("request")
            if kind == "request":
                args = event.get("args") if isinstance(event.get("args"), dict) else {}
                choice = args.get("choice") if isinstance(args.get("choice"), dict) else {}
                choices[rid] = next(iter(choice.values()), None) if choice else None
            elif kind == "release" and event.get("status") == DONE:
                deployed.setdefault(event.get("node"), []).append(event.get("release"))
            elif kind == "action":
                if event.get("status") == STARTED:
                    started[rid] = started.get(rid, 0) + 1
                    continue
                button = self.view.buttons.get(event.get(SUBJECT))
                index = started.get(rid, 0) - 1
                if event.get("status") != DONE or button is None \
                        or not 0 <= index < len(button["actions"]):
                    continue
                action = button["actions"][index]
                if action["action"] != "deploy-release":
                    continue
                release = action["args"][-1]
                value = choices.get(rid)
                if button["choice"] is not None and value is not None:
                    release = release.replace("{" + button["choice"]["name"] + "}", value)
                for node in event.get("nodes") or []:
                    deployed.setdefault(node, []).append(release)
        return deployed

    # --- the state file and the GM side's status ---------------------------------------

    def build_state(self):
        """§9.2's state, from the initial state's static keys and the view."""
        view, stage, now = self.view, self.stage(), self.now()
        teams = [{"id": tid, "name": name, "busy": tid in view.busy}
                 for tid, name in view.teams.items()]
        current = None
        if self.expanded is not None and view.state is not None:
            since = view.state_since
            if since is None:
                handover = self.handover()
                since = _iso(handover) if handover is not None else None
            current = {"id": view.state, "name": view.state_name(), "since": since}
        buttons = []
        for button in (self.expanded or {}).get("buttons") or []:
            choice = button["choice"]
            if choice is not None:
                choice = {"name": choice["name"], "label": choice["label"],
                          "values": self.choice_values(button)}
            reason = view.reason(button, stage)
            buttons.append({"id": button["id"], "team": button["team"],
                            "label": button["label"], "description": button["description"],
                            "choice": choice, "confirm": button["confirm"],
                            "repeatable": button["repeatable"], "available": reason is None,
                            "reason": reason})
        history = [dict(entry) for entry in view.history.values()
                   if entry["status"] is not None]
        return {"format": FORMAT, "kind": KIND, "source": "loop",
                "written_at": self.real_clock().astimezone(datetime.timezone.utc)
                    .strftime("%Y-%m-%dT%H:%M:%SZ"),
                "now": _iso(now), "panel": self.expanded is not None,
                "accepting": self.accepting(), "teams": teams, "state": current,
                "buttons": buttons, "running": [dict(r) for r in view.running.values()],
                "history": history, "handouts": [dict(h) for h in view.handouts]}

    def write_state(self):
        with self.lock:
            state = self.build_state()
            self.state_due = False
            self.written_stage = self.stage()
        ok = self.spool.write_state(state)
        if not ok:
            self.state_due = True
        return ok

    def bastion_changed(self):
        from .execnode import node_container
        try:
            container = node_container(self._docker(), self.impl, self.bastion)
        except GmError:
            return False
        changed = container != self.bastion_container
        self.bastion_container = container
        return changed

    def write_status(self):
        with self.lock:
            record = {
                "game_id": self.game_id, "pid": os.getpid(),
                "at": self.real_clock().astimezone(datetime.timezone.utc)
                    .strftime("%Y-%m-%dT%H:%M:%SZ"),
                "accepting": self.accepting(), "state": self.view.state,
                "busy": sorted(self.view.busy), "running": list(self.view.running)}
        path = self.ldir / STATUS_FILE
        tmp = path.with_name(f".{STATUS_FILE}.tmp")
        tmp.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(tmp, path)

    # --- one round, and the loop (W2 §10.2) ---------------------------------------------

    def game_gone(self):
        """Whether the playground no longer holds this game deployed."""
        from .state import DEPLOYED_STAGES
        st = localimpl.read_state(self.ldir)
        if st is None or st.get("game_id") != self.game_id \
                or st.get("stage") not in DEPLOYED_STAGES:
            return True
        self.st = st
        return False

    def round(self):
        """One round of the loop; False when the loop should end."""
        if self.game_gone():
            return False
        if self.expanded is not None:
            with self.lock:
                claimed = self.spool.claim()
                self.sync()
            for request in claimed:
                self.route(request)
        self.deliver_scheduled()
        if self.with_state:
            # the hand-over opens the panel and the final answer closes it
            if self.bastion_changed() or self.stage() != self.written_stage:
                self.state_due = True
            if self.state_due:
                self.write_state()
        self.write_status()
        return True

    def start(self):
        """A start: the view rebuilt from the press log, the presses left
        by a stop resumed or failed."""
        with self.lock:
            self.view = View(self.expanded, self.scheduled["handouts"])
            self.applied = 0
            self.sync()
            self.deployed = self.replay_deployed(self.spool.events())
        self.recover()

    def run(self):
        """The loop, every LOOP_PERIOD seconds, until stopped or the game is gone."""
        self.start()
        while not self.stopping.is_set():
            began = _monotonic()
            try:
                if not self.round():
                    self.out(f"{KIND}: game {self.game_id} is gone from {self.ldir}: stopping")
                    break
            except Exception:
                import traceback
                traceback.print_exc(file=sys.stderr)
            self.stopping.wait(max(0.0, LOOP_PERIOD - (_monotonic() - began)))
        self.stop()

    def stop(self):
        """Let each team's action in flight end (up to STOP_GRACE), then
        return; a delay in progress is left for the next start."""
        self.stopping.set()
        for q in self.queues.values():
            q.put(None)
        deadline = _monotonic() + STOP_GRACE
        for worker in self.workers.values():
            worker.join(max(0.0, deadline - _monotonic()))


def _handler(request, panel):
    return panel.handle(request)


requests.register(requests.Kind(name=KIND, spool=SPOOL, state_path=STATE_PATH,
                                events_file=EVENTS_FILE, subject=SUBJECT,
                                handlers={VERB: _handler}))


# --- The unit (W2 §10.1; spec D771) ---------------------------------------------------

UNIT_ACTION = "panel"


def unit_name(game_id):
    return f"{aging.unit_name(game_id, UNIT_ACTION)}.service"


def unit_text(game_id, scenario_dir, playground):
    argv = [sys.executable, str(localimpl.REPO_ROOT / "tools" / "gmctl"), "panel", "run",
            str(Path(scenario_dir).resolve()), "--playground", playground]
    return (f"[Unit]\nDescription=db_audit_gm game {game_id}: control panel\n\n"
            f"[Service]\nType=simple\nEnvironment={aging.GAME_ENV}={game_id}\n"
            f"ExecStart={' '.join(aging._exec_word(a) for a in argv)}\n"
            f"Restart=on-failure\nRestartSec=5\nTimeoutStopSec={STOP_GRACE + 30}\n\n"
            "[Install]\nWantedBy=default.target\n")


def unit_installed(systemd, game_id):
    return (systemd.unit_dir / unit_name(game_id)).exists()


def install_unit(systemd, game_id, scenario_dir, playground, start=True):
    """Write the game's panel unit, reload, enable it, and start it unless
    `start` is false; its name."""
    unit = unit_name(game_id)
    localimpl.write_text(systemd.unit_dir / unit, unit_text(game_id, scenario_dir, playground))
    systemd.run("daemon-reload")
    systemd.run("enable", *(("--now",) if start else ()), unit)
    return unit


def start_unit(systemd, game_id):
    """Start the game's installed panel unit; its name. GmError, naming the
    way to start it by hand, when it does not start."""
    unit = unit_name(game_id)
    try:
        systemd.run("start", unit)
    except GmError as exc:
        raise GmError(f"game {game_id}'s panel unit {unit} did not start: {exc}; start it "
                      f"with systemctl --user start {unit}") from None
    return unit


def remove_unit(systemd, game_id):
    """Stop, disable and remove the game's panel unit; its name, or None
    when there was none or the manager does not answer."""
    unit = unit_name(game_id)
    path = systemd.unit_dir / unit
    if not systemd.reachable():
        return None
    listed = systemd.run("list-unit-files", "--no-legend", unit, check=False).stdout or ""
    if not path.exists() and unit not in listed:
        return None
    systemd.run("disable", "--now", unit, check=False)
    if path.exists():
        path.unlink()
    systemd.run("reset-failed", unit, check=False)
    systemd.run("daemon-reload")
    return unit


def restart_unit(systemd, game_id):
    """Restart the game's panel unit when it is installed; its name, or None."""
    unit = unit_name(game_id)
    if not unit_installed(systemd, game_id):
        return None
    systemd.run("restart", unit)
    return unit


def rotate_events(ldir):
    """A new game starts a new press log (W2 §10.1): `panel-events.yaml`
    renamed `panel-events-<UTC yyyymmddThhmmssZ>.yaml`; its new path, or
    None when there was none."""
    return requests.Spool(KIND, ldir, None, lambda: game_now({})).rotate_events()


def set_aside(ldir):
    """A previous game's panel files set aside (`fit` over it): the press
    log rotated, `panel-status.json` removed. The press log's new path."""
    kept = rotate_events(ldir)
    (Path(ldir) / STATUS_FILE).unlink(missing_ok=True)
    return kept


# --- The GM side: run, status, stop (W2 §10.1) -----------------------------------------------

def read_status(ldir):
    path = Path(ldir) / STATUS_FILE
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return None


def is_running(recorded, now):
    at = aging.parse_instant((recorded or {}).get("at"))
    return at is not None and (now - at).total_seconds() <= RUNNING_WITHIN


def game(scenario_dir, playground):
    """`(ldir, impl, state)` of a game that runs the loop and is deployed."""
    from .state import DEPLOYED_STAGES
    ldir = localimpl.local_dir(scenario_dir, playground)
    st = localimpl.read_state(ldir)
    if st is None:
        raise GmError(f"no game on playground {playground}: run gmctl fit first")
    impl = localimpl.read_implementation(ldir)
    if not scenario_needs_loop(scenario_dir):
        raise GmError(f"game {impl.get('game_id')} has no control panel and nothing scheduled: "
                      "no panel loop")
    if st.get("stage") not in DEPLOYED_STAGES:
        raise GmError(f"game {st.get('game_id')} is at stage {st.get('stage')}: nothing is "
                      "deployed")
    return ldir, impl, st


def _press_line(event):
    what = event.get("event")
    if what == "outcome":
        return (f"{event.get('at')} {event.get('request')} {event.get(SUBJECT)} "
                f"({event.get('origin')}): {event.get('outcome')}: {event.get('message')}")
    return (f"{event.get('at')} {event.get('request')} {event.get(SUBJECT)}: "
            f"{event.get('status')}: {event.get('message')}")


def status_text(scenario_dir, playground, now=None):
    """`gmctl panel status`: the loop's last round, the state, the busy
    teams and running presses, the log's last presses. The GM's view."""
    ldir, impl, _ = game(scenario_dir, playground)
    now = now or _real_now()
    lines = [f"Game {impl['game_id']}: control panel"]
    recorded = read_status(ldir)
    if recorded is None or recorded.get("game_id") != impl.get("game_id"):
        lines.append(f"  loop: not started (unit {unit_name(impl['game_id'])})")
    else:
        running = is_running(recorded, now)
        lines.append(f"  loop: {'running' if running else 'not running'}, last round "
                     f"{recorded.get('at')}"
                     + ("" if running else f" (no round within {RUNNING_WITHIN} s)")
                     + f"; presses {'open' if recorded.get('accepting') else 'not open'}")
        lines.append(f"  state: {recorded.get('state') or 'none'}")
        lines.append(f"  busy: {', '.join(recorded.get('busy') or []) or 'none'}")
        lines.append(f"  running: {', '.join(recorded.get('running') or []) or 'none'}")
    events = [e for e in requests.read_events(Path(ldir) / EVENTS_FILE)
              if e.get("event") in ("outcome", "complete")]
    lines.append(f"  last presses: {'none' if not events else ''}".rstrip())
    lines += [f"    {_press_line(e)}" for e in events[-LAST_PRESSES:]]
    return "\n".join(lines)


def stop(scenario_dir, playground, systemd=None):
    """`gmctl panel stop`: stop the game's panel unit; its name."""
    ldir = localimpl.local_dir(scenario_dir, playground)
    impl = localimpl.read_implementation(ldir)
    if not scenario_needs_loop(scenario_dir):
        raise GmError(f"game {impl.get('game_id')} has no control panel and nothing scheduled: "
                      "no panel unit to stop")
    unit = unit_name(impl["game_id"])
    (systemd or aging.Systemd()).run("stop", unit)
    return unit


def run(scenario_dir, playground):
    """`gmctl panel run`: the loop, until SIGTERM or the game is gone. A
    unit whose game is not (or no longer) deployed ends at once, status 0."""
    from .state import DEPLOYED_STAGES
    ldir = localimpl.local_dir(scenario_dir, playground)
    st = localimpl.read_state(ldir)
    if st is None:
        raise GmError(f"no game on playground {playground}: run gmctl fit first")
    impl = localimpl.read_implementation(ldir)
    expected = os.environ.get(aging.GAME_ENV)
    if expected and expected != impl["game_id"]:
        print(f"{KIND}: the unit is game {expected}'s, and playground {playground} holds game "
              f"{impl['game_id']}: nothing run", file=sys.stderr)
        return 0
    if st.get("stage") not in DEPLOYED_STAGES:
        print(f"{KIND}: game {impl['game_id']} is at stage {st.get('stage')}: nothing deployed, "
              "nothing run", file=sys.stderr)
        return 0
    game(scenario_dir, playground)
    panel = Panel(scenario_dir, playground)

    def on_signal(signum, frame):
        panel.stopping.set()
    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGINT, on_signal)
    panel.out(f"{KIND}: game {panel.game_id}: the loop starts "
              f"({len(panel.view.buttons)} buttons)")
    panel.run()
    return 0
